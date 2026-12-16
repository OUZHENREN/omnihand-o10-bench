# Git 分支、协作与交接规范

> 三个人都要往同一个仓库上传，靠"分支 + PR"隔离，靠"文件拆分"避免打架。
> 更新：2026-12-11。

## 1. 分支规则

| 分支 | 谁用 | 规则 |
| :--- | :--- | :--- |
| `main` | 所有人只读 | **受保护，禁止直接 push**，只能通过 PR 合并 |
| `dev/gaoyuan` | 高源 | 日常开发都在这条分支上 |
| `dev/fenglianpeng` | 冯连鹏 | 同上 |
| `dev/lead` | 负责人 | 改文档/收尾，走 PR |

负责人要做的事（GitHub 仓库 Settings → Branches）：
- 给 `main` 加保护：`Require a pull request before merging`，建议再勾 `Require approvals`（1 人）。

## 1.1 GitHub 规则集（2026-12-11 已启用）

仓库 `Settings → Rules → Rulesets` 里有一条名为 **`protect-main`** 的活动规则集：

| 配置项 | 设置 |
| :--- | :--- |
| 目标分支 | 默认分支（`main`） |
| 限制删除 | ✅ 开 |
| 阻碍力推 | ✅ 开 |
| 合并前需要提交拉取请求 | ✅ 开（**需要审批数 = 0**） |
| 合并前需先解决对话问题 | ✅ 开 |
| 需要状态检查 | ⬜ 待 CI 稳定后加 `test (3.10)` / `test (3.12)` |

**含义**：任何人（包括负责人）都不能直接 `git push origin main`，必须"开分支 → push 分支 → 网页提 PR → 合并"。
需要审批数为 0，所以可以自己合并自己的 PR，不会被"没人批"卡住。

实测（2026-12-11）：

```text
remote: error: GH013: Repository rule violations found for refs/heads/main.
remote: - Changes must be made through a pull request.
```

## 1.2 提 PR 的步骤（新人版）

```bash
git switch -c dev/gaoyuan     # 第一次创建；之后用 git switch dev/gaoyuan
git add -A
git commit -m "feat(demo1): 海绵块抓取参数初版"
git push -u origin dev/gaoyuan
```

推完后打开仓库网页，会看到 **Compare & pull request** 按钮：

1. 点它，base 选 `main`，标题写清楚做了什么；
2. 描述里写：改了什么、跑了哪些测试（`pytest` / `ruff check .`）；
3. 点 **Create pull request**；
4. 自己点 **Merge pull request**（审批数为 0，可直接合并）；
5. 回到本地：`git switch main && git pull`。

## 2. 为什么分支能避免"互相覆盖"

分支把每个人的改动隔离在各自的时间线上，合并时 Git 会逐行对比：

- **改了不同文件** → 自动合并，零冲突。
- **改了同一文件的不同位置** → 一般也能自动合并。
- **改了同一文件的同一行** → 会冲突，需要人工解决（见第 4 节）。

所以"分支"解决的是**覆盖**问题，但**管不住共用文件的高频修改**。我们的约定：

| 文件 | 谁能改 |
| :--- | :--- |
| `docs/todos/gaoyuan.md` | 只有高源 |
| `docs/todos/fenglianpeng.md` | 只有冯连鹏 |
| `docs/todos/lead.md` | 只有负责人 |
| `README.md`、`docs/README.md`、`docs/demos.md` | 默认只有负责人改；别人要改先提 PR 说明 |
| `docs/worklogs/2026-12/xxx.md` | 每人写自己的文件，文件名带日期+主题，天然不撞 |
| `core_sdk/` | 改之前先在群里说一声，改完找负责人评审 |
| `config/o10_config.yaml` 的安全参数 | 只有负责人能改 |

**千万不要**在 TODO 里和另一个人同时改同一行——这就是我们拆成三份 `docs/todos/*.md` 的原因。

## 3. 每天的流程

```bash
# 0. 开工前先把主干拉下来
git checkout dev/gaoyuan
git pull --rebase origin main

# 1. 改代码 / 写文档，小步提交
git add -A
git commit -m "feat(demo1): 海绵块抓取参数初版"
git push

# 2. 收工前再 rebase 一次，避免第二天冲突变大
git pull --rebase origin main
git push
```

## 4. 冲突了怎么办（新手版）

```bash
git pull --rebase origin main
# 编辑器里会看到 <<<<<<< ======= >>>>>>>，保留你要的内容，删掉标记
git add <冲突文件>
git rebase --continue
git push
```

搞乱了不要慌：

```bash
git rebase --abort        # 回到 rebase 之前，什么都没丢
```

