"""只读硬件探测：机型信息与 1D 触觉传感器配置。

用途：确认手里的 O10 到底是「标准（非触觉）版」还是「触觉版（with Tactile）」。
做法：读取设备自报的触觉传感器数量与序列号——非触觉版应返回 0 / 空字符串，
而不是靠外观或商品页猜。所有调用都是只读的，不会驱动任何电机。
"""

from __future__ import annotations

from typing import Any, List


def _safe_call(obj: Any, name: str, *args: Any) -> Any:
    """调用底层只读接口；接口缺失或设备未响应时返回 None，不抛异常。"""
    fn = getattr(obj, name, None)
    if not callable(fn):
        return None
    try:
        return fn(*args)
    except Exception:  # noqa: BLE001 - 探测脚本不应因单个接口失败而中断
        return None


def probe_product_type(hand: Any) -> int | None:
    raw = getattr(hand, "raw", hand)
    value = _safe_call(raw, "get_product_type")
    try:
        return int(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def probe_tactile(hand: Any) -> dict:
    """探测触觉传感器。

    返回 ``{"count": int|None, "serial_numbers": list[str], "has_tactile": bool|None}``。
    ``count`` 为 None 表示该固件/机型没有此接口，无法据此判断。
    """
    raw = getattr(hand, "raw", hand)

    count_raw = _safe_call(raw, "get_num_of_tactile_sensors")
    count: int | None
    try:
        count = int(count_raw) if count_raw is not None else None
    except (TypeError, ValueError):
        count = None

    serial_numbers: List[str] = []
    if count:
        for index in range(count):
            sn = _safe_call(raw, "get_sn_of_tactile_sensor", index)
            serial_numbers.append("" if sn is None else str(sn))

    has_tactile = None if count is None else count > 0
    return {"count": count, "serial_numbers": serial_numbers, "has_tactile": has_tactile}


def tactile_verdict(info: dict) -> str:
    """把探测结果翻译成人话。"""
    count = info.get("count")
    if count is None:
        return "无法判定：固件未提供触觉接口，请对照机身铭牌/采购单确认"
    if count == 0:
        return "非触觉版（标准版）：设备自报 0 个触觉传感器"
    return f"触觉版（with Tactile）：设备自报 {count} 个触觉传感器"
