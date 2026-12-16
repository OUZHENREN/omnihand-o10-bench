# 待办：负责人

> 更新：2026-12-16。分支 `dev/lead`；统筹 `core_sdk/`、`config/`、`docs/`、`.github/` 与里程碑合并。

## 本周（12.17–12.21，参考节奏）

- [x] 环境收尾：`libosmesa6`/`mesa-utils`、`MUJOCO_GL=egl`、免密（setcap + udev）
- [x] 仓库基建：`.gitattributes`、`.github/CODEOWNERS`（已填两位师弟账号）、PR/Issue 模板
- [x] 脚本：`bootstrap.sh`、`setup_workstation.sh`、`setup_permissions.sh`、`export_env.sh`、`fetch_sdk.sh`
- [x] 文档：`handover.md`、`faq.md`、`sim_setup_wsl.md`、`tech_stack.md`、`kickoff.md`
- [x] 建分支与协作者：`dev/gaoyuan`、`dev/fenglianpeng` 已对齐 `main`，`@HO0633` / `@triste3041` 已加入
- [x] `protect-main` 规则集配置：仅 Admin 可直推，协作者禁推且 PR 须审批 + CI 通过
- [x] 挂 Release：`v0.2.0` 已附 SDK 离线 zip 与 `requirements-lock.txt`
- [ ] 打印「上机安全检查清单」+ 棋盘格标定板（`print/` 下 A4 9×6 25 mm）
- [ ] 协助高源与冯连鹏首日新机环境跑通与首次 `dev/*` 推送

## 每周固定

- [ ] 周一 10 分钟站会：确认本周交付物与卡点
- [ ] 周五里程碑核对：审阅 `dev/gaoyuan` 与 `dev/fenglianpeng` 进展，达标后合入 `main` 并同步回开发分支
- [ ] 检查 CI 是否全绿；坏了两小时内修
- [ ] 阶段推进时更新 `docs/manifest.yaml` 并跑 `python3 scripts/doc_index.py --write`

## 安全与验收

- [ ] 守住三条：限位不越界、限速不放大、**1.50 A 不松口**
- [ ] 每周五用 `analyze_results.py --plot` 看数据，不听口头汇报
- [ ] 1.11 前组织 2 次彩排 + 收齐视频/报告
