#!/usr/bin/env python3
"""TalosBrain 通用部署包（Release Bundle）打包器（纯 Python 标准库）。

安全与发布边界：
1. 仅打包公开/获准产物：8 大标准空白目录 + 通用协议 + System 通用仿生引擎 + 插件编译产物（dist/）
2. 严禁带入私人笔记、System/Identity、System/灵魂、System/launchd、插件源码、本机绝对路径或凭据
3. 自动生成 .tar.gz（macOS/Linux）、.zip（Windows）与 SHA256SUMS.txt
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import tarfile
import tempfile
import zipfile
from datetime import datetime
from pathlib import Path
from typing import List

CORE_DIRS = [
    "00-收件箱",
    "01-日志",
    "02-洞察",
    "03-素材",
    "04-项目",
    "05-归档",
    "06-输出",
    "07-模板",
]

PLUGIN_DIST_FILES = ["manifest.json", "main.js", "styles.css"]

ENGINE_ALLOWED_SUBDIRS = [
    Path("System") / "organs",
    Path("System") / "contracts",
    Path("System") / "guides",
    Path("System") / "computations",
]

FORBIDDEN_DIR_NAMES = {"__pycache__", ".git", ".pytest_cache", ".mypy_cache", "Identity", "灵魂", "launchd"}
FORBIDDEN_FILE_NAMES = {".DS_Store", ".env", ".env.local"}

DEFAULT_PLUGIN_DATA = {
    "settingsSchemaVersion": 1,
    "openHomeOnStartup": True,
    "showDockQuyuanCapsule": False,
    "voiceEnabled": False,
    "claudianPreferAutoContext": False,
}

GENERIC_AGENTS_MD = """# TalosBrain 个人第二外脑协作协议

你正在协作的是用户的本地个人知识库（TalosBrain）。请遵守以下约定：

1. **所有新灵感与未整理碎片优先写入 `00-收件箱/`**，不要替用户擅自删除任何已有笔记。
2. **先检索再回答**：如果本地已启用 `talos-brain` MCP 或 `bin/talos-brain`，优先检索本库已有笔记与 `System/Identity/` 用户档案，不编造不存在的记录。
3. **8 大标准目录分工**：
   - `00-收件箱/`：临时灵感、待办与未整理碎片
   - `01-日志/`：每日流水与周/月复盘
   - `02-洞察/`：跨项目提炼的长期方法论与认知
   - `03-素材/`：参考文章、案例与原材料
   - `04-项目/`：进行中的明确目标与项目卡
   - `05-归档/`：已完成项目与历史备份
   - `06-输出/`：成品文章、脚本与对外分享稿
   - `07-模板/`：标准笔记与项目卡模板
