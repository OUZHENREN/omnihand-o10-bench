"""测试公共夹具：一台不会动的“假手”，让安全逻辑可以脱离真机验证。"""

from __future__ import annotations

import pytest

from core_sdk import SafeOmniHand


class FakeErrorReport:
    """模拟 JointMotorErrorReport 的布尔标志。"""

    def __init__(self, overheat=False, stalled=False, over_current=False, commu_except=False, motor_except=False):
        self.overheat = overheat
        self.stalled = stalled
        self.over_current = over_current
        self.commu_except = commu_except
        self.motor_except = motor_except


class FakeHand:
    """模拟官方 OmniHand2025 的只读/写入接口。"""

    def __init__(self, angles=None, init_ok: bool = True, currents=None):
        self.angles = list(angles) if angles is not None else [0.0] * 10
        self.commands: list[list[float]] = []
        self.init_ok = init_ok
        self.init_calls = 0
        self.currents = currents if currents is not None else [0] * 10
        self.temperatures = [30] * 10
        self.error_reports = [FakeErrorReport() for _ in range(10)]
        self.current_reads = 0
        self.mix_calls: list[tuple[list[int], list[int]]] = []

    def init(self) -> bool:
        self.init_calls += 1
        return self.init_ok

    def get_vendor_info(self):
        return {"vendor": "fake"}

    def get_device_info(self):
        return {"side": "RIGHT"}

    def get_all_active_joint_angles(self):
        return list(self.angles)

    def get_all_joint_angles(self):
        return list(self.angles) + [0.0] * 6

    def set_all_active_joint_angles(self, angles):
        self.commands.append(list(angles))
        self.angles = list(angles)

    def get_all_temperature_reports(self):
        return list(self.temperatures)

    def get_all_error_reports(self):
        return list(self.error_reports)

    def get_all_current_reports(self):
        value = self.currents(self) if callable(self.currents) else self.currents
        self.current_reads += 1
        return list(value)

    def mix_control_by_pt(self, positions, torques):
        self.mix_calls.append((list(positions), list(torques)))
        return [None] * len(positions)


@pytest.fixture
def make_hand():
    """构造一个已初始化、不真正睡眠的 SafeOmniHand。"""

    def _make(side: str = "RIGHT", angles=None, init: bool = True, **kwargs):
        fake = FakeHand(angles)
        params = dict(
            hand_type=side,
            hand=fake,
            sleep=lambda _seconds: None,
            control_hz=100.0,
            max_step_rad=0.15,
        )
        params.update(kwargs)
        hand = SafeOmniHand(**params)
        if init:
            hand.init()
        return hand, fake

    return _make
