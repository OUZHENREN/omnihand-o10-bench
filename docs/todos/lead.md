# 待办：负责人

> 更新：2026-12-16。分支 `dev/lead`；只改 `docs/`、`core_sdk/`、`config/`、`.github/`。

## 本周（12.17–12.21）

- [x] 环境收尾：`libosmesa6`/`mesa-utils`、`MUJOCO_GL=egl`、免密（setcap + udev）
- [x] 仓库基建：`.gitattributes`、`.github/CODEOWNERS`、PR/Issue 模板
- [x] 脚本：`bootstrap.sh`、`setup_workstation.sh`、`setup_permissions.sh`、`export_env.sh`、`fetch_sdk.sh`
- [x] 文档：`handover.md`、`faq.md`、`sim_setup_wsl.md`、`tech_stack.md`
- [ ] 建分支：`dev/gaoyuan`、`dev/fenglianpeng`、`dev/integration`（GitHub 网页 + 本地）
- [ ] 合 `dev/lead` → `main`（PR，44+ 提交）
- [ ] GitHub 网页：邀请两位 collaborator；给 `main` 勾必需状态检查 `test (3.10)`/`test (3.12)`
- [ ] 决定仓库 public → private（含真实姓名/学校/序列号）
- [ ] 挂 Release：SDK 离线 zip + `requirements-lock.txt`
- [ ] 陪两位各完成第一次 PR（选一个小改动练流程）
- [ ] 打印「上机安全检查清单」+ 棋盘格标定板（A4 9×6 25 mm）

## 每周固定

- [ ] 周一 10 分钟站会：确认本周验收点
- [ ] 周五：看 `dev/integration`，挑着合 `main`（squash），打 tag
- [ ] 检查 CI 是否全绿；坏了两小时内修
- [ ] 更新 `docs/README.md` 的本周待办

## 安全与验收

- [ ] 守住三条：限位不越界、限速不放大、**1.50 A 不松口**
- [ ] 每周五用 `analyze_results.py --plot` 看数据，不听口头汇报
- [ ] 1.11 前组织 2 次彩排 + 收齐视频/报告
