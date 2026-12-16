#!/usr/bin/env bash
# 一次性授权：之后跑 CAN / 真机命令不再需要 sudo。
# 用法：sudo ./scripts/setup_permissions.sh
set -uo pipefail
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

if [ "$(id -u)" -ne 0 ]; then
    echo "需要 root：sudo $0" >&2
    exit 1
fi

echo "[1/4] 给 venv Python 对应的解释器加 CAP_NET_RAW（可直接开 CAN socket）"
PY=""
for cand in "${REPO_ROOT}/.venv/bin/python3" "${REPO_ROOT}/.venv/bin/python"; do
    if [ -e "${cand}" ]; then
        PY="${cand}"
        break
    fi
done
if [ -n "${PY}" ]; then
    REAL="$(readlink -f "${PY}")"
    if [ -f "${REAL}" ]; then
        setcap cap_net_raw+ep "${REAL}" && echo "   ✅ ${REAL} (via ${PY})"
    else
        echo "   ⚠️ 解析不到真实解释器：${PY} -> ${REAL}"
    fi
else
    echo "   ⚠️ 没找到 .venv/bin/python3，先跑 ./scripts/setup_workstation.sh"
fi

echo "[2/4] 给 can-utils 加 CAP_NET_RAW"
for bin in /usr/bin/candump /usr/bin/cansend /usr/bin/cangw /usr/bin/canplayer; do
    [ -x "${bin}" ] && setcap cap_net_raw+ep "${bin}" && echo "   ✅ ${bin}"
done

echo "[3/4] udev：让 /dev/ttyACM* 归 dialout 组"
cat > /etc/udev/rules.d/99-omnihand.rules <<'EOF'
SUBSYSTEM=="tty", ATTRS{idVendor}=="0483", ATTRS{idProduct}=="5740", MODE="0660", GROUP="dialout"
EOF
udevadm control --reload-rules >/dev/null 2>&1 || true
echo "   ✅ /etc/udev/rules.d/99-omnihand.rules"

echo "[4/4] 可选：开机自动把 can0 配成 1M/5M"
if command -v systemctl >/dev/null 2>&1 && [ -d /run/systemd/system ]; then
    cat > /usr/local/sbin/omnihand-can-up.sh <<'EOF'
#!/usr/bin/env bash
for _ in $(seq 1 30); do [ -e /sys/class/net/can0 ] && break; sleep 1; done
[ -e /sys/class/net/can0 ] || exit 1
/sbin/ip link set can0 down 2>/dev/null || true
/sbin/ip link set can0 type can bitrate 1000000 dbitrate 5000000 sample-point 0.8 dsample-point 0.75 fd on
/sbin/ip link set can0 up
EOF
    chmod +x /usr/local/sbin/omnihand-can-up.sh
    cat > /etc/systemd/system/omnihand-can.service <<'EOF'
[Unit]
Description=OmniHand CAN-FD interface (1M/5M)
After=network.target

[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=/usr/local/sbin/omnihand-can-up.sh
Restart=on-failure
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF
    systemctl daemon-reload
    systemctl enable --now omnihand-can.service && echo "   ✅ systemd 已启用（插上适配器自动配好 can0）"
else
    echo "   ⚠️ systemd 不可用：每次开机跑一次 sudo ./scripts/bringup_can.sh"
fi
echo "全部完成。之后 python/check_hardware/candump 都不再需要 sudo。"
