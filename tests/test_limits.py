"""限位表与裁剪逻辑的纯函数测试（不需要硬件）。"""

from __future__ import annotations

import pytest

from core_sdk.limits import (
    DEFAULT_MAX_JOINT_SPEED,
    LEFT_JOINTS,
    NUM_ACTIVE_JOINTS,
    RIGHT_JOINTS,
    clamp_to_limits,
    joints_for,
    normalize_side,
)


def test_both_sides_have_ten_joints():
    assert len(RIGHT_JOINTS) == NUM_ACTIVE_JOINTS
    assert len(LEFT_JOINTS) == NUM_ACTIVE_JOINTS


def test_right_hand_limits_match_official_table():
    thumb_roll = RIGHT_JOINTS[0]
    assert thumb_roll.name == "R_thumb_roll_joint"
    assert (thumb_roll.lower, thumb_roll.upper) == (-0.03, 1.12)

    index_pip = RIGHT_JOINTS[4]
    assert index_pip.name == "R_index_pip_joint"
    assert (index_pip.lower, index_pip.upper) == (0.0, 1.48)


def test_left_hand_signs_are_flipped():
    assert LEFT_JOINTS[0].lower == pytest.approx(-1.12)
    assert LEFT_JOINTS[0].upper == pytest.approx(0.03)
    assert LEFT_JOINTS[2].lower == pytest.approx(-0.84)
    assert LEFT_JOINTS[2].upper == pytest.approx(0.0)


def test_official_spec_speed_column_is_archived_verbatim():
    # 官方 API 表「速度限制」列：abad/roll = 0.164，pip/mcp = 0.308（rad/s，口径存疑，仅存档）
    for spec in RIGHT_JOINTS + LEFT_JOINTS:
        expected = 0.164 if "abad" in spec.name or "roll" in spec.name else 0.308
        assert spec.spec_speed_rad_s == pytest.approx(expected)


def test_default_rate_limit_is_spec_derived():
    # 官方产品页“最小开合时间 0.7s” ⇒ 1.48 rad / 0.7 s ≈ 2.1 rad/s，明显大于表值，
    # 说明 API 表那一列不能直接当限速用。
    assert DEFAULT_MAX_JOINT_SPEED == pytest.approx(2.0)
    assert DEFAULT_MAX_JOINT_SPEED > RIGHT_JOINTS[4].spec_speed_rad_s


@pytest.mark.parametrize("raw, expected", [("right", "RIGHT"), (" LEFT ", "LEFT"), ("Left", "LEFT")])
def test_normalize_side_accepts_case_and_space(raw, expected):
    assert normalize_side(raw) == expected


@pytest.mark.parametrize("raw", ["RIGTH", "", "both", "右手", None])
def test_normalize_side_rejects_typos(raw):
    with pytest.raises(ValueError):
        normalize_side(raw)


def test_joints_for_routes_by_side():
    assert joints_for("RIGHT")[0].name.startswith("R_")
    assert joints_for("LEFT")[0].name.startswith("L_")


def test_clamp_to_limits_flags_only_violations():
    target = [0.0] * NUM_ACTIVE_JOINTS
    target[0] = 2.0  # 右手 thumb_roll 上限 1.12
    target[4] = -0.5  # 右手 index_pip 下限 0

    clamped, violations = clamp_to_limits(target, RIGHT_JOINTS)

    assert clamped[0] == pytest.approx(1.12)
    assert clamped[4] == pytest.approx(0.0)
    assert [v.index for v in violations] == [0, 4]
    assert violations[0].name == "R_thumb_roll_joint"
    assert violations[0].delta == pytest.approx(-0.88)


def test_clamp_to_limits_passes_through_in_range_values():
    target = [spec.lower for spec in RIGHT_JOINTS]
    clamped, violations = clamp_to_limits(target, RIGHT_JOINTS)
    assert violations == []
    assert clamped == pytest.approx(target)


def test_clamp_rejects_wrong_length():
    with pytest.raises(ValueError):
        clamp_to_limits([0.0] * 9, RIGHT_JOINTS)


def test_supported_connections():
    from core_sdk.safety_guard import SUPPORTED_CONNECTIONS

    assert SUPPORTED_CONNECTIONS == frozenset({"socketcan", "zlgcan", "usb"})
