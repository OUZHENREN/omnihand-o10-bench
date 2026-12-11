"""OmniHand 2025 SocketCAN 最小连通性自检脚本。

默认仅做只读查询（厂商信息、设备信息、当前关节角），不驱动任何电机。
如需测试回零动作，请显式传入 --move-zero（并确保电源已设 24.0V / 1.50A 限流）。
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core_sdk import SafeOmniHand


def main() -> None:
    parser = argparse.ArgumentParser(description="OmniHand 2025 SocketCAN Smoke Test")
    parser.add_argument("--config", default="config/o10_config.yaml", help="配置文件路径")
    parser.add_argument("--move-zero", action="store_true", help="是否执行轻载平滑回零测试")
    args = parser.parse_args()

    hand = SafeOmniHand.from_yaml(args.config)
    if not hand.init():
        raise SystemExit("❌ 初始化失败：请检查 24V 供电、can0 状态及 CAN_H/CAN_L 接线。")

    print("✅ SocketCAN 初始化成功")
    print("Vendor Info:", hand.get_vendor_info())
    print("Device Info:", hand.get_device_info())
    print("Active Joint Angles (10, rad):", [round(x, 4) for x in hand.get_active_angles()])
    print("All Joint Angles (16, rad):", [round(x, 4) for x in hand.get_all_angles()])

    if args.move_zero:
        ans = input("⚠️ 确认电源限流已设为 1.50A 且底座已固定？输入 yes 继续回零: ")
        if ans.strip().lower() == "yes":
            hand.return_zero()
            print("✅ 已平滑回到零位")
        else:
            print("已取消运动测试。")


if __name__ == "__main__":
    main()
