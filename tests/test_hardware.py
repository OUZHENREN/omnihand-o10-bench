"""触觉探测与机型识别测试（用不带硬件的桩对象）。"""

from __future__ import annotations

from core_sdk import probe_product_type, probe_tactile, tactile_verdict


class NonTactileHand:
    """模拟标准（非触觉）版：接口存在但数量为 0。"""

    def get_product_type(self):
        return 1

    def get_num_of_tactile_sensors(self):
        return 0


class TactileHand:
    def get_num_of_tactile_sensors(self):
        return 3

    def get_sn_of_tactile_sensor(self, index):
        return f"SN-{index}"


class BrokenHand:
    def get_num_of_tactile_sensors(self):
        raise RuntimeError("device busy")


class LegacyHand:
    """老固件：没有触觉接口。"""


def test_non_tactile_unit_reports_zero():
    info = probe_tactile(NonTactileHand())
    assert info["count"] == 0
    assert info["has_tactile"] is False
    assert "非触觉版" in tactile_verdict(info)


def test_tactile_unit_reads_serial_numbers():
    info = probe_tactile(TactileHand())
    assert info["count"] == 3
    assert info["serial_numbers"] == ["SN-0", "SN-1", "SN-2"]
    verdict = tactile_verdict(info)
    assert "数量不可信" in verdict
    assert "按压" in verdict


def test_broken_interface_is_reported_as_unknown():
    info = probe_tactile(BrokenHand())
    assert info["count"] is None
    assert info["has_tactile"] is None
    assert "无法判定" in tactile_verdict(info)


def test_missing_interface_is_reported_as_unknown():
    info = probe_tactile(LegacyHand())
    assert info["count"] is None
    assert "无法判定" in tactile_verdict(info)


def test_probe_unwraps_raw_attribute():
    class Wrapper:
        raw = TactileHand()

    assert probe_tactile(Wrapper())["count"] == 3


def test_product_type_probe_falls_back_to_none():
    assert probe_product_type(LegacyHand()) is None
    assert probe_product_type(NonTactileHand()) == 1


def test_reported_hand_type_parses_value():
    from core_sdk.hardware import reported_hand_type

    info = {"Hand Type: RIGHT": None} if False else "Hand Type: RIGHT\nActive DoF: 10"
    assert reported_hand_type(info) == "RIGHT"


def test_reported_hand_type_missing_field_returns_none():
    from core_sdk.hardware import reported_hand_type

    assert reported_hand_type("Active DoF: 10") is None
    assert reported_hand_type(None) is None


def test_hand_type_verdict_flags_unknown():
    from core_sdk.hardware import hand_type_verdict

    ok, msg = hand_type_verdict("UNKNOWN", "RIGHT")
    assert ok is False
    assert "未上报手型" in msg


def test_hand_type_verdict_flags_mismatch():
    from core_sdk.hardware import hand_type_verdict

    ok, msg = hand_type_verdict("LEFT", "RIGHT")
    assert ok is False
    assert "不一致" in msg


def test_hand_type_verdict_accepts_match_and_absent():
    from core_sdk.hardware import hand_type_verdict

    assert hand_type_verdict("RIGHT", "RIGHT")[0] is True
    assert hand_type_verdict(None, "RIGHT")[0] is True


def test_reported_hand_type_handles_bracketed_device_info():
    from core_sdk.hardware import reported_hand_type

    # 真实设备信息的格式：制表符 + 方括号
    text = "\t[Hand Device ID: 1]\n\t[Hand Type: Unknown]\n"
    assert reported_hand_type(text) == "UNKNOWN"


def test_reported_hand_type_handles_right_in_brackets():
    from core_sdk.hardware import reported_hand_type

    assert reported_hand_type("[Hand Type: Right]\n") == "RIGHT"
