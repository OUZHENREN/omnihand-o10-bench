#!/usr/bin/env bash
# 创建（或复用）GitHub Release 并上传附件；token 从文件/环境变量读取，绝不回显。
# 用法：./scripts/gh_release_upload.sh [tag] [附件...]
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
[ -n "${TOKEN}" ] || { echo "❌ 没有 token" >&2; exit 1; }

REPO="$(git remote get-url origin | sed -E 's#.*github\.com[:/]([^/]+/[^/.]+)(\.git)?#\1#')"
API="https://api.github.com"
AUTH=(-H "Authorization: Bearer ${TOKEN}" -H "Accept: application/vnd.github+json")
echo "仓库: ${REPO}   tag: ${TAG}"

# 1) 查是否已有该 tag 的 release，有就用它的 upload_url
UPLOAD_URL="$(curl -sS "${AUTH[@]}" "${API}/repos/${REPO}/releases/tags/${TAG}" \
    | python3 -c 'import json,sys
try: d=json.load(sys.stdin)
except Exception: d={}
print(d.get("upload_url","").split("{")[0])')"

if [ -z "${UPLOAD_URL}" ]; then
    NOTES_FILE=".release-notes-${TAG}.md"
    BODY="$( [ -f "${NOTES_FILE}" ] && cat "${NOTES_FILE}" || echo "${TAG}" )"
    PAYLOAD="$(python3 - "${TAG}" "${BODY}" <<'PY'
import json,sys
print(json.dumps({"tag_name": sys.argv[1], "name": sys.argv[1], "body": sys.argv[2],
                  "draft": False, "prerelease": False}))
PY
)"
    RESP="$(curl -sS -X POST "${AUTH[@]}" "${API}/repos/${REPO}/releases" -d "${PAYLOAD}")"
    UPLOAD_URL="$(python3 -c 'import json,sys
d=json.load(sys.stdin); print(d.get("upload_url","").split("{")[0] or "")' <<<"${RESP}")"
    if [ -z "${UPLOAD_URL}" ]; then echo "❌ 创建失败：$(echo "${RESP}" | head -c 300)" >&2; exit 1; fi
    echo "✅ Release 已创建"
else
    echo "ℹ️ Release 已存在，复用"
fi

# 2) 已存在的附件先删掉同名，避免 422
EXISTING="$(curl -sS "${AUTH[@]}" "${API}/repos/${REPO}/releases/tags/${TAG}" \
    | python3 -c 'import json,sys
d=json.load(sys.stdin)
for a in d.get("assets",[]): print(a["id"], a["name"])' 2>/dev/null || true)"

upload_one() {
    local f="$1" name id
    name="$(basename "$f")"
    id="$(echo "${EXISTING}" | awk -v n="${name}" '$2==n{print $1; exit}')"
    if [ -n "${id:-}" ]; then
        curl -sS -X DELETE "${AUTH[@]}" "${API}/repos/${REPO}/releases/assets/${id}" >/dev/null || true
        echo "   （已删除同名旧附件 ${name}）"
    fi
    for attempt in 1 2 3; do
        code="$(curl -sS --max-time 900 --retry 0 -o /tmp/gh_up_resp.json -w '%{http_code}' \
            -X POST "${UPLOAD_URL}?name=${name}" \
            -H "Authorization: Bearer ${TOKEN}" \
            -H "Content-Type: application/octet-stream" \
            -H "Expect:" \
            --data-binary @"$f" || echo 000)"
        if [ "${code}" = "201" ]; then echo "  ✅ ${name}（第 ${attempt} 次）"; return 0; fi
        echo "  ⚠️ ${name} 第 ${attempt} 次失败 HTTP=${code}" >&2
        sleep 5
    done
    echo "  ❌ ${name} 上传失败" >&2
    return 1
}

rc=0
for f in "${ASSETS[@]}"; do
    [ -f "$f" ] || { echo "⚠️ 跳过不存在：$f" >&2; continue; }
    upload_one "$f" || rc=1
done
echo; echo "查看：https://github.com/${REPO}/releases/tag/${TAG}"
exit ${rc}
