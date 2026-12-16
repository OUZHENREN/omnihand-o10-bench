"""Demo 1 姿态库与序列测试（不需要真机）。"""

from __future__ import annotations

import pytest

from demos.demo1_grasp.poses import POSES, all_poses, get_pose, suggest_pose, validate_pose


def test_every_pose_is_inside_official_limits():
    # all_poses() 内部会逐项校验限位，越界会直接抛错
    poses = all_poses("RIGHT")
    assert set(poses) == set(POSES)
    for name, values in poses.items():
        assert len(values) == 10, name


def test_open_pose_is_all_zero():
    assert get_pose("open") == [0.0] * 10


def test_get_pose_returns_a_copy():
    pose = get_pose("open")
    pose[0] = 9.9
    assert get_pose("open")[0] == 0.0


def test_unknown_pose_is_rejected():
    with pytest.raises(KeyError):
        get_pose("no_such_pose")


def test_out_of_range_pose_is_rejected():
    with pytest.raises(ValueError, match="越界"):
        validate_pose("bad", [5.0] + [0.0] * 9)


def test_wrong_length_is_rejected():
    with pytest.raises(ValueError, match="需要 10 个关节"):
        validate_pose("bad", [0.0] * 9)


def test_suggest_pose_for_known_and_unknown_object():
    assert suggest_pose("海绵块") == "power"
    assert suggest_pose("纸杯") == "pinch"
    assert suggest_pose("不认识的物体") == "pinch"
    assert suggest_pose("不认识的物体", default="power") == "power"


def test_grasp_sequence_order():
    from demos.demo1_grasp.grasp_demo import build_sequence

    sequence = build_sequence("pinch")
    assert [name for name, _ in sequence] == ["open", "pre_grasp", "pinch"]
    for _name, angles in sequence:
        assert len(angles) == 10


def test_fist_pose_is_valid():
    from demos.demo1_grasp.poses import get_pose

    angles = get_pose("fist")
    assert len(angles) == 10
    assert all(angles[i] > 1.0 for i in (4, 5, 7, 9))  # 四指全屈


def test_index_thumb_pinch_keeps_other_fingers_open():
    from demos.demo1_grasp.poses import get_pose

    angles = get_pose("index_thumb_pinch")
    assert len(angles) == 10
    assert angles[4] > 0.5            # 食指屈
    assert angles[5] < 0.1            # 中指张开
    assert angles[7] < 0.1            # 无名指张开
    assert angles[9] < 0.1            # 小指张开
