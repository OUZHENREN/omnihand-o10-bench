# 文档导航

> 唯一入口。更新：**2026-12-11**。
> 本仓库与 CS625 项目相互独立，环境、配置、数据不要混用。

## 先看这几份（按顺序）

| 顺序 | 文档 | 什么时候看 |
| :--- | :--- | :--- |
| 0 | **[开工手册](kickoff.md)** | **两位师弟先看这份**：第一天 3 步、第一周任务、常用命令、安全红线 |
| 0.5 | [新人入门](onboarding.md) | 从零装 WSL、VS Code、DSH（已装好可跳过） |
| 1 | [官方资料与模型](official.md) | 查手册、SDK 文档、URDF/MuJoCo 模型 |
| 2 | [安装官方 SDK](sdk_install.md) | 下载 v1.1.13 发布包、装 Python 包、配置 udev |
| 2.5 | [开源复用指南](open_source.md) | 动手前先查：官方 demo、可拉取的开源仓库、复用规则 |
| 3 | [Demo 讲解与分工](demos.md) | 知道自己这周做什么、交付什么、怎么验收 |
| 4 | [上机就绪清单](readiness.md) | 正式开机前逐项勾 |
| 4.5 | [**首次上电与接线**](first_power_on.md) | **第一次通电照这个做**：接线、限流、看电流、软件自检；**附录 C 是队友复现清单** |
| 5 | [工作日志规范](worklogs/README.md) | 每天收工前 5 分钟写一条 |
| 5 | [安全审计](safety_audit.md) | 演示前必读：23 项风险、检查清单、值守要求 |
| 5.5 | [抓取力控](grasp_control.md) | 电流/接触判定、标定流程、1.50 A 实测表 |
| 5.6 | [交接单](handover.md) / [常见坑](faq.md) | 新机器 5 步跑起来；12 个高频问题 |
| 5.7 | [仿真环境（WSL）](sim_setup_wsl.md) / [技术栈](tech_stack.md) | MuJoCo+RL 安装；Python vs C++ 结论 |
| 6 | [根目录 README](../README.md) | 安全红线与快速上手命令 |

## 待办：每人一份，避免冲突

> **正式工作从 2026-12-14（周一）开始**；12.11–12.13 准备期，**12.14–12.15 两天只做环境**。

| 谁 | 待办文件 |
| :--- | :--- |
| 负责人 | [todos/lead.md](todos/lead.md) |
| 高源 | [todos/gaoyuan.md](todos/gaoyuan.md) |
| 冯连鹏 | [todos/fenglianpeng.md](todos/fenglianpeng.md) |

**只改自己的那份**；`README.md`、`docs/README.md`、`docs/demos.md` 由负责人统一改。
分支与冲突处理见 [GIT_WORKFLOW.md](GIT_WORKFLOW.md)。

## 同步到 Obsidian（可选）

```bash
./scripts/sync_obsidian.sh
```

只同步 **工作日志** 和 **4 份规划文档** 到 `H:\\...\\06_omnihand灵巧手开发`。
仓库文档请直接用 VS Code 看（`Ctrl+Shift+V` 预览），不要往 Obsidian 里搬。

## 三条硬规则

1. 开发只在 **WSL 的 `~/omnihand-o10-bench`** 里做，不要在 `/mnt/e`（Windows 盘）里建 venv、跑 git、跑实验。
2. 每天收工：`python3 scripts/open_pose.py` → 断电 → `git push` → 群里打卡。
3. 文档用中文，文件名用英文小写；改完文档顺手更新本页链接。
