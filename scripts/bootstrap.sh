#!/usr/bin/env bash
# 新机器一条命令装齐：系统依赖 → venv → torch → 依赖 → 官方 SDK → Git 钩子 → 自检
# 用法：./scripts/bootstrap.sh [--role sim|real|all] [--skip-sudo]
set -uo pipefail
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${REPO_ROOT}"

ROLE="all"
SKIP_SUDO=0
while [ $# -gt 0 ]; do
    case "$1" in
        --role) ROLE="${2:-all}"; shift 2 ;;
        --role=*) ROLE="${1#*=}"; shift ;;
        --skip-sudo) SKIP_SUDO=1; shift ;;
        -h|--help)
            echo "用法：$0 [--role sim|real|all] [--skip-sudo]"
            exit 0
            ;;
        *) echo "❌ 未知参数：$1（支持 --role sim|real|all 与 --skip-sudo）" >&2; exit 2 ;;
    esac
done
case "${ROLE}" in
    sim|real|all) ;;
    *) echo "❌ --role 只支持 sim/real/all，收到：${ROLE}" >&2; exit 2 ;;
esac

./scripts/setup_workstation.sh --role "${ROLE}" || { echo "❌ 依赖安装失败" >&2; exit 1; }
./scripts/fetch_sdk.sh || { echo "❌ 官方 SDK 安装失败（可把 zip 放到 third_party/ 后重跑）" >&2; exit 1; }
./scripts/install_git_hooks.sh || echo "⚠️ 本地 pre-push 钩子安装失败，可稍后手动跑 ./scripts/install_git_hooks.sh" >&2

echo
if [ "${SKIP_SUDO}" -eq 0 ]; then
    echo "⚠️ 下一步需要 sudo（一次性，之后不再要密码）：sudo ./scripts/setup_permissions.sh"
fi
echo "   完成后跑：source .venv/bin/activate && ./scripts/self_check.sh"
./scripts/self_check.sh || true
