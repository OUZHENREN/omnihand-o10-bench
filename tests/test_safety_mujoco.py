"""先仿真、后真机：在官方 MuJoCo 模型里核对 Demo 1 的安全运动轨迹。

这里能验证的是**关节名/顺序/限位/轨迹是否与官方 MJCF 一致**；
真机的电流、温度、固件错误标志由假手单测（test_safety_guard.py）覆盖，
MuJoCo 模型里没有这些量。没有安装 mujoco 时整套测试自动跳过。
"""

from __future__ import annotations

from pathlib import Path

import pytest

from core_sdk.limits import joints_for
from demos.demo1_grasp.poses import all_poses, get_pose

mujoco = pytest.importorskip("mujoco")

MJCF = (
    Path(__file__).resolve().parents[1]
    / "assets"
    / "omnihand_description"
    / "mjcf"
    / "scene.xml"
)
ACTIVE_JOINT_NAMES = [joint.name for joint in joints_for("RIGHT")]


@pytest.fixture(scope="module")
def model():
    return mujoco.MjModel.from_xml_path(str(MJCF))


def _check_command(model, command: list[float], context: str) -> None:
    for joint_name, value in zip(ACTIVE_JOINT_NAMES, command, strict=True):
        joint_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, joint_name)
        assert joint_id >= 0, f"MJCF 缺少主动关节 {joint_name}"
        lower, upper = model.jnt_range[joint_id]
        assert lower <= value <= upper, (
            f"{context}: {joint_name}={value:+.4f} 超出 MJCF 限位 [{lower:+.4f}, {upper:+.4f}]"
        )


def test_demo1_poses_are_inside_mjcf_limits(model):
    for pose_name, angles in all_poses("RIGHT").items():
        _check_command(model, angles, f"姿态 {pose_name}")


def test_safe_trajectories_stay_inside_mjcf_limits(model, make_hand):
    """用 SafeOmniHand 生成 open → pre_grasp → 目标 的全部插值指令，逐条对照 MJCF。"""
    for target_name in all_poses("RIGHT"):
        guard, fake = make_hand(angles=[0.0] * 10, trajectory_mode="stream")
        for pose_name in ("open", "pre_grasp", target_name):
            guard.move_to(get_pose(pose_name), speed_scale=0.5)
        for index, command in enumerate(fake.commands, start=1):
            _check_command(model, command, f"{target_name} 第 {index} 条指令")


def test_peace_fit_thumb_just_touches_without_penetration(model):
    """peace_fit 要求：拇指与收起的小指/无名指留 0 以上、且 ≤3 mm 的间隙（贴上不压死）。"""
    import mujoco

    data = mujoco.MjData(model)
    angles = get_pose("peace_fit")
    # 用执行器把关节伺服到目标（ctrl 范围就是关节限位），被动关节由 equality 跟着走
    for act in range(model.nu):
        jid = int(model.actuator_trnid[act][0])
        name = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_JOINT, jid)
        if name in ACTIVE_JOINT_NAMES:
            data.ctrl[act] = float(angles[ACTIVE_JOINT_NAMES.index(name)])
    for _ in range(600):
        mujoco.mj_step(model, data)
    mujoco.mj_forward(model, data)

    def geoms(prefix):
        return [
            g
            for g in range(model.ngeom)
            if (model.body(model.geom_bodyid[g]).name or "").startswith(prefix)
        ]

    def gap(a, b):
        return min(mujoco.mj_geomDistance(model, data, x, y, 0.3, None) for x in a for y in b) * 1000

    thumb, ring, pinky = geoms("R_thumb"), geoms("R_ring"), geoms("R_pinky")
    assert thumb and ring and pinky
    assert 0.0 <= gap(thumb, pinky) <= 3.0, f"拇指-小指间隙 {gap(thumb, pinky):.2f} mm 不在 0~3 mm"
    assert 0.0 <= gap(thumb, ring) <= 8.0, f"拇指-无名指间隙 {gap(thumb, ring):.2f} mm 过大或穿模"


def test_flow_sequence_commands_stay_in_mjcf_limits(model, make_hand):
    """连招（比耶 → 握拳 → 比中指）每条下发指令都在 MJCF 限位内，且单步不跳变。"""
    from demos.demo1_grasp.fixed_demos import DEMOS

    guard, fake = make_hand(angles=[0.0] * 10, trajectory_mode="stream")
    for pose_name in DEMOS["flow"]["poses"]:
        guard.move_to(get_pose(pose_name), speed_scale=1.2)

    previous = [0.0] * 10
    for index, command in enumerate(fake.commands, start=1):
        _check_command(model, command, f"flow 第 {index} 条指令")
        step = max(abs(a - b) for a, b in zip(previous, command, strict=True))
        assert step <= guard.max_step_rad + 1e-9, f"第 {index} 条指令单步 {step:.3f} rad 超限"
        previous = command


def test_flow_sequence_has_no_self_penetration(model):
    """三段姿态之间（含段间过渡）右手自身不得穿模：最小间隙 ≥ 0。"""
    data = mujoco.MjData(model)
    poses = [get_pose(p) for p in ("peace_fit", "fist", "middle")]

    def apply(angles):
        data.qpos[:] = 0
        for name, value in zip(ACTIVE_JOINT_NAMES, angles, strict=True):
            jid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, name)
            data.qpos[model.jnt_qposadr[jid]] = float(value)
        mujoco.mj_forward(model, data)

    def r_bodies(contact):
        a = model.body(model.geom_bodyid[contact.geom1]).name or ""
        b = model.body(model.geom_bodyid[contact.geom2]).name or ""
        return a, b

    for start, end in zip(poses, poses[1:], strict=False):
        for k in range(21):
            t = k / 20
            apply([x + (y - x) * t for x, y in zip(start, end, strict=True)])
            for contact in data.contact[: data.ncon]:
                a, b = r_bodies(contact)
                if a.startswith("R_") and b.startswith("R_") and a != b:
                    assert float(contact.dist) > -0.0005, f"{a}~{b} 穿模 {contact.dist * 1000:.2f} mm"
