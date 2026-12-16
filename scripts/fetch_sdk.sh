#!/usr/bin/env bash
# 下载并安装官方 omnihand Python 包（约 76 MB）。可单独运行，也被 bootstrap.sh 调用。
# 离线用法：OMNIHAND_SDK_ZIP=/path/to/omnihand_sdk_release_v1.1.13_ubuntu22_x64.zip ./scripts/fetch_sdk.sh
set -euo pipefail
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${REPO_ROOT}"

SDK_VERSION="${OMNIHAND_SDK_VERSION:-v1.1.13}"
SDK_DIR="third_party/omnihand_sdk"
SDK_ZIP="${OMNIHAND_SDK_ZIP:-third_party/omnihand_sdk_${SDK_VERSION}.zip}"

PY="${REPO_ROOT}/.venv/bin/python"
[ -x "${PY}" ] || { echo "❌ 先创建 .venv（./scripts/setup_workstation.sh）" >&2; exit 1; }

if [ -d "${SDK_DIR}/linux" ]; then
    echo "[SDK] 已存在 ${SDK_DIR}，跳过下载"
else
    if [ ! -f "${SDK_ZIP}" ]; then
        case "$(uname -m)" in
            x86_64|amd64)  ARCH="ubuntu22_x64" ;;
            aarch64|arm64) ARCH="ubuntu22_aarch64" ;;
            *) echo "❌ 不支持的架构：$(uname -m)" >&2; exit 1 ;;
        esac
        URL="https://github.com/AgibotTech/agilink_omnihand_sdk/releases/download/${SDK_VERSION}/omnihand_sdk_release_${SDK_VERSION}_${ARCH}.zip"
        echo "[SDK] 下载 ${URL}"
        mkdir -p third_party
        curl -fL --retry 3 -o "${SDK_ZIP}" "${URL}"
    fi
    echo "[SDK] 解压 ..."
    rm -rf "${SDK_DIR}" "${SDK_DIR}.tmp"
    mkdir -p "${SDK_DIR}.tmp"
    unzip -q -o "${SDK_ZIP}" -d "${SDK_DIR}.tmp"
    inner="$(find "${SDK_DIR}.tmp" -maxdepth 1 -mindepth 1 -type d | head -1)"
    mkdir -p "${SDK_DIR}"
    mv "${inner}"/* "${SDK_DIR}/"
    rm -rf "${SDK_DIR}.tmp"
fi

echo "[SDK] 安装 wheel ..."
PLATFORM="${SDK_DIR}/linux/x64"
[ -d "${PLATFORM}" ] || PLATFORM="${SDK_DIR}/linux/aarch64"
TAG="$("${PY}" -c 'import sys; print(f"cp{sys.version_info.major}{sys.version_info.minor}")')"
WHEEL="$(find "${PLATFORM}/python" -maxdepth 1 -name "omnihand-*-${TAG}-*.whl" | head -1)"
[ -n "${WHEEL}" ] || { echo "❌ 找不到 ${TAG} 的 wheel" >&2; ls "${PLATFORM}/python"/*.whl >&2; exit 1; }
"${REPO_ROOT}/.venv/bin/pip" install --force-reinstall "${WHEEL}" >/dev/null
"${PY}" -c "from omnihand import OmniHand2025; print('   ✅ omnihand 可用')"
