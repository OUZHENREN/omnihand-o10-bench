#!/usr/bin/env python3
"""从官方 O10 连接法兰生成“可无支撑打印版”法兰。

官方原件的腕侧几何（Φ38.2 凸台、两条 16 mm 径向槽、4×Φ3.3 径向孔）对 FDM
非常不友好：两条槽有水平“屋顶”，径向孔也有上半圆悬空；ISO 侧的 Φ31.5
凸台又会让整个 Φ63 法兰盘变成大悬垂。本脚本只改打印相关几何，保留手侧
的关键配合尺寸：

  1. 去掉 ISO 侧的 Φ31.5 定位凸台 → ISO 面变成平面（仍保留 4×M6 通孔/沉孔、
     Φ26 中心孔）。打印时 ISO 面贴床，不产生大悬垂。
  2. 把 -Y 侧的 16 mm 槽从腕侧开口一直切到现在的高度；+Y 侧原本就开口。
     这样两条槽都没有“屋顶”，不会在槽内生成支撑。
  3. 把 4×Φ3.3 径向孔的上半圆打开成 U 形缺口（从腕侧面向下切到孔轴高度），
     保留下半圆，拧螺钉时仍能导向；不再有横向圆孔的悬空上半圆。
  4. 顺手去掉两条槽顶缘的 R2 小圆角（官方原件的倒圆），避免切片器把它们
     识别成小块悬垂；槽底/侧壁的配合面不动。

几何来源：`cad/official/O10_Flange_Small.step`（只读参考件）；输出：
  cad/O10_Flange_Print.step / .stl
  cad/O10_Stand_Print_Assembly.step（底座 v2 + 本法兰）
  cad/O10_Flange_Print_preview.png（若加 --render）

用法：
    pip install cadquery        # 可选工具依赖，不在项目运行依赖里
    python3 cad/make_print_flange.py
    python3 cad/make_print_flange.py --render

注意：手侧的 -Y 槽和 4 个径向孔从“封闭”变成“腕侧开口”，这是为无支撑打印
做的取舍。先打印一个试装；如果手侧必须保持原厂封闭槽，改用官方金属法兰或
按官方原件加支撑打印。底座 v2 仍保留 Φ32 定位沉台和 4×M6，原厂法兰也能装。
"""

from __future__ import annotations

import argparse
from pathlib import Path

OUT = Path(__file__).resolve().parent
OFFICIAL = OUT / "official" / "O10_Flange_Small.step"
BASE = OUT / "O10_Stand_Base_v2.step"

ISO_TOP = 26.8  # 官方 ISO 面 z；以上只有 Φ31.5 定位凸台
SLOT_HALF_W = 8.0  # 16 mm 宽
SLOT_INNER = 16.0  # 槽底到轴线 16 mm
SLOT_Y_MINUS_TOP = 18.0  # 翻转后 -Y 槽在腕侧的原上沿（ISO 坐标）
RADIAL_HOLE_Z = 23.0  # 翻转后 4×Φ3.3 孔的轴线高度（ISO 坐标）
RADIAL_HOLE_D = 3.3


def build():
    """返回可打印法兰实体（mm，ISO 面 Z=0，腕侧面 Z=26.8）。"""
    import cadquery as cq

    flange = cq.importers.importStep(str(OFFICIAL)).val()

    # 1) 去掉 ISO 侧 Φ31.5×1.8 定位凸台（官方 ISO 面在 z=26.8）
    flange = flange.cut(cq.Solid.makeBox(200, 200, 20, pnt=cq.Vector(-100, -100, ISO_TOP)))

    # 翻转让 ISO 面贴床、腕侧朝上：z' = 26.8 - z；绕 Y 翻转，保持 ±Y 槽方位
    flange = flange.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 1, 0), 180).translate(
        cq.Vector(0, 0, ISO_TOP)
    )

    # 2) -Y 侧 16 mm 槽：从腕侧面一直切到原上沿，去掉“屋顶”
    flange = flange.cut(
        cq.Solid.makeBox(
            SLOT_HALF_W * 2,
            44.0,
            ISO_TOP - SLOT_Y_MINUS_TOP,
            pnt=cq.Vector(-SLOT_HALF_W, -60.0, SLOT_Y_MINUS_TOP),
        )
    )

    # 3) 4×Φ3.3 径向孔：把轴线上方打开成 U 形缺口（下半圆保留）
    for angle in (30.0, 150.0, 210.0, 330.0):
        notch = cq.Solid.makeBox(
            10.0,
            RADIAL_HOLE_D,
            ISO_TOP - RADIAL_HOLE_Z,
            pnt=cq.Vector(13.5, -RADIAL_HOLE_D / 2, RADIAL_HOLE_Z),
        ).rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), angle)
        flange = flange.cut(notch)

    # 4) 去掉两条槽顶缘的 R2 小圆角（切片器会把它当小块悬垂）；
    #    -Y 侧在开口后还残留原槽顶的圆角带，单独切掉。
    flange = flange.cut(cq.Solid.makeBox(SLOT_HALF_W * 2, 44.0, 1.5, pnt=cq.Vector(-SLOT_HALF_W, 16.0, 25.3)))
    flange = flange.cut(cq.Solid.makeBox(SLOT_HALF_W * 2, 44.0, 1.8, pnt=cq.Vector(-SLOT_HALF_W, -60.0, 16.5)))

    return flange.clean()


