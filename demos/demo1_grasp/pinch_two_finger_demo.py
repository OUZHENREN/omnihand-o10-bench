#!/usr/bin/env python3
"""固定演示：食指 + 中指与拇指对捏（"二指捏"），可重复播放。

用途：作为固定 DEMO 动作，用来展示手部精细动作与限力能力。
默认 **dry-run**，只打印计划；真机必须加 `--yes`。

用法：
    python3 demos/demo1_grasp/pinch_two_finger_demo.py                 # 看计划
    python3 demos/demo1_grasp/pinch_two_finger_demo.py --yes --repeat 3 # 真机演示

安全：全程经 SafeOmniHand；开始前 preflight（错误标志/温度/限位），
夹持用 squeeze_to_current 限力（默认 350 mA），结束时一定张开。
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from core_sdk import SafeOmniHand  # noqa: E402
from demos.demo1_grasp.poses import get_pose  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="二指捏固定演示（食指+中指 + 拇指）")
    parser.add_argument("--config", default="config/o10_config.yaml")
    parser.add_argument("--connection", choices=["socketcan", "usb", "rs485"], default=None)
    parser.add_argument("--pose", default="pinch2", help="默认 pinch2（食指+中指捏合）")
    parser.add_argument("--speed-scale", type=float, default=0.3)
    parser.add_argument("--current", type=int, default=None, help="夹持限力 mA（默认取配置 hold_current_ma）")
    parser.add_argument("--hold", type=float, default=1.5, help="捏住保持秒数")
    parser.add_argument("--repeat", type=int, default=1, help="重复次数")
    parser.add_argument("--yes", action="store_true", help="确认真机动作（默认 dry-run）")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    pose = get_pose(args.pose)

    print(f"[计划] 姿态={args.pose}  限力={args.current or '配置默认'}mA  保持={args.hold}s  次数={args.repeat}")
    print(f"  open      {[round(v, 3) for v in get_pose('open')]}")
    print(f"  pre_grasp {[round(v, 3) for v in get_pose('pre_grasp')]}")
    print(f"  {args.pose:<9} {[round(v, 3) for v in pose]}")

    if not args.yes:
        print("\n[dry-run] 未连接硬件。确认后加 --yes 执行。")
        return 0

    hand = SafeOmniHand.from_yaml(args.config, connection=args.connection)
    if not hand.init():
        print("❌ 初始化失败：检查 24V、can0、CAN_H/L", file=sys.stderr)
        return 1

    info = hand.preflight()
    print(f"[preflight] 温度峰值 {info['peak_temperature_c']}℃  电流 {info['currents']}")

    ok = 0
    try:
        for cycle in range(1, args.repeat + 1):
            print(f"\n=== 第 {cycle}/{args.repeat} 次 ===")
            hand.move_to(get_pose("open"), speed_scale=args.speed_scale)
            hand.move_to(get_pose("pre_grasp"), speed_scale=args.speed_scale)
            result = hand.squeeze_to_current(
                pose,
                current_ma=args.current,
                speed_scale=args.speed_scale,
                squeeze_extra_rad=0.12,
                hold_s=args.hold,
            )
            print(
                f"  捏合: contacted={result['contacted']} peak={result['peak_ma']}mA "
                f"保持电流={result['currents']}  原因={result['reason']}"
            )
            ok += 1
    except KeyboardInterrupt:
        print("\n已中断，正在张开 ...", file=sys.stderr)
    finally:
        hand.release()
        hand.open_pose(speed_scale=args.speed_scale)
        print(f"\n完成 {ok}/{args.repeat} 次，已张开五指。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
