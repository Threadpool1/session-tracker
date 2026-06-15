"""
数据库公共模块 — Session Tracker Hook 脚本复用
提供: MySQL 连接、SQL 执行(含 fallback)、项目检测、transcript 解析
"""
import os
import json
import sys
import hashlib
from datetime import datetime, timedelta
from pathlib import Path

import pymysql
from dotenv import load_dotenv

# ---------------------------------------------------------------------------
# 环境加载
# ---------------------------------------------------------------------------
# 优先从项目根目录 .env 加载，fallback 到脚本所在目录
SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent  # session-tracker/
ENV_FILE = PROJECT_DIR / ".env"

if ENV_FILE.exists():
    load_dotenv(ENV_FILE)
else:
    load_dotenv()  # try cwd

FALLBACK_FILE = PROJECT_DIR / ".claude" / "sessions" / "fallback.jsonl"


# ---------------------------------------------------------------------------
# 数据库连接
# ---------------------------------------------------------------------------

def get_config():
    """从环境变量读取数据库配置"""
    return {
        "host": os.getenv("DB_HOST", "127.0.0.1"),
        "port": int(os.getenv("DB_PORT", "3306")),
        "user": os.getenv("DB_USER", "root"),
        "password": os.getenv("DB_PASSWORD", ""),
        "database": os.getenv("DB_NAME", "claude_sessions"),
        "charset": "utf8mb4",
        "connect_timeout": 3,
    }


def get_connection():
    """创建 MySQL 连接（3 秒超时）"""
    cfg = get_config()
    return pymysql.connect(**cfg)


# ---------------------------------------------------------------------------
# SQL 执行（含 fallback）
# ---------------------------------------------------------------------------

def execute_with_fallback(sql, params=None):
    """
    执行 SQL，失败时写入 fallback.jsonl
    返回: (success: bool, result_or_none)
    """
    try:
        conn = get_connection()
        try:
            with conn.cursor() as cur:
                cur.execute(sql, params)
                conn.commit()
                return True, cur.lastrowid
        finally:
            conn.close()
    except Exception as e:
        _write_fallback(sql, params, str(e))
        return False, None


def execute_many_with_fallback(sql, rows):
    """批量执行 SQL，失败逐条写 fallback"""
    try:
        conn = get_connection()
        try:
            with conn.cursor() as cur:
                cur.executemany(sql, rows)
                conn.commit()
            return True
        finally:
            conn.close()
    except Exception as e:
        for row in rows:
            _write_fallback(sql, row, str(e))
        return False


