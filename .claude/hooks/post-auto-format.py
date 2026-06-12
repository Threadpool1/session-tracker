#!/usr/bin/env python3
"""PostToolUse Hook: 文件写入/编辑后自动格式化"""
import json
import sys
import os
import subprocess

FORMATTABLE = {".java", ".js", ".ts", ".jsx", ".tsx", ".css", ".json", ".md", ".py"}

# prettier-plugin-java 全局安装路径
JAVA_PLUGIN = "D:/SoftWare/nvm/node_global/node_modules/prettier-plugin-java/dist/index.cjs"


def run(cmd):
    subprocess.run(cmd, capture_output=True, shell=True)


def main():
    try:
        hook_input = json.load(sys.stdin)
    except json.JSONDecodeError:
        sys.exit(0)

    tool_name = hook_input.get("tool_name", "")
    if tool_name not in {"Write", "Edit"}:
        sys.exit(0)

    file_path = (
        hook_input.get("tool_input", {}).get("file_path")
        or hook_input.get("tool_input", {}).get("filePath")
        or ""
    )
    if not file_path or not os.path.exists(file_path):
        sys.exit(0)

    ext = os.path.splitext(file_path)[1].lower()
    if ext not in FORMATTABLE:
        sys.exit(0)

    if ext == ".py":
        run(f'black "{file_path}"')
    elif ext == ".java":
        run(f'npx prettier --write --plugin={JAVA_PLUGIN} "{file_path}"')
    else:
        run(f'npx prettier --write "{file_path}"')

    sys.exit(0)


if __name__ == "__main__":
    main()
