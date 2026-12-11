"""URDF 解析与限位对照测试（用合成 URDF，不需要真机/官方仓库）。"""

from __future__ import annotations

from pathlib import Path

import pytest

from core_sdk.limits import RIGHT_JOINTS
from core_sdk.urdf import compare_active_limits, parse_urdf_joints

URDF_TEMPLATE = """<?xml version="1.0"?>
<robot name="omnihand">
{joints}
</robot>
"""

JOINT_TEMPLATE = """  <joint name="{name}" type="revolute">
    <parent link="a"/>
    <child link="b"/>
    <limit lower="{lower}" upper="{upper}" effort="{effort}" velocity="1"/>
  </joint>"""


def build_urdf(tmp_path: Path, joints: list[dict]) -> Path:
    body = "\n".join(
        JOINT_TEMPLATE.format(
            name=joint["name"],
            lower=joint.get("lower", 0),
            upper=joint.get("upper", 1),
            effort=joint.get("effort", 1.0),
        )
        for joint in joints
    )
    path = tmp_path / "hand.urdf"
    path.write_text(URDF_TEMPLATE.format(joints=body), encoding="utf-8")
    return path


def full_right_joints() -> list[dict]:
    return [
        {"name": spec.name, "lower": spec.lower, "upper": spec.upper}
        for spec in RIGHT_JOINTS
    ]


def test_parse_returns_revolute_joints_with_limits(tmp_path):
    path = build_urdf(tmp_path, [{"name": "R_thumb_roll_joint", "lower": -0.03, "upper": 1.12}])
    joints = parse_urdf_joints(path)
    assert len(joints) == 1
    assert joints[0].name == "R_thumb_roll_joint"
    assert joints[0].lower == pytest.approx(-0.03)
    assert joints[0].upper == pytest.approx(1.12)


def test_parse_skips_fixed_joints(tmp_path):
    path = tmp_path / "h.urdf"
    path.write_text(
        '<robot name="r"><joint name="base" type="fixed"/></robot>', encoding="utf-8"
    )
    assert parse_urdf_joints(path) == []


def test_full_match_reports_no_problems(tmp_path):
    path = build_urdf(tmp_path, full_right_joints())
    problems, warnings, passive = compare_active_limits(parse_urdf_joints(path), "RIGHT")
    assert problems == []
    assert warnings == []
    assert passive == []


def test_passive_joints_are_separated(tmp_path):
    joints = full_right_joints() + [{"name": "R_index_dip_joint", "lower": 0, "upper": 1.75}]
    path = build_urdf(tmp_path, joints)
    problems, _warnings, passive = compare_active_limits(parse_urdf_joints(path), "RIGHT")
    assert problems == []
    assert passive == ["R_index_dip_joint"]


def test_missing_joint_is_a_problem(tmp_path):
    joints = full_right_joints()[:-1]
    path = build_urdf(tmp_path, joints)
    problems, _warnings, _passive = compare_active_limits(parse_urdf_joints(path), "RIGHT")
    assert any("缺少主动关节" in item for item in problems)


def test_limit_mismatch_is_a_problem(tmp_path):
    joints = full_right_joints()
    joints[0]["upper"] = 1.5  # thumb_roll 上限被改
    path = build_urdf(tmp_path, joints)
    problems, _warnings, _passive = compare_active_limits(parse_urdf_joints(path), "RIGHT")
    assert any("上限不一致" in item for item in problems)


def test_small_rounding_difference_is_tolerated(tmp_path):
    joints = full_right_joints()
    joints[0]["lower"] = RIGHT_JOINTS[0].lower - 0.005
    path = build_urdf(tmp_path, joints)
    problems, _warnings, _passive = compare_active_limits(parse_urdf_joints(path), "RIGHT")
    assert problems == []


def test_missing_limit_produces_warning(tmp_path):
    path = tmp_path / "h.urdf"
    path.write_text(
        '<robot name="r"><joint name="R_thumb_roll_joint" type="continuous"/></robot>',
        encoding="utf-8",
    )
    _problems, warnings, _passive = compare_active_limits(parse_urdf_joints(path), "RIGHT")
    assert any("没有 limit" in item for item in warnings)
