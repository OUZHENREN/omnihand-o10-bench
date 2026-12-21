#!/usr/bin/env bash
# 拉起 SocketCAN 接口（默认 can0）：必要时自动 usbipd attach + 加载驱动，再配置 1M/5M FD。
#
# 用法：
#   ./scripts/bringup_can.sh                    # 自动：attach → modprobe → 配置 can0
#   ./scripts/bringup_can.sh can0 1000000 5000000
#   ./scripts/bringup_can.sh --attach-only      # 只做 usbipd attach / 等接口（无需 root，可自检）
#
# 约定：
#   - `ip link` 配置需要 root，脚本会在配置阶段自动 `sudo -E` 重跑一次；
#   - `usbipd.exe` 始终以调用者（Windows 用户）身份执行，避免 root 下 WSL interop 权限问题；
#   - 已 attach 但接口名不是 can0 时，自动改用实际存在的 canN 并给出提醒。
set -euo pipefail

SELF="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/$(basename "${BASH_SOURCE[0]}")"

usage() {
    cat <<'EOF'
用法：
  ./scripts/bringup_can.sh                     # 自动：usbipd attach → modprobe → 配置 can0
  ./scripts/bringup_can.sh can0 1000000 5000000
  ./scripts/bringup_can.sh --attach-only       # 只做 usbipd attach / 等接口（无需 root）
EOF
}

ATTACH_ONLY=0
POS=()
for arg in "$@"; do
    case "${arg}" in
        --attach-only|--attach) ATTACH_ONLY=1 ;;
        -h|--help) usage; exit 0 ;;
        -*) echo "[bringup_can] 未知参数：${arg}" >&2; exit 2 ;;
        *) POS+=("${arg}") ;;
    esac
done
IFACE="${POS[0]:-can0}"
BITRATE="${POS[1]:-1000000}"
DBITRATE="${POS[2]:-5000000}"

log() { printf '[bringup_can] %s\n' "$*"; }

have_can_iface() { compgen -G "/sys/class/net/can*" >/dev/null 2>&1; }

first_can_iface() {
    local f
    for f in /sys/class/net/can*; do
        if [ -e "${f}" ]; then
            basename "${f}"
            return 0
        fi
    done
    return 1
}

usbipd_exe() {
    local p
    for p in \
        "/mnt/c/Program Files/usbipd-win/usbipd.exe" \
        "/mnt/c/Windows/System32/usbipd.exe" \
        "$(command -v usbipd.exe 2>/dev/null || true)"; do
        if [ -n "${p}" ] && [ -x "${p}" ]; then
            printf '%s\n' "${p}"
            return 0
        fi
    done
    return 1
}

# 以“调用者”身份运行（root 下通过 sudo 降权到 SUDO_USER，专供 usbipd.exe）
as_caller() {
    if [ "$(id -u)" -eq 0 ] && [ -n "${SUDO_USER:-}" ] && [ "${SUDO_USER}" != "root" ]; then
        sudo -u "${SUDO_USER}" -- "$@"
    else
        "$@"
    fi
}

# 确保 USB 适配器已 attach 到 WSL；只负责“挂上”，不等接口。
ensure_attach() {
    if have_can_iface; then
        return 0
    fi
    if ! grep -qi microsoft /proc/version 2>/dev/null; then
        log "非 WSL：跳过 usbipd（原生 Linux 由 udev 直接生成 can 接口）"
        return 0
    fi

    local exe out conn line busid state lstate
    if ! exe="$(usbipd_exe)"; then
        log "❌ WSL 内找不到 usbipd.exe"
        log "   Windows 侧安装：winget install --interactive --exact dorssel.usbipd-win"
        return 1
    fi
    if ! out="$(as_caller "${exe}" list 2>/dev/null)" || [ -z "${out}" ]; then
        log "❌ usbipd list 无输出：确认 Windows 侧 usbipd 服务在运行"
        return 1
    fi
    # 只看 Connected 段，避免误匹配 Persisted 里的同名设备
    conn="$(printf '%s\n' "${out}" | sed -n '1,/^Persisted:/p')"
    line="$(printf '%s\n' "${conn}" | grep -iE '0c72:|1d50:|1209:|xcan|pcan|candle|canable' | head -1 || true)"
    if [ -z "${line}" ]; then
        log "❌ usbipd 里看不到 CAN 适配器（VID 0c72 / 1d50 / 1209）"
        log "   → 检查 USB 线与接口；首次使用需在 Windows 管理员终端：usbipd bind --busid <BUSID>"
        return 1
    fi
    busid="$(printf '%s\n' "${line}" | awk '{print $1}')"
    state="$(printf '%s\n' "${line}" | grep -oiE 'Not shared|Shared|Attached' | head -1 || true)"
    lstate="$(printf '%s' "${state}" | tr '[:upper:]' '[:lower:]')"
    case "${lstate}" in
        attached)
            log "✅ CAN 适配器 ${busid} 已 attach 到 WSL" ;;
        shared)
            log "→ CAN 适配器 ${busid} 已共享但未 attach，自动 attach 到 WSL ..."
            if ! as_caller "${exe}" attach --wsl --busid "${busid}"; then
                log "❌ usbipd attach 失败（设备被占用？先关掉串口助手/厂商上位机）"
                return 1
            fi ;;
        *)
            log "❌ CAN 适配器 ${busid} 状态='${state:-未知}'，尚未共享给 WSL"
            log "   在 Windows 管理员终端执行一次：usbipd bind --busid ${busid}"
            return 1 ;;
    esac
    return 0
}

