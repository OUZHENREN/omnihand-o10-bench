# Demo 2：单目视觉 / AprilTag 引导自动切换抓握范式

> **进度**：代码骨架与棋盘格标定板（`print/`）已就绪；Demo 1 稳定且相机就位后顺接推进（参考节奏 W3 起上机）。

主责：**高源**。说明与参考节奏见 [docs/demos.md](../../docs/demos.md)。

## 硬件

- 1080p、2.8 mm、无畸变、90° USB 免驱摄像头（带支架，固定不动）
- AprilTag `tag36h11`，边长 30–50 mm，打印后贴平

## 文件

| 文件 | 作用 |
| :--- | :--- |
| `detect_tags.py` | 拍一帧并检测 tag，打印 ID/位置/像素尺寸 |
| `select.py` | 纯逻辑：从检测结果里挑目标、给出姿态（可单测） |
| `tag_map.yaml` | tag ID → 物体 → 抓握姿态 的映射 |
| `calibrate_camera.py` | 棋盘格标定相机内参，写 `calib/camera.yaml` |
| `vision_grasp.py` | 最小闭环：检测 → 选姿态 → 可选执行 |

## 流程

```bash
# 1. 装依赖
pip install -e ".[vision]"

# 2. 确认能看见 tag（先不连手）
python3 demos/demo2_vision_grasp/detect_tags.py --camera 0

# 3. 标定内参（可选，建议做一次）
python3 demos/demo2_vision_grasp/calibrate_camera.py --camera 0

# 4. 视觉引导抓取（dry-run）
python3 demos/demo2_vision_grasp/vision_grasp.py --camera 0

# 5. 真机执行
python3 demos/demo2_vision_grasp/vision_grasp.py --camera 0 --yes --speed-scale 0.5
```

## 目标选择规则

`select.choose_pose()`：优先选**离画面中心最近**的已知 tag；距离接近时选**像素更大**（更近）的。
不认识的 tag 忽略；一个都没有就报错、不乱抓。

## tag 映射

改 `tag_map.yaml` 即可，不用改代码：

```yaml
default_pose: pinch
tags:
  0: {object: 海绵块, pose: power}
```

`pose` 必须是 `demos/demo1_grasp/poses.py` 里存在的姿态名。

## 半自动操作说明

- 现在只完成"看到 → 选姿态"；真正把手指移动到物体上方需要机械臂（寒假后）或人工摆位。
- 因此验收按"识别正确率 + 姿态切换正确率 + 人工摆位后抓取成功率"三项分别记。

## 这一项要做到什么程度

- 3 类物体 / 4 个 tag，连续 20 次，抓取成功率 ≥ 85%；
- 姿态切换正确率 ≥ 95%；
- 单次"看到 → 抓起" < 15 s（人工摆位不计入）。
