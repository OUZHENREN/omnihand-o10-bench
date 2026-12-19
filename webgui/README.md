# O10 手势台（webgui）

灵巧手的前端手势台，对标小红书 / DexSkydive 那类"网页里画/拖就能摆手势"的界面。
当前是 **M1：纯本地点三预览**，不接仿真、不接真机，随便点都不会动硬件。


## 跑起来

```bash
cd webgui
npm install          # 第一次
npm run dev          # 打开终端里给的 http://127.0.0.1:5173
node scripts/check_fk.mjs   # 可选：不开浏览器，验证模型/耦合是否正常
```

浏览器用 Chrome / Edge（需要 WebGL）。

## 现在能做什么

- 3D 手模型，鼠标拖动旋转、滚轮缩放、右键平移；**斜视 / 掌心 / 侧面** 三个预设视角。
- 10 个主动关节滑条 + 数值输入，实时动。
- **整组输入**：把 10 个角度（单位 °）粘进去，点"同步执行"。
- **预设手势**：直接读 `demos/demo1_grasp/poses.py`（全伸 / 对捏 / 比耶…）。
- **指尖距离**：拇指↔食指、拇指↔小指，实时 mm（判断"捏上没有"）。
- **联动微调**：勾选若干关节，±5° 整体偏移。

## 数据从哪来

`npm` 之前先跑一次导出（改了模型/姿态后要重跑）：

```bash
python3 scripts/export_hand_web.py
```

它把官方 `assets/omnihand_description/urdf/omnihand_right.urdf`（关节层级、origin、axis、限位、网格）
和 `mjcf/omnihand_right.xml`（哪些是 10 个主动关节）合成 `public/hand.json`，并拷贝 STL。
**渲染和 MuJoCo/真机共用同一份官方模型**，所以网页上的手势位置就是真的位置。

## 还没做（下一步）

| 里程碑 | 内容 |
| :--- | :--- |
| M2 | 接 FastAPI + MuJoCo，网页动作驱动仿真 |
| M3 | 手型曲线：画一笔 → 多关节同时动 |
| M4 | 接真机（过 `SafeOmniHand`，限速 + 看门狗 + 急停） |
| M5 | 自然语言 → 手势（结构化输出 + 限位校验） |

安全：M1 完全离线，不碰 CAN；接真机前不要跳过 M4 的安全项。
