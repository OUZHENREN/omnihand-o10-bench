#!/usr/bin/env bash
set -euo pipefail

IFACE="${1:-can0}"
BITRATE="${2:-1000000}"
DBITRATE="${3:-5000000}"

echo "[bringup_can] Resetting ${IFACE} (bitrate=${BITRATE}, dbitrate=${DBITRATE}, fd=on)..."
sudo ip link set "${IFACE}" down 2>/dev/null || true
# 官方推荐的采样点：仲裁域 80% / 数据域 75%（见 agilink_omnihand_sdk/doc/zh_cn/SOCKETCAN_SETUP.md）
sudo ip link set "${IFACE}" up type can bitrate "${BITRATE}" dbitrate "${DBITRATE}" \
    sample-point 0.8 dsample-point 0.75 fd on

ip -details link show "${IFACE}"
echo "[bringup_can] ${IFACE} is UP. You can inspect traffic with: candump ${IFACE}"
