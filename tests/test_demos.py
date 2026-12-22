"""Demo 1 姿态库与序列测试（不需要真机）。"""

from __future__ import annotations

import pytest

from demos.demo1_grasp.poses import POSES, all_poses, get_pose, suggest_pose, validate_pose


def test_every_pose_is_inside_official_limits(monkeypatch, tmp_path):
    # 隔离本地可能存在的 config/poses.yaml，避免标定新增自定义姿态后打断内置单测
    import demos.demo1_grasp.poses as poses_mod

    monkeypatch.setattr(poses_mod, "POSE_OVERRIDE_PATH", tmp_path / "poses.yaml")
    poses = all_poses("RIGHT")
    assert set(poses) == set(POSES)
    for name, values in poses.items():
        assert len(values) == 10, name


def test_grasp_demo_write_record_accepts_grasp_mode(monkeypatch, tmp_path):
    import csv

    import demos.demo1_grasp.grasp_demo as gd

    monkeypatch.setattr(gd, "RESULTS_DIR", tmp_path)
    assert "grasp_mode" in gd.CSV_HEADER
    path = gd.write_record(
        {
            "timestamp": "2026-12-16T19:00:00",
            "operator": "高源",
            "object": "海绵块",
            "pose": "power",
            "speed_scale": 0.5,
            "hold_s": 1.0,
            "hold_current_ma": 350,
            "contact_current_ma": 300,
            "contacted": True,
            "peak_current_ma": 280,
            "grasp_mode": "squeeze",
            "final_angles": "0.100 " * 9 + "0.100",
            "result": "ok",
            "notes": "",
        }
    )
    with open(path, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 1
    assert rows[0]["grasp_mode"] == "squeeze"


def test_calibrate_poses_clamps_tiny_limit_noise(tmp_path):
    from scripts.calibrate_poses import sanitize_captured_angles, write_override

    noisy = [-0.04, 0.06, -0.002, 0.005, -0.001, 0.0, -0.001, 0.0, -0.001, 0.0]
    clamped, notes = sanitize_captured_angles(noisy, side="RIGHT")
    assert notes
    assert clamped[0] == pytest.approx(-0.03)
    assert clamped[2] == pytest.approx(0.0)
    assert clamped[4] == pytest.approx(0.0)

    out = write_override("open_cal", noisy, side="RIGHT", path=tmp_path / "poses.yaml")
    assert out.exists()


def test_load_model_static_expands_includes():
    from pathlib import Path

    from sim.load_model import DEFAULT_SCENE, _collect_mjcf_elements, static_report

    bodies, joints, geoms = _collect_mjcf_elements(Path(DEFAULT_SCENE))
    assert len(joints) == 32
    assert len(bodies) >= 32
    assert len(geoms) >= 32
    assert static_report(Path(DEFAULT_SCENE)) == 0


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


def test_peace_pose_semantics():
    """比耶：食指/中指伸展，无名指/小指收拢，拇指压在收起的两指上。"""
    from demos.demo1_grasp.poses import get_pose

    angles = get_pose("peace")
    assert len(angles) == 10
    assert angles[4] < 0.1            # 食指伸展
    assert angles[5] < 0.1            # 中指伸展
    assert angles[7] > 1.3            # 无名指收拢
    assert angles[9] > 1.3            # 小指收拢
    assert angles[3] <= -0.1          # 食指侧摆张开，拉出 V 形
    assert angles[0] > 0.4            # 拇指 roll 压向掌心
    assert angles[1] < -1.2           # 拇指内收
    assert angles[2] > 0.6            # 拇指屈曲压住收起的无名指/小指


def test_fixed_demos_has_peace_entry():
    from demos.demo1_grasp.fixed_demos import DEMOS

    assert set(DEMOS) == {"quick", "pinch", "peace", "peace_fit", "flow"}
    assert DEMOS["peace"]["pose"] == "peace"
    for name, cfg in DEMOS.items():
        assert {"desc", "speed", "hold"} <= set(cfg), name
        assert ("pose" in cfg) ^ ("poses" in cfg), f"{name} 必须且只能有 pose 或 poses 之一"
        assert 0 < cfg["speed"] <= 1.5, name
        assert 0 <= cfg["hold"] <= 3, name


def test_flow_sequence_is_peace_fist_middle_at_speed_12():
    """连招 = 比耶 → 握拳 → 比中指；速度沿用比耶真机验证过的 1.2。"""
    from demos.demo1_grasp.fixed_demos import DEMOS

    cfg = DEMOS["flow"]
    assert cfg["poses"] == ["peace_fit", "fist", "middle"]
    assert cfg["speed"] == 1.2
    for name in cfg["poses"]:
        assert len(get_pose(name)) == 10


def test_middle_pose_semantics():
    """比中指：中指伸展，食指/无名指/小指收拢，拇指压住收起的手指。"""
    angles = get_pose("middle")
    assert angles[5] < 0.1     # 中指伸展
    assert angles[4] > 1.3     # 食指收拢
    assert angles[7] > 1.3     # 无名指收拢
    assert angles[9] > 1.3     # 小指收拢
    assert angles[0] > 0.8     # 拇指 roll 压向掌心
    assert angles[1] < -1.3    # 拇指内收
    assert angles[2] > 0.8     # 拇指屈曲压住收起的指背


def test_peace_tight_presses_thumb_harder():
    """peace_tight 应比 peace 更内收、更屈曲（更贴近收起的手指）。"""
    from demos.demo1_grasp.poses import get_pose

    loose, tight = get_pose("peace"), get_pose("peace_tight")
    assert tight[0] > loose[0]      # thumb_roll 更大
    assert tight[1] < loose[1]      # thumb_abad 更内收
    assert tight[2] > loose[2]      # thumb_mcp 更屈
    assert tight[2] <= 0.84 + 1e-9  # 不超过拇指屈曲上限
    assert tight[1] >= -1.64 - 1e-9  # 不超过内收下限
    assert tight[4] == loose[4] and tight[7] == loose[7]  # 其余手指不变


def test_peace_fit_only_changes_thumb_vs_tight():
    """peace_fit 与 peace_tight 只差拇指：roll 更大、内收更浅（不压死），手指部分完全一致。"""
    from demos.demo1_grasp.poses import get_pose

    tight, fit = get_pose("peace_tight"), get_pose("peace_fit")
    assert fit[3:] == tight[3:]          # 食指/中指/无名指/小指不变
    assert fit[0] > tight[0]             # thumb_roll 更大
    assert fit[1] > tight[1]             # thumb_abad 内收更浅（-1.44 > -1.60）
    assert fit[2] == tight[2]            # thumb_mcp 同为上限 0.84
