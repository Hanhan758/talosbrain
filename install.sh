#!/usr/bin/env bash
# TalosBrain macOS / Linux 跨平台一行安装与原地无损升级脚本（全量架构版）
# 用法：
#   curl -fsSL https://raw.githubusercontent.com/Hanhan758/talosbrain/main/install.sh | bash
#   bash install.sh --target ~/TalosBrain [--version latest|v1.2.0] [--upgrade] [--bundle-file /path/to.tar.gz] [--json]

set -euo pipefail

REPO="Hanhan758/talosbrain"
TARGET_DIR="${HOME}/TalosBrain"
VERSION="latest"
UPGRADE_MODE="false"
JSON_MODE="false"
BUNDLE_FILE=""

while [[ $# -gt 0 ]]; do
  case "$1" in
    --target) TARGET_DIR="$2"; shift 2 ;;
    --version) VERSION="$2"; shift 2 ;;
    --upgrade) UPGRADE_MODE="true"; shift ;;
    --bundle-file) BUNDLE_FILE="$2"; shift 2 ;;
    --json) JSON_MODE="true"; shift ;;
    *) shift ;;
  esac
done

# 展开 ~ 并规范化多余斜杠
TARGET_DIR="${TARGET_DIR/#\~/$HOME}"
TARGET_DIR="$(printf '%s' "$TARGET_DIR" | sed -E 's#//+#/#g; s#/$##')"
[[ -n "$TARGET_DIR" ]] || TARGET_DIR="/"

log() {
  if [[ "$JSON_MODE" != "true" ]]; then
    echo "[talosbrain] $*"
  fi
}

fail_json() {
  local msg="$1"
  if [[ "$JSON_MODE" == "true" ]]; then
    printf '{"ok": false, "error": "%s"}\n' "${msg//\"/\\\"}"
  else
    echo "[talosbrain] 错误：$msg" >&2
  fi
  exit 1
}

# 1. 目录安全防呆检查
IS_UPGRADE="false"
if [[ -d "$TARGET_DIR" ]] && [[ -n "$(ls -A "$TARGET_DIR" 2>/dev/null || true)" ]]; then
  if [[ -f "$TARGET_DIR/.talos/manifest.json" ]]; then
    IS_UPGRADE="true"
  else
    fail_json "目标目录 $TARGET_DIR 已存在文件且不是 TalosBrain 托管库，已中止以防覆盖。请换一个新目录。"
  fi
fi

TMP_DIR="$(mktemp -d "${TMPDIR:-/tmp}/talosbrain-install.XXXXXX")"
cleanup() { rm -rf "$TMP_DIR"; }
trap cleanup EXIT

ARCHIVE_PATH=""
RESOLVED_VERSION="$VERSION"

# 2. 获取部署包（支持本地 --bundle-file 验收 或 GitHub Release 在线拉取）
if [[ -n "$BUNDLE_FILE" ]]; then
  [[ -f "$BUNDLE_FILE" ]] || fail_json "指定的本地部署包不存在：$BUNDLE_FILE"
  ARCHIVE_PATH="$BUNDLE_FILE"
  RESOLVED_VERSION="$(basename "$BUNDLE_FILE" | sed -E 's/^talosbrain-bundle-(.*)\.(tar\.gz|tgz)$/\1/')"
  log "使用本地部署包：$ARCHIVE_PATH"
