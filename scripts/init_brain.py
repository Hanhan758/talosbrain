#!/usr/bin/env python3
"""TalosBrain v1 跨平台一键建库脚本（零外部依赖，兼容 macOS / Windows / Linux）。"""

from __future__ import annotations

import argparse
import datetime as dt
import shutil
import sys
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="初始化一个干净的 TalosBrain v1 个人第二外脑目录。"
    )
    parser.add_argument(
        "--target",
        required=True,
        help="目标外脑文件夹路径（例如 ~/MyBrain 或 D:\\MyBrain）",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="若目标目录已存在但为空时允许初始化；非空目录仍拒绝覆盖已有文件",
    )
    return parser.parse_args()


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    args = parse_args()
    repo_root = Path(__file__).resolve().parent.parent
    template_dir = repo_root / "vault-template"
    agents_file = repo_root / "workflows" / "AGENTS.md"
    start_here = repo_root / "START-HERE.md"

    if not template_dir.is_dir():
        print(f"[ERROR] 未找到模板目录：{template_dir}", file=sys.stderr)
        return 1

    target = Path(args.target).expanduser().resolve()
    if target.exists():
        if not target.is_dir():
            print(f"[ERROR] 目标路径已存在且不是目录：{target}", file=sys.stderr)
            return 1
        existing_items = list(target.iterdir())
        if existing_items:
            print(
                f"[ERROR] 目标目录非空，为防止覆盖个人数据已中止：{target}",
                file=sys.stderr,
            )
            return 1
        if not args.force:
            print(
                f"[ERROR] 目标目录已存在（空目录），如需在此目录初始化请加 --force：{target}",
                file=sys.stderr,
            )
            return 1
    else:
        target.mkdir(parents=True, exist_ok=True)

    # 复制模板目录内容
    for item in template_dir.iterdir():
        dest = target / item.name
        if item.is_dir():
            shutil.copytree(item, dest)
        else:
            shutil.copy2(item, dest)

    # 复制通用 AI 协作协议与入门指南到外脑根目录
    if agents_file.is_file():
        shutil.copy2(agents_file, target / "AGENTS.md")
    if start_here.is_file():
        shutil.copy2(start_here, target / "START-HERE.md")

    # 生成当天初始化记录笔记
    today = dt.date.today().isoformat()
    first_note = target / "00-收件箱" / f"{today}-建库初始化打卡.md"
    first_note.write_text(
        f"""---
title: TalosBrain 建库初始化打卡
created: {today}
status: inbox
tags:
  - talosbrain
  - 打卡
---

# TalosBrain 建库初始化打卡

- **建库日期**：{today}
- **我的第 1 条想法**：（在这里写下你今天最想记录或折腾的一件事）
- **实测体验 / 卡点**：（跑完后可以把这段复制到 GitHub Issue 打卡，推进解锁进度 +1）
""",
        encoding="utf-8",
    )

    print(f"[OK] TalosBrain v1 外脑初始化完成：{target}")
    print("下一步：")
    print("  1. 用 Obsidian「打开本地仓库」选择上述目录；")
    print("  2. 按目录内的 START-HERE.md 跑通写笔记与检索闭环；")
    print("  3. 提交实测打卡 Issue（starlink:unlock）推进解锁进度 +1！")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
