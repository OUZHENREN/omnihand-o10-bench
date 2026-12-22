#!/usr/bin/env python3
"""O10 可调角度底座（3 挡：0°/竖直、30°、45°）。

结构：
  - 固定底座 180×140×12 + 两侧立夹板（y=±35，厚 10），铰轴孔 Ø8 在 (x=0,z=84)；
  - 两侧夹板沿 R≈40 的圆弧开 3 个定位孔（对应平台 0/30/45°），插 Ø6 销定位；
  - 可转平台（120×100×16）顶面保留手接口：Φ32.0×2.2 沉台 + Φ27 走线孔 + 4×M6(PCD50)；
  - 平台后下方带铰耳与定位耳，绕 Y 轴在铰轴上转，插销锁 3 个角度。

用法：
    python3 cad/make_tilt_stand.py            # 生成 0/30/45 三个 STEP/STL + 预览
    python3 cad/make_tilt_stand.py --render
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path

import cadquery as cq

OUT = Path(__file__).resolve().parent

BASE_W, BASE_D, BASE_T = 180.0, 140.0, 12.0
CHEEK_T = 10.0
CHEEK_Y = 45.0          # 夹板中心 y
PIVOT_Z = 100.0         # 铰轴高度
PIVOT_R = 8.0 / 2       # 铰轴孔半径
LOCK_R = 6.0 / 2        # 定位销孔半径
PLAT_W, PLAT_D, PLAT_T = 90.0, 76.0, 16.0
ARC_R = math.hypot(40.0, 8.0)  # 定位耳相对铰轴的距离


def build_fixed() -> cq.Workplane:
    base = cq.Workplane("XY").box(BASE_W, BASE_D, BASE_T, centered=(True, True, False))
    base = base.edges("|Z").fillet(12)
    cheeks = None
    for sy in (-1, 1):
        ch = (
            cq.Workplane("XY")
            .box(80, CHEEK_T, 128, centered=(True, True, False))
            .translate((-20, sy * CHEEK_Y, BASE_T))
        )
        cheeks = ch if cheeks is None else cheeks.union(ch)
    fixed = base.union(cheeks)
    # 铰轴孔
    fixed = fixed.cut(
        cq.Workplane("XZ").workplane(offset=-60)
        .center(0, PIVOT_Z)
        .circle(PIVOT_R)
        .extrude(120)
    )
    # 3 个定位孔（对应平台 0/30/45°）
    for ang in (0.0, 30.0, 45.0):
        p = lock_hole_world(ang)
        fixed = fixed.cut(
            cq.Workplane("XZ").workplane(offset=-60).center(p[0], p[1]).circle(LOCK_R).extrude(120)
        )
    return fixed


def lock_hole_world(angle_deg: float) -> tuple[float, float]:
    """定位耳上的销孔（相对铰轴 (-40, +8)）绕 Y 转 θ 后的世界 (x,z)。"""
    th = math.radians(angle_deg)
    dx, dz = -40.0, 8.0
    x = dx * math.cos(th) + dz * math.sin(th)
    z = PIVOT_Z + (-dx * math.sin(th) + dz * math.cos(th))
    return (x, z)


def build_moving() -> cq.Workplane:
    """局部坐标：铰轴在原点。平台在前上方，接口在顶面。"""
    plat = cq.Workplane("XY").box(PLAT_W, PLAT_D, PLAT_T, centered=(False, True, False))  # x0..W, z0..T
    plat = plat.translate((10, 0, 0))  # x 10..130，铰轴在 x=0 前沿
    # 铰耳（包住原点）
    hinge = cq.Workplane("XY").box(30, PLAT_D, 40, centered=(True, True, False)).translate((5, 0, -24))
    # 定位耳（伸到后方 -40，抬到 +8）
    locktab = cq.Workplane("XY").box(46, 56, 30, centered=(True, True, False)).translate((-30, 0, 0))
    mv = plat.union(hinge).union(locktab)
    # 铰轴孔（沿 Y）
    mv = mv.cut(cq.Workplane("XZ").workplane(offset=-60).center(0, 0).circle(PIVOT_R).extrude(120))
    # 定位销孔（局部 -40,+8，沿 Y）
    mv = mv.cut(cq.Workplane("XZ").workplane(offset=-60).center(-40, 8).circle(LOCK_R).extrude(120))

    cx, cz = 55.0, PLAT_T  # 接口中心在顶面
    # Φ32.0×2.2 沉台
    mv = mv.cut(cq.Workplane("XY").workplane(offset=cz - 2.2).center(cx, 0).circle(16.0).extrude(2.3))
    # Φ27 走线孔
    mv = mv.cut(cq.Workplane("XY").workplane(offset=-1).center(cx, 0).circle(13.5).extrude(cz + 2))
    # 4×M6 热熔螺母孔（PCD50，45° 起，Φ8 通）
    for k in range(4):
        a = math.radians(45 + 90 * k)
        mv = mv.cut(
            cq.Workplane("XY").workplane(offset=-1)
            .center(cx + 25 * math.cos(a), 25 * math.sin(a))
            .circle(4.0)
            .extrude(cz + 2)
        )
    return mv


def assemble(angle_deg: float):
    fixed = build_fixed()
    mv = build_moving().rotate((0, 0, 0), (0, 1, 0), angle_deg).translate((0, 0, PIVOT_Z))
    return fixed, mv


def main() -> int:
    parser = argparse.ArgumentParser(description="O10 可调角度底座（0/30/45°）")
    parser.add_argument("--render", action="store_true")
    args = parser.parse_args()

    for ang in (0.0, 30.0, 45.0):
        fixed, mv = assemble(ang)
        comp = cq.Compound.makeCompound([fixed.val(), mv.val()])
        tag = {0.0: "00", 30.0: "30", 45.0: "45"}[ang]
        step = OUT / f"O10_TiltStand_{tag}.step"
        stl = OUT / f"O10_TiltStand_{tag}.stl"
        cq.exporters.export(comp, str(step))
        cq.exporters.export(comp, str(stl), tolerance=0.05)
        print(f"✅ {step.name} / {stl.name}")

    # 也导出一个 0° 的主件名，方便直接引用
    fixed, mv = assemble(0.0)
    comp = cq.Compound.makeCompound([fixed.val(), mv.val()])
    cq.exporters.export(comp, str(OUT / "O10_TiltStand.step"))
    cq.exporters.export(comp, str(OUT / "O10_TiltStand.stl"), tolerance=0.05)

    if args.render:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import trimesh
        from mpl_toolkits.mplot3d.art3d import Poly3DCollection

        fig = plt.figure(figsize=(15, 5))
        for i, ang in enumerate((0.0, 30.0, 45.0), start=1):
            tag = {0.0: "00", 30.0: "30", 45.0: "45"}[ang]
            mesh = trimesh.load(str(OUT / f"O10_TiltStand_{tag}.stl"))
            ax = fig.add_subplot(1, 3, i, projection="3d")
            ax.add_collection3d(
                Poly3DCollection(mesh.vertices[mesh.faces], facecolor="#9ab", edgecolor="none", alpha=0.95)
            )
            lo, hi = mesh.bounds
            ax.set_xlim(lo[0], hi[0])
            ax.set_ylim(lo[1], hi[1])
            ax.set_zlim(0, max(hi[2], 1))
            ax.set_box_aspect((hi[0] - lo[0], hi[1] - lo[1], hi[2]))
            ax.view_init(elev=22, azim=-58)
            ax.set_title(f"{int(ang)}°")
        fig.tight_layout()
        png = OUT / "O10_TiltStand_preview.png"
        fig.savefig(png, dpi=140)
        print(f"✅ {png}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
