"""OmniHand 2025 (O10) 安全封装层。

这一层只做三件事，但每件都必须可靠：

1. **限位**：目标角先按左右手各自的机械限位裁剪（``limits.py``），越界一律告警；
2. **限速**：每次下发的单关节增量不超过「名义关节速度 × 控制周期」（默认 2.0 rad/s，
   由官方“最小开合时间 0.7s”推算），同时受 ``max_step_rad`` 兜底，避免一步跳到极限位置；
3. **可控收尾**：``open_pose()`` 平滑张开五指，供每日离场断电前使用。

约定：
- 任何真机动作都必须经由本封装，禁止直接操作底层 ``omnihand`` 对象（``raw`` 仅用于只读探测）。
- ``hand_type`` 非法时直接抛错，绝不静默回退——左右手限位符号相反，猜错等于反向驱动。
"""

from __future__ import annotations

import math
import os
import time
import warnings
from collections.abc import Callable, Sequence
from pathlib import Path

import yaml

from .limits import (
    DEFAULT_MAX_JOINT_SPEED,
    NUM_ACTIVE_JOINTS,
    JointSpec,
    clamp_to_limits,
    joints_for,
    normalize_side,
)

try:  # 允许在未安装真机 SDK 的机器上导入本模块做纯逻辑测试
    from omnihand import HandType, OmniHand2025
except ImportError as exc:  # pragma: no cover - 取决于环境
    HandType = None
    OmniHand2025 = None
    _IMPORT_ERR: Exception | None = exc
else:  # pragma: no cover - 取决于环境
    _IMPORT_ERR = None


SUPPORTED_CONNECTIONS = frozenset({"socketcan", "zlgcan", "usb"})

# move_to 的停滞判定：连续这么久没有推进就认为卡住（比单纯等超时更早止损）
STALL_TIMEOUT = 2.0
STALL_PROGRESS_EPS = 0.02   # 视为"有推进"的最小弧度改善
STALL_MIN_REMAINING = 0.08  # 残差小于这个值时不判卡住（收尾阶段）



class SafetyError(RuntimeError):
    """安全层拒绝执行：继续下发会有撞限位/超速风险。"""


class SafetyWarning(UserWarning):
    """目标被安全层修正（裁剪或限速）时发出的告警。"""


