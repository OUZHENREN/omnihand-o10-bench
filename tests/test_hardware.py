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
    assert "触觉版" in tactile_verdict(info)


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
