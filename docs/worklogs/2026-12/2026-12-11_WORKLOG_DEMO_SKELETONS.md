# 2026-12-11 WORKLOG DEMO_SKELETONS

## 结论

把 B 组能做的骨架补齐：Demo 1 姿态库与抓取脚本、Demo 2 视觉链路（检测/选择/标定）、
MuJoCo 模型加载器、关节映射表模板、上机就绪清单，以及 Obsidian 同步脚本。

## 改动

- `demos/demo1_grasp/`：`poses.py`（open/pre_grasp/pinch/power，导入即校验限位）、
  `grasp_demo.py`（dry-run 默认，`--yes` 才动）、`results/` 记录目录、README
- `demos/demo2_vision_grasp/`：`detect_tags.py`、`select.py`（纯逻辑）、`tag_map.yaml`、
  `calibrate_camera.py`、`vision_grasp.py`、README
- `sim/load_model.py`：MuJoCo 模型加载/静态检查/可视化
- `sim/JOINT_MAPPING.md`：真机 ↔ MuJoCo 映射表模板（待冯连鹏填、高源核）
- `docs/readiness.md`：上机就绪清单（硬件/环境/协作/安全）
- `scripts/sync_obsidian.sh`：日志与规划同步到 Obsidian 库
- 测试：新增 `tests/test_demos.py`、`tests/test_vision_select.py`

## 命令与结果

```bash
python3 -m pytest                                   # 67 passed
python3 demos/demo1_grasp/grasp_demo.py --object 海绵块   # dry-run 正常
python3 sim/load_model.py --static                  # joint=16，名称正确
```

## 真机

**未接真机，无任何动作。**

## 限制 / 风险

- 姿态库是保守起始值，未在真机上调过；首次上机用 `--speed-scale 0.5`。
- 本机没有安装 mujoco / pupil-apriltags，`sim/load_model.py` 只验证了 `--static` 路径。
- `calibrate_camera.py` 需要真实摄像头，尚未跑过。
- 视觉只做"看到 → 选姿态"，移动抓取仍需人工摆位。
- Obsidian 同步用 `rsync --update`，仓库里删掉的日志不会自动从库中删除。

## 明天第一件事

冯连鹏装 `.[sim]` 跑 `python3 sim/load_model.py`；高源装 `.[vision]` 跑 `detect_tags.py`。
