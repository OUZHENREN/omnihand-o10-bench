"""视觉引导抓取（Demo 2 最小闭环）：拍一帧 → 选 tag → 选姿态 → 可选执行。

默认 **dry-run**：只打印"看到什么、打算用什么姿态"，不连手。
加 `--yes` 才会真机运动。

用法::

    python3 demos/demo2_vision_grasp/vision_grasp.py
    python3 demos/demo2_vision_grasp/vision_grasp.py --yes --speed-scale 0.5
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from core_sdk import SafeOmniHand, SafetyError, safe_finish  # noqa: E402
from demos.demo1_grasp.poses import available_poses, get_pose  # noqa: E402
from demos.demo2_vision_grasp.detect_tags import detect_once  # noqa: E402
from demos.demo2_vision_grasp.select import choose_pose, load_tag_map  # noqa: E402

DEFAULT_MAP = Path(__file__).resolve().parent / "tag_map.yaml"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Demo 2 视觉引导抓取")
    parser.add_argument("--config", default="config/o10_config.yaml")
    parser.add_argument("--connection", choices=["socketcan", "zlgcan", "usb"], default=None)
    parser.add_argument("--map", default=str(DEFAULT_MAP), help="tag_map.yaml 路径")
    parser.add_argument("--camera", type=int, default=0)
    parser.add_argument("--tag-size", type=float, default=0.04)
    parser.add_argument("--hold", type=float, default=1.0, help="抓取后保持秒数")
    parser.add_argument("--speed-scale", type=float, default=None)
    parser.add_argument("--yes", action="store_true", help="确认真机运动（默认 dry-run）")
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    mapping = load_tag_map(args.map)
    try:
        detections, frame = detect_once(camera=args.camera, tag_size=args.tag_size)
    except (RuntimeError, SystemExit) as exc:
        print(f"❌ {exc}", file=sys.stderr)
        return 1

    if not detections:
        print("❌ 画面里没有 tag，先确认 tag 平整、光照够、family=tag36h11")
        return 1

    height, width = frame.shape[:2]
    choice = choose_pose(detections, mapping, image_center=(width / 2, height / 2))
    if choice is None:
        print("❌ 检测到 tag，但没有一个在 tag_map.yaml 里")
        for det in detections:
            print(f"   tag_id={det.tag_id} center=({det.center_x:.0f},{det.center_y:.0f})")
        return 1

    known_poses = available_poses()
    if choice.pose not in known_poses:
        print(
            f"❌ tag_map 里的姿态 {choice.pose!r} 不存在，可选：{', '.join(sorted(known_poses))}",
            file=sys.stderr,
        )
        return 2

    print(
        f"[识别] tag={choice.tag_id} 物体={choice.object_name} "
        f"姿态={choice.pose} 距中心={choice.distance:.0f}px"
    )

    if not args.yes:
        print("\n[dry-run] 未连接硬件。确认后加 --yes 执行。")
        return 0

    hand = SafeOmniHand.from_yaml(args.config, connection=args.connection)
    if not hand.init():
        print("❌ 初始化失败：检查 24V 供电、can0、接线。", file=sys.stderr)
        return 1

    print("⚠️ 即将运动：确认限流 1.50 A、底座固定、手部无人。")
    try:
        pre = hand.preflight()
    except SafetyError as exc:
        print(f"❌ 动作前安全预检失败：{exc}", file=sys.stderr)
        print("   已拒绝运动；请立即断电检查。", file=sys.stderr)
        return 1
    print(f"[preflight] 温度峰值 {pre['peak_temperature_c']}℃  电流 {pre['currents']}")
    try:
        hand.move_to(get_pose("open"), speed_scale=args.speed_scale)
        hand.move_to(get_pose("pre_grasp"), speed_scale=args.speed_scale)
        hand.move_to(get_pose(choice.pose), speed_scale=args.speed_scale)
        if args.hold > 0:
            hand.hold(args.hold)
    except KeyboardInterrupt:
        print("\n已中断，正在张开五指 ...", file=sys.stderr)
        return 130
    except SafetyError as exc:
        print(f"\n❌ 安全层中止：{exc}\n正在张开五指 ...", file=sys.stderr)
        return 1
    finally:
        safe_finish(hand)

    print("✅ 完成，已回到张开位。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
