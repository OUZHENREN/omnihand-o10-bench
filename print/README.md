# 打印件

## 棋盘格标定板（Demo 2 相机标定用）

| 文件 | 纸张 | 内角点 | 方格 | 板面 | 适用 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `chessboard_A4_9x6_25mm.pdf` | A4 横向 | 9×6 | 25 mm | 250×175 mm | **默认，最常用** |
| `chessboard_A3_15x10_20mm.pdf` | A3 横向 | 15×10 | 20 mm | 320×220 mm | 广角/大视野相机（角点多更稳） |
| `chessboard_A4_15x10_15mm.pdf` | A4 横向 | 15×10 | 15 mm | 240×165 mm | 没有 A3 打印机时的备用版 |

`*_preview.png` 只是预览，**不要拿它打印**（会缩放）。

## 打印设置（三个都一样）

```text
纸张：按文件名选 A4 / A3     方向：横向
缩放：100% / 实际大小（务必关掉"适应页面 / Fit to page"）
颜色：黑白即可
建议：200 g 纸；或打印后贴到硬纸板/亚克力板，必须平整
```

**打印后自检**：用尺子量任意一格，必须等于标称值（25.0 / 20.0 / 15.0 mm），
PDF 底部有 100 mm 标尺可直接比对。偏差 >0.5 mm 请重打。

## 配合脚本

```bash
# 9×6 / 25 mm（默认）
python3 demos/demo2_vision_grasp/calibrate_camera.py --cols 9 --rows 6 --square 0.025

# 15×10 / 20 mm
python3 demos/demo2_vision_grasp/calibrate_camera.py --cols 15 --rows 10 --square 0.020

# 15×10 / 15 mm
python3 demos/demo2_vision_grasp/calibrate_camera.py --cols 15 --rows 10 --square 0.015
```

## 整手合并 STL（CAD 参考用）

- `omnihand_right_assembled.stl` / `omnihand_left_assembled.stl` —— 按 MuJoCo 零位位姿把 21 个零件拼成**单个 STL**，单位 mm
- 生成：`python3 scripts/export_hand_stl.py --side right`（或 `left`）
- 用途：底座 CAD 避让、干涉检查；**不是**打印件（打印请用 `cad/`）
- 注意：官方 `omnihand_right.xml` 的 `<include>` 被注释了，脚本会自动补齐，不用手改 `assets/`

## 上机安全清单（每场演示前）

- `safety_checklist_A4.pdf` —— **A4 一页**，22 项勾选 + 签字栏，直接打印贴在工位
- 源文件：`docs/safety_checklist.md`；改了源文件后重新生成：
  `python3 print/make_safety_checklist.py`

## 想生成别的尺寸

```bash
python3 print/make_chessboard.py --inner-cols 11 --inner-rows 8 --square-mm 20 --paper A3
```

放不进所选纸张时会直接报错并说明原因（比如 15×10、20 mm 放不进 A4）。
