#!/usr/bin/env bash
# 新机器一条命令装齐：系统依赖 → venv → torch → 依赖 → 官方 SDK → 自检
# 用法：./scripts/bootstrap.sh [--role sim|real|all] [--skip-sudo]
set -uo pipefail
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${REPO_ROOT}"

ROLE="all"
for arg in "$@"; do case "$arg" in --role=*) ROLE="${arg#*=}";; esac; done

./scripts/setup_workstation.sh --role "${ROLE}" || { echo "❌ 依赖安装失败" >&2; exit 1; }
./scripts/fetch_sdk.sh || { echo "❌ 官方 SDK 安装失败（可把 zip 放到 third_party/ 后重跑）" >&2; exit 1; }

echo
echo "⚠️ 下一步需要 sudo（一次性）：sudo ./scripts/setup_permissions.sh"
echo "   完成后跑：./scripts/self_check.sh"
./scripts/self_check.sh || true
