"""上机只读自检：确认机型、左右手、关节限位与触觉传感器配置。

全程只读，不驱动任何电机，可在第一次通电时放心运行。

用法::

    python3 scripts/check_hardware.py
    python3 scripts/check_hardware.py --config config/o10_config.yaml
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core_sdk import (  # noqa: E402
    SafeOmniHand,
    hand_type_verdict,
    probe_product_type,
    probe_tactile,
    probe_tactile_data,
    reported_hand_type,
    tactile_data_verdict,
    tactile_verdict,
)


def print_joint_table(hand: SafeOmniHand, angles: list[float]) -> list[str]:
    print(f"\n[关节] 设备读回 {len(angles)} 个主动关节角（{hand.side} 手限位表）")
    print(f"  {'#':<3}{'关节名':<22}{'当前(rad)':>11}{'下限':>10}{'上限':>10}  状态")
    problems = []
    for index, (spec, value) in enumerate(zip(hand.joints, angles, strict=False), start=1):
        ok = spec.contains(value)
        if not ok:
            problems.append(
                f"{spec.name}={value:+.4f} rad 超出 [{spec.lower:+.4f}, {spec.upper:+.4f}]"
            )
        print(
            f"  {index:<3}{spec.name:<22}{value:>+11.4f}{spec.lower:>+10.4f}"
            f"{spec.upper:>+10.4f}  {'OK' if ok else '越界!'}"
        )
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description="OmniHand 2025 (O10) 只读硬件自检")
    parser.add_argument("--config", default="config/o10_config.yaml", help="配置文件路径")
    parser.add_argument(
        "--connection",
        default=None,
        choices=["socketcan", "zlgcan", "usb"],
        help="覆盖连接方式：zlgcan=ZLG 盒子；usb=Type-C 直连（过渡方案）",
    )
    args = parser.parse_args()

    hand = SafeOmniHand.from_yaml(args.config, connection=args.connection)
    print(f"[配置] {Path(args.config).resolve()}")
    print(f"        hand_type={hand.side}, connection={hand.connection}, "
          f"hand_device_id={hand.hand_device_id}")
    if hand.connection == "usb":
        print(f"        uart_port={hand.uart_port}")
    elif hand.connection == "socketcan":
        print(f"        can_interface={hand.can_interface}")
    else:
        print(f"        canfd_device_id={hand.canfd_device_id}, "
              f"canfd_channel_id={hand.canfd_channel_id}")
    print(f"        control_hz={hand.control_hz:g}, speed_scale={hand.speed_scale:g}, "
          f"max_step_rad={hand.max_step_rad:g}")

    if not hand.init():
        print("❌ 初始化失败：请检查 24V 供电、can0 是否 UP、CAN_H/CAN_L 是否接反。", file=sys.stderr)
        return 1

    print(f"\n✅ 连接初始化成功（connection={hand.connection}）")
    vendor_info = hand.get_vendor_info()
    device_info = hand.get_device_info()
    print(f"[厂商] {vendor_info}")
    print(f"[设备] {device_info}")

    reported = reported_hand_type(device_info)
    hand_type_ok, hand_type_msg = hand_type_verdict(reported, hand.side)
    print(f"[手型] {hand_type_msg}")
    product_type = probe_product_type(hand)
    if product_type is not None:
        print(f"[机型] product_type={product_type}")

    angles = hand.get_active_angles()
    problems = print_joint_table(hand, angles)

    print("\n[触觉] 读取设备自报的 1D 触觉传感器信息 ...")
    tactile = probe_tactile(hand)
    print(f"       数量: {tactile['count']}")
    if tactile["serial_numbers"]:
        print(f"       序列号: {tactile['serial_numbers']}")
    print(f"       结论: {tactile_verdict(tactile)}")

    rows = probe_tactile_data(hand)
    if rows:
        print("\n[触觉数据] 读一次原始数据（判断真假靠这个，不靠数量）")
        for row in rows:
            print(f"       {row['sensor']:<7} points={row['points']:<4} "
                  f"sum={row['total']:<5} peak={row['peak']}")
        print(f"       判定: {tactile_data_verdict(rows)}")
        print("       ⚠️ 请用手指/海绵**按压指尖**后再跑一次：数值仍全 0 = 没有触觉传感器")

    print("\n[提示] 读回角度若普遍越界，优先怀疑 hand_type 配反或关节映射不一致。")

    if problems:
        print("\n⚠️ 检测到越界关节：", file=sys.stderr)
        for item in problems:
            print(f"   - {item}", file=sys.stderr)
        return 2

    if not hand_type_ok:
        # 设备不上报手型属于常态（不影响读写），只做人工核对提醒，不阻塞后续动作。
        print(f"\n⚠️ 手型需人工确认：{hand_type_msg}", file=sys.stderr)
        print("   （已按配置继续，上动作前请确认实物是右手）", file=sys.stderr)

    print("\n✅ 自检通过（未驱动任何电机）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
