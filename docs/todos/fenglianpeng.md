# 待办：冯连鹏（真机 14:00–18:00，其余时间仿真）

> 更新：2026-12-16。分支 `dev/fenglianpeng`；主责 `sim/` 与 Demo 3。

## W1 12.17–12.21：仿真环境

- [ ] `./scripts/bootstrap.sh --role sim`
- [ ] 确认 `MUJOCO_GL=egl`：`python3 sim/load_model.py` 通过
- [ ] 跑 `python3 sim/train_smoke.py`（PPO 32 步）通过
- [ ] 有 GPU 的话装 CUDA 版 torch，`torch.cuda.is_available()` 为 True
- [ ] 核对关节映射表：MuJoCo 关节 ↔ `core_sdk/limits.py` ↔ 真机读回顺序
- [ ] 第一次 PR 演练

## W2 12.22–12.28：Demo 3 场景

- [ ] `sim/demo3/` 下搭"手内转棱柱"场景（物体 + 奖励 + 指标）
- [ ] 先用**脚本策略**（正弦/步态）转起来 **≥30°**
- [ ] 输出指标：转动角度、掉落次数、用时

## W3 12.29–01.04：训练到 ≥90°

- [ ] 脚本策略调参 → 不行再上 PPO
- [ ] 目标：仿真稳定转 **≥90°**（Demo 3 达标线）
- [ ] 导出 sim2real 参数（质量、摩擦、阻尼）与真机对齐清单

## W4 01.05–01.11：真机验证

- [ ] 14–18 段与高源共用真机，做 Demo 3 位置级验证
- [ ] 写仿真章节进验收报告

## 注意

- [ ] 训练产物放 `logs/`、模型放 `models/`，大文件不进仓库
- [ ] 不改 `config/o10_config.yaml` 的安全参数
