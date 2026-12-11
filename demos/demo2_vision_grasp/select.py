"""AprilTag 检测结果 → 抓握姿态的纯逻辑（不依赖相机，可单测）。

规则：优先选**离画面中心最近**的已知 tag；距离相近时选**像素更大**（离得更近）的。
不认识的 tag 直接忽略；一个都没有时返回 None，由上层决定重拍还是报错。
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

import yaml


@dataclass(frozen=True)
class TagDetection:
    """一帧里检测到的一个 tag。"""

    tag_id: int
    center_x: float
    center_y: float
    size: float = 0.0  # 像素边长，粗略代表远近


@dataclass(frozen=True)
class GraspChoice:
    tag_id: int
    object_name: str
    pose: str
    distance: float


def load_tag_map(path: str | Path) -> dict:
    """读取 tag_map.yaml，返回 {"default_pose": str, "tags": {int: {...}}}。"""
    with open(path, encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    tags = {}
    for raw_id, entry in (data.get("tags") or {}).items():
        tags[int(raw_id)] = dict(entry)
    return {"default_pose": data.get("default_pose", "pinch"), "tags": tags}


def choose_pose(
    detections: Iterable[TagDetection],
    mapping: Mapping,
    image_center: Sequence[float] = (320.0, 240.0),
) -> GraspChoice | None:
    """从检测结果里挑一个最该抓的目标，返回姿态选择；没有已知 tag 时返回 None。"""
    cx, cy = float(image_center[0]), float(image_center[1])
    known = [d for d in detections if d.tag_id in mapping["tags"]]
    if not known:
        return None

    def rank(det: TagDetection) -> tuple[float, float]:
        distance = math.hypot(det.center_x - cx, det.center_y - cy)
        return (distance, -det.size)

    best = min(known, key=rank)
    entry = mapping["tags"][best.tag_id]
    pose = entry.get("pose") or mapping["default_pose"]
    return GraspChoice(
        tag_id=best.tag_id,
        object_name=entry.get("object", f"tag-{best.tag_id}"),
        pose=pose,
        distance=math.hypot(best.center_x - cx, best.center_y - cy),
    )
