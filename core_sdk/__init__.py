"""omnihand-o10-bench 核心封装层。"""

from .hardware import probe_product_type, probe_tactile, tactile_verdict
from .limits import (
    JOINTS_BY_SIDE,
    NUM_ACTIVE_JOINTS,
    JointClamp,
    JointSpec,
    clamp_to_limits,
    joints_for,
    normalize_side,
)
from .safety_guard import SafeOmniHand, SafetyError, SafetyWarning

__all__ = [
    "JOINTS_BY_SIDE",
    "NUM_ACTIVE_JOINTS",
    "JointClamp",
    "JointSpec",
    "SafeOmniHand",
    "SafetyError",
    "SafetyWarning",
    "clamp_to_limits",
    "joints_for",
    "normalize_side",
    "probe_product_type",
    "probe_tactile",
    "tactile_verdict",
]
