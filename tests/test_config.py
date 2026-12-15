"""配置文件测试：确保右手/控制频率等关键项不会在改动中被悄悄改掉。"""

from __future__ import annotations

from pathlib import Path

import yaml

from core_sdk import SafeOmniHand

CONFIG_PATH = Path(__file__).resolve().parents[1] / "config" / "o10_config.yaml"


def load_config() -> dict:
    with open(CONFIG_PATH, encoding="utf-8") as f:
        return yaml.safe_load(f)


def test_config_declares_right_hand():
    assert load_config()["hand_type"] == "RIGHT"


def test_config_has_required_safety_entries():
    safety = load_config()["safety"]
    assert safety["max_step_rad"] == 0.15
    assert safety["control_hz"] == 50.0
    assert safety["speed_scale"] == 1.0
    assert safety["max_joint_speed_rad_s"] == 2.0


def test_config_uses_can_fd_bitrates():
    cfg = load_config()
    assert cfg["can_bitrate"] == 1_000_000
    assert cfg["can_dbitrate"] == 5_000_000
    assert cfg["can_interface"] == "can0"
    assert cfg["connection"] == "socketcan"
    assert cfg["canfd_device_id"] == 0
    assert cfg["canfd_channel_id"] == 0
    assert cfg["uart_port"] == "/dev/ttyACM0"


def test_from_yaml_maps_every_safety_field(monkeypatch):
    captured: dict = {}

    def fake_init(self, **kwargs):
        captured.update(kwargs)

    monkeypatch.setattr(SafeOmniHand, "__init__", fake_init)
    SafeOmniHand.from_yaml(CONFIG_PATH)

    assert captured["hand_type"] == "RIGHT"
    assert captured["hand_device_id"] == 1
    assert captured["can_interface"] == "can0"
    assert captured["max_step_rad"] == 0.15
    assert captured["control_hz"] == 50.0
    assert captured["connection"] == "socketcan"
    assert captured["uart_port"] == "/dev/ttyACM0"
    assert captured["speed_scale"] == 1.0
    assert captured["max_joint_speed_rad_s"] == 2.0
