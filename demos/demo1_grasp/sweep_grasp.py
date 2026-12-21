"""Demo 1 参数扫描：在「预抓握」与「目标姿态」之间按比例闭合，逐次记录成功率。

用法::

    # 先看扫描矩阵（不连手）
    python3 demos/demo1_grasp/sweep_grasp.py --pose power --depths 0.7 0.8 0.9 1.0

    # 真机执行（每次保持后会问“成功了吗”）
    python3 demos/demo1_grasp/sweep_grasp.py --pose power --depths 0.8 0.9 \
        --object 海绵块 --yes --operator 高源

深度含义：0.0 = 预抓握姿态，1.0 = 目标姿态（`poses.py` 里的 pinch/power）。
扫描的目的不是"抓得更紧"，而是找到"刚好不塌/不滑"的那一档。
"""

from __future__ import annotations

import argparse
import csv
import sys
from datetime import datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from core_sdk import SafeOmniHand, SafetyError, safe_finish  # noqa: E402
from demos.demo1_grasp.grasp_demo import CSV_HEADER  # noqa: E402
from demos.demo1_grasp.poses import available_poses, get_pose, validate_pose  # noqa: E402

RESULTS_DIR = Path(__file__).resolve().parent / "results"


def interpolate_pose(start: list[float], end: list[float], alpha: float) -> list[float]:
    """在两组关节角之间线性插值；alpha=0 → start，alpha=1 → end。"""
    if len(start) != len(end):
        raise ValueError(f"两组姿态长度不一致：{len(start)} vs {len(end)}")
    if not 0.0 <= float(alpha) <= 1.0:
        raise ValueError(f"alpha 必须在 [0, 1]，收到 {alpha!r}")
    return [s + (e - s) * float(alpha) for s, e in zip(start, end, strict=True)]


def build_sweep(pose_name: str, depths: list[float]) -> list[tuple[float, list[float]]]:
    """生成 [(depth, 关节角)] 列表，全部落在官方限位内。"""
    pre = get_pose("pre_grasp")
    target = get_pose(pose_name)
    plan = []
    for depth in depths:
        pose = interpolate_pose(pre, target, depth)
        validate_pose(f"{pose_name}@{depth:.2f}", pose)
        plan.append((float(depth), pose))
    return plan


def parse_depths(values: list[float]) -> list[float]:
    depths = [float(v) for v in values]
    if not depths:
        raise ValueError("至少要给一个深度")
    for depth in depths:
        if not 0.0 <= depth <= 1.0:
            raise ValueError(f"深度必须在 [0, 1]，收到 {depth}")
    return depths


def ask_result() -> str:
    answer = input("本次成功? [y]成功 / [n]失败 / [s]跳过: ").strip().lower()
    return {"y": "ok", "n": "failed", "s": "skipped"}.get(answer, "skipped")


def main() -> int:
    parser = argparse.ArgumentParser(description="Demo 1 闭合深度扫描")
    parser.add_argument("--config", default="config/o10_config.yaml")
    parser.add_argument("--connection", choices=["socketcan", "zlgcan", "usb"], default=None)
    parser.add_argument("--object", default="海绵块")
    parser.add_argument("--pose", default="power", choices=sorted(available_poses()))
    parser.add_argument("--depths", nargs="+", type=float, default=[0.7, 0.8, 0.9, 1.0])
    parser.add_argument("--hold", type=float, default=1.0)
    parser.add_argument("--speed-scale", type=float, default=None)
    parser.add_argument("--operator", default="")
    parser.add_argument("--record", action="store_true")
    parser.add_argument("--yes", action="store_true", help="确认真机运动（默认 dry-run）")
    args = parser.parse_args()

    try:
        depths = parse_depths(args.depths)
        plan = build_sweep(args.pose, depths)
    except (ValueError, KeyError) as exc:
        print(f"❌ {exc}", file=sys.stderr)
        return 2

    print(f"[计划] 物体={args.object} 姿态={args.pose} 保持={args.hold}s")
    for depth, pose in plan:
        print(f"  depth={depth:.2f}  {[round(v, 3) for v in pose]}")

    if not args.yes:
        print("\n[dry-run] 未连接硬件。确认后加 --yes 执行。")
        return 0

    hand = SafeOmniHand.from_yaml(args.config, connection=args.connection)
    if not hand.init():
        print("❌ 初始化失败：检查 24V 供电、can0、接线。", file=sys.stderr)
        return 1

    print("\n⚠️ 即将运动：确认限流 1.50 A、底座固定、手部无人。")
    try:
        pre = hand.preflight()
    except SafetyError as exc:
        print(f"❌ 动作前安全预检失败：{exc}", file=sys.stderr)
        print("   已拒绝动作；请立即断电检查。", file=sys.stderr)
        return 1
    print(f"[preflight] 温度峰值 {pre['peak_temperature_c']}℃  电流 {pre['currents']}")
    rows = []
    exit_code = 0
    try:
        for depth, pose in plan:
            hand.move_to(get_pose("open"), speed_scale=args.speed_scale)
            hand.move_to(get_pose("pre_grasp"), speed_scale=args.speed_scale)
            hand.move_to(pose, speed_scale=args.speed_scale)
            hold_info = hand.hold(max(0.0, args.hold))
            peak = int(hold_info["peak_current_ma"])
            grasp_angles = hand.get_active_angles()
            # 先张开五指再等待人工判定，避免长时间夹持等输入导致发热
            hand.open_pose(speed_scale=args.speed_scale)

            result = ask_result()
            rows.append(
                {
                    "timestamp": datetime.now().isoformat(timespec="seconds"),
                    "operator": args.operator,
                    "object": args.object,
                    "pose": f"{args.pose}@{depth:.2f}",
                    "speed_scale": args.speed_scale
                    if args.speed_scale is not None
                    else hand.speed_scale,
                    "hold_s": args.hold,
                    "hold_current_ma": "",
                    "contact_current_ma": "",
                    "contacted": "",
                    "peak_current_ma": peak,
                    "grasp_mode": "sweep_position",
                    "final_angles": " ".join(f"{v:.3f}" for v in grasp_angles),
                    "result": result,
                    "notes": f"depth={depth:.2f}",
                }
            )
    except KeyboardInterrupt:
        print("\n已中断，正在张开五指 ...", file=sys.stderr)
        exit_code = 130
    except SafetyError as exc:
        print(f"\n❌ 安全层中止：{exc}\n正在张开五指 ...", file=sys.stderr)
        exit_code = 1
    finally:
        safe_finish(hand)

    if args.record and rows:
        RESULTS_DIR.mkdir(parents=True, exist_ok=True)
        path = RESULTS_DIR / f"sweep_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=CSV_HEADER)
            writer.writeheader()
            writer.writerows(rows)
        print(f"[record] 已写入 {path}")

    print("✅ 扫描结束，已回到张开位。" if exit_code == 0 else "⚠️ 扫描未正常完成。")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
