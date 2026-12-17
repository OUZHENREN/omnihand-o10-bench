#!/usr/bin/env bash
# 真机一键冒烟：默认只读（不改姿势），加 --move 才做一次低速张开。
# 插好真机后可直接跑：缺 can0 时会自动 usbipd attach + 加载驱动 + 配置 1M/5M FD。
# 用法：
#   ./scripts/smoke_real.sh            # 只读自检
#   ./scripts/smoke_real.sh --move     # 只读 + 张开一次（speed_scale 0.5）
set -uo pipefail
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${REPO}"

DO_MOVE=0
[ "${1:-}" = "--move" ] && DO_MOVE=1

PY="${REPO}/.venv/bin/python"
if [ "$(id -u)" -ne 0 ]; then
    REAL_PY="$(readlink -f "${PY}" 2>/dev/null || true)"
    if [ -z "${REAL_PY}" ] || ! getcap "${REAL_PY}" 2>/dev/null | grep -q "cap_net_raw"; then
        exec sudo -E bash "$0" "$@"
    fi
fi

fail=0

echo "=== 1. 接口检查（缺 can0 时自动拉起） ==="
can_ready() {
    ip link show can0 >/dev/null 2>&1 || return 1
    ip -details link show can0 2>/dev/null | grep -q "state UP" || return 1
    ip -details link show can0 2>/dev/null | grep -qE "fd on|<FD>" || return 1
    return 0
}
if ! can_ready; then
    echo "→ can0 未就绪，自动执行 bringup：usbipd attach → 加载驱动 → 1M/5M FD"
    if ! "${REPO}/scripts/bringup_can.sh"; then
        echo "❌ 自动拉起 can0 失败（详见上方提示）"
        echo "   手动兜底：usbipd attach 后运行 ./scripts/bringup_can.sh"
        exit 1
    fi
fi
if ! can_ready; then
    echo "❌ can0 仍未就绪"
    exit 1
fi
ip -details link show can0 | grep -E "state|bitrate|fd" | head -5
echo

echo "=== 2. 驱动检查 ==="
if lsmod | grep -qE "peak_usb|gs_usb"; then
    echo "✅ CAN 驱动已加载（$(lsmod | grep -oE 'peak_usb|gs_usb' | head -1)）"
elif [ -d /sys/class/net/can0 ]; then
    echo "✅ can0 驱动已就绪"
else
    echo "❌ 未检测到 peak_usb / gs_usb 驱动"
    fail=1
fi
echo

echo "=== 3. 只读自检（机型/关节/触觉） ==="
if ! "${PY}" scripts/check_hardware.py 2>&1 | grep -vE "^\[20" | tail -25; then
    echo "❌ check_hardware 失败"
    fail=1
fi
echo

if [ "${DO_MOVE}" -eq 1 ]; then
    echo "=== 4. 动作：低速张开（speed_scale 0.5） ==="
    echo "⚠️ 确认手部无人、周围无障碍，3 秒后开始..."
    sleep 3
    if "${PY}" scripts/open_pose.py --speed-scale 0.5 --yes --connection socketcan 2>&1 | grep -vE "^\[20" | tail -4; then
        echo "✅ 动作完成"
    else
        echo "❌ 动作失败"
        fail=1
    fi
else
    echo "=== 4. 动作：已跳过（加 --move 才会动） ==="
fi

echo
if [ "${fail}" -eq 0 ]; then
    echo "✅ 冒烟通过"
else
    echo "❌ 冒烟存在失败项"
fi
exit "${fail}"