4. **隐私与安全**：严禁把用户的私人笔记或本地路径上传到任何未授权外部服务。
"""


def _copy_clean_tree(src: Path, dst: Path) -> None:
    if not src.exists():
        return
    dst.mkdir(parents=True, exist_ok=True)
    for item in src.iterdir():
        if item.name in FORBIDDEN_DIR_NAMES or item.name in FORBIDDEN_FILE_NAMES:
            continue
        if item.suffix in (".pyc", ".pyo"):
            continue
        target = dst / item.name
        if item.is_dir():
            _copy_clean_tree(item, target)
        elif item.is_file():
            shutil.copy2(item, target)


def _write_generic_templates(bundle_root: Path, repo_root: Path) -> None:
    for d in CORE_DIRS:
        (bundle_root / d).mkdir(parents=True, exist_ok=True)
    (bundle_root / "System" / "Identity").mkdir(parents=True, exist_ok=True)

    (bundle_root / "00-收件箱" / "欢迎来到你的TalosBrain.md").write_text(
        "# 欢迎来到你的 TalosBrain 个人第二外脑\n\n"
        "- 所有临时想法与碎片，先无脑放进 `00-收件箱/`。\n"
        "- 打开 Obsidian 后，在「设置 → 第三方插件」关闭安全模式并启用 **TalosBrain** 即可看到 Bento 仪表舱。\n",
        encoding="utf-8",
    )
    (bundle_root / "07-模板" / "项目卡模板.md").write_text(
        "---\ntype: project\nstatus: active\n---\n\n# 项目名称\n\n## 目标\n\n## 下一步最小动作\n- [ ] \n",
        encoding="utf-8",
    )
    (bundle_root / "07-模板" / "复盘模板.md").write_text(
        "---\ntype: review\n---\n\n# 周复盘\n\n## 本周做成的 3 件事\n1. \n\n## 卡点与教训\n- \n\n## 下周最重要的一件事\n- \n",
        encoding="utf-8",
    )
    (bundle_root / "System" / "Identity" / "README.md").write_text(
        "# 个人身份档案区\n\n此目录用于存放你自己的外脑使用偏好与称呼（`user-profile.md`），升级时绝不会被覆盖。\n",
        encoding="utf-8",
    )

    (bundle_root / "AGENTS.md").write_text(GENERIC_AGENTS_MD, encoding="utf-8")
    prompts_src = repo_root / "workflows" / "PROMPTS.md"
    if prompts_src.is_file():
        shutil.copy2(prompts_src, bundle_root / "PROMPTS.md")


def _sanitize_staged_paths(bundle_root: Path) -> int:
    """在暂存包中将本机绝对用户路径（/Users/<name>/）脱敏为 ~/，不改动本机源文件。"""
    abs_path_re = re.compile(r"/Users/[A-Za-z0-9._-]+/")
    replaced_files = 0
    for p in bundle_root.rglob("*"):
        if p.is_file() and p.suffix in (".md", ".py", ".json", ".toml", ".txt") and p.name != "main.js":
            try:
                text = p.read_text(encoding="utf-8", errors="ignore")
                if abs_path_re.search(text):
                    p.write_text(abs_path_re.sub("~/", text), encoding="utf-8")
                    replaced_files += 1
            except Exception:
                pass
    return replaced_files


def _audit_bundle_sanitization(bundle_root: Path) -> List[str]:
    """打包前脱敏自检：禁止私人目录、绝对本机路径或私密文件混入公开包。"""
    violations: List[str] = []
    abs_path_re = re.compile(r"/Users/[A-Za-z0-9._-]+/")

    for p in bundle_root.rglob("*"):
        rel = p.relative_to(bundle_root)
        if any(part in ("Identity", "灵魂", "launchd", ".git") for part in rel.parts):
            if str(rel) != "System/Identity" and str(rel) != "System/Identity/README.md":
                violations.append(f"禁止打包私人目录文件: {rel}")
        if p.name in FORBIDDEN_FILE_NAMES:
            violations.append(f"禁止打包系统/环境文件: {rel}")
        if p.is_file() and p.suffix in (".md", ".py", ".json", ".toml", ".txt") and p.name != "main.js":
            try:
                text = p.read_text(encoding="utf-8", errors="ignore")
                if abs_path_re.search(text):
                    violations.append(f"检测到本机绝对路径残留: {rel}")
            except Exception:
                pass
    return violations


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def build_bundle(
    version: str,
    repo_root: Path,
    engine_src: Path,
    plugin_dist: Path,
    output_dir: Path,
) -> dict:
    ver = version if version.startswith("v") else f"v{version}"
    output_dir.mkdir(parents=True, exist_ok=True)

    # 校验插件构建产物存在
    for fname in PLUGIN_DIST_FILES:
        if not (plugin_dist / fname).is_file():
            raise FileNotFoundError(f"缺少插件编译产物：{plugin_dist / fname}")

    with tempfile.TemporaryDirectory(prefix="talosbrain-build-") as td:
        stage_parent = Path(td)
        bundle_folder_name = f"talosbrain-bundle-{ver}"
        bundle_root = stage_parent / bundle_folder_name
        bundle_root.mkdir(parents=True, exist_ok=True)

        # 1. 写入 8 大标准目录与通用协议
        _write_generic_templates(bundle_root, repo_root)

        # 2. 复制纯通用仿生引擎（bin/talos-brain + System/organs|contracts|guides）
        bin_entry = engine_src / "bin" / "talos-brain"
        if not bin_entry.is_file():
            raise FileNotFoundError(f"缺少引擎入口：{bin_entry}")
        (bundle_root / "bin").mkdir(parents=True, exist_ok=True)
        shutil.copy2(bin_entry, bundle_root / "bin" / "talos-brain")
        os.chmod(bundle_root / "bin" / "talos-brain", 0o755)

        for rel in ENGINE_ALLOWED_SUBDIRS:
            src_sub = engine_src / rel
            if src_sub.exists():
                _copy_clean_tree(src_sub, bundle_root / rel)

        for extra_file in (Path("System") / "_README.md", Path("pyproject.toml"), Path(".gitignore")):
            src_ef = engine_src / extra_file
            if src_ef.is_file():
                dst_ef = bundle_root / extra_file
                dst_ef.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src_ef, dst_ef)

        # 3. 复制预编译插件产物（绝不复制插件源码）并写入通用脱敏默认 data.json
        plugin_dst = bundle_root / ".obsidian" / "plugins" / "talos-brain"
        plugin_dst.mkdir(parents=True, exist_ok=True)
        for fname in PLUGIN_DIST_FILES:
            shutil.copy2(plugin_dist / fname, plugin_dst / fname)
        (plugin_dst / "data.json").write_text(
            json.dumps(DEFAULT_PLUGIN_DATA, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        (bundle_root / ".obsidian" / "community-plugins.json").write_text(
            json.dumps(["talos-brain"], indent=2), encoding="utf-8"
        )

        # 4. 写入版本元数据
        (bundle_root / "bundle-meta.json").write_text(
            json.dumps(
                {
                    "name": "talosbrain-universal-bundle",
                    "version": ver,
                    "built_at": datetime.now().isoformat(timespec="seconds"),
                    "plugin_binary_license": "Prebuilt TalosBrain Obsidian plugin distributed for personal use; source retained separately.",
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

        # 5. 自动脱敏暂存包路径并执行严格脱敏自检
        sanitized_count = _sanitize_staged_paths(bundle_root)
        violations = _audit_bundle_sanitization(bundle_root)
        if violations:
            raise RuntimeError("脱敏自检未通过，已中止打包：\n- " + "\n- ".join(violations))

        # 6. 生成 .tar.gz（macOS/Linux）与 .zip（Windows）
        tar_path = output_dir / f"{bundle_folder_name}.tar.gz"
        zip_path = output_dir / f"{bundle_folder_name}.zip"

        with tarfile.open(tar_path, "w:gz") as tf:
            tf.add(bundle_root, arcname=bundle_folder_name)

        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for item in sorted(bundle_root.rglob("*")):
                if item.is_file():
                    arcname = str(item.relative_to(stage_parent))
                    zf.write(item, arcname=arcname)

        # 7. 生成 SHA256SUMS.txt
        tar_sha = _sha256_file(tar_path)
        zip_sha = _sha256_file(zip_path)
        sha_file = output_dir / "SHA256SUMS.txt"
        sha_file.write_text(
            f"{tar_sha}  {tar_path.name}\n{zip_sha}  {zip_path.name}\n",
            encoding="utf-8",
        )

        return {
            "ok": True,
            "version": ver,
            "tar_gz": str(tar_path),
            "zip": str(zip_path),
            "sha256sums": str(sha_file),
            "tar_sha256": tar_sha,
            "zip_sha256": zip_sha,
        }


def main() -> int:
    repo_root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description="构建 TalosBrain 通用 Release Bundle")
    parser.add_argument("--version", default="v1.1.0", help="发布版本号（如 v1.1.0）")
    parser.add_argument(
        "--engine-src",
        default=str(Path.home() / "Documents" / "obsidian" / "TalosBrain"),
        help="本地 TalosBrain 引擎源目录",
    )
    parser.add_argument(
        "--plugin-dist",
        default=str(repo_root.parent / "talos-brain-plugin" / "dist"),
        help="预编译插件 dist/ 目录",
    )
    parser.add_argument(
        "--output-dir",
        default=str(Path(os.environ.get("TMPDIR", "/tmp")) / "talosbrain-release-out"),
        help="打包输出目录（默认系统临时目录）",
    )
    args = parser.parse_args()

    res = build_bundle(
        version=args.version,
        repo_root=repo_root,
        engine_src=Path(args.engine_src).expanduser().resolve(),
        plugin_dist=Path(args.plugin_dist).expanduser().resolve(),
        output_dir=Path(args.output_dir).expanduser().resolve(),
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
