# 2026-12-11 WORKLOG OPEN_SOURCE_AND_SWEEP

## 结论

把"不要重复造轮子"落成机制：梳理官方 SDK 的 24 个 demo、列可拉取的开源仓库、
写项目级 `AGENTS.md` 约束；同时补齐 Demo 1 的闭合深度扫描工具。

## 改动

- `docs/open_source.md`：复用规则 + 官方 demo 索引（按通信/控制/混控/监控/可靠性分类）+ 6 个参考仓库
- `scripts/fetch_references.sh`：按需把参考仓库克隆到 `references/`（已 gitignore）
- `AGENTS.md`：项目约定（范围、复用优先、安全红线、分支/检查、日志）
- `demos/demo1_grasp/sweep_grasp.py`：`pre_grasp → 目标姿态` 按深度插值扫描，逐次询问结果并写 CSV
- `tests/test_sweep.py`：插值与扫描逻辑测试
- `docs/README.md`、`README.md`、`demos/demo1_grasp/README.md`：补入口

## 命令与结果

```bash
python3 demos/demo1_grasp/sweep_grasp.py --pose power --depths 0.7 0.8 0.9 1.0   # dry-run
ruff check .        # 通过
pytest              # 78 项通过
check_md_links.py   # 通过
```

## 真机

**未接真机，无任何动作。**

## 限制 / 风险

- 参考仓库未预先克隆（项目体积考虑），需要时跑 `fetch_references.sh`。
- `sweep_grasp.py` 只在 dry-run 下验证过；真机交互流程待首次上机检验。
- `main` 规则集已启用，本批改动走 `dev/lead` 分支 + PR。

## 明天第一件事

12.14 环境日：两位师兄按 onboarding 装环境。
