"""Demo 1 参数扫描的纯逻辑测试（不需要真机）。"""

from __future__ import annotations

import pytest

from demos.demo1_grasp.poses import get_pose
from demos.demo1_grasp.sweep_grasp import build_sweep, interpolate_pose, parse_depths


def test_interpolate_endpoints():
    start = [0.0] * 10
    end = [1.0] * 10
    assert interpolate_pose(start, end, 0.0) == [0.0] * 10
    assert interpolate_pose(start, end, 1.0) == [1.0] * 10


def test_interpolate_midpoint():
    start = [0.0, 2.0] + [0.0] * 8
    end = [1.0, 0.0] + [0.0] * 8
    mid = interpolate_pose(start, end, 0.5)
    assert mid[0] == pytest.approx(0.5)
    assert mid[1] == pytest.approx(1.0)


def test_interpolate_rejects_bad_alpha():
    with pytest.raises(ValueError, match="alpha"):
        interpolate_pose([0.0] * 10, [1.0] * 10, 1.5)


def test_interpolate_rejects_length_mismatch():
    with pytest.raises(ValueError, match="长度不一致"):
        interpolate_pose([0.0] * 10, [1.0] * 9, 0.5)


def test_parse_depths_rejects_out_of_range():
    with pytest.raises(ValueError, match="深度"):
        parse_depths([0.5, 1.2])
    with pytest.raises(ValueError, match="至少要给一个深度"):
        parse_depths([])


def test_build_sweep_starts_at_pre_grasp_and_ends_at_target():
    plan = build_sweep("power", [0.0, 1.0])
    pre = get_pose("pre_grasp")
    target = get_pose("power")
    assert plan[0][1] == pytest.approx(pre)
    assert plan[1][1] == pytest.approx(target)


def test_build_sweep_poses_stay_inside_limits():
    # build_sweep 内部会 validate_pose，越界会抛错；这里再确认数量与顺序
    plan = build_sweep("pinch", [0.6, 0.8, 1.0])
    assert [depth for depth, _ in plan] == [0.6, 0.8, 1.0]
    for _depth, pose in plan:
        assert len(pose) == 10
