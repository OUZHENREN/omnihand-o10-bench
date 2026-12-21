"""每日离场断电前的标准收尾：平滑张开五指，再断电。

注意语义：这是把手指**张开**（全伸，目标角 0.0 rad / 关节），不是把手指收拢。
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core_sdk import SafeOmniHand, SafetyError, safe_finish  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="OmniHand 2025 离场张开五指")
    parser.add_argument("--config", default="config/o10_config.yaml", help="配置文件路径")
    parser.add_argument("--speed-scale", type=float, default=None,
                        help="速度放缩系数，默认取配置文件（1.0 = 官方速度限制）")
    parser.add_argument("--yes", action="store_true", help="跳过人工确认（仅限无人值守场景）")
    parser.add_argument(
        "--connection",
        default=None,
        choices=["socketcan", "zlgcan", "usb"],
        help="覆盖配置里的连接方式（usb = Type-C 直连过渡方案）",
    )
    args = parser.parse_args()

    hand = SafeOmniHand.from_yaml(args.config, connection=args.connection)
    if not hand.init():
        print("❌ 无法连接灵巧手，请检查 can0 与供电。", file=sys.stderr)
        return 1

    try:
        pre = hand.preflight()
    except SafetyError as exc:
        print(f"❌ 动作前安全预检失败：{exc}", file=sys.stderr)
        print("   已拒绝张开动作；请立即断电检查，排除错误后再试。", file=sys.stderr)
        return 1

    print(f"[preflight] 温度峰值 {pre['peak_temperature_c']}℃  电流 {pre['currents']}")
    current = hand.get_active_angles()
    print("当前主动关节角(rad):", [round(v, 4) for v in current])
    print("即将平滑张开五指，请确认：稳压电源 24.0V / 限流 1.50A、手已固定、手部无人。")

    if not args.yes:
        answer = input("确认继续？输入 yes: ").strip().lower()
        if answer != "yes":
            print("已取消。")
            return 0

    try:
        safe_finish(hand, speed_scale=args.speed_scale)
    except KeyboardInterrupt:
        print("\n已中断；手可能停在半途，请立即按电源 ON/OFF 断电或重新运行本脚本。", file=sys.stderr)
        return 130
    except SafetyError as exc:
        print(f"❌ 张开失败：{exc}", file=sys.stderr)
        return 1

    print("✅ 五指已张开到全伸位，现在可以按电源绿色 ON/OFF 键断电。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
