#!/usr/bin/env python3
"""O10 可调角度底座 v3（3 挡：0°/30°/45°，向后倾）——全 3D 打印 + 只用螺丝。

按要求改：
1) 倾斜机构整体放在**底座后端**，前端（x 正方向）留空给 G 型夹固定；
2) 平台接口不用 M6 热熔螺母：4 个孔改成 **M6 自攻底孔 Ø5.0**（手上有 M6 螺丝直接拧进塑料），
   平台加厚到 16mm 保证螺纹深度；
3) 强度：后端做**箱型框架**（两侧 14mm 壁 + 后墙 + 底板），不是单柱；
4) 销、旋钮全部**可打印**：Ø8 铰轴销（带头+卡帽）、Ø6 定位销（带头）。只用打印件 + 你的螺丝装法兰。

用法：
    python3 cad/make_tilt_stand.py --render
文件：O10_TiltStand_{00,30,45}.step/.stl、O10_TiltPin_Pivot.stl、O10_TiltPin_Lock.stl、预览图。
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path

import cadquery as cq

OUT = Path(__file__).resolve().parent

# 底座
BASE_W, BASE_D, BASE_T, BASE_R = 190.0, 140.0, 12.0, 14.0
# 后端箱型墙
WALL_Y, WALL_T = 50.0, 14.0       # 侧壁中心 y、厚度
WALL_X0, WALL_X1 = -95.0, -15.0   # 侧壁 x 范围
WALL_TOP = 132.0
BACK_X0, BACK_X1 = -95.0, -82.0
# 铰轴
PIVOT_X, PIVOT_Z = -45.0, 110.0
PIVOT_R = 4.0        # Ø8
LOCK_R = 3.3         # Ø6.6
# 平台（Φ70×16，接口同旧底座）
PLATE_R, PLATE_T = 35.0, 16.0
LOCK_LOCAL = (-38.0, 8.0)  # 平台锁耳销孔（相对铰轴，局部 x,z）
THREAD_D = 5.0             # M6 自攻底孔


def ry(deg: float, lx: float, lz: float) -> tuple[float, float]:
    a = math.radians(deg)
    return (lx * math.cos(a) + lz * math.sin(a), -lx * math.sin(a) + lz * math.cos(a))


def lock_world(theta_deg: float) -> tuple[float, float]:
    """锁耳销孔在向后倾 theta（旋转 -theta）后的世界 (x,z)。"""
    dx, dz = ry(-theta_deg, *LOCK_LOCAL)
    return (PIVOT_X + dx, PIVOT_Z + dz)


def build_fixed() -> cq.Workplane:
    base = cq.Workplane("XY").box(BASE_W, BASE_D, BASE_T, centered=(True, True, False))
    base = base.edges("|Z").fillet(BASE_R)
    # 两侧壁
    for sy in (-1, 1):
        w = (
            cq.Workplane("XY")
            .box(WALL_X1 - WALL_X0, WALL_T, WALL_TOP - BASE_T, centered=(True, True, False))
            .translate(((WALL_X0 + WALL_X1) / 2, sy * WALL_Y, BASE_T))
        )
        base = base.union(w)
    # 后墙
    back = (
        cq.Workplane("XY")
        .box(BACK_X1 - BACK_X0, 2 * WALL_Y + WALL_T, WALL_TOP - BASE_T, centered=(True, True, False))
        .translate(((BACK_X0 + BACK_X1) / 2, 0, BASE_T))
    )
    base = base.union(back)
    # 铰轴孔 Ø8.4（沿 Y）
    base = base.cut(
        cq.Workplane("XZ").workplane(offset=-70).center(PIVOT_X, PIVOT_Z).circle(PIVOT_R + 0.2).extrude(140)
    )
    # 3 挡定位孔 Ø6.6（沿 Y，穿两侧壁）
    for th in (0.0, 30.0, 45.0):
        x, z = lock_world(th)
        base = base.cut(cq.Workplane("XZ").workplane(offset=-70).center(x, z).circle(LOCK_R).extrude(140))
    return base


def build_moving() -> cq.Workplane:
    """局部铰轴在原点。"""
    plate = cq.Workplane("XY").workplane(offset=0).circle(PLATE_R).extrude(PLATE_T)
    # 两侧铰耳（伸到 y≈±45）
    for sy in (-1, 1):
        boss = (
            cq.Workplane("XY")
            .box(24, 12, 20, centered=(True, True, False))
            .translate((0, sy * 39, -2))
        )
        plate = plate.union(boss)
    # 后锁耳
    lug = cq.Workplane("XY").box(30, 12, 16, centered=(True, True, False)).translate((-32, 0, 0))
    mv = plate.union(lug)
    # 铰轴孔 Ø8（沿 Y）
    mv = mv.cut(cq.Workplane("XZ").workplane(offset=-50).center(0, 0).circle(PIVOT_R).extrude(100))
    # 锁孔 Ø6.6（沿 Y）
    mv = mv.cut(
        cq.Workplane("XZ").workplane(offset=-25).center(*LOCK_LOCAL).circle(LOCK_R).extrude(50)
    )
    # 顶面接口：Φ32.0×2.2 沉台 + Φ27 + 4×M6 自攻底孔 Ø5.0（PCD50/45°）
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


def pins(theta_deg: float):
    """可打印销：铰轴销（Ø8+头+卡帽）+ 定位销（Ø6+头）。"""
    px, pz = PIVOT_X, PIVOT_Z
    # 铰轴销：轴 Ø8 从 y=-72..72，头 Ø14（y=-72..-64）
    pivot_shaft = cq.Solid.makeCylinder(PIVOT_R, 144, cq.Vector(px, -72, pz), cq.Vector(0, 1, 0))
    pivot_head = cq.Solid.makeCylinder(7.0, 8, cq.Vector(px, -72, pz), cq.Vector(0, 1, 0))
    # 卡帽（另一端，Ø14×6，中间 Ø8 孔）
    cap = cq.Solid.makeCylinder(7.0, 6, cq.Vector(px, 66, pz), cq.Vector(0, 1, 0)).cut(
        cq.Solid.makeCylinder(PIVOT_R + 0.15, 8, cq.Vector(px, 64, pz), cq.Vector(0, 1, 0))
    )
    # 定位销：轴 Ø6 从 y=0..66，头 Ø12（56..66）
    lx, lz = lock_world(theta_deg)
    lock_shaft = cq.Solid.makeCylinder(LOCK_R, 66, cq.Vector(lx, 0, lz), cq.Vector(0, 1, 0))
    lock_head = cq.Solid.makeCylinder(6.0, 10, cq.Vector(lx, 56, lz), cq.Vector(0, 1, 0))
    return [pivot_shaft, pivot_head, cap, lock_shaft, lock_head]


def export_pins() -> None:
    px, pz = PIVOT_X, PIVOT_Z
    shaft = cq.Solid.makeCylinder(PIVOT_R, 144, cq.Vector(px, -72, pz), cq.Vector(0, 1, 0))
    head = cq.Solid.makeCylinder(7.0, 8, cq.Vector(px, -72, pz), cq.Vector(0, 1, 0))
    pivot = cq.Compound.makeCompound([shaft, head])
    cq.exporters.export(pivot, str(OUT / "O10_TiltPin_Pivot.stl"), tolerance=0.05)
    cq.exporters.export(pivot, str(OUT / "O10_TiltPin_Pivot.step"))
    lx, lz = lock_world(0.0)
    s = cq.Solid.makeCylinder(LOCK_R, 66, cq.Vector(lx, 0, lz), cq.Vector(0, 1, 0))
    h = cq.Solid.makeCylinder(6.0, 10, cq.Vector(lx, 56, lz), cq.Vector(0, 1, 0))
    lock = cq.Compound.makeCompound([s, h])
    cq.exporters.export(lock, str(OUT / "O10_TiltPin_Lock.stl"), tolerance=0.05)
    cq.exporters.export(lock, str(OUT / "O10_TiltPin_Lock.step"))


def main() -> int:
    parser = argparse.ArgumentParser(description="O10 可调角度底座 v3（后端箱型 + 全打印件）")
    parser.add_argument("--render", action="store_true")
    args = parser.parse_args()

    for th in (0.0, 30.0, 45.0):
        fixed = build_fixed()
        mv = build_moving().rotate((0, 0, 0), (0, 1, 0), -th).translate((PIVOT_X, 0, PIVOT_Z))
        solids = [fixed.val(), mv.val()]
        comp = cq.Compound.makeCompound(solids)
        tag = {0.0: "00", 30.0: "30", 45.0: "45"}[th]
        cq.exporters.export(comp, str(OUT / f"O10_TiltStand_{tag}.step"))
        cq.exporters.export(comp, str(OUT / f"O10_TiltStand_{tag}.stl"), tolerance=0.05)
        print(f"✅ O10_TiltStand_{tag}.step / .stl")
        if th == 0.0:
            cq.exporters.export(comp, str(OUT / "O10_TiltStand.step"))
            cq.exporters.export(comp, str(OUT / "O10_TiltStand.stl"), tolerance=0.05)
    export_pins()
    print("✅ O10_TiltPin_Pivot / O10_TiltPin_Lock")

    if args.render:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import numpy as np
        import trimesh
        from mpl_toolkits.mplot3d.art3d import Poly3DCollection

        def stl_of(wp, path):
            cq.exporters.export(wp, path, tolerance=0.05)
            return trimesh.load(path)

        fig = plt.figure(figsize=(15, 5))
        for i, th in enumerate((0.0, 30.0, 45.0), start=1):
            fixed = build_fixed()
            mv = build_moving().rotate((0, 0, 0), (0, 1, 0), -th).translate((PIVOT_X, 0, PIVOT_Z))
            mf = stl_of(fixed, "/tmp/_fixed.stl")
            mm = stl_of(mv, "/tmp/_moving.stl")
            ax = fig.add_subplot(1, 3, i, projection="3d")
            ax.add_collection3d(Poly3DCollection(mf.vertices[mf.faces], facecolor="#b9c2cf", edgecolor="none", alpha=0.22))
            ax.add_collection3d(Poly3DCollection(mm.vertices[mm.faces], facecolor="#e08a3c", edgecolor="none", alpha=1.0))
            lo = np.minimum(mf.bounds[0], mm.bounds[0])
            hi = np.maximum(mf.bounds[1], mm.bounds[1])
            ax.set_xlim(lo[0], hi[0])
            ax.set_ylim(lo[1], hi[1])
            ax.set_zlim(0, max(hi[2], 1))
            ax.set_box_aspect((hi[0] - lo[0], hi[1] - lo[1], hi[2]))
            ax.view_init(elev=26, azim=22)
            ax.set_title(f"back-tilt {int(th)}°  (gray=fixed, orange=platform)")
        fig.tight_layout()
        png = OUT / "O10_TiltStand_preview.png"
        fig.savefig(png, dpi=140)
        print(f"✅ {png}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
