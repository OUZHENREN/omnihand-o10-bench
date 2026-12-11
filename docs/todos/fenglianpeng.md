# 待办：冯连鹏（主力 B，下午真机）

> 只改自己的文件，避免冲突。更新日期：2026-12-11。
> 分支：`dev/fenglianpeng`；主责：MuJoCo 仿真对齐、关节映射、Demo 3。

## 准备期（12.11–12.13）

- [ ] 按 `docs/onboarding.md` 装好 WSL + VS Code + DSH + Obsidian
- [ ] `git clone` 仓库到 WSL 家目录，跑通 `./scripts/setup_env.sh` 和 `pytest`
- [ ] 确认本机 MuJoCo 能加载 `assets/omnihand_description/mjcf/omnihand_right.xml`

## 第 1 周（12.14–12.20）

- [ ] MuJoCo 加载右手模型，确认 16 个关节（10 主动 + 6 被动）
- [ ] 输出《真机 ↔ MuJoCo 关节 ID / 方向 / 限位映射表》→ 交给高源核对
- [ ] 场景里加桌面，确认手能自然放置
- [ ] 写一条工作日志到 `docs/worklogs/2026-12/`

## 第 2 周（12.21–12.27）

- [ ] 加棱柱刚体与接触参数，手指能稳定碰到物体
- [ ] 开环轨迹：仿真里让棱柱转起来（不要求连续）

## 第 3–4 周

- [ ] 闭环/规则控制，仿真内连续转 3 圈
- [ ] sim2real：真机 90° → 180° → 连续，记录失败模式
- [ ] 把《关节映射表》和仿真场景推到仓库

## 安全自查

- [ ] 仿真结果先上真机前，必须过 `python3 sim/urdf_check.py`
- [ ] 真机动作只用 `SafeOmniHand`，限速参数不得私改
- [ ] 离场：`open_pose.py` → 断电 → `git push` → 群打卡