else
  API_URL="https://api.github.com/repos/${REPO}/releases/latest"
  if [[ "$VERSION" != "latest" ]]; then
    API_URL="https://api.github.com/repos/${REPO}/releases/tags/${VERSION}"
  fi
  log "正在查询 GitHub Release ($VERSION)..."
  REL_JSON="$(curl -fsSL -H "User-Agent: talosbrain-installer/1.2" "$API_URL")" || fail_json "无法访问 GitHub Releases API（请检查网络或确认是否已发布正式 Release）"

  RESOLVED_VERSION="$(printf '%s' "$REL_JSON" | grep -oE '"tag_name"[[:space:]]*:[[:space:]]*"[^"]+"' | sed -E 's/.*"([^"]+)"$/\1/' || true)"
  [[ "$RESOLVED_VERSION" =~ ^[A-Za-z0-9][A-Za-z0-9._-]*$ ]] || fail_json "Release tag 缺失或不明确"
  BUNDLE_NAME="talosbrain-bundle-${RESOLVED_VERSION}.tar.gz"
  DOWNLOAD_BASE="https://github.com/${REPO}/releases/download/${RESOLVED_VERSION}"
  # Only accept one exact asset URL; unrelated/duplicate assets cannot select a different file.
  ASSET_URLS="$(printf '%s' "$REL_JSON" | grep -oE '"browser_download_url"[[:space:]]*:[[:space:]]*"[^"]+"' | sed -E 's/.*"([^"]+)"$/\1/' || true)"
  TAR_URL="${DOWNLOAD_BASE}/${BUNDLE_NAME}"
  SHA_URL="${DOWNLOAD_BASE}/SHA256SUMS.txt"
  [[ "$(printf '%s\n' "$ASSET_URLS" | grep -Fxc "$TAR_URL" || true)" == 1 ]] || fail_json "Release 缺少唯一的精确部署包资源"
  [[ "$(printf '%s\n' "$ASSET_URLS" | grep -Fxc "$SHA_URL" || true)" == 1 ]] || fail_json "Release 缺少唯一的 SHA256SUMS.txt"

  ARCHIVE_PATH="${TMP_DIR}/${BUNDLE_NAME}"
  log "正在下载 ${BUNDLE_NAME}..."
  curl -fsSL "$TAR_URL" -o "$ARCHIVE_PATH" || fail_json "下载部署包失败"
  SHA_FILE="${TMP_DIR}/SHA256SUMS.txt"
  curl -fsSL "$SHA_URL" -o "$SHA_FILE" || fail_json "下载 SHA256SUMS.txt 失败"
  EXPECTED="$(awk -v name="$BUNDLE_NAME" '
    { sub(/\r$/, "") }
    $2 == name || $2 == "*" name {
      count++
      if (NF != 2 || length($1) != 64 || $1 !~ /^[[:xdigit:]]+$/) invalid=1
      hash=tolower($1)
    }
    END { if (count != 1 || invalid) exit 1; print hash }
  ' "$SHA_FILE")" || fail_json "部署包必须有唯一、精确匹配的有效 SHA256 摘要"
  if command -v shasum >/dev/null 2>&1; then
    ACTUAL="$(shasum -a 256 "$ARCHIVE_PATH" | awk '{print $1}')"
  elif command -v sha256sum >/dev/null 2>&1; then
    ACTUAL="$(sha256sum "$ARCHIVE_PATH" | awk '{print $1}')"
  else
    fail_json "缺少 SHA256 校验工具"
  fi
  [[ "$ACTUAL" == "$EXPECTED" ]] || fail_json "SHA256 校验失败，文件可能已损坏"
  log "SHA256 校验通过"

fi

# 3. 解压
EXTRACT_DIR="${TMP_DIR}/extracted"
mkdir -p "$EXTRACT_DIR"
tar -xzf "$ARCHIVE_PATH" -C "$EXTRACT_DIR"
SRC_ROOT="$(find "$EXTRACT_DIR" -mindepth 1 -maxdepth 1 -type d | head -n1)"
[[ -n "$SRC_ROOT" ]] || SRC_ROOT="$EXTRACT_DIR"

# 4. 备份旧系统区（升级时）并保护用户自定义 soul-locks.json
BACKUP_PATH=""
PRESERVED_SOUL_LOCKS=""
if [[ "$IS_UPGRADE" == "true" ]]; then
  TS="$(date +%Y%m%d-%H%M%S)"
  BACKUP_PATH="${TARGET_DIR}/.talos/backups/${TS}"
  mkdir -p "$BACKUP_PATH"
  for rel in ".obsidian/plugins/talos-brain" "System/organs" "System/contracts" "System/guides" "System/computations" "System/schedules" "bin"; do
    if [[ -e "${TARGET_DIR}/${rel}" ]]; then
      mkdir -p "${BACKUP_PATH}/$(dirname "$rel")"
      cp -R "${TARGET_DIR}/${rel}" "${BACKUP_PATH}/${rel}"
    fi
  done
  # 仅保留非旧版残留（不含 human:Haaper）的用户自定义 soul-locks.json
  if [[ -f "${TARGET_DIR}/System/contracts/soul-locks.json" ]] && ! grep -q '"human:Haaper"' "${TARGET_DIR}/System/contracts/soul-locks.json" 2>/dev/null; then
    PRESERVED_SOUL_LOCKS="${TMP_DIR}/soul-locks.user.json"
    cp "${TARGET_DIR}/System/contracts/soul-locks.json" "$PRESERVED_SOUL_LOCKS"
  fi
  log "已备份旧系统托管区至 ${BACKUP_PATH}"
