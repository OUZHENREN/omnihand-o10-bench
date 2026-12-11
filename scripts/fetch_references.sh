#!/usr/bin/env bash
# 把参考用的开源仓库拉到 references/（不入库，供阅读与借鉴）。
# 用法：./scripts/fetch_references.sh [all|leap|dex|menagerie|robosuite|maniskill|isaaclab]
set -uo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${REPO_ROOT}"
mkdir -p references

declare -A REPOS=(
    [leap]="leap-hand/LEAP_Hand_API"
    [dex]="dexsuite/dex-retargeting"
    [menagerie]="google-deepmind/mujoco_menagerie"
    [robosuite]="ARISE-Initiative/robosuite"
    [maniskill]="haosulab/ManiSkill"
    [isaaclab]="isaac-sim/IsaacLab"
)

clone_one() {
    local name="$1" repo="${REPOS[$1]}"
    local dest="references/${name}"
    if [ -d "${dest}/.git" ]; then
        echo "   ${name} 已存在，跳过（要更新：cd ${dest} && git pull）"
        return 0
    fi
    echo "   克隆 ${repo} → ${dest}"
    if git clone --depth 1 "https://github.com/${repo}.git" "${dest}"; then
        echo "   ✅ ${name}"
    else
        echo "   ❌ ${name} 失败（网络问题的话稍后重试）" >&2
    fi
}

target="${1:-all}"
if [ "${target}" != "all" ] && [ -z "${REPOS[$target]:-}" ]; then
    echo "未知目标：${target}" >&2
    echo "可选：all leap dex menagerie robosuite maniskill isaaclab" >&2
    exit 1
fi

if [ "${target}" = "all" ]; then
    for name in leap dex menagerie robosuite maniskill isaaclab; do
        clone_one "${name}"
    done
else
    clone_one "${target}"
fi

echo
echo "提示：这些仓库只用于阅读/借鉴，不要整包拷贝进项目；引用代码请标出处。"
