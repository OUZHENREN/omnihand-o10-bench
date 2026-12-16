#!/usr/bin/env bash
# 安装本地 git 钩子：阻止直接 push 到 main（私有仓库免费版无法在平台强制时兜底）。
# 用法：./scripts/install_git_hooks.sh
set -euo pipefail
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${REPO_ROOT}"

HOOK=".git/hooks/pre-push"
mkdir -p .git/hooks
cat > "${HOOK}" <<'HOOKEOF'
#!/usr/bin/env bash
# 阻止直接推 main；确需推送时用 ALLOW_MAIN_PUSH=1 git push origin main
set -uo pipefail
allow="${ALLOW_MAIN_PUSH:-0}"
while read -r local_ref local_sha remote_ref remote_sha; do
    case "${remote_ref}" in
        refs/heads/main)
            if [ "${allow}" != "1" ]; then
                echo "❌ 禁止直接 push 到 main（项目规矩：走 PR 合并）。" >&2
                echo "   改推自己的分支：git push origin dev/<你的名字>" >&2
                echo "   确需强推（负责人）：ALLOW_MAIN_PUSH=1 git push origin main" >&2
                exit 1
            fi
            ;;
    esac
done
exit 0
HOOKEOF
chmod +x "${HOOK}"
echo "✅ 已安装 ${HOOK}"
echo "   规则：直接 push main 会被拦截；ALLOW_MAIN_PUSH=1 可临时放行（仅负责人用）。"
