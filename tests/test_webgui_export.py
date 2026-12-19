"""校验 webgui 的模型导出：hand.json 结构与 URDF 正运动学。

核心思路：网页（three.js）和 MuJoCo 用的是同一份官方模型。这里用 numpy 复刻网页端的
FK（URDF origin/axis + 被动关节 polycoef 耦合），再和 MuJoCo（scene.xml）里对应 body
的指尖间距逐姿态比对。两边必须一致，否则"网页看到的手势"和真机不是一回事。

不依赖浏览器、不依赖真机，CI 可跑。
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
HAND_JSON = ROOT / "webgui/public/hand.json"
SCENE = ROOT / "assets/omnihand_description/mjcf/scene.xml"

ACTIVE_EXPECTED = [
    "R_thumb_roll_joint",
    "R_thumb_abad_joint",
    "R_thumb_mcp_joint",
    "R_index_abad_joint",
    "R_index_pip_joint",
    "R_middle_pip_joint",
    "R_ring_abad_joint",
    "R_ring_pip_joint",
    "R_pinky_abad_joint",
    "R_pinky_pip_joint",
]

TIPS = {
    "thumb": "R_thumb_tip",
    "index": "R_index_tip",
    "middle": "R_middle_tip",
    "ring": "R_ring_tip",
    "pinky": "R_pinky_tip",
}


@pytest.fixture(scope="module")
def hand() -> dict:
    assert HAND_JSON.exists(), "缺少 webgui/public/hand.json，先跑 scripts/export_hand_web.py"
    return json.loads(HAND_JSON.read_text(encoding="utf-8"))


# ---------- 网页端 FK 的 numpy 复刻 ----------

def _rot_axis(axis: np.ndarray, q: float) -> np.ndarray:
    a = axis / np.linalg.norm(axis)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(q) * K + (1 - math.cos(q)) * (K @ K)


def _rot_rpy(rpy: list[float]) -> np.ndarray:
    roll, pitch, yaw = rpy
    cr, sr = math.cos(roll), math.sin(roll)
    cp, sp = math.cos(pitch), math.sin(pitch)
    cy, sy = math.cos(yaw), math.sin(yaw)
    Rx = np.array([[1, 0, 0], [0, cr, -sr], [0, sr, cr]])
    Ry = np.array([[cp, 0, sp], [0, 1, 0], [-sp, 0, cp]])
    Rz = np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1]])
    return Rz @ Ry @ Rx


def _tf(xyz: list[float], rpy: list[float]) -> np.ndarray:
    T = np.eye(4)
    T[:3, :3] = _rot_rpy(rpy)
    T[:3, 3] = xyz
    return T


def _polyval(coef: list[float], q: float) -> float:
    return sum(c * q**i for i, c in enumerate(coef))


def link_world(hand: dict, angles: dict[str, float]) -> dict[str, np.ndarray]:
    """按 hand.json 的层级算每个 link 的世界变换（含被动关节耦合）。"""
    joints = {j["name"]: j for j in hand["joints"]}
    by_parent: dict[str, list[str]] = {}
    for j in hand["joints"]:
        by_parent.setdefault(j["parent"], []).append(j["name"])

    # 被动关节角 = polycoef(驱动关节角)，并夹到限位
    q = {n: 0.0 for n in joints}
    for c in hand["couplings"]:
        v = _polyval(c["poly"], angles.get(c["driver"], 0.0))
        j = joints[c["passive"]]
        q[c["passive"]] = float(min(j["upper"], max(j["lower"], v)))
    for n, v in angles.items():
        q[n] = v

    world = {hand["root"]: np.eye(4)}

    def walk(parent: str) -> None:
        for name in by_parent.get(parent, []):
            j = joints[name]
            T = world[parent] @ _tf(j["xyz"], j["rpy"])
            axis = np.array(j["axis"], dtype=float)
            R = np.eye(4)
            R[:3, :3] = _rot_axis(axis, q[name])
            world[j["child"]] = T @ R
            walk(j["child"])

    walk(hand["root"])
    return world


def tip_positions(hand: dict, angles: dict[str, float]) -> dict[str, np.ndarray]:
    world = link_world(hand, angles)
    return {k: world[v][:3, 3] * 1000.0 for k, v in hand["tips"].items()}  # mm


# ---------- 测试 ----------

def test_structure(hand: dict) -> None:
    assert hand["active_joints"] == ACTIVE_EXPECTED
    assert len(hand["couplings"]) == 6, "O10 有 6 个被动关节由 equality 驱动"
    revolute = [j for j in hand["joints"] if j["type"] != "fixed"]
    assert len(revolute) == 16, "10 主动 + 6 被动 = 16 个可动关节"
    assert sum(1 for j in hand["joints"] if j["active"]) == 10
    for f in hand["fingers"]:
        assert f["joints"], f"{f['name']} 没有关节"
    for name, pose in hand["presets"].items():
        assert set(pose) == set(ACTIVE_EXPECTED), f"姿态 {name} 的关节集合不对"


def test_presets_within_limits(hand: dict) -> None:
    limits = {j["name"]: (j["lower"], j["upper"]) for j in hand["joints"]}
    for name, pose in hand["presets"].items():
        for jn, v in pose.items():
            lo, hi = limits[jn]
            assert lo - 1e-6 <= v <= hi + 1e-6, f"{name}/{jn}={v} 超出限位 ({lo},{hi})"


def test_meshes_present(hand: dict) -> None:
    for link in hand["links"].values():
        if link["mesh"]:
            assert (ROOT / "webgui/public/meshes" / link["mesh"]).exists(), link["mesh"]


def test_fk_matches_mujoco(hand: dict) -> None:
    """逐姿态比较 URDF-FK 与 MuJoCo 的指尖间距，误差 < 0.5 mm。"""
    mujoco = pytest.importorskip("mujoco")
    model = mujoco.MjModel.from_xml_path(str(SCENE))
    data = mujoco.MjData(model)
    jn = [model.joint(i).name for i in range(model.njnt)]

    for pose_name, pose in hand["presets"].items():
        assert set(pose) == set(ACTIVE_EXPECTED)

        # MuJoCo：设主动角 + 按同一 polycoef 设被动角，再算运动学
        data.qpos[:] = 0.0
        for name, v in pose.items():
            data.qpos[jn.index(name)] = v
        for c in hand["couplings"]:
            j = next(x for x in hand["joints"] if x["name"] == c["passive"])
            v = _polyval(c["poly"], pose[c["driver"]])
            data.qpos[jn.index(c["passive"])] = min(j["upper"], max(j["lower"], v))
        mujoco.mj_forward(model, data)
        mj = {
            k: data.xpos[model.body(v).id].copy() * 1000.0
            for k, v in TIPS.items()
        }

        urdf = tip_positions(hand, pose)
        for a, b in [("thumb", "index"), ("thumb", "pinky"), ("index", "middle")]:
            d_mj = float(np.linalg.norm(mj[a] - mj[b]))
            d_urdf = float(np.linalg.norm(urdf[a] - urdf[b]))
            assert abs(d_mj - d_urdf) < 0.5, (
                f"{pose_name}: {a}-{b} MuJoCo {d_mj:.2f}mm vs URDF {d_urdf:.2f}mm"
            )


def test_open_pinch_are_semantically_right(hand: dict) -> None:
    def span(pose, a, b):
        p = tip_positions(hand, pose)
        return float(np.linalg.norm(p[a] - p[b]))

    assert span(hand["presets"]["open"], "thumb", "index") > 150, "全伸时拇指应张开"
    assert span(hand["presets"]["pinch"], "thumb", "index") < 45, "对捏应靠近"
    assert span(hand["presets"]["index_thumb_pinch"], "thumb", "index") < 5, "食指捏应几乎接触"
