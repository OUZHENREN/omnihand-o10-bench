"""每日离场断电前的标准归零脚本。"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core_sdk import SafeOmniHand


def main() -> None:
    hand = SafeOmniHand.from_yaml("config/o10_config.yaml")
    if not hand.init():
        raise SystemExit("❌ 无法连接灵巧手，请检查 can0 与供电。")
    hand.return_zero()
    print("✅ 五指已平滑归零，现在可以按电源绿色 ON/OFF 键断电。")


if __name__ == "__main__":
    main()
