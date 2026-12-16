# 打印件

## 棋盘格（相机标定用）

- `chessboard_A4_landscape_9x6_25mm.pdf` —— **A4 横向**，9×6 内角点，方格 **25 mm**
- `chessboard_preview.png` —— 预览图（不要用它打印，会缩放）

**打印设置**：A4、横向、**缩放 100% / 实际大小**（关掉"适应页面/Shrink to fit"）、
黑白即可，建议 200 g 纸或打印后贴到硬纸板/亚克力板上（必须平整）。

**打印后自检**：用尺子量任意一格，**必须是 25.0 mm**；偏差 >0.5 mm 就重打。
PDF 里带了一根 100 mm 标尺，也可以直接用尺比。

**配合脚本**：

```bash
python3 demos/demo2_vision_grasp/calibrate_camera.py --cols 9 --rows 6 --square 0.025
```

用途：求相机内参（焦距/主点）与畸变系数；没有它，视觉测出的距离和 AprilTag 位姿都会偏。
