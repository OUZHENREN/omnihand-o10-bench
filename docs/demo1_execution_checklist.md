# Demo 1 上机执行清单（明日真机直接照做）

> 适用：09:00–13:00 真机时段；目标 **4 类物体各 10 次、成功率 ≥90%**。
> 数据先看结论、再跑：本清单把「仿真候选 → 电流标定 → 正式 10 次 → 汇总」串起来，避免盲试。

## 0. 上机前（每次必做）

- [ ] 稳压电源 **24.0 V / 限流 1.50 A**，ON/OFF 能立即断电；底座固定、手周围 30 cm 无人。
- [ ] `source .venv/bin/activate && ./scripts/pre_demo_check.sh`（自动拉起 can0 + 只读体检，全绿再继续）
- [ ] `python3 scripts/check_hardware.py`（10 关节、电压正常；`commu_except` 残留先断电重启清掉）
- [ ] `python3 scripts/open_pose.py --yes --speed-scale 0.3` 张开一次，确认无顶指/异响。

## 1. 每类物体的参数（仿真候选 + 建议电流起点）

> 仿真只给「姿态/闭合量」几何先验；**电流仍以真机标定为准**，下表只是起点，别当定值。

| 物体 | 抓法 | 仿真姿态 | scale | 建议电流起点 | 备注 |
| :--- | :--- | :--- | ---: | ---: | :--- |
| **球（50 mm 塑料硬球）** | **power** | power | 0.65 | 250–300 mA | **先抓这个**；光滑要够电流防滑，三指包住 |
| 海绵块 | power | power | 0.70 | 250–300 mA | 软、怕压扁，先小后大 |
| 纸杯 | pinch | index_thumb_pinch | 0.625 | 250–300 mA | 薄壁，别夹塌 |
| 积木 | pinch | index_thumb_pinch | 0.95 | 250 mA | 硬物，位置闭合为主 |
| 酸奶瓶 | pinch | index_thumb_pinch | 0.50 | 300 mA | 已标定过 300 mA 接近合到位 |
| 矿泉水瓶 | power | power | 0.80 | ⚠️ 暂缓 | 仿真候选包握不实（物体悬在掌前），先重筛再用 |

## 2. 每类物体：先标定电流窗口（每类一次）

```bash
# 球（50 mm 塑料硬球，先抓这个）
python3 scripts/calibrate_grasp.py --object 球 --pose power --currents 250,300,350 --hold 2 --yes --interactive --speed-scale 0.3
# 软物/捏合类
python3 scripts/calibrate_grasp.py --object 纸杯 --pose index_thumb_pinch --currents 200,250,300,350 --hold 2 --yes --interactive --speed-scale 0.3
# 硬物
python3 scripts/calibrate_grasp.py --object 积木 --pose index_thumb_pinch --currents 200,250,300 --hold 2 --yes --interactive --speed-scale 0.3
```

- 每档张开后**轻提**判断「滑脱/压扁」，记下"能捏住又不变形"的最低电流。

## 3. 正式 10 次（每类 10 次，务必如实记结果）

```bash
# 球（50 mm 塑料硬球）
python3 demos/demo1_grasp/grasp_demo.py --object 球 --pose power --yes --squeeze-current 300 --hold 1.5 --record --operator 高源 --speed-scale 0.3
# 软物：限力挤压
python3 demos/demo1_grasp/grasp_demo.py --object 纸杯 --yes --squeeze-current 300 --hold 1.5 --record --operator 高源 --speed-scale 0.3
# 硬物：接触闭合（不加 --squeeze-current）
python3 demos/demo1_grasp/grasp_demo.py --object 积木 --pose index_thumb_pinch --yes --hold 1.5 --record --operator 高源 --speed-scale 0.3
```

- 动作结束手张开后，终端会问 `本次结果? [o]ok / [s]lip / [c]rush / [f]ail`，**按实际填**（失败也要记，别都按回车成 ok）。

## 4. 汇总

```bash
python3 demos/demo1_grasp/analyze_results.py --plot
```

- 只看 `demo1_*.csv`/`sweep_*.csv` 抓取记录（`grasp_calib_*.csv` 不会被算进去）。
- 目标每类 ≥90%；不达标就回第 2 步调电流/姿态，再补测。

## 5. 抗扰动（50 N 推拉力计）

- 抓住后 PEAK 模式缓慢拉拔，记录峰值力与是否滑脱，写进 CSV 备注或单独记。

## 6. 收工

- [ ] `python3 scripts/open_pose.py --yes` 张开 → 断电 → 本地 commit。
- [ ] 追加当天工作日志（`docs/worklogs/2026-12/`）并 `./scripts/sync_obsidian.sh`。

## 异常处理

| 现象 | 处理 |
| :--- | :--- |
| `request timeout` / 读回数量异常 | 先断电重启手 + 重插适配器；确认已用读回重试版（12-21 修复） |
| 电流到限太早/几乎没合 | 电流档偏低（低于闭合自身负载），提高一档 |
| 滑脱 | 电流 +50 mA，或把抓取点移到更靠近指尖/瓶口 |
| 压扁/塌 | 降低电流；薄壁物优先瓶颈处 |
| 安全层中止 | 会自动张开；看提示，必要时直接断电 |
