#!/usr/bin/env bash
# 导出当前环境，便于迁移到师弟电脑。
# 用法：./scripts/export_env.sh [--wheels]
set -euo pipefail
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${REPO_ROOT}"
PY=".venv/bin/pip"
[ -x "${PY}" ] || { echo "❌ 没有 .venv" >&2; exit 1; }

"${PY}" freeze > requirements-lock.txt
echo "✅ 已生成 requirements-lock.txt（$(wc -l < requirements-lock.txt) 行）"

if [ "${1:-}" = "--wheels" ]; then
    mkdir -p wheels
    echo "下载离线轮子到 wheels/（约 400–600 MB，耐心等）..."
    "${PY}" download -r requirements-lock.txt -d wheels
    echo "✅ 完成：wheels/（拷贝到离线机器后 pip install --no-index --find-links wheels -r requirements-lock.txt）"
fi
