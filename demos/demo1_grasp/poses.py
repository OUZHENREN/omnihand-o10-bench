"""Demo 1 抓握姿态库（右手 O10）。

所有角度单位 **弧度**，顺序与官方一致（thumb_roll, thumb_abad, thumb_mcp,
index_abad, index_pip, middle_pip, ring_abad, ring_pip, pinky_abad, pinky_pip）。

注意：这些是**起始值**，来自官方限位表的保守设计，还没有在真机上逐项调过。
第一次上机请用低 `--speed-scale`、短保持时间试跑，确认没有顶手、抖动、异响后再加速。

每个姿态都必须落在官方限位内；`validate_pose()` 会在导入/调用时检查，
越界直接抛错，不交给真机去撞限位。
"""

from __future__ import annotations

from pathlib import Path

import yaml

from core_sdk.limits import joints_for, normalize_side

# 真机标定后的姿态覆盖文件（由 scripts/calibrate_poses.py --capture 写入）
POSE_OVERRIDE_PATH = Path(__file__).resolve().parents[2] / "config" / "poses.yaml"

SIDE = "RIGHT"

# 姿态名 -> 10 个主动关节角（rad）
POSES: dict[str, list[float]] = {
    # 五指全伸
    "open": [0.0] * 10,
    # 预抓握：手指微屈、拇指对掌，用于靠近物体
    "pre_grasp": [0.15, -0.45, 0.25, -0.05, 0.45, 0.45, 0.02, 0.45, 0.02, 0.45],
    # 对捏：拇指 + 食指为主，适合纸杯、积木
    "pinch": [0.55, -0.95, 0.45, -0.10, 0.95, 0.55, 0.03, 0.55, 0.03, 0.50],
    # 包握：五指一起收，适合海绵块、矿泉水瓶
    "power": [0.75, -1.20, 0.70, -0.14, 1.30, 1.30, 0.14, 1.30, 0.16, 1.30],
    # 握拳：五指全屈，用于"快速闭合/张开"演示（配合较高 speed_scale）
    "fist": [0.90, -1.20, 0.75, -0.14, 1.40, 1.42, 0.16, 1.42, 0.18, 1.42],
    # 食指 + 拇指捏合，其余三指保持张开（类似 🤌）。中指/无名指/小指 pip≈0.02 不动。
    # 由 sim/tune_pinch.py 在 MuJoCo 里搜出（指尖间距 1.77 mm），比手调更靠谱；
    # 换手/换批次后重跑那个脚本即可得到新参数。
    "index_thumb_pinch": [0.30, -0.95, 0.68, -0.08, 0.79, 0.02, 0.02, 0.02, 0.02, 0.02],
    # 比耶（V 手势）：食指 + 中指伸展，无名指 + 小指收进掌心，拇指压在收起的两指上。
    # 机构限制：只有食指有侧摆自由度（-0.16 rad ≈ 9°），中指没有侧摆，所以
    # 「V」张角只有约 14°、两指尖相距约 34 mm，比人手窄——这是硬件决定的，不是调参问题。
    # 2026-12-18 在 MuJoCo（assets/.../scene.xml）逐项核对：右手自身 0 接触、
    # 拇指与无名指/小指留 ≥6 mm 间隙，食指-中指、拇指-食指均不接触；轨迹限位由单测覆盖。
    # 真机首次务必低俗试（建议 --speed 0.4 以下），确认拇指压指时电流不异常再加速。
    "peace": [0.70, -1.50, 0.80, -0.16, 0.0, 0.0, 0.16, 1.42, 0.18, 1.42],
    # 比耶·加强啮合版：把拇指 roll 0.70→0.80、abad -1.50→-1.60、mcp 0.80→0.84
    # （mcp 已到上限 0.84），让拇指指腹压到收起的小指/无名指上。
    # MuJoCo：拇指远节与小指远节 0.92 mm 间隙（贴上但未穿模），拇指-无名指 3.8 mm。
    # 真机第一次务必 --speed-scale 0.3 以下试，盯拇指电流；若持续升高就回退到 "peace"。
    "peace_tight": [0.80, -1.60, 0.84, -0.16, 0.0, 0.0, 0.16, 1.42, 0.18, 1.42],
    # 比耶·刚好贴上（2026-12-18 仿真搜索，按"伺服收敛后的稳态"挑值）：
    # 拇指 roll 0.86 / abad -1.44 / mcp 0.84，指腹正好落到收起的小指上而不压死。
    # MuJoCo 稳态：拇指-小指 1.3 mm、拇指-无名指 4.0 mm，右手 0 接触、无穿模；
    # open→本姿态全程无中途穿模。留 1 mm 余量是给真机制造公差和连杆间隙——
    # 视觉上已经"贴住"，但不会持续顶住出力。abad 距下限还有 0.20 rad 余量。
    "peace_fit": [0.86, -1.44, 0.84, -0.16, 0.0, 0.0, 0.16, 1.42, 0.18, 1.42],
    # 比中指：中指伸展，食指/无名指/小指收进掌心，拇指压住收起的三指（拇指值沿用 peace_fit）。
    # 2026-12-21 在 MuJoCo（assets/.../scene.xml）伺服收敛后核对：右手自身 0 接触，
    # 中指与食指/无名指各留 ≈3.1 mm，拇指-无名指 4.0 mm、拇指-小指 1.3 mm（贴上不压死）；
    # peace ↔ fist ↔ middle 三段插值轨迹全程无穿透（最小间隙 0.9 mm，出现在全伸位基线）。
    # 真机首次建议 --speed 0.4 试，确认拇指电流正常后再按演示速度跑。
    "middle": [0.86, -1.44, 0.84, -0.16, 1.42, 0.0, 0.16, 1.42, 0.18, 1.42],
}