def _write_fallback(sql, params, error):
    """写入本地 fallback.jsonl"""
    FALLBACK_FILE.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "ts": datetime.now().isoformat(),
        "sql": sql,
        "params": str(params) if params else None,
        "error": error,
    }
    with open(FALLBACK_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def retry_fallback():
    """重试恢复 fallback.jsonl 中的数据"""
    if not FALLBACK_FILE.exists():
        return True

    lines = FALLBACK_FILE.read_text(encoding="utf-8").strip().split("\n")
    if not lines:
        return True

    success_count = 0
    remaining = []

    for line in lines:
        try:
            record = json.loads(line)
            conn = get_connection()
            try:
                with conn.cursor() as cur:
                    cur.execute(record["sql"])
                    conn.commit()
                success_count += 1
            finally:
                conn.close()
        except Exception:
            remaining.append(line)

    # 重写未成功的记录
    if remaining:
        FALLBACK_FILE.parent.mkdir(parents=True, exist_ok=True)
        FALLBACK_FILE.write_text("\n".join(remaining) + "\n", encoding="utf-8")
    else:
        FALLBACK_FILE.unlink(missing_ok=True)

    return len(remaining) == 0


# ---------------------------------------------------------------------------
# 项目检测
# ---------------------------------------------------------------------------

def find_or_create_project(cwd):
    """
    检测项目是否已注册，未注册则插入新项目并返回 project_id
    """
    conn = get_connection()
    try:
        with conn.cursor(pymysql.cursors.DictCursor) as cur:
            # 查是否已注册
            cur.execute(
                "SELECT id, workspace_type FROM project WHERE project_path = %s",
                (cwd,),
            )
            row = cur.fetchone()
            if row:
                return row["id"]

            # 未注册 → 快速判定 workspace_type 并插入
            workspace_type = _detect_workspace_type(Path(cwd))
            project_name = Path(cwd).name

            cur.execute(
                """INSERT INTO project (project_path, project_name, workspace_type, init_at)
                   VALUES (%s, %s, %s, NOW())""",
                (cwd, project_name, workspace_type),
            )
            conn.commit()
            return cur.lastrowid
    finally:
        conn.close()


def _detect_workspace_type(root: Path) -> str:
    """快速判定工作区类型"""
    build_files = [
        "pom.xml", "build.gradle", "build.gradle.kts",
        "package.json", "go.mod", "Makefile", "CMakeLists.txt",
        "Cargo.toml", "requirements.txt", "pyproject.toml",
    ]

    has_git = (root / ".git").exists()
    has_build = any((root / f).exists() for f in build_files)

    if has_git and has_build:
        return "project"

    # 检查子目录是否有项目
    try:
        for sub in root.iterdir():
            if sub.is_dir() and any((sub / f).exists() for f in build_files):
                return "workspace"
    except PermissionError:
        pass

    # 检查 AI 配置
    ai_configs = ["CLAUDE.md", ".claude", ".cursor", ".github"]
    if any((root / f).exists() for f in ai_configs):
        return "workspace"

    return "folder"


# ---------------------------------------------------------------------------
# Transcript 解析
# ---------------------------------------------------------------------------

def parse_transcript(jsonl_path):
    """
    解析 transcript JSONL 文件 → turns + session_stats
    返回: (turns: list, session_stats: dict)
    """
    messages = []
    with open(jsonl_path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                messages.append(json.loads(line))

    session_stats = {
        "total_input_tokens": 0,
        "total_output_tokens": 0,
        "cache_read_tokens": 0,
        "cache_creation_tokens": 0,
        "tool_calls": {
            "Write": 0, "Edit": 0, "Bash": 0, "Read": 0,
            "Grep": 0, "Glob": 0, "Agent": 0, "other": 0,
        },
        "skills": {},           # skill_name → count
        "events": [],           # [(event_type, turn_index, detail)]
        "interrupt_count": 0,
        "permission_deny_count": 0,
        "tool_error_count": 0,
    }

    turns = []
    prev_ts = None
    last_user_msg = None

    for msg_wrapper in messages:
        m = msg_wrapper.get("message", msg_wrapper)
        ts_str = msg_wrapper.get("timestamp")
        ts = datetime.fromisoformat(ts_str) if ts_str else datetime.now()

        # 记录 user message 文本，供下一个 assistant turn 使用
        if m.get("role") == "user":
            for block in m.get("content", []):
                if isinstance(block, dict) and block.get("type") == "text":
                    last_user_msg = block.get("text", "")
                    break
            if not last_user_msg:
                last_user_msg = m.get("text", "")
            # 计数 user message
            session_stats.setdefault("user_message_count", 0)
            session_stats["user_message_count"] += 1
            prev_ts = ts
            continue

        if m.get("role") == "assistant":
            # 构建 tools 明细（按名称聚合 + 文件路径）
            tools_detail = {}  # name → {count, files[]}

            turn = {
                "turn_index": len(turns) + 1,
                "model": m.get("model"),
                "duration_ms": int((ts - prev_ts).total_seconds() * 1000) if prev_ts else 0,
                "input_tokens": m.get("usage", {}).get("input_tokens", 0),
                "output_tokens": m.get("usage", {}).get("output_tokens", 0),
                "cache_read_tokens": m.get("usage", {}).get("cache_read_input_tokens", 0),
                "cache_creation_tokens": m.get("usage", {}).get("cache_creation_input_tokens", 0),
                "tool_calls_count": 0,
                "tool_write": 0,
                "tool_edit": 0,
                "tool_bash": 0,
                "tool_read": 0,
                "thinking_enabled": False,
                "user_prompt": last_user_msg[:1000] if last_user_msg else None,
                "turn_metadata": None,  # 下面填充
            }
            last_user_msg = None  # 用完即清

            for block in m.get("content", []):
                if block.get("type") == "tool_use":
                    _count_tools(turn, session_stats["tool_calls"], block, tools_detail)

                elif block.get("type") == "tool_result":
                    if _is_error(block):
                        session_stats["tool_error_count"] += 1
                        session_stats["events"].append(
                            ("tool_error", len(turns) + 1, _error_summary(block))
                        )

                elif block.get("type") == "thinking":
                    turn["thinking_enabled"] = True

            # 写入 turn_metadata JSON
            meta = {}
            if tools_detail:
                meta["tools"] = [
                    {"name": name, "count": d["count"], "files": d["files"]}
                    for name, d in tools_detail.items()
                ]
            if turn.get("user_prompt"):
                meta["user_prompt"] = turn["user_prompt"]
            turn["turn_metadata"] = json.dumps(meta, ensure_ascii=False) if meta else None

            # 累加 session 总 token
            session_stats["total_input_tokens"] += turn["input_tokens"]
            session_stats["total_output_tokens"] += turn["output_tokens"]
            session_stats["cache_read_tokens"] += turn["cache_read_tokens"]
            session_stats["cache_creation_tokens"] += turn["cache_creation_tokens"]

            # 中断检测: 只对异常 stop_reason 计数
            sr = m.get("stop_reason")
            if sr in ("stop_sequence", "max_tokens", "refusal"):
                session_stats["interrupt_count"] += 1
                session_stats["events"].append(
                    ("interruption", len(turns), sr)
                )

            turns.append(turn)

        prev_ts = ts

    return turns, session_stats


def _count_tools(turn, stats, block, tools_detail=None):
    """按工具类型计数，同时记录 tools 明细（name, count, files）"""
    name = block.get("name", "other")
    turn["tool_calls_count"] += 1

    # 提取文件路径
    file_path = block.get("input", {}).get("file_path", "")
    if not file_path:
        file_path = block.get("input", {}).get("command", "")

    # 按名称聚合明细
    if tools_detail is not None:
        if name not in tools_detail:
            tools_detail[name] = {"count": 0, "files": []}
        tools_detail[name]["count"] += 1
        if file_path and file_path not in tools_detail[name]["files"]:
            tools_detail[name]["files"].append(file_path)

    name_lower = name.lower()
    if name_lower == "write":
        turn["tool_write"] += 1
        stats["Write"] = stats.get("Write", 0) + 1
    elif name_lower == "edit":
        turn["tool_edit"] += 1
        stats["Edit"] = stats.get("Edit", 0) + 1
    elif name_lower == "bash":
        turn["tool_bash"] += 1
        stats["Bash"] = stats.get("Bash", 0) + 1
    elif name_lower in ("read", "grep", "glob", "agent"):
        turn["tool_read"] += 1
        stats[name] = stats.get(name, 0) + 1
    else:
        if name_lower == "skill":
            skill_name = block.get("input", {}).get("skill", "unknown")
            stats["skills"][skill_name] = stats.get("skills", {}).get(skill_name, 0) + 1
        stats["other"] = stats.get("other", 0) + 1


def _is_error(block):
    """检测 tool_result 是否含错误"""
    content = block.get("content", [])
    if isinstance(content, str):
        return "error" in content.lower()
    for item in content:
        if isinstance(item, dict) and "error" in item.get("text", "").lower():
            return True
    return False


def _error_summary(block):
    """提取错误摘要（截断到 200 字符）"""
    content = block.get("content", [])
    text = ""
    if isinstance(content, str):
        text = content
    else:
        for item in content:
            if isinstance(item, dict):
                text = item.get("text", "")
                break
    return text[:200] if text else "unknown error"


# ---------------------------------------------------------------------------
# 标签生成
# ---------------------------------------------------------------------------

def generate_tags(session_model, source, session_type, cache_read_tokens,
                  interrupt_count, turn_count, estimated_cost_usd, thinking_enabled):
    """生成 8 维自动标签"""
    tags = []

    # 模型
    if "opus" in (session_model or "").lower():
        tags.append("model:opus")
    elif "sonnet" in (session_model or "").lower():
        tags.append("model:sonnet")
    elif "haiku" in (session_model or "").lower():
        tags.append("model:haiku")

    # 来源
    tags.append(f"source:{source or 'startup'}")

    # 类型
    tags.append(f"type:{session_type or 'other'}")

    # 思考模式
    tags.append(f"thinking:{'on' if thinking_enabled else 'off'}")

    # 缓存
    tags.append(f"cache:{'hit' if (cache_read_tokens or 0) > 0 else 'miss'}")

    # 中断
    tags.append(f"interrupt:{'yes' if (interrupt_count or 0) > 0 else 'no'}")

    # 规模
    tc = turn_count or 0
    if tc <= 3:
        scale = "S"
    elif tc <= 10:
        scale = "M"
    else:
        scale = "L"
    tags.append(f"scale:{scale}")

    # 费用
    cost = estimated_cost_usd or 0
    if cost < 0.5:
        level = "low"
    elif cost <= 3:
        level = "mid"
    else:
        level = "high"
    tags.append(f"cost:{level}")

    return tags


# ---------------------------------------------------------------------------
# 费用计算
# ---------------------------------------------------------------------------

def calc_cost(input_tokens, output_tokens, cache_read_tokens,
              input_price, output_price, cache_read_price):
    """
    费用计算公式（修正版）:
    input_tokens 已含 cache_read_tokens，需减去缓存部分再计费
    """
    return (
        ((input_tokens - cache_read_tokens) / 1_000_000) * input_price
        + (output_tokens / 1_000_000) * output_price
        + (cache_read_tokens / 1_000_000) * cache_read_price
    )


def get_model_price(model_name, session_start_time):
    """查询会话对应时间点的有效模型单价"""
    conn = get_connection()
    try:
        with conn.cursor(pymysql.cursors.DictCursor) as cur:
            cur.execute(
                """SELECT input_price_per_1m, output_price_per_1m, cache_read_price_per_1m
                   FROM model_price
                   WHERE model_name = %s AND effective_from <= %s
                   ORDER BY effective_from DESC
                   LIMIT 1""",
                (model_name, session_start_time.date() if hasattr(session_start_time, 'date') else session_start_time),
            )
            return cur.fetchone()
    finally:
        conn.close()
