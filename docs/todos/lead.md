# 待办：负责人

> 只改自己的文件，避免冲突。更新日期：2026-12-11。

## 开工前（12.11–12.13）

- [ ] 在 GitHub 仓库设置里开启 `main` 分支保护：Require pull request before merging
- [ ] 邀请 高源、冯连鹏 为 collaborator（或让他们 fork）
- [ ] 把 DSH 的模型/API Key 私下发给两人（不要进仓库、不要发群）
- [ ] 打印《第一次上机安全检查清单》（docs/onboarding.md 第 9 节）贴到工位
- [ ] 确认硬件到货：24 V 稳压电源、CAN-FD 适配器、USB 相机、50 N 推拉力计、测试道具

## 12.14–12.15：环境日

- [ ] 周一 10 分钟站会：明确"只推进 Demo 1，Demo 2/3 暂停"
- [ ] 盯两人跑通 `./scripts/self_check.sh` 和 `pytest`
- [ ] 解决环境问题（WSL/VS Code/DSH/SDK 安装）
- [ ] 确认 GitHub 分支保护与 collaborator

## 硬件到货后

- [ ] 评审 `core_sdk/` 安全封装（限位、限速、open_pose）
- [ ] 陪高源第一次上电 + `check_hardware.py`，记录触觉数量
- [ ] 看冯连鹏的关节映射表，确认与真机一致后再允许上机
- [ ] Demo 1 验收时用 `analyze_results.py --plot` 看数据，不靠口头汇报

## 持续

- [ ] 每天看一次 PR 队列，按 `docs/GIT_WORKFLOW.md` 的流程合并
- [ ] CI 稳定后在规则集里勾上 `test (3.10)` / `test (3.12)` 状态检查
- [ ] 每周五验收并合并 PR
- [ ] 每周更新 docs/README.md 的"本周待办"
- [ ] 第 5 周安排陌生人复现验收（找没参与的同学按文档独立跑一遍）
- [ ] 守住三条红线：限位不越界、限速不放大、1.50 A 不松口
