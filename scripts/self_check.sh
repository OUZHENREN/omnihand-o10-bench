#!/usr/bin/env bash
# 一键环境体检：新人第一天先跑这个，红/黄/绿一眼看清缺什么。
# 用法：./scripts/self_check.sh
set -uo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${REPO_ROOT}"

if [ -t 1 ]; then
    G=$'\033[32m'; Y=$'\033[33m'; R=$'\033[31m'; N=$'\033[0m'
else
    G=""; Y=""; R=""; N=""
fi

FAILS=0
WARNS=0

ok()   { echo "${G}✅ $*${N}"; }
warn() { echo "${Y}⚠️  $*${N}"; WARNS=$((WARNS + 1)); }
bad()  { echo "${R}❌ $*${N}"; FAILS=$((FAILS + 1)); }
section() { echo; echo "── $* ─────────────────────────────"; }

PY="python3"
if [ -x ".venv/bin/python" ]; then
    PY=".venv/bin/python"
fi

section "位置与系统"
if grep -qi microsoft /proc/version 2>/dev/null; then ok "运行在 WSL 里"; else warn "看起来不是 WSL（如果是原生 Linux 可忽略）"; fi
case "${REPO_ROOT}" in
    /mnt/*) bad "仓库在 Windows 盘（${REPO_ROOT}），请移到 ~/omnihand-o10-bench 再开发" ;;
    *) ok "仓库位于 Linux 文件系统：${REPO_ROOT}" ;;
esac

echo "    Python: $($PY --version 2>&1)  (${PY})"
if $PY -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' >/dev/null 2>&1; then
    ok "Python >= 3.10"
else
    bad "Python 版本过低，需要 >= 3.10"
fi

section "Python 环境"
if [ -x ".venv/bin/python" ]; then
    ok "虚拟环境存在：.venv"
    if [ -n "${VIRTUAL_ENV:-}" ]; then ok "当前 shell 已激活虚拟环境"; else warn "虚拟环境未激活：source .venv/bin/activate"; fi
else
    bad "没有 .venv，先运行 ./scripts/setup_env.sh"
fi

check_module() {
    local module="$1" required="$2" hint="$3"
    if $PY -c "import ${module}" >/dev/null 2>&1; then
        ok "Python 包 ${module}"
    elif [ "${required}" = "required" ]; then
        bad "缺少 ${module}（${hint}）"
    else
        warn "缺少 ${module}（可选，${hint}）"
    fi
}

check_module yaml required "pip install -r requirements.txt"
check_module numpy required "pip install -r requirements.txt"
check_module cv2 optional "pip install -e '.[vision]'"
check_module pupil_apriltags optional "pip install -e '.[vision]'"
check_module mujoco optional "pip install -e '.[sim]'"
check_module omnihand optional "运行 ./scripts/setup_env.sh，或见 docs/sdk_install.md"

section "官方资产与 SDK"
[ -f "assets/omnihand_description/urdf/omnihand_right.urdf" ] \
    && ok "官方 URDF 在库" || bad "assets/omnihand_description/urdf 缺失"
[ -f "assets/omnihand_description/mjcf/omnihand_right.xml" ] \
    && ok "官方 MuJoCo 模型在库" || bad "assets/omnihand_description/mjcf 缺失"
if [ -d "third_party/omnihand_sdk" ] || [ -d "third_party/agilink_omnihand_sdk" ]; then
    ok "官方 SDK 发布包已就位"
else
    warn "未下载 SDK 发布包：./scripts/setup_env.sh"
fi

section "CAN 链路（没有硬件时可忽略）"
if ip link show can0 >/dev/null 2>&1; then
    state=$(ip -details link show can0 2>/dev/null | grep -o "state [A-Z]*" | head -1)
    ok "can0 存在（${state:-state UNKNOWN}）"
else
    warn "can0 不存在：插上 CAN-FD 适配器后运行 ./scripts/bringup_can.sh（会自动 usbipd attach）"
fi

section "代码与测试"
$PY -m pytest >/tmp/self_check_pytest.log 2>&1
if [ $? -eq 0 ]; then
    summary=$(grep -oE "[0-9]+ passed[^ ]*" /tmp/self_check_pytest.log | tail -1)
    ok "pytest 通过（${summary:-done}）"
else
    bad "pytest 失败，看 /tmp/self_check_pytest.log"
fi

$PY sim/urdf_check.py >/tmp/self_check_urdf.log 2>&1
if [ $? -eq 0 ]; then
    ok "URDF 与真机限位表一致"
else
    bad "URDF 校验失败，看 /tmp/self_check_urdf.log"
fi

section "Git"
branch=$(git rev-parse --abbrev-ref HEAD 2>/dev/null || echo "?")
echo "    当前分支：${branch}"
if [ "${branch}" = "main" ]; then
    warn "你在 main 上，开发请用 dev/<你的名字> 分支"
else
    ok "在开发分支上"
fi
if [ -n "$(git status --porcelain 2>/dev/null)" ]; then
    warn "有未提交改动，收工前记得 commit + push"
else
    ok "工作区干净"
fi

echo
echo "──────────────────────────────────────"
if [ "${FAILS}" -eq 0 ]; then
    echo "${G}结果：通过（${WARNS} 个提醒）${N}"
    exit 0
fi
echo "${R}结果：${FAILS} 项必须修复，${WARNS} 个提醒${N}"
exit 1
