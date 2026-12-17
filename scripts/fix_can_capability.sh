#!/usr/bin/env bash
# 重建 venv 后恢复 CAN 能力（幂等，需要 sudo 执行 setcap 那一步）。
# 为什么要这么做：系统 python 不能带 raw-socket 能力（会破坏 ROS rclpy），
# 因此把 /usr/bin/python3.12 复制成 .venv/bin/python3-cap 并给它能力，
# 再让 venv 的 python3 指向这份副本。
set -euo pipefail
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV_BIN="$REPO/.venv/bin"
[ -d "$VENV_BIN" ] || { echo "没有 $VENV_BIN，先创建 venv" >&2; exit 1; }

if [ ! -x "$VENV_BIN/python3-cap" ]; then
  echo "[fix] 复制解释器 → $VENV_BIN/python3-cap"
  cp /usr/bin/python3.12 "$VENV_BIN/python3-cap"
fi
ln -sfn python3-cap "$VENV_BIN/python3"
ln -sfn python3       "$VENV_BIN/python"
ln -sfn python3       "$VENV_BIN/python3.12"

if [ -z "$(getcap "$VENV_BIN/python3-cap" 2>/dev/null)" ]; then
  echo "[fix] 需要 sudo 加能力："
  sudo setcap cap_net_raw+ep "$VENV_BIN/python3-cap"
fi
echo "[fix] 当前：$(getcap "$VENV_BIN/python3-cap")"
"$VENV_BIN/python" -c "import omnihand; print('[fix] omnihand 导入 OK')"
