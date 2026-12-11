#!/usr/bin/env bash
# 把参考用的开源仓库拉到 references/（不入库，供阅读与借鉴）。
# 用法：./scripts/fetch_references.sh [base|grasp|vision|sim|all|<单个名字>]
set -uo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${REPO_ROOT}"
mkdir -p references

declare -A REPOS=(
    [menagerie]="google-deepmind/mujoco_menagerie"
    [dex]="dexsuite/dex-retargeting"
    [leap]="leap-hand/LEAP_Hand_API"
    [bodex]="JYChen18/BODex"
    [dexgraspbench]="JYChen18/DexGraspBench"
    [dexlearn]="JYChen18/DexLearn"
    [adgnet]="huikul/adgnet"
    [lightning]="zhaohengyin/lightning-grasp"
    [easyhandeye2]="marcoesposito1988/easy_handeye2"
    [apriltag_ros]="AprilRobotics/apriltag_ros"
    [isaacgymenvs]="isaac-sim/IsaacGymEnvs"
    [maniskill]="haosulab/ManiSkill"
    [robosuite]="ARISE-Initiative/robosuite"
)

declare -A GROUPS=(
    [base]="menagerie dex leap"
    [grasp]="bodex dexgraspbench dexlearn adgnet lightning"
    [vision]="easyhandeye2 apriltag_ros"
    [sim]="isaacgymenvs maniskill robosuite"
)
GROUPS[all]="${GROUPS[base]} ${GROUPS[grasp]} ${GROUPS[vision]} ${GROUPS[sim]}"

clone_one() {
    local name="$1"
    local repo="${REPOS[$name]:-}"
    local dest="references/${name}"
    if [ -z "${repo}" ]; then
        echo "   ⚠️  未知仓库：${name}，跳过" >&2
        return 0
    fi
    if [ -d "${dest}/.git" ]; then
        echo "   ${name} 已存在，跳过（更新：cd ${dest} && git pull）"
        return 0
    fi
    echo "   克隆 ${repo} → ${dest}"
    if git clone --depth 1 "https://github.com/${repo}.git" "${dest}"; then
        echo "   ✅ ${name}"
    else
        echo "   ❌ ${name} 失败（网络问题的话稍后重试）" >&2
    fi
}

target="${1:-base}"
if [ -n "${GROUPS[$target]:-}" ]; then
    for name in ${GROUPS[$target]}; do
        clone_one "${name}"
    done
elif [ -n "${REPOS[$target]:-}" ]; then
    clone_one "${target}"
else
    echo "未知目标：${target}" >&2
    echo "可选：base / grasp / vision / sim / all，或单个：${!REPOS[*]}" >&2
    exit 1
fi

echo
echo "提示：这些仓库只用于阅读/借鉴，不要整包拷贝进项目；引用代码请标出处。"
