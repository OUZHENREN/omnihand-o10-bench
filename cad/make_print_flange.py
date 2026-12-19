#!/usr/bin/env python3
"""生成“可无支撑打印版” O10 连接法兰（v3，按官方原件最小改动）。

做法：几乎完全保留官方原件 `cad/official/O10_Flange_Small.step` 的几何，**只去掉
ISO 侧的 Φ31.5×1.8 定位凸台**。原因是这个凸台位于最底面，如果留着，打印时整个
Φ63 圆盘会在离床 1.8 mm 处向外悬空 15.75 mm，必须加支撑；把凸台削平后，Φ63 的
ISO 平面直接贴床，全件就只剩很小的桥接：

  * 中心孔 Φ28→Φ26 的台阶：1 mm 宽的圆环（1 mm 桥，任何 FDM 都能搭）；
  * 4×Φ3.3 径向孔：Φ3.3 的横孔，顶多半圆 3.3 mm 桥；
  * 两条 16 mm 槽：从腕侧开口向下，槽底朝上，属自支撑。

**不再**把 4×Φ3.3 径向孔切成 U 形缺口、也不再把 -Y 槽加深刻穿——上一版那样做是
过度修改：官方这 4 个孔本来就是贯穿 Φ38.2 凸台壁、通到中心孔的（Φ3.3 是 M3 螺钉
的过孔，螺钉从外侧穿进、锁到手腕一侧），属于原始设计，不该动。

保留的手侧关键尺寸（与官方一致）：
  - Φ38.2 凸台，高 8.8（含起始 C0.64 倒角）
  - 两条 16 mm 径向槽：+Y 槽深约 11.5、-Y 槽深约 19.5（从腕侧面量）
  - 4×Φ3.3 径向贯穿孔，位于 30° / 150° / 210° / 330°、距腕侧面 3.8 mm
  - 中心孔 Φ28 → Φ26（z≈19 处台阶）
机器人侧（与官方一致，仅去掉凸台）：
  - Φ63 外圆、45° 倒棱
  - 4×Φ6.6 通孔，PCD 50，45° 分布；腕侧 Φ11×约 7 深沉孔
  - 总高 26.8 mm（与官方一致，仅少了凸台；凸台本来就在 26.8 以上）

输出：
  cad/O10_Flange_Print.step / .stl        打印法兰（ISO 面 Z=0，腕侧朝上）
  cad/O10_Stand_Print_Assembly.step      底座 v2 + 本法兰的装配
  cad/O10_Flange_Print_preview.png       （--render）

用法：
    pip install cadquery
    python3 cad/make_print_flange.py --render
"""

from __future__ import annotations

import argparse
from pathlib import Path

OUT = Path(__file__).resolve().parent
OFFICIAL = OUT / "official" / "O10_Flange_Small.step"
BASE = OUT / "O10_Stand_Base_v2.step"

ISO_FACE_Z = 26.8  # 官方零件：Φ63 平面（ISO 9409 贴合面）所在高度
SPIGOT_H = 1.8  # Φ31.5 定位凸台高度


def build():
    """返回可打印法兰实体（mm，ISO 面 Z=0，腕侧面朝上）。"""
    import cadquery as cq

    flange = cq.importers.importStep(str(OFFICIAL)).val()

    # 唯一改动：削掉 ISO 侧 Φ31.5×1.8 定位凸台，让 Φ63 平面贴床
    flange = flange.cut(cq.Solid.makeBox(200, 200, 20, pnt=cq.Vector(-100, -100, ISO_FACE_Z)))

    # 翻成“ISO 面朝下、腕侧朝上”：z' = 26.8 − z（绕 Y 转 180°，±Y 槽方位不变）
    flange = flange.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 1, 0), 180).translate(
        cq.Vector(0, 0, ISO_FACE_Z)
    )
    return flange.clean()


def export(part) -> None:
    from cadquery import exporters

    step = OUT / "O10_Flange_Print.step"
    stl = OUT / "O10_Flange_Print.stl"
    exporters.export(part, str(step), exportType="STEP")
    exporters.export(part, str(stl), exportType="STL", tolerance=0.04, angularTolerance=0.1)
    print(f"✅ {step.name} / {stl.name}")


def export_assembly(part) -> None:
    """底座 v2 + 打印法兰：法兰 ISO 面贴底座顶面（Z=100）。"""
    import cadquery as cq

    if not BASE.exists():
        print(f"⚠️ 未找到 {BASE.name}，跳过装配（先生成底座 v2）")
        return
    base = cq.importers.importStep(str(BASE)).val()
    asm = cq.Assembly(name="O10_Stand_Print_Assembly")
    asm.add(base, name="O10_Stand_Base_v2", color=cq.Color(0.49, 0.60, 0.72))
    asm.add(
        part.translate(cq.Vector(0, 0, 100.0)),
        name="O10_Flange_Print",
        color=cq.Color(0.35, 0.38, 0.42),
    )
    path = OUT / "O10_Stand_Print_Assembly.step"
    asm.save(str(path), exportType="STEP")
    print(f"✅ {path.name}")


