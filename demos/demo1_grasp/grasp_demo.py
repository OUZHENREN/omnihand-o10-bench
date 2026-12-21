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

from core_sdk import SafeOmniHand, SafetyError, safe_finish  # noqa: E402
from demos.demo1_grasp.poses import (  # noqa: E402
    available_poses,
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
    "hold_current_ma",
    "contact_current_ma",
    "contacted",
    "peak_current_ma",
    "grasp_mode",
    "final_angles",
    "result",
    "notes",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Demo 1 抓握最小闭环")
    parser.add_argument("--config", default="config/o10_config.yaml", help="配置文件")
    parser.add_argument(
        "--connection",
        choices=["socketcan", "zlgcan", "usb"],
        default=None,
        help="覆盖配置中的连接方式",
    )
    parser.add_argument("--object", default="海绵块", help="测试物体名（影响推荐姿态）")
    parser.add_argument("--pose", default=None, help=f"指定姿态，可选：{', '.join(sorted(available_poses()))}")
    parser.add_argument("--hold", type=float, default=1.0, help="闭合后保持秒数")
    parser.add_argument("--hold-current", type=int, default=None,
                        help="夹持保持电流 mA（默认取配置 grasp.hold_current_ma）")
    parser.add_argument("--contact-current", type=int, default=None,
                        help="接触判定电流 mA（默认取配置 grasp.contact_current_ma）")
    parser.add_argument("--squeeze-current", type=int, default=None,
                        help="软物体用：按该电流限力挤压（会用到 squeeze_to_current）")
    parser.add_argument("--squeeze-extra", type=float, default=0.15,
                        help="挤压时在姿态基础上再压的弧度（默认 0.15）")
    parser.add_argument("--position-only", action="store_true",
                        help="不用力位混合，只按位置闭合（旧行为，用于对照）")
    parser.add_argument(
        "--result",
        default=None,
        choices=["ok", "slip", "crush", "fail"],
        help="人工判定结果，写进 CSV；不填则动作结束后交互询问（推荐），非交互终端按 unknown 记录",
    )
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


RESULT_CHOICES = {
    "o": "ok",
    "ok": "ok",
    "s": "slip",
    "slip": "slip",
    "c": "crush",
    "crush": "crush",
    "f": "fail",
    "fail": "fail",
}


def ask_result() -> str:
    """动作结束后询问本次判定（张开后再问，避免长时间夹持等输入导致发热）。"""
    while True:
        answer = input("本次结果? [o]ok / [s]lip / [c]rush / [f]ail（回车=ok）: ").strip().lower()
        if answer == "":
            return "ok"
        if answer in RESULT_CHOICES:
            return RESULT_CHOICES[answer]
        print("  请输入 o / s / c / f 之一")


def main() -> int:
    args = parse_args()
    pose_name = args.pose or suggest_pose(args.object)
    known = available_poses()
    if pose_name not in known:
        print(f"❌ 未知姿态 {pose_name!r}，可选：{', '.join(sorted(known))}", file=sys.stderr)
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

    hand = SafeOmniHand.from_yaml(args.config, connection=args.connection)
    if not hand.init():
        print("❌ 初始化失败：检查 24V 供电、can0、CAN_H/CAN_L。", file=sys.stderr)
        return 1

    print("\n⚠️ 即将运动：确认限流 1.50 A、底座固定、手部无人。")
    try:
        pre = hand.preflight()
    except SafetyError as exc:
        print(f"❌ 动作前安全预检失败：{exc}", file=sys.stderr)
        print("   已拒绝动作；请立即断电检查。", file=sys.stderr)
        return 1
    print(f"[preflight] 温度峰值 {pre['peak_temperature_c']}℃  电流 {pre['currents']}")
    info: dict[str, object] = {}
    peak = 0
    grasp_angles: list[float] = []
    notes = ""
    result: str | None = args.result
    hold_current_used = (
        args.squeeze_current
        if args.squeeze_current is not None
        else (args.hold_current if args.hold_current is not None else hand.hold_current_ma)
    )
    contact_current_used = (
        args.contact_current if args.contact_current is not None else hand.contact_current_ma
    )
    try:
        for name in ("open", "pre_grasp"):
            print(f"→ 移动到 {name}")
            hand.move_to(get_pose(name), speed_scale=args.speed_scale)
            time.sleep(0.2)

        if args.squeeze_current is not None:
            print(f"→ 电流限力挤压到 {pose_name}（限 {args.squeeze_current} mA）")
            info = hand.squeeze_to_current(
                get_pose(pose_name),
                current_ma=args.squeeze_current,
                speed_scale=args.speed_scale,
                squeeze_extra_rad=args.squeeze_extra,
                hold_s=0.4,
            )
            peak = int(info.get("peak_ma") or 0)
        elif args.position_only:
            print(f"→ 位置闭合到 {pose_name}")
            hand.move_to(get_pose(pose_name), speed_scale=args.speed_scale)
            info = {"contacted": None, "reason": "position_only"}
        else:
            print(f"→ 接触检测闭合到 {pose_name}（接触阈值 {contact_current_used} mA）")
            info = hand.close_until_contact(
                get_pose(pose_name),
                speed_scale=args.speed_scale,
                contact_current_ma=args.contact_current,
                hold_current_ma=args.hold_current,
            )
            peaks = info.get("currents_after") or []
            peak = max(peaks, default=0)

        print(f"[接触判定] contacted={info.get('contacted')} reason={info.get('reason')}")
        print(f"→ 保持 {args.hold}s（目标电流上限 {hold_current_used} mA）")
        if args.hold > 0:
            hold_info = hand.hold(args.hold)
            peak = max(peak, int(hold_info["peak_current_ma"]))
        else:
            peak = max(peak, max(hand.get_currents(), default=0))
        grasp_angles = hand.get_active_angles()
        notes = str(info.get("reason", ""))

    except KeyboardInterrupt:
        result, notes = "aborted", "operator interrupt"
        print("\n已中断，正在张开五指 ...", file=sys.stderr)
    except SafetyError as exc:
        result, notes = "fail", str(exc)
        print(f"\n❌ 安全层中止：{exc}", file=sys.stderr)
    finally:
        if not grasp_angles:
            try:
                grasp_angles = hand.get_active_angles()
            except Exception:  # noqa: BLE001
                grasp_angles = []
        safe_finish(hand)

    # 结果判定：显式 --result 优先；要记录且未指定时，动作结束（已张开）后交互询问。
    if result is None:
        if not args.record:
            result = "ok"  # 不记录时保持旧行为，仅用于退出码
        elif sys.stdin.isatty():
            result = ask_result()
        else:
            print(
                "⚠️ 未提供 --result 且当前非交互终端，按 unknown 记录（不计为成功）。",
                file=sys.stderr,
            )
            result = "unknown"

    if args.record:
        path = write_record(
            {
                "timestamp": datetime.now().isoformat(timespec="seconds"),
                "operator": args.operator,
                "object": args.object,
                "pose": pose_name,
                "speed_scale": args.speed_scale if args.speed_scale is not None else hand.speed_scale,
                "hold_s": args.hold,
                "hold_current_ma": hold_current_used,
                "contact_current_ma": contact_current_used,
                "contacted": info.get("contacted"),
                "peak_current_ma": peak,
                "grasp_mode": "squeeze" if args.squeeze_current is not None else ("position" if args.position_only else "contact"),
                "final_angles": " ".join(f"{v:.3f}" for v in grasp_angles),
                "result": result,
                "notes": notes,
            }
        )
        print(f"[record] 已写入 {path}")

    print("✅ 完成，已回到张开位。")
    if result == "aborted":
        return 130
    return 0 if result == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
