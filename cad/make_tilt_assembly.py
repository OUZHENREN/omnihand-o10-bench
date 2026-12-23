#!/usr/bin/env python3
"""O10 可调角度底座 v4 —— 整体装配模型（底座 + 平台 + 铰轴销 + 定位销）。

输出：
  O10_TiltStand_Assembly_{00,30,45}.step/.stl   各挡整装模型（含销）
  O10_TiltStand_Assembly.step/.stl              30° 整装（主参考）
  O10_TiltStand_Assembly_preview.png            装配图（0/30/45 + 爆炸图）

装配体本身不合并成单一实体（各零件保留），可直接在 CAD 里查看/拆件。
"""

from __future__ import annotations

import sys
from pathlib import Path

import cadquery as cq

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_tilt_stand as ts  # noqa: E402

OUT = Path(__file__).resolve().parent


def pin_solids(th: float):
    px, pz = ts.PIVOT_X, ts.PIVOT_Z
    pivot_shaft = cq.Solid.makeCylinder(ts.PIVOT_R, 140, cq.Vector(px, -70, pz), cq.Vector(0, 1, 0))
    pivot_head = cq.Solid.makeCylinder(7.0, 8, cq.Vector(px, -70, pz), cq.Vector(0, 1, 0))
    lx, lz = ts.lock_world(th)
    lock_shaft = cq.Solid.makeCylinder(ts.LOCK_R, 122, cq.Vector(lx, -60, lz), cq.Vector(0, 1, 0))
    lock_head = cq.Solid.makeCylinder(6.0, 10, cq.Vector(lx, 50, lz), cq.Vector(0, 1, 0))
    return [pivot_shaft, pivot_head, lock_shaft, lock_head]


def assemble(th: float):
    fixed = ts.build_fixed()
    mv = ts.build_moving().rotate((0, 0, 0), (0, 1, 0), -th).translate((ts.PIVOT_X, 0, ts.PIVOT_Z))
    return fixed, mv, pin_solids(th)


def main() -> int:
    for th in (0.0, 30.0, 45.0):
        fixed, mv, pins = assemble(th)
        comp = cq.Compound.makeCompound([fixed.val(), mv.val(), *pins])
        tag = {0.0: "00", 30.0: "30", 45.0: "45"}[th]
        cq.exporters.export(comp, str(OUT / f"O10_TiltStand_Assembly_{tag}.step"))
        cq.exporters.export(comp, str(OUT / f"O10_TiltStand_Assembly_{tag}.stl"), tolerance=0.05)
        print(f"✅ Assembly_{tag}")
        if th == 30.0:
            cq.exporters.export(comp, str(OUT / "O10_TiltStand_Assembly.step"))
            cq.exporters.export(comp, str(OUT / "O10_TiltStand_Assembly.stl"), tolerance=0.05)

    # 装配图：0/30/45 + 30°爆炸图
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    import trimesh
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection

    def mesh_of(wp_or_shape, path):
        cq.exporters.export(wp_or_shape, path, tolerance=0.05)
        return trimesh.load(path)

    def add(ax, mesh, color, alpha=1.0):
        ax.add_collection3d(Poly3DCollection(mesh.vertices[mesh.faces], facecolor=color, edgecolor="none", alpha=alpha))

    fig = plt.figure(figsize=(16, 8))
    titles = ["back-tilt 0°", "back-tilt 30°", "back-tilt 45°", "exploded (30°)"]
    for i, th in enumerate((0.0, 30.0, 45.0), start=1):
        fixed, mv, pins = assemble(th)
        mf = mesh_of(fixed, "/tmp/_af.stl")
        mm = mesh_of(mv, "/tmp/_am.stl")
        mpv = mesh_of(cq.Compound.makeCompound(pins[:2]), "/tmp/_ap1.stl")
        mlk = mesh_of(cq.Compound.makeCompound(pins[2:]), "/tmp/_ap2.stl")
        ax = fig.add_subplot(2, 2, i, projection="3d")
        add(ax, mf, "#b9c2cf")
        add(ax, mm, "#e08a3c")
        add(ax, mpv, "#3c7ae0")
        add(ax, mlk, "#2aa06a")
        lo = np.minimum.reduce([mf.bounds[0], mm.bounds[0], mpv.bounds[0], mlk.bounds[0]])
        hi = np.maximum.reduce([mf.bounds[1], mm.bounds[1], mpv.bounds[1], mlk.bounds[1]])
        ax.set_xlim(lo[0], hi[0])
        ax.set_ylim(lo[1], hi[1])
        ax.set_zlim(0, max(hi[2], 1))
        ax.set_box_aspect((hi[0] - lo[0], hi[1] - lo[1], hi[2]))
        ax.view_init(elev=22, azim=28)
        ax.set_title(titles[i - 1])

    # 爆炸图（30°）：平台抬 +N，销向外拉
    fixed, mv, pins = assemble(30.0)
    mf = mesh_of(fixed, "/tmp/_ef.stl")
    mv_expl = ts.build_moving().rotate((0, 0, 0), (0, 1, 0), -30.0).translate((ts.PIVOT_X, 0, ts.PIVOT_Z + 55))
    me = mesh_of(mv_expl, "/tmp/_em.stl")
    ax = fig.add_subplot(2, 2, 4, projection="3d")
    add(ax, mf, "#b9c2cf")
    add(ax, me, "#e08a3c")
    lo = np.minimum(mf.bounds[0], me.bounds[0])
    hi = np.maximum(mf.bounds[1], me.bounds[1])
    ax.set_xlim(lo[0], hi[0])
    ax.set_ylim(lo[1], hi[1])
    ax.set_zlim(0, max(hi[2], 1))
    ax.set_box_aspect((hi[0] - lo[0], hi[1] - lo[1], hi[2]))
    ax.view_init(elev=24, azim=28)
    ax.set_title(titles[3])

    fig.tight_layout()
    png = OUT / "O10_TiltStand_Assembly_preview.png"
    fig.savefig(png, dpi=130)
    print(f"✅ {png}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
