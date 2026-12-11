"""限位表与裁剪逻辑的纯函数测试（不需要硬件）。"""

from __future__ import annotations

import pytest

from core_sdk.limits import (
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


def test_speed_limits_are_positive_and_split_by_joint_type():
    for spec in RIGHT_JOINTS + LEFT_JOINTS:
        assert spec.max_speed > 0
        expected = 0.164 if "abad" in spec.name or "roll" in spec.name else 0.308
        assert spec.max_speed == pytest.approx(expected)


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
