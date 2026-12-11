# MuJoCo 仿真对齐目录（主力 B主责）

## 本周目标（12.11 – 12.13）
1. 先运行根目录 `./scripts/setup_env.sh`（会自动把官方 URDF 拉到 `third_party/agilink_omnihand_description`）。
2. 在 Ubuntu 24.04 下导入 O10（10 主动 + 6 被动自由度）模型到 MuJoCo。
3. 核对并输出《真机与 MuJoCo 关节 ID / 角度映射表》，确认所有关节正负方向与限位一致后再上真机。
