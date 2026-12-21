"""安全层行为测试：限位、限速、初始化状态、收尾动作。"""

from __future__ import annotations

import pytest

from core_sdk import SafeOmniHand, SafetyError, SafetyWarning, safe_finish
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
    hand = SafeOmniHand(hand=stuck, sleep=lambda _s: None, control_hz=100.0, trajectory_mode="closed_loop")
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


def test_move_to_stream_sends_full_trajectory_and_lands(make_hand):
    """stream 模式：定频流送插值轨迹、逐点限位，末端到达目标。"""
    guard, fake = make_hand(angles=[0.0] * 10, trajectory_mode="stream")
    target = [0.0, 0.0, 0.4, 0.0, 0.5, 0.5, 0.0, 0.5, 0.0, 0.5]
    guard.move_to(target, speed_scale=1.0)

    assert len(fake.commands) >= 5
    assert fake.commands[-1] == pytest.approx(target, abs=1e-6)

    previous = [0.0] * 10
    max_step = 0.0
    for command in fake.commands:
        for a, b in zip(previous, command, strict=True):
            max_step = max(max_step, abs(b - a))
        previous = command
    assert max_step <= guard.max_step_rad + 1e-9


def test_move_to_stream_clips_to_limits(make_hand):
    guard, fake = make_hand(angles=[0.0] * 10, trajectory_mode="stream")
    guard.move_to([5.0] * 10, speed_scale=2.0)
    upper = [joint.upper for joint in guard.joints]
    assert fake.commands[-1] == pytest.approx(upper, abs=1e-6)
    assert all(cmd <= up + 1e-9 for cmd, up in zip(fake.commands[-1], upper, strict=True))


def test_move_to_stream_noop_when_already_there(make_hand):
    pose = [0.0, 0.0, 0.4, 0.0, 0.5, 0.5, 0.0, 0.5, 0.0, 0.5]
    guard, fake = make_hand(angles=pose, trajectory_mode="stream")
    guard.move_to(pose)
    assert fake.commands == []


def test_move_to_closed_loop_still_available(make_hand):
    target = [0.0, 0.0, 0.3, 0.0, 0.3, 0.3, 0.0, 0.3, 0.0, 0.3]
    guard, fake = make_hand(angles=[0.0] * 10, trajectory_mode="closed_loop")
    guard.move_to(target, speed_scale=1.0)
    assert fake.commands[-1] == pytest.approx(target, abs=1e-6)


def test_move_to_rejects_unknown_mode(make_hand):
    guard, _fake = make_hand(angles=[0.0] * 10)
    with pytest.raises(ValueError, match="trajectory_mode|mode"):
        guard.move_to([0.1] * 10, mode="turbo")


def test_get_currents_returns_ten_values(make_hand):
    guard, fake = make_hand(angles=[0.0] * 10)
    fake.currents = [10, 20, 30, 40, 50, 60, 70, 80, 90, 100]
    assert guard.get_currents() == [10, 20, 30, 40, 50, 60, 70, 80, 90, 100]


def test_clamp_currents_broadcasts_and_caps(make_hand):
    guard, _fake = make_hand(angles=[0.0] * 10, grasp_max_current_ma=300)
    assert guard.clamp_currents(120) == [120] * 10
    with pytest.warns(SafetyWarning):
        assert guard.clamp_currents(900) == [300] * 10
    with pytest.raises(ValueError):
        guard.clamp_currents([1, 2, 3])


def test_hold_with_current_calls_mix_control(make_hand):
    guard, fake = make_hand(angles=[0.0] * 10, grasp_max_current_ma=400)
    guard.hold_with_current(200)
    assert len(fake.mix_calls) == 1
    positions, torques = fake.mix_calls[0]
    assert torques == [200] * 10
    assert len(positions) == 10 and all(isinstance(p, int) for p in positions)


def test_stream_stops_early_on_current(make_hand):
    guard, fake = make_hand(angles=[0.0] * 10, trajectory_mode="stream")
    fake.currents = [500] * 10  # 一开始就"接触"
    target = [0.0, 0.0, 0.4, 0.0, 1.2, 1.2, 0.0, 1.2, 0.0, 1.2]
    guard.move_to(target, speed_scale=1.0, stop_on_current_ma=150, feedback_every_n=2)
    assert guard.last_move_info["stopped_early"] is True
    assert "contact" in guard.last_move_info["reason"]
    # 提前停止 → 没有走完整条轨迹
    assert len(fake.commands) < 20


