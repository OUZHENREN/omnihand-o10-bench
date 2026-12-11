"""Demo 2 目标选择逻辑测试（不需要相机）。"""

from __future__ import annotations

from pathlib import Path

import pytest

from demos.demo2_vision_grasp.select import TagDetection, choose_pose, load_tag_map

TAG_MAP = Path(__file__).resolve().parents[1] / "demos" / "demo2_vision_grasp" / "tag_map.yaml"


@pytest.fixture
def mapping():
    return load_tag_map(TAG_MAP)


def test_tag_map_loads_expected_ids(mapping):
    assert set(mapping["tags"]) == {0, 1, 2, 3}
    assert mapping["default_pose"] == "pinch"
    assert mapping["tags"][0]["pose"] == "power"


def test_nearest_to_center_wins(mapping):
    detections = [
        TagDetection(0, 50, 50, size=30),      # 很偏
        TagDetection(1, 320, 240, size=20),    # 正中
    ]
    choice = choose_pose(detections, mapping, image_center=(320, 240))
    assert choice is not None
    assert choice.tag_id == 1
    assert choice.object_name == "纸杯"
    assert choice.pose == "pinch"


def test_unknown_tags_are_ignored(mapping):
    detections = [TagDetection(99, 320, 240, size=50)]
    assert choose_pose(detections, mapping) is None


def test_empty_detections_return_none(mapping):
    assert choose_pose([], mapping) is None


def test_larger_tag_wins_on_distance_tie(mapping):
    # 两个 tag 与中心距离相同，取像素更大的（离得更近）
    detections = [
        TagDetection(0, 220, 240, size=10),
        TagDetection(2, 420, 240, size=40),
    ]
    choice = choose_pose(detections, mapping, image_center=(320, 240))
    assert choice is not None
    assert choice.tag_id == 2


def test_missing_pose_falls_back_to_default(mapping):
    mapping["tags"][3] = {"object": "积木"}
    choice = choose_pose([TagDetection(3, 320, 240, size=20)], mapping, image_center=(320, 240))
    assert choice is not None
    assert choice.pose == "pinch"


def test_choice_reports_distance(mapping):
    choice = choose_pose([TagDetection(0, 320, 300, size=20)], mapping, image_center=(320, 240))
    assert choice is not None
    assert choice.distance == pytest.approx(60.0)
