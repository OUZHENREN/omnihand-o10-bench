#!/usr/bin/env bash
# 导出当前环境，便于迁移到师弟电脑。
# 用法：./scripts/export_env.sh [--wheels]
set -euo pipefail
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${REPO_ROOT}"
PY=".venv/bin/pip"
[ -x "${PY}" ] || { echo "❌ 没有 .venv" >&2; exit 1; }

# 排除三类不能直接分发的东西：
#   1) 本项目自身（-e ...）
#   2) 官方 omnihand 包（装的是本地 wheel，路径带上就废了）→ 由 scripts/fetch_sdk.sh 安装
#   3) torch / nvidia-*（CPU 还是 CUDA 版要按机器选）
{
    echo "# 由 scripts/export_env.sh 生成，不要手改"
    echo "#"
    echo "# 用法（必须先装 torch，否则 pip 会拉约 2 GB 的 CUDA 版）："
    echo "#   pip install --index-url https://download.pytorch.org/whl/cpu torch      # 有 GPU 用 .../cu124"
    echo "#   pip install -r requirements-lock.txt"
    echo "#   pip install -e ."
    echo "#   ./scripts/fetch_sdk.sh        # 官方 omnihand 包单独装"
    echo "#"
    "${PY}" freeze | grep -viE '^(-e |omnihand[ @])|^torch|^nvidia-|^triton|omnihand-o10-bench'
} > requirements-lock.txt

echo "✅ 已生成 requirements-lock.txt（$(grep -vc '^#' requirements-lock.txt) 个包）"

if [ "${1:-}" = "--wheels" ]; then
    mkdir -p wheels
    echo "下载离线轮子到 wheels/（约 400–600 MB，耐心等）..."
    "${PY}" download -r requirements-lock.txt -d wheels
    echo "✅ 完成：wheels/（离线机器：pip install --no-index --find-links wheels torch 后，再 -r requirements-lock.txt）"
fi
