#!/usr/bin/env python3
"""Demo 1 抓取姿态仿真筛选（MuJoCo，纯离线，不接真机）。

思路（对齐 sim/tune_pinch.py 的 kinematic 风格，只查几何/接触，不做动力学）：
  1. 加载官方右手 MJCF（scene.xml）；
  2. 摆一个物体刚体（盒/圆柱，自由关节）；
  3. 以 poses.py 的姿态为基准，扫描「闭合缩放 scale」与「物体相对指端的三维偏移」；
  4. `mj_forward` 后查「手-物体」接触：按手指分组统计接触数、最大穿透深度；
  5. 粗扫 + 局部细化，输出每类物体的可行候选（scale/偏移/各手指接触/穿透）。

只用于挑姿态与几何可行性。电流/温度/夹持力在 MuJoCo 里没有模型，仍需真机标定。

用法::

    python3 sim/demo1_grasp_screen.py --quick
    python3 sim/demo1_grasp_screen.py
    python3 sim/demo1_grasp_screen.py --object 酸奶瓶 --json /tmp/out.json
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

import numpy as np  # noqa: E402

try:
    import mujoco  # noqa: E402
except Exception:  # noqa: BLE001
    mujoco = None

from demos.demo1_grasp.poses import get_pose  # noqa: E402

SCENE = REPO_ROOT / "assets" / "omnihand_description" / "mjcf" / "scene.xml"
FINGERS = ("thumb", "index", "middle", "ring", "pinky")

ACTIVE = [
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
TIP_BODY = {
    "thumb": "R_thumb_tip",
    "index": "R_index_tip",
    "middle": "R_middle_tip",
    "ring": "R_ring_tip",
    "pinky": "R_pinky_tip",
}

# 物体几何（近似，单位 m）：kind / size / 推荐抓法
OBJECTS: dict[str, dict] = {
    "海绵块": {"kind": "box", "size": (0.015, 0.015, 0.015), "grasp": "power"},
    "纸杯": {"kind": "cylinder", "size": (0.030, 0.045), "grasp": "pinch", "quat": (0.70710678, 0.70710678, 0.0, 0.0)},
    "矿泉水瓶": {"kind": "cylinder", "size": (0.025, 0.100), "grasp": "power", "quat": (0.70710678, 0.70710678, 0.0, 0.0)},
    "积木": {"kind": "box", "size": (0.015, 0.015, 0.015), "grasp": "pinch"},
    "酸奶瓶": {"kind": "cylinder", "size": (0.025, 0.060), "grasp": "pinch", "quat": (0.70710678, 0.70710678, 0.0, 0.0)},
    "球": {"kind": "sphere", "size": (0.025,), "grasp": "power"},
}
GRASP_SPEC = {
    "pinch": {"pose": "index_thumb_pinch", "need": ("thumb", "index"), "allow": ("thumb", "index")},
    "power": {
        "pose": "power",
        "need": ("thumb", "index", "middle"),
        "allow": ("thumb", "index", "middle", "ring", "pinky", "palm"),
    },
}


def thumb_pip(m: float) -> float:
    return 1.33 * m


def thumb_dip(m: float) -> float:
    return 1.846 * m - 0.853 * m * m + 0.280 * m**3


def finger_dip(p: float) -> float:
    return 2.192 * p - 1.425 * p * p + 0.747 * p**3 - 0.167 * p**4


def _jnt(model, name: str) -> int:
    return model.jnt_qposadr[mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, name)]


def build_model(obj: dict):
    spec = mujoco.MjSpec.from_file(str(SCENE))
    body = spec.worldbody.add_body(name="obj", pos=[0.5, 0.5, 0.5])
    body.add_freejoint(name="obj_free")
    gtype = {
        "box": mujoco.mjtGeom.mjGEOM_BOX,
        "cylinder": mujoco.mjtGeom.mjGEOM_CYLINDER,
        "sphere": mujoco.mjtGeom.mjGEOM_SPHERE,
    }[obj["kind"]]
    body.add_geom(name="obj", type=gtype, size=list(obj["size"]), rgba=[1.0, 0.2, 0.2, 1.0])
    return spec.compile()


def set_hand_pose(model, data, pose10: list[float], scale: float) -> None:
    """按 scale 线性缩放姿态（0=全伸 1=目标）写入 qpos，并联动被动关节。"""
    q = data.qpos.copy()
    p = {name: float(v) * scale for name, v in zip(ACTIVE, pose10, strict=True)}
    q[_jnt(model, "R_thumb_roll_joint")] = p["R_thumb_roll_joint"]
    q[_jnt(model, "R_thumb_abad_joint")] = p["R_thumb_abad_joint"]
    q[_jnt(model, "R_thumb_mcp_joint")] = p["R_thumb_mcp_joint"]
    q[_jnt(model, "R_thumb_pip_joint")] = thumb_pip(p["R_thumb_mcp_joint"])
    q[_jnt(model, "R_thumb_dip_joint")] = thumb_dip(p["R_thumb_mcp_joint"])
    for fing in ("index", "middle", "ring", "pinky"):
        pip = p[f"R_{fing}_pip_joint"]
        q[_jnt(model, f"R_{fing}_pip_joint")] = pip
        q[_jnt(model, f"R_{fing}_dip_joint")] = finger_dip(pip)
    q[_jnt(model, "R_index_abad_joint")] = p["R_index_abad_joint"]
    q[_jnt(model, "R_ring_abad_joint")] = p["R_ring_abad_joint"]
    q[_jnt(model, "R_pinky_abad_joint")] = p["R_pinky_abad_joint"]
    data.qpos[:] = q


def set_object_pos(model, data, pos, quat=(1.0, 0.0, 0.0, 0.0)) -> None:
    a = _jnt(model, "obj_free")
    data.qpos[a : a + 3] = pos
    data.qpos[a + 3 : a + 7] = quat


def tip_positions(model, data) -> dict[str, np.ndarray]:
    out = {}
    for key, body in TIP_BODY.items():
        bid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, body)
        out[key] = np.array(data.xpos[bid], dtype=float)
    return out


def classify_body(bname: str) -> str | None:
    if "R_palm" in bname:
        return "palm"
    for f in FINGERS:
        if f"R_{f}_" in bname or bname == f"R_{f}_tip":
            return f
    return None


def contact_metrics(model, data, obj_gid: int, allow: tuple[str, ...]) -> dict:
    counts = {**{f: 0 for f in FINGERS}, "palm": 0}
    other = 0
    pen = 0.0
    min_dist = math.inf
    for g1, g2, dist in zip(data.contact.geom1, data.contact.geom2, data.contact.dist, strict=True):
        if g1 != obj_gid and g2 != obj_gid:
            continue
        hg = g2 if g1 == obj_gid else g1
        bname = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_BODY, int(model.geom_bodyid[hg])) or ""
        group = classify_body(bname)
        d = float(dist)
        min_dist = min(min_dist, d)
        if d < 0:
            pen = max(pen, -d)
        if group is None or group not in allow:
            other += 1
        else:
            counts[group] += 1
    return {
        "counts": counts,
        "other": other,
        "penetration_mm": round(pen * 1000, 2),
        "min_dist_mm": round((0.0 if min_dist is math.inf else min_dist) * 1000, 2),
    }


def score(metrics: dict, need: tuple[str, ...]) -> tuple[bool, float]:
    c = metrics["counts"]
    covered = all(c[f] >= 1 for f in need)
    ok = covered and metrics["other"] == 0 and 0.2 <= metrics["penetration_mm"] <= 8.0
    s = sum(0.0 if c[f] >= 1 else 10.0 for f in need)
    s += metrics["other"] * 30.0
    s += max(0.0, metrics["penetration_mm"] - 1.0)
    s -= 0.1 * sum(c.values())
    return ok, round(s, 3)


def basis(axis: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    u = np.cross(axis, [0.0, 1.0, 0.0])
    if np.linalg.norm(u) < 1e-6:
        u = np.cross(axis, [0.0, 0.0, 1.0])
    u /= np.linalg.norm(u)
    v = np.cross(axis, u)
    v /= np.linalg.norm(v)
    return u, v


def anchor_axis(model, data, grasp: str, base_pose: list[float], scale: float, obj: dict | None = None):
    set_hand_pose(model, data, base_pose, scale)
    set_object_pos(model, data, [0.5, 0.5, 0.5])
    mujoco.mj_forward(model, data)
    tips = tip_positions(model, data)
    if grasp == "pinch":
        a, b = tips["thumb"], tips["index"]
        axis = b - a
        return (a + b) / 2.0, axis / (np.linalg.norm(axis) or 1.0)
    # 包握：以五指指尖质心为锚点（再靠 3D 偏移微调），轴取"掌心->指尖"方向。
    pts = np.array(list(tips.values()))
    palm = np.array(data.xpos[mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "R_palm")], dtype=float)
    fwd = pts.mean(axis=0) - palm
    fwd = fwd / (np.linalg.norm(fwd) or 1.0)
    return pts.mean(axis=0), fwd


def evaluate(model, data, obj_gid, base_pose, grasp, scale, center, need, allow, quat=(1.0, 0.0, 0.0, 0.0)) -> dict:
    set_hand_pose(model, data, base_pose, scale)
    set_object_pos(model, data, center, quat)
    mujoco.mj_forward(model, data)
    m = contact_metrics(model, data, obj_gid, allow)
    ok, s = score(m, need)
    return {"scale": round(scale, 3), **m, "ok": ok, "score": s, "center": [round(float(x), 4) for x in center]}


def screen_object(name: str, obj: dict, quick: bool = False) -> dict:
    g = GRASP_SPEC[obj["grasp"]]
    base = get_pose(g["pose"])
    model = build_model(obj)
    data = mujoco.MjData(model)
    obj_gid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, "obj")

    scales = [0.2, 0.35, 0.5, 0.65, 0.8, 1.0] if quick else list(np.linspace(0.15, 1.05, 13))
    t_offs = np.linspace(-0.02, 0.02, 5) if quick else np.linspace(-0.03, 0.03, 9)

    best = None
    for scale in scales:
        anchor, axis = anchor_axis(model, data, obj["grasp"], base, scale, obj)
        for t in t_offs:
            cand = evaluate(model, data, obj_gid, base, obj["grasp"], scale, anchor + t * axis, g["need"], g["allow"], obj.get("quat", (1.0, 0.0, 0.0, 0.0)))
            cand["offset_mm"] = round(float(t) * 1000, 1)
            if best is None or (cand["ok"], -cand["score"]) > (best["ok"], -best["score"]):
                best = cand

    # 局部细化：best 的 scale 附近 + 三维偏移（沿轴 + 两个垂直方向）
    if best is not None:
        axis = np.array([0.0, 0.0, 1.0])
        for scale in np.linspace(max(0.05, best["scale"] - 0.2), min(1.05, best["scale"] + 0.2), 5):
            anchor, axis = anchor_axis(model, data, obj["grasp"], base, scale, obj)
            u, v = basis(axis)
            for dt in np.linspace(-0.03, 0.03, 7):
                for du in np.linspace(-0.02, 0.02, 5):
                    for dv in np.linspace(-0.02, 0.02, 5):
                        center = anchor + dt * axis + du * u + dv * v
                        cand = evaluate(model, data, obj_gid, base, obj["grasp"], scale, center, g["need"], g["allow"], obj.get("quat", (1.0, 0.0, 0.0, 0.0)))
                        cand["offset_mm"] = round(float(dt) * 1000, 1)
                        if (cand["ok"], -cand["score"]) > (best["ok"], -best["score"]):
                            best = cand

    assert best is not None
    return {
        "object": name,
        "kind": obj["kind"],
        "size_mm": [round(v * 1000, 1) for v in obj["size"]],
        "grasp": obj["grasp"],
        "base_pose": g["pose"],
        **best,
    }


def main() -> int:
    if mujoco is None:
        print("❌ 需要 mujoco：pip install mujoco（或 pip install -e '.[sim]'）", file=sys.stderr)
        return 1
    parser = argparse.ArgumentParser(description="Demo 1 抓取姿态仿真筛选")
    parser.add_argument("--object", default=None, help="只筛某个物体（默认全部）")
    parser.add_argument("--quick", action="store_true", help="快速模式（粗网格）")
    parser.add_argument("--json", default=None, help="结果写入 JSON")
    args = parser.parse_args()

    names = [args.object] if args.object else list(OBJECTS)
    unknown = [n for n in names if n not in OBJECTS]
    if unknown:
        print(f"❌ 未知物体 {unknown}，可选：{list(OBJECTS)}", file=sys.stderr)
        return 2

    results = [screen_object(n, OBJECTS[n], quick=args.quick) for n in names]

    print("\n物体        抓法  基准姿态            scale 轴偏移mm  拇/食/中/无/小/掌   越界 穿透mm 可行")
    print("-" * 100)
    for r in results:
        c = r["counts"]
        contacts = "/".join(str(c[f]) for f in (*FINGERS, "palm"))
        print(
            f"{r['object']:<10} {r['grasp']:<5} {r['base_pose']:<18} {r['scale']:<5} "
            f"{r['offset_mm']:>7}  {contacts:<18} {r['other']:>4} {r['penetration_mm']:>6} "
            f"{'✅' if r['ok'] else '❌'}"
        )

    if args.json:
        Path(args.json).write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\n[json] {args.json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
