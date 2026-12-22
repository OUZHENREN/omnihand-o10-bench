"""最小抓取 RL 环境的形状/接口测试（需要 gymnasium + mujoco；不接真机）。"""

from __future__ import annotations

import pytest

pytest.importorskip("gymnasium")
pytest.importorskip("mujoco")

import numpy as np  # noqa: E402

from sim.grasp_rl_env import GraspHoldEnv  # noqa: E402


def test_env_reset_and_step_shapes():
    env = GraspHoldEnv("酸奶瓶", horizon=5)
    obs, info = env.reset(seed=0)
    assert obs.shape == (16,)
    assert isinstance(info, dict)
    obs2, reward, term, trunc, info2 = env.step(np.zeros(10, dtype=np.float32))
    assert obs2.shape == (16,)
    assert isinstance(reward, float)
    assert isinstance(term, bool) and isinstance(trunc, bool)
    assert "both_contact" in info2


def test_env_actions_are_clipped_to_limits():
    env = GraspHoldEnv("酸奶瓶", horizon=50)
    env.reset(seed=0)
    # 连续给最大动作，target 不应越界
    for _ in range(20):
        env.step(np.ones(10, dtype=np.float32))
    assert np.all(env.target <= env.hi + 1e-9)
    assert np.all(env.target >= env.lo - 1e-9)
