# MuJoCo 仿真对齐目录（主力 B 主责）

## 本周目标（12.11 – 12.13）
1. 先运行根目录 `./scripts/setup_env.sh`（会自动把官方 URDF 拉到 `third_party/agilink_omnihand_description`）。
2. 在 Ubuntu 24.04 下导入 O10（10 主动 + 6 被动自由度）模型到 MuJoCo。
3. 核对并输出《真机与 MuJoCo 关节 ID / 角度映射表》，确认所有关节正负方向与限位一致后再上真机。

## 已有工具：URDF 限位一致性校验
上真机前先跑（不需要 MuJoCo，纯标准库解析）：
```bash
python3 sim/urdf_check.py
```
它会：
- 统计 URDF 里的转动关节（应为 16 个：10 主动 + 6 被动）；
- 把 10 个主动关节的上下限与官方 API 限位表逐项对比（默认容差 0.02 rad）；
- 列出被动关节（`thumb_pip/dip`、`index/middle/ring/pinky_dip`），这些没有电机，SDK 不会单独读角度。

只要出现「缺少主动关节」或「限位不一致」，MuJoCo 里验证过的姿态上真机就可能撞限位，必须先查清楚。
