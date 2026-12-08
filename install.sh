#!/usr/bin/env bash
# TalosBrain macOS / Linux 跨平台一行安装与原地无损升级脚本
# 用法：
#   curl -fsSL https://raw.githubusercontent.com/Hanhan758/talosbrain/main/install.sh | bash
#   bash install.sh --target ~/TalosBrain [--version latest|v1.1.0] [--upgrade] [--bundle-file /path/to.tar.gz] [--json]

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

# 展开 ~
TARGET_DIR="${TARGET_DIR/#\~/$HOME}"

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
  REL_JSON="$(curl -fsSL -H "User-Agent: talosbrain-installer/1.0" "$API_URL")" || fail_json "无法访问 GitHub Releases API（请检查网络或确认是否已发布正式 Release）"

  RESOLVED_VERSION="$(printf '%s' "$REL_JSON" | grep -oE '"tag_name"[[:space:]]*:[[:space:]]*"[^"]+"' | head -n1 | sed -E 's/.*"([^"]+)"$/\1/')"
  TAR_URL="$(printf '%s' "$REL_JSON" | grep -oE 'https://[^"]+talosbrain-bundle-[^"]+\.tar\.gz' | head -n1)"
  SHA_URL="$(printf '%s' "$REL_JSON" | grep -oE 'https://[^"]+SHA256SUMS\.txt' | head -n1)"

  [[ -n "$TAR_URL" ]] || fail_json "未在 Release ($RESOLVED_VERSION) 中找到 .tar.gz 部署包"

  ARCHIVE_PATH="${TMP_DIR}/$(basename "$TAR_URL")"
  log "正在下载 $(basename "$TAR_URL")..."
  curl -fsSL "$TAR_URL" -o "$ARCHIVE_PATH" || fail_json "下载部署包失败"

  if [[ -n "$SHA_URL" ]]; then
    SHA_FILE="${TMP_DIR}/SHA256SUMS.txt"
    curl -fsSL "$SHA_URL" -o "$SHA_FILE" || fail_json "下载 SHA256SUMS.txt 失败"
    EXPECTED="$(grep "$(basename "$ARCHIVE_PATH")" "$SHA_FILE" | awk '{print $1}' | head -n1)"
    if [[ -n "$EXPECTED" ]]; then
      if command -v shasum >/dev/null 2>&1; then
        ACTUAL="$(shasum -a 256 "$ARCHIVE_PATH" | awk '{print $1}')"
      else
        ACTUAL="$(sha256sum "$ARCHIVE_PATH" | awk '{print $1}')"
      fi
      [[ "$ACTUAL" == "$EXPECTED" ]] || fail_json "SHA256 校验失败，文件可能已损坏"
      log "SHA256 校验通过"
    fi
  fi
fi

# 3. 解压
EXTRACT_DIR="${TMP_DIR}/extracted"
mkdir -p "$EXTRACT_DIR"
tar -xzf "$ARCHIVE_PATH" -C "$EXTRACT_DIR"
SRC_ROOT="$(find "$EXTRACT_DIR" -mindepth 1 -maxdepth 1 -type d | head -n1)"
[[ -n "$SRC_ROOT" ]] || SRC_ROOT="$EXTRACT_DIR"

# 4. 备份旧系统区（升级时）并写入托管区
BACKUP_PATH=""
if [[ "$IS_UPGRADE" == "true" ]]; then
  TS="$(date +%Y%m%d-%H%M%S)"
  BACKUP_PATH="${TARGET_DIR}/.talos/backups/${TS}"
  mkdir -p "$BACKUP_PATH"
  for rel in ".obsidian/plugins/talos-brain" "System/organs" "System/contracts" "System/guides" "System/computations" "bin"; do
    if [[ -e "${TARGET_DIR}/${rel}" ]]; then
      mkdir -p "${BACKUP_PATH}/$(dirname "$rel")"
      cp -R "${TARGET_DIR}/${rel}" "${BACKUP_PATH}/${rel}"
    fi
  done
  log "已备份旧系统托管区至 ${BACKUP_PATH}"
else
  mkdir -p "$TARGET_DIR"
fi

