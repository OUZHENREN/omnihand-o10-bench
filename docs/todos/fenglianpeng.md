# 待办：冯连鹏（真机 14:00–18:00，其余时间仿真）

> 更新：2026-12-16。分支 `dev/fenglianpeng`；主责 `sim/` 与 `demos/demo3_inhand_prism/`。

## W1（12.17–12.21，参考节奏）：仿真环境与映射核验

- [ ] `./scripts/bootstrap.sh --role sim` → `source .venv/bin/activate` → `./scripts/self_check.sh`
- [ ] 确认 `MUJOCO_GL=egl`：`python3 sim/load_model.py` 打印 `nq=32 nu=20`
- [ ] 跑 `python3 sim/train_smoke.py`（PPO 32 步）通过
- [ ] RTX 5060 确认已装 CUDA 12.8 版 torch（`cu128`），`torch.cuda.is_available()` 为 True
- [ ] 对照 `sim/JOINT_MAPPING.md` 完成 MuJoCo 侧并排截图验证
- [ ] 在 `dev/fenglianpeng` 跑通一次本地 commit + `ruff check . && pytest` + `git push origin dev/fenglianpeng`

## W2（12.22–12.28，参考节奏）：Demo 3 场景搭建

- [ ] `sim/demo3/` 下搭"手内转棱柱"场景（物体 + 奖励 + 指标）
- [ ] 先用**脚本策略**（正弦/步态）转起来 **≥30°**
- [ ] 输出指标：转动角度、掉落次数、用时

## W3（12.29–01.04，参考节奏）：训练到 ≥90°

- [ ] 脚本策略调参 → 不行再上 PPO
- [ ] 目标：仿真稳定转 **≥90°**（Demo 3 达标线）
- [ ] 导出 sim2real 参数（质量、摩擦、阻尼）与真机对齐清单

## W4（01.05–01.11，参考节奏）：真机验证与总结

- [ ] 14:00–18:00 时段与高源共用真机，做 Demo 3 位置级验证（加分项）
- [ ] 写仿真章节进验收报告

## 注意

- [ ] 训练产物放 `logs/`，大文件（模型权重、录屏）不进仓库，放群文件或 Release
- [ ] 不改 `config/o10_config.yaml` 的安全参数
- [ ] 本地随时 commit 存档，一块功能稳定后再 `git push origin dev/fenglianpeng`
