#!/usr/bin/env python3
"""两个固定演示动作（交给师弟直接跑）。

1) quick  —— 快速闭合到握拳，再快速张开；循环播放，展示响应速度
2) pinch  —— 食指 + 拇指捏合，**其余三指保持张开不变**（类似 🤌）

默认 dry-run；真机必须加 `--yes`。全程经 SafeOmniHand：
开始前 preflight（错误/温度/限位），结束（含异常中断）一定张开五指。

用法：
    python3 demos/demo1_grasp/fixed_demos.py --demo quick            # 看计划
    python3 demos/demo1_grasp/fixed_demos.py --demo quick --yes --cycles 5 --speed 1.0
    python3 demos/demo1_grasp/fixed_demos.py --demo pinch --yes --cycles 3 --speed 0.5
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from core_sdk import SafeOmniHand  # noqa: E402
from demos.demo1_grasp.poses import get_pose  # noqa: E402

DEMOS = {
    "quick": ("fist", "快速闭合握拳 → 快速张开"),
    "pinch": ("index_thumb_pinch", "食指+拇指捏合，其余三指保持张开"),
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="固定演示动作：快速开合 / 食指拇指捏合")
    parser.add_argument("--demo", choices=sorted(DEMOS), default="quick")
    parser.add_argument("--config", default="config/o10_config.yaml")
    parser.add_argument("--connection", choices=["socketcan", "zlgcan", "usb"], default=None)
    parser.add_argument("--speed", type=float, default=1.0, help="速度放缩（quick 建议 1.0，pinch 建议 0.4）")
    parser.add_argument("--cycles", type=int, default=3, help="循环次数")
    parser.add_argument("--hold", type=float, default=0.4, help="到位后停留秒数")
    parser.add_argument("--current", type=int, default=600, help="闭合时的电流保护上限 mA")
    parser.add_argument("--yes", action="store_true", help="确认真机动作（默认 dry-run）")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    pose_name, desc = DEMOS[args.demo]
    target = get_pose(pose_name)

    print(f"[演示] {args.demo} —— {desc}")
    print(f"  姿态={pose_name}  循环={args.cycles}  速度={args.speed}  停留={args.hold}s  电流保护={args.current}mA")
    print(f"  open {[round(v, 3) for v in get_pose('open')]}")
    print(f"  {pose_name:<18} {[round(v, 3) for v in target]}")

    if not args.yes:
        print("\n[dry-run] 未连接硬件。确认后加 --yes 执行。")
        return 0

    hand = SafeOmniHand.from_yaml(args.config, connection=args.connection)
    if not hand.init():
        print("❌ 初始化失败：检查 24V、can0、CAN_H/L", file=sys.stderr)
        return 1

    pre = hand.preflight()
    print(f"[preflight] 温度峰值 {pre['peak_temperature_c']}℃  电流 {pre['currents']}")
    if pre["peak_temperature_c"] > 50:
        print("⚠️ 起始温度偏高，建议先散热再做快速演示")

    done = 0
    try:
        hand.move_to(get_pose("open"), speed_scale=args.speed)
        for cycle in range(1, args.cycles + 1):
            # 闭合（带电流保护：顶住硬物时会提前停并自动回退卸力）
            hand.move_to(target, speed_scale=args.speed, stop_on_current_ma=args.current, feedback_every_n=2)
            reason = hand.last_move_info.get("reason", "")
            peak = max(hand.get_currents(), default=0)
            print(f"  [{cycle}/{args.cycles}] 闭合 {peak} mA  {reason}")
            if args.hold > 0:
                hand.settle(args.hold)
            # 张开
            hand.move_to(get_pose("open"), speed_scale=args.speed)
            done += 1
    except KeyboardInterrupt:
        print("\n已中断，正在张开 ...", file=sys.stderr)
    finally:
        hand.release()
        hand.open_pose(speed_scale=0.4)
        print(f"完成 {done}/{args.cycles} 次，已张开五指。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
