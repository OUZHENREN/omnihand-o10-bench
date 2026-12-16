#!/usr/bin/env python3
"""仿真训练冒烟：MuJoCo(O10) + Gymnasium + Stable-Baselines3，一次跑通证明链路可用。

不追求收敛，只看"能不能训练"。默认 PPO 32 步，约 5–15 秒（CPU）。

用法：
    python3 sim/train_smoke.py            # 默认 32 步
    python3 sim/train_smoke.py --steps 256
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

import gymnasium as gym  # noqa: E402
import mujoco  # noqa: E402
import numpy as np  # noqa: E402
from gymnasium import spaces  # noqa: E402

SCENE = REPO_ROOT / "assets" / "omnihand_description" / "mjcf" / "scene.xml"
# 右手 10 个主动关节的 qpos 索引（与 core_sdk.limits 顺序一致）
ACTIVE = [
    "R_thumb_roll_joint", "R_thumb_abad_joint", "R_thumb_mcp_joint",
    "R_index_abad_joint", "R_index_pip_joint", "R_middle_pip_joint",
    "R_ring_abad_joint", "R_ring_pip_joint", "R_pinky_abad_joint", "R_pinky_pip_joint",
]


class HandReachEnv(gym.Env):
    """最小环境：把 10 个主动关节推到随机目标角（纯仿真，不接真机）。"""

    metadata = {"render_modes": []}

    def __init__(self) -> None:
        self.model = mujoco.MjModel.from_xml_path(str(SCENE))
        self.data = mujoco.MjData(self.model)
        self.idx = [
            self.model.jnt_qposadr[mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_JOINT, n)]
            for n in ACTIVE
        ]
        lo = np.array([self.model.jnt_range[mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_JOINT, n)][0] for n in ACTIVE])
        hi = np.array([self.model.jnt_range[mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_JOINT, n)][1] for n in ACTIVE])
        self.lo, self.hi = lo, hi
        self.action_space = spaces.Box(low=-0.05, high=0.05, shape=(10,), dtype=np.float32)
        self.observation_space = spaces.Box(low=-np.inf, high=np.inf, shape=(20,), dtype=np.float32)
        self.target = np.zeros(10, dtype=np.float64)

    def _obs(self) -> np.ndarray:
        q = np.array([self.data.qpos[i] for i in self.idx])
        return np.concatenate([q, self.target]).astype(np.float32)

    def reset(self, *, seed=None, options=None):
        super().reset(seed=seed)
        mujoco.mj_resetData(self.model, self.data)
        self.target = self.np_random.uniform(self.lo, self.hi)
        mujoco.mj_forward(self.model, self.data)
        return self._obs(), {}

    def step(self, action):
        q = np.array([self.data.qpos[i] for i in self.idx])
        q = np.clip(q + action, self.lo, self.hi)
        for i, value in zip(self.idx, q, strict=True):
            self.data.qpos[i] = value
        mujoco.mj_forward(self.model, self.data)
        error = float(np.linalg.norm(q - self.target))
        reward = -error
        terminated = error < 0.05
        return self._obs(), reward, terminated, False, {"error": error}


def main() -> int:
    parser = argparse.ArgumentParser(description="仿真训练冒烟")
    parser.add_argument("--steps", type=int, default=32)
    args = parser.parse_args()

    from stable_baselines3 import PPO

    env = HandReachEnv()
    model = PPO("MlpPolicy", env, verbose=0, device="auto", n_steps=32, batch_size=32)
    started = time.monotonic()
    model.learn(total_timesteps=args.steps)
    elapsed = time.monotonic() - started
    obs, _ = env.reset()
    action, _ = model.predict(obs, deterministic=True)
    print(f"✅ PPO {args.steps} 步训练完成，用时 {elapsed:.1f}s，obs={obs.shape}，action={np.round(action, 3)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
