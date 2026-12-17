#!/usr/bin/env python3
"""把 OmniHand（右/左）按 MuJoCo 模型位姿拼成**单个 STL**，供 CAD 避让/参考。

用法：
    python3 scripts/export_hand_stl.py                 # 右手，默认零位，输出到 print/
    python3 scripts/export_hand_stl.py --side left
    python3 scripts/export_hand_stl.py --side right --out /tmp/right.stl --unit m
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

import mujoco
import numpy as np
import trimesh

REPO = Path(__file__).resolve().parents[1]
MJCF = REPO / "assets" / "omnihand_description" / "mjcf"


def resolve_xml(side: str) -> Path:
    """官方 left 模型用 <include> 引用了自带 <mujoco> 根的 asset 文件，
    MuJoCo 不接受嵌套根节点 —— 这里把它展开成临时完整 XML。"""
    src = MJCF / f"omnihand_{side}.xml"
    # 先去掉注释，避免把 <!-- <include .../> --> 当成真的引用
    text = re.sub(r"<!--.*?-->", "", src.read_text(encoding="utf-8"), flags=re.S)
    m = re.search(r'<include file="([^"]+)"\s*/>', text)
    asset_path = MJCF / (m.group(1) if m else "omnihand_asset.xml")
    asset = asset_path.read_text(encoding="utf-8")
    asset = re.sub(r"^\s*<mujoco[^>]*>\s*", "", asset)
    asset = re.sub(r"</mujoco>\s*$", "", asset)
    if m:
        merged = text.replace(m.group(0), asset)
    else:
        # 官方 right 模型的 include 被注释掉了，直接在根节点后补齐资产/默认类
        merged = re.sub(r"(<mujoco[^>]*>)", lambda mm: mm.group(1) + "\n" + asset, text, count=1)
    # 临时文件写到系统临时目录（assets/ 只读，不落文件）；meshdir 改成绝对路径
    import tempfile

    merged = merged.replace('meshdir="../meshes/"', f'meshdir="{MJCF.parent / "meshes"}/"')
    merged = merged.replace('meshdir="../meshes"', f'meshdir="{MJCF.parent / "meshes"}"')
    tmp = Path(tempfile.mkdtemp(prefix="omnihand_stl_")) / f"omnihand_{side}.xml"
    tmp.write_text(merged, encoding="utf-8")
    return tmp


def build(side: str) -> trimesh.Trimesh:
    xml = resolve_xml(side)
    model = mujoco.MjModel.from_xml_path(str(xml))
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)

    verts: list[np.ndarray] = []
    faces: list[np.ndarray] = []
    offset = 0
    for g in range(model.ngeom):
        if model.geom_type[g] != mujoco.mjtGeom.mjGEOM_MESH:
            continue
        mid = int(model.geom_dataid[g])
        va, vn = int(model.mesh_vertadr[mid]), int(model.mesh_vertnum[mid])
        fa, fn = int(model.mesh_faceadr[mid]), int(model.mesh_facenum[mid])
        v = model.mesh_vert[va : va + vn].reshape(-1, 3).astype(np.float64)
        f = model.mesh_face[fa : fa + fn].reshape(-1, 3)
        rot = data.geom_xmat[g].reshape(3, 3)
        v = v @ rot.T + data.geom_xpos[g]
        verts.append(v)
        faces.append(f + offset)
        offset += len(v)
    return trimesh.Trimesh(np.vstack(verts), np.vstack(faces), process=False)


def main() -> int:
    ap = argparse.ArgumentParser(description="导出整手合并 STL")
    ap.add_argument("--side", choices=["right", "left"], default="right")
    ap.add_argument("--out", default="")
    ap.add_argument("--unit", choices=["mm", "m"], default="mm", help="STL 无单位；mm 更适合 CAD")
    args = ap.parse_args()

    mesh = build(args.side)
    if args.unit == "mm":
        mesh.apply_scale(1000.0)
    out = Path(args.out) if args.out else REPO / "print" / f"omnihand_{args.side}_assembled.stl"
    out.parent.mkdir(parents=True, exist_ok=True)
    mesh.export(out)

    ext = mesh.extents
    print(f"✅ {out}")
    print(f"   三角形 {len(mesh.faces):,}  顶点 {len(mesh.vertices):,}")
    print(f"   包围盒 {ext[0]:.1f} × {ext[1]:.1f} × {ext[2]:.1f} ({args.unit})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
