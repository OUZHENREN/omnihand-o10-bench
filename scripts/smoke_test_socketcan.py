"""OmniHand 2025 SocketCAN 最小连通性自检（只读为主）。

默认仅做只读查询（厂商信息、设备信息、当前关节角），不驱动任何电机。
需要动作测试时显式传入 ``--open-pose``（并确保电源已设 24.0V / 1.50A 限流）。

更完整的机型/触觉核对请用 ``scripts/check_hardware.py``。
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core_sdk import SafeOmniHand, SafetyError, safe_finish  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="OmniHand 2025 SocketCAN Smoke Test")
    parser.add_argument("--config", default="config/o10_config.yaml", help="配置文件路径")
    parser.add_argument("--open-pose", action="store_true", help="是否执行轻载平滑张开测试")
    parser.add_argument(
        "--connection",
        default=None,
        choices=["socketcan", "zlgcan", "usb"],
        help="覆盖配置里的连接方式",
    )
    args = parser.parse_args()

    hand = SafeOmniHand.from_yaml(args.config, connection=args.connection)
    if not hand.init():
        print("❌ 初始化失败：请检查 24V 供电、can0 状态及 CAN_H/CAN_L 接线。", file=sys.stderr)
        return 1

    print(f"✅ 连接初始化成功（connection={hand.connection}）")
    print("Vendor Info:", hand.get_vendor_info())
    print("Device Info:", hand.get_device_info())
    print("Active Joint Angles (10, rad):", [round(x, 4) for x in hand.get_active_angles()])
    print("All Joint Angles (16, rad):", [round(x, 4) for x in hand.get_all_angles()])

    if args.open_pose:
        try:
            pre = hand.preflight()
        except SafetyError as exc:
            print(f"❌ 动作前安全预检失败：{exc}", file=sys.stderr)
            print("   已拒绝运动测试；请立即断电检查。", file=sys.stderr)
            return 1
        print(f"[preflight] 温度峰值 {pre['peak_temperature_c']}℃  电流 {pre['currents']}")
        answer = input("⚠️ 确认电源限流已设为 1.50A 且底座已固定？输入 yes 继续: ")
        if answer.strip().lower() == "yes":
            try:
                safe_finish(hand)
            except KeyboardInterrupt:
                print("\n已中断；手可能停在半途，请立即断电。", file=sys.stderr)
                return 130
            except SafetyError as exc:
                print(f"❌ 张开失败：{exc}", file=sys.stderr)
                return 1
            print("✅ 已平滑张开五指")
        else:
            print("已取消运动测试。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