wait_for_iface() {
    local n="${1:-10}" i
    for i in $(seq 1 "$((n * 2))"); do
        have_can_iface && return 0
        sleep 0.5
    done
    return 1
}

# ── 阶段 0：先把适配器挂到 WSL（用户身份，无需 root）────────────────
if ! ensure_attach; then
    exit 1
fi

if [ "${ATTACH_ONLY}" -eq 1 ]; then
    if wait_for_iface 10; then
        log "✅ can 接口已就绪：$(first_can_iface)"
        ip -br link show 2>/dev/null | grep -E '^can' || true
        exit 0
    fi
    log "❌ attach 后 10s 内仍未出现 can 接口（可能缺驱动，跑完整 bringup_can.sh）"
    exit 1
fi

# attach 后内核注册 can0 有几百毫秒延迟；先等接口，避免免密 helper 抢跑失败
if ! wait_for_iface 10; then
    log "⚠️ attach 后 10s 内暂未出现 can 接口，继续尝试（可能需要加载驱动）"
fi

# ── 阶段 0.5：接口已按目标参数 UP 则直接复用，避免一键任务重复要 sudo ──
iface_up_ok() {
    local i="$1" cur curd
    ip -details link show "${i}" >/dev/null 2>&1 || return 1
    ip -details link show "${i}" 2>/dev/null | grep -q "state UP" || return 1
    ip -details link show "${i}" 2>/dev/null | grep -q "<FD>" || return 1
    cur="$(ip -details link show "${i}" 2>/dev/null | awk '/^[[:space:]]+bitrate /{print $2; exit}')"
    curd="$(ip -details link show "${i}" 2>/dev/null | awk '/^[[:space:]]+dbitrate /{print $2; exit}')"
    [ "${cur:-0}" = "${BITRATE}" ] && [ "${curd:-0}" = "${DBITRATE}" ]
}
if iface_up_ok "${IFACE}"; then
    log "✅ ${IFACE} 已 UP + FD（${BITRATE}/${DBITRATE}），直接复用，无需 root"
    exit 0
fi

# ── 阶段 1：配置需要 root ─────────────────────────────────────────
# 若已跑过 setup_permissions.sh，会安装免密 helper，这里直接调用即可（一键任务不弹密码）。
CAN_HELPER="${CAN_HELPER:-/usr/local/sbin/omnihand-can-up.sh}"
if [ "$(id -u)" -ne 0 ]; then
    if [ "${#POS[@]}" -eq 0 ] && [ -x "${CAN_HELPER}" ]; then
        if out="$(sudo -n "${CAN_HELPER}" 2>/dev/null)"; then
            printf '%s\n' "${out}"
            log "CAN 配置完成（免密 helper）"
            exit 0
        fi
    fi
    log "配置 ${IFACE} 需要 root，切换 sudo 重跑（一次输入密码；跑 sudo ./scripts/setup_permissions.sh 可免密）..."
    exec sudo -E bash "${SELF}" "${IFACE}" "${BITRATE}" "${DBITRATE}"
fi

# ── 阶段 2：root —— 加载驱动 + 等接口 + 配置 ──────────────────────
for m in peak_usb gs_usb; do
    if modprobe "${m}" 2>/dev/null; then
        log "✅ 已加载驱动 ${m}"
    fi
done

if ! wait_for_iface 10; then
    log "❌ 仍未检测到任何 can 接口"
    ip -br link show 2>/dev/null | grep -E '^can' || true
    log "   排查：dmesg | tail -30 看 peak_usb/gs_usb 是否绑定；再 ./scripts/can_diag.sh"
    exit 1
fi

if ! ip link show "${IFACE}" >/dev/null 2>&1; then
    alt="$(first_can_iface || true)"
    if [ -z "${alt}" ]; then
        log "❌ ${IFACE} 不存在且找不到其它 can 接口"
        exit 1
    fi
    log "⚠️ ${IFACE} 不存在，改用 ${alt}（记得同步 config/o10_config.yaml 的 can_interface）"
    IFACE="${alt}"
fi

log "重置 ${IFACE}（bitrate=${BITRATE}, dbitrate=${DBITRATE}, fd=on, 采样点 80%/75%）..."
ip link set "${IFACE}" down 2>/dev/null || true
# 官方推荐的采样点：仲裁域 80% / 数据域 75%（见 agilink_omnihand_sdk/doc/zh_cn/SOCKETCAN_SETUP.md）
ip link set "${IFACE}" up type can bitrate "${BITRATE}" dbitrate "${DBITRATE}" \
    sample-point 0.8 dsample-point 0.75 fd on

# 发送队列默认只有 10。50Hz 流送 + 每周期读错误/温度/电流时，队列容易排队到 >50ms，
# 表现为 SDK 报 "request timeout (50ms)"、读回空列表 → 误判通讯异常中止。放大到 1000。
ip link set "${IFACE}" txqueuelen 1000 2>/dev/null || true

ip -details link show "${IFACE}"
log "${IFACE} is UP. 查看流量：candump ${IFACE}"
