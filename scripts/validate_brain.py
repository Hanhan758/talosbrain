#!/usr/bin/env python3
"""TalosBrain v1 仓库完整性与脱敏安全校验脚本（零外部依赖）。"""

from __future__ import annotations

import re
import sys
from pathlib import Path

REQUIRED_ROOT_FILES = [
    "README.md",
    "START-HERE.md",
    "LICENSE",
    ".gitignore",
    "workflows/AGENTS.md",
    "workflows/PROMPTS.md",
    "scripts/init_brain.py",
    "scripts/validate_brain.py",
    ".github/ISSUE_TEMPLATE/unlock-checkin.yml",
    ".github/ISSUE_TEMPLATE/contribution.yml",
]

REQUIRED_VAULT_PATHS = [
    "DIRECTORY-SPEC.md",
    "00-收件箱/欢迎来到你的第二外脑.md",
    "01-项目/示例-我的第一个星链项目.md",
    "02-领域与知识/README.md",
    "03-复盘与洞察/README.md",
    "99-模板/笔记模板.md",
    "99-模板/项目卡模板.md",
    "99-模板/复盘模板.md",
]

LEAK_PATTERNS = [
    re.compile(r"/Users/[A-Za-z0-9._-]+/"),
    re.compile(r"C:\\Users\\[A-Za-z0-9._-]+\\"),
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"sk-[A-Za-z0-9]{20,}"),
    re.compile(r"sanctum\.ontos"),
]


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    repo_root = Path(__file__).resolve().parent.parent
    errors: list[str] = []

    for rel in REQUIRED_ROOT_FILES:
        if not (repo_root / rel).is_file():
            errors.append(f"缺少必需文件：{rel}")

    vault_dir = repo_root / "vault-template"
    for rel in REQUIRED_VAULT_PATHS:
        if not (vault_dir / rel).is_file():
            errors.append(f"缺少模板文件：vault-template/{rel}")

    checked_files = 0
    for path in repo_root.rglob("*"):
        if not path.is_file() or ".git" in path.parts:
            continue
        if path.name == "validate_brain.py":
            continue
        if path.suffix.lower() not in {".md", ".py", ".yml", ".yaml", ".json", ".txt", ""}:
            continue
        checked_files += 1
        text = path.read_text(encoding="utf-8", errors="ignore")
        for pat in LEAK_PATTERNS:
            if pat.search(text):
                errors.append(f"检测到敏感模式 {pat.pattern}：{path.relative_to(repo_root)}")

    if errors:
        for err in errors:
            print(f"[FAIL] {err}", file=sys.stderr)
        return 1

    print(
        f"[OK] TalosBrain v1 校验通过：核心文件={len(REQUIRED_ROOT_FILES)} · "
        f"模板文件={len(REQUIRED_VAULT_PATHS)} · 脱敏扫描={checked_files} 文件（0 泄露）。"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
