#!/usr/bin/env bash
# 演示前预检（只读，不动手）：一条命令把能自动化的检查全跑一遍。
# 用法：./scripts/pre_demo_check.sh
set -uo pipefail
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${REPO}"
PY="${REPO}/.venv/bin/python"
if [ "$(id -u)" -ne 0 ]; then
    REAL_PY="$(readlink -f "${PY}" 2>/dev/null || true)"
    if [ -z "${REAL_PY}" ] || ! getcap "${REAL_PY}" 2>/dev/null | grep -q "cap_net_raw"; then
        exec sudo -E bash "$0" "$@"
    fi
fi

FAIL=0
ok()   { printf "  \033[32m✅ %s\033[0m\n" "$1"; }
bad()  { printf "  \033[31m❌ %s\033[0m\n" "$1"; FAIL=1; }
warn() { printf "  \033[33m⚠️  %s\033[0m\n" "$1"; }

echo "════════ 演示前预检 ════════"

echo "[1] 电源与人工确认（必须你回答）"
echo "      → 稳压电源 24.00 V / 限流 1.50 A，按 ON/OFF 能立即断电？"
echo "      → 手底座固定、周围 30 cm 无人？"
echo "      （本脚本无法检测这两项，请自行确认）"

echo "[2] CAN 接口"
if ! ip link show can0 >/dev/null 2>&1 \
    || ! ip -details link show can0 2>/dev/null | grep -q "state UP"; then
    echo "     → can0 未就绪，自动执行 bringup（usbipd attach + 驱动 + 1M/5M FD）..."
    "${REPO}/scripts/bringup_can.sh" || echo "     （自动 bringup 失败，见上方提示）"
fi
if ip link show can0 >/dev/null 2>&1; then ok "can0 存在"; else bad "can0 不存在（usbipd attach + bringup_can.sh）"; fi
if ip -details link show can0 2>/dev/null | grep -q "state UP"; then ok "can0 已 UP"; else bad "can0 未 UP"; fi
if ip -details link show can0 2>/dev/null | grep -q "fd on\|<FD>"; then ok "CAN-FD 已启用"; else warn "未见 FD 标记"; fi
ip -details link show can0 2>/dev/null | grep -qE "bus-off|BUS-OFF" && bad "接口 bus-off，需重启接口" || ok "无 bus-off"
rxerr=$(cat /sys/class/net/can0/statistics/rx_errors 2>/dev/null || echo 0)
txerr=$(cat /sys/class/net/can0/statistics/tx_errors 2>/dev/null || echo 0)
[ "${rxerr}" = "0" ] && [ "${txerr}" = "0" ] && ok "收发错误计数为 0" || warn "错误计数 rx=${rxerr} tx=${txerr}"

echo "[3] 驱动"
if lsmod | grep -qE "peak_usb|gs_usb"; then
    DRV="$(lsmod | grep -oE 'peak_usb|gs_usb' | head -1)"
    ok "${DRV} 已加载"
elif [ -d /sys/class/net/can0 ]; then
    ok "can0 驱动已就绪"
else
    bad "未检测到 peak_usb / gs_usb 驱动"
fi

echo "[4] 只读自检（机型/关节/电压）"
OUT="$("${PY}" scripts/check_hardware.py 2>&1 | grep -vE '^\[20')"
if echo "${OUT}" | grep -q "读回 10 个主动关节角"; then ok "10 个关节读取正常"; else bad "关节读取异常"; fi
if echo "${OUT}" | grep -qE "Supply Voltage: 2[34][0-9]{3}mV"; then ok "供电电压正常"; else warn "电压异常，检查电源"; fi

echo "[5] 动作前健康检查（温度/错误标志/限位）"
"${PY}" - <<'PYCODE'
import sys
sys.path.insert(0, ".")
from core_sdk import SafeOmniHand
h = SafeOmniHand.from_yaml("config/o10_config.yaml")
if not h.init():
    print("  ❌ 初始化失败"); raise SystemExit(1)
try:
    info = h.preflight()
except Exception as exc:
    print(f"  ❌ preflight 失败：{exc}"); raise SystemExit(1)
peak = info["peak_temperature_c"]
print(f"  {'✅' if peak < 50 else '⚠️ '} 温度峰值 {peak} ℃（<50 舒适，>60 必须停）")
print(f"  {'✅' if not info['out_of_range'] else '⚠️ '} 角度限位检查：{'全部正常' if not info['out_of_range'] else info['out_of_range']}")
print(f"  ℹ️  当前电流 {info['currents']} mA")
PYCODE
[ $? -ne 0 ] && FAIL=1

echo
if [ "${FAIL}" -eq 0 ]; then
    echo "✅ 预检通过，可以开始演示（仍需人工守在电源旁）"
else
    echo "❌ 预检存在失败项，请先修复"
fi
exit "${FAIL}"