# 4a. 同步系统托管区（升级时保护 data.json）
for rel in "System/organs" "System/contracts" "System/guides" "System/computations" "bin"; do
  if [[ -e "${SRC_ROOT}/${rel}" ]]; then
    mkdir -p "${TARGET_DIR}/$(dirname "$rel")"
    rm -rf "${TARGET_DIR}/${rel}"
    cp -R "${SRC_ROOT}/${rel}" "${TARGET_DIR}/${rel}"
  fi
done
chmod +x "${TARGET_DIR}/bin/talos-brain" 2>/dev/null || true

mkdir -p "${TARGET_DIR}/.obsidian/plugins/talos-brain"
for f in manifest.json main.js styles.css; do
  [[ -f "${SRC_ROOT}/.obsidian/plugins/talos-brain/${f}" ]] && cp "${SRC_ROOT}/.obsidian/plugins/talos-brain/${f}" "${TARGET_DIR}/.obsidian/plugins/talos-brain/${f}"
done
if [[ ! -f "${TARGET_DIR}/.obsidian/plugins/talos-brain/data.json" ]] && [[ -f "${SRC_ROOT}/.obsidian/plugins/talos-brain/data.json" ]]; then
  cp "${SRC_ROOT}/.obsidian/plugins/talos-brain/data.json" "${TARGET_DIR}/.obsidian/plugins/talos-brain/data.json"
fi
if [[ ! -f "${TARGET_DIR}/.obsidian/community-plugins.json" ]] && [[ -f "${SRC_ROOT}/.obsidian/community-plugins.json" ]]; then
  cp "${SRC_ROOT}/.obsidian/community-plugins.json" "${TARGET_DIR}/.obsidian/community-plugins.json"
fi

# 4b. 用户数据区与协作协议（仅首次新建时写入，升级绝对不碰）
if [[ "$IS_UPGRADE" != "true" ]]; then
  for d in "00-收件箱" "01-日志" "02-洞察" "03-素材" "04-项目" "05-归档" "06-输出" "07-模板" "System/Identity"; do
    if [[ -d "${SRC_ROOT}/${d}" ]]; then
      mkdir -p "${TARGET_DIR}/$(dirname "$d")"
      cp -R "${SRC_ROOT}/${d}" "${TARGET_DIR}/${d}"
    else
      mkdir -p "${TARGET_DIR}/${d}"
    fi
  done
  for doc in AGENTS.md PROMPTS.md pyproject.toml .gitignore; do
    [[ -f "${SRC_ROOT}/${doc}" ]] && [[ ! -f "${TARGET_DIR}/${doc}" ]] && cp "${SRC_ROOT}/${doc}" "${TARGET_DIR}/${doc}"
  done
  [[ -f "${SRC_ROOT}/System/_README.md" ]] && cp "${SRC_ROOT}/System/_README.md" "${TARGET_DIR}/System/_README.md"
fi

# 5. 检测 Python 3.11+ 决定运行模式并写 .talos/manifest.json
ENGINE_MODE="lite"
for pybin in /opt/homebrew/bin/python3 /usr/local/bin/python3 python3; do
  if command -v "$pybin" >/dev/null 2>&1; then
    if "$pybin" -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)" 2>/dev/null; then
      ENGINE_MODE="full"
      break
    fi
  fi
done

mkdir -p "${TARGET_DIR}/.talos"
NOW_ISO="$(date +%Y-%m-%dT%H:%M:%S)"
cat > "${TARGET_DIR}/.talos/manifest.json" <<EOF
{
  "bundle_version": "${RESOLVED_VERSION}",
  "engine_mode": "${ENGINE_MODE}",
  "installed_at": "${NOW_ISO}"
}
EOF

if [[ "$JSON_MODE" == "true" ]]; then
  printf '{"ok": true, "vault_path": "%s", "version": "%s", "is_upgrade": %s, "engine_mode": "%s"}\n' \
    "$TARGET_DIR" "$RESOLVED_VERSION" "$IS_UPGRADE" "$ENGINE_MODE"
else
  log "完成！外脑目录：${TARGET_DIR}（版本：${RESOLVED_VERSION}，模式：${ENGINE_MODE}）"
  log "下一步：打开 Obsidian → 打开本地仓库 → 选择 ${TARGET_DIR} 并启用 TalosBrain 插件。"
fi
