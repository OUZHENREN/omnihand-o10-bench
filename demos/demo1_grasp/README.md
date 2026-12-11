# Demo 1：多形态 / 多刚度物体抓取与抗扰动

主责：**高源**。验收标准见 [docs/demos.md](../../docs/demos.md)。

## 文件

| 文件 | 作用 |
| :--- | :--- |
| `poses.py` | 抓握姿态库（open / pre_grasp / pinch / power），导入时按官方限位校验 |
| `grasp_demo.py` | 最小闭环：张开 → 预抓握 → 闭合 → 保持 → 张开，可写 CSV |
| `sweep_grasp.py` | **参数扫描**：在预抓握与目标姿态之间按深度逐档闭合，逐次记录成功率 |
| `analyze_results.py` | 汇总 CSV → 成功率表 + 柱状图 |
| `results/` | 抓取记录（CSV）与失败案例 |

## 用法

```bash
# 1. 先 dry-run，看清姿态序列（不连手）
python3 demos/demo1_grasp/grasp_demo.py --object 海绵块

# 2. 真机执行（确认限流 1.50 A、手固定、周围无人）
python3 demos/demo1_grasp/grasp_demo.py --object 海绵块 --yes --hold 1.5 --record --operator 高源

# 3. 指定姿态（跳过推荐）
python3 demos/demo1_grasp/grasp_demo.py --pose pinch --yes

# 4. 深度扫描（找"刚好不塌/不滑"的那一档）
python3 demos/demo1_grasp/sweep_grasp.py --pose power --depths 0.8 0.9 1.0
python3 demos/demo1_grasp/sweep_grasp.py --pose power --depths 0.8 0.9 --object 海绵块 --yes --record
```

## 姿态库（起始值，需真机微调）

| 姿态 | 用途 | 说明 |
| :--- | :--- | :--- |
| `open` | 全伸 | 目标全 0 |
| `pre_grasp` | 靠近物体前 | 手指微屈、拇指对掌 |
| `pinch` | 纸杯、积木 | 拇指+食指为主 |
| `power` | 海绵、水瓶 | 五指包握 |

> 这些数值按官方限位保守设计，**没有在真机上逐项调过**。第一次上机用
> `--speed-scale 0.5`、`--hold 0.5` 试跑，没有顶手/异响再加速。

## 记录字段

`results/demo1_<时间戳>.csv`：

| 字段 | 含义 |
| :--- | :--- |
| `timestamp` | 执行时间 |
| `operator` | 操作人 |
| `object` | 物体名 |
| `pose` | 使用的姿态 |
| `speed_scale` | 速度放缩 |
| `hold_s` | 保持时间 |
| `result` | `ok` / `aborted` |
| `notes` | 备注（失败原因、异常） |

## 这一项要做到什么程度

- 四类物体各 10 次，成功率 ≥ 90%，无捏扁/滑脱；
- 每类物体给出成功参数组合；
- 断电重上电后参数仍有效。

## 注意

- 力位混合还没接：当前只做位置控制，夹持力靠姿态深度控制。
  O10 支持位置+电流混合，接之前先读官方 `demo_mix_ctrl_pos_vel_torque.py`，
  且**不要同时混用 current threshold control 与 MixControl**。
- 任何会让手动的改动，先 dry-run 再 `--yes`。