def export(part) -> None:
    from cadquery import exporters

    step = OUT / "O10_Flange_Print.step"
    stl = OUT / "O10_Flange_Print.stl"
    exporters.export(part, str(step), exportType="STEP")
    exporters.export(part, str(stl), exportType="STL", tolerance=0.05, angularTolerance=0.1)
    print(f"✅ {step.name} / {stl.name}")


def export_assembly(part) -> None:
    """底座 v2 + 打印法兰，法兰 ISO 面贴底座顶面（Z=100）。"""
    import cadquery as cq

    if not BASE.exists():
        print(f"⚠️ 未找到 {BASE.name}，跳过装配（先生成底座 v2）")
        return
    base = cq.importers.importStep(str(BASE)).val()
    asm = cq.Assembly(name="O10_Stand_Print_Assembly")
    asm.add(base, name="O10_Stand_Base_v2", color=cq.Color(0.49, 0.60, 0.72))
    asm.add(part.translate(cq.Vector(0, 0, 100.0)), name="O10_Flange_Print", color=cq.Color(0.35, 0.38, 0.42))
    path = OUT / "O10_Stand_Print_Assembly.step"
    asm.save(str(path), exportType="STEP")
    print(f"✅ {path.name}")


def render() -> None:
    """用 trimesh + matplotlib 出一张装配预览（不依赖图形界面）。"""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    import trimesh
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection

    if not (OUT / "O10_Stand_Base_v2.stl").exists():
        print("⚠️ 未找到底座 v2 STL，跳过渲染")
        return
    base = trimesh.load(OUT / "O10_Stand_Base_v2.stl", force="mesh")
    flange = trimesh.load(OUT / "O10_Flange_Print.stl", force="mesh")
    flange.apply_translation((0, 0, 100.0))

    light = np.array([0.35, -0.55, 0.75])
    light = light / np.linalg.norm(light)
    fig = plt.figure(figsize=(12, 9), dpi=100)
    ax = fig.add_subplot(111, projection="3d")
    for mesh, color in [(base, (0.49, 0.60, 0.72)), (flange, (0.35, 0.38, 0.42))]:
        tris = mesh.vertices[mesh.faces]
        shade = np.clip(mesh.face_normals @ light, 0.25, 1.0)
        colors = np.clip(np.array(color)[None, :] * shade[:, None], 0, 1)
        ax.add_collection3d(Poly3DCollection(tris, facecolors=colors, edgecolors="none", linewidths=0))
    b = trimesh.util.concatenate([base, flange]).bounds
    c = (b[0] + b[1]) / 2
    r = (b[1] - b[0]).max() / 2
    ax.set_xlim(c[0] - r, c[0] + r)
    ax.set_ylim(c[1] - r, c[1] + r)
    ax.set_zlim(c[2] - r, c[2] + r)
    ax.set_box_aspect((1, 1, 1))
    ax.view_init(elev=25, azim=-55)
    ax.set_axis_off()
    fig.subplots_adjust(0, 0, 1, 1)
    path = OUT / "O10_Stand_Print_Assembly_preview.png"
    fig.savefig(path, dpi=100, facecolor="white")
    print(f"✅ {path.name}")


def main() -> int:
    ap = argparse.ArgumentParser(description="生成可无支撑打印的 O10 连接法兰")
    ap.add_argument("--render", action="store_true", help="额外输出装配预览 PNG")
    ap.add_argument("--no-assembly", action="store_true", help="不生成装配 STEP")
    args = ap.parse_args()

    part = build()
    bb = part.BoundingBox()
    print(f"外形 {bb.xlen:.1f} × {bb.ylen:.1f} × {bb.zlen:.1f} mm，体积 {part.Volume()/1000:.1f} cm³")
    export(part)
    if not args.no_assembly:
        export_assembly(part)
    if args.render:
        render()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
