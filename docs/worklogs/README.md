# 工作日志规范

每天收工前花 5 分钟写一条，**写不出日志说明今天没交付**。

## 位置与命名

```text
docs/worklogs/YYYY-MM/YYYY-MM-DD_TYPE_TOPIC.md
```

- 按月建目录，例如 `docs/worklogs/2026-12/`
- 日期放最前面，保证按时间排序
- `TYPE`：`WORKLOG`（日常）、`HANDOFF`（交接）、`PLAN`（计划）、`REVIEW`（评审）
- `TOPIC`：大写英文短标识，例如 `CAN_BRINGUP`、`DEMO1_GRASP_PARAMS`

示例：

```text
docs/worklogs/2026-12/2026-12-12_WORKLOG_CAN_BRINGUP.md
docs/worklogs/2026-12/2026-12-19_HANDOFF_DEMO1_POSES.md
```

## 每条日志必须写清

1. **今天做了什么**（一句话结论）
2. **改了哪些文件**
3. **跑了哪些命令**（原样贴）
4. **结果**：通过 / 失败 / 部分通过，关键数字
5. **没做完的 / 已知限制**
6. **是否用了真机**：没有 / 只读 / 有动作（有动作必须写明限流值）
7. **明天第一件事**

## 模板

```markdown
# 2026-12-12 WORKLOG CAN_BRINGUP

## 结论
can0 拉起成功，check_hardware 通过，触觉数量 0（标准版）。

## 改动
- scripts/bringup_can.sh（无改动，仅验证）

## 命令与结果
- `./scripts/bringup_can.sh` → OK
- `python3 scripts/check_hardware.py` → 10 关节读数正常，tactile=0
- `pytest` → 50 passed

## 真机
只读，无动作。

## 限制 / 风险
`ip -details` 显示采样点 0.8/0.75，符合预期。

## 明天第一件事
底座 CAD 出图，打印第一版。
```

## 约定

- 日志用中文，命令和路径保持原文。
- 失败也要写，尤其是"试了但不行"的方案，比成功经验更值钱。
- 不写个人隐私、不贴密钥、不贴大段二进制内容。
