"""官方模型资产测试：确认入库的 URDF/MJCF/STL 仍在且与限位表一致。"""

from __future__ import annotations

from pathlib import Path

import pytest

from core_sdk.urdf import compare_active_limits, parse_urdf_joints

ASSETS = Path(__file__).resolve().parents[1] / "assets" / "omnihand_description"


def test_upstream_note_exists():
    note = ASSETS / "UPSTREAM.md"
    assert note.exists()
    assert "commit" in note.read_text(encoding="utf-8").lower()


@pytest.mark.parametrize("side", ["right", "left"])
def test_vendored_urdf_matches_official_limits(side: str):
    urdf = ASSETS / "urdf" / f"omnihand_{side}.urdf"
    assert urdf.exists(), f"缺少官方模型 {urdf}"

    joints = parse_urdf_joints(urdf)
    assert len(joints) == 16  # 10 主动 + 6 被动

    problems, warnings, passive = compare_active_limits(joints, side.upper())
    assert problems == []
    assert warnings == []
    assert len(passive) == 6


def test_mujoco_models_present():
    mjcf = ASSETS / "mjcf"
    for name in ("omnihand_right.xml", "omnihand_left.xml", "scene.xml", "omnihand_asset.xml"):
        assert (mjcf / name).exists(), f"缺少 MuJoCo 模型 {name}"


def test_meshes_present():
    meshes = ASSETS / "meshes"
    assert len(list(meshes.glob("*.STL"))) >= 10
    assert len(list((meshes / "collision").glob("*.STL"))) >= 5
