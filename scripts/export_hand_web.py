#!/usr/bin/env python3
"""把官方 URDF/MJCF 导成网页可用的 hand.json + 网格（O10 手势台 M1 用）。

用途：`webgui/` 里的 three.js 前端不解析 URDF/MJCF，只读这里生成的 JSON。
**渲染与仿真共用同一份官方模型**，避免"网页看到的手势和真机不一致"。

输入（只读，不动 assets/）：
  assets/omnihand_description/urdf/omnihand_right.urdf     关节层级、origin、axis、限位、网格
  assets/omnihand_description/mjcf/omnihand_right.xml      哪些关节是"主动"（10 个 position 执行器）
  demos/demo1_grasp/poses.py                               预设手势

输出：
  webgui/public/hand.json
  webgui/public/meshes/*.STL

用法：
    python3 scripts/export_hand_web.py
"""

from __future__ import annotations

import json
import shutil
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
URDF = ROOT / "assets/omnihand_description/urdf/omnihand_right.urdf"
MJCF = ROOT / "assets/omnihand_description/mjcf/omnihand_right.xml"
MESH_SRC = ROOT / "assets/omnihand_description/meshes"
OUT_DIR = ROOT / "webgui/public"
OUT_MESHES = OUT_DIR / "meshes"

# 手指 -> (中文名, 主题色, 关节显示名)
FINGERS = [
    ("thumb", "拇指", "#f59e0b", {
        "R_thumb_roll_joint": "旋转",
        "R_thumb_abad_joint": "侧摆",
        "R_thumb_mcp_joint": "根屈",
        "R_thumb_pip_joint": "中节",
        "R_thumb_dip_joint": "末节",
    }),
    ("index", "食指", "#3b82f6", {
        "R_index_abad_joint": "侧摆",
        "R_index_pip_joint": "根屈",
        "R_index_dip_joint": "末节",
    }),
    ("middle", "中指", "#22c55e", {
        "R_middle_abad_joint": "侧摆",
        "R_middle_pip_joint": "根屈",
        "R_middle_dip_joint": "末节",
    }),
    ("ring", "无名指", "#a855f7", {
        "R_ring_abad_joint": "侧摆",
        "R_ring_pip_joint": "根屈",
        "R_ring_dip_joint": "末节",
    }),
    ("pinky", "小指", "#ec4899", {
        "R_pinky_abad_joint": "侧摆",
        "R_pinky_pip_joint": "根屈",
        "R_pinky_dip_joint": "末节",
    }),
]

TIPS = {
    "thumb": "R_thumb_tip",
    "index": "R_index_tip",
    "middle": "R_middle_tip",
    "ring": "R_ring_tip",
    "pinky": "R_pinky_tip",
}


def f3(text: str | None, default: float = 0.0) -> list[float]:
    if not text:
        return [default, default, default]
    vals = [float(x) for x in text.replace(",", " ").split()]
    if len(vals) != 3:
        raise SystemExit(f"期望 3 个数，得到 {text!r}")
    return vals


def parse_urdf() -> tuple[dict, list]:
    tree = ET.parse(URDF)
    root = tree.getroot()

    links: dict[str, dict] = {}
    for link in root.findall("link"):
        name = link.get("name")
        vis = link.find("visual")
        mesh = xyz = rpy = scale = None
        if vis is not None:
            origin = vis.find("origin")
            if origin is not None:
                xyz = f3(origin.get("xyz"))
                rpy = f3(origin.get("rpy"))
            geom = vis.find("geometry")
            m = geom.find("mesh") if geom is not None else None
            if m is not None:
                mesh = Path(m.get("filename", "")).name
                scale = f3(m.get("scale"), 1.0)
        links[name] = {"mesh": mesh, "xyz": xyz, "rpy": rpy, "scale": scale}

    joints = []
    for j in root.findall("joint"):
        origin = j.find("origin")
        axis = j.find("axis")
        limit = j.find("limit")
        joints.append(
            {
                "name": j.get("name"),
                "type": j.get("type"),
                "parent": j.find("parent").get("link"),
                "child": j.find("child").get("link"),
                "xyz": f3(origin.get("xyz")) if origin is not None else [0.0, 0.0, 0.0],
                "rpy": f3(origin.get("rpy")) if origin is not None else [0.0, 0.0, 0.0],
                "axis": f3(axis.get("xyz")) if axis is not None else [0.0, 0.0, 1.0],
                "lower": float(limit.get("lower")) if limit is not None and limit.get("lower") else 0.0,
                "upper": float(limit.get("upper")) if limit is not None and limit.get("upper") else 0.0,
            }
        )
    return links, joints


