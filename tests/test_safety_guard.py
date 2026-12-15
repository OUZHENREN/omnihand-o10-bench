"""安全层行为测试：限位、限速、初始化状态、收尾动作。"""

from __future__ import annotations

import pytest

from core_sdk import SafeOmniHand, SafetyError, SafetyWarning
from core_sdk.limits import RIGHT_JOINTS

FLEXED = [0.30, -0.50, 0.20, -0.10, 0.50, 0.50, 0.10, 0.50, 0.10, 0.50]


def test_invalid_hand_type_is_rejected():
    with pytest.raises(ValueError):
        SafeOmniHand(hand_type="RIGTH", hand=object(), sleep=lambda _s: None)


def test_calling_before_init_raises(make_hand):
    hand, _fake = make_hand(init=False)
    with pytest.raises(SafetyError):
        hand.set_active_angles_safe([0.0] * 10)


def test_wrong_joint_count_is_rejected(make_hand):
    hand, _fake = make_hand()
    with pytest.raises(ValueError):
        hand.set_active_angles_safe([0.0] * 9)


def test_non_finite_target_is_rejected(make_hand):
    hand, _fake = make_hand()
    with pytest.raises(SafetyError):
        hand.set_active_angles_safe([float("nan")] * 10)


def test_limit_clamp_warns_and_sends_clamped_value(make_hand):
    hand, fake = make_hand(angles=[1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0])
    target = [2.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]

    with pytest.warns(SafetyWarning, match="机械限位"):
        command = hand.set_active_angles_safe(target)

    # 右手 thumb_roll 上限 1.12，起始 1.0 → 增量 0.12 小于单步限幅，应直接落到 1.12
    assert command[0] == pytest.approx(1.12)
    assert fake.angles[0] == pytest.approx(1.12)


def test_step_clamp_limits_single_command(make_hand):
    hand, fake = make_hand(angles=[0.0] * 10)

    with pytest.warns(SafetyWarning, match="单步增量"):
        command = hand.set_active_angles_safe([0.5] + [0.0] * 9)

    assert command[0] == pytest.approx(0.15)
    assert fake.angles[0] == pytest.approx(0.15)


def test_move_to_reaches_target_and_respects_rates(make_hand):
    hand, fake = make_hand(angles=list(FLEXED))

    hand.move_to([0.0] * 10)

    assert fake.angles == pytest.approx([0.0] * 10, abs=1e-9)

    dt = 1.0 / hand.control_hz
    limit = min(hand.max_joint_speed_rad_s * hand.speed_scale * dt, hand.max_step_rad)
    for previous, current in zip([FLEXED] + fake.commands, fake.commands, strict=False):
        for before, after in zip(previous, current, strict=True):
            assert abs(after - before) <= limit + 1e-9


def test_move_to_keeps_every_command_inside_limits(make_hand):
    hand, fake = make_hand(angles=[0.0] * 10)

    with pytest.warns(SafetyWarning, match="机械限位"):
        hand.move_to([2.0] * 10)

    for command in fake.commands:
        for spec, value in zip(RIGHT_JOINTS, command, strict=True):
            assert spec.contains(value)
    assert fake.angles == pytest.approx([spec.upper for spec in RIGHT_JOINTS])


def test_speed_scale_reduces_step_size(make_hand):
    slow, slow_fake = make_hand(angles=list(FLEXED))
    fast, fast_fake = make_hand(angles=list(FLEXED))

    slow.move_to([0.0] * 10, speed_scale=0.25)
    fast.move_to([0.0] * 10, speed_scale=1.0)

    assert len(slow_fake.commands) > 2 * len(fast_fake.commands)


def test_open_pose_returns_to_straight_fingers(make_hand):
    hand, fake = make_hand(angles=list(FLEXED))

    hand.open_pose()

    assert fake.angles == pytest.approx([0.0] * 10, abs=1e-9)


def test_return_zero_is_deprecated_alias(make_hand):
    hand, fake = make_hand(angles=list(FLEXED))

    with pytest.warns(DeprecationWarning):
        hand.return_zero()

    assert fake.angles == pytest.approx([0.0] * 10, abs=1e-9)


def test_move_to_times_out_when_joint_never_moves():
    from conftest import FakeHand  # noqa: PLC0415 - 局部导入便于测试桩复用

    class StuckHand(FakeHand):
        def set_all_active_joint_angles(self, angles):  # 命令下发但读数永远不变
            self.commands.append(list(angles))

    stuck = StuckHand()
    hand = SafeOmniHand(hand=stuck, sleep=lambda _s: None, control_hz=100.0)
    hand.init()

    with pytest.raises(SafetyError, match="超时"):
        hand.move_to([0.5] + [0.0] * 9, timeout_s=0.05)


def test_invalid_connection_is_rejected():
    with pytest.raises(ValueError, match="connection"):
        SafeOmniHand(hand_type="RIGHT", hand=object(), connection="rs485")


def test_zlgcan_connection_calls_zlg_factory(monkeypatch):
    calls = {}

    class FakeSDK:
        @staticmethod
        def create_hand_by_zlgcan(**kwargs):
            calls.update(kwargs)
            return "zlg-hand"

    import core_sdk.safety_guard as sg

    monkeypatch.setattr(sg, "OmniHand2025", FakeSDK)
    monkeypatch.setattr(sg, "HandType", type("HT", (), {"RIGHT": "R", "LEFT": "L"}))

    hand = SafeOmniHand(
        hand_type="RIGHT", connection="zlgcan", canfd_device_id=1, canfd_channel_id=0
    )
    assert hand._hand == "zlg-hand"
    assert calls["canfd_device_id"] == 1
    assert calls["hand_type"] == "R"


def test_usb_connection_calls_usb_factory(monkeypatch):
    calls = {}

    class FakeSDK:
        @staticmethod
        def create_hand_by_usb(**kwargs):
            calls.update(kwargs)
            return "usb-hand"

    import core_sdk.safety_guard as sg

    monkeypatch.setattr(sg, "OmniHand2025", FakeSDK)
    monkeypatch.setattr(sg, "HandType", type("HT", (), {"RIGHT": "R", "LEFT": "L"}))

    hand = SafeOmniHand(hand_type="RIGHT", connection="usb", uart_port="/dev/ttyACM1")
    assert hand._hand == "usb-hand"
    assert calls["uart_port"] == "/dev/ttyACM1"


def test_socketcan_is_the_default_connection(make_hand):
    hand, _fake = make_hand()
    assert hand.connection == "socketcan"