def report_overhang(stl: Path) -> None:
    """统计朝下非贴床面，用于判断是否需要支撑。"""
    import trimesh

    mesh = trimesh.load(str(stl), force="mesh")
    n = mesh.face_normals
    z = mesh.triangles_center[:, 2]
    area = mesh.area_faces
    sel = (n[:, 2] < -0.05) & (z > 0.2)
    print(
        f"   朝下非贴床面积 {area[sel].sum():.0f} mm²"
        f"（其中水平面 {area[sel & (n[:, 2] < -0.95)].sum():.0f} mm²）"
    )


def render() -> None:
    """VTK 离屏渲染：法兰单体 + 装配。"""
    import vtk

    def read_stl(p):
        r = vtk.vtkSTLReader()
        r.SetFileName(str(p))
        r.Update()
        return r.GetOutput()

    def add(ren, poly, color):
        nrm = vtk.vtkPolyDataNormals()
        nrm.SetInputData(poly)
        nrm.SetFeatureAngle(35)
        nrm.Update()
        mp = vtk.vtkPolyDataMapper()
        mp.SetInputConnection(nrm.GetOutputPort())
        act = vtk.vtkActor()
        act.SetMapper(mp)
        pr = act.GetProperty()
        pr.SetColor(*color)
        pr.SetInterpolationToPhong()
        pr.SetSpecular(0.25)
        pr.SetSpecularPower(30)
        pr.SetDiffuse(0.85)
        pr.SetAmbient(0.15)
        ren.AddActor(act)
        fe = vtk.vtkFeatureEdges()
        fe.SetInputData(poly)
        fe.FeatureEdgesOn()
        fe.BoundaryEdgesOff()
        fe.NonManifoldEdgesOff()
        fe.ManifoldEdgesOff()
        fe.SetFeatureAngle(40)
        fe.Update()
        em = vtk.vtkPolyDataMapper()
        em.SetInputConnection(fe.GetOutputPort())
        em.ScalarVisibilityOff()
        ea = vtk.vtkActor()
        ea.SetMapper(em)
        ea.GetProperty().SetColor(0.14, 0.16, 0.18)
        ea.GetProperty().SetOpacity(0.6)
        ren.AddActor(ea)

    def shoot(actors_fn, path, campos, focal, scale, size=(1200, 1000)):
        ren = vtk.vtkRenderer()
        ren.SetBackground(1, 1, 1)
        for pos, inten in [((300, -400, 500), 0.9), ((-350, 250, 300), 0.35)]:
            lt = vtk.vtkLight()
            lt.SetPosition(*pos)
            lt.SetFocalPoint(0, 0, 50)
            lt.SetIntensity(inten)
            ren.AddLight(lt)
        actors_fn(ren)
        cam = ren.GetActiveCamera()
        cam.SetPosition(*campos)
        cam.SetFocalPoint(*focal)
        cam.SetViewUp(0, 0, 1)
        cam.SetParallelProjection(True)
        cam.SetParallelScale(scale)
        ren.ResetCameraClippingRange()
        win = vtk.vtkRenderWindow()
        win.SetOffScreenRendering(1)
        win.AddRenderer(ren)
        win.SetSize(*size)
        win.Render()
        f = vtk.vtkWindowToImageFilter()
        f.SetInput(win)
        f.SetInputBufferTypeToRGBA()
        f.ReadFrontBufferOff()
        f.Update()
        wr = vtk.vtkPNGWriter()
        wr.SetFileName(str(path))
        wr.SetInputConnection(f.GetOutputPort())
        wr.Write()
        print(f"✅ {path.name}")

    flange = read_stl(OUT / "O10_Flange_Print.stl")
    shoot(
        lambda ren: add(ren, flange, (0.42, 0.46, 0.52)),
        OUT / "O10_Flange_Print_preview.png",
        (100, -140, 110),
        (0, 0, 12),
        46,
        size=(900, 900),
    )
    base_stl = OUT / "O10_Stand_Base_v2.stl"
    if base_stl.exists():
        base = read_stl(base_stl)
        tf = vtk.vtkTransform()
        tf.Translate(0, 0, 100)
        tp = vtk.vtkTransformPolyDataFilter()
        tp.SetTransform(tf)
        tp.SetInputData(flange)
        tp.Update()
        fl_top = tp.GetOutput()

        def both(ren):
            add(ren, base, (0.58, 0.70, 0.80))
            add(ren, fl_top, (0.35, 0.38, 0.43))

        shoot(
            both,
            OUT / "O10_Stand_Print_Assembly_preview.png",
            (230, -300, 260),
            (0, 0, 62),
            82,
        )


def main() -> int:
    ap = argparse.ArgumentParser(description="生成可无支撑打印的 O10 连接法兰")
    ap.add_argument("--render", action="store_true", help="额外输出预览 PNG")
    ap.add_argument("--no-assembly", action="store_true", help="不生成装配 STEP")
    args = ap.parse_args()

    part = build()
    bb = part.BoundingBox()
    print(
        f"外形 Φ{bb.xlen:.1f} × 高 {bb.zlen:.1f} mm，体积 {part.Volume() / 1000:.1f} cm³"
    )
    export(part)
    report_overhang(OUT / "O10_Flange_Print.stl")
    if not args.no_assembly:
        export_assembly(part)
    if args.render:
        render()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
