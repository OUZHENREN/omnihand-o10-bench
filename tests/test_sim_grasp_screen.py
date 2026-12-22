"""Demo 1 抓取姿态仿真筛选的测试（需要 mujoco，缺失则跳过；不接真机）。"""

from __future__ import annotations

import pytest

mujoco = pytest.importorskip("mujoco")

from sim import demo1_grasp_screen as g  # noqa: E402


def test_objects_cover_demo1_plus_yogurt():
    assert {"海绵块", "纸杯", "矿泉水瓶", "积木"} <= set(g.OBJECTS)
    assert "酸奶瓶" in g.OBJECTS


def test_score_requires_all_needed_fingers():
    counts = {f: 0 for f in (*g.FINGERS, "palm")}
    counts["index"] = 2  # 拇指缺失
    metrics = {"counts": counts, "other": 0, "penetration_mm": 1.0}
    ok, _ = g.score(metrics, ("thumb", "index"))
    assert ok is False

    counts["thumb"] = 1
    ok2, _ = g.score(metrics, ("thumb", "index"))
    assert ok2 is True


def test_score_rejects_wrong_finger_contacts():
    counts = {f: 0 for f in (*g.FINGERS, "palm")}
    counts["thumb"] = 1
    counts["index"] = 1
    metrics = {"counts": counts, "other": 1, "penetration_mm": 1.0}
    ok, _ = g.score(metrics, ("thumb", "index"))
    assert ok is False


def test_screen_cup_finds_pinch_grasp():
    r = g.screen_object("纸杯", g.OBJECTS["纸杯"], quick=True)
    assert r["grasp"] == "pinch"
    assert r["ok"] is True
    assert r["counts"]["thumb"] >= 1 and r["counts"]["index"] >= 1
    assert 0.0 <= r["penetration_mm"] <= 8.0


def test_screen_sponge_finds_power_grasp():
    r = g.screen_object("海绵块", g.OBJECTS["海绵块"], quick=False)
    assert r["grasp"] == "power"
    assert r["ok"] is True
    assert all(r["counts"][f] >= 1 for f in ("thumb", "index", "middle"))