else
  mkdir -p "$TARGET_DIR"
fi

# 4a. 同步系统托管区（绝不覆盖用户 data.json 与个人笔记）
for rel in "System/organs" "System/contracts" "System/guides" "System/computations" "System/schedules" "bin"; do
  if [[ -e "${SRC_ROOT}/${rel}" ]]; then
    mkdir -p "${TARGET_DIR}/$(dirname "$rel")"
    rm -rf "${TARGET_DIR}/${rel}"
    cp -R "${SRC_ROOT}/${rel}" "${TARGET_DIR}/${rel}"
  fi
done
if [[ -n "$PRESERVED_SOUL_LOCKS" ]] && [[ -f "$PRESERVED_SOUL_LOCKS" ]]; then
  cp "$PRESERVED_SOUL_LOCKS" "${TARGET_DIR}/System/contracts/soul-locks.json"
fi
chmod +x "${TARGET_DIR}/bin/talos-brain" 2>/dev/null || true
chmod +x "${TARGET_DIR}/System/schedules/install-schedules.sh" 2>/dev/null || true

# 4b. 同步预编译插件与 Obsidian 预设（升级时保护 data.json 与已有 Obsidian 配置）
mkdir -p "${TARGET_DIR}/.obsidian/plugins/talos-brain"
for f in manifest.json main.js styles.css; do
  [[ -f "${SRC_ROOT}/.obsidian/plugins/talos-brain/${f}" ]] && cp "${SRC_ROOT}/.obsidian/plugins/talos-brain/${f}" "${TARGET_DIR}/.obsidian/plugins/talos-brain/${f}"
done
if [[ ! -f "${TARGET_DIR}/.obsidian/plugins/talos-brain/data.json" ]] && [[ -f "${SRC_ROOT}/.obsidian/plugins/talos-brain/data.json" ]]; then
  cp "${SRC_ROOT}/.obsidian/plugins/talos-brain/data.json" "${TARGET_DIR}/.obsidian/plugins/talos-brain/data.json"
fi
for cfg in community-plugins.json graph.json core-plugins.json app.json appearance.json; do
  if [[ ! -f "${TARGET_DIR}/.obsidian/${cfg}" ]] && [[ -f "${SRC_ROOT}/.obsidian/${cfg}" ]]; then
    cp "${SRC_ROOT}/.obsidian/${cfg}" "${TARGET_DIR}/.obsidian/${cfg}"
  fi
done

# 4c. 用户数据区、身份/灵魂脚手架与跨 Agent 适配层
if [[ "$IS_UPGRADE" != "true" ]]; then
  for d in "00-收件箱" "01-日志" "02-洞察" "03-素材" "04-项目" "05-归档" "06-输出" "07-模板" "System/Identity" "System/灵魂" ".claude" ".cursor" ".agents"; do
    if [[ -d "${SRC_ROOT}/${d}" ]]; then
      mkdir -p "${TARGET_DIR}/$(dirname "$d")"
      cp -R "${SRC_ROOT}/${d}" "${TARGET_DIR}/${d}"
    else
      mkdir -p "${TARGET_DIR}/${d}"
    fi
  done
  for doc in README.md AGENTS.md PROMPTS.md pyproject.toml .gitignore .mcp.json; do
    [[ -f "${SRC_ROOT}/${doc}" ]] && [[ ! -f "${TARGET_DIR}/${doc}" ]] && cp "${SRC_ROOT}/${doc}" "${TARGET_DIR}/${doc}"
  done
  [[ -f "${SRC_ROOT}/System/_README.md" ]] && cp "${SRC_ROOT}/System/_README.md" "${TARGET_DIR}/System/_README.md"
