#!/usr/bin/env python3
"""
TalosBrain 插件界面术语汉化 — 重跑脚本（可选工具）
==================================================
用途：talos-brain 插件的界面文案默认使用「免疫 / 灵魂核 / 水熊虫 / 罗盘」等仿生隐喻词。
      本脚本把界面隐喻词替换为国内软件圈常用术语（仪表盘 / 健康分 / 待办泳道 / 冷备 等），
      并保留「屈原」AI 伴侣人格名。

      由于插件以预编译 main.js 分发（源码单独保留），每次更新插件都会覆盖汉化，
      重新运行本脚本即可一键恢复，全程约 10 秒。

原理：对 main.js 中的中文做「\\uXXXX 转义形态（大小写不敏感）+ 原生 UTF-8 形态」双轨有序替换，
      只改显示文案；CLI 命令参数、数据契约 key、路径判断等承重墙一律不动。
      已是汉化版时自动跳过（幂等）；每次执行前自动带时间戳备份，支持一键回滚。

用法（在任意位置运行均可，自动发现库目录）：
    python3 scripts/reapply_plugin_terms.py                # 自动向上查找 / 回退 ~/TalosBrain
    python3 scripts/reapply_plugin_terms.py --vault ~/TalosBrain
回滚：
    cp main.js.bak-<时间戳>-termswap main.js               # 备份在插件目录内
"""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

# ---------- 有序替换规则（长复合词在前；新词条往列表尾部追加即可） ----------
RULES = [
    ("外脑总控舱", "总控台"),
    ("外脑控制舱", "总控台"),
    ("跳转至外脑总控仪表舱", "跳转至总控台仪表盘"),
    ("打开外脑总控 Bento 仪表舱", "打开总控台仪表盘"),
    ("外脑总控", "总控台"),
    ("六维免疫罗盘", "六维健康扫描"),
    ("免疫罗盘", "健康扫描"),
    ("免疫健康分", "健康分"),
    ("全库免疫得分", "全库健康得分"),
    ("六维免疫诊断", "六维健康诊断"),
    ("全库免疫体检", "全库体检"),
    ("系统免疫总览", "系统健康总览"),
    ("免疫", "健康"),
    ("夜间睡眠代谢", "夜间整理"),
    ("睡眠代谢", "夜间整理"),
    ("睡眠聚类草案", "夜间聚类草案"),
    ("睡眠提案", "整理提案"),
    ("睡眠草案", "整理草案"),
    ("梦境提案", "整理提案"),
    ("梦境草案", "整理草案"),
    ("梦境", "整理"),
    ("做梦", "整理"),
    ("当前水熊虫冷藏", "当前冷备"),
    ("水熊虫韧性休眠", "冷备归档"),
    ("水熊虫休眠", "冷备归档"),
    ("水熊虫冻存", "冷备快照"),
    ("水熊虫冷藏", "转入冷备"),
    ("屈原每日心跳简报", "屈原每日晨报"),
    ("屈原每日心跳", "屈原每日晨报"),
    ("待拍板审批", "待审批"),
    ("待拍板", "待审批"),
    ("审阅拍板", "进入审批"),
    ("Enter 拍板", "Enter 审批"),
    ("分诊", "分流"),
    ("待处理队列", "待办队列"),
    ("身份与灵魂核", "核心身份档案"),
    ("灵魂不可变锁", "防篡改哈希锁"),
    ("灵魂哈希锁", "防篡改哈希锁"),
    ("灵魂锁", "防篡改锁"),
    ("灵魂文件", "人格文件"),
    ("象群记忆流", "记忆候选流"),
    ("象群记忆碎片", "记忆候选碎片"),
]
MANIFEST_RULES = [("Bento 免疫仪表舱", "Bento 健康仪表盘")]

# ---------- 承重墙（替换后必须仍然存在，为 0 说明误伤，立即报警） ----------
LOAD_BEARING = ["System/灵魂", "path:System/灵魂", "个人大外脑"]

