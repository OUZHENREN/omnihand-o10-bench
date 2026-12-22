# 2026-12-21 连招手勢（比耶 → 握拳 → 比中指）

## 一、结论

1. **新增姿态 `middle`（比中指）**：中指伸展，食指/无名指/小指收拢，拇指沿用 `peace_fit` 的压指角度。
2. **新增连招演示 `flow`**：`peace_fit → fist → middle`，段间不张开，一轮结束才回全伸位。
3. **速度沿用比耶真机验证过的 1.2**（2026-12-18 实测 0.6/1.0/1.5 三档均平滑、峰值 ≤31 mA）。
4. **先仿真后真机**：MuJoCo 伺服收敛后右手 0 自身接触；中指与食指/无名指各 ≈3.1 mm，拇指-无名指 4.0 mm、拇指-小指 1.3 mm。
5. **轨迹无穿模**：peace↔fist↔middle 线性插值逐点扫描，最小间隙 0.9 mm（全伸位基线），无负距离。
6. **新增 VS Code 任务 ㉜**「一键连招」：自动拉起 can0 → 跑一轮连招（speed 1.2 / 每段 1.0 s）。
7. **手势台同步**：重新导出 `webgui/public/hand.json`，presets 已含 `middle`。
8. **校验全绿**：ruff / 161 passed / 文档链接 / 台账 / 日志结构。

## 二、时间线

| 时间 | 事件 | 结果 |
| :--- | :--- | :--- |
| 09:53 | 读需求：比耶→握拳→比中指，速度同之前比耶 1.2 | 确认复用 `peace_fit` / `fist`，需新增 `middle` |
| 09:58 | MuJoCo 试算 `middle` 三组拇指参数 | 选沿用 `peace_fit`：指背贴合不穿模 |
| 10:00 | 确认姿态间隙与三段轨迹 | 右手 0 接触，轨迹最小 0.9 mm |
| 10:01 | 加 `middle` 到 `poses.py`；`fixed_demos.py` 支持 `poses` 序列与 `flow` | dry-run 输出正确 |
| 10:02 | 补单测（连招顺序 / 中指语义 / 轨迹限位 / 段间无穿模） | pytest 161 passed |
| 10:03 | 加任务 ㉜、更新 README 与 `docs/demos.md`、重导 `hand.json` | 全部检查通过 |

## 三、分节详情

### 3.1 姿态设计与仿真核对（09:58–10:00）

- 候选三组拇指参数中，`peace_fit` 那组（roll 0.86 / abad -1.44 / mcp 0.84）在食指也收拢时仍不与食指干涉，
  且拇指对无名指/小指是"贴上不压死"：
- 稳态测量（MuJoCo 2000 步伺服后）：

| 项目 | 数值 |
| :--- | :--- |
| 中指-食指 / 中指-无名指 | 3.06 / 3.07 mm |
| 拇指-食指 / 拇指-无名指 / 拇指-小指 | 9.26 / 3.96 / 1.28 mm |
| 右手自身接触 | 0 处 |

- 三段轨迹（peace→fist、fist→middle、middle→open）每段 21 点扫描：无负间隙，最小 0.9 mm 出现在全伸位基线（模型里相邻手指本就贴得近）。

### 3.2 代码与任务（10:01–10:03）

| 文件 | 改动 |
| :--- | :--- |
| `demos/demo1_grasp/poses.py` | 新增 `middle` 姿态，注释记录仿真核对数据 |
| `demos/demo1_grasp/fixed_demos.py` | 支持 `poses` 姿态序列；新增 `flow`（速度 1.2 / 保持 1.0 / 段间不张开） |
| `tests/test_demos.py` | 连招顺序、`middle` 语义、DEMOS 结构校验 |
| `tests/test_safety_mujoco.py` | 连招每条指令限位 + 单步 ≤ max_step_rad；三段过渡无穿模 |
| `.vscode/tasks.json` | 新增「㉜ 一键连招（比耶→握拳→中指 · speed 1.2）」 |
| `demos/demo1_grasp/README.md`、`docs/demos.md` | 新姿态与新演示说明 |
| `webgui/public/hand.json` | 重新导出，presets 增加 `middle` |

## 校验

- `middle` 稳态：中指 `middle_pip≈0.01`，食指/无名指/小指 `pip≈1.42`，拇指 `(0.86, -1.44, 0.84)`。
- 连招指令：全部在 MJCF 限位内，单步 ≤0.15 rad（由 `max_step_rad` 兜底）。

## 验证

```bash
.venv/bin/ruff check .                    # 通过
.venv/bin/pytest                          # 161 passed
python3 scripts/check_md_links.py         # 通过
python3 scripts/doc_index.py --check      # 通过
python3 scripts/worklog_check.py          # 通过
.venv/bin/python demos/demo1_grasp/fixed_demos.py --demo flow   # dry-run 正常
```

## 限制与风险

- 真机未验证：`middle` 是仿真值，首次上机建议 `--speed 0.4`，盯拇指电流；异常立即 `safe_finish` 或断电。
- 中指没有侧摆自由度，手势只能"直立"，做不到人手的倾斜角度——硬件限制，不是调参问题。
- `webgui/dist/hand.json` 是构建产物，未重建；开发服务器（任务 ㉛）读 `public/`，已是最新。

## 下一步

- 真机低速试 `flow`，确认三段过渡无顶指、电流平稳后，再用 1.2 跑演示。
- 若真机拇指压不到指背，按 `scripts/tune_pose_mujoco.py --init middle --save middle_tuned` 微调标定。
