#!/usr/bin/env python3
"""
异步 Project Init 脚本
由 session-start.py 通过 Popen pythonw 调用，不阻塞 Hook
扫描目录/Git/构建文件，更新 project 表的详细信息
"""
import json
import os
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from db_utils import get_connection


def main():
    if len(sys.argv) < 3:
        return
    project_id = int(sys.argv[1])
    cwd = sys.argv[2]
    root = Path(cwd)

    info = {}
    info["project_id"] = project_id

    # ---- Git 信息 ----
    try:
        r = subprocess.run(
            ["git", "remote", "get-url", "origin"],
            capture_output=True, text=True, timeout=5, cwd=cwd,
        )
        if r.returncode == 0 and r.stdout.strip():
            info["git_remote"] = r.stdout.strip()
    except Exception:
        pass
    try:
        r = subprocess.run(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
            capture_output=True, text=True, timeout=5, cwd=cwd,
        )
        if r.returncode == 0 and r.stdout.strip():
            info["default_branch"] = r.stdout.strip()
    except Exception:
        pass

    # ---- 构建工具 & 语言 ----
    build_tool = None
    primary_language = None
    framework = None

    if (root / "pom.xml").exists():
        build_tool = "Maven"
        primary_language = "Java"
        try:
            content = (root / "pom.xml").read_text(encoding="utf-8")[:5000]
            if "spring-boot" in content:
                framework = "Spring Boot"
            elif "springframework" in content:
                framework = "Spring"
        except Exception:
            pass

    elif (root / "build.gradle").exists() or (root / "build.gradle.kts").exists():
        build_tool = "Gradle"
        primary_language = "Java"

    elif (root / "package.json").exists():
        build_tool = "npm"
        try:
            pkg = json.loads((root / "package.json").read_text(encoding="utf-8"))
            deps = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}
            if "vue" in deps:
                framework = "Vue"
                primary_language = "JavaScript/TypeScript"
            elif "react" in deps:
                framework = "React"
                primary_language = "JavaScript/TypeScript"
            elif "next" in deps:
                framework = "Next.js"
                primary_language = "JavaScript/TypeScript"
        except Exception:
            primary_language = "JavaScript"

    elif (root / "go.mod").exists():
        build_tool = "Go Modules"
        primary_language = "Go"

    elif (root / "requirements.txt").exists() or (root / "pyproject.toml").exists():
        build_tool = "pip"
        primary_language = "Python"
        try:
            req = (root / "requirements.txt").read_text(encoding="utf-8")
            if "fastapi" in req:
                framework = "FastAPI"
            elif "django" in req:
                framework = "Django"
            elif "flask" in req:
                framework = "Flask"
        except Exception:
            pass

    # ---- 前端/后端判定 ----
    has_frontend = False
    has_backend = False
    frontend_indicators = [
        "vue", "react", "angular", "next", "nuxt", "svelte",
        "vite.config", "index.html",
    ]
    backend_indicators = [
        "pom.xml", "build.gradle", "go.mod",
        "requirements.txt", "pyproject.toml", "Cargo.toml",
    ]
    has_frontend = any((root / f).exists() for f in frontend_indicators)
    has_backend = any((root / f).exists() for f in backend_indicators)

    # ---- 文件统计 ----
    code_exts = {".java", ".py", ".js", ".ts", ".tsx", ".jsx", ".go", ".rs", ".vue", ".css"}
    total_files = 0
    code_files = 0
    try:
        for f in root.rglob("*"):
            if f.is_file() and ".git" not in f.parts and "node_modules" not in f.parts:
                total_files += 1
                if f.suffix in code_exts:
                    code_files += 1
    except Exception:
        pass

    # ---- 模块发现 ----
    modules = []
    try:
        for sub in root.iterdir():
            if sub.is_dir() and sub.name not in (".git", "node_modules", "__pycache__", ".venv", "venv", "target"):
                has_build = any(
                    (sub / f).exists()
                    for f in ["pom.xml", "build.gradle", "package.json", "go.mod"]
                )
                if has_build:
                    mod_type = "backend"
                    if (sub / "package.json").exists():
                        mod_type = "frontend"
                    modules.append({"name": sub.name, "path": str(sub), "type": mod_type})
    except Exception:
        pass

    # ---- 写入 DB ----
    info.update({
        "primary_language": primary_language,
        "build_tool": build_tool,
        "framework": framework,
        "has_frontend": 1 if has_frontend else 0,
        "has_backend": 1 if has_backend else 0,
        "total_files": total_files,
        "code_files": code_files,
        "module_count": len(modules),
        "modules_summary": json.dumps(modules, ensure_ascii=False) if modules else None,
    })

    try:
        conn = get_connection()
        with conn.cursor() as cur:
            cur.execute(
                """UPDATE project SET
                   git_remote=%s, default_branch=%s,
                   primary_language=%s, build_tool=%s, framework=%s,
                   has_frontend=%s, has_backend=%s,
                   total_files=%s, code_files=%s,
                   module_count=%s, modules_summary=%s
                   WHERE id=%s""",
                (
                    info.get("git_remote"), info.get("default_branch"),
                    primary_language, build_tool, framework,
                    info.get("has_frontend"), info.get("has_backend"),
                    total_files, code_files,
                    len(modules), json.dumps(modules, ensure_ascii=False) if modules else None,
                    project_id,
                ),
            )
            conn.commit()
        conn.close()
    except Exception:
        pass


if __name__ == "__main__":
    main()
