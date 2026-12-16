# 抓取的电流与力控制（Demo 1）

> 更新：2026-12-16。对应代码：`core_sdk/safety_guard.py` 的
> `get_currents / hold_with_current / close_until_contact / release`。

## 1. 为什么需要它

只按位置闭合时，手的表现是"到点就停"，**不知道有没有夹到东西、夹得多紧**。
海绵块会被压扁、纸杯会被夹塌、矿泉水会打滑——这三类正是 Demo 1 的核心难点。

O10 支持**力位混合控制**：位置 + 电流（`mix_control_by_pt`），
电流指令范围 **0–1000 mA**（注意：这是电机电流，不是 N·m）。

## 2. 三个接口

| 接口 | 作用 | 什么时候用 |
| :--- | :--- | :--- |
| `get_currents()` | 读回 10 个电机的电流（mA） | 判断接触、记录夹持力、监测滑脱 |
| `close_until_contact(pose, contact_current_ma=…)` | 闭合到"碰住"就停，然后转保持 | **抓取主流程** |
| `hold_with_current(current_ma)` | 按给定电流力位混合保持 | 已抓住后维持夹持力 |
| `release()` | 回到纯位置控制 | 夹持结束后 |

配置（`config/o10_config.yaml`）：

```yaml
grasp:
  max_current_ma: 600      # 单关节电流硬上限（安全红线，评审前不得调大）
  contact_current_ma: 150  # 接触判定阈值
  hold_current_ma: 200     # 保持电流
  feedback_every_n: 5      # 流送轨迹时每 5 个周期读一次电流（50Hz → 10Hz 反馈）
```

## 3. 主流程（`grasp_demo.py` 已内置）

```text
张开 → 预抓握 → close_until_contact（碰到即停）
      → 力位混合保持 N 秒（每 0.1s 采电流，记录峰值）
      → release + 张开
```

对照用 `--position-only` 可退回旧行为（纯位置闭合），便于比较两种方式。

## 4. 电流标定（必须做一次）

`scripts/calibrate_grasp.py` 逐档试电流，记录实测峰值与是否滑脱：

```bash
python3 scripts/calibrate_grasp.py --object 海绵块 --pose power --yes --interactive
```

产出 `results/grasp_calib_<时间>.csv`，字段含 `current_cmd_ma / peak_current_ma / slipped`。
**建议每个物体都标一次**，把"不压扁又不滑脱"的电流窗口记下来，写进 `poses` 或备注。

## 5. 与电源限流 1.50 A 的关系（需要实测确认）

官方标称峰值 **3.5 A**，而我们限流锁在 **1.50 A**。这两者不是同一个量：

- `grasp.*_current_ma` 是**单电机相电流指令**；
- 电源显示的是**24 V 母线总电流**。

因此要**实测**：在夹持保持时读稳压电源显示的电流。

| 场景 | 电机电流指令 | 电源显示 | 结论 |
| :--- | ---: | ---: | :--- |
| 空载张开 | — | ≈0.20 A | 基线 |
| 夹海绵（轻） | 150 mA | 待填 | |
| 夹矿泉水瓶（重） | 250 mA | 待填 | |
| 极限尝试 | 600 mA | 待填 | 若接近 1.50 A 需停止并评审 |

**只要实测不触发限流（电源不进入 CC 模式、电压不跌落），1.50 A 就不是瓶颈。**
如果确实需要更大夹持力，必须走评审，不能私自改配置文件。

## 6. 已知限制

- 没有**力矩闭环**：电流是"上限"而不是"伺服目标"，负载变化时夹持力会浮动；
- 没有触觉（标准版），滑脱只能靠 **电流突变 + 角度漂移** 间接判断；
- `close_until_contact` 每 N 个周期读一次电流，最坏情况有 `N/50 s` 的延迟（默认 0.1 s）。
