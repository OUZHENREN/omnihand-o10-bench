#!/usr/bin/env bash
# CAN 参数自动探测：依次尝试常见波特率组合，用只读查询判断手是否能应答。
# 只做只读请求（读厂商信息），绝不下发任何运动指令。
# 用法：./scripts/can_probe.sh [can0]
set -uo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
IFACE="${1:-can0}"
PY="${REPO}/.venv/bin/python"

if [ "$(id -u)" -ne 0 ]; then
    exec sudo -E bash "$0" "$@"
fi
if [ ! -x "${PY}" ]; then
    echo "❌ 找不到 ${PY}，先激活 .venv" >&2; exit 1
fi

probe_py() {
    "${PY}" - "$IFACE" <<'PYCODE' 2>&1 | grep -o "PROBE_RESULT|[A-Z_|]*" | head -1
import sys
iface = sys.argv[1]
try:
    from omnihand import OmniHand2025, HandType
    h = OmniHand2025.create_hand_socketcan(
        hand_type=HandType.RIGHT, hand_device_id=1, can_interface=iface)
    ok = bool(h.init())
    info = h.get_vendor_info() or ""
    s = str(info)
    model = ""
    for line in s.splitlines():
        if "Product Model" in line:
            model = line.split(":", 1)[1].strip().rstrip("]").strip()
    print("PROBE_RESULT|" + ("RESPOND" if model else "SILENT") + ("|init_ok" if ok else "|init_fail"))
except Exception as e:
    print("PROBE_RESULT|ERROR|" + type(e).__name__)
PYCODE
}

try_one() {
    local label="$1"; shift
    ip link set "${IFACE}" down 2>/dev/null
    if ! ip link set "${IFACE}" up type can "$@" 2>/dev/null; then
        printf "%-28s %s\n" "${label}" "参数不被驱动接受"
        return
    fi
    ip link set "${IFACE}" up 2>/dev/null
    local before after
    before=$(cat "/sys/class/net/${IFACE}/statistics/rx_packets" 2>/dev/null || echo 0)
    local result; result="$(probe_py)"
    result="${result#PROBE_RESULT|}"
    [ -z "${result}" ] && result="NO_OUTPUT"
    after=$(cat "/sys/class/net/${IFACE}/statistics/rx_packets" 2>/dev/null || echo 0)
    local state; state="$(ip -details link show "${IFACE}" 2>/dev/null | grep -o 'state [A-Z-]*' | head -1)"
    printf "%-28s %-22s rx:+%-6s %s\n" "${label}" "${result%%|*}" "$((after-before))" "${state}"
}

echo "======================================================"
echo " CAN 参数探测（只读，不会让手动）—— 接口 ${IFACE}"
echo "======================================================"
printf "%-28s %-22s %-9s %s\n" "配置" "应答" "本轮收帧" "接口状态"

try_one "经典 125k"      bitrate 125000
try_one "经典 250k"      bitrate 250000
try_one "经典 500k"      bitrate 500000
try_one "经典 1M"        bitrate 1000000
try_one "FD 500k/2M"     bitrate 500000 dbitrate 2000000 fd on
try_one "FD 1M/5M(默认)" bitrate 1000000 dbitrate 5000000 fd on

echo
echo "恢复默认 FD 1M/5M ..."
ip link set "${IFACE}" down 2>/dev/null
ip link set "${IFACE}" up type can bitrate 1000000 dbitrate 5000000 sample-point 0.8 dsample-point 0.75 fd on
ip link set "${IFACE}" up
echo
echo "判读："
echo "  任意一行出现 RESPOND  → 波特率不匹配，按那一行的参数改 bringup_can.sh / 询问供应商"
echo "  全部 SILENT           → 波特率不是原因：去查接线（对调 H/L、重做线头、量 120Ω）"
