#!/usr/bin/env bash
# 按角色装齐依赖（WSL）。用法：
#   ./scripts/setup_workstation.sh --role sim|real|all   （默认 all）
set -euo pipefail
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${REPO_ROOT}"

ROLE="all"
while [ $# -gt 0 ]; do
    case "$1" in
        --role) ROLE="${2:-all}"; shift 2 ;;
        --role=*) ROLE="${1#*=}"; shift ;;
        *) echo "未知参数：$1" >&2; exit 2 ;;
    esac
done
case "${ROLE}" in sim|real|all) ;; *) echo "--role 只支持 sim/real/all" >&2; exit 2 ;; esac

export PIP_INDEX_URL="${PIP_INDEX_URL:-https://pypi.tuna.tsinghua.edu.cn/simple}"

echo "[1/5] 系统依赖（apt）..."
sudo apt-get update -qq
sudo apt-get install -y --no-install-recommends \
    can-utils iproute2 usbutils libosmesa6 mesa-utils ffmpeg \
    build-essential python3-venv python3-pip unzip curl git

echo "[2/5] Python 虚拟环境..."
[ -d .venv ] || python3 -m venv .venv
./.venv/bin/python -m pip install --upgrade pip >/dev/null

echo "[3/5] PyTorch（按是否有 GPU 选择版本）..."
if ./.venv/bin/python -c "import torch" >/dev/null 2>&1; then
    echo "   已安装，跳过"
elif command -v nvidia-smi >/dev/null 2>&1 && nvidia-smi >/dev/null 2>&1; then
    echo "   检测到 NVIDIA GPU → 安装 CUDA 12.8 版 torch（兼容 RTX 30/40/50 系）"
    ./.venv/bin/pip install torch --index-url https://download.pytorch.org/whl/cu128
else
    echo "   未检测到 GPU → 安装 CPU 版 torch"
    ./.venv/bin/pip install torch --index-url https://download.pytorch.org/whl/cpu
fi

echo "[4/5] 项目依赖（extras=${ROLE}）..."
case "${ROLE}" in
    sim)  ./.venv/bin/pip install -e ".[sim,dev]" ;;
    real) ./.venv/bin/pip install -e ".[vision,dev]" ;;
    all)  ./.venv/bin/pip install -e ".[sim,vision,dev]" ;;
esac

echo "[5/5] 环境变量 MUJOCO_GL=egl（无头渲染）"
if ! grep -q "omnihand: WSL 无头渲染" ~/.bashrc 2>/dev/null; then
    echo 'export MUJOCO_GL=egl   # omnihand: WSL 无头渲染' >> ~/.bashrc
    echo "   已写入 ~/.bashrc（新终端生效；当前 shell 可先 export MUJOCO_GL=egl）"
else
    echo "   已存在，跳过"
fi

echo
echo "完成。下一步："
echo "  1) ./scripts/fetch_sdk.sh          # 下载官方 omnihand 包（约 76 MB）"
echo "  2) sudo ./scripts/setup_permissions.sh   # 一次性免密（只需一次）"
echo "  3) ./scripts/self_check.sh"
