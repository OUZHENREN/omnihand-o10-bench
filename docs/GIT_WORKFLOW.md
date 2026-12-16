# Git 使用规范（简化版）

> 更新：2026-12-16。**本文件覆盖旧规则；旧的长篇流程已删除，需要时看 git 历史。**

## 一句话原则

**本地随便 commit 存档，远程只在"一块功能做完"时推一次。**

不需要每个小改动都开 PR、不需要每次改完就 push。

## 1. 日常（每人）

```bash
git switch dev/<你的名字>      # 只维护一条个人分支
# 改代码……随时存档：
git add -A && git commit -m "wip: 调海绵块姿态"
# 再做一块……再 commit
```

**不需要 push**。commit 只是本地存档，摔了电脑也不丢（本地仓库就在）。

## 2. 什么时候推远程

满足任一条再推：

- 一块功能真的做完了（能跑、测试过）；
- 要给别人用（对方要拉你的代码）；
- 一天/一周结束，想留个远程备份；
- 要交差（演示前、周五）。

```bash
git push origin dev/<你的名字>
```

## 3. main 什么时候更新

**只在"里程碑"时合并一次**，例如：

- Demo 1 验收通过；
- Demo 3 仿真达标；
- 周五收尾 / 演示前一天。

```bash
git switch main && git pull
git merge dev/gaoyuan --no-ff -m "merge: Demo1 抓取参数定稿"
git push origin main          # 若被规则集拦，见 §5
git switch dev/gaoyuan && git merge main   # 把 main 合回自己分支，避免分叉
```

## 4. 冲突怎么办

谁后合并谁解决。改同一份文件前，先在群里说一句"我要改 xxx"。
`core_sdk/`、`config/o10_config.yaml`、`docs/index.md`、`docs/manifest.yaml` 只有负责人改。

## 5. `main` 的保护机制（双保险）

远端 `main` 由 GitHub 规则集 **`protect-main`** 强制保护，并配合本地 `pre-push` 钩子（`bootstrap.sh` 会自动安装）：

- **师弟（`write` 权限）**：无法直接 `git push origin main`（服务端直接拒绝），即便开 PR 也必须通过 CI 检查且经负责人批准后才能合并；日常只推自己的 `dev/gaoyuan` 或 `dev/fenglianpeng`，完全不受限。
- **负责人（仓库 `admin` 权限）**：已在 `protect-main` 中配置 Admin bypass，里程碑本地合并完后直接用 `ALLOW_MAIN_PUSH=1 git push origin main` 即可推送，无需自己给自己开 PR。
- 合并完 `main` 后，把 `main` 快进或合回各条 `dev/*` 分支，避免长期分叉。

> 注意：当前仓库保持 Public 使免费账号下的服务端规则集生效；若日后改 Private，请先用学校邮箱开通 GitHub Student Pack（免费 Pro）以继续保持服务端强制拦截。

## 6. 分支约定

| 分支 | 用途 | 必要性 |
| :--- | :--- | :--- |
| `main` | 里程碑版本 | 必须有 |
| `dev/gaoyuan` | 高源日常 | 必须有 |
| `dev/fenglianpeng` | 冯连鹏日常 | 必须有 |
| `dev/lead` | 负责人日常 | 必须有 |

**不再使用** `dev/integration` 和每个任务一条的 `feat/*` 分支——那是过度设计，已删除。

## 7. 提交信息（不用严格）

```text
feat: 新增 xxx          # 新功能
fix: 修复 xxx           # 修 bug
docs: 改文档
wip: 临时存档
```