OLD_TERM_KEYS = ["免疫", "罗盘", "象群", "水熊虫", "心跳", "梦境", "拍板", "分诊", "外脑总控", "睡眠代谢"]


def esc_upper(s: str) -> str:
    return "".join(c if ord(c) < 128 else "\\u%04X" % ord(c) for c in s)


def decode(s: str) -> str:
    return re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m.group(1), 16)), s)


def find_plugin_dir(explicit: str | None) -> Path | None:
    """依次：--vault 指定 → 当前目录向上查找 → 默认安装目录 ~/TalosBrain。"""
    candidates: list[Path] = []
    if explicit:
        candidates.append(Path(explicit).expanduser())
    else:
        candidates += [Path.cwd(), *Path.cwd().resolve().parents]
        candidates.append(Path.home() / "TalosBrain")
    for base in candidates:
        p = base / ".obsidian" / "plugins" / "talos-brain"
        if (p / "main.js").exists():
            return p
    return None


def main() -> int:
    ap = argparse.ArgumentParser(description="TalosBrain 插件界面术语汉化（可选工具）")
    ap.add_argument("--vault", help="库根目录（默认自动发现，回退 ~/TalosBrain）")
    args = ap.parse_args()

    plugin = find_plugin_dir(args.vault)
    if not plugin:
        print("✗ 未找到 .obsidian/plugins/talos-brain/main.js（可用 --vault 指定库根目录）")
        return 1
    main_js = plugin / "main.js"
    manifest = plugin / "manifest.json"

    src = main_js.read_text(encoding="utf-8")
    leftovers_before = {t: decode(src).count(t) for t in OLD_TERM_KEYS}
    if not any(leftovers_before.values()):
        print("✓ 当前 main.js 已是汉化版，无需处理。")
        return 0

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    bak = main_js.with_name(f"main.js.bak-{stamp}-termswap")
    shutil.copy2(main_js, bak)
    print(f"✓ 已备份: {bak.name}")

    total = 0
    for old, new in RULES:
        pat = re.compile(re.escape(esc_upper(old)), re.IGNORECASE)
        src, n_esc = pat.subn(lambda m, n=esc_upper(new): n, src)
        n_raw = src.count(old)
        src = src.replace(old, new)
        total += n_esc + n_raw
        if n_esc + n_raw == 0:
            print(f"  · 未命中（新版本可能已改文案）: {old} → {new}")
    print(f"✓ main.js 替换 {total} 处")

    if manifest.exists():
        mtext = manifest.read_text(encoding="utf-8")
        m2 = mtext
        for old, new in MANIFEST_RULES:
            m2 = m2.replace(old, new)
        if m2 != mtext:
            manifest.write_text(m2, encoding="utf-8")
            print("✓ manifest.json 描述已同步")
        shutil.copy2(manifest, manifest.with_name(f"manifest.json.bak-{stamp}-termswap"))

    main_js.write_text(src, encoding="utf-8")

    dec = decode(main_js.read_text(encoding="utf-8"))
    residue = {t: dec.count(t) for t in OLD_TERM_KEYS}
    print("=== 旧词残留（应全为 0；非 0 = 新版本文案有变，把新词补进 RULES 再跑一次）===")
    print("  " + "  ".join(f"{k}:{v}" for k, v in residue.items()))
    walls = {k: dec.count(k) for k in LOAD_BEARING}
    print("=== 承重墙（必须 > 0）===")
    print("  " + "  ".join(f"{k}:{v}" for k, v in walls.items()))
    if any(v == 0 for v in walls.values()):
        print("✗ 承重墙被误伤！立即回滚：")
        print(f"  cp {bak} {main_js}")
        return 1

    node = shutil.which("node")
    if node:
        r = subprocess.run([node, "--check", str(main_js)], capture_output=True, text=True)
        if r.returncode != 0:
            print(f"✗ 语法校验失败！立即回滚：\n  cp {bak} {main_js}")
            return 1
        print("✓ node --check 语法校验通过")

    print("\n完成。请重载插件生效：Cmd/Ctrl+P →「重新加载应用」（Reload app without saving）。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