def parse_active_joints() -> list[str]:
    """MJCF 里每个主动关节配一个 position 执行器，顺序就是控制顺序。"""
    tree = ET.parse(MJCF)
    out = []
    for act in tree.getroot().iter("position"):
        jn = act.get("joint")
        if jn:
            out.append(jn)
    if len(out) != 10:
        raise SystemExit(f"主动关节应为 10 个，实际 {len(out)}：{out}")
    return out


def parse_couplings() -> list[dict]:
    """MJCF 的 <equality><joint polycoef> 就是被动关节的随动关系：
    q_被动 = c0 + c1*q_主动 + c2*q_主动^2 + ...，网页端按它算被动角，手势才和真机一致。"""
    tree = ET.parse(MJCF)
    out = []
    for eq in tree.getroot().iter("joint"):
        j1, j2 = eq.get("joint1"), eq.get("joint2")
        coef = eq.get("polycoef")
        if not j1 or not j2 or not coef:
            continue
        out.append(
            {
                "passive": j1,
                "driver": j2,
                "poly": [float(x) for x in coef.split()],
            }
        )
    return out


def load_presets(active: list[str]) -> dict[str, dict[str, float]]:
    sys.path.insert(0, str(ROOT))
    from demos.demo1_grasp.poses import POSES

    presets = {}
    for name, values in POSES.items():
        if len(values) != len(active):
            raise SystemExit(f"姿态 {name} 有 {len(values)} 个值，但主动关节 {len(active)} 个")
        presets[name] = {j: round(float(v), 4) for j, v in zip(active, values, strict=True)}
    return presets


def main() -> int:
    links, joints = parse_urdf()
    active = parse_active_joints()
    active_set = set(active)

    known = {j["name"] for j in joints}
    missing = [a for a in active if a not in known]
    if missing:
        raise SystemExit(f"MJCF 里的主动关节在 URDF 中找不到：{missing}")

    fingers = []
    for key, cn, color, _labels in FINGERS:
        # 链式遍历要穿过 fixed 关节（例如中指 abad 是固定的），最后再把 fixed 剔掉
        jnames = [j["name"] for j in joints if j["child"].startswith(f"R_{key}_")]
        jnames.sort(key=lambda n: n)  # 仅作稳定排序，下面按链深度重排
        order = []
        cursor = "R_palm"
        while True:
            nxt = next((j for j in joints if j["parent"] == cursor and j["name"] in jnames), None)
            if nxt is None:
                break
            order.append(nxt["name"])
            cursor = nxt["child"]
        order = [n for n in order if next(j for j in joints if j["name"] == n)["type"] != "fixed"]
        fingers.append({"key": key, "name": cn, "color": color, "joints": order})

    for j in joints:
        j["active"] = j["name"] in active_set
        j["label"] = ""
        for _, _, _, labels in FINGERS:
            if j["name"] in labels:
                j["label"] = labels[j["name"]]

    # 复制用到的网格
    OUT_MESHES.mkdir(parents=True, exist_ok=True)
    used = sorted({lk["mesh"] for lk in links.values() if lk["mesh"]})
    for m in used:
        src = MESH_SRC / m
        if not src.exists():
            raise SystemExit(f"缺少网格：{src}")
        shutil.copy2(src, OUT_MESHES / m)

    data = {
        "robot": "omnihand_right",
        "couplings": parse_couplings(),
        "unit": "m",
        "root": "base_link",
        "active_joints": active,
        "fingers": fingers,
        "joints": joints,
        "links": links,
        "tips": TIPS,
        "presets": load_presets(active),
    }

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = OUT_DIR / "hand.json"
    out.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")

    print(f"✅ {out.relative_to(ROOT)}：{len(links)} links / {len(joints)} joints / {len(active)} 主动")
    print(f"✅ 网格 {len(used)} 个 -> {OUT_MESHES.relative_to(ROOT)}")
    for f in fingers:
        acts = [j for j in f["joints"] if j in active_set]
        print(f"   {f['name']}: {len(f['joints'])} 关节（主动 {len(acts)}）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
