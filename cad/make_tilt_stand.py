#!/usr/bin/env python3
"""O10 可调角度底座 v2（3 挡：0°/竖直、30°、45°），向后倾。

参照旧底座（O10_Stand_Base_v2）尺寸：
  - 底板 180×140×12 / R12；
  - 平台顶面按旧底座顶盘做成 Φ70×16，接口一致：Φ32.0×2.2 沉台 + Φ27 走线孔 + 4×Φ8(M6 热熔螺母，PCD50/45°)；
  - 原手法兰可直接装。

结构：固定底板 + 两侧夹板（铰轴 Ø8 在 z=100、沿弧 3 个 Ø6.6 孔对应 0/30/45°）+ 可转平台（向后倾 = 平台前沿抬升）。
锁定：Ø8 铰轴螺栓 + 旋钮螺栓（M6 旋钮穿过夹板与平台锁耳，插到某孔即某挡）。

用法：
    python3 cad/make_tilt_stand.py            # 0/30/45 三挡 STEP/STL + 旋钮
    python3 cad/make_tilt_stand.py --render
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path

import cadquery as cq

OUT = Path(__file__).resolve().parent

BASE_W, BASE_D, BASE_T = 180.0, 140.0, 12.0
BASE_R = 12.0
CHEEK_Y, CHEEK_T = 45.0, 10.0
CHEEK_H = 110.0
PIVOT_Z = 100.0          # 铰轴高度（保持原 z）
PIVOT_R = 4.0            # Ø8
LOCK_R = 3.3             # Ø6.6
PLATE_R, PLATE_T = 35.0, 16.0   # Φ70 × 16（同旧底座顶盘）
LOCK_LOCAL = (-50.0, 6.0)       # 平台锁耳销孔（相对铰轴，局部 x,z）
KNOB_R, KNOB_T = 14.0, 12.0


def lock_world(theta_deg: float) -> tuple[float, float]:
    """锁耳销孔在向后倾 theta 后的世界 (x,z)。平台绕 Y 轴转 -theta（前沿抬升）。"""
    a = -math.radians(theta_deg)
    lx, lz = LOCK_LOCAL
    x = lx * math.cos(a) + lz * math.sin(a)
    z = PIVOT_Z + (-lx * math.sin(a) + lz * math.cos(a))
    return (x, z)


def build_fixed() -> cq.Workplane:
    base = cq.Workplane("XY").box(BASE_W, BASE_D, BASE_T, centered=(True, True, False))
    base = base.edges("|Z").fillet(BASE_R)
    for sy in (-1, 1):
        ch = (
            cq.Workplane("XY")
            .box(80, CHEEK_T, CHEEK_H, centered=(True, True, False))
            .translate((-20, sy * CHEEK_Y, BASE_T))
        )
        base = base.union(ch)
    # 铰轴孔 Ø8（沿 Y）
    base = base.cut(cq.Workplane("XZ").workplane(offset=-70).center(0, PIVOT_Z).circle(PIVOT_R).extrude(140))
    # 3 挡定位孔 Ø6.6
    for th in (0.0, 30.0, 45.0):
        x, z = lock_world(th)
        base = base.cut(cq.Workplane("XZ").workplane(offset=-70).center(x, z).circle(LOCK_R).extrude(140))
    return base


def build_moving() -> cq.Workplane:
    """局部铰轴在原点；平台在前上方，向后倾时前沿抬升。"""
    plate = cq.Workplane("XY").workplane(offset=0).center(PLATE_R, 0).circle(PLATE_R).extrude(PLATE_T)
    # 铰耳（包住原点）
    hinge = cq.Workplane("XY").box(26, 2 * PLATE_R, 20, centered=(True, True, False)).translate((0, 0, -14))
    # 锁耳（伸到后方，销孔局部 (-35,+6)）
    lug = cq.Workplane("XY").box(60, 40, 16, centered=(True, True, False)).translate((-28, 0, 0))
    mv = plate.union(hinge).union(lug)
    # 铰轴孔
    mv = mv.cut(cq.Workplane("XZ").workplane(offset=-45).center(0, 0).circle(PIVOT_R).extrude(90))
    # 锁耳销孔（局部 -35,+6）
    mv = mv.cut(cq.Workplane("XZ").workplane(offset=-30).center(-50, 6).circle(LOCK_R).extrude(60))
    # 顶面接口（与旧底座一致）
    cx = PLATE_R
    mv = mv.cut(cq.Workplane("XY").workplane(offset=PLATE_T - 2.2).center(cx, 0).circle(16.0).extrude(2.3))
    mv = mv.cut(cq.Workplane("XY").workplane(offset=-1).center(cx, 0).circle(13.5).extrude(PLATE_T + 2))
    for k in range(4):
        a = math.radians(45 + 90 * k)
        mv = mv.cut(
            cq.Workplane("XY").workplane(offset=-1)
            .center(cx + 25 * math.cos(a), 25 * math.sin(a))
            .circle(4.0)
            .extrude(PLATE_T + 2)
        )
    return mv


def knob_parts(theta_deg: float):
    """旋钮螺栓：Ø6.6 杆 + Ø28 旋钮头，沿 Y 穿出外侧夹板。"""
    x, z = lock_world(theta_deg)
    shaft = cq.Solid.makeCylinder(3.3, 42, cq.Vector(x, 20, z), cq.Vector(0, 1, 0))
    knob = cq.Solid.makeCylinder(KNOB_R, KNOB_T, cq.Vector(x, 50, z), cq.Vector(0, 1, 0))
    return [shaft, knob]


def main() -> int:
    parser = argparse.ArgumentParser(description="O10 可调角度底座 v2（向后倾 0/30/45°）")
    parser.add_argument("--render", action="store_true")
    args = parser.parse_args()

    for th in (0.0, 30.0, 45.0):
        fixed = build_fixed()
        mv = build_moving().rotate((0, 0, 0), (0, 1, 0), -th).translate((0, 0, PIVOT_Z))
        solids = [fixed.val(), mv.val(), *knob_parts(th)]
        comp = cq.Compound.makeCompound(solids)
        tag = {0.0: "00", 30.0: "30", 45.0: "45"}[th]
        cq.exporters.export(comp, str(OUT / f"O10_TiltStand_{tag}.step"))
        cq.exporters.export(comp, str(OUT / f"O10_TiltStand_{tag}.stl"), tolerance=0.05)
        print(f"✅ O10_TiltStand_{tag}.step / .stl")
        if th == 0.0:
            cq.exporters.export(comp, str(OUT / "O10_TiltStand.step"))
            cq.exporters.export(comp, str(OUT / "O10_TiltStand.stl"), tolerance=0.05)

    if args.render:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import trimesh
        from mpl_toolkits.mplot3d.art3d import Poly3DCollection

        fig = plt.figure(figsize=(15, 5))
        for i, th in enumerate((0.0, 30.0, 45.0), start=1):
            tag = {0.0: "00", 30.0: "30", 45.0: "45"}[th]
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
            ax.view_init(elev=20, azim=-58)
            ax.set_title(f"back-tilt {int(th)}°")
        fig.tight_layout()
        png = OUT / "O10_TiltStand_preview.png"
        fig.savefig(png, dpi=140)
        print(f"✅ {png}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