def test_close_until_contact_holds_after_contact(make_hand):
    guard, fake = make_hand(angles=[0.0] * 10, grasp_max_current_ma=900,
                            contact_current_ma=300, contact_delta_ma=120, hold_current_ma=220)
    fake.currents = [400] * 10
    target = [0.0, 0.0, 0.4, 0.0, 1.2, 1.2, 0.0, 1.2, 0.0, 1.2]
    info = guard.close_until_contact(target, speed_scale=1.0)
    assert info["contacted"] is True
    assert info["hold_current_ma"] == 220
    assert fake.mix_calls and fake.mix_calls[-1][1] == [220] * 10


def test_release_resends_position(make_hand):
    guard, fake = make_hand(angles=[0.1] * 10)
    guard.release()
    assert fake.commands[-1] == [0.1] * 10


def test_angles_to_encoders_roundtrip(make_hand):
    guard, _fake = make_hand(angles=[0.0] * 10)
    enc = guard.angles_to_encoders([0.0] * 10)
    assert len(enc) == 10 and all(0 <= v <= 4096 for v in enc)
    back = guard.encoders_to_angles(enc)
    assert back == pytest.approx([0.0] * 10, abs=0.02)


def test_contact_uses_delta_not_absolute(make_hand):
    """空载基线上百 mA 但没上升时，不应误判接触。"""
    guard, fake = make_hand(angles=[0.0] * 10, grasp_max_current_ma=900,
                            contact_current_ma=300, contact_delta_ma=120)

    def _flat(_hand):
        return [190] * 10  # 一直 190 mA，低于 300 绝对阈值，且无增量

    fake.currents = _flat
    target = [0.0, 0.0, 0.4, 0.0, 1.2, 1.2, 0.0, 1.2, 0.0, 1.2]
    guard.move_to(target, speed_scale=1.0, stop_on_current_ma=300, stop_on_current_delta_ma=120)
    assert guard.last_move_info["stopped_early"] is False
    assert guard.last_move_info["reason"] == "completed"


def test_contact_triggers_on_delta(make_hand):
    guard, fake = make_hand(angles=[0.0] * 10, grasp_max_current_ma=900,
                            contact_current_ma=300, contact_delta_ma=120)
    state = {"n": 0}

    def _rising(_hand):
        state["n"] += 1
        return [190 + 20 * state["n"]] * 10  # 每次读都涨 20 mA

    fake.currents = _rising
    target = [0.0, 0.0, 0.4, 0.0, 1.2, 1.2, 0.0, 1.2, 0.0, 1.2]
    guard.move_to(target, speed_scale=1.0, stop_on_current_delta_ma=120)
    assert guard.last_move_info["stopped_early"] is True
    assert "增量" in guard.last_move_info["reason"]


def test_squeeze_stops_when_current_reaches_cap(make_hand):
    """软物体：电流达到上限 90% 就停，不硬顶。"""
    guard, fake = make_hand(angles=[0.0] * 10, grasp_max_current_ma=600, hold_current_ma=200)
    state = {"n": 0}

    def _rising(_hand):
        state["n"] += 1
        return [min(600, 50 * state["n"]) for _ in range(10)]

    fake.currents = _rising
    target = [0.0, 0.0, 0.4, 0.0, 1.2, 1.2, 0.0, 1.2, 0.0, 1.2]
    info = guard.squeeze_to_current(target, current_ma=200, speed_scale=1.0)
    assert info["contacted"] is True
    assert info["cap_ma"] == 200
    assert info["reason"].startswith("电流到限")
    # 位置流送确实下发过（不是混控）
    assert fake.commands


def test_squeeze_clamps_current_to_max(make_hand):
    guard, fake = make_hand(angles=[0.0] * 10, grasp_max_current_ma=300)
    target = [0.0, 0.0, 0.4, 0.0, 1.2, 1.2, 0.0, 1.2, 0.0, 1.2]
    with pytest.warns(SafetyWarning):
        info = guard.squeeze_to_current(target, current_ma=900, speed_scale=1.0)
    assert info["cap_ma"] == 300


def test_preflight_blocks_hard_error(make_hand):
    guard, fake = make_hand(angles=[0.0] * 10)
    fake.error_reports[0].overheat = True
    with pytest.raises(SafetyError, match="硬件错误标志"):
        guard.preflight()


def test_preflight_warns_on_comm_only(make_hand):
    guard, fake = make_hand(angles=[0.0] * 10)
    fake.error_reports[0].commu_except = True
    with pytest.warns(SafetyWarning, match="通讯异常标志"):
        info = guard.preflight()
    assert info["peak_temperature_c"] == 30


