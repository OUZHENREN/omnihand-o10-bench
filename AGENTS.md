# AGENTS.md — 项目约定（AI 助手与协作者都要遵守）

> 优先级高于个人习惯。改代码前先读本文件。

## 1. 当前范围与分工

- **Demo 1**（多形态物体抓取 + 抗扰动）：高源主责，真机 09:00–13:00。
- **Demo 2**（视觉 / AprilTag 引导抓取）：高源主责，Demo 1 稳定后顺接推进（参考节奏 W3 起上机）。
- **Demo 3**（手内转棱柱）：冯连鹏主责，仿真为主（14:00–18:00 可用真机）；**仿真转 ≥90° 即达标**，真机演示加分。
- **Demo 4**（拧螺母）：顺延年后。
- 负责人统筹架构、安全红线、评审、CI 与文档支持；范围外的东西不顺手重构、不加新依赖、不动 `assets/`。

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
- 分支：每人一条 `dev/<名字>`；**本地随便 commit，远程只在"一块功能做完"时推**；`main` 仅由负责人在里程碑合并并推送（远端 `protect-main` 规则集 + 本地 `pre-push` 钩子阻止师弟直推 `main`）。详见 `docs/GIT_WORKFLOW.md`。
- 提交前必须通过：`ruff check .`、`pytest`；改了文档再跑 `python3 scripts/check_md_links.py` 与 `python3 scripts/doc_index.py --check`。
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

## 6. 本机助手约定（当前工作区）

- 当前操作者：**高源**（真机时段 09:00–13:00；主责 Demo 1、Demo 2、硬件链路与桌面底座 CAD/打印）。
- AI 助手默认只推进高源主责范围内的任务及其直接相关的脚本、标定、文档与真机测试。
- **不要主动执行或修改冯连鹏主责的任务**：MuJoCo 仿真对齐、关节映射、Demo 3 手内转棱柱，以及 `sim/` 下的相关开发；除非高源明确要求协助或只读核对。
- 跨人协作内容只做只读核对、接口对齐和提醒，不代替冯连鹏交付。
