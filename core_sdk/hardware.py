"""只读硬件探测：机型信息与 1D 触觉传感器配置。

用途：确认手里的 O10 到底是「标准（非触觉）版」还是「触觉版（with Tactile）」。
注意：非触觉版固件同样会返回协议固定定义的 7 路触觉表，但数据恒为 0、SN 查询超时；
判断真伪必须通过“按压指尖看原始数据是否变化”。所有调用均为只读，不驱动任何电机。
"""

from __future__ import annotations

import re
from typing import Any

_HAND_TYPE_RE = re.compile(r"Hand Type:\s*([^\]\n\r]*)")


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

    serial_numbers: list[str] = []
    if count:
        for index in range(count):
            sn = _safe_call(raw, "get_sn_of_tactile_sensor", index)
            serial_numbers.append("" if sn is None else str(sn))

    has_tactile = None if count is None else count > 0
    return {"count": count, "serial_numbers": serial_numbers, "has_tactile": has_tactile}


def reported_hand_type(device_info: Any) -> str | None:
    """从设备信息里取“Hand Type”字段（设备自报的左右手）。

    返回 ``None`` 表示设备信息里没有该字段；返回 ``"UNKNOWN"`` 表示字段存在但未填写。
    """
    if device_info is None:
        return None
    # 设备信息是多行文本，字段形如 "\t[Hand Type: Unknown]"；用正则取到 ] 或换行为止，
    # 避免把括号带进值里（曾导致 "UNKNOWN]" 被误判为手型不一致）。
    match = _HAND_TYPE_RE.search(str(device_info))
    if match is None:
        return None
    value = match.group(1).strip().upper()
    return value or None


def hand_type_verdict(reported: str | None, configured: str) -> tuple[bool, str]:
    """判断设备自报手型是否与配置一致。返回 (是否一致, 说明)。"""
    if reported is None:
        return True, "设备未提供手型字段，无法核对（请对照机身铭牌）"
    if reported in ("UNKNOWN", "NONE", ""):
        return False, (
            f"设备未上报手型（{reported}）。已按配置使用 {configured}，"
            "请以实物/铭牌核对左右手，配反会导致限位方向相反"
        )
    if reported != configured:
        return False, f"设备自报 {reported}，与配置 {configured} 不一致，必须先改配置再上机"
    return True, f"设备自报 {reported}，与配置一致"


def probe_tactile_data(hand: Any) -> list[dict]:
    """读一次触觉原始数据，返回每路传感器的点数与统计。

    注意：非触觉版固件同样会返回完整传感器表（协议固定 7 路），
    但数据恒为 0、序列号读取超时。**判断有没有触觉只能靠"按压是否有响应"。**
    """
    raw = getattr(hand, "raw", hand)
    frames = _safe_call(raw, "get_all_tactile_sensor_data_raw")
    rows: list[dict] = []
    if not frames:
        return rows
    for item in frames:
        try:
            values = [int(v) for v in item.data]
        except Exception:  # noqa: BLE001
            continue
        sensor = getattr(item, "sensor_id", "?")
        rows.append(
            {
                "sensor": str(sensor).split(".")[-1],
                "points": len(values),
                "total": sum(values),
                "peak": max(values) if values else 0,
            }
        )
    return rows


def tactile_data_verdict(rows: list[dict]) -> str:
    """根据一次读数给出结论（需要人手按压才有意义）。"""
    if not rows:
        return "读不到触觉数据"
    if sum(row["total"] for row in rows) == 0:
        return (
            "数据全为 0：若按压时仍为 0，说明**没有实际触觉传感器**"
            "（非触觉版固件也会返回 7 路固定传感器表）"
        )
    return "检测到非零触觉数据 → 确有触觉传感器"


def tactile_verdict(info: dict) -> str:
    """把探测结果翻译成人话。"""
    count = info.get("count")
    if count is None:
        return "无法判定：固件未提供触觉接口，请对照机身铭牌/采购单确认"
    if count == 0:
        return "设备自报 0 个触觉传感器（按此判为非触觉版）"
    return (
        f"设备自报 {count} 个触觉传感器。**数量不可信**：非触觉版固件也返回固定 7 路，"
        "必须按压看数据是否变化"
    )