def test_preflight_blocks_over_temperature(make_hand):
    guard, fake = make_hand(angles=[0.0] * 10, max_temperature_c=60)
    fake.temperatures = [30] * 9 + [75]
    with pytest.raises(SafetyError, match="过热"):
        guard.preflight()


def test_temperature_guard_stops_stream(make_hand):
    guard, fake = make_hand(angles=[0.0] * 10, max_temperature_c=60)
    fake.temperatures = [30] * 9 + [80]
    target = [0.0, 0.0, 0.4, 0.0, 1.2, 1.2, 0.0, 1.2, 0.0, 1.2]
    with pytest.raises(SafetyError, match="过热"):
        guard.move_to(target, speed_scale=1.0, feedback_every_n=1)


def test_squeeze_extrapolates_along_closing_direction_and_keeps_idle_fingers(make_hand):
    """负向闭合关节（thumb_abad）向更负方向外推，不动的张开手指保持原位。"""
    guard, fake = make_hand(angles=[0.0] * 10, grasp_max_current_ma=600, hold_current_ma=350)
    fake.currents = [20] * 10
    target = [0.30, -0.95, 0.68, -0.08, 0.79, 0.02, 0.02, 0.02, 0.02, 0.02]
    guard.squeeze_to_current(target, current_ma=350, speed_scale=1.0, squeeze_extra_rad=0.10)
    final_cmd = fake.commands[-1]
    assert final_cmd[1] == pytest.approx(-1.05, abs=1e-4)  # R_thumb_abad 向负向更深挤压
    assert final_cmd[4] == pytest.approx(0.89, abs=1e-4)   # R_index_pip 向正向更深挤压
    assert final_cmd[5] == pytest.approx(0.02, abs=1e-4)   # 中指保持张开，不被外推压弯


def test_squeeze_force_convergence_tightens_when_low_and_loosens_when_high(make_hand):
    """力收敛方向：电流偏低时沿闭合方向加紧，电流偏高时沿反方向松开。"""
    guard, fake = make_hand(angles=[0.0] * 10, grasp_max_current_ma=600, hold_current_ma=200)
    calls = {"n": 0}

    def _profile(_hand):
        calls["n"] += 1
        # 挤压阶段前 3 次到限触发停止，随后回退后电流偏低（50 < 0.6*200=120）触发加紧
        return [250] * 10 if calls["n"] <= 3 else [50] * 10

    fake.currents = _profile
    target = [0.0, -0.8, 0.0, 0.0, 0.8, 0.0, 0.0, 0.0, 0.0, 0.0]
    info = guard.squeeze_to_current(
        target, current_ma=200, speed_scale=1.0, back_off_rad=0.02, feedback_every_n=1
    )
    stop_angles = info["angles_at_stop"]
    # 加紧 4 步（4*0.012=0.048）大于回退 0.02，故最终比停止位更靠向闭合目标
    assert info["angles"][1] < stop_angles[1]  # thumb_abad 更负（加紧）
    assert info["angles"][4] > stop_angles[4]  # index_pip 更正（加紧）


def test_squeeze_requires_init_and_checks_temperature(make_hand):
    uninit, _ = make_hand(init=False)
    with pytest.raises(SafetyError, match="init"):
        uninit.squeeze_to_current([0.0] * 10)

    guard, fake = make_hand(angles=[0.0] * 10, max_temperature_c=60)
    fake.temperatures = [30] * 9 + [75]
    with pytest.raises(SafetyError, match="过热"):
        guard.squeeze_to_current(
            [0.0, 0.0, 0.4, 0.0, 1.0, 1.0, 0.0, 1.0, 0.0, 1.0],
            current_ma=300,
            feedback_every_n=1,
        )


def test_stream_backoff_preserves_contact_diagnostics(make_hand):
    guard, fake = make_hand(angles=[0.0] * 10, trajectory_mode="stream")
    fake.currents = [450] * 10
    target = [0.0, 0.0, 0.4, 0.0, 1.2, 1.2, 0.0, 1.2, 0.0, 1.2]
    guard.move_to(target, speed_scale=1.0, stop_on_current_ma=200, back_off_rad=0.05, feedback_every_n=2)
    assert guard.last_move_info["stopped_early"] is True
    assert guard.last_move_info["backed_off_rad"] == pytest.approx(0.05)
    assert guard.last_move_info["currents"] == [450] * 10
    assert "angle_error" in guard.last_move_info


