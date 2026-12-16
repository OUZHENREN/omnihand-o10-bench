#!/usr/bin/env python3
"""姿态库标定：把真机上摆好的姿态录进 config/poses.yaml。

用法：
    # 看当前姿态（不动机器）
    python3 scripts/calibrate_poses.py --show
    # 手动把手指摆到目标姿态后，录成 pose 名 "pinch_tuned"
    python3 scripts/calibrate_poses.py --capture pinch_tuned
    # 列出所有可用姿态（内置 + 已标定）
    python3 scripts/calibrate_poses.py --list
    # 让手走到某个姿态（真机会动，需 --yes）
    python3 scripts/calibrate_poses.py --goto pinch --yes --speed-scale 0.3

设计说明：录制的是**当前读回角度**，所以先把手指摆到位（手动或用 --goto 微调）。
写入后在 demo 里 get_pose("名字") 会自动优先用标定值。
"""

from __future__ import annotations

import argparse
import sys
from datetime import datetime
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core_sdk import SafeOmniHand  # noqa: E402
from core_sdk.limits import joints_for  # noqa: E402
from demos.demo1_grasp.poses import POSE_OVERRIDE_PATH, available_poses  # noqa: E402

JOINT_ORDER = [j.name for j in joints_for("RIGHT")]


def parse_args() -> argparse.Namespace:
    out = argparse.ArgumentParser(description="姿态库标定（录制/查看/回放）")
    out.add_argument("--capture", metavar="NAME", help="把当前姿态录成这个名称")
    out.add_argument("--show", action="store_true", help="打印当前关节角")
    out.add_argument("--list", action="store_true", help="列出内置与已标定姿态")
    out.add_argument("--goto", metavar="NAME", help="移动到指定姿态（真机会动）")
    out.add_argument("--connection", choices=["socketcan", "usb", "rs485"], default=None)
    out.add_argument("--speed-scale", type=float, default=0.3)
    out.add_argument("--yes", action="store_true", help="跳过动作确认")
    return out.parse_args()


def print_pose(angles: list[float]) -> None:
    for name, value in zip(JOINT_ORDER, angles, strict=True):
        print(f"  {name:<24} {value:+.4f} rad  ({value * 57.2958:+7.2f}°)")


def write_override(name: str, angles: list[float]) -> Path:
    data: dict[str, object] = {"updated": datetime.now().isoformat(timespec="seconds"), "poses": {}}
    if POSE_OVERRIDE_PATH.exists():
        loaded = yaml.safe_load(POSE_OVERRIDE_PATH.read_text(encoding="utf-8")) or {}
        if isinstance(loaded, dict):
            data.update({k: v for k, v in loaded.items() if k != "poses"})
            data["poses"] = dict(loaded.get("poses") or {})
    data["poses"][name] = [round(float(v), 5) for v in angles]
    data["updated"] = datetime.now().isoformat(timespec="seconds")
    POSE_OVERRIDE_PATH.parent.mkdir(parents=True, exist_ok=True)
    POSE_OVERRIDE_PATH.write_text(
        yaml.safe_dump(data, allow_unicode=True, sort_keys=True), encoding="utf-8"
    )
    return POSE_OVERRIDE_PATH


def main() -> int:
    args = parse_args()

    if args.list:
        calibrated: dict[str, object] = {}
        if POSE_OVERRIDE_PATH.exists():
            loaded = yaml.safe_load(POSE_OVERRIDE_PATH.read_text(encoding="utf-8")) or {}
            if isinstance(loaded, dict):
                calibrated = loaded.get("poses") or {}
        for name, values in sorted(available_poses().items()):
            origin = "标定" if name in calibrated else "内置"
            print(f"{name:<16} {origin:<6} {[round(v, 3) for v in values]}")
        return 0

    hand = SafeOmniHand.from_yaml(connection=args.connection)
    if not hand.init():
        print("❌ 初始化失败：检查 can0/连接", file=sys.stderr)
        return 1

    angles = hand.get_active_angles()

    if args.show or (not args.capture and not args.goto):
        print("当前姿态：")
        print_pose(angles)
        return 0

    if args.goto:
        from demos.demo1_grasp.poses import get_pose

        target = get_pose(args.goto)
        if not args.yes:
            print(f"即将移动到姿态 {args.goto}，速度 {args.speed_scale}。确认手部无人、无障碍后重跑并加 --yes")
            return 2
        hand.move_to(target, speed_scale=args.speed_scale)
        print(f"已移动到 {args.goto}")
        print_pose(hand.get_active_angles())
        return 0

    if args.capture:
        path = write_override(args.capture, angles)
        print(f"✅ 已录入手姿态 {args.capture} → {path}")
        print_pose(angles)
        print("提示：demo 里 get_pose() 会自动优先使用这个标定值。")
        return 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
