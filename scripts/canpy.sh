#!/usr/bin/env bash
# 用「带 CAP_NET_RAW 的 venv 解释器」运行脚本。
# 背景：系统 python 不能加 raw-socket 能力（会让 ROS 的 rclpy 失效，见 CS625 手册 §93），
#       所以能力放在 .venv/bin/python3-cap 这份独立副本上，venv 的 python3 指向它。
#       本包装器只是显式入口（等价于激活 venv），等价于 `source .venv/bin/activate && python3 "$@"`。
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY="$HERE/.venv/bin/python"
[ -x "$PY" ] || { echo "找不到 $PY；先 ./scripts/setup_env.sh" >&2; exit 1; }
if [ -z "$(getcap "$HERE/.venv/bin/python3-cap" 2>/dev/null)" ]; then
  echo "[canpy] 警告：.venv/bin/python3-cap 没有 CAP_NET_RAW，bind CAN 接口会失败。" >&2
  echo "[canpy]       修复：sudo setcap cap_net_raw+ep $HERE/.venv/bin/python3-cap" >&2
fi
exec "$PY" "$@"
