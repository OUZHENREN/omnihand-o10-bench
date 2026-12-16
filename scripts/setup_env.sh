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
# 必须先装 torch：stable-baselines3 依赖 torch，直接装会把 ~900 MB 的 CUDA 版拉下来
if ! python3 -c "import torch" >/dev/null 2>&1; then
    export PIP_INDEX_URL="${PIP_INDEX_URL:-https://pypi.tuna.tsinghua.edu.cn/simple}"
    if command -v nvidia-smi >/dev/null 2>&1 && nvidia-smi >/dev/null 2>&1; then
        echo "   检测到 GPU → 安装 CUDA 12.8 版 torch（兼容 RTX 30/40/50 系）"
        pip install torch --index-url https://download.pytorch.org/whl/cu128
    else
        echo "   未检测到 GPU → 安装 CPU 版 torch（约 200 MB）"
        pip install torch --index-url https://download.pytorch.org/whl/cpu
    fi
fi
pip install -r requirements.txt

echo "[3/5][4/5] 下载并安装官方 SDK（调用 scripts/fetch_sdk.sh）..."
./scripts/fetch_sdk.sh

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