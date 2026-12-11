# 2026-12-11 WORKLOG TOOLING_AND_SCOPE

## 结论

按最新决定把范围收紧为 **Demo 1 单主线**，Demo 2/3 暂停；补齐三项工具：
环境体检 `self_check.sh`、抓取数据汇总 `analyze_results.py`、CI 的 Markdown 链接检查。

## 改动

- `scripts/self_check.sh`：一键体检（WSL/路径/Python/依赖/资产/SDK/can0/pytest/URDF/Git），红黄绿输出
- `demos/demo1_grasp/analyze_results.py`：CSV → 成功率表 + 柱状图（`--plot`）
- `scripts/check_md_links.py`：零依赖检查相对链接，接入 CI
- `.github/workflows/ci.yml`：新增链接检查、模型静态检查、Demo 1 dry-run
- `docs/demos.md`：Demo 2/3 标记暂停；排期改为"只定大概"，12.14–12.15 只做环境
- `docs/todos/*.md`：按新分工重写（高源 Demo 1 / 冯连鹏仿真基线）
- 测试：新增 `tests/test_analyze.py`

## 命令与结果

```bash
./scripts/self_check.sh                 # 本机：1 项必须修复（无 .venv），7 个提醒
python3 -m pytest                       # 71 passed
python3 scripts/check_md_links.py       # 全部有效
python3 sim/load_model.py --static      # 16 个关节
```

## 真机

**未接真机，无任何动作。**

## 限制 / 风险

- 本机（负责人机器）还没建 `.venv`、没装 `omnihand` 包，属预期：环境在 12.14–12.15 装。
- `ruff` 因网络（PyPI/GitHub release 均被 TLS 阻断）装不上，CI 暂用零依赖检查替代；
  网络恢复后可补 `ruff check`。
- `analyze_results.py` 只用合成 CSV 测过，真实数据要等 Demo 1 开跑。

## 明天第一件事

准备期收尾：把 `docs/readiness.md` 发给两人，各自对照装环境。
