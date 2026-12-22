#!/usr/bin/env python3
"""固定演示动作（交给师弟直接跑）。

1) quick  —— 快速闭合到握拳，再快速张开；循环播放，展示响应速度
2) pinch  —— 食指 + 拇指捏合，**其余三指保持张开不变**（类似 🤌）
3) peace  —— 比耶：食指 + 中指伸展，无名指 + 小指收进掌心，拇指压在收起的两指上
4) flow   —— 连招：比耶 → 握拳 → 比中指（每段之间不张开，结尾统一张开）

默认 dry-run；真机必须加 `--yes`。全程经 SafeOmniHand：
开始前 preflight（错误/温度/限位），结束（含异常中断）一定张开五指。

用法：
    python3 demos/demo1_grasp/fixed_demos.py --demo quick            # 看计划
    python3 demos/demo1_grasp/fixed_demos.py --demo quick --yes --cycles 5 --speed 1.0
    python3 demos/demo1_grasp/fixed_demos.py --demo pinch --yes --cycles 3 --speed 0.5
    python3 demos/demo1_grasp/fixed_demos.py --demo peace --yes --cycles 2            # 默认 speed 1.2 / hold 1.0
    python3 demos/demo1_grasp/fixed_demos.py --demo flow  --yes --cycles 1            # 比耶 → 握拳 → 比中指，speed 1.2
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from core_sdk import SafeOmniHand, SafetyError, safe_finish  # noqa: E402
from demos.demo1_grasp.poses import get_pose  # noqa: E402

# demo 名 -> 姿态 / 说明 / 推荐速度 / 推荐保持秒数
DEMOS = {
    "quick": {"pose": "fist", "desc": "快速闭合握拳 → 快速张开", "speed": 1.0, "hold": 0.4},
    "pinch": {
        "pose": "index_thumb_pinch",
        "desc": "食指+拇指捏合，其余三指保持张开",
        "speed": 0.5,
        "hold": 0.4,
    },
    "peace_fit": {
        "pose": "peace_fit",
        "desc": "比耶（贴紧版）：拇指刚刚贴到收起的小指上，不压死",
        "speed": 1.2,
        "hold": 1.0,
    },
    "peace": {
        "pose": "peace",
        "desc": "比耶：食指+中指伸展，无名指+小指收拢，拇指压住",
        # 2026-12-18 真机实测：0.6 / 1.0 / 1.5 三档都平滑完成，峰值电流 ≤31 mA。
        # 默认取 1.2 兼顾速度与余量；想更快可 --speed 1.5（已实测干净，勿超 1.5）。
        "speed": 1.2,
        "hold": 1.0,
    },
    "flow": {
        # 连招：比耶（peace_fit）→ 握拳（fist）→ 比中指（middle）。
        # 段与段之间不张开，保持连续；一轮结束才回到全伸位。
        # 速度沿用 2026-12-18 比耶真机验证过的 1.2。
        "poses": ["peace_fit", "fist", "middle"],
        "desc": "连招：比耶 → 握拳 → 比中指（speed 1.2，段间不张开）",
        "speed": 1.2,
        "hold": 1.0,
    },
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="固定演示动作：快速开合 / 食指拇指捏合 / 比耶 / 比耶→握拳→中指连招")
    parser.add_argument("--demo", choices=sorted(DEMOS), default="quick")
    parser.add_argument("--config", default="config/o10_config.yaml")
    parser.add_argument("--connection", choices=["socketcan", "zlgcan", "usb"], default=None)
    parser.add_argument("--speed", type=float, default=None, help="速度放缩（不填则用该演示的推荐值）")
    parser.add_argument("--cycles", type=int, default=3, help="循环次数")
    parser.add_argument("--hold", type=float, default=None, help="到位后停留秒数（不填则用推荐值）")
    parser.add_argument("--current", type=int, default=600, help="闭合时的电流保护上限 mA")
    parser.add_argument("--yes", action="store_true", help="确认真机动作（默认 dry-run）")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    demo = DEMOS[args.demo]
    desc = demo["desc"]
    poses = list(demo.get("poses") or [demo["pose"]])
    speed = float(demo["speed"] if args.speed is None else args.speed)
    hold = float(demo["hold"] if args.hold is None else args.hold)

    print(f"[演示] {args.demo} —— {desc}")
    print(f"  姿态序列={' → '.join(poses)}  循环={args.cycles}  速度={speed}  停留={hold}s  电流保护={args.current}mA")
    print(f"  open {[round(v, 3) for v in get_pose('open')]}")
    for name in poses:
        print(f"  {name:<18} {[round(v, 3) for v in get_pose(name)]}")

    if not args.yes:
        print("\n[dry-run] 未连接硬件。确认后加 --yes 执行。")
        return 0

    hand = SafeOmniHand.from_yaml(args.config, connection=args.connection)
    if not hand.init():
        print("❌ 初始化失败：检查 24V、can0、CAN_H/L", file=sys.stderr)
        return 1

    try:
        pre = hand.preflight()
    except SafetyError as exc:
        print(f"❌ 动作前安全预检失败：{exc}", file=sys.stderr)
        print("   已拒绝动作；请立即断电检查。", file=sys.stderr)
        return 1
    print(f"[preflight] 温度峰值 {pre['peak_temperature_c']}℃  电流 {pre['currents']}")
    if pre["peak_temperature_c"] > 50:
        print("⚠️ 起始温度偏高，建议先散热再做快速演示")

    done = 0
    exit_code = 0
    try:
        hand.move_to(get_pose("open"), speed_scale=speed)
        for cycle in range(1, args.cycles + 1):
            for index, pose_name in enumerate(poses, start=1):
                # 带电流保护：顶住时会提前停并自动回退卸力
                hand.move_to(
                    get_pose(pose_name),
                    speed_scale=speed,
                    stop_on_current_ma=args.current,
                    feedback_every_n=2,
                )
                reason = hand.last_move_info.get("reason", "")
                peak = max(hand.get_currents(), default=0)
                print(f"  [{cycle}/{args.cycles}] {index}/{len(poses)} {pose_name} {peak} mA  {reason}")
                if hold > 0:
                    hand.settle(hold)
            # 一轮结束回到全伸位
            hand.move_to(get_pose("open"), speed_scale=speed)
            done += 1
    except KeyboardInterrupt:
        print("\n已中断，正在张开 ...", file=sys.stderr)
        exit_code = 130
    except SafetyError as exc:
        print(f"\n❌ 安全层中止：{exc}\n正在张开 ...", file=sys.stderr)
        exit_code = 1
    finally:
        safe_finish(hand)
        print(f"完成 {done}/{args.cycles} 轮，已张开五指。")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
