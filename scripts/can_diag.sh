#!/usr/bin/env bash
# CAN-FD 链路体检：驱动、接口、参数、总线是否有人说话。
# 用法：./scripts/can_diag.sh [can0]
set -uo pipefail
IFACE="${1:-can0}"

# candump / modprobe 需要 root；非 root 时自动提权重跑一次
if [ "$(id -u)" -ne 0 ]; then
    exec sudo -E bash "$0" "$@"
fi

echo "── 1. 内核模块 ────────────────────────────"
if lsmod | grep -q gs_usb; then
    echo "✅ gs_usb 已加载（CANable / candleLight 类适配器）"
elif lsmod | grep -q peak_usb; then
    echo "✅ peak_usb 已加载（PCAN 类适配器）"
else
    echo "⚠️  未见 gs_usb / peak_usb，尝试加载 gs_usb ..."
    sudo modprobe gs_usb 2>&1 | head -2 || true
fi

echo
echo "── 2. USB 设备（WSL 内看到的）────────────────"
if command -v lsusb >/dev/null; then
    lsusb | grep -iE "can|candle|gs_usb|peak|1d50|1209" || echo "（lsusb 里没有 CAN 设备：可能还没 usbipd attach）"
else
    echo "（未安装 usbutils：sudo apt install -y usbutils）"
fi

echo
echo "── 3. 网络接口 ────────────────────────────"
if ip link show "${IFACE}" >/dev/null 2>&1; then
    ip -details link show "${IFACE}"
else
    echo "❌ 没有 ${IFACE}"
    echo "   已存在的 can 接口：$(ls /sys/class/net | grep -E '^can' | tr '\n' ' ' || echo '无')"
    echo "   排查：dmesg | tail -30   看 gs_usb 有没有绑定设备"
    exit 1
fi

echo
echo "── 4. 期望参数 ────────────────────────────"
echo "   bitrate 1000000 / dbitrate 5000000 / sample-point 0.8 / dsample-point 0.75 / fd on"

echo
echo "── 5. 总线是否有数据（2 秒）───────────────"
FRAMES=0
if command -v candump >/dev/null; then
    OUT="$(timeout 2 candump "${IFACE}" 2>&1 | head -5)"
    if [ -n "${OUT}" ]; then
        echo "${OUT}"
        FRAMES=$(echo "${OUT}" | grep -c "can0\|${IFACE}")
    else
        echo "   （2 秒内无帧）"
    fi
else
    echo "（未安装 can-utils：sudo apt install -y can-utils）"
fi

echo
echo "── 6. 结论 ────────────────────────────────"
if [ "${FRAMES}" -gt 0 ]; then
    echo "✅ 总线上有帧。下一步：sudo .venv/bin/python scripts/check_hardware.py"
else
    echo "⚠️  静默不一定代表故障：灵巧手是【被动应答】设备，没有请求就不发帧。"
    echo "   真正的验证要主动查询（需要 CAP_NET_RAW，用 sudo）："
    echo "     sudo .venv/bin/python scripts/check_hardware.py"
    echo "   若这一步初始化失败 → 断电后把 H / L 两根对调再试。"
fi