# 物体 -> 推荐姿态（后续按实测结果调整）
OBJECT_POSE_HINT: dict[str, str] = {
    "海绵块": "power",
    "纸杯": "pinch",
    "矿泉水瓶": "power",
    "积木": "pinch",
    "螺丝刀": "index_thumb_pinch",
}


def load_overrides() -> dict[str, list[float]]:
    """读取 config/poses.yaml 里的真机标定结果（没有就返回空）。"""
    if not POSE_OVERRIDE_PATH.exists():
        return {}
    try:
        data = yaml.safe_load(POSE_OVERRIDE_PATH.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError:
        return {}
    poses = data.get("poses", {}) if isinstance(data, dict) else {}
    result: dict[str, list[float]] = {}
    for name, values in poses.items():
        if isinstance(values, list) and len(values) == 10:
            result[str(name)] = [float(v) for v in values]
    return result


def available_poses() -> dict[str, list[float]]:
    """内置姿态 + 标定覆盖（同名时以标定值为准）。"""
    merged = {name: list(values) for name, values in POSES.items()}
    merged.update(load_overrides())
    return merged


def validate_pose(name: str, angles: list[float], side: str = SIDE) -> list[float]:
    """检查姿态长度与限位，越界抛 ValueError。"""
    specs = joints_for(normalize_side(side))
    if len(angles) != len(specs):
        raise ValueError(f"姿态 {name!r} 需要 {len(specs)} 个关节，实际 {len(angles)} 个")

    problems = []
    for spec, value in zip(specs, angles, strict=True):
        if not spec.contains(float(value)):
            problems.append(
                f"{spec.name}={float(value):+.3f} 超出 [{spec.lower:+.3f}, {spec.upper:+.3f}]"
            )
    if problems:
        raise ValueError(f"姿态 {name!r} 越界：" + "；".join(problems))
    return [float(v) for v in angles]


def get_pose(name: str, side: str = SIDE) -> list[float]:
    """按名字取姿态（内置 + 真机标定覆盖，已是校验过的副本）。"""
    poses = available_poses()
    if name not in poses:
        raise KeyError(f"未知姿态 {name!r}，可选：{', '.join(sorted(poses))}")
    return validate_pose(name, poses[name], side=side)


def all_poses(side: str = SIDE) -> dict[str, list[float]]:
    return {name: validate_pose(name, values, side=side) for name, values in available_poses().items()}


def suggest_pose(object_name: str, default: str = "pinch") -> str:
    """按物体名给推荐姿态；不认识的物体回退到默认。"""
    return OBJECT_POSE_HINT.get(object_name, default)
