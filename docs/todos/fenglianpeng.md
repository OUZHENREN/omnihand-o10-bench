# 待办：冯连鹏（主力 B，下午真机）

> 只改自己的文件，避免冲突。更新日期：2026-12-11。
> 分支：`dev/fenglianpeng`；当前主责：MuJoCo 基线、关节映射表、**在仿真里复现 Demo 1 姿态**（Demo 3 暂停）。

## 12.14–12.15：只做环境

- [ ] 按 `docs/onboarding.md` 装好 WSL + VS Code + DSH + Obsidian
- [ ] `git clone` 到 WSL 家目录，`./scripts/setup_env.sh`，`pytest` 全过
- [ ] `./scripts/self_check.sh` 全绿
- [ ] `pip install -e ".[sim]"`，跑 `python3 sim/load_model.py`（本机有 MuJoCo 后）

## MuJoCo 基线（硬件到货前就能做）

- [ ] 加载 `assets/omnihand_description/mjcf/omnihand_right.xml`，确认 16 个关节（10 主动 + 6 被动）
- [ ] 填 `sim/JOINT_MAPPING.md`：关节名、qpos 地址、被动关节处理方式
- [ ] 在场景里加桌面，确认手能自然放置
- [ ] 把右手模型姿势截图发群，和高源约定同一组关节角对比

## 配合 Demo 1（仿真侧）

- [ ] 用 `demos/demo1_grasp/poses.py` 的四组姿态，在 MuJoCo 里复现
- [ ] 检查是否出现穿模、超限、指尖互撞
- [ ] 给高源一份"仿真可过、真机需注意"的清单

## 关节映射（真机到货后）

- [ ] 与高源一起核对 10 个主动关节的正负方向（`sim/JOINT_MAPPING.md` 填完提交）
- [ ] 用同一组关节角，MuJoCo 截图 + 真机照片并排存档

## Demo 3（暂停，不投入时间）

模型与加载器已就绪；Demo 1 验收通过、负责人评估后再启动。
启动条件：Demo 1 验收 + 仿真基线跑通 + 工期允许。

## 安全自查

- [ ] 仿真结果上真机前，必须过 `python3 sim/urdf_check.py`
- [ ] 真机动作只用 `SafeOmniHand`，限速参数不得私改
- [ ] 离场：`open_pose.py` → 断电 → `git push` → 群打卡
