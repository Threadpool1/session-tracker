#!/usr/bin/env python3
"""
SessionStart Hook — 会话开始时写入 session(pending)
部署: .claude/hooks/session-start.py
超时: 5s
"""
import json
import os
import subprocess
import sys
from datetime import datetime

# 确保可以 import 同目录的 db_utils
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from db_utils import get_connection, find_or_create_project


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

    cwd = data.get("cwd", os.getcwd())
    model = data.get("model", "")
    source = data.get("source", "startup")
    permission_mode = data.get("permission_mode", "")
    transcript_path = data.get("transcript_path", "")
    start_time = datetime.now()

    try:
        conn = get_connection()
    except Exception:
        return  # DB 连不上，静默退出，不阻塞 Claude

    try:
        # 1. 检测/注册 project
        project_id = find_or_create_project(cwd)

        # 2. INSERT session (status=pending)
        with conn.cursor() as cur:
            cur.execute(
                """INSERT INTO session
                   (session_id, project_id, status, model, source,
                    permission_mode, start_time, transcript_path)
                   VALUES (%s,%s,'pending',%s,%s, %s,%s,%s)""",
                (session_id, project_id, model, source,
                 permission_mode, start_time, transcript_path),
            )
            conn.commit()

        # 3. 如果是新项目（init_at 很近），异步执行 Init 扫描
        _maybe_async_init(conn, project_id, cwd)

    except Exception:
        pass  # 任何异常都不阻塞 Claude
    finally:
        try:
            conn.close()
        except Exception:
            pass


def _maybe_async_init(conn, project_id, cwd):
    """如果项目刚创建（init_at 在 5 秒内），异步执行深度扫描"""
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT init_at, workspace_type FROM project WHERE id = %s",
                (project_id,),
            )
            row = cur.fetchone()
            if not row:
                return

            init_at = row[0]
            workspace_type = row[1]

            # 仅对 project 类型且刚刚 init 的触发异步扫描
            if workspace_type != "project":
                return
            if init_at and (datetime.now() - init_at).total_seconds() > 5:
                return

    except Exception:
        return

    # 异步执行 project-init（Popen pythonw，不阻塞）
    try:
        init_script = os.path.join(SCRIPT_DIR, "_project_init.py")
        if os.path.exists(init_script):
            subprocess.Popen(
                ["pythonw", init_script, str(project_id), cwd],
                creationflags=subprocess.CREATE_NO_WINDOW
                if sys.platform == "win32" else 0,
            )
    except Exception:
        pass


if __name__ == "__main__":
    main()
