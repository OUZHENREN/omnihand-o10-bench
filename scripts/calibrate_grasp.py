#!/usr/bin/env python3
"""夹持力/电流标定：逐档电流夹持，记录实测电流与角度，评估"多大电流能提住"。

安全：全程经 SafeOmniHand；电流上限受 config 的 grasp.max_current_ma 约束；
每档之间先张开，保持时间到就松开。**必须有人在场**，物体掉落/压扁立即断电。

用法：
    python3 scripts/calibrate_grasp.py --object 海绵块 --pose power --yes
    python3 scripts/calibrate_grasp.py --currents 80,120,160,200 --hold 2 --interactive --yes

产出：results/grasp_calib_<时间>.csv
"""

from __future__ import annotations

import argparse
import csv
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core_sdk import SafeOmniHand  # noqa: E402
from demos.demo1_grasp.poses import get_pose, suggest_pose  # noqa: E402

RESULTS_DIR = Path(__file__).resolve().parents[1] / "results"
CSV_HEADER = [
    "timestamp", "object", "pose", "current_cmd_ma",
    "peak_current_ma", "mean_current_ma", "angles_after", "slipped", "notes",
]


def parse_args() -> argparse.Namespace:
    out = argparse.ArgumentParser(description="夹持电流标定（真机）")
    out.add_argument("--object", default="海绵块")
    out.add_argument("--pose", default=None, help="不填按物体推荐")
    out.add_argument("--currents", default="80,120,160,200,250", help="逗号分隔，单位 mA")
    out.add_argument("--hold", type=float, default=2.0, help="每档保持秒数")
    out.add_argument("--speed-scale", type=float, default=0.3)
    out.add_argument("--connection", choices=["socketcan", "usb", "rs485"], default=None)
    out.add_argument("--interactive", action="store_true", help="每档结束后询问是否滑脱")
    out.add_argument("--yes", action="store_true", help="跳过动作确认")
    return out.parse_args()


def main() -> int:
    args = parse_args()
    pose_name = args.pose or suggest_pose(args.object)
    currents = [int(x) for x in args.currents.split(",") if x.strip()]

    hand = SafeOmniHand.from_yaml(connection=args.connection)
    if not hand.init():
        print("❌ 初始化失败", file=sys.stderr)
        return 1

    over = [c for c in currents if c > hand.grasp_max_current_ma]
    if over:
        print(f"❌ 这些电流超过安全上限 {hand.grasp_max_current_ma} mA：{over}", file=sys.stderr)
        return 1

    print(f"物体={args.object} 姿态={pose_name} 电流档={currents} mA 保持={args.hold}s")
    print("安全：限流 1.50 A、手周围无人、随时可按电源 ON/OFF 断电")
    if not args.yes:
        print("确认后重跑并加 --yes")
        return 2

    target = get_pose(pose_name)
    RESULTS_DIR.mkdir(exist_ok=True)
    path = RESULTS_DIR / f"grasp_calib_{datetime.now():%Y%m%d_%H%M%S}.csv"
    rows: list[dict[str, object]] = []

    for current in currents:
        hand.move_to(get_pose("open"), speed_scale=args.speed_scale)
        hand.move_to(get_pose("pre_grasp"), speed_scale=args.speed_scale)
        info = hand.close_until_contact(
            target,
            speed_scale=args.speed_scale,
            contact_current_ma=min(current, hand.contact_current_ma),
            hold_current_ma=current,
        )
        samples: list[list[int]] = []
        deadline = time.monotonic() + args.hold
        while time.monotonic() < deadline:
            samples.append(hand.get_currents())
            time.sleep(0.1)
        angles = hand.get_active_angles()

        peaks = [max(sample[i] for sample in samples) for i in range(10)] if samples else [0] * 10
        means = (
            [round(sum(s[i] for s in samples) / len(samples), 1) for i in range(10)] if samples else [0] * 10
        )
        slipped = ""
        if args.interactive:
            slipped = "1" if input(f"  电流 {current} mA：物体滑脱/压扁了吗？(y/N) ").strip().lower().startswith("y") else "0"

        rows.append(
            {
                "timestamp": datetime.now().isoformat(timespec="seconds"),
                "object": args.object,
                "pose": pose_name,
                "current_cmd_ma": current,
                "peak_current_ma": max(peaks),
                "mean_current_ma": max(means),
                "angles_after": " ".join(f"{a:.3f}" for a in angles),
                "slipped": slipped,
                "notes": str(info.get("reason", "")),
            }
        )
        print(f"  {current:>4} mA → 峰值 {max(peaks):>4} mA，接触={info.get('contacted')}")

    hand.move_to(get_pose("open"), speed_scale=args.speed_scale)
    hand.release()  # 释放混控，回到纯位置模式
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_HEADER)
        writer.writeheader()
        writer.writerows(rows)
    print(f"✅ 已写入 {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
