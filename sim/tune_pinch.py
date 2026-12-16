#!/usr/bin/env python3
"""在 MuJoCo 模型里搜索「食指 + 拇指指腹贴合」的姿态参数。

被动关节的联动关系取自 MJCF 的 <equality>（与真机连杆一致）：
  thumb_pip = 1.33 * thumb_mcp
  thumb_dip = 1.846*m - 0.853*m² + 0.280*m³
  *_dip     = 2.192*p - 1.425*p² + 0.747*p³ - 0.167*p⁴

用法：
    python3 sim/tune_pinch.py            # 粗搜 + 细化，打印最优参数
    python3 sim/tune_pinch.py --top 5    # 打印前 5 组候选

输出可直接粘进 demos/demo1_grasp/poses.py 的 index_thumb_pinch。
"""

from __future__ import annotations

import argparse
import itertools
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

import mujoco  # noqa: E402
import numpy as np  # noqa: E402

SCENE = REPO_ROOT / "assets" / "omnihand_description" / "mjcf" / "scene.xml"

# 限位（右手，rad），与 core_sdk.limits 一致
LIMITS = {
    "thumb_roll": (0.0, 1.12),
    "thumb_abad": (-1.64, 0.05),
    "thumb_mcp": (0.0, 0.84),
    "index_abad": (-0.16, 0.0),
    "index_pip": (0.0, 1.48),
}


def thumb_pip(mcp: float) -> float:
    return 1.33 * mcp


def thumb_dip(mcp: float) -> float:
    return 1.846 * mcp - 0.853 * mcp**2 + 0.280 * mcp**3


def finger_dip(pip: float) -> float:
    return 2.192 * pip - 1.425 * pip**2 + 0.747 * pip**3 - 0.167 * pip**4


def build_model():
    return mujoco.MjModel.from_xml_path(str(SCENE))


def tip_distance(model, data, params: dict[str, float], open_others: float = 0.02) -> float:
    """设置 qpos，返回 食指指尖 与 拇指指尖 的欧氏距离（米）。"""
    q = np.zeros(model.nq)
    idx = lambda name: model.jnt_qposadr[mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, name)]  # noqa: E731
    q[idx("R_thumb_roll_joint")] = params["thumb_roll"]
    q[idx("R_thumb_abad_joint")] = params["thumb_abad"]
    q[idx("R_thumb_mcp_joint")] = params["thumb_mcp"]
    q[idx("R_thumb_pip_joint")] = thumb_pip(params["thumb_mcp"])
    q[idx("R_thumb_dip_joint")] = thumb_dip(params["thumb_mcp"])
    q[idx("R_index_abad_joint")] = params["index_abad"]
    q[idx("R_index_pip_joint")] = params["index_pip"]
    q[idx("R_index_dip_joint")] = finger_dip(params["index_pip"])
    q[idx("R_middle_pip_joint")] = open_others
    q[idx("R_middle_dip_joint")] = finger_dip(open_others)
    q[idx("R_ring_abad_joint")] = open_others
    q[idx("R_ring_pip_joint")] = open_others
    q[idx("R_ring_dip_joint")] = finger_dip(open_others)
    q[idx("R_pinky_abad_joint")] = open_others
    q[idx("R_pinky_pip_joint")] = open_others
    q[idx("R_pinky_dip_joint")] = finger_dip(open_others)
    data.qpos[:] = q
    mujoco.mj_forward(model, data)
    it = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "R_index_tip")
    tt = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "R_thumb_tip")
    return float(np.linalg.norm(data.xpos[it] - data.xpos[tt]))


def search(model, data, top: int = 3) -> list[tuple[float, dict[str, float]]]:
    def clamp(name, v):
        lo, hi = LIMITS[name]
        return max(lo, min(hi, v))

    results: list[tuple[float, dict[str, float]]] = []
    grid = {
        "thumb_roll": np.linspace(0.2, 1.1, 10),
        "thumb_abad": np.linspace(-1.55, -0.55, 11),
        "thumb_mcp": np.linspace(0.2, 0.84, 9),
        "index_abad": np.linspace(-0.16, 0.0, 5),
        "index_pip": np.linspace(0.6, 1.48, 12),
    }
    for combo in itertools.product(*grid.values()):
        params = {k: clamp(k, float(v)) for k, v in zip(grid, combo, strict=True)}
        results.append((tip_distance(model, data, params), params))

    # 局部细化：在最好的几组周围再做两轮小步搜索
    results.sort(key=lambda item: item[0])
    for _ in range(2):
        refined: list[tuple[float, dict[str, float]]] = []
        for _dist, base in results[:5]:
            for dr in (-0.05, 0.0, 0.05):
                for da in (-0.08, 0.0, 0.08):
                    for dm in (-0.05, 0.0, 0.05):
                        for di in (-0.05, 0.0, 0.05):
                            params = {
                                "thumb_roll": clamp("thumb_roll", base["thumb_roll"] + dr),
                                "thumb_abad": clamp("thumb_abad", base["thumb_abad"] + da),
                                "thumb_mcp": clamp("thumb_mcp", base["thumb_mcp"] + dm),
                                "index_abad": base["index_abad"],
                                "index_pip": clamp("index_pip", base["index_pip"] + di),
                            }
                            refined.append((tip_distance(model, data, params), params))
        results = sorted(refined, key=lambda item: item[0])
    return results[:top]


def main() -> int:
    parser = argparse.ArgumentParser(description="搜索食指+拇指贴合的关节角")
    parser.add_argument("--top", type=int, default=3)
    args = parser.parse_args()

    model = build_model()
    data = mujoco.MjData(model)
    best = search(model, data, top=args.top)

    print("候选（距离越小越好，单位 mm）：")
    for dist, params in best:
        pose = [
            params["thumb_roll"], params["thumb_abad"], params["thumb_mcp"],
            params["index_abad"], params["index_pip"],
            0.02, 0.02, 0.02, 0.02, 0.02,
        ]
        print(f"  {dist*1000:7.2f} mm  index_thumb_pinch = {[round(v, 3) for v in pose]}")
    print("\n把最接近 0 的那组粘进 demos/demo1_grasp/poses.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
