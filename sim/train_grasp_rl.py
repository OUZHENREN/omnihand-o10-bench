#!/usr/bin/env python3
"""最小抓取 RL 短训验证：搭 PPO 在 GraspHoldEnv 上跑一小段，看能不能训起来。

用法：
    python3 sim/train_grasp_rl.py --steps 512
    python3 sim/train_grasp_rl.py --object 积木 --steps 2048
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))


def main() -> int:
    parser = argparse.ArgumentParser(description="最小抓取 RL 短训验证")
    parser.add_argument("--object", default="酸奶瓶")
    parser.add_argument("--steps", type=int, default=512)
    parser.add_argument("--eval-episodes", type=int, default=3)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()

    try:
        from stable_baselines3 import PPO
    except Exception as exc:  # noqa: BLE001
        print(f"❌ 需要 stable-baselines3：{exc}", file=sys.stderr)
        return 1

    from sim.grasp_rl_env import GraspHoldEnv, success_rate

    env = GraspHoldEnv(args.object)
    print(f"环境就绪：object={args.object} obs={env.observation_space.shape} act={env.action_space.shape}")

    base_rate = success_rate(env, None, episodes=args.eval_episodes)
    print(f"[训练前 / 随机策略] 接触且保持成功率 = {base_rate:.1%}")

    n_steps = max(32, min(256, args.steps // 4))
    model = PPO(
        "MlpPolicy",
        env,
        verbose=0,
        device="auto",
        n_steps=n_steps,
        batch_size=min(64, n_steps),
        seed=args.seed,
    )
    model.learn(total_timesteps=args.steps)

    trained_rate = success_rate(
        env, lambda obs: model.predict(obs, deterministic=True)[0], episodes=args.eval_episodes
    )
    print(f"[训练后 / PPO] 接触且保持成功率 = {trained_rate:.1%}")
    print(f"✅ 短训完成（{args.steps} 步）；这是冒烟验证，不等于学会抓取。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
