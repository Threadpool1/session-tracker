#!/usr/bin/env python3
"""
Stop Hook — 会话结束时解析 transcript，补全 session/turn/skill/event 数据
部署: .claude/hooks/session-stop.py
超时: 10s
"""
import json
import os
import re
import sys
from datetime import datetime, date
from pathlib import Path

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from db_utils import (
    get_connection, parse_transcript, generate_tags,
    calc_cost, get_model_price, execute_with_fallback,
)


def main():
    try:
        raw = sys.stdin.read()
        if not raw.strip():
            return
        data = json.loads(raw)
    except (json.JSONDecodeError, Exception):
        return

    session_id = data.get("session_id", "")
    if not session_id:
        return

    transcript_path = data.get("transcript_path", "")
    cwd = data.get("cwd", os.getcwd())
    last_message = data.get("last_assistant_message", "")

    if not transcript_path or not Path(transcript_path).exists():
        # transcript 不存在，至少标记 session 为 complete
        _mark_complete_minimal(session_id, last_message)
        return

    end_time = datetime.now()

    # ---- 解析 transcript ----
    try:
        turns, stats = parse_transcript(transcript_path)
    except Exception:
        _mark_complete_minimal(session_id, last_message)
        return

    # ---- 提取第一条 user message 作为标题 ----
    title = _extract_title(transcript_path) or last_message[:500]

    # ---- 判定 session_type ----
    session_type = _determine_type(transcript_path, stats.get("skills", {}))

    # ---- 计算费用 ----
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT model, start_time FROM session WHERE session_id = %s",
                (session_id,),
            )
            row = cur.fetchone()
    finally:
        conn.close()

    model = row[0] if row else None
    start_time = row[1] if row else end_time
    estimated_cost = _calc_session_cost(
        stats["total_input_tokens"],
        stats["total_output_tokens"],
        stats["cache_read_tokens"],
        model,
        start_time,
    )

    # ---- 汇总工具计数 ----
    tc = stats["tool_calls"]
    tool_total = sum(tc.values())

    # ---- 汇总文件变更 ----
    files_info = _summarize_file_changes(cwd, start_time, end_time)

    # ---- 检测 thinking ----
    has_thinking = any(t.get("thinking_enabled") for t in turns)

    # ---- UPDATE session (complete) ----
    tags = generate_tags(
        model, data.get("source", "startup"), session_type,
        stats["cache_read_tokens"], stats["interrupt_count"],
        len(turns), estimated_cost, has_thinking,
    )

    sql_session = """UPDATE session SET
        status='complete', title=%s, session_type=%s,
        end_time=%s, duration_seconds=%s,
        turn_count=%s, user_message_count=%s,
        total_input_tokens=%s, total_output_tokens=%s,
        cache_read_tokens=%s, cache_creation_tokens=%s,
        tool_calls_total=%s, tool_calls_write=%s, tool_calls_edit=%s,
        tool_calls_bash=%s, tool_calls_read=%s, tool_calls_grep=%s,
        tool_calls_glob=%s, tool_calls_agent=%s, tool_calls_other=%s,
        interrupt_count=%s, tool_error_count=%s,
        files_created=%s, files_modified=%s, files_deleted=%s,
        file_changes_detail=%s, tags=%s,
        estimated_cost_usd=%s
        WHERE session_id=%s AND status='pending'"""
    _ = execute_with_fallback(sql_session, (
        title[:500] if title else None,
        session_type,
        end_time,
        int((end_time - start_time).total_seconds()) if start_time else 0,
        len(turns),
        stats.get("user_message_count", 0),
        stats["total_input_tokens"],
        stats["total_output_tokens"],
        stats["cache_read_tokens"],
        stats["cache_creation_tokens"],
        tool_total,
        tc.get("Write", 0), tc.get("Edit", 0),
        tc.get("Bash", 0), tc.get("Read", 0),
        tc.get("Grep", 0), tc.get("Glob", 0),
        tc.get("Agent", 0), tc.get("other", 0),
        stats["interrupt_count"],
        stats["tool_error_count"],
        files_info.get("created", 0),
        files_info.get("modified", 0),
        files_info.get("deleted", 0),
        json.dumps(files_info.get("by_type", {}), ensure_ascii=False) if files_info.get("by_type") else None,
        json.dumps(tags, ensure_ascii=False),
        round(estimated_cost, 6),
        session_id,
    ))

    # ---- INSERT turns ----
    if turns:
        _insert_turns(session_id, turns, None)

    # ---- INSERT session_skills ----
    if stats["skills"]:
        _insert_skills(session_id, stats["skills"])

    # ---- INSERT session_events ----
    if stats["events"]:
        _insert_events(session_id, stats["events"], start_time)

    # ---- UPDATE project.last_session_at ----
    conn2 = get_connection()
    try:
        with conn2.cursor() as cur:
            cur.execute(
                "UPDATE project p JOIN session s ON s.project_id=p.id "
                "SET p.last_session_at=%s WHERE s.session_id=%s",
                (end_time, session_id),
            )
            conn2.commit()
    except Exception:
        pass
    finally:
        conn2.close()


