# Demo 1：多形态 / 多刚度物体抓取与抗扰动

主责：**高源**。验收标准见 [docs/demos.md](../../docs/demos.md)。

## 文件

| 文件 | 作用 |
| :--- | :--- |
| `poses.py` | 抓握姿态库（`open` / `pre_grasp` / `pinch` / `power` / `fist` / `index_thumb_pinch` / `peace` / `middle`），支持 `config/poses.yaml` 标定覆盖并按官方限位校验 |
| `fixed_demos.py` | 固定演示动作：`quick`（握拳 ↔ 张开）、`pinch`（食指+拇指捏合）、`peace`（比耶）、`flow`（比耶 → 握拳 → 比中指连招） |
| `grasp_demo.py` | 最小闭环：张开 → 预抓握 → 限力挤压/接触闭合 → 保持 → 张开，可写 CSV |
| `sweep_grasp.py` | **参数扫描**：在预抓握与目标姿态之间按深度逐档闭合，张开后再人工记录结果 |
| `analyze_results.py` | 汇总 CSV → 成功率表 + 柱状图 |
| `results/` | 抓取记录与电流标定 CSV |

## 用法

```bash
# 1. 先 dry-run，看清姿态序列（不连手）
python3 demos/demo1_grasp/grasp_demo.py --object 海绵块

# 2. 真机执行：软物体推荐 --squeeze-current（位置流送 + 电流到限回退 + 力收敛）
python3 demos/demo1_grasp/grasp_demo.py --object 海绵块 --yes --squeeze-current 350 --hold 1.5 --record --operator 高源

# 3. 三个固定演示
python3 demos/demo1_grasp/fixed_demos.py --demo quick --yes --cycles 3 --speed 1.0
python3 demos/demo1_grasp/fixed_demos.py --demo pinch --yes --cycles 2 --speed 0.5
python3 demos/demo1_grasp/fixed_demos.py --demo peace --yes --cycles 2
# 或直接点 VS Code 任务「㉚ 一键比耶（speed 1.2）」（自动拉起 can0，跑 3 次）

# 连招：比耶 → 握拳 → 比中指（段间不张开，speed 1.2，每段停 1.0 s）
python3 demos/demo1_grasp/fixed_demos.py --demo flow --yes --cycles 1
# 或点 VS Code 任务「㉜ 一键连招（比耶→握拳→中指 · speed 1.2）」

# 想手调姿态：MuJoCo 窗口里拖滑块，关窗口即打印角度，--save 直接写 poses.yaml
python3 scripts/tune_pose_mujoco.py --init peace --save peace_tuned

# 4. 深度扫描（找"刚好不塌/不滑"的那一档）
python3 demos/demo1_grasp/sweep_grasp.py --pose power --depths 0.8 0.9 1.0
python3 demos/demo1_grasp/sweep_grasp.py --pose power --depths 0.8 0.9 --object 海绵块 --yes --record
```

## 姿态库

| 姿态 | 用途 | 说明 |
| :--- | :--- | :--- |
| `open` | 全伸 | 目标全 0 |
| `pre_grasp` | 靠近物体前 | 手指微屈、拇指对掌 |
| `pinch` | 纸杯、积木 | 拇指+食指为主 |
| `power` | 海绵、水瓶 | 五指包握 |
| `fist` | 快速演示 `quick` | 五指全屈 |
| `index_thumb_pinch` | 精细捏合 `pinch` | 食指+拇指捏合（由 `sim/tune_pinch.py` 搜出），其余三指保持张开 |
| `peace` | 比耶手势 `peace` | 食指+中指伸展、无名指+小指收拢、拇指压住；V 张角受机构限制约 14°（只有食指能侧摆） |
| `peace_tight` | 比耶·加强啮合 | 拇指 roll 0.80 / abad -1.60 / mcp 0.84，指腹贴到收起的小指上（仿真 0.92 mm 间隙） |
| `peace_fit` | 比耶·刚好贴上 | roll 0.86 / abad -1.44 / mcp 0.84，稳态拇指-小指 1.3 mm（视觉贴住、不压死），一键任务用它 |
| `middle` | 比中指 | 中指伸展、食指/无名指/小指收拢、拇指压住（沿用 `peace_fit` 拇指值）；仿真：右手 0 接触，中指与两侧各 ≈3.1 mm |

> 可通过 `scripts/calibrate_poses.py --capture <名>` 将实测微调后的姿态写入 `config/poses.yaml`，`get_pose()` 会自动优先使用标定值。

## 记录字段

`results/demo1_<时间戳>.csv`：

| 字段 | 含义 |
| :--- | :--- |
| `timestamp` / `operator` | 执行时间与操作人 |
| `object` / `pose` | 物体名与使用的姿态 |
| `speed_scale` / `hold_s` | 速度放缩与保持秒数 |
| `hold_current_ma` / `contact_current_ma` | 目标限流与接触判定阈值（mA） |
| `contacted` / `peak_current_ma` | 是否触发接触提前停止、保持期峰值电流 |
| `grasp_mode` | `squeeze` / `contact` / `position` / `sweep_position` |
| `final_angles` | 保持结束、松开前的 10 主动关节读回角（rad） |
| `result` / `notes` | `ok` / `slip` / `crush` / `fail` / `aborted` 与备注 |

## 这一项要做到什么程度

- 四类物体各 10 次，成功率 ≥ 90%，无捏扁/滑脱；
- 每类物体给出成功参数组合；
- 断电重上电后参数仍有效。

## 注意

- 2026-12-16 真机实测确认官方 `mix_control_by_pt` 混控在本机固件上不驱动电机（见 `docs/decisions.md` D3），限力统一使用 `squeeze_to_current`（`--squeeze-current`），详见 [docs/grasp_control.md](../../docs/grasp_control.md)。
- 任何会让手动的改动，先 dry-run 再 `--yes`。
