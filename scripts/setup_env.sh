#!/usr/bin/env bash
# 一键准备开发环境：系统依赖 → .venv → 依赖 → 下载官方 SDK 发布包 → 安装 Python 包
#
# 说明：官方 SDK 用 Release 压缩包（约 76 MB），不再 clone 整个仓库（约 2 GB）。
# 版本可用环境变量覆盖：OMNIHAND_SDK_VERSION=v1.1.13 ./scripts/setup_env.sh
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${REPO_ROOT}"

SDK_VERSION="${OMNIHAND_SDK_VERSION:-v1.1.13}"
SDK_DIR="third_party/omnihand_sdk"
SDK_ZIP="third_party/omnihand_sdk_${SDK_VERSION}.zip"

echo "[1/5] 安装系统依赖（can-utils / iproute2 / python3-venv / git / unzip）..."
if command -v apt-get >/dev/null 2>&1; then
    sudo apt-get update
    sudo apt-get install -y can-utils iproute2 python3-venv python3-pip git build-essential unzip
else
    echo "⚠️ 未检测到 apt-get，请手动确认已安装 can-utils / iproute2 / python3-venv / unzip。"
fi

echo "[2/5] 创建 Python 虚拟环境 (.venv)..."
if [ ! -d ".venv" ]; then
    python3 -m venv .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate
python3 -m pip install --upgrade pip
pip install -r requirements.txt

echo "[3/5] 下载官方 SDK 发布包 ${SDK_VERSION} ..."
mkdir -p third_party
case "$(uname -m)" in
    x86_64|amd64)  SDK_ARCH="ubuntu22_x64" ;;
    aarch64|arm64) SDK_ARCH="ubuntu22_aarch64" ;;
    *) echo "❌ 不支持的架构：$(uname -m)（官方提供 x64 / aarch64）" >&2; exit 1 ;;
esac
SDK_URL="https://github.com/AgibotTech/agilink_omnihand_sdk/releases/download/${SDK_VERSION}/omnihand_sdk_release_${SDK_VERSION}_${SDK_ARCH}.zip"

if [ -d "${SDK_DIR}/linux" ]; then
    echo "   已存在 ${SDK_DIR}，跳过下载（重装请先删除该目录）。"
else
    if [ ! -f "${SDK_ZIP}" ]; then
        echo "   下载：${SDK_URL}"
        curl -fL --retry 3 -o "${SDK_ZIP}" "${SDK_URL}"
    fi
    echo "   解压到 ${SDK_DIR}/"
    rm -rf "${SDK_DIR}"
    mkdir -p "${SDK_DIR}"
    unzip -q -o "${SDK_ZIP}" -d "${SDK_DIR}.tmp"
    # 压缩包内多一层版本目录，摊平到 SDK_DIR 下
    inner="$(find "${SDK_DIR}.tmp" -maxdepth 1 -mindepth 1 -type d | head -1)"
    mv "${inner}"/* "${SDK_DIR}/"
    rm -rf "${SDK_DIR}.tmp"
fi

echo "[4/5] 安装 Python 包 omnihand ..."
SDK_PLATFORM="${SDK_DIR}/linux/x64"
[ -d "${SDK_PLATFORM}" ] || SDK_PLATFORM="${SDK_DIR}/linux/aarch64"
PY_TAG="$(python3 -c 'import sys; print(f"cp{sys.version_info.major}{sys.version_info.minor}")')"
WHEEL="$(find "${SDK_PLATFORM}/python" -maxdepth 1 -name "omnihand-*-${PY_TAG}-*.whl" | head -1)"
if [ -z "${WHEEL}" ]; then
    echo "❌ 没找到匹配当前 Python（${PY_TAG}）的 wheel。" >&2
    echo "   可用：" >&2
    ls "${SDK_PLATFORM}/python"/*.whl 2>/dev/null >&2 || true
    exit 1
fi
echo "   wheel：$(basename "${WHEEL}")"
pip install --force-reinstall "${WHEEL}" >/dev/null
python3 -c "from omnihand import OmniHand2025, HandType; print('   ✅ omnihand 可用，HandType.RIGHT =', HandType.RIGHT)"

echo "[5/5] 基础环境就绪！"
echo
echo "注意：C++ SDK 与 CAN/USB 权限还需手动执行一次（都需要 sudo）："
echo "  cd ${SDK_DIR}/linux/x64"
echo "  ./install.sh                        # 安装 C++ SDK 到 /usr/local（只用 Python 可跳过）"
echo "  sudo ./setup_udev.sh                # 先插上 CAN 适配器再执行，然后注销重新登录"
echo
echo "之后："
echo "  1) source .venv/bin/activate"
echo "  2) ./scripts/bringup_can.sh          # 拉起 can0（1M/5M，采样点 80%/75%）"
echo "  3) python3 scripts/check_hardware.py # 只读自检（会打印触觉传感器数量）"
echo "  4) pytest                            # 无硬件单测"
echo "  5) python3 sim/urdf_check.py         # 模型限位校验"