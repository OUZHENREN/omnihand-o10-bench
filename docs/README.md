# 文档导航

> 唯一入口。更新：**2026-12-11**。
> 本仓库与 CS625 项目相互独立，环境、配置、数据不要混用。

## 先看这几份（按顺序）

| 顺序 | 文档 | 什么时候看 |
| :--- | :--- | :--- |
| 0 | [新人入门](onboarding.md) | 第一次上手：装 WSL、VS Code、DSH、Obsidian，跑通环境 |
| 1 | [官方资料与模型](official.md) | 查手册、SDK 文档、URDF/MuJoCo 模型、可借鉴的开源仓库 |
| 2 | [Demo 讲解与分工](demos.md) | 知道自己这周做什么、交付什么、怎么验收 |
| 3 | [工作日志规范](worklogs/README.md) | 每天收工前 5 分钟写一条 |
| 4 | [根目录 README](../README.md) | 安全红线与快速上手命令 |

## 待办：每人一份，避免冲突

> **正式工作从 2026-12-14（周一）开始**；12.11–12.13 只做环境准备。

| 谁 | 待办文件 |
| :--- | :--- |
| 负责人 | [todos/lead.md](todos/lead.md) |
| 高源 | [todos/gaoyuan.md](todos/gaoyuan.md) |
| 冯连鹏 | [todos/fenglianpeng.md](todos/fenglianpeng.md) |

**只改自己的那份**；`README.md`、`docs/README.md`、`docs/demos.md` 由负责人统一改。
分支与冲突处理见 [GIT_WORKFLOW.md](GIT_WORKFLOW.md)。

## 三条硬规则

1. 开发只在 **WSL 的 `~/omnihand-o10-bench`** 里做，不要在 `/mnt/e`（Windows 盘）里建 venv、跑 git、跑实验。
2. 每天收工：`python3 scripts/open_pose.py` → 断电 → `git push` → 群里打卡。
3. 文档用中文，文件名用英文小写；改完文档顺手更新本页链接。