还不行就把终端截图发群里，别自己硬删 `.git`。

## 5. PR 流程（合并到 main）

1. 分支推上去后，GitHub 页面会提示 **Compare & pull request**。
2. base 选 `main`，写清楚：改了什么、怎么验证的、有没有跑 `pytest`。
3. 负责人 review（看 diff + 本地跑测试）。
4. 用 **Squash and merge** 合并，保持 main 历史干净。
5. 本地切回 main 并更新：

```bash
git checkout main
git pull
```

## 6. 上真机准入制

1. 新动作先在 `sim/`（MuJoCo）验证无自碰撞与反向限位；
2. 上真机前跑 `python3 sim/urdf_check.py`，确认官方 URDF 与真机限位一致；
3. 真机控制必须经 `core_sdk.safety_guard.SafeOmniHand` 下发，禁止绕过安全封装；
4. 首次真机运行前：`python3 scripts/check_hardware.py` 通过，电源限流锁 `1.50 A`。

## 7. 每日离场交接（13:00 / 18:00）

`python3 scripts/open_pose.py` → 关电源 → 拔 USB → `git push` → 群里发：

```text
[交接打卡] 人员 / 时段 / 硬件状态（正常/异常） / 今日 commit / 明日阻塞点
```

## 8. 禁止事项

- 禁止 `git push -f` 到 `main` 或别人的分支。
- 禁止提交 `.venv/`、密钥、API Key、大文件原始数据（放 `data/raw/`，已忽略）。
- 禁止直接改 `assets/`（官方模型快照，要升级按 `UPSTREAM.md` 流程）。

---

## 6. 三层分支（2026-12-16 起执行，替代第 1 节的"直接 PR 到 main"）

| 分支 | 谁用 | 生命周期 | 规则 |
| :--- | :--- | :--- | :--- |
| `main` | 只读 | 永久 | 受保护，**只有负责人能合**，只允许 squash |
| `dev/lead` | 负责人 | 长期 | 工具链 / 文档 / 基建 |
| `dev/gaoyuan`、`dev/fenglianpeng` | 各自 | 长期 | 个人主干，日常提交都推这里 |
| `dev/integration` | 共享 | 长期 | 要给对方用的东西先合到这里，跑通再进 main |
| `feat/<owner>/<topic>` | 各自 | **≤3 天** | 一件事一条，PR 回到自己的个人分支 |

### 6.1 日常流程

```bash
git switch dev/gaoyuan && git pull            # 先同步自己的主干
git switch -c feat/gaoyuan/demo1-poses        # 开任务分支
# ... 改代码 ...
ruff check . && pytest
git add -A && git commit -m "feat(demo1): 海绵块姿态微调"
git push -u origin feat/gaoyuan/demo1-poses
# 网页提 PR → base 选 dev/gaoyuan（不是 main）→ 自己合
```

需要给对方用（例如冯的仿真参数给高源）时，PR 的 base 选 `dev/integration`。

### 6.2 负责人怎么"只合一部分"

- 整个 PR 成熟：**Squash and merge** 到 `main`；
- 只有某几个提交可用：`git cherry-pick -x <commit>`（保留来源信息）；
- 其余留在个人分支/集成分支，不动 main。

### 6.3 硬规则

- 单个 PR ≤ 400 行改动；超过就拆；
- PR 描述必须写"怎么验证的"（命令 + 结果）；
- 禁止 `push -f` 到 main 或别人的分支；
- `core_sdk/`、`config/o10_config.yaml`、`docs/` 只有负责人改（见 `.github/CODEOWNERS`）。


---

## 7. 仓库可见性与保护（2026-12-16）

**GitHub 免费账户的私有仓库不会强制执行规则集**（页面会提示"迁移到团队账户前不会强制执行"）。
三种选择：

| 方案 | 成本 | 结果 |
| :--- | :--- | :--- |
| 申请 GitHub Student Pack → 升级 Pro | 0 元（学生） | 私有仓库也能强制 main 保护 |
| 仓库改回 public（先清理姓名/学校/序列号） | 0 元 | 规则集生效、Actions 分钟不限 |
| 保持 private 免费 | 0 元 | 平台不强制 → 靠**本地钩子 + 约定** |

**本地兜底（必做）**：

```bash
./scripts/install_git_hooks.sh
```

它装一个 `pre-push` 钩子：**直接 push `main` 会被拒绝**；负责人确需强推时用
`ALLOW_MAIN_PUSH=1 git push origin main`。`bootstrap.sh` 会自动安装。

另外：**私有仓库消耗 Actions 分钟数**（免费 2000 分钟/月），公开仓库不限；CI 频繁时注意额度。
