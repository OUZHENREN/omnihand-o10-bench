#!/usr/bin/env python3
"""生成 50 mm 球的定位座（球窝座）：让每次放球球心位置可重复。

原理：球（直径 50 mm）放在中心 Φ36 的圆孔沿上，靠重力自定心——球心水平位置由孔唯一确定，
重复性约 ±0.5 mm。孔口 45° 导入倒角方便放球；底板 80×80 贴桌面/双面胶，4×M3 可固定。

几何关系：球半径 r=25、孔半径 a=18 → 球心在板面以上 h=√(r²−a²)=17.3 mm。
放球时球心高度 = 板厚 8 mm + 上述 h（若板贴桌面，则球心离桌面约 25.3 mm；可加垫片微调）。

用法：
    python3 cad/make_ball_cradle.py                 # 生成 step + stl
    python3 cad/make_ball_cradle.py --render         # 另出预览 PNG（需 trimesh + matplotlib）
"""

from __future__ import annotations

import argparse
from pathlib import Path

import cadquery as cq

OUT = Path(__file__).resolve().parent

PLATE = 80.0        # 底板边长 mm
THICK = 8.0         # 板厚 mm
HOLE_R = 18.0       # 中心定位孔半径 mm（球 r=25 落在孔沿）
CHAMFER = 2.0       # 孔口 45° 导入倒角 mm
CORNER_R = 8.0      # 四角圆角
M3_OFFSET = 28.0    # 4×M3 孔位置（±28, ±28）


def build() -> cq.Workplane:
    plate = cq.Workplane("XY").box(PLATE, PLATE, THICK, centered=(True, True, False))
    plate = plate.edges("|Z").fillet(CORNER_R)
    # 中心通孔
    plate = plate.cut(cq.Workplane("XY").workplane(offset=-1).circle(HOLE_R).extrude(THICK + 2))
    # 孔口 45° 导入倒角（锥台 z in [THICK-CHAMFER, THICK]，半径 HOLE_R -> HOLE_R+CHAMFER）
    cone = (
        cq.Workplane("XY")
        .workplane(offset=THICK - CHAMFER)
        .circle(HOLE_R + CHAMFER)
        .workplane(offset=CHAMFER)
        .circle(HOLE_R)
        .loft()
    )
    plate = plate.cut(cone)
    # 4×M3 固定孔（Ø3.4）
    for x in (-M3_OFFSET, M3_OFFSET):
        for y in (-M3_OFFSET, M3_OFFSET):
            plate = plate.cut(cq.Workplane("XY").moveTo(x, y).circle(1.7).extrude(THICK + 2))
    return plate


def main() -> int:
    parser = argparse.ArgumentParser(description="50mm 球定位座")
    parser.add_argument("--render", action="store_true", help="出预览 PNG")
    args = parser.parse_args()

    part = build()
    step = OUT / "O10_BallCradle.step"
    stl = OUT / "O10_BallCradle.stl"
    cq.exporters.export(part, str(step))
    cq.exporters.export(part, str(stl), tolerance=0.05)
    print(f"✅ {step}")
    print(f"✅ {stl}")

    import numpy as np

    r, a = 25.0, HOLE_R
    h = np.sqrt(r * r - a * a)
    print(f"球心相对板面高度 = √({r:.0f}²−{a:.0f}²) = {h:.1f} mm（板厚 {THICK:.0f}，球贴桌面时球心约 {h + THICK:.1f} mm 高）")

    if args.render:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import trimesh
        from mpl_toolkits.mplot3d.art3d import Poly3DCollection

        mesh = trimesh.load(str(stl))
        fig = plt.figure(figsize=(6, 6))
        ax = fig.add_subplot(111, projection="3d")
        tris = mesh.vertices[mesh.faces]
        ax.add_collection3d(Poly3DCollection(tris, facecolor="#9ab", edgecolor="none", alpha=0.95))
        lo, hi = mesh.bounds
        ax.set_xlim(lo[0], hi[0])
        ax.set_ylim(lo[1], hi[1])
        ax.set_zlim(0, hi[2])
        ax.set_box_aspect((hi[0] - lo[0], hi[1] - lo[1], hi[2]))
        ax.view_init(elev=30, azim=-60)
        ax.set_title("O10_BallCradle (50mm ball)")
        fig.tight_layout()
        png = OUT / "O10_BallCradle_preview.png"
        fig.savefig(png, dpi=150)
        print(f"✅ {png}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
