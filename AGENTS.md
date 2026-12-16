# AGENTS.md — 项目约定（AI 助手与协作者都要遵守）

> 优先级高于个人习惯。改代码前先读本文件。

## 1. 当前范围

- **主线 Demo 1**（多形态物体抓取 + 抗扰动）：高源，真机 09:00–13:00。
- **Demo 2**（视觉 / AprilTag）：负责人，W3（12.29 起）上机。
- **Demo 3**（手内转棱柱）：冯连鹏，仿真为主（14:00–18:00 可用真机）；**仿真转 ≥90° 即达标**，真机演示加分。
- Demo 4（拧螺母）年后。
- 冻结范围外的东西：不要顺手重构、不要加新依赖、不要动 `assets/`。

## 2. 不要重复造轮子（硬性）

写新功能前，按顺序查：

1. 官方 SDK demo：`third_party/omnihand_sdk/linux/x64/python/demo/omnihand_2025/`
2. [docs/open_source.md](docs/open_source.md) 里的开源仓库（`./scripts/fetch_references.sh` 拉到 `references/`）
3. 本仓库已有的 `core_sdk/` 封装

规则：

- 复制代码必须标出处（仓库/路径/commit 或日期），改动处写清楚。
- **不整包拷贝**第三方仓库或模型。
- 许可证先确认：官方 SDK 是 Mulan PSL v2，`assets/omnihand_description` 是 Apache-2.0，其余看各自 LICENSE。
- 通信协议、关节换算、混控这类底层，只复用不重写。

## 3. 安全红线

- 真机指令一律经 `core_sdk.SafeOmniHand`，禁止直接操作底层 `omnihand` 对象。
- 不得私自调大 `config/o10_config.yaml` 里的限速/限幅参数。
- 首次上机：24 V、限流 **1.50 A**、底座固定、手部无人。
- `assets/` 是官方模型快照，只读；升级走 `assets/omnihand_description/UPSTREAM.md`。

## 4. 工程规则

- 开发只在 **WSL 的 `~/omnihand-o10-bench`**；不要用 `/mnt/c|d|e` 里的副本。
- 分支：每人一条 `dev/<名字>`；**本地随便 commit，远程只在"一块功能做完"时推**；`main` 只在里程碑（验收/周五/演示前）合并一次。详见 `docs/GIT_WORKFLOW.md`。
- 提交前必须通过：`ruff check .`、`pytest`；改了文档再跑 `python3 scripts/check_md_links.py`。
- 新功能配测试；测试不需要真机（用 fake hand）。
- 工作日志：**一天一篇**（`docs/worklogs/YYYY-MM/YYYY-MM-DD_WORKLOG_<主题>.md`），按时间分节；只有完全无关的事才另起文件。
- 文档用中文，文件名用英文小写。

## 5. 常用命令

```bash
./scripts/self_check.sh                  # 环境体检
ruff check . && pytest                   # 提交前检查
python3 scripts/check_md_links.py        # 文档链接
python3 sim/urdf_check.py                # URDF 与限位一致性
python3 demos/demo1_grasp/grasp_demo.py --object 海绵块   # dry-run
./scripts/sync_obsidian.sh               # 同步日志到 Obsidian
```
