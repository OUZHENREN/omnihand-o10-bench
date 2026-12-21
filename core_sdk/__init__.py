"""omnihand-o10-bench 核心封装层。"""

from .hardware import (
    hand_type_verdict,
    probe_product_type,
    probe_tactile,
    probe_tactile_data,
    reported_hand_type,
    tactile_data_verdict,
    tactile_verdict,
)
from .limits import (
    JOINTS_BY_SIDE,
    NUM_ACTIVE_JOINTS,
    JointClamp,
    JointSpec,
    clamp_to_limits,
    joints_for,
    normalize_side,
)
from .safety_guard import SafeOmniHand, SafetyError, SafetyWarning, safe_finish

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
    "probe_tactile_data",
    "reported_hand_type",
    "safe_finish",
    "tactile_data_verdict",
    "tactile_verdict",
    "hand_type_verdict",
]
