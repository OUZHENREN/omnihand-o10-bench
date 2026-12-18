#!/usr/bin/env python3
"""在 MuJoCo 里手动调姿态（拖滑块），并一键把结果存成 pose。

为什么用它：`sim/load_model.py --viewer` 只负责"看"，没有滑块、也存不下角度。
官方 MJCF 给每个主动关节都配了 position 执行器（gain=5, bias=-5），
所以 MuJoCo 窗口右侧的 **Control 滑块就是关节角（rad）**，拖滑块 = 调姿态。

用法：
    # 打开窗口，右手的 10 个滑块就是当前姿态；调完关窗口，终端会打印角度
    python3 scripts/tune_pose_mujoco.py --init peace

    # 调完直接存成 config/poses.yaml 里的 peace_tuned（get_pose() 会自动优先用它）
    python3 scripts/tune_pose_mujoco.py --init peace --save peace_tuned

    # 从全伸位开始调
    python3 scripts/tune_pose_mujoco.py --init open

窗口操作：
    - 左侧 Control 面板：R_thumb_roll / R_thumb_abad / ... 共 10 个滑块（右手）
    - 鼠标左键拖动 = 旋转视角，右键拖动 = 平移，滚轮 = 缩放
    - 关掉窗口即退出，终端打印最终 10 个角度（可直接粘进 poses.py）

注意：
    - 这是**仿真**，滑块拖到底也不会碰坏东西；但存下来的值上真机前仍要低速试。
    - 左手的滑块（L_*）保持 0 即可，存姿态只取右手。
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from core_sdk.limits import joints_for  # noqa: E402
from demos.demo1_grasp.poses import get_pose  # noqa: E402

SCENE = REPO_ROOT / "assets" / "omnihand_description" / "mjcf" / "scene.xml"
PRINT_EVERY_S = 1.5


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="MuJoCo 手动调姿态（滑块）并保存为 pose")
    p.add_argument("--init", default="peace", help="初始姿态名（内置或已标定，默认 peace）")
    p.add_argument("--save", metavar="NAME", help="退出时把当前姿态存成这个名字（写 config/poses.yaml）")
    p.add_argument("--side", choices=["RIGHT", "LEFT"], default="RIGHT")
    p.add_argument("--model", default=str(SCENE), help="MJCF 路径（默认双手 scene.xml）")
    return p.parse_args()


def main() -> int:
    args = parse_args()

    try:
        import mujoco
        import mujoco.viewer
    except ImportError:
        print("未安装 mujoco：pip install -e '.[sim]'", file=sys.stderr)
        return 1

    model = mujoco.MjModel.from_xml_path(args.model)
    data = mujoco.MjData(model)

    side = args.side.upper()
    specs = joints_for(side)
    names = [s.name for s in specs]

    # 初始姿态：只设置主动关节，被动关节由 MJCF 的 equality 约束在仿真中跟着走
    init_pose = get_pose(args.init, side=side)
    for name, value in zip(names, init_pose, strict=True):
        jid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, name)
        if jid < 0:
            print(f"❌ MJCF 里找不到关节 {name}", file=sys.stderr)
            return 1
        data.qpos[model.jnt_qposadr[jid]] = float(value)

    # 执行器初始化到同一姿态：用 trnid 找到驱动哪个关节，比按名字猜更稳
    for act in range(model.nu):
        jid = int(model.actuator_trnid[act][0])
        if jid < 0:
            continue
        jname = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_JOINT, jid)
        if jname in names:
            data.ctrl[act] = float(init_pose[names.index(jname)])

    mujoco.mj_forward(model, data)

    print("=" * 66)
    print(f"MuJoCo 手调姿态：{side} 手，初始姿态 {args.init}")
    print("  右侧 Control 面板的 10 个滑块 = 10 个主动关节角（rad）")
    print("  拖滑块调姿态；关窗口退出。终端每 1.5 s 打印一次当前角度。")
    if args.save:
        print(f"  退出时保存为 pose: {args.save} → config/poses.yaml")
    print("=" * 66)

    last_print = 0.0
    with mujoco.viewer.launch_passive(model, data) as viewer:
        while viewer.is_running():
            mujoco.mj_step(model, data)
            now = time.monotonic()
            if now - last_print >= PRINT_EVERY_S:
                last_print = now
                vals = [data.qpos[model.jnt_qposadr[mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, n)]] for n in names]
                print(f"  {side}: [{', '.join(f'{v:+.3f}' for v in vals)}]")
            viewer.sync()

    final = [float(data.qpos[model.jnt_qposadr[mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, n)]]) for n in names]
    print("\n最终姿态：")
    for name, value in zip(names, final, strict=True):
        print(f"  {name:<24} {value:+.4f} rad  ({value * 57.2958:+7.2f}°)")
    print(f"\n可直接粘进 demos/demo1_grasp/poses.py：\n  [{', '.join(f'{v:.3f}' for v in final)}]")

    if args.save:
        from scripts.calibrate_poses import write_override

        path = write_override(args.save, final, side=side)
        print(f"\n✅ 已写入 {path}（超限的微小噪声已裁剪到合法范围）")
        print("   get_pose() 会自动优先使用这个标定值。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
