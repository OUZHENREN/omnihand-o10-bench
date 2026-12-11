"""OmniHand 2025 (O10) 安全封装层。

提供：
1. 配置文件加载与 SocketCAN 初始化；
2. 单步角度增量限幅（防止代码写反或突变瞬间大力撞击）；
3. 优雅回零（用于每日离场断电前）。

注意（来自官方 O10 Python API 文档）：
- 不可同时混用 current threshold control 与 MixControl。
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import List

import yaml

try:
    from omnihand import HandType, OmniHand2025
except ImportError as exc:  # 允许在未安装真机 SDK 的纯仿真机上做语法检查
    HandType = None
    OmniHand2025 = None
    _IMPORT_ERR = exc
else:
    _IMPORT_ERR = None


class SafeOmniHand:
    NUM_ACTIVE_JOINTS = 10

    def __init__(
        self,
        hand_type: str = "RIGHT",
        hand_device_id: int = 1,
        can_interface: str = "can0",
        max_step_rad: float = 0.15,
    ) -> None:
        if OmniHand2025 is None:
            raise RuntimeError(
                "未找到 omnihand Python 包，请先安装 third_party/agilink_omnihand_sdk。"
            ) from _IMPORT_ERR

        # 严格校验左右手：拼写错误若静默回退为 LEFT，会按反向关节定义驱动真机，属安全红线问题
        side = str(hand_type).strip().upper()
        if side not in ("LEFT", "RIGHT"):
            raise ValueError(f"hand_type 仅支持 LEFT / RIGHT，收到：{hand_type!r}")
        ht = HandType.RIGHT if side == "RIGHT" else HandType.LEFT
        self._hand = OmniHand2025.create_hand_socketcan(
            hand_type=ht,
            hand_device_id=int(hand_device_id),
            can_interface=can_interface,
        )
        self.max_step_rad = float(max_step_rad)
        self._initialized = False

    @classmethod
    def from_yaml(cls, config_path: str | Path = "config/o10_config.yaml") -> "SafeOmniHand":
        with open(config_path, "r", encoding="utf-8") as f:
            cfg = yaml.safe_load(f)
        safety = cfg.get("safety", {})
        return cls(
            hand_type=cfg.get("hand_type", "RIGHT"),
            hand_device_id=cfg.get("hand_device_id", 1),
            can_interface=cfg.get("can_interface", "can0"),
            max_step_rad=safety.get("max_step_rad", 0.15),
        )

    def init(self) -> bool:
        self._initialized = bool(self._hand.init())
        return self._initialized

    def get_vendor_info(self):
        return self._hand.get_vendor_info()

    def get_device_info(self):
        return self._hand.get_device_info()

    def get_active_angles(self) -> List[float]:
        return list(self._hand.get_all_active_joint_angles())

    def get_all_angles(self) -> List[float]:
        return list(self._hand.get_all_joint_angles())

    def set_active_angles_safe(self, target_angles: List[float]) -> List[float]:
        """按 max_step_rad 限幅后下发目标主动关节角（单位：弧度）。"""
        if not self._initialized:
            raise RuntimeError("请先调用 init() 初始化灵巧手。")
        if len(target_angles) != self.NUM_ACTIVE_JOINTS:
            raise ValueError(f"O10 主动关节数量必须为 {self.NUM_ACTIVE_JOINTS}。")

        current = self.get_active_angles()
        clamped: List[float] = []
        for cur, tgt in zip(current, target_angles):
            delta = float(tgt) - float(cur)
            if abs(delta) > self.max_step_rad:
                delta = self.max_step_rad if delta > 0 else -self.max_step_rad
            clamped.append(cur + delta)

        self._hand.set_all_active_joint_angles(clamped)
        return clamped

    def smooth_move_to(
        self,
        target_angles: List[float],
        steps: int = 25,
        dt: float = 0.02,
    ) -> None:
        """分步插值平滑运动到目标关节角（默认 50 Hz）。"""
        if len(target_angles) != self.NUM_ACTIVE_JOINTS:
            raise ValueError(f"O10 主动关节数量必须为 {self.NUM_ACTIVE_JOINTS}。")

        start = self.get_active_angles()
        for step in range(1, steps + 1):
            alpha = step / float(steps)
            interp = [s + alpha * (float(t) - s) for s, t in zip(start, target_angles)]
            self.set_active_angles_safe(interp)
            time.sleep(dt)

    def return_zero(self, steps: int = 30, dt: float = 0.02) -> None:
        """离场前平滑回零位（五指自然微张）。"""
        self.smooth_move_to([0.0] * self.NUM_ACTIVE_JOINTS, steps=steps, dt=dt)
