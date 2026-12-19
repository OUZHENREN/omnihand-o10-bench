#!/usr/bin/env python3
"""O10 法兰改尺寸工具：试配规 + 参数化打印法兰。

背景（2026-12-19，用户实测反馈）：
  * 打印出来的法兰**凸台装不进手**——实测官方模型凸台 Φ38.20，而手部腕口内轮廓最窄只有
    Φ34.6（0°）、Φ35.6（180°），Φ38.2 必然干涉；
  * 4 个螺丝孔**塞不进螺丝**——模型孔是 Φ6.6 / Φ3.3，FDM 打出来会再缩 0.2~0.3，M6/M3 过不去。

于是提供两个工具：
  1) `--gauge`：试配规。一次打印，直接量出「凸台该多大、孔该多大」。
  2) 不带 `--gauge`：按给定尺寸重生成法兰（凸台外径、孔径、沉孔都可调）。

关键尺寸（官方原件实测，mm）：
  总 Φ63.00 × 28.60；凸台 Φ38.20 × 8.80；中心孔 Φ28→Φ26；4×Φ11 沉孔深 12 + Φ6.6 通孔 6
  （PCD 50 / 45°）；4×Φ3.3 径向孔，位于 30/150/210/330°、距腕侧面 3.8。

用法：
    python3 cad/make_flange_fit.py --gauge                      # 出试配规
    python3 cad/make_flange_fit.py --boss-d 34.4 --hole-clear 0.4   # 出试配法兰
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path

OUT = Path(__file__).resolve().parent
OFFICIAL = OUT / "official" / "O10_Flange_Small.step"

ISO_FACE_Z = 26.8  # 官方：Φ63 贴合面
TOTAL_H = 26.8  # 削掉 Φ31.5 凸台后的总高
BOSS_TOP = 26.8  # 翻转后腕侧面
BOSS_BASE = 18.0  # 翻转后凸台根部
RADIAL_Z = 23.0  # 翻转后 4×Φ3.3 孔轴线高度（官方 z=3.8）
PCD = 50.0
HOLE_ANGLES = (45.0, 135.0, 225.0, 315.0)  # 4×M6
RADIAL_ANGLES = (30.0, 150.0, 210.0, 330.0)  # 4×径向 M3
CBORE_Z0, CBORE_Z1 = 6.0, 18.0  # 翻转后 Φ11 沉孔范围
THRU_Z0, THRU_Z1 = 0.0, 6.0  # 翻转后 Φ6.6 通孔范围


def official_flipped():
    """官方原件 → 削掉 ISO 侧凸台 → 翻成 ISO 面在 z=0。"""
    import cadquery as cq

    fl = cq.importers.importStep(str(OFFICIAL)).val()
    fl = fl.cut(cq.Solid.makeBox(200, 200, 20, pnt=cq.Vector(-100, -100, ISO_FACE_Z)))
    fl = fl.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 1, 0), 180).translate(cq.Vector(0, 0, ISO_FACE_Z))
    return fl


def build_flange(boss_d: float, radial_d: float, m6_d: float, cbore_d: float,
                 flats: float = 0.0, slot_y: float = 16.0, slot_extra: float = 0.0,
                 slot_w: float = 0.0):
    import cadquery as cq

    part = official_flipped()

    # 1) 缩凸台外径：只切 z 在凸台高度范围内的外圈
    if boss_d < 38.15:
        ring = (
            cq.Workplane("XY")
            .workplane(offset=BOSS_BASE - 0.1)
            .circle(40.0)
            .circle(boss_d / 2)
            .extrude(BOSS_TOP - BOSS_BASE + 0.2)
            .val()
        )
        part = part.cut(ring)
        try:
            edge = part.edges(cq.selectors.NearestToPointSelector((boss_d / 2, 0, BOSS_TOP)))
            part = part.chamfer(0.6, None, [edge.val()])
        except Exception:
            pass

    # 1b) 两侧铣平面（对边距 flats），把"平面"做大，方便进手口
    if flats > 0:
        h = BOSS_TOP - BOSS_BASE + 0.4
        for sgn in (+1, -1):
            x0 = flats / 2 if sgn > 0 else -flats / 2 - 30
            part = part.cut(cq.Solid.makeBox(30, 80, h, pnt=cq.Vector(x0, -40, BOSS_BASE - 0.2)))

    # 1c) 两条槽统一加深/加宽；w>=21 时圆上的两个"尖角"被完全切掉（无凸起）
    if slot_y < 15.99 or slot_extra > 0.01 or slot_w > 0.01:
        w = slot_w if slot_w > 0 else 16.0 + slot_extra
        h = BOSS_TOP - BOSS_BASE + 0.4
        for sgn in (+1, -1):
            y0 = slot_y if sgn > 0 else -slot_y - 40
            part = part.cut(
                cq.Solid.makeBox(w, 40, h, pnt=cq.Vector(-w / 2, y0, BOSS_BASE - 0.2))
            )

    # 2) 放大 4x M6 通孔
    if m6_d > 6.65:
        cutters = []
        for a in HOLE_ANGLES:
            x = PCD / 2 * math.cos(math.radians(a))
            y = PCD / 2 * math.sin(math.radians(a))
            cutters.append(
                cq.Solid.makeCylinder(m6_d / 2, THRU_Z1 - THRU_Z0 + 2,
                                      cq.Vector(x, y, THRU_Z0 - 1))
            )
        for c in cutters:
            part = part.cut(c)

    # 3) 放大 4x 沉孔
    if cbore_d > 11.05:
        for a in HOLE_ANGLES:
            x = PCD / 2 * math.cos(math.radians(a))
            y = PCD / 2 * math.sin(math.radians(a))
            part = part.cut(
                cq.Solid.makeCylinder(cbore_d / 2, CBORE_Z1 - CBORE_Z0 + 0.2,
                                      cq.Vector(x, y, CBORE_Z0 - 0.1))
            )

    # 4) 放大 4x 径向孔
    if radial_d > 3.35:
        for a in RADIAL_ANGLES:
            u = cq.Vector(math.cos(math.radians(a)), math.sin(math.radians(a)), 0)
            start = u * 12.0 + cq.Vector(0, 0, RADIAL_Z)
            part = part.cut(cq.Solid.makeCylinder(radial_d / 2, 10.0, pnt=start, dir=u))

    return part.clean()


def build_gauge():
    """试配规：左边 5 个凸台阶梯（间距 38，不会粘在一起），右边 8 个孔阶梯。"""
    import cadquery as cq

    plate = cq.Workplane("XY").box(172, 64, 4, centered=(True, True, False)).edges("|Z").fillet(8)

    boss_ds = [34.0, 34.4, 34.8, 35.2]
    for i, d in enumerate(boss_ds):
        x = -60 + i * 40
        pin = cq.Workplane("XY").workplane(offset=4).center(x, 15).circle(d / 2).extrude(6).val()
        plate = plate.union(pin)
        try:
            edge = plate.edges(cq.selectors.NearestToPointSelector((x + d / 2, 15, 10))).val()
            plate = plate.chamfer(0.5, None, [edge])
        except Exception:
            pass

    hole_ds = [3.0, 3.2, 3.4, 3.6, 6.2, 6.6, 7.0, 7.4]
    for i, d in enumerate(hole_ds):
        x = -63 + i * 18
        plate = plate.cut(
            cq.Workplane("XY").workplane(offset=-1).center(x, 42).circle(d / 2).extrude(6)
        )
    return plate


def export(part, name: str) -> None:
    from cadquery import exporters

    step = OUT / f"{name}.step"
    stl = OUT / f"{name}.stl"
    exporters.export(part, str(step), exportType="STEP")
    exporters.export(part, str(stl), exportType="STL", tolerance=0.03, angularTolerance=0.08)
    print(f"✅ {step.name} / {stl.name}")


def main() -> int:
    ap = argparse.ArgumentParser(description="O10 法兰改尺寸 / 试配规")
    ap.add_argument("--gauge", action="store_true", help="生成试配规")
    ap.add_argument("--boss-d", type=float, default=34.0, help="凸台外径（默认 34.0，按手部模型反推并留打印量）")
    ap.add_argument("--hole-clear", type=float, default=0.4, help="孔的单边放大总量（加在直径上）")
    ap.add_argument("--radial-d", type=float, default=None, help="径向孔直径（默认 3.3+clear）")
    ap.add_argument("--m6-d", type=float, default=None, help="M6 通孔直径（默认 6.6+clear）")
    ap.add_argument("--cbore-d", type=float, default=None, help="沉孔直径（默认 11.0+clear）")
    ap.add_argument("--flats", type=float, default=0.0, help="凸台两侧铣平的对边距（0=不铣）")
    ap.add_argument("--slot-y", type=float, default=16.0, help="两条槽的内端 y（默认 16，越小平面越大）")
    ap.add_argument("--slot-extra", type=float, default=0.0, help="槽宽单边放大（mm）")
    ap.add_argument("--slot-w", type=float, default=0.0, help="槽宽（mm）；>=21 可切掉圆上的尖角凸起")
    ap.add_argument("--name", default=None, help="输出文件名（不含扩展名）")
    args = ap.parse_args()

    if args.gauge:
        g = build_gauge()
        bb = g.val().BoundingBox()
        print(f"试配规 {bb.xlen:.0f} × {bb.ylen:.0f} × {bb.zlen:.0f} mm")
        print("  凸台（左→右）：Φ34.0 / 34.4 / 34.8 / 35.2，高 6")
        print("  孔（左→右）：Φ3.0 / 3.2 / 3.4 / 3.6 / 6.2 / 6.6 / 7.0 / 7.4，通孔")
        export(g, "O10_Flange_FitGauge")
        return 0

    c = args.hole_clear
    radial_d = args.radial_d if args.radial_d else 3.3 + c
    m6_d = args.m6_d if args.m6_d else 6.6 + c
    cbore_d = args.cbore_d if args.cbore_d else 11.0 + c
    part = build_flange(args.boss_d, radial_d, m6_d, cbore_d, args.flats, args.slot_y, args.slot_extra, args.slot_w)
    bb = part.BoundingBox()
    print(
        f"法兰：Φ{bb.xlen:.2f} × 高 {bb.zlen:.2f}，凸台 Φ{args.boss_d:.2f}，"
        f"径向孔 Φ{radial_d:.2f}，M6 孔 Φ{m6_d:.2f}，沉孔 Φ{cbore_d:.2f}"
    )
    name = args.name or f"O10_Flange_Print_boss{args.boss_d:.1f}"
    export(part, name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
