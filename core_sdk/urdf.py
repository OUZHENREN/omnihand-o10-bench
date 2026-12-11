"""统计 URDF 关节表，并与 API 限位表对照。

官方 ``agilink_omnihand_description`` 里 O10 是 **10 主动 + 6 被动** 共 16 个转动关节，
被动关节（thumb_pip / thumb_dip / *_dip）没有电机，SDK 也读不到单独角度；
真机主动关节的限位必须与 URDF 一致，否则 MuJoCo 里验证过的姿态上真机就会撞限位。

这里只做**只读解析与比对**，不依赖 mujoco，纯标准库实现。
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path

from .limits import JointSpec, joints_for, normalize_side

# 允许的限位偏差（rad）。URDF 与 API 表来自同一套模型，正常应在 1e-3 量级；
# 例如 pniky_abad 在 API 表写 0.19，URDF 是 0.185，属于四舍五入差异。
DEFAULT_TOLERANCE = 0.02


@dataclass(frozen=True)
class UrdfJoint:
    name: str
    lower: float | None
    upper: float | None
    effort: float | None


def parse_urdf_joints(path: str | Path) -> list[UrdfJoint]:
    """解析 URDF，返回所有转动关节（revolute/continuous）。"""
    root = ET.parse(str(path)).getroot()
    joints: list[UrdfJoint] = []
    for element in root.findall("joint"):
        joint_type = element.get("type")
        if joint_type not in ("revolute", "continuous"):
            continue
        limit = element.find("limit")
        lower = _to_float(limit.get("lower")) if limit is not None else None
        upper = _to_float(limit.get("upper")) if limit is not None else None
        effort = _to_float(limit.get("effort")) if limit is not None else None
        joints.append(UrdfJoint(str(element.get("name")), lower, upper, effort))
    return joints


def _to_float(value: str | None) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except ValueError:
        return None


def compare_active_limits(
    joints: Iterable[UrdfJoint],
    hand_type: str,
    tolerance: float = DEFAULT_TOLERANCE,
) -> tuple[list[str], list[str], list[str]]:
    """把 URDF 关节与官方限位表比对。

    返回 ``(problems, warnings, passive)``：
    - problems：缺关节或限位偏差超过容差，会导致仿真与真机不一致；
    - warnings：URDF 未给出限位等非致命问题；
    - passive：URDF 中存在、但不在主动关节表里的被动关节名。
    """
    side = normalize_side(hand_type)
    specs: Sequence[JointSpec] = joints_for(side)
    by_name = {joint.name: joint for joint in joints}

    problems: list[str] = []
    warnings: list[str] = []
    active_names = {spec.name for spec in specs}

    for spec in specs:
        joint = by_name.get(spec.name)
        if joint is None:
            problems.append(f"URDF 缺少主动关节 {spec.name}")
            continue
        if joint.lower is None or joint.upper is None:
            warnings.append(f"{spec.name} 在 URDF 中没有 limit，无法比对")
            continue
        if abs(joint.lower - spec.lower) > tolerance:
            problems.append(
                f"{spec.name} 下限不一致：API {spec.lower:+.4f} / URDF {joint.lower:+.4f}"
            )
        if abs(joint.upper - spec.upper) > tolerance:
            problems.append(
                f"{spec.name} 上限不一致：API {spec.upper:+.4f} / URDF {joint.upper:+.4f}"
            )

    passive = [joint.name for joint in joints if joint.name not in active_names]
    return problems, warnings, passive
