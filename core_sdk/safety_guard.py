"""OmniHand 2025 (O10) 安全封装层。

这一层负责任何真机动作的安全边界，真机流程必须遵守下面的软件安全协议：

1. ``init()`` 后先 ``preflight()``；硬错误 / 过温 / 限位异常不通过不得动作；
2. 所有下发都经本类，强制机械限位、名义速度上限、单步限幅与电流上限；
3. 保持姿态用 ``hold()``（``settle()`` 已改为调用它），期间持续检查错误标志 / 温度 / 电流；
4. 动作结束或异常退出时用 ``safe_finish()`` 做 release + 张开；
   收尾失败会提示立即按稳压电源 ON/OFF 断电，绝不静默留在带载姿态。

约定：
- 任何真机动作都必须经由本封装，禁止直接操作底层 ``omnihand`` 对象（``raw`` 仅用于只读探测）。
- ``hand_type`` 非法时直接抛错，绝不静默回退——左右手限位符号相反，猜错等于反向驱动。
"""

from __future__ import annotations

import math
import os
import sys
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

# 力/电流相关默认值（毫安）。O10 的电流接口单位是 mA，合法范围 0–1000。
DEFAULT_GRASP_MAX_CURRENT_MA = 600
DEFAULT_CONTACT_CURRENT_MA = 300   # 绝对阈值（兜底）
DEFAULT_CONTACT_DELTA_MA = 250     # 相对基线增量（辅助判据；空夹本身也会升到 ~200 mA）
DEFAULT_CONTACT_ANGLE_ERROR_RAD = 0.12
DEFAULT_MAX_TEMPERATURE_C = 70       # 电机温度绝对上限（℃，超过立即停止并报错）
DEFAULT_MAX_TEMPERATURE_RISE_C = 15  # 相对升温上限：本机空载读数 37–45℃，绝对值不可靠
DEFAULT_HOLD_CURRENT_MA = 350        # 与 config/o10_config.yaml grasp.hold_current_ma 保持一致
STALL_PROGRESS_EPS = 0.02   # 视为"有推进"的最小弧度改善
STALL_MIN_REMAINING = 0.08  # 残差小于这个值时不判卡住（收尾阶段）
HARD_ERROR_FLAGS = ("motor_except", "overheat", "over_current", "stalled")
SAFE_FINISH_SPEED_SCALE = 0.4  # 收尾张开默认减速，避免异常后动作过猛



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
        grasp_max_current_ma: int = DEFAULT_GRASP_MAX_CURRENT_MA,
        contact_current_ma: int = DEFAULT_CONTACT_CURRENT_MA,
        contact_delta_ma: int = DEFAULT_CONTACT_DELTA_MA,
        contact_angle_error_rad: float = DEFAULT_CONTACT_ANGLE_ERROR_RAD,
        max_temperature_c: int = DEFAULT_MAX_TEMPERATURE_C,
        max_temperature_rise_c: int = DEFAULT_MAX_TEMPERATURE_RISE_C,
        hold_current_ma: int | None = None,
        feedback_every_n: int = 5,
        frame_recv_timeout_ms: int = 0,
        read_retries: int = 3,
        read_retry_delay_s: float = 0.02,
        solver: object | None = None,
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
        # 电流/力相关（单位 mA；0–1000，硬上限 1000）
        self.grasp_max_current_ma = int(grasp_max_current_ma)
        self.contact_current_ma = int(contact_current_ma)
        self.contact_delta_ma = int(contact_delta_ma)
        self.contact_angle_error_rad = float(contact_angle_error_rad)
        self.max_temperature_c = int(max_temperature_c)
        self.max_temperature_rise_c = int(max_temperature_rise_c)
        self._temp_baseline: int | None = None
        if not 0 < self.grasp_max_current_ma <= 1000:
            raise ValueError(f"grasp_max_current_ma 必须在 1–1000 之间，收到 {grasp_max_current_ma!r}")
        self.hold_current_ma = (
            min(DEFAULT_HOLD_CURRENT_MA, self.grasp_max_current_ma)
            if hold_current_ma is None
            else int(hold_current_ma)
        )
        for name, value in (
            ("contact_current_ma", self.contact_current_ma),
            ("contact_delta_ma", self.contact_delta_ma),
            ("hold_current_ma", self.hold_current_ma),
        ):
            if not 0 <= value <= self.grasp_max_current_ma:
                raise ValueError(
                    f"{name} 必须在 0–{self.grasp_max_current_ma} 之间（不得大于 grasp_max_current_ma），收到 {value!r}"
                )
        self.feedback_every_n = max(1, int(feedback_every_n))
        # 通讯健壮性：只影响"读回等待时长"与"读回重试"，不放松任何运动安全限值。
        # 本机经 usbipd 转发，偶发 >50ms 抖动会让 SDK 单帧读超时返回空，
        # 旧实现会直接判异常中止；这里放宽接收超时并做有限重试（仍 fail-closed）。
        self.frame_recv_timeout_ms = int(frame_recv_timeout_ms)
        self.read_retries = max(1, int(read_retries))
        self.read_retry_delay_s = max(0.0, float(read_retry_delay_s))
        # 可注入假 solver：单元测试/CI 不需要安装官方 SDK
        self._solver_obj: object | None = solver
        # 最近一次动作的附加信息（是否因接触提前停止等）
        self.last_move_info: dict[str, object] = {}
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
        grasp = cfg.get("grasp", {}) or {}
        comm = cfg.get("comm", {}) or {}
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
            grasp_max_current_ma=grasp.get("max_current_ma", DEFAULT_GRASP_MAX_CURRENT_MA),
            contact_current_ma=grasp.get("contact_current_ma", DEFAULT_CONTACT_CURRENT_MA),
            contact_delta_ma=grasp.get("contact_delta_ma", DEFAULT_CONTACT_DELTA_MA),
            contact_angle_error_rad=grasp.get(
                "contact_angle_error_rad", DEFAULT_CONTACT_ANGLE_ERROR_RAD
            ),
            max_temperature_c=safety.get("max_temperature_c", DEFAULT_MAX_TEMPERATURE_C),
            max_temperature_rise_c=safety.get(
                "max_temperature_rise_c", DEFAULT_MAX_TEMPERATURE_RISE_C
            ),
            hold_current_ma=grasp.get("hold_current_ma", DEFAULT_HOLD_CURRENT_MA),
            feedback_every_n=grasp.get("feedback_every_n", 5),
            frame_recv_timeout_ms=comm.get("frame_recv_timeout_ms", 0),
            read_retries=comm.get("read_retries", 3),
            read_retry_delay_s=comm.get("read_retry_delay_s", 0.02),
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
        if self._initialized and self.frame_recv_timeout_ms > 0:
            setter = getattr(self._hand, "set_frame_recv_timeout", None)
            if callable(setter):
                try:
                    setter(self.frame_recv_timeout_ms)
                except Exception as exc:  # noqa: BLE001 - 设置失败不应阻止上机，降级告警
                    warnings.warn(
                        f"设置单帧接收超时失败（{exc}），沿用 SDK 默认值。",
                        SafetyWarning,
                        stacklevel=2,
                    )
        return self._initialized

    def get_vendor_info(self):
        return self._hand.get_vendor_info()

    def get_device_info(self):
        return self._hand.get_device_info()

    def get_active_angles(self) -> list[float]:
        values = self._read_list(self._hand.get_all_active_joint_angles, "主动关节角")
        return [float(v) for v in values]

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

    def _read_list(
        self, reader: Callable[[], Sequence[object]], what: str
    ) -> list[object]:
        """读回一组 10 项数据：瞬时超时（返回空/不全）时有限重试，仍不全才 fail-closed。

        只读操作，重试不改变任何运动安全限值；目的是抵御 usbipd/CAN 偶发 >50ms 抖动，
        避免一次瞬时超时就把整个动作判死。
        """
        last_len = 0
        for attempt in range(self.read_retries):
            values = reader() or []
            last_len = len(values)
            if last_len == self.NUM_ACTIVE_JOINTS:
                return list(values)
            if attempt + 1 < self.read_retries and self.read_retry_delay_s > 0:
                self._sleep(self.read_retry_delay_s)
        raise SafetyError(
            f"{what}读回数量异常：期望 {self.NUM_ACTIVE_JOINTS}，实际 {last_len}"
            f"（已重试 {self.read_retries} 次，疑似通讯超时）"
        )

    # ------------------------------------------------------------ 电流/力控
    def get_currents(self) -> list[int]:
        """读回 10 个电机的电流报告（单位 mA）。"""
        self._require_initialized()
        values = self._read_list(self._hand.get_all_current_reports, "电流")
        return [int(v) for v in values]

    def get_temperatures(self) -> list[int]:
        """读回 10 个电机温度（℃）。"""
        self._require_initialized()
        values = self._read_list(self._hand.get_all_temperature_reports, "温度")
        return [int(v) for v in values]

    def get_error_flags(self) -> list[dict[str, bool]]:
        """读回 10 个电机的错误标志（通讯异常/堵转/过流/过温等）。"""
        self._require_initialized()
        reports = self._read_list(self._hand.get_all_error_reports, "错误标志")
        flags: list[dict[str, bool]] = []
        for report in reports:
            flags.append(
                {
                    name: bool(getattr(report, name))
                    for name in ("commu_except", "motor_except", "over_current", "overheat", "stalled")
                }
            )
        return flags

    def check_temperature(self, limit_c: int | None = None, rise_limit_c: int | None = None) -> int:
        """温度保护：绝对上限 + 相对升温上限，任一超限即抛错。返回当前最高温。

        本机实测空载读数就有 37–45 ℃（疑似传感器偏置），所以只看绝对值会把正常状态当过热，
        因此增加"相对本次动作起点上升不超过 15 ℃"的判据。
        """
        limit = self.max_temperature_c if limit_c is None else int(limit_c)
        rise_limit = self.max_temperature_rise_c if rise_limit_c is None else int(rise_limit_c)
        temps = self.get_temperatures()
        peak = max(temps, default=0)
        if self._temp_baseline is None:
            self._temp_baseline = peak
        rise = peak - self._temp_baseline
        if peak >= limit:
            raise SafetyError(
                f"电机过热：最高 {peak} ℃ ≥ 绝对上限 {limit} ℃，已停止（温度：{temps}）"
            )
        if rise >= rise_limit:
            raise SafetyError(
                f"电机升温过快：{self._temp_baseline} ℃ → {peak} ℃（+{rise}℃ ≥ {rise_limit}℃），已停止"
            )
        return peak

    def check_error_flags(
        self, *, strict_comms: bool = False, warn_comms: bool = True
    ) -> list[dict[str, bool]]:
        """读取电机错误标志；硬错误一律阻断，通讯残留默认只告警。"""
        self._require_initialized()
        flags = self.get_error_flags()
        hard = [
            {"joint": index + 1, **{k: v for k, v in item.items() if v and k in HARD_ERROR_FLAGS}}
            for index, item in enumerate(flags)
            if any(item.get(k) for k in HARD_ERROR_FLAGS)
        ]
        if hard:
            raise SafetyError(f"电机存在硬件错误标志，禁止动作：{hard}")
        comms = [
            {"joint": index + 1, "commu_except": True}
            for index, item in enumerate(flags)
            if item.get("commu_except")
        ]
        if comms:
            message = f"存在通讯异常标志（可能是历史 CAN 抖动残留，建议断电重启清零）：{comms}"
            if strict_comms:
                raise SafetyError(message)
            if warn_comms:
                warnings.warn(message, SafetyWarning, stacklevel=2)
        return flags

    def check_health(self, *, current_limit_ma: int | None = None) -> dict[str, object]:
        """运行时体检：错误标志 / 温度 / 电流；任一超限立即抛 SafetyError。"""
        self.check_error_flags(warn_comms=False)
        peak_temperature = self.check_temperature()
        currents = self.get_currents()
        limit = self.grasp_max_current_ma if current_limit_ma is None else int(current_limit_ma)
        if not 0 < limit <= self.grasp_max_current_ma:
            raise ValueError(
                f"current_limit_ma 必须在 1–{self.grasp_max_current_ma} 之间，收到 {current_limit_ma!r}"
            )
        peak_current = max(currents, default=0)
        if peak_current >= limit:
            raise SafetyError(
                f"运行中电流过高：峰值 {peak_current} mA ≥ 上限 {limit} mA，已停止。电流={currents}"
            )
        return {
            "peak_temperature_c": peak_temperature,
            "currents": currents,
            "peak_current_ma": peak_current,
        }

    def preflight(self, strict_comms: bool = False) -> dict[str, object]:
        """动作前自检：错误标志 / 温度 / 当前角度是否在限位内。

        有任何电机硬错误标志或过温 → 抛 SafetyError；角度越界或通讯残留 → 发 SafetyWarning。
        """
        self._require_initialized()
        self.check_error_flags(strict_comms=strict_comms)
        peak = self.check_temperature()
        angles = self.get_active_angles()
        out_of_range = [
            (joint.name, round(value, 3), joint.lower, joint.upper)
            for joint, value in zip(self.joints, angles, strict=True)
            if not (joint.lower - 0.02 <= value <= joint.upper + 0.02)
        ]
        if out_of_range:
            warnings.warn(
                f"当前角度超出限位（可能标定/映射有误）：{out_of_range}", SafetyWarning, stacklevel=2
            )
        currents = self.get_currents()
        return {
            "temperatures": self.get_temperatures(),
            "peak_temperature_c": peak,
            "angles": angles,
            "currents": currents,
            "out_of_range": out_of_range,
        }

    def _solver(self) -> object:
        """懒加载官方 Solver（角度 <-> 电机编码换算），无设备依赖。"""
        if self._solver_obj is None:
            from omnihand import OmniHand2025Solver

            self._solver_obj = OmniHand2025Solver(self.side == "LEFT")
        return self._solver_obj

    def angles_to_encoders(self, angles: Sequence[float]) -> list[int]:
        """主动关节角（rad）→ 电机原始编码值（0–4096）。"""
        # 必须传纯 Python float：SDK 的 nanobind 绑定收到 numpy 标量会静默返回空向量
        converted = self._solver().active_joint_pos_to_actuator_input([float(v) for v in angles])
        encoders = [int(round(v)) for v in (converted or [])]
        if len(encoders) != self.NUM_ACTIVE_JOINTS:
            raise SafetyError(
                f"角度换算失败：期望 {self.NUM_ACTIVE_JOINTS} 个编码值，得到 {len(encoders)}；"
                f"输入={[round(float(v), 4) for v in angles]}"
            )
        return encoders

    def encoders_to_angles(self, encoders: Sequence[int]) -> list[float]:
        """电机原始编码值（0–4096）→ 主动关节角（rad）。"""
        converted = self._solver().actuator_input_to_active_joint_pos([int(v) for v in encoders])
        angles = [float(v) for v in (converted or [])]
        if len(angles) != self.NUM_ACTIVE_JOINTS:
            raise SafetyError(f"编码值换算失败：期望 {self.NUM_ACTIVE_JOINTS} 个角度，得到 {len(angles)}")
        return angles

    def hold(self, seconds: float, *, current_limit_ma: int | None = None) -> dict[str, object]:
        """保持当前姿态并持续做运行中体检（10 Hz 下发 + 错误标志/温度/电流检查）。

        任一硬错误、过温或电流达到上限都会立刻抛 ``SafetyError``，由调用方/收尾逻辑
        停止动作。返回 ``angles / samples / currents / peak_current_ma / peak_temperature_c``。
        """
        self._require_initialized()
        seconds = float(seconds)
        if not math.isfinite(seconds) or seconds < 0:
            raise ValueError(f"seconds 必须为非负有限数，收到 {seconds!r}")
        angles = self.get_active_angles()
        deadline = time.monotonic() + seconds
        samples: list[list[int]] = []
        peak_current = 0
        peak_temperature = 0
        while time.monotonic() < deadline:
            self._hand.set_all_active_joint_angles(list(angles))
            remaining = deadline - time.monotonic()
            self._sleep(min(0.1, max(0.0, remaining)))
            health = self.check_health(current_limit_ma=current_limit_ma)
            samples.append(list(health["currents"]))
            peak_current = max(peak_current, int(health["peak_current_ma"]))
            peak_temperature = max(peak_temperature, int(health["peak_temperature_c"]))
        return {
            "angles": angles,
            "samples": samples,
            "currents": samples[-1] if samples else self.get_currents(),
            "peak_current_ma": peak_current,
            "peak_temperature_c": peak_temperature,
        }

    def settle(self, seconds: float) -> list[float]:
        """保持当前姿态若干秒（兼容接口；内部走带体检的 ``hold()``）。"""
        return list(self.hold(seconds)["angles"])

    def release(self) -> list[float]:
        """退出混控/回到纯位置控制：把当前角度重新作为位置指令下发一次。

        O10 不支持 ``set_control_mode``，实测"再发一帧位置指令"即可让电机回到位置模式，
        之后继续用 ``move_to`` 正常控制。
        """
        self._require_initialized()
        angles = self.get_active_angles()
        self._hand.set_all_active_joint_angles(list(angles))
        return angles

    def clamp_currents(self, currents: Sequence[int] | int) -> list[int]:
        """把电流指令裁剪到 0–grasp_max_current_ma，并广播成 10 个值。"""
        if isinstance(currents, int):
            values = [currents] * self.NUM_ACTIVE_JOINTS
        else:
            values = [int(v) for v in currents]
            if len(values) != self.NUM_ACTIVE_JOINTS:
                raise ValueError(
                    f"电流数组必须包含 {self.NUM_ACTIVE_JOINTS} 个值，收到 {len(values)}"
                )
        clamped: list[int] = []
        for value in values:
            if value < 0:
                clamped.append(0)
            elif value > self.grasp_max_current_ma:
                warnings.warn(
                    f"电流指令 {value} mA 超过上限 {self.grasp_max_current_ma} mA，已裁剪",
                    SafetyWarning,
                    stacklevel=2,
                )
                clamped.append(self.grasp_max_current_ma)
            else:
                clamped.append(value)
        return clamped

    def hold_with_current(
        self,
        currents: Sequence[int] | int,
        angles: Sequence[float] | None = None,
    ) -> dict[str, object]:
        """力位混合保持：位置取 ``angles``（默认当前角度），电流上限取 ``currents``。

        走官方 ``mix_control_by_pt``（位置 + 电流）。注意 O10 **不允许**把电流阈值控制
        与混控同时使用，本仓库全程只用混控。
        """
        self._require_initialized()
        pose = self.get_active_angles() if angles is None else self._validate_target(angles)
        torques = self.clamp_currents(currents)
        positions = self.angles_to_encoders(pose)
        result = self._hand.mix_control_by_pt(positions, torques)
        return {"angles": list(pose), "currents": torques, "result": result}

    def close_until_contact(
        self,
        target_angles: Sequence[float],
        speed_scale: float | None = None,
        contact_current_ma: int | None = None,
        contact_delta_ma: int | None = None,
        contact_angle_error_rad: float | None = None,
        hold_current_ma: int | None = None,
        timeout_s: float | None = None,
    ) -> dict[str, object]:
        """闭合到"碰到物体"为止，然后切力位混合保持。

        每 ``feedback_every_n`` 个周期读一次电流，任一关节电流 ≥ ``contact_current_ma``
        即判定接触，立刻停止闭合并转入 ``hold_with_current``。
        """
        threshold = self.contact_current_ma if contact_current_ma is None else int(contact_current_ma)
        delta = self.contact_delta_ma if contact_delta_ma is None else int(contact_delta_ma)
        angle_error = (
            self.contact_angle_error_rad
            if contact_angle_error_rad is None
            else float(contact_angle_error_rad)
        )
        hold = self.hold_current_ma if hold_current_ma is None else int(hold_current_ma)
        if threshold > self.grasp_max_current_ma:
            raise ValueError(
                f"contact_current_ma={threshold} 不得大于 grasp_max_current_ma={self.grasp_max_current_ma}"
            )

        self.move_to(
            target_angles,
            speed_scale=speed_scale,
            timeout_s=timeout_s,
            stop_on_current_ma=threshold,
            stop_on_current_delta_ma=delta,
            stop_on_angle_error_rad=angle_error,
        )
        info = dict(self.last_move_info)
        angles = self.get_active_angles()
        held = self.hold_with_current(hold, angles=angles)
        info.update(
            {
                "contacted": bool(info.get("stopped_early")),
                "hold_current_ma": hold,
                "angles": angles,
                "currents_after": self.get_currents(),
                "hold": held,
            }
        )
        return info

    def squeeze_to_current(
        self,
        target_angles: Sequence[float],
        current_ma: int | None = None,
        speed_scale: float | None = None,
        squeeze_extra_rad: float = 0.10,
        hold_s: float = 0.0,
        back_off_rad: float = 0.03,
        timeout_s: float | None = None,
        feedback_every_n: int | None = None,
    ) -> dict[str, object]:
        """按"电流限力"挤压到目标姿态，**适合海绵/纸杯/手套这类软、易变形物体**。

        实现方式（2026-12-16 真机实测结论）：**不用混控**——官方
        ``mix_control_by_pt`` 在本机固件上不驱动电机（连发 10 帧 ticks 不变），
        因此改为「位置流送 + 电流监控 + 到限回退」：

        1. 朝 ``target + squeeze_extra_rad``（限位内）流送位置；
        2. 每 ``feedback_every_n`` 个周期读一次电流；
        3. 峰值达到电流上限 → 立即停，并**回退 back_off_rad**（避免持续压紧）；
        4. 也可以因为位置误差过大（硬物挡住）而停。

        返回 dict：angles / currents / peak_ma / contacted / reason。
        """
        self._require_initialized()
        target = self._validate_target(target_angles)
        cap_value = self.hold_current_ma if current_ma is None else int(current_ma)
        cap = self.clamp_currents(cap_value)
        limit = max(cap)
        scale = self.speed_scale if speed_scale is None else float(speed_scale)
        if not math.isfinite(scale) or scale <= 0:
            raise ValueError(f"speed_scale 必须为正数，收到 {speed_scale!r}")

        start = self.get_active_angles()
        # 仅对实际发生明显闭合的关节沿闭合方向（target - start）外推 squeeze_extra_rad，
        # 既正确处理负向闭合关节（如 R_thumb_abad_joint），又不把原本保持张开的手指压弯。
        deep: list[float] = []
        active_dir: list[float] = []
        for s0, value, joint in zip(start, target, self.joints, strict=True):
            diff = value - s0
            if abs(diff) > 0.04:
                direction = math.copysign(1.0, diff)
                deep.append(joint.clamp(value + direction * squeeze_extra_rad))
                active_dir.append(direction)
            else:
                deep.append(joint.clamp(value))
                active_dir.append(0.0)

        distance = max((abs(d - s0) for s0, d in zip(start, deep, strict=True)), default=0.0)
        if distance <= 1e-6:
            return {
                "angles": list(start),
                "currents": self.get_currents(),
                "peak_ma": 0,
                "contacted": False,
                "reason": "already",
            }

        speed = self.max_joint_speed_rad_s * scale
        duration = distance / speed
        every_n = max(1, int(feedback_every_n if feedback_every_n is not None else self.feedback_every_n))
        interval = 1.0 / self.control_hz
        n = max(2, math.ceil(duration * self.control_hz))
        budget = timeout_s if timeout_s is not None else duration * 3.0 + 3.0

        self._temp_baseline = max(self.get_temperatures(), default=0)
        self.last_move_info = {
            "mode": "squeeze",
            "stopped_early": False,
            "reason": "completed",
            "cap_ma": limit,
            "currents": None,
        }
        started = time.monotonic()
        peak_overall = 0
        for i in range(1, n + 1):
            ratio = i / n
            point = [
                self.joints[index].clamp(s0 + (d - s0) * ratio)
                for index, (s0, d) in enumerate(zip(start, deep, strict=True))
            ]
            self._hand.set_all_active_joint_angles(point)
            self.last_move_info["cycles"] = i
            self._sleep(interval)
            if i % every_n == 0:
                self.check_temperature()
                currents = self.get_currents()
                peak = max(currents, default=0)
                peak_overall = max(peak_overall, peak)
                self.last_move_info["currents"] = currents
                actual = self.get_active_angles()
                angle_error = max((abs(c - a) for c, a in zip(point, actual, strict=True)), default=0.0)
                self.last_move_info["angle_error"] = round(angle_error, 4)
                if peak >= limit:
                    self.last_move_info.update(
                        {"stopped_early": True, "reason": f"电流到限：{peak} mA ≥ {limit} mA"}
                    )
                    break
                if angle_error >= self.contact_angle_error_rad:
                    self.last_move_info.update(
                        {
                            "stopped_early": True,
                            "reason": f"硬物阻挡：位置误差 {angle_error:.3f} rad",
                        }
                    )
                    break
            if time.monotonic() - started > budget:
                raise SafetyError(f"squeeze_to_current 超时（预算 {budget:.1f}s）")

        # 先把挤压阶段的信息存下来：后面的回退 move_to 会覆盖 last_move_info
        squeeze_info = dict(self.last_move_info)
        angles = self.get_active_angles()
        squeeze_info["angles_at_stop"] = [round(float(v), 4) for v in angles]
        if squeeze_info["stopped_early"] and back_off_rad > 0:
            # 每个关节沿"回起点"方向退 back_off_rad（不超过它自己走过的距离）
            relaxed = []
            for index, (a, s0) in enumerate(zip(angles, start, strict=True)):
                room = s0 - a
                step = min(abs(room), back_off_rad)
                relaxed.append(self.joints[index].clamp(a + math.copysign(step, room) if room else a))
            self.move_to(relaxed, speed_scale=max(scale, 0.5))
            angles = self.get_active_angles()

        # 力收敛：位置模式夹硬物时，电流对位置极其敏感，沿各主动闭合方向微调使电流落入 [60%, 100%]
        for _ in range(4):
            if not squeeze_info.get("stopped_early"):
                break
            peak = max(self.get_currents(), default=0)
            if 0.6 * limit <= peak <= limit:
                break
            # peak 偏低 -> 沿闭合方向加紧；peak 偏高 -> 沿反方向松开（不越过起点）
            step = 0.012 if peak < 0.6 * limit else -0.012
            cur = self.get_active_angles()
            adjusted: list[float] = []
            for index, (a, s0, direction) in enumerate(zip(cur, start, active_dir, strict=True)):
                if direction == 0.0:
                    adjusted.append(a)
                    continue
                candidate = a + direction * step
                if step < 0 and (candidate - s0) * direction < 0:
                    candidate = s0
                adjusted.append(self.joints[index].clamp(candidate))
            self.move_to(adjusted, speed_scale=0.4)
            angles = self.get_active_angles()

        if hold_s > 0:
            deadline = time.monotonic() + hold_s
            while time.monotonic() < deadline:
                self._hand.set_all_active_joint_angles(list(angles))
                self._sleep(0.1)

        currents = self.get_currents()
        self.last_move_info = squeeze_info
        return {
            "angles": angles,
            "currents": currents,
            "peak_ma": max(peak_overall, max(currents, default=0)),
            "contacted": bool(squeeze_info["stopped_early"]),
            "reason": str(squeeze_info["reason"]),
            "angles_at_stop": squeeze_info.get("angles_at_stop"),
            "cap_ma": limit,
        }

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
        stop_on_current_ma: int | None = None,
        stop_on_current_delta_ma: int | None = None,
        stop_on_angle_error_rad: float | None = None,
        back_off_rad: float = 0.05,
        feedback_every_n: int | None = None,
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
            return self._move_to_stream(
                target_angles,
                speed_scale,
                timeout_s,
                stop_on_current_ma=stop_on_current_ma,
                stop_on_current_delta_ma=stop_on_current_delta_ma,
                stop_on_angle_error_rad=stop_on_angle_error_rad,
                back_off_rad=back_off_rad,
                feedback_every_n=feedback_every_n,
            )
        return self._move_to_closed_loop(target_angles, speed_scale, timeout_s)

    def _move_to_stream(
        self,
        target_angles: Sequence[float],
        speed_scale: float | None,
        timeout_s: float | None,
        *,
        stop_on_current_ma: int | None = None,
        stop_on_current_delta_ma: int | None = None,
        stop_on_angle_error_rad: float | None = None,
        back_off_rad: float = 0.05,
        feedback_every_n: int | None = None,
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
            self.last_move_info = {
                "mode": "stream",
                "stopped_early": False,
                "reason": "already",
                "cycles": 0,
            }
            return list(start)

        # smoothstep 缓动（3x²-2x³）：起步/收尾慢、中间快。峰值速度是平均的 1.5 倍，
        # 因此时长按 1.5 倍放大，保证**峰值速度 = 名义上限**，单步仍 ≤ speed×dt。
        easing = True
        duration = distance * (1.5 if easing else 1.0) / speed
        min_n = math.ceil(distance / self.max_step_rad * (1.6 if easing else 1.0))
        n = max(2, min_n, math.ceil(duration * self.control_hz))
        interval = duration / n if duration > 0 else 1.0 / self.control_hz
        budget = timeout_s if timeout_s is not None else duration * 3.0 + 2.0

        every_n = max(1, int(feedback_every_n if feedback_every_n is not None else self.feedback_every_n))
        watch = (
            stop_on_current_ma is not None
            or stop_on_current_delta_ma is not None
            or stop_on_angle_error_rad is not None
        )
        baseline = self.get_currents() if watch else None
        self.last_move_info = {
            "mode": "stream",
            "stopped_early": False,
            "reason": "completed",
            "cycles": 0,
            "baseline_currents": baseline,
            "currents": baseline,
        }

        self._temp_baseline = max(self.get_temperatures(), default=0)
        started = time.monotonic()
        last_command: list[float] = []
        for i in range(1, n + 1):
            raw_ratio = i / n
            ratio = raw_ratio * raw_ratio * (3.0 - 2.0 * raw_ratio) if easing else raw_ratio
            point = []
            for index, (s, t) in enumerate(zip(start, target, strict=True)):
                value = s + (t - s) * ratio
                clamp = self.joints[index].clamp(value)
                point.append(clamp)
            self._hand.set_all_active_joint_angles(point)
            last_command = point
            self.last_move_info["cycles"] = i
            self._sleep(interval)

            # 中途轻量反馈：每 every_n 个周期读一次电流，用于接触检测/提前停止
            if i % every_n == 0:
                self.check_temperature()  # 过热立即中止
            if watch and i % every_n == 0:
                currents = self.get_currents()
                self.last_move_info["currents"] = currents
                peak = max(currents, default=0)
                delta = max(
                    (c - b for c, b in zip(currents, baseline or [0] * len(currents), strict=True)),
                    default=0,
                )
                self.last_move_info["current_delta"] = delta
                actual = self.get_active_angles()
                angle_error = max(
                    (abs(c - a) for c, a in zip(point, actual, strict=True)), default=0.0
                )
                self.last_move_info["angle_error"] = round(angle_error, 4)
                hit_abs = stop_on_current_ma is not None and peak >= stop_on_current_ma
                hit_delta = stop_on_current_delta_ma is not None and delta >= stop_on_current_delta_ma
                hit_angle = stop_on_angle_error_rad is not None and angle_error >= stop_on_angle_error_rad
                if hit_abs or hit_delta or hit_angle:
                    if hit_angle:
                        reason = f"contact: 位置误差 {angle_error:.3f} rad ≥ {stop_on_angle_error_rad} rad"
                    elif hit_delta:
                        reason = f"contact: 电流增量 +{delta} mA ≥ {stop_on_current_delta_ma} mA"
                    else:
                        reason = f"contact: 电流 {peak} mA ≥ {stop_on_current_ma} mA"
                    self.last_move_info.update({"stopped_early": True, "reason": reason})
                    contact_info = dict(self.last_move_info)
                    # 关键安全动作：停在"顶住"的位置会持续大电流，必须回退一点卸力
                    if back_off_rad > 0:
                        actual = self.get_active_angles()
                        relaxed = []
                        for index, (a, s0) in enumerate(zip(actual, start, strict=True)):
                            room = s0 - a
                            step = min(abs(room), back_off_rad)
                            relaxed.append(
                                self.joints[index].clamp(a + math.copysign(step, room) if room else a)
                            )
                        self._move_to_stream(relaxed, 0.5, None, feedback_every_n=every_n)
                        contact_info["backed_off_rad"] = back_off_rad
                        self.last_move_info = contact_info
                    return last_command

            if time.monotonic() - started > budget:
                raise SafetyError(
                    f"move_to(stream) 超时（预算 {budget:.1f}s）：轨迹没能在预期时间内下发完。"
                )

        # 末端校验：给伺服一点时间跟到位，再读一次
        self._sleep(max(0.15, interval * 2))
        final = self.get_active_angles()
        error = max((abs(f - t) for f, t in zip(final, target, strict=True)), default=0.0)
        limit = max(0.10, 2 * self.max_step_rad)
        if error > limit:
            raise SafetyError(
                f"move_to(stream) 未到位：末端误差 {error:.3f} rad > {limit:.3f} rad，"
                f"可能被阻挡或负载过重；读回 {[round(x, 3) for x in final]}。已停止，请检查手周围。"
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


def safe_finish(
    hand: SafeOmniHand,
    *,
    speed_scale: float | None = SAFE_FINISH_SPEED_SCALE,
) -> None:
    """安全收尾：退出混控并把手指张开；失败时明确提示立即断电。

    收尾本身不能保证成功（通信掉线时无法远程让手松开），因此失败时必须让人工
    按稳压电源 ON/OFF 断电，而不是静默结束或反复重试。
    """
    try:
        hand.release()
        hand.open_pose(speed_scale=speed_scale)
    except Exception as exc:
        print(
            f"⚠️ 安全收尾失败（{exc}）！请立即按稳压电源 ON/OFF 断电，"
            "再检查接线与卡阻，不要等软件重试。",
            file=sys.stderr,
        )
        raise
