"""加载官方 MuJoCo 模型，打印关节/自由度/执行器信息。

MuJoCo 模型已随仓库放在 `assets/omnihand_description/mjcf/`，不需要另外下载。

用法::

    python3 sim/load_model.py                 # 打印结构信息（需要安装 mujoco）
    python3 sim/load_model.py --static        # 只用 XML 解析，不 import mujoco
    python3 sim/load_model.py --viewer        # 打开可视化窗口（需要图形界面）

安装：`pip install mujoco`（或 `pip install -e ".[sim]"`）。
"""

from __future__ import annotations

import argparse
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

MJCF_DIR = REPO_ROOT / "assets" / "omnihand_description" / "mjcf"
# 官方 omnihand_right.xml 里 <include file="omnihand_asset.xml"/> 被注释掉了，
# 单独加载会报 "unknown default class name"；scene.xml 会正确组合左右手与资产。
DEFAULT_SCENE = MJCF_DIR / "scene.xml"
DEFAULT_MODEL = DEFAULT_SCENE


def _collect_mjcf_elements(path: Path, seen: set[Path] | None = None) -> tuple[list, list, list]:
    """递归解析 MJCF 及其 <include file="..."/>，汇总 worldbody 下的 body/joint/geom。"""
    resolved = path.resolve()
    visited = set() if seen is None else seen
    if resolved in visited:
        return [], [], []
    visited.add(resolved)

    root = ET.parse(str(resolved)).getroot()
    worldbody = root.find("worldbody")
    # 只统计 worldbody 下的真实几何与关节；跳过纯资产文件（<default>/<asset>）与 <equality>
    if worldbody is not None:
        bodies = list(worldbody.iter("body"))
        joints = list(worldbody.iter("joint"))
        geoms = list(worldbody.iter("geom"))
    else:
        bodies, joints, geoms = [], [], []

    for inc in root.findall("include"):
        rel = inc.get("file")
        if not rel:
            continue
        child = (resolved.parent / rel).resolve()
        if not child.exists():
            raise FileNotFoundError(f"MJCF include 目标不存在：{child}（来自 {resolved}）")
        cb, cj, cg = _collect_mjcf_elements(child, visited)
        bodies.extend(cb)
        joints.extend(cj)
        geoms.extend(cg)
    return bodies, joints, geoms


def static_report(path: Path) -> int:
    """不依赖 mujoco 的静态结构报告（自动展开 <include>）。"""
    bodies, joints, geoms = _collect_mjcf_elements(path)

    print(f"[静态] {path}")
    print(f"  body={len(bodies)}  joint={len(joints)}  geom={len(geoms)}")
    for joint in joints:
        print(f"  joint {joint.get('name'):<24} type={joint.get('type', 'hinge(默认)')}")
    if not joints:
        print("❌ 静态解析未发现任何关节，请检查 MJCF 文件与 <include> 路径。", file=sys.stderr)
        return 1
    return 0


def mujoco_report(path: Path) -> int:
    try:
        import mujoco
    except ImportError:
        print("未安装 mujoco，先执行：pip install mujoco（或 pip install -e '.[sim]'）", file=sys.stderr)
        print("提示：加 --static 可以只做 XML 结构检查。", file=sys.stderr)
        return 1

    try:
        model = mujoco.MjModel.from_xml_path(str(path))
    except ValueError as exc:
        print(f"❌ 加载失败：{exc}", file=sys.stderr)
        print("   官方 omnihand_right.xml 的 asset include 被注释，单独加载会缺默认类；"
              "请用 scene.xml（默认）或 --scene。", file=sys.stderr)
        return 1
    print(f"[MuJoCo] {path}")
    print(f"  nq(位置自由度)={model.nq}  nv(速度自由度)={model.nv}  nu(执行器)={model.nu}  njnt={model.njnt}")
    print(f"  timestep={model.opt.timestep}  gravity={model.opt.gravity}")
    print("\n  关节列表：")
    for j in range(model.njnt):
        name = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_JOINT, j)
        joint_type = model.jnt_type[j]
        qpos = model.jnt_qposadr[j]
        print(f"    [{j:2d}] {name:<24} type={joint_type} qposadr={qpos}")
    if model.nu:
        print("\n  执行器：")
        for a in range(model.nu):
            name = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_ACTUATOR, a)
            print(f"    [{a:2d}] {name}")
    return 0


def open_viewer(path: Path, speed: float = 1.0) -> int:
    try:
        import mujoco
        import mujoco.viewer
    except ImportError as exc:
        print(f"需要 mujoco 与图形界面：{exc}", file=sys.stderr)
        return 1

    try:
        model = mujoco.MjModel.from_xml_path(str(path))
    except ValueError as exc:
        print(f"❌ 加载失败：{exc}", file=sys.stderr)
        print("   请用 scene.xml（默认）加载。", file=sys.stderr)
        return 1
    data = mujoco.MjData(model)
    print(f"打开 MuJoCo 窗口，关闭窗口退出（实时倍率 {speed:g}x）。")
    with mujoco.viewer.launch_passive(model, data) as viewer:
        wall_start = time.monotonic()
        sim_start = data.time
        while viewer.is_running():
            if speed <= 0:
                mujoco.mj_step(model, data)  # 逐帧单步
            else:
                # 按墙钟时间推进仿真，避免"2ms/帧"看起来像慢动作
                target = sim_start + (time.monotonic() - wall_start) * speed
                steps = 0
                while data.time < target and steps < 500:
                    mujoco.mj_step(model, data)
                    steps += 1
            viewer.sync()
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="加载 OmniHand MuJoCo 模型")
    parser.add_argument("--model", default=str(DEFAULT_MODEL), help="MJCF 路径")
    parser.add_argument("--scene", action="store_true", help="改用双手场景 scene.xml")
    parser.add_argument("--static", action="store_true", help="只做 XML 结构检查，不依赖 mujoco")
    parser.add_argument("--viewer", action="store_true", help="打开可视化窗口")
    parser.add_argument("--speed", type=float, default=1.0,
                        help="实时倍率：1.0=实时，2.0=两倍速，0=逐帧单步")
    args = parser.parse_args()

    path = Path(args.scene and DEFAULT_SCENE or args.model)
    if not path.exists():
        print(f"❌ 找不到模型：{path}", file=sys.stderr)
        print("   官方模型应位于 assets/omnihand_description/mjcf/。", file=sys.stderr)
        return 1

    if args.static:
        return static_report(path)
    if args.viewer:
        return open_viewer(path, speed=args.speed)
    return mujoco_report(path)


if __name__ == "__main__":
    raise SystemExit(main())
