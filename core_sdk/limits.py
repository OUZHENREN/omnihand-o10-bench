"""OmniHand 2025 (O10) 关节限位与速度限制表。

数据来源（逐行抄录，勿凭记忆修改）：
``agilink_omnihand_sdk/doc/zh_cn/API_PYTHON_O10.md`` 的
「关节角度 I/O 顺序（右手/左手）」表，索引 1–10 对应 Python 列表下标 0–9。

两个必须记住的点：
1. **左右手同名关节的限位符号相反**（例如 thumb_roll 右手 -0.03~1.12，左手 -1.12~0.03），
   所以 hand_type 一旦搞反，限位表也会反，绝不能“自动猜”。
2. 官方表里的「速度限制」单位为 rad/s，本仓库据此做速率限制；
   若实测真机明显快于该值，用配置里的 ``safety.speed_scale`` 调整，而不是删掉限速。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

NUM_ACTIVE_JOINTS = 10


@dataclass(frozen=True)
class JointSpec:
    """单个主动关节的机械限位与速度限制。"""

    name: str
    lower: float
    upper: float
    max_speed: float  # rad/s

    def clamp(self, value: float) -> float:
        return min(max(float(value), self.lower), self.upper)

    def contains(self, value: float, tol: float = 1e-6) -> bool:
        return self.lower - tol <= float(value) <= self.upper + tol


RIGHT_JOINTS: tuple[JointSpec, ...] = (
    JointSpec("R_thumb_roll_joint", -0.03, 1.12, 0.164),
    JointSpec("R_thumb_abad_joint", -1.64, 0.05, 0.164),
    JointSpec("R_thumb_mcp_joint", 0.0, 0.84, 0.308),
    JointSpec("R_index_abad_joint", -0.16, 0.0, 0.164),
    JointSpec("R_index_pip_joint", 0.0, 1.48, 0.308),
    JointSpec("R_middle_pip_joint", 0.0, 1.48, 0.308),
    JointSpec("R_ring_abad_joint", 0.0, 0.17, 0.164),
    JointSpec("R_ring_pip_joint", 0.0, 1.48, 0.308),
    JointSpec("R_pinky_abad_joint", 0.0, 0.19, 0.164),
    JointSpec("R_pinky_pip_joint", 0.0, 1.48, 0.308),
)

LEFT_JOINTS: tuple[JointSpec, ...] = (
    JointSpec("L_thumb_roll_joint", -1.12, 0.03, 0.164),
    JointSpec("L_thumb_abad_joint", -0.05, 1.64, 0.164),
    JointSpec("L_thumb_mcp_joint", -0.84, 0.0, 0.308),
    JointSpec("L_index_abad_joint", 0.0, 0.16, 0.164),
    JointSpec("L_index_pip_joint", 0.0, 1.48, 0.308),
    JointSpec("L_middle_pip_joint", 0.0, 1.48, 0.308),
    JointSpec("L_ring_abad_joint", -0.17, 0.0, 0.164),
    JointSpec("L_ring_pip_joint", 0.0, 1.48, 0.308),
    JointSpec("L_pinky_abad_joint", -0.19, 0.0, 0.164),
    JointSpec("L_pinky_pip_joint", 0.0, 1.48, 0.308),
)

JOINTS_BY_SIDE: dict[str, tuple[JointSpec, ...]] = {
    "RIGHT": RIGHT_JOINTS,
    "LEFT": LEFT_JOINTS,
}


@dataclass(frozen=True)
class JointClamp:
    """一次“目标被修正”的记录，用于告警与日志。"""

    index: int
    name: str
    requested: float
    applied: float
    reason: str = "limit"

    @property
    def delta(self) -> float:
        return self.applied - self.requested

    def __str__(self) -> str:  # pragma: no cover - 仅用于日志可读性
        return (
            f"[{self.index}] {self.name}: {self.requested:+.4f} -> {self.applied:+.4f} rad"
            f" ({self.reason})"
        )


def normalize_side(hand_type: str) -> str:
    """把 LEFT/RIGHT 归一化为大写，非法值直接报错（绝不静默回退）。"""
    side = str(hand_type).strip().upper()
    if side not in JOINTS_BY_SIDE:
        raise ValueError(f"hand_type 仅支持 LEFT / RIGHT，收到：{hand_type!r}")
    return side


def joints_for(hand_type: str) -> tuple[JointSpec, ...]:
    return JOINTS_BY_SIDE[normalize_side(hand_type)]


def check_length(angles: Sequence[float]) -> None:
    if len(angles) != NUM_ACTIVE_JOINTS:
        raise ValueError(
            f"O10 主动关节数量必须为 {NUM_ACTIVE_JOINTS}，收到 {len(angles)} 个。"
        )


def clamp_to_limits(
    angles: Sequence[float],
    joints: Sequence[JointSpec],
    tol: float = 1e-6,
) -> tuple[list[float], list[JointClamp]]:
    """把目标角裁剪到机械限位内，并返回被修正的关节列表。"""
    check_length(angles)
    if len(joints) != len(angles):
        raise ValueError("关节限位表长度与目标角数量不一致。")

    clamped: list[float] = []
    violations: list[JointClamp] = []
    for index, (value, spec) in enumerate(zip(angles, joints)):
        target = float(value)
        fixed = spec.clamp(target)
        clamped.append(fixed)
        if abs(fixed - target) > tol:
            violations.append(
                JointClamp(index=index, name=spec.name, requested=target, applied=fixed)
            )
    return clamped, violations
