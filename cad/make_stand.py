#!/usr/bin/env python3
"""生成 O10 立姿桌面底座 v2（面向 FDM 无支撑打印）。

v1 的问题（切片器报“浮空/需要支撑”）：
  1. 柱 Φ50 向上扩到顶盘 Φ70 —— 外扩面朝下，属悬垂（z≈82–84，约 3.6 cm²）；
  2. 背面 18 mm C 形槽是水平盲洞，槽顶 18 mm 悬空（z≈58–60，约 2.2 cm²）。

v2 做法：
  - 柱改为 Φ70 直筒，与顶盘同径：整根柱子只有竖直面，没有向上的外扩；
  - 背面走线槽改为**全高直开口槽**（从上到下贯通、背面敞开）：没有水平盲洞，也没有
    屋顶/桥；槽底直接落到底板上表面。宁可牺牲一点槽的包覆性，也不让切片器看到悬垂。
  - 底板下沿只留 0.4 mm 倒角，其余棱边全部竖直或收口，不存在朝下的水平面。

接口与 v1 完全一致：Φ32.0×2.2 沉台、4×Φ8.0×14 热熔螺母孔（PCD 50 / 45° 起）、
Φ27 中心走线孔、底板 180×140×12 / R12、总高 100。

用法：
    pip install cadquery        # 可选工具依赖，不在项目运行依赖里
    python3 cad/make_stand.py                 # 生成 step + stl
    python3 cad/make_stand.py --render         # 另出 4 张预览 PNG（需 trimesh + matplotlib）
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path

OUT = Path(__file__).resolve().parent
OFFICIAL = OUT / "official" / "O10_Flange_Small.stl"

# ---- 外形（与 v1 相同的接口/占地） ----
PLATE_X, PLATE_Y, PLATE_T = 180.0, 140.0, 12.0
CORNER_R = 12.0
RIM_CHAMFER = 0.6          # 底板顶沿倒角（朝上，不产生悬垂）
FOOT_CHAMFER = 0.4         # 贴床面小倒角
POST_D = 70.0              # v2：直筒，与顶盘同径 -> 无外扩
HEIGHT = 100.0

# ---- 顶部接口（必须与官方连接法兰一致，不改） ----
RECESS_D, RECESS_DEPTH = 32.0, 2.2     # 配 Φ31.5×1.8 定位凸台
BORE_D = 27.0                          # 中心走线孔，对法兰 Φ26
NUT_D, NUT_DEPTH = 8.0, 14.0            # M6 热熔螺母（外径 5.5），PCD 50
NUT_PCD, NUT_ANGLES = 50.0, (45.0, 135.0, 225.0, 315.0)

# ---- 背面走线槽（+Y 为背面） ----
CH_W = 18.0
CH_FLOOR_Z = PLATE_T - 0.5  # 略低于底板上表面，避免共面布尔
# 本版起不再有 CH_TOP_*：槽全高贯通，避免任何桥/屋顶悬垂


def build():
    """返回 v2 底座实体（mm，顶面 Z=100，底面 Z=0）。"""
    import cadquery as cq

    plate = cq.Workplane("XY").box(PLATE_X, PLATE_Y, PLATE_T, centered=(True, True, False))
    plate = plate.edges("|Z").fillet(CORNER_R)

    post = (
        cq.Workplane("XY").workplane(offset=PLATE_T).circle(POST_D / 2).extrude(HEIGHT - PLATE_T)
    )
    part = plate.union(post)

    # 柱脚圆弧：凹圆角，随高度收缩，属于自支撑
    part = part.edges(cq.selectors.NearestToPointSelector((POST_D / 2, 0, PLATE_T))).fillet(5.0)

    # 顶面外棱倒角：材料随高度减少，不产生悬垂
    part = part.faces(">Z").edges().chamfer(1.0)

    # 底板棱边：上下各一圈小倒角（贴床面那圈刻意做小）
    part = part.edges(
        cq.selectors.BoxSelector(
            (-PLATE_X / 2 - 1, -PLATE_Y / 2 - 1, -1), (PLATE_X / 2 + 1, PLATE_Y / 2 + 1, 0.01)
        )
    ).chamfer(FOOT_CHAMFER)
    part = part.edges(
        cq.selectors.BoxSelector(
            (-PLATE_X / 2 - 1, -PLATE_Y / 2 - 1, PLATE_T - 0.01),
            (PLATE_X / 2 + 1, PLATE_Y / 2 + 1, PLATE_T + 0.01),
        )
    ).chamfer(RIM_CHAMFER)

    # ---- 挖孔 ----
    bore = cq.Workplane("XY").workplane(offset=-1).circle(BORE_D / 2).extrude(HEIGHT + 2)
    recess = (
        cq.Workplane("XY")
        .workplane(offset=HEIGHT - RECESS_DEPTH)
        .circle(RECESS_D / 2)
        .extrude(RECESS_DEPTH + 1)
    )
    nuts = (
        cq.Workplane("XY")
        .workplane(offset=HEIGHT - NUT_DEPTH)
        .pushPoints(
            [
                (NUT_PCD / 2 * math.cos(math.radians(a)), NUT_PCD / 2 * math.sin(math.radians(a)))
                for a in NUT_ANGLES
            ]
        )
        .circle(NUT_D / 2)
        .extrude(NUT_DEPTH + 1)
    )
    # 走线槽：全高直开口槽，从中心孔侧壁一直到背面外圆全部敞开；
    # 顶部与顶面平齐，没有屋顶、没有桥，打印时不需要任何支撑。
    channel = (
        cq.Workplane("XY")
        .box(CH_W, 60.0, HEIGHT - CH_FLOOR_Z, centered=(True, False, False))
        .translate((0, 0, CH_FLOOR_Z))
    )

    part = part.cut(bore).cut(recess).cut(nuts).cut(channel)
    return part


def export(part, stem: str) -> None:
    from cadquery import exporters

    step = OUT / f"{stem}.step"
    stl = OUT / f"{stem}.stl"
    exporters.export(part, str(step), exportType="STEP")
    exporters.export(part, str(stl), exportType="STL", tolerance=0.05, angularTolerance=0.1)
    print(f"✅ {step.name} / {stl.name}")


def export_assembly(part) -> None:
    """底座 v2 + 官方法兰（ISO 面朝下）合成一个 STEP；文件名带 v2，不覆盖旧装配。"""
    import cadquery as cq

    flange = cq.importers.importStep(str(OFFICIAL.with_suffix(".step")))
    # 官方法兰 STL/STEP 里腕侧在 z=0，翻转让 Φ63 的 ISO 面朝下，再抬到底座顶面
    flange = flange.rotate((0, 0, 0), (1, 0, 0), 180)
    bb = flange.val().BoundingBox()
    flange = flange.translate((0, 0, HEIGHT - bb.zmin))
    asm = cq.Assembly(name="O10_Stand_Assembly")
    asm.add(part, name="stand", color=cq.Color(0.49, 0.60, 0.72))
    asm.add(flange, name="official_flange", color=cq.Color(0.35, 0.38, 0.42))
    path = OUT / "O10_Stand_Assembly_v2.step"
    asm.save(str(path), exportType="STEP")
    print(f"✅ {path.name}")


def render() -> None:
    """出 iso / rear / section / preview 四张 PNG（俯视 +Y 为背面）。"""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    import trimesh
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection

    light = np.array([0.35, -0.55, 0.75])
    light /= np.linalg.norm(light)

    def draw(ax, mesh, color=(0.49, 0.60, 0.72), elev=28, azim=-58):
        tris = mesh.vertices[mesh.faces]
        n = mesh.face_normals
        shade = np.clip(n @ light, 0.25, 1.0)
        colors = np.column_stack([np.array(color) * s for s in shade])
        colors = np.clip(colors, 0, 1)
        ax.add_collection3d(Poly3DCollection(tris, facecolors=colors, edgecolors="none", linewidths=0))
        b = mesh.bounds
        c = (b[0] + b[1]) / 2
        r = (b[1] - b[0]).max() / 2
        ax.set_xlim(c[0] - r, c[0] + r)
        ax.set_ylim(c[1] - r, c[1] + r)
        ax.set_zlim(c[2] - r, c[2] + r)
        ax.set_box_aspect((1, 1, 1))
        ax.view_init(elev=elev, azim=azim)
        ax.set_axis_off()

    def save(name: str, meshes, angle=(28, -58), size=(1400, 1100)):
        fig = plt.figure(figsize=(size[0] / 100, size[1] / 100), dpi=100)
        ax = fig.add_subplot(111, projection="3d")
        for m, col in meshes:
            draw(ax, m, color=col, elev=angle[0], azim=angle[1])
        ax.set_facecolor("white")
        fig.subplots_adjust(0, 0, 1, 1)
        fig.savefig(OUT / f"{name}.png", dpi=100, facecolor="white")
        plt.close(fig)
        print(f"✅ {name}.png")

    part = trimesh.load(OUT / "O10_Stand_Base_v2.stl", force="mesh")
    blue = (0.49, 0.60, 0.72)
    gray = (0.35, 0.38, 0.42)

    save("O10_Stand_Base_v2_iso", [(part, blue)])
    save("O10_Stand_Base_v2_rear", [(part, blue)], angle=(30, 180 - 58))

    # 半剖：切掉 x<0 那一半，从剖切面看中心孔与背面走线槽（全高开口）
    sec = part.slice_plane([0, 0, 0], [1, 0, 0])
    if sec is not None:
        save("O10_Stand_Base_v2_section", [(part.copy(), blue)], angle=(22, 118))
        # 剖视单独一张：只画截面后的实体
        cutt = part.copy()
        cutt = cutt.slice_plane([0, 0, 0], [1, 0, 0], cap=True)
        if cutt is not None:
            save("O10_Stand_Base_v2_section", [(cutt, blue)], angle=(22, 118))

    # 装配示意：底座 + 官方法兰（ISO 面朝下）
    if OFFICIAL.exists():
        flange = trimesh.load(OFFICIAL, force="mesh")
        flange.apply_transform(trimesh.transformations.rotation_matrix(np.pi, [1, 0, 0]))
        flange.apply_translation((0, 0, HEIGHT - flange.bounds[0][2]))
        save("O10_Stand_Base_v2_preview", [(part, blue), (flange, gray)])


def main() -> int:
    ap = argparse.ArgumentParser(description="生成 O10 立姿桌面底座 v2")
    ap.add_argument("--render", action="store_true", help="额外输出预览 PNG")
    ap.add_argument("--no-assembly", action="store_true", help="跳过装配 STEP")
    args = ap.parse_args()

    part = build()
    bb = part.val().BoundingBox()
    print(f"外形 {bb.xlen:.1f} × {bb.ylen:.1f} × {bb.zlen:.1f} mm，体积 {part.val().Volume() / 1000:.1f} cm³")
    print(f"背面走线槽：全高直开口（宽 {CH_W:.0f} mm，背面敞开，无桥无屋顶）")
    export(part, "O10_Stand_Base_v2")
    if not args.no_assembly:
        export_assembly(part)
    if args.render:
        render()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())