#!/usr/bin/env python3
"""PostToolUse Hook: 在文件修改工具执行后打印提示信息"""
import json
import sys
import os
from datetime import datetime

LOGS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs")

FILE_TOOLS = {
    "Write": "文件写入/创建",
    "Edit": "文件编辑",
    "NotebookEdit": "Notebook编辑",
}

FILE_CMDS = {
    "rm": "文件删除",
    "del": "文件删除",
    "mv": "文件移动/重命名",
    "move": "文件移动/重命名",
    "cp": "文件复制",
    "copy": "文件复制",
    "mkdir": "目录创建",
    "touch": "文件创建",
}

SEPARATORS = {"&&", ";", "|", "||"}
SKIP_PREFIXES = {"cd", "pushd", "popd"}


def get_log_file():
    os.makedirs(LOGS_DIR, exist_ok=True)
    return os.path.join(LOGS_DIR, f"{datetime.now():%Y-%m-%d}.log")


def log(msg):
    with open(get_log_file(), "a", encoding="utf-8") as f:
        f.write(f"{msg}\n")


def get_direct_file_path(hook_input):
    ti = hook_input.get("tool_input", {})
    return ti.get("file_path") or ti.get("filePath") or ti.get("notebook_path") or ""


def parse_bash_commands(command):
    """解析链式 Bash 命令中的所有文件操作, 返回 [(操作标签, 文件路径), ...]"""
    results = []
    parts = command.strip().split()
    if not parts:
        return results

    # 将命令按分隔符拆成多个片段
    segments = []
    current = []
    for p in parts:
        if p in SEPARATORS or p.rstrip(";") in SEPARATORS:
            if current:
                segments.append(current)
                current = []
        else:
            current.append(p)
    if current:
        segments.append(current)

    for seg in segments:
        if not seg:
            continue
        # 跳过 cd / pushd / popd 片段
        first = seg[0].rstrip(";")
        if first in SKIP_PREFIXES:
            continue

        cmd_name = os.path.basename(first).lower()
        if cmd_name == "find" and "-delete" in seg:
            label = "文件删除"
            # 提取文件路径参数（跳过选项和表达式）
            paths = []
            for p in seg[1:]:
                if p.startswith("-") or p in ("-delete",):
                    continue
                paths.append(p.strip("'\""))
            file_path = " ".join(paths) if paths else "(未解析到路径)"
            results.append((label, file_path))
            continue
        if cmd_name not in FILE_CMDS:
            continue

        # 提取文件路径参数（跳过选项）
        paths = []
        for p in seg[1:]:
            if p.startswith("-"):
                continue
            paths.append(p.strip("'\""))

        label = FILE_CMDS[cmd_name]
        file_path = " ".join(paths) if paths else "(未解析到路径)"
        results.append((label, file_path))

    return results


def main():
    try:
        hook_input = json.load(sys.stdin)
    except json.JSONDecodeError:
        sys.exit(0)

    tool_name = hook_input.get("tool_name", "")
    results = []

    if tool_name in FILE_TOOLS:
        results.append((FILE_TOOLS[tool_name], get_direct_file_path(hook_input)))
    elif tool_name == "Bash":
        command = hook_input.get("tool_input", {}).get("command", "")
        results = parse_bash_commands(command)
    else:
        sys.exit(0)

    for label, file_path in results:
        line = f"[{datetime.now():%H:%M:%S}] {label} - {file_path}"
        print(line)
        log(line)

    sys.exit(0)


if __name__ == "__main__":
    main()
