"""校验官方 URDF 的关节表是否与真机 API 限位表一致。

先跑 ``./scripts/setup_env.sh`` 拉到 ``third_party/agilink_omnihand_description``，然后::

    python3 sim/urdf_check.py
    python3 sim/urdf_check.py --urdf third_party/agilink_omnihand_description/urdf/omnihand_right.urdf

真机与仿真的限位只要有一处不一致，MuJoCo 里验证过的姿态上真机就可能撞限位，
所以这项检查应当在上真机前跑一遍，并把结果记进验收记录。
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core_sdk.limits import joints_for, normalize_side
from core_sdk.urdf import compare_active_limits, parse_urdf_joints

ASSET_URDF_DIR = Path("assets/omnihand_description/urdf")
LEGACY_URDF_DIR = Path("third_party/agilink_omnihand_description/urdf")


def _default_urdf(side: str) -> Path:
    name = f"omnihand_{side.lower()}.urdf"
    for base in (ASSET_URDF_DIR, LEGACY_URDF_DIR):
        candidate = base / name
        if candidate.exists():
            return candidate
    return ASSET_URDF_DIR / name


def main() -> int:
    parser = argparse.ArgumentParser(description="O10 URDF 关节表 <-> 真机限位表 校验")
    parser.add_argument("--urdf", default=None, help="URDF 路径，默认使用 assets/ 下的对应手模型")
    parser.add_argument("--side", default=None, choices=["RIGHT", "LEFT"], help="手型，默认从配置读取")
    parser.add_argument("--config", default="config/o10_config.yaml", help="配置文件路径")
    parser.add_argument("--tolerance", type=float, default=0.02, help="允许的限位偏差（rad）")
    args = parser.parse_args()

    side = normalize_side(args.side) if args.side else _side_from_config(args.config)
    urdf_path = Path(args.urdf) if args.urdf else _default_urdf(side)

    if not urdf_path.exists():
        print(f"❌ 找不到 URDF：{urdf_path}", file=sys.stderr)
        print("   官方模型应随仓库位于 assets/omnihand_description/，请检查是否被误删。", file=sys.stderr)
        return 1

    joints = parse_urdf_joints(urdf_path)
    specs = joints_for(side)
    problems, warnings, passive = compare_active_limits(joints, side, args.tolerance)

    print(f"[URDF] {urdf_path}")
    print(f"[手型] {side}    转动关节总数：{len(joints)}（主动 {len(specs)} + 被动 {len(passive)}）")

    print(f"\n  {'关节名':<24}{'URDF 下限':>12}{'URDF 上限':>12}{'API 下限':>12}{'API 上限':>12}")
    by_name = {joint.name: joint for joint in joints}
    for spec in specs:
        joint = by_name.get(spec.name)
        lower = f"{joint.lower:+.4f}" if joint and joint.lower is not None else "-"
        upper = f"{joint.upper:+.4f}" if joint and joint.upper is not None else "-"
        print(f"  {spec.name:<24}{lower:>12}{upper:>12}{spec.lower:>+12.4f}{spec.upper:>+12.4f}")

    if passive:
        print(f"\n[被动关节] {'、'.join(passive)}（无电机，SDK 不单独读角度）")

    for message in warnings:
        print(f"⚠️  {message}")

    if problems:
        print("\n❌ 发现不一致：", file=sys.stderr)
        for message in problems:
            print(f"   - {message}", file=sys.stderr)
        return 2

    print(f"\n✅ URDF 与 API 限位表一致（容差 {args.tolerance} rad）")
    return 0


def _side_from_config(config_path: str) -> str:
    import yaml

    path = Path(config_path)
    if not path.exists():
        return "RIGHT"
    with open(path, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f) or {}
    return normalize_side(cfg.get("hand_type", "RIGHT"))


if __name__ == "__main__":
    raise SystemExit(main())
