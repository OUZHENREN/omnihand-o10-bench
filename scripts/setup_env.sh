#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${REPO_ROOT}"

echo "[1/4] 检查并安装系统 SocketCAN 工具 (can-utils, iproute2)..."
if command -v apt-get >/dev/null 2>&1; then
    sudo apt-get update
    sudo apt-get install -y can-utils iproute2 python3-venv python3-pip git build-essential
else
    echo "⚠️ 未检测到 apt-get，请手动确认已安装 can-utils / iproute2 / python3-venv。"
fi

echo "[2/4] 创建并配置 Python 虚拟环境 (.venv)..."
if [ ! -d ".venv" ]; then
    python3 -m venv .venv
fi
source .venv/bin/activate
python3 -m pip install --upgrade pip
pip install -r requirements.txt

echo "[3/4] 拉取智元官方 SDK 与 URDF 模型到 third_party/..."
mkdir -p third_party
if [ ! -d "third_party/agilink_omnihand_sdk" ]; then
    git clone https://github.com/AgibotTech/agilink_omnihand_sdk.git third_party/agilink_omnihand_sdk
else
    echo "   third_party/agilink_omnihand_sdk 已存在，跳过克隆。"
fi

if [ ! -d "third_party/agilink_omnihand_description" ]; then
    git clone https://github.com/AgibotTech/agilink_omnihand_description.git third_party/agilink_omnihand_description
else
    echo "   third_party/agilink_omnihand_description 已存在，跳过克隆。"
fi

echo "[4/4] 基础环境就绪！"
echo "下一步请执行："
echo "  1) source .venv/bin/activate"
echo "  2) 参照 third_party/agilink_omnihand_sdk/README_zh_cn.md 安装 omnihand Python 包，并执行 sudo ./setup_udev.sh 配置权限"
echo "  3) 插上 CAN-FD 模块后：./scripts/bringup_can.sh"
echo "  4) 只读自检：python3 scripts/check_hardware.py（会打印触觉传感器数量）"
echo "  5) 无硬件单测：pytest"
