"""grasp_demo 结果记录：--result 可选 + 交互询问映射（无需真机）。"""

from __future__ import annotations

import builtins

import demos.demo1_grasp.grasp_demo as gd


def test_result_flag_defaults_to_none(monkeypatch):
    """--result 不填时默认 None，由动作结束后交互询问决定。"""
    monkeypatch.setattr("sys.argv", ["grasp_demo.py", "--object", "海绵块"])
    args = gd.parse_args()
    assert args.result is None


def test_ask_result_maps_short_and_full_input(monkeypatch):
    mapping = [
        ("o", "ok"),
        ("ok", "ok"),
        ("s", "slip"),
        ("slip", "slip"),
        ("c", "crush"),
        ("crush", "crush"),
        ("f", "fail"),
        ("fail", "fail"),
        ("", "ok"),
    ]
    for answer, expected in mapping:
        monkeypatch.setattr(builtins, "input", lambda _prompt="", a=answer: a)
        assert gd.ask_result() == expected


def test_ask_result_retries_on_bad_input(monkeypatch):
    seq = iter(["x", "o"])
    monkeypatch.setattr(builtins, "input", lambda _prompt="": next(seq))
    assert gd.ask_result() == "ok"