class SafeOmniHand:
    """带限位、限速与平滑收尾的 O10 封装。"""

    NUM_ACTIVE_JOINTS = NUM_ACTIVE_JOINTS

    def __init__(
        self,
        hand_type: str = "RIGHT",
        hand_device_id: int = 1,
        can_interface: str = "can0",
        max_step_rad: float = 0.15,
        control_hz: float = 50.0,
        speed_scale: float = 1.0,
        max_joint_speed_rad_s: float = DEFAULT_MAX_JOINT_SPEED,
        connection: str = "socketcan",
        canfd_device_id: int = 0,
        canfd_channel_id: int = 0,
        uart_port: str = "/dev/ttyACM0",
        min_command_interval: float = 0.0,
        trajectory_mode: str = "stream",
        hand: object | None = None,
        sleep: Callable[[float], None] | None = None,
    ) -> None:
        self.side = normalize_side(hand_type)
        self.joints: tuple[JointSpec, ...] = joints_for(self.side)

        self.max_step_rad = float(max_step_rad)
        self.control_hz = float(control_hz)
        self.speed_scale = float(speed_scale)
        self.max_joint_speed_rad_s = float(max_joint_speed_rad_s)
        for name, value in (
            ("max_step_rad", self.max_step_rad),
            ("control_hz", self.control_hz),
            ("speed_scale", self.speed_scale),
            ("max_joint_speed_rad_s", self.max_joint_speed_rad_s),
        ):
            if not math.isfinite(value) or value <= 0:
                raise ValueError(f"{name} 必须为正数，收到 {value!r}")

        self.hand_device_id = int(hand_device_id)
        self.can_interface = str(can_interface)
        self.connection = str(connection).strip().lower()
        if self.connection not in SUPPORTED_CONNECTIONS:
            raise ValueError(
                f"connection 仅支持 {sorted(SUPPORTED_CONNECTIONS)}，收到 {connection!r}"
            )
        self.canfd_device_id = int(canfd_device_id)
        self.canfd_channel_id = int(canfd_channel_id)
        self.uart_port = str(uart_port)
        # 两条指令之间的最小间隔（s）。USB 串口实测高频下发会丢指令（约 2/3 被丢弃），
        # 因此过渡期用 0.12s；CAN-FD 链路可设为 0 或 0.02。
        self.min_command_interval = float(min_command_interval)
        # 轨迹下发方式（2026-12-16 真机实测结论）：
        #   stream      —— 一次读起点，按 control_hz 开环流送插值轨迹（默认，实测 46Hz 可用，
        #                  0.94 rad 用 0.25s 走完，末端误差 0.02 rad）
        #   closed_loop —— 每周期读反馈再下发（旧实现；高频下会因读回往返被拖慢甚至停滞）
        if trajectory_mode not in ("stream", "closed_loop"):
            raise ValueError(f"trajectory_mode 只能是 stream / closed_loop，收到 {trajectory_mode!r}")
        self.trajectory_mode = trajectory_mode
        self._sleep = sleep if sleep is not None else time.sleep
        self._initialized = False

        if hand is not None:  # 测试注入的假手
            self._hand = hand
            return

        if OmniHand2025 is None:
            raise SafetyError(
                "未找到 omnihand Python 包，请先安装官方 SDK（见 docs/sdk_install.md）。"
            ) from _IMPORT_ERR

        ht = HandType.RIGHT if self.side == "RIGHT" else HandType.LEFT
        self._hand = self._create_hand(ht)

    def _create_hand(self, hand_type):
        """按配置选择连接方式：SocketCAN（can0）或 ZLG USB-CANFD（用户态库）。"""
        if self.connection == "usb":
            return OmniHand2025.create_hand_by_usb(
                hand_type=hand_type,
                hand_device_id=self.hand_device_id,
                uart_port=self.uart_port,
            )
        if self.connection == "zlgcan":
            return OmniHand2025.create_hand_by_zlgcan(
                hand_type=hand_type,
                hand_device_id=self.hand_device_id,
                canfd_device_id=self.canfd_device_id,
                canfd_channel_id=self.canfd_channel_id,
            )
        return OmniHand2025.create_hand_socketcan(
            hand_type=hand_type,
            hand_device_id=self.hand_device_id,
            can_interface=self.can_interface,
        )

    # ------------------------------------------------------------------ 构造
    @classmethod
    def from_yaml(
        cls,
        config_path: str | Path = "config/o10_config.yaml",
        *,
        connection: str | None = None,
    ) -> SafeOmniHand:
        with open(config_path, encoding="utf-8") as f:
            cfg = yaml.safe_load(f) or {}
        safety = cfg.get("safety", {}) or {}
        return cls(
            hand_type=cfg.get("hand_type", "RIGHT"),
            hand_device_id=cfg.get("hand_device_id", 1),
            can_interface=cfg.get("can_interface", "can0"),
            max_step_rad=safety.get("max_step_rad", 0.15),
            control_hz=safety.get("control_hz", 50.0),
            speed_scale=safety.get("speed_scale", 1.0),
            max_joint_speed_rad_s=safety.get(
                "max_joint_speed_rad_s", DEFAULT_MAX_JOINT_SPEED
            ),
            connection=connection
            or os.environ.get("OMNIHAND_CONNECTION")
            or cfg.get("connection", "socketcan"),
            canfd_device_id=cfg.get("canfd_device_id", 0),
            canfd_channel_id=cfg.get("canfd_channel_id", 0),
            uart_port=cfg.get("uart_port", "/dev/ttyACM0"),
            min_command_interval=safety.get("min_command_interval", 0.0),
            trajectory_mode=safety.get("trajectory_mode", "stream"),
        )

    # -------------------------------------------------------------- 只读接口
    @property
    def raw(self) -> object:
        """底层 SDK 对象，仅供只读探测（如触觉传感器数量），不要用来直接下发指令。"""
        return self._hand

    @property
    def initialized(self) -> bool:
        return self._initialized

    def init(self) -> bool:
        self._initialized = bool(self._hand.init())
        return self._initialized

    def get_vendor_info(self):
        return self._hand.get_vendor_info()

    def get_device_info(self):
        return self._hand.get_device_info()

    def get_active_angles(self) -> list[float]:
        angles = [float(v) for v in self._hand.get_all_active_joint_angles()]
        return angles

    def get_all_angles(self) -> list[float]:
        return [float(v) for v in self._hand.get_all_joint_angles()]

    def joint_limit_violations(self, angles: Sequence[float]) -> list[str]:
        """检查一组角度是否越界，返回可读描述（用于上机自检）。"""
        if len(angles) != self.NUM_ACTIVE_JOINTS:
            raise ValueError(f"需要 {self.NUM_ACTIVE_JOINTS} 个角度，收到 {len(angles)} 个。")
        messages = []
        for spec, value in zip(self.joints, angles, strict=True):
            if not spec.contains(float(value)):
                messages.append(
                    f"{spec.name}={float(value):+.4f} rad 超出 [{spec.lower:+.4f}, {spec.upper:+.4f}]"
                )
        return messages

    # -------------------------------------------------------------- 下发接口
    def _require_initialized(self) -> None:
        if not self._initialized:
            raise SafetyError("请先调用 init() 初始化灵巧手。")

    def _validate_target(self, target_angles: Sequence[float]) -> list[float]:
        if len(target_angles) != self.NUM_ACTIVE_JOINTS:
            raise ValueError(
                f"O10 主动关节数量必须为 {self.NUM_ACTIVE_JOINTS}，收到 {len(target_angles)} 个。"
            )
        values = []
        for index, value in enumerate(target_angles):
            number = float(value)
            if not math.isfinite(number):
                raise SafetyError(f"第 {index} 个目标角不是有限数值：{value!r}")
            values.append(number)

        clamped, violations = clamp_to_limits(values, self.joints)
        if violations:
            detail = "; ".join(str(v) for v in violations)
            warnings.warn(
                f"目标角超出 {self.side} 手机械限位，已裁剪：{detail}",
                SafetyWarning,
                stacklevel=3,
            )
        return clamped

    def set_active_angles_safe(self, target_angles: Sequence[float]) -> list[float]:
        """按限位 + 单步限幅修正后下发一次目标角（单位：弧度）。"""
        self._require_initialized()
        target = self._validate_target(target_angles)

        current = self.get_active_angles()
        if len(current) != self.NUM_ACTIVE_JOINTS:
            raise SafetyError(
                f"读回主动关节数量异常：期望 {self.NUM_ACTIVE_JOINTS}，实际 {len(current)}。"
            )

        commands: list[float] = []
        for index, (cur, tgt) in enumerate(zip(current, target, strict=True)):
            delta = tgt - cur
            if abs(delta) > self.max_step_rad:
                delta = math.copysign(self.max_step_rad, delta)
                warnings.warn(
                    f"单步增量被限制：{self.joints[index].name} "
                    f"{cur:+.4f} -> {tgt:+.4f} rad，本次只下发 {cur + delta:+.4f}",
                    SafetyWarning,
                    stacklevel=2,
                )
            commands.append(cur + delta)

        self._hand.set_all_active_joint_angles(commands)
        return commands

    def move_to(
        self,
        target_angles: Sequence[float],
        speed_scale: float | None = None,
        timeout_s: float | None = None,
        mode: str | None = None,
    ) -> list[float]:
        """限速移动到目标角（默认走轨迹流送，见 ``trajectory_mode``）。

        stream 模式：读一次起点 → 按 ``control_hz`` 定频下发插值轨迹 → 末端读回校验。
        真机实测（2026-12-16，CAN-FD）：46 Hz 稳定，0.94 rad 用 0.25 s 走完，末端误差 0.02 rad。

        closed_loop 模式：每周期读反馈再下发，滞后时会自动减速，但高频下会被读回往返拖慢。
        """
        self._require_initialized()
        chosen = self.trajectory_mode if mode is None else str(mode)
        if chosen not in ("stream", "closed_loop"):
            raise ValueError(f"mode 只能是 stream / closed_loop，收到 {mode!r}")
        if chosen == "stream":
            return self._move_to_stream(target_angles, speed_scale, timeout_s)
        return self._move_to_closed_loop(target_angles, speed_scale, timeout_s)

    def _move_to_stream(
        self,
        target_angles: Sequence[float],
        speed_scale: float | None,
        timeout_s: float | None,
    ) -> list[float]:
        """开环流送插值轨迹：定频下发，逐点过限位，末端读回校验。"""
        target = self._validate_target(target_angles)
        scale = self.speed_scale if speed_scale is None else float(speed_scale)
        if not math.isfinite(scale) or scale <= 0:
            raise ValueError(f"speed_scale 必须为正数，收到 {speed_scale!r}")

        start = self.get_active_angles()
        if len(start) != self.NUM_ACTIVE_JOINTS:
            raise SafetyError(
                f"读回主动关节数量异常：期望 {self.NUM_ACTIVE_JOINTS}，实际 {len(start)}。"
            )

        speed = self.max_joint_speed_rad_s * scale
        distance = max((abs(t - s) for s, t in zip(start, target, strict=True)), default=0.0)
        if distance <= 1e-6:
            return list(start)

        duration = distance / speed
        # 单步不得超过 max_step_rad（防止 speed_scale 被调得过大时一步跳太远）
        min_n = math.ceil(distance / self.max_step_rad)
        n = max(2, min_n, math.ceil(duration * self.control_hz))
        interval = duration / n if duration > 0 else 1.0 / self.control_hz
        budget = timeout_s if timeout_s is not None else duration * 3.0 + 2.0

        started = time.monotonic()
        last_command: list[float] = []
        for i in range(1, n + 1):
            ratio = i / n
            point = []
            for index, (s, t) in enumerate(zip(start, target, strict=True)):
                value = s + (t - s) * ratio
                clamp = self.joints[index].clamp(value)
                point.append(clamp)
            self._hand.set_all_active_joint_angles(point)
            last_command = point
            self._sleep(interval)
            if time.monotonic() - started > budget:
                raise SafetyError(
                    f"move_to(stream) 超时（预算 {budget:.1f}s）：轨迹没能在预期时间内下发完。"
                )

        # 末端校验：给伺服一点时间跟到位，再读一次
        self._sleep(max(0.15, interval * 2))
        final = self.get_active_angles()
        error = max((abs(f - t) for f, t in zip(final, target, strict=True)), default=0.0)
        if error > max(0.10, 2 * self.max_step_rad):
            warnings.warn(
                f"move_to(stream) 末端误差偏大：{error:.3f} rad，可能被阻挡或负载过重。"
                f"读回 {[round(x, 3) for x in final]}",
                SafetyWarning,
                stacklevel=2,
            )
        return last_command

    def _move_to_closed_loop(
        self,
        target_angles: Sequence[float],
        speed_scale: float | None = None,
        timeout_s: float | None = None,
    ) -> list[float]:
        """闭环限速移动：每周期增量 ≤ 名义速度 × 周期，且 ≤ max_step_rad。"""
        self._require_initialized()
        target = self._validate_target(target_angles)

        scale = self.speed_scale if speed_scale is None else float(speed_scale)
        if not math.isfinite(scale) or scale <= 0:
            raise ValueError(f"speed_scale 必须为正数，收到 {speed_scale!r}")

        dt = 1.0 / self.control_hz
        # 指令间隔取"控制周期"与"设备最小接受间隔"的较大者；每周期步长按实际间隔换算，
        # 这样限速仍然是 speed_scale × 名义速度，不会因为降频而变慢。
        interval = max(dt, self.min_command_interval)
        per_cycle = self.max_joint_speed_rad_s * scale * interval
        step_limits = [min(per_cycle, self.max_step_rad)] * self.NUM_ACTIVE_JOINTS

        start = self.get_active_angles()
        planned_cycles = max(
            (abs(tgt - cur) / limit for cur, tgt, limit in zip(start, target, step_limits, strict=True)),
            default=0.0,
        )
        # 预算按"指令周期 × 余量"给：真机伺服有跟随滞后，按标称 dt 算会偏紧
        # （首次 USB 直连实测：39 个指令周期实际用了 6 s+）。
        budget = timeout_s if timeout_s is not None else planned_cycles * interval * 5.0 + 5.0
        started = time.monotonic()
        deadline = started + budget

        commands: list[float] = []
        best_remaining = float("inf")
        last_progress = started
        while True:
            current = self.get_active_angles()
            if len(current) != self.NUM_ACTIVE_JOINTS:
                raise SafetyError(
                    f"读回主动关节数量异常：期望 {self.NUM_ACTIVE_JOINTS}，实际 {len(current)}。"
                )

            commands = []
            reached = True
            remaining = 0.0
            for cur, tgt, limit in zip(current, target, step_limits, strict=True):
                diff = tgt - cur
                if abs(diff) <= limit:
                    commands.append(tgt)
                else:
                    commands.append(cur + math.copysign(limit, diff))
                    reached = False
                    remaining = max(remaining, abs(diff))  # 用弧度而不是"周期数"，便于设绝对阈值

            self._hand.set_all_active_joint_angles(commands)
            self._sleep(interval)
            now = time.monotonic()
            if reached:
                return commands

            # 进度跟踪：只有"还有明显距离"且连续 2 s 没有推进才算卡住。
            # 收尾阶段（残差 < STALL_MIN_REMAINING）本来就不会有大推进，不能误判。
            if remaining < best_remaining - STALL_PROGRESS_EPS:
                best_remaining = remaining
                last_progress = now
            elif remaining > STALL_MIN_REMAINING and now - last_progress > STALL_TIMEOUT:
                raise SafetyError(
                    f"move_to 停滞（{STALL_TIMEOUT:.0f}s 无推进）：关节可能被卡住或未按指令跟随，"
                    "请立即检查手周围是否有阻挡，并断电排查。"
                )

            if now > deadline:
                raise SafetyError(
                    f"move_to 超时（{budget:.1f}s，已执行 {now - started:.1f}s）："
                    "关节没有在预期时间内到位，请检查供电、连接与是否被卡住。"
                )
            self._sleep(dt)

    def open_pose(
        self,
        speed_scale: float | None = None,
        timeout_s: float | None = None,
    ) -> list[float]:
        """平滑张开五指到全伸姿态（``[0.0] * 10``），供离场断电前使用。

        注意：这是“张开/复位”而不是把手指收拢的机械零位。
        """
        return self.move_to(
            [0.0] * self.NUM_ACTIVE_JOINTS,
            speed_scale=speed_scale,
            timeout_s=timeout_s,
        )

    def return_zero(self, **kwargs) -> list[float]:
        """已废弃：语义容易误解为“收拢”，请改用 :meth:`open_pose`。"""
        warnings.warn(
            "return_zero() 已更名为 open_pose()（该动作是张开五指，不是收拢）。",
            DeprecationWarning,
            stacklevel=2,
        )
        return self.open_pose(**kwargs)