else
  # 升级时仅温和补齐老版本缺失的根目录文档与空脚手架，绝不覆盖任何已有用户文件
  for d in "System/灵魂" ".claude" ".cursor" ".agents"; do
    if [[ ! -d "${TARGET_DIR}/${d}" ]] && [[ -d "${SRC_ROOT}/${d}" ]]; then
      mkdir -p "${TARGET_DIR}/$(dirname "$d")"
      cp -R "${SRC_ROOT}/${d}" "${TARGET_DIR}/${d}"
    fi
  done
  for doc in README.md pyproject.toml .gitignore .mcp.json; do
    [[ -f "${SRC_ROOT}/${doc}" ]] && [[ ! -f "${TARGET_DIR}/${doc}" ]] && cp "${SRC_ROOT}/${doc}" "${TARGET_DIR}/${doc}"
  done
fi

# 5. 检测 Python 3.11+ 并在 Full 模式执行本地适配层编译、MCP 配置与体检
ENGINE_MODE="lite"
PYTHON_BIN=""
for pybin in "${TARGET_DIR}/.venv/bin/python3" /opt/homebrew/bin/python3 /usr/local/bin/python3 python3; do
  if command -v "$pybin" >/dev/null 2>&1; then
    if "$pybin" -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)" 2>/dev/null; then
      ENGINE_MODE="full"
      PYTHON_BIN="$(command -v "$pybin")"
      break
    fi
  fi
done

DOCTOR_SCORE="null"
ADAPTERS_COMPILED="false"
if [[ "$ENGINE_MODE" == "full" ]] && [[ -n "$PYTHON_BIN" ]]; then
  if PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1 "$PYTHON_BIN" -B "${TARGET_DIR}/bin/talos-brain" --repo "$TARGET_DIR" compile-adapters >/dev/null 2>&1; then
    ADAPTERS_COMPILED="true"
  fi

  # 生成/刷新适配本机精确路径的 .mcp.json（仅当不存在或仅托管 talos-brain 时更新）
  if [[ ! -f "${TARGET_DIR}/.mcp.json" ]] || grep -q '"talos-brain"' "${TARGET_DIR}/.mcp.json" 2>/dev/null; then
    cat > "${TARGET_DIR}/.mcp.json" <<EOF
{
  "mcpServers": {
    "talos-brain": {
      "command": "${PYTHON_BIN}",
      "args": [
        "-B",
        "${TARGET_DIR}/bin/talos-brain",
        "mcp"
      ]
    }
  }
}
EOF
  fi

  DOCTOR_SCORE="$(PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1 "$PYTHON_BIN" -B "${TARGET_DIR}/bin/talos-brain" --repo "$TARGET_DIR" doctor 2>/dev/null | "$PYTHON_BIN" -c 'import sys, json
try:
    d = json.load(sys.stdin)
    print(d.get("diagnostic", {}).get("score", "null"))
except Exception:
    print("null")
' 2>/dev/null || echo "null")"
fi

mkdir -p "${TARGET_DIR}/.talos"
NOW_ISO="$(date +%Y-%m-%dT%H:%M:%S)"
cat > "${TARGET_DIR}/.talos/manifest.json" <<EOF
{
  "bundle_version": "${RESOLVED_VERSION}",
  "engine_mode": "${ENGINE_MODE}",
  "adapters_compiled": ${ADAPTERS_COMPILED},
  "installed_at": "${NOW_ISO}"
}
EOF

if [[ "$JSON_MODE" == "true" ]]; then
  printf '{"ok": true, "vault_path": "%s", "version": "%s", "is_upgrade": %s, "engine_mode": "%s", "adapters_compiled": %s, "doctor_score": %s}\n' \
    "$TARGET_DIR" "$RESOLVED_VERSION" "$IS_UPGRADE" "$ENGINE_MODE" "$ADAPTERS_COMPILED" "$DOCTOR_SCORE"
else
  log "完成！外脑目录：${TARGET_DIR}（版本：${RESOLVED_VERSION}，模式：${ENGINE_MODE}，体检分：${DOCTOR_SCORE}）"
  log "下一步："
  log "  1. 打开 Obsidian → 打开本地仓库 → 选择 ${TARGET_DIR} 并启用 TalosBrain 插件（可选安装社区插件 Claudian）。"
  log "  2. 用 Claude Code / Cursor / Antigravity / Codex 打开 ${TARGET_DIR}，10 大命令、Hooks 与本地 MCP 已自动就绪。"
  log "  3. 如需开启每日 10:00 心跳晨报与凌晨 03:30 夜间做梦：bash ${TARGET_DIR}/System/schedules/install-schedules.sh --install"
fi
