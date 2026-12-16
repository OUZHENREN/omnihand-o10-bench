#!/usr/bin/env bash
# 用 GitHub API 创建 Release 并上传附件（token 从文件/环境变量读取，绝不回显）。
#
# 用法：
#   ./scripts/gh_release_upload.sh [tag] [附件1 附件2 ...]
# token 读取顺序：
#   1) 环境变量 GH_TOKEN
#   2) 文件 ~/.config/omnihand/gh_token   （推荐：chmod 600）
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."

TAG="${1:-$(git describe --tags --abbrev=0)}"
shift || true
ASSETS=("$@")
if [ ${#ASSETS[@]} -eq 0 ]; then
    ASSETS=("third_party/omnihand_sdk_v1.1.13.zip" "requirements-lock.txt")
fi

TOKEN="${GH_TOKEN:-}"
if [ -z "${TOKEN}" ] && [ -f "${HOME}/.config/omnihand/gh_token" ]; then
    TOKEN="$(tr -d '\r\n' < "${HOME}/.config/omnihand/gh_token")"
fi
[ -n "${TOKEN}" ] || { echo "❌ 没有 token：把 PAT 写到 ~/.config/omnihand/gh_token（chmod 600）" >&2; exit 1; }

REMOTE="$(git remote get-url origin)"
REPO="$(echo "${REMOTE}" | sed -E 's#.*github\.com[:/]([^/]+/[^/.]+)(\.git)?#\1#')"
echo "仓库: ${REPO}   tag: ${TAG}"

NOTES_FILE=".release-notes-${TAG}.md"
BODY="$( [ -f "${NOTES_FILE}" ] && cat "${NOTES_FILE}" || echo "${TAG}" )"
API="https://api.github.com"

# 1) 创建（或复用）Release
RESP="$(curl -sS -X POST "${API}/repos/${REPO}/releases" \
    -H "Authorization: Bearer ${TOKEN}" \
    -H "Accept: application/vnd.github+json" \
    -d "$(python3 - "${TAG}" "${BODY}" <<'PY'
import json,sys
print(json.dumps({"tag_name": sys.argv[1], "name": sys.argv[1], "body": sys.argv[2], "draft": False, "prerelease": False}))
PY
)")"
UPLOAD_URL="$(python3 -c 'import json,sys; d=json.load(sys.stdin); print(d.get("upload_url","").split("{")[0])' <<<"${RESP}")"
if [ -z "${UPLOAD_URL}" ]; then
    echo "创建失败，返回："; echo "${RESP}" | head -20 >&2
    echo "若提示 already_exists，改用： gh_release_upload.sh 时先删旧 release，或到网页手动上传" >&2
    exit 1
fi
echo "✅ Release 已创建"

# 2) 上传附件
for f in "${ASSETS[@]}"; do
    [ -f "$f" ] || { echo "⚠️ 跳过不存在的文件：$f" >&2; continue; }
    name="$(basename "$f")"
    code="$(curl -sS -o /dev/null -w '%{http_code}' -X POST "${UPLOAD_URL}?name=${name}" \
        -H "Authorization: Bearer ${TOKEN}" \
        -H "Content-Type: application/octet-stream" \
        --data-binary @"$f")"
    if [ "$code" = "201" ]; then echo "  ✅ 已上传 ${name}"; else echo "  ❌ ${name} 上传失败（HTTP ${code}）" >&2; fi
done

echo
echo "完成。查看：https://github.com/${REPO}/releases/tag/${TAG}"
