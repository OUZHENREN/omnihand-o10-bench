"""Demo 1 抓握姿态库（右手 O10）。

所有角度单位 **弧度**，顺序与官方一致（thumb_roll, thumb_abad, thumb_mcp,
index_abad, index_pip, middle_pip, ring_abad, ring_pip, pinky_abad, pinky_pip）。

注意：这些是**起始值**，来自官方限位表的保守设计，还没有在真机上逐项调过。
第一次上机请用低 `--speed-scale`、短保持时间试跑，确认没有顶手、抖动、异响后再加速。

每个姿态都必须落在官方限位内；`validate_pose()` 会在导入/调用时检查，
越界直接抛错，不交给真机去撞限位。
"""

from __future__ import annotations

from typing import Dict, List

from core_sdk.limits import joints_for, normalize_side

SIDE = "RIGHT"

# 姿态名 -> 10 个主动关节角（rad）
POSES: Dict[str, List[float]] = {
    # 五指全伸
    "open": [0.0] * 10,
    # 预抓握：手指微屈、拇指对掌，用于靠近物体
    "pre_grasp": [0.15, -0.45, 0.25, -0.05, 0.45, 0.45, 0.02, 0.45, 0.02, 0.45],
    # 对捏：拇指 + 食指为主，适合纸杯、积木
    "pinch": [0.55, -0.95, 0.45, -0.10, 0.95, 0.55, 0.03, 0.55, 0.03, 0.50],
    # 包握：五指一起收，适合海绵块、矿泉水瓶
    "power": [0.75, -1.20, 0.70, -0.14, 1.30, 1.30, 0.14, 1.30, 0.16, 1.30],
}

# 物体 -> 推荐姿态（后续按实测结果调整）
OBJECT_POSE_HINT: Dict[str, str] = {
    "海绵块": "power",
    "纸杯": "pinch",
    "矿泉水瓶": "power",
    "积木": "pinch",
}


def validate_pose(name: str, angles: List[float], side: str = SIDE) -> List[float]:
    """检查姿态长度与限位，越界抛 ValueError。"""
    specs = joints_for(normalize_side(side))
    if len(angles) != len(specs):
        raise ValueError(f"姿态 {name!r} 需要 {len(specs)} 个关节，实际 {len(angles)} 个")

    problems = []
    for spec, value in zip(specs, angles):
        if not spec.contains(float(value)):
            problems.append(
                f"{spec.name}={float(value):+.3f} 超出 [{spec.lower:+.3f}, {spec.upper:+.3f}]"
            )
    if problems:
        raise ValueError(f"姿态 {name!r} 越界：" + "；".join(problems))
    return [float(v) for v in angles]


def get_pose(name: str, side: str = SIDE) -> List[float]:
    """按名字取姿态（已是校验过的副本）。"""
    if name not in POSES:
        raise KeyError(f"未知姿态 {name!r}，可选：{', '.join(POSES)}")
    return validate_pose(name, POSES[name], side=side)


def all_poses(side: str = SIDE) -> Dict[str, List[float]]:
    return {name: validate_pose(name, values, side=side) for name, values in POSES.items()}


def suggest_pose(object_name: str, default: str = "pinch") -> str:
    """按物体名给推荐姿态；不认识的物体回退到默认。"""
    return OBJECT_POSE_HINT.get(object_name, default)
