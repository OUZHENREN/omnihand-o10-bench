#!/usr/bin/env python3
"""O10 可调角度底座 v4（0/30/45° 后倾）——中间布置、无后墙、镂空、直接装手法兰。

对 v3 的问题修正：
- **取消后墙**，机构放底座**中间**（前端/后端都留空间给夹具）；
- 侧板只到 z=112（低于法兰面 z=116），**不挡手**；
- **镂空减重**：底板底部掏空 + 侧板开减重孔；
- 平台 Φ70×16 顶面直接装手法兰（Φ32.0×2.2 沉台 + Φ27 + 4×M6 自攻孔 Ø5.0）；
- 定位销/铰轴销全部可打印；你自备 M6 螺丝。

角度：0°（竖直）/30°/45° **向后倾**（平台前沿抬升）。铰轴 z=100 → 0° 平台面 z≈116（保持原高度）。
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path

import cadquery as cq

OUT = Path(__file__).resolve().parent

BASE_W, BASE_D, BASE_T, BASE_R = 190.0, 140.0, 12.0, 12.0
WALL_Y, WALL_T = 50.0, 8.0
WALL_X0, WALL_X1 = -45.0, 60.0
WALL_TOP = 112.0
PIVOT_X, PIVOT_Z = 0.0, 100.0
PIVOT_R, LOCK_R = 4.0, 3.3
PLATE_R, PLATE_T = 35.0, 16.0
ARM_Z = -45.0          # 锁臂销孔（局部 x=0,z=-45，位于铰轴下方）
THREAD_D = 5.0


def lock_world(theta_deg: float) -> tuple[float, float]:
    """后倾 theta（旋转 -theta）时，锁臂销孔的世界 (x,z)。"""
    a = math.radians(-theta_deg)
    lx, lz = 0.0, ARM_Z
    x = lx * math.cos(a) + lz * math.sin(a)
    z = -lx * math.sin(a) + lz * math.cos(a)
    return (PIVOT_X + x, PIVOT_Z + z)


def build_fixed() -> cq.Workplane:
    base = cq.Workplane("XY").box(BASE_W, BASE_D, BASE_T, centered=(True, True, False))
    base = base.edges("|Z").fillet(BASE_R)
    # 镂空：底板底部掏空前后两处（留边缘与中间肋）
    for xc, sz in ((-72.0, 38.0), (72.0, 38.0)):
        pocket = (
            cq.Workplane("XY").box(sz, BASE_D - 40, 9, centered=(True, True, False))
            .translate((xc, 0, -1))
        )
        base = base.cut(pocket)
    # 两侧板（只到 z=112，低于法兰面）
    for sy in (-1, 1):
        w = (
            cq.Workplane("XY")
            .box(WALL_X1 - WALL_X0, WALL_T, WALL_TOP - BASE_T, centered=(True, True, False))
            .translate(((WALL_X0 + WALL_X1) / 2, sy * WALL_Y, BASE_T))
        )
        base = base.union(w)
    # 侧板镂空孔（前半部，避开铰轴/销孔）
    for sy in (-1, 1):
        light = (
            cq.Workplane("XY").box(26, WALL_T + 2, 46, centered=(True, True, False))
            .translate((-26, sy * WALL_Y, 26))
        )
        base = base.cut(light)
    # 铰轴孔 Ø8.4
    base = base.cut(
        cq.Workplane("XZ").workplane(offset=-70).center(PIVOT_X, PIVOT_Z).circle(PIVOT_R + 0.2).extrude(140)
    )
    # 3 挡定位孔 Ø6.6（穿两侧板）
    for th in (0.0, 30.0, 45.0):
        x, z = lock_world(th)
        base = base.cut(cq.Workplane("XZ").workplane(offset=-70).center(x, z).circle(LOCK_R).extrude(140))
    return base


def build_moving() -> cq.Workplane:
    plate = cq.Workplane("XY").workplane(offset=0).circle(PLATE_R).extrude(PLATE_T)
    for sy in (-1, 1):
        boss = (
            cq.Workplane("XY").box(24, 18, 20, centered=(True, True, False)).translate((0, sy * 39, -2))
        )
        plate = plate.union(boss)
    # 向下的锁臂（销孔在铰轴下方，使侧板可做矮、不挡手）
    arm = cq.Workplane("XY").workplane(offset=0).rect(44, 22).workplane(offset=-55).rect(18, 12).loft()
    mv = plate.union(arm)
    mv = mv.cut(cq.Workplane("XZ").workplane(offset=-50).center(0, 0).circle(PIVOT_R).extrude(100))
    mv = mv.cut(cq.Workplane("XZ").workplane(offset=-20).center(0, ARM_Z).circle(LOCK_R).extrude(40))
    # 顶面接口
    mv = mv.cut(cq.Workplane("XY").workplane(offset=PLATE_T - 2.2).circle(16.0).extrude(2.3))
    mv = mv.cut(cq.Workplane("XY").workplane(offset=-1).circle(13.5).extrude(PLATE_T + 2))
    for k in range(4):
        a = math.radians(45 + 90 * k)
        mv = mv.cut(
            cq.Workplane("XY").workplane(offset=-1)
            .center(25 * math.cos(a), 25 * math.sin(a))
            .circle(THREAD_D / 2)
            .extrude(PLATE_T + 2)
        )
    return mv


def export_pins() -> None:
    px, pz = PIVOT_X, PIVOT_Z
    shaft = cq.Solid.makeCylinder(PIVOT_R, 140, cq.Vector(px, -70, pz), cq.Vector(0, 1, 0))
    head = cq.Solid.makeCylinder(7.0, 8, cq.Vector(px, -70, pz), cq.Vector(0, 1, 0))
    pivot = cq.Compound.makeCompound([shaft, head])
    cq.exporters.export(pivot, str(OUT / "O10_TiltPin_Pivot.stl"), tolerance=0.05)
    cq.exporters.export(pivot, str(OUT / "O10_TiltPin_Pivot.step"))
    lx, lz = lock_world(0.0)
    s = cq.Solid.makeCylinder(LOCK_R, 122, cq.Vector(lx, -60, lz), cq.Vector(0, 1, 0))
    h = cq.Solid.makeCylinder(6.0, 10, cq.Vector(lx, 50, lz), cq.Vector(0, 1, 0))
    lock = cq.Compound.makeCompound([s, h])
    cq.exporters.export(lock, str(OUT / "O10_TiltPin_Lock.stl"), tolerance=0.05)
    cq.exporters.export(lock, str(OUT / "O10_TiltPin_Lock.step"))


def main() -> int:
    parser = argparse.ArgumentParser(description="O10 可调角度底座 v4（中间、无后墙、镂空）")
    parser.add_argument("--render", action="store_true")
    args = parser.parse_args()

    for th in (0.0, 30.0, 45.0):
        fixed = build_fixed()
        mv = build_moving().rotate((0, 0, 0), (0, 1, 0), -th).translate((PIVOT_X, 0, PIVOT_Z))
        comp = cq.Compound.makeCompound([fixed.val(), mv.val()])
        tag = {0.0: "00", 30.0: "30", 45.0: "45"}[th]
        cq.exporters.export(comp, str(OUT / f"O10_TiltStand_{tag}.step"))
        cq.exporters.export(comp, str(OUT / f"O10_TiltStand_{tag}.stl"), tolerance=0.05)
        print(f"✅ O10_TiltStand_{tag}")
        if th == 0.0:
            cq.exporters.export(comp, str(OUT / "O10_TiltStand.step"))
            cq.exporters.export(comp, str(OUT / "O10_TiltStand.stl"), tolerance=0.05)
    export_pins()
    print("✅ pins")
    # 分件导出（实际打印用：固定底座一件 + 平台一件 + 销）
    fx = build_fixed()
    mv = build_moving()
    cq.exporters.export(fx, str(OUT / "O10_TiltStand_Fixed.step"))
    cq.exporters.export(fx, str(OUT / "O10_TiltStand_Fixed.stl"), tolerance=0.05)
    cq.exporters.export(mv, str(OUT / "O10_TiltStand_Platform.step"))
    cq.exporters.export(mv, str(OUT / "O10_TiltStand_Platform.stl"), tolerance=0.05)
    print("✅ split parts: Fixed / Platform")

    if args.render:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import numpy as np
        import trimesh
        from mpl_toolkits.mplot3d.art3d import Poly3DCollection

        fig = plt.figure(figsize=(15, 5))
        for i, th in enumerate((0.0, 30.0, 45.0), start=1):
            fixed = build_fixed()
            mv = build_moving().rotate((0, 0, 0), (0, 1, 0), -th).translate((PIVOT_X, 0, PIVOT_Z))
            cq.exporters.export(fixed, "/tmp/_f.stl", tolerance=0.05)
            cq.exporters.export(mv, "/tmp/_m.stl", tolerance=0.05)
            mf, mm = trimesh.load("/tmp/_f.stl"), trimesh.load("/tmp/_m.stl")
            ax = fig.add_subplot(1, 3, i, projection="3d")
            ax.add_collection3d(Poly3DCollection(mf.vertices[mf.faces], facecolor="#b9c2cf", edgecolor="none", alpha=0.35))
            ax.add_collection3d(Poly3DCollection(mm.vertices[mm.faces], facecolor="#e08a3c", edgecolor="none", alpha=1.0))
            lo = np.minimum(mf.bounds[0], mm.bounds[0])
            hi = np.maximum(mf.bounds[1], mm.bounds[1])
            ax.set_xlim(lo[0], hi[0])
            ax.set_ylim(lo[1], hi[1])
            ax.set_zlim(0, max(hi[2], 1))
            ax.set_box_aspect((hi[0] - lo[0], hi[1] - lo[1], hi[2]))
            ax.view_init(elev=24, azim=25)
            ax.set_title(f"back-tilt {int(th)}°  (gray=fixed, orange=platform)")
        fig.tight_layout()
        png = OUT / "O10_TiltStand_preview.png"
        fig.savefig(png, dpi=140)
        print(f"✅ {png}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
