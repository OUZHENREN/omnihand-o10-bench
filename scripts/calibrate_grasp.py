#!/usr/bin/env python3
"""夹持力/电流标定：逐档电流限力挤压，记录实测电流与角度，评估"多大电流能提住"。

安全：全程经 SafeOmniHand；电流上限受 config 的 grasp.max_current_ma 约束；
每档之间先张开，保持时间到立即松开再询问人工判定。**必须有人在场**，物体掉落/压扁立即断电。

用法：
    python3 scripts/calibrate_grasp.py --object 海绵块 --pose power
    python3 scripts/calibrate_grasp.py --currents 150,250,350 --hold 2 --interactive --yes

产出：demos/demo1_grasp/results/grasp_calib_<时间>.csv
"""

from __future__ import annotations

import argparse
import csv
import sys
from datetime import datetime
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core_sdk import SafeOmniHand, SafetyError, safe_finish  # noqa: E402
from demos.demo1_grasp.poses import get_pose, suggest_pose  # noqa: E402

RESULTS_DIR = Path(__file__).resolve().parents[1] / "demos" / "demo1_grasp" / "results"
CSV_HEADER = [
    "timestamp", "object", "pose", "current_cmd_ma",
    "peak_current_ma", "mean_current_ma", "angles_after", "slipped", "notes",
]


def parse_args() -> argparse.Namespace:
    out = argparse.ArgumentParser(description="夹持电流标定（真机）")
    out.add_argument("--config", default="config/o10_config.yaml", help="配置文件路径")
    out.add_argument("--object", default="海绵块")
    out.add_argument("--pose", default=None, help="不填按物体推荐")
    out.add_argument("--currents", default="150,250,350,450", help="逗号分隔，单位 mA")
    out.add_argument("--hold", type=float, default=2.0, help="每档保持秒数")
    out.add_argument("--squeeze-extra", type=float, default=0.12, help="挤压外推弧度")
    out.add_argument("--speed-scale", type=float, default=0.3)
    out.add_argument("--connection", choices=["socketcan", "zlgcan", "usb"], default=None)
    out.add_argument("--out-dir", default=str(RESULTS_DIR), help="CSV 输出目录")
    out.add_argument("--interactive", action="store_true", help="每档张开后询问是否滑脱")
    out.add_argument("--yes", action="store_true", help="确认真机动作（默认 dry-run）")
    return out.parse_args()


def _max_current_from_config(config_path: str) -> int:
    path = Path(config_path)
    if not path.exists():
        return 600
    cfg = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    grasp = cfg.get("grasp", {}) or {}
    return int(grasp.get("max_current_ma", 600))


def main() -> int:
    args = parse_args()
    pose_name = args.pose or suggest_pose(args.object)
    currents = [int(x) for x in args.currents.split(",") if x.strip()]
    target = get_pose(pose_name)

    max_allowed = _max_current_from_config(args.config)
    over = [c for c in currents if c <= 0 or c > max_allowed]
    if over:
        print(f"❌ 电流档超出安全范围 (1–{max_allowed} mA)：{over}", file=sys.stderr)
        return 1

    print(f"物体={args.object} 姿态={pose_name} 电流档={currents} mA 保持={args.hold}s")
    print("安全：限流 1.50 A、底座固定、手周围无人、随时可按电源 ON/OFF 断电")
    if not args.yes:
        print("[dry-run] 未连接硬件。确认后重跑并加 --yes")
        return 0

    hand = SafeOmniHand.from_yaml(args.config, connection=args.connection)
    if not hand.init():
        print("❌ 初始化失败：检查 24V 供电、can0、接线", file=sys.stderr)
        return 1

    try:
        pre = hand.preflight()
    except SafetyError as exc:
        print(f"❌ 动作前安全预检失败：{exc}", file=sys.stderr)
        print("   已拒绝标定运动；请立即断电检查。", file=sys.stderr)
        return 1
    print(f"[preflight] 温度峰值 {pre['peak_temperature_c']}℃  电流 {pre['currents']}")

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"grasp_calib_{datetime.now():%Y%m%d_%H%M%S}.csv"
    rows: list[dict[str, object]] = []
    exit_code = 0

    try:
        for current in currents:
            hand.move_to(get_pose("open"), speed_scale=args.speed_scale)
            hand.move_to(get_pose("pre_grasp"), speed_scale=args.speed_scale)
            info = hand.squeeze_to_current(
                target,
                current_ma=current,
                speed_scale=args.speed_scale,
                squeeze_extra_rad=args.squeeze_extra,
            )
            hold_info = hand.hold(args.hold)
            samples = hold_info["samples"]
            angles = hand.get_active_angles()
            # 先张开五指再询问人工判定，避免持续夹持等待输入导致发热
            hand.open_pose(speed_scale=args.speed_scale)

            peaks = [max(sample[i] for sample in samples) for i in range(10)] if samples else [0] * 10
            means = (
                [round(sum(s[i] for s in samples) / len(samples), 1) for i in range(10)]
                if samples
                else [0.0] * 10
            )
            peak_ma = max(int(info.get("peak_ma") or 0), max(peaks))
            slipped = ""
            if args.interactive:
                answer = input(f"  电流 {current} mA：物体滑脱/压扁了吗？(y/N) ").strip().lower()
                slipped = "1" if answer.startswith("y") else "0"

            rows.append(
                {
                    "timestamp": datetime.now().isoformat(timespec="seconds"),
                    "object": args.object,
                    "pose": pose_name,
                    "current_cmd_ma": current,
                    "peak_current_ma": peak_ma,
                    "mean_current_ma": max(means),
                    "angles_after": " ".join(f"{a:.3f}" for a in angles),
                    "slipped": slipped,
                    "notes": str(info.get("reason", "")),
                }
            )
            print(f"  {current:>4} mA → 峰值 {peak_ma:>4} mA，接触={info.get('contacted')}")
    except KeyboardInterrupt:
        print("\n已中断，正在张开五指 ...", file=sys.stderr)
        exit_code = 130
    except SafetyError as exc:
        print(f"\n❌ 安全层中止：{exc}\n正在张开五指 ...", file=sys.stderr)
        exit_code = 1
    finally:
        safe_finish(hand)

    if rows:
        with path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=CSV_HEADER)
            writer.writeheader()
            writer.writerows(rows)
        print(f"✅ 已写入 {path}")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
