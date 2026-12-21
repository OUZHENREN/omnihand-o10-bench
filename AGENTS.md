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
- **负责人授权代执行（2026-12-17 起）**：本仓库负责人即用户本人（OUZHENREN）；其明确授权 AI 助手在里程碑完成时**代表负责人创建 PR 并合并到 `main`**（仍走 PR，不直推 `main`），无需每次再确认。
- 提交前必须通过：`ruff check .`、`pytest`；改了文档再跑 `python3 scripts/check_md_links.py` 与 `python3 scripts/doc_index.py --check`。
- 新功能配测试；测试不需要真机（用 fake hand）。
- 工作日志规则见 **§5**（硬性，勿自创格式）。
- 文档用中文，文件名用英文小写。

## 5. 工作日志（硬性规则）

**触发**：每完成一件有实质进展的事，**立刻**记，不用定时任务。记完**马上**
`./scripts/sync_obsidian.sh` 同步 Obsidian，然后继续干活。

**结构（一篇只能有一套）**：

```text
# YYYY-MM-DD 主题
## 一、结论          ← 5–8 条，一条一句话，写"做成了什么"
## 二、时间线        ← 唯一的表：时间 | 事件 | 结果，全天按时间排
## 三、分节详情      ← 按时间递增分节；每节最多 1–2 张表
## 校验（可选）       ← 关键实测数据
## 问题与解决（可选）  ← 表：问题 | 根因 | 解决
## 验证 / 真机 / 限制与风险 / 下一步  各一节
```

**追加时的规矩**：

1. **只往「分节详情」末尾插一节**，时间必须晚于上一节；同时更新「时间线」表加一行。
2. **禁止**再新建第二个「结论 / 时间线 / 验证」小节，**禁止**重复已写过的事。
3. 同一件事只在一个小节里写完整；后续更正写在该节内（标注"更正"），不要另起一节。
4. 不写流水账、不贴大段日志/二进制；失败方案必须写（比成功更值钱）。
5. 单篇 ≤ 300 行、小节 ≤ 20 个；超了说明该合并/精简。

**校验**：`python3 scripts/worklog_check.py`（CI 会跑；重复小节、多个时间线、时间倒序都会报错）。

## 6. 常用命令

```bash
./scripts/self_check.sh                  # 环境体检
ruff check . && pytest                   # 提交前检查
python3 scripts/check_md_links.py        # 文档链接
python3 sim/urdf_check.py                # URDF 与限位一致性
python3 scripts/worklog_check.py         # 日志结构校验
python3 demos/demo1_grasp/grasp_demo.py --object 海绵块   # dry-run
./scripts/sync_obsidian.sh               # 同步日志到 Obsidian
```
