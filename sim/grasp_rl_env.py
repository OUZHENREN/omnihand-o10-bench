"""最小抓取 RL 环境（Demo 1 仿真先行探路，非最终策略）。

任务：把物体夹住并保持在掌前的目标位置。
- 观测：10 个主动关节角 + 物体相对掌心位置(3) + 物体速度(3) = 16 维
- 动作：10 个关节目标角增量（[-1,1] × 0.15 rad），走位置执行器
- 奖励：拇指+食指同时接触 + 物体靠近保持点 − 物体速度 − 动作幅度
- 默认 `fixed_object=True`：物体被"夹具"固定（每步钉在保持点），只考察"闭合策略能否夹住"；
  `fixed_object=False` 时物体自由、可做动态撒手测试

这是给"能不能训起来"的冒烟环境，不是能上真机的策略；摩擦/质量/电流均未建模。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

import numpy as np  # noqa: E402

try:
    import gymnasium as gym
    import mujoco
    from gymnasium import spaces
except Exception:  # noqa: BLE001
    gym = None
    mujoco = None
    spaces = None

from demos.demo1_grasp.poses import get_pose  # noqa: E402
from sim.demo1_grasp_screen import (  # noqa: E402
    ACTIVE,
    OBJECTS,
    _jnt,
    anchor_axis,
    build_model,
    set_object_pos,
)


class GraspHoldEnv(gym.Env if gym else object):
    """把物体夹住并保持的最小环境。"""

    metadata = {"render_modes": []}

    def __init__(self, object_name: str = "酸奶瓶", horizon: int = 100, substeps: int = 10, fixed_object: bool = True):
        if gym is None or mujoco is None:
            raise RuntimeError("需要 gymnasium + mujoco")
        super().__init__()
        self.object_name = object_name
        self.obj = OBJECTS[object_name]
        self.horizon = int(horizon)
        self.substeps = int(substeps)
        self.fixed_object = bool(fixed_object)

        self.model = build_model(self.obj)
        self.data = mujoco.MjData(self.model)
        self.obj_gid = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_GEOM, "obj")
        self.obj_bid = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_BODY, "obj")
        self.palm_bid = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_BODY, "R_palm")
        self.obj_free = _jnt(self.model, "obj_free")
        self.quat = self.obj.get("quat", (1.0, 0.0, 0.0, 0.0))

        self.act_ids = [
            i
            for i in range(self.model.nu)
            if (mujoco.mj_id2name(self.model, mujoco.mjtObj.mjOBJ_ACTUATOR, i) or "").startswith(
                "R_"
            )
        ]
        # 动作 -> 关节（保证与 ACTIVE 顺序一致）
        name2act = {
            (mujoco.mj_id2name(self.model, mujoco.mjtObj.mjOBJ_ACTUATOR, i) or ""): i
            for i in self.act_ids
        }
        self.act_for_joint = [name2act[f"{jn[:-len('_joint')]}_actuator"] for jn in ACTIVE]
        self.qadr = [_jnt(self.model, jn) for jn in ACTIVE]
        self.lo = np.array(
            [
                self.model.jnt_range[
                    mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_JOINT, jn)
                ][0]
                for jn in ACTIVE
            ]
        )
        self.hi = np.array(
            [
                self.model.jnt_range[
                    mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_JOINT, jn)
                ][1]
                for jn in ACTIVE
            ]
        )
        self.base = get_pose("index_thumb_pinch")
        self.action_space = spaces.Box(-1.0, 1.0, shape=(10,), dtype=np.float32)
        self.observation_space = spaces.Box(-np.inf, np.inf, shape=(16,), dtype=np.float32)
        self.target = np.zeros(10)
        self.hold = np.zeros(3)
        self.steps = 0
        # 用姿态筛选（sim/demo1_grasp_candidates.json）给出的实际摆放点作为默认保持点
        self.nominal: np.ndarray | None = None
        cand_file = REPO_ROOT / "sim" / "demo1_grasp_candidates.json"
        if cand_file.exists():
            try:
                for row in json.loads(cand_file.read_text(encoding="utf-8")):
                    if row.get("object") == object_name and "center" in row:
                        self.nominal = np.array(row["center"], dtype=float)
                        break
            except Exception:  # noqa: BLE001
                self.nominal = None

    # ---------------------------------------------------------------- helpers
    def _apply_pose(self, scale: float) -> None:
        from sim.demo1_grasp_screen import finger_dip, thumb_dip, thumb_pip

        q = self.data.qpos
        for k, jn in enumerate(ACTIVE):
            _ = jn
            q[self.qadr[k]] = float(self.base[k]) * scale
        # 被动关节按 polycoef 联动
        for fing in ("index", "middle", "ring", "pinky"):
            pip = q[_jnt(self.model, f"R_{fing}_pip_joint")]
            q[_jnt(self.model, f"R_{fing}_dip_joint")] = finger_dip(pip)
        mcp = q[_jnt(self.model, "R_thumb_mcp_joint")]
        q[_jnt(self.model, "R_thumb_pip_joint")] = thumb_pip(mcp)
        q[_jnt(self.model, "R_thumb_dip_joint")] = thumb_dip(mcp)

    def _obs(self) -> np.ndarray:
        q = np.array([self.data.qpos[a] for a in self.qadr], dtype=float)
        palm = np.array(self.data.xpos[self.palm_bid], dtype=float)
        obj = self.data.qpos[self.obj_free : self.obj_free + 3]
        vel = self.data.qvel[self.obj_free : self.obj_free + 3]
        return np.concatenate([q, obj - palm, vel]).astype(np.float32)

    def _contacts(self) -> tuple[int, int]:
        t = i = 0
        for g1, g2 in zip(self.data.contact.geom1, self.data.contact.geom2, strict=True):
            if g1 != self.obj_gid and g2 != self.obj_gid:
                continue
            hg = g2 if g1 == self.obj_gid else g1
            bname = mujoco.mj_id2name(
                self.model, mujoco.mjtObj.mjOBJ_BODY, int(self.model.geom_bodyid[hg])
            ) or ""
            if "R_thumb" in bname:
                t += 1
            elif "R_index" in bname:
                i += 1
        return t, i

    # ------------------------------------------------------------------ gym
    def reset(self, *, seed=None, options=None):
        super().reset(seed=seed)
        mujoco.mj_resetData(self.model, self.data)
        self.data.qpos[:] = 0.0
        self._apply_pose(0.0)  # 张开
        mujoco.mj_forward(self.model, self.data)
        if self.nominal is not None:
            nominal = self.nominal
        else:
            nominal, _axis = anchor_axis(self.model, self.data, "pinch", self.base, 0.5, self.obj)
        rng = self.np_random
        self.hold = nominal + rng.uniform(-0.0005, 0.0005, size=3)
        set_object_pos(self.model, self.data, self.hold, self.quat)
        self.model.body_gravcomp[self.obj_bid] = 1.0  # 回合内无重力
        self.target = np.zeros(10)
        for a in self.act_for_joint:
            self.data.ctrl[a] = 0.0
        mujoco.mj_forward(self.model, self.data)
        self.steps = 0
        return self._obs(), {}

    def step(self, action):
        action = np.asarray(action, dtype=float)
        self.target = np.clip(self.target + action * 0.15, self.lo, self.hi)
        for k, a in enumerate(self.act_for_joint):
            self.data.ctrl[a] = self.target[k]
        for _ in range(self.substeps):
            mujoco.mj_step(self.model, self.data)
            if self.fixed_object:  # 物体被夹具固定：只考察"闭合接触"策略
                self.data.qpos[self.obj_free : self.obj_free + 3] = self.hold
                self.data.qpos[self.obj_free + 3 : self.obj_free + 7] = self.quat
                self.data.qvel[self.obj_free : self.obj_free + 6] = 0.0
                mujoco.mj_forward(self.model, self.data)
        obj = self.data.qpos[self.obj_free : self.obj_free + 3]
        vel = self.data.qvel[self.obj_free : self.obj_free + 3]
        t, i = self._contacts()
        both = 1.0 if (t >= 1 and i >= 1) else 0.0
        dist = float(np.linalg.norm(obj - self.hold))
        reward = 0.5 * both - 2.0 * dist - 0.5 * float(np.linalg.norm(vel)) - 0.02 * float(
            np.linalg.norm(action)
        )
        self.steps += 1
        terminated = dist > 0.06  # 物体被挤出 / 没夹住
        truncated = self.steps >= self.horizon
        info = {"both_contact": bool(both), "dist": round(dist, 4), "thumb": t, "index": i}
        return self._obs(), float(reward), bool(terminated), bool(truncated), info


def success_rate(env: GraspHoldEnv, policy, episodes: int = 3) -> float:
    """跑若干回合，统计"拇指+食指接触且物体在 3cm 内"的步占比。"""
    good = total = 0
    for ep in range(episodes):
        obs, _ = env.reset(seed=ep)
        done = False
        while not done:
            act = policy(obs) if policy is not None else env.action_space.sample()
            obs, _r, term, trunc, info = env.step(act)
            total += 1
            if info["both_contact"] and info["dist"] < 0.03:
                good += 1
            done = term or trunc
    return good / total if total else 0.0
