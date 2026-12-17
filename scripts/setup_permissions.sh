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

echo "[4/4] 安装 CAN 免密配置 helper（之后 bringup/smoke 拉起 CAN 不再要 sudo）"
cat > /usr/local/sbin/omnihand-can-up.sh <<'EOF'
#!/usr/bin/env bash
# 由 omnihand-o10-bench/scripts/setup_permissions.sh 安装：把第一块 can 接口配成 1M/5M FD。
# 参数固定（安全兜底）；需要自定义波特率请直接跑 scripts/bringup_can.sh。
set -euo pipefail
IFACE="can0"
if ! ip link show "${IFACE}" >/dev/null 2>&1; then
    for f in /sys/class/net/can*; do
        [ -e "${f}" ] && { IFACE="$(basename "${f}")"; break; }
    done
fi
if ! ip link show "${IFACE}" >/dev/null 2>&1; then
    echo "[omnihand-can-up] 没有 can 接口（先 usbipd attach）" >&2
    exit 1
fi
ip link set "${IFACE}" down 2>/dev/null || true
ip link set "${IFACE}" up type can bitrate 1000000 dbitrate 5000000 \
    sample-point 0.8 dsample-point 0.75 fd on
ip -details link show "${IFACE}"
EOF
chmod 0755 /usr/local/sbin/omnihand-can-up.sh
echo "   ✅ /usr/local/sbin/omnihand-can-up.sh"

cat > /etc/sudoers.d/omnihand-can <<'EOF'
# 由 omnihand-o10-bench/scripts/setup_permissions.sh 安装：允许 sudo 组免密拉起 CAN。
%sudo ALL=(root) NOPASSWD: /usr/local/sbin/omnihand-can-up.sh
EOF
chmod 0440 /etc/sudoers.d/omnihand-can
if visudo -cf /etc/sudoers.d/omnihand-can >/dev/null 2>&1; then
    echo "   ✅ /etc/sudoers.d/omnihand-can（免密）"
else
    echo "   ❌ sudoers 校验失败，已回滚"
    rm -f /etc/sudoers.d/omnihand-can
fi
echo "全部完成。之后 python/check_hardware/candump 以及 CAN 拉起都不再需要 sudo。"
