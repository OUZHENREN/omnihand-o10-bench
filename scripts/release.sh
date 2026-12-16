#!/usr/bin/env bash
# 打版本 tag 并生成 Release 说明（上传附件仍需网页操作）。
# 用法：./scripts/release.sh v0.2.0
set -euo pipefail
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${REPO_ROOT}"
VERSION="${1:-}"
[ -n "${VERSION}" ] || { echo "用法：$0 v0.2.0" >&2; exit 2; }

BRANCH="$(git rev-parse --abbrev-ref HEAD)"
[ "${BRANCH}" = "main" ] || echo "⚠️ 当前在 ${BRANCH}，通常应在 main 上打 tag"

git fetch --tags origin >/dev/null 2>&1 || true
if git rev-parse "${VERSION}" >/dev/null 2>&1; then
    echo "❌ tag ${VERSION} 已存在" >&2; exit 1
fi

NOTES=".release-notes-${VERSION}.md"
cat > "${NOTES}" <<NOTE
## ${VERSION}

$(git log --oneline -15 | sed 's/^/- /')

### 附件（请在 Release 页面上传）
- \`third_party/omnihand_sdk_v1.1.13.zip\`（官方 SDK，约 76 MB）
- \`requirements-lock.txt\`（Python 依赖锁）

### 新机器上手
见 \`docs/handover.md\`：\`./scripts/bootstrap.sh --role all\` → \`sudo ./scripts/setup_permissions.sh\`
NOTE

git tag -a "${VERSION}" -F "${NOTES}"
echo "✅ 已创建 tag ${VERSION}（说明见 ${NOTES}）"
echo "推送：GIT_TERMINAL_PROMPT=0 git push origin ${VERSION}"
echo
echo "然后网页 Create release：选 tag ${VERSION}，把 ${NOTES} 内容粘进正文，上传上面两个附件。"