# ---------------------------------------------------------------------------
# 辅助函数
# ---------------------------------------------------------------------------

def _extract_title(transcript_path):
    """提取第一条 user message 作为标题"""
    try:
        with open(transcript_path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                msg = json.loads(line)
                m = msg.get("message", msg)
                if m.get("role") == "user":
                    for block in m.get("content", []):
                        if isinstance(block, dict) and block.get("type") == "text":
                            text = block.get("text", "").strip()
                            return text[:500]
                    # 也尝试直接取 text 字段
                    txt = m.get("text", "")
                    if txt:
                        return txt.strip()[:500]
    except Exception:
        pass
    return None


def _determine_type(transcript_path, skills):
    """
    会话类型判定（优先级从高到低）
    1. Skill 触发 → report / metadata_query / api_integration
    2. 修改 .claude/ 配置 → config
    3. 首条消息关键词 → debug / coding / inquiry
    4. 默认 → other
    """
    # 1. Skill 判定
    if "report-sqlgen" in skills or "iuap-c-report-sqlgen" in skills:
        return "report"
    if "metadata-info" in skills or "iuap-c-metadata-info" in skills:
        return "metadata_query"
    if "openapi-integration" in skills:
        return "api_integration"

    # 从 transcript 提第一条 user message
    first_user_msg = ""
    try:
        with open(transcript_path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                msg = json.loads(line)
                m = msg.get("message", msg)
                if m.get("role") == "user":
                    for block in m.get("content", []):
                        if isinstance(block, dict) and block.get("type") == "text":
                            first_user_msg = block.get("text", "")
                            break
                    if not first_user_msg:
                        first_user_msg = m.get("text", "")
                    break
    except Exception:
        pass

    # 2. 配置文件修改
    if _has_claude_config_change(transcript_path):
        return "config"

    # 3. 关键词匹配
    if first_user_msg:
        debug_kw = ["bug", "错误", "异常", "报错", "修复", "fix", "error", "debug"]
        coding_kw = ["实现", "开发", "新增", "创建", "添加", "加一个", "帮我写", "implement", "create", "add"]
        inquiry_kw = ["查找", "搜索", "在哪", "解释", "是什么", "怎么", "如何", "find", "search", "explain", "how", "what"]

        msg_lower = first_user_msg.lower()
        if any(kw in msg_lower for kw in debug_kw):
            return "debug"
        if any(kw in msg_lower for kw in coding_kw):
            return "coding"
        if any(kw in msg_lower for kw in inquiry_kw):
            return "inquiry"

    return "other"


def _has_claude_config_change(transcript_path):
    """检测 transcript 中是否修改了 .claude/ 配置文件"""
    try:
        with open(transcript_path, encoding="utf-8") as f:
            content = f.read()
        return ".claude/" in content and (
            "Write" in content or "Edit" in content
        )
    except Exception:
        return False


def _calc_session_cost(input_tokens, output_tokens, cache_read_tokens, model, start_time):
    """计算会话费用"""
    if not model or not start_time:
        return 0.0
    price = get_model_price(model, start_time)
    if not price:
        return 0.0
    return calc_cost(
        input_tokens, output_tokens, cache_read_tokens,
        float(price["input_price_per_1m"]),
        float(price["output_price_per_1m"]),
        float(price.get("cache_read_price_per_1m") or 0),
    )


def _summarize_file_changes(cwd, start_time, end_time):
    """从 file-write log 汇总文件变更"""
    result = {"created": 0, "modified": 0, "deleted": 0, "by_type": {}}
    log_dir = Path(cwd) / ".claude" / "hooks" / "logs"
    if not log_dir.exists():
        return result

    # 读当天的日志文件
    for log_file in sorted(log_dir.glob("*.log"), reverse=True):
        try:
            lines = log_file.read_text(encoding="utf-8").strip().split("\n")
            for line in lines:
                # 格式: [HH:MM:SS] 操作类型 - 文件路径
                if not line.startswith("["):
                    continue
                parts = line.split(" - ", 1)
                if len(parts) < 2:
                    continue
                action_part = parts[0]
                filepath = parts[1].strip()
                ext = Path(filepath).suffix.lstrip(".") or "other"

                if "Write" in action_part or "新建" in action_part:
                    result["created"] += 1
                elif "Edit" in action_part or "编辑" in action_part:
                    result["modified"] += 1
                elif "删除" in action_part or "rm" in action_part or "del" in action_part:
                    result["deleted"] += 1
                else:
                    continue

                result["by_type"][ext] = result["by_type"].get(ext, 0) + 1
        except Exception:
            continue

    return result


def _insert_turns(session_id, turns, conn=None):
    """批量插入 turns"""
    # 先获取 session 内部 id
    close_conn = False
    if conn is None:
        conn = get_connection()
        close_conn = True
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM session WHERE session_id = %s", (session_id,))
            row = cur.fetchone()
            if not row:
                return
            sid = row[0]

        rows = []
        for t in turns:
            rows.append((
                sid, t["turn_index"],
                t.get("model"), "assistant",
                None, None,
                t.get("duration_ms", 0),
                t.get("input_tokens", 0), t.get("output_tokens", 0),
                t.get("cache_read_tokens", 0), t.get("cache_creation_tokens", 0),
                1 if (t.get("cache_read_tokens", 0) > 0) else 0,
                1 if t.get("thinking_enabled") else 0,
                t.get("tool_calls_count", 0),
                t.get("tool_write", 0), t.get("tool_edit", 0),
                t.get("tool_bash", 0), t.get("tool_read", 0),
                t.get("turn_metadata"),
            ))

        sql_turn = """INSERT INTO turn
            (session_id, turn_index, model, role,
             start_time, end_time, duration_ms,
             input_tokens, output_tokens,
             cache_read_tokens, cache_creation_tokens,
             cache_hit, thinking_enabled,
             tool_calls_count, tool_write, tool_edit, tool_bash, tool_read,
             turn_metadata)
            VALUES (%s,%s,%s,%s, %s,%s,%s, %s,%s, %s,%s, %s,%s, %s,%s,%s,%s,%s, %s)"""
        with conn.cursor() as cur:
            cur.executemany(sql_turn, rows)
            conn.commit()
    except Exception:
        pass
    finally:
        if close_conn:
            conn.close()


def _insert_skills(session_id, skills):
    """插入 session_skill 记录"""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM session WHERE session_id = %s", (session_id,))
            row = cur.fetchone()
            if not row:
                return
            sid = row[0]

        sql_skill = """INSERT INTO session_skill
            (session_id, skill_name, call_count, first_call_at, last_call_at)
            VALUES (%s,%s,%s,NOW(),NOW())"""
        rows = [(sid, name, count) for name, count in skills.items()]
        with conn.cursor() as cur:
            cur.executemany(sql_skill, rows)
            conn.commit()
    except Exception:
        pass
    finally:
        conn.close()


def _insert_events(session_id, events, session_start):
    """插入 session_event 记录"""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM session WHERE session_id = %s", (session_id,))
            row = cur.fetchone()
            if not row:
                return
            sid = row[0]

        sql_event = """INSERT INTO session_event
            (session_id, event_type, event_time, turn_index, event_detail)
            VALUES (%s,%s,%s,%s,%s)"""
        rows = [(sid, evt[0], session_start, evt[1], evt[2][:500] if len(evt) > 2 else "") for evt in events]
        with conn.cursor() as cur:
            cur.executemany(sql_event, rows)
            conn.commit()
    except Exception:
        pass
    finally:
        conn.close()


def _mark_complete_minimal(session_id, last_message=None):
    """最小化标记 session 为 complete（transcript 缺失时）"""
    try:
        conn = get_connection()
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE session SET status='complete', title=%s, end_time=NOW() "
                "WHERE session_id=%s AND status='pending'",
                ((last_message or "")[:500], session_id),
            )
            conn.commit()
        conn.close()
    except Exception:
        pass


if __name__ == "__main__":
    main()