def test_hold_returns_samples_and_keeps_angles(make_hand, monkeypatch):
    from types import SimpleNamespace

    import core_sdk.safety_guard as sg

    clock = {"t": 0.0}

    def fake_monotonic():
        clock["t"] += 0.05
        return clock["t"]

    monkeypatch.setattr(sg, "time", SimpleNamespace(monotonic=fake_monotonic))
    hand, fake = make_hand(angles=[0.1] * 10)
    fake.currents = [120] * 10

    info = hand.hold(0.3)

    assert info["angles"] == [0.1] * 10
    assert info["peak_current_ma"] == 120
    assert info["samples"]
    assert fake.commands


def test_hold_aborts_on_overheat(make_hand):
    hand, fake = make_hand(angles=[0.0] * 10, max_temperature_c=60)
    fake.temperatures = [30] * 9 + [80]

    with pytest.raises(SafetyError, match="过热"):
        hand.hold(1.0)


def test_hold_aborts_on_overcurrent(make_hand):
    hand, fake = make_hand(angles=[0.0] * 10, grasp_max_current_ma=600)
    fake.currents = [400] * 10

    with pytest.raises(SafetyError, match="电流过高"):
        hand.hold(1.0, current_limit_ma=300)


def test_hold_aborts_on_hard_error(make_hand):
    hand, fake = make_hand(angles=[0.0] * 10)
    fake.error_reports[0].motor_except = True

    with pytest.raises(SafetyError, match="硬件错误标志"):
        hand.hold(1.0)


def test_settle_uses_monitored_hold(make_hand):
    hand, fake = make_hand(angles=[0.0] * 10, max_temperature_c=60)
    fake.temperatures = [30] * 9 + [80]

    with pytest.raises(SafetyError, match="过热"):
        hand.settle(1.0)


def test_safe_finish_opens_hand(make_hand):
    hand, fake = make_hand(angles=list(FLEXED))

    safe_finish(hand)

    assert fake.angles == pytest.approx([0.0] * 10, abs=1e-9)


def test_safe_finish_prints_power_off_hint_on_failure(make_hand, monkeypatch, capsys):
    hand, _fake = make_hand(angles=list(FLEXED))

    def boom(**_kwargs):
        raise SafetyError("comm lost")

    monkeypatch.setattr(hand, "open_pose", boom)
    with pytest.raises(SafetyError, match="comm lost"):
        safe_finish(hand)

    captured = capsys.readouterr()
    assert "立即按稳压电源 ON/OFF 断电" in captured.err


def test_stream_aborts_when_move_does_not_reach_target(make_hand):
    from conftest import FakeHand

    class StuckHand(FakeHand):
        def set_all_active_joint_angles(self, angles):
            self.commands.append(list(angles))

    stuck = StuckHand(angles=[0.0] * 10)
    guard = SafeOmniHand(hand=stuck, sleep=lambda _s: None, control_hz=100.0, trajectory_mode="stream")
    guard.init()
    target = [0.0, 0.0, 0.3, 0.0, 0.5, 0.5, 0.0, 0.5, 0.0, 0.5]

    with pytest.raises(SafetyError, match="未到位"):
        guard.move_to(target, speed_scale=1.0)


def test_temperature_read_retries_transient_empty(make_hand):
    """usbipd 偶发超时返回空列表时，有限重试后应成功，而不是立刻中止。"""
    hand, fake = make_hand()
    calls = {"n": 0}
    real = fake.get_all_temperature_reports

    def flaky():
        calls["n"] += 1
        return [] if calls["n"] == 1 else real()

    fake.get_all_temperature_reports = flaky
    assert hand.get_temperatures() == [30] * 10
    assert calls["n"] == 2


def test_current_read_retries_transient_empty(make_hand):
    hand, fake = make_hand()
    calls = {"n": 0}
    real = fake.get_all_current_reports

    def flaky():
        calls["n"] += 1
        return [] if calls["n"] <= 2 else real()

    fake.get_all_current_reports = flaky
    assert len(hand.get_currents()) == 10
    assert calls["n"] == 3


def test_temperature_read_fails_closed_after_retries(make_hand):
    """持续读不到 10 项时仍要 fail-closed（安全优先）。"""
    hand, fake = make_hand()
    fake.get_all_temperature_reports = lambda: []
    with pytest.raises(SafetyError, match="温度读回数量异常"):
        hand.get_temperatures()


def test_frame_recv_timeout_applied_on_init(make_hand):
    """配置了 frame_recv_timeout_ms 时，init() 应调用 SDK 的 set_frame_recv_timeout。"""
    hand, fake = make_hand(init=False)
    seen = {}
    fake.set_frame_recv_timeout = lambda ms: seen.setdefault("ms", ms)
    hand.frame_recv_timeout_ms = 150
    assert hand.init() is True
    assert seen["ms"] == 150
