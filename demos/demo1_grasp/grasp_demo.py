"""Demo 1 最小可跑脚本：张开 → 预抓握 → 闭合 → 保持 → 张开 → 记录。

默认 **dry-run**，只打印姿态序列、不连硬件；真要动手必须显式加 `--yes`。

用法::

    # 先看计划（不连手）
    python3 demos/demo1_grasp/grasp_demo.py --object 海绵块

    # 真机执行（确认电源限流 1.50 A、手固定、周围无人）
    python3 demos/demo1_grasp/grasp_demo.py --object 海绵块 --yes --hold 1.5

    # 记录到 CSV
    python3 demos/demo1_grasp/grasp_demo.py --object 海绵块 --yes --record
"""

from __future__ import annotations

import argparse
import csv
import sys
import time
from datetime import datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from core_sdk import SafeOmniHand  # noqa: E402
from demos.demo1_grasp.poses import (  # noqa: E402
    POSES,
    get_pose,
    suggest_pose,
    validate_pose,
)

RESULTS_DIR = Path(__file__).resolve().parent / "results"
CSV_HEADER = [
    "timestamp",
    "operator",
    "object",
    "pose",
    "speed_scale",
    "hold_s",
    "result",
    "notes",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Demo 1 抓握最小闭环")
    parser.add_argument("--config", default="config/o10_config.yaml", help="配置文件")
    parser.add_argument("--object", default="海绵块", help="测试物体名（影响推荐姿态）")
    parser.add_argument("--pose", default=None, help=f"指定姿态，可选：{', '.join(POSES)}")
    parser.add_argument("--hold", type=float, default=1.0, help="闭合后保持秒数")
    parser.add_argument("--speed-scale", type=float, default=None, help="速度放缩，默认取配置")
    parser.add_argument("--operator", default="", help="记录用：操作人")
    parser.add_argument("--record", action="store_true", help="写入 results/ 下的 CSV")
    parser.add_argument("--yes", action="store_true", help="确认真机运动（默认 dry-run）")
    return parser.parse_args()


def build_sequence(pose_name: str) -> list[tuple[str, list[float]]]:
    """抓取序列：张开 → 预抓握 → 目标姿态。"""
    return [
        ("open", get_pose("open")),
        ("pre_grasp", get_pose("pre_grasp")),
        (pose_name, get_pose(pose_name)),
    ]


def write_record(row: dict) -> Path:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = RESULTS_DIR / f"demo1_{stamp}.csv"
    new_file = not path.exists()
    with open(path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_HEADER)
        if new_file:
            writer.writeheader()
        writer.writerow(row)
    return path


def main() -> int:
    args = parse_args()
    pose_name = args.pose or suggest_pose(args.object)
    if pose_name not in POSES:
        print(f"❌ 未知姿态 {pose_name!r}，可选：{', '.join(POSES)}", file=sys.stderr)
        return 2

    sequence = build_sequence(pose_name)
    for name, angles in sequence:
        validate_pose(name, angles)

    print(f"[计划] 物体={args.object}  姿态={pose_name}  保持={args.hold}s")
    for name, angles in sequence:
        print(f"  {name:10s} {[round(v, 3) for v in angles]}")

    if not args.yes:
        print("\n[dry-run] 未连接硬件。确认后加 --yes 执行。")
        return 0

    hand = SafeOmniHand.from_yaml(args.config)
    if not hand.init():
        print("❌ 初始化失败：检查 24V 供电、can0、CAN_H/CAN_L。", file=sys.stderr)
        return 1

    print("\n⚠️ 即将运动：确认限流 1.50 A、底座固定、手部无人。")
    try:
        for name, angles in sequence:
            print(f"→ 移动到 {name}")
            hand.move_to(angles, speed_scale=args.speed_scale)
            time.sleep(0.2)

        print(f"→ 保持 {args.hold}s")
        time.sleep(args.hold)

        result, notes = "ok", ""

    except KeyboardInterrupt:
        result, notes = "aborted", "operator interrupt"
        print("\n已中断，正在张开五指 ...", file=sys.stderr)
    finally:
        hand.open_pose(speed_scale=args.speed_scale)

    if args.record:
        path = write_record(
            {
                "timestamp": datetime.now().isoformat(timespec="seconds"),
                "operator": args.operator,
                "object": args.object,
                "pose": pose_name,
                "speed_scale": args.speed_scale if args.speed_scale is not None else hand.speed_scale,
                "hold_s": args.hold,
                "result": result,
                "notes": notes,
            }
        )
        print(f"[record] 已写入 {path}")

    print("✅ 完成，已回到张开位。")
    return 0 if result == "ok" else 130


if __name__ == "__main__":
    raise SystemExit(main())
