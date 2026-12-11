# 2026-12-11 WORKLOG RULESET_AND_LINT

## 结论

`main` 分支规则集已生效：直接 push 被 GitHub 拒绝，必须走 PR。
同时把 `ruff` 接进本地与 CI（50 个问题全部清零）。

## 证据（实测）

```text
$ git push origin main
remote: error: GH013: Repository rule violations found for refs/heads/main.
remote: - Changes must be made through a pull request.
! [remote rejected] main -> main (push declined due to repository rule violations)
```

## 改动

- `pyproject.toml`：新增 `[tool.ruff]`（py310、line-length 110、排除 assets/third_party），dev 依赖加 `ruff`
- 代码：`ruff check --fix` 自动修 39 处 + 手工补 11 处 `zip(..., strict=...)`
- `.github/workflows/ci.yml`：新增 `ruff check .`
- `docs/GIT_WORKFLOW.md`：记录规则集配置与"提 PR 步骤（新人版）"
- `docs/onboarding.md`：Git 章节补 PR 流程与 `protected branch` 报错处理
- `docs/todos/lead.md`：新增"合并 PR / 加状态检查"事项

## 命令与结果

```bash
ruff check .        # All checks passed!
python3 -m pytest   # 71 passed
```

## 真机

**未接真机，无任何动作。**

## 影响与限制

- 从现在起**所有改动都要走分支 + PR**，包括负责人自己；合并动作在网页完成。
- 规则集暂未要求状态检查；等 CI 稳定后补 `test (3.10)` / `test (3.12)`。
- 网络恢复后 PyPI 可用，ruff 已装到 `~/.local/bin/ruff`（不在仓库里）。

## 明天第一件事

12.14 环境日：两位师兄按 `docs/onboarding.md` 装环境，跑 `self_check.sh`。
