# 2026-12-19 灵巧手网页手势台 M1

## 一、结论

1. **新做 `webgui/`**：three.js 本地网页手势台，复刻小红书 DexSkydive 那类交互——3D 手模型、斜视/掌心/侧面三视角、10 个主动关节滑条 + 数值输入、整组批量输入、预设手势、指尖实时距离。
2. **M1 完全离线**：只动网页里的模型，不连 MuJoCo、不碰 CAN，随便点都不会动硬件。
3. **`scripts/export_hand_web.py`** 从官方 `urdf/omnihand_right.urdf` + `mjcf/omnihand_right.xml` 生成 `webgui/public/hand.json`（层级/origin/axis/限位/网格 + 6 个被动关节的 `polycoef` 耦合），**渲染与仿真共用同一份模型**。
4. **关键验证**：用 numpy 复刻网页端 FK，与 MuJoCo（`scene.xml`）逐姿态比对指尖间距，**误差 0.0 mm**（open 197.8/230.3、peace_fit 122.0/21.3、食指捏 1.8），说明网页看到的姿势就是真机的姿势。
5. **新增 `tests/test_webgui_export.py`（5 项）**：结构、预设限位、网格齐全、FK 对齐 MuJoCo、手势语义（全伸张开 / 对捏靠近），全部通过。
6. 台账登记 `scripts/export_hand_web.py`，新增 VS Code 任务 `㉛ 打开手势台（网页预览）`。
7. **本机没有浏览器**（缺 `libnss3`、无 sudo），无法自动截图验证 UI，需要你在 Chrome/Edge 里打开确认。

## 二、时间线

| 时间 | 事件 | 结果 |
| :--- | :--- | :--- |
| 09:26 | 拿到帖子截图，拆出 5 个功能点（3D 预览 / 手型曲线 / 整组输入 / 单关节滑条 / 指尖距离） | 确定为 16 轴 4 指手，O10 是 10 主动 + 6 被动 |
| 09:30 | 确认 O10 用 URDF + 网格，node/npm 可用 | 决定用 three.js + Vite，前端算 FK |
| 09:36 | 写 `scripts/export_hand_web.py`，导出 hand.json + 9 个 STL | 10 主动 / 16 可动 |
| 09:40 | 写前端（three.js 层级、三视角、滑条、批量、预设、指尖距离） | `npm run build` 通过 |
| 10:05 | 发现被动关节必须随动（否则捏合看起来没合上） | 从 MJCF `<equality>` 导出 6 条 `polycoef` |
| 10:20 | 用 numpy/three 复刻 FK 与 MuJoCo 比对 | 逐姿态误差 0.0 mm |
| 10:40 | 补 pytest 5 项、台账、VS Code 任务 | 全部检查通过 |

## 三、分节详情

### 3.1 架构：前端算 FK，后端只执行

- 每帧从 Python 推几何会卡，所以 **three.js 在浏览器里自己算 FK**；后端（M2 起）只收"目标姿态"。
- 模型来源唯一：`urdf/omnihand_right.urdf` 提供层级/origin/axis/限位/网格，`mjcf/omnihand_right.xml` 提供"哪 10 个是主动关节"和"6 个被动关节怎么随动"。
- 输出 `hand.json` 结构：`links`（网格+visual origin）、`joints`（parent/child/xyz/rpy/axis/限位/active）、`fingers`（分组+配色+中文名）、`couplings`、`presets`。

### 3.2 前端功能（M1 已做）

| 功能 | 说明 |
| :--- | :--- |
| 3D 预览 | STL 逐 link 挂在关节层级下，指尖按手指配色小球；OrbitControls 旋转缩放平移 |
| 三视角 | 斜视 / 掌心 / 侧面（按模型包围盒自动取景） |
| 单关节 | 10 个主动滑条（度）+ 数值输入，实时夹到官方限位 |
| 整组输入 | 10 个数空格分隔 → 同步执行，顺序 拇指3 + 食指2 + 中指1 + 无名指2 + 小指2 |
| 预设手势 | 直接读 `poses.py`：全伸/预抓握/对捏/包握/握拳/食指捏/比耶/比耶紧/比耶贴合 |
| 指尖距离 | 拇指↔食指、拇指↔小指，实时 mm |
| 联动微调 | 勾选若干关节后 ±5° 整体偏移 |
| 被动关节 | 灰色不可调，但按 `polycoef` 实时随动显示 |

### 3.3 为什么必须做被动耦合

一开始把 6 个被动关节固定为 0，结果"对捏"时拇指-食指还有 88.8 mm、比耶贴合 62 mm，看起来根本没合上。
查 MJCF 发现 `<equality>` 给了 6 条多项式：

| 被动关节 | 驱动关节 | polycoef |
| :--- | :--- | :--- |
| thumb_pip | thumb_mcp | 0, 1.33 |
| thumb_dip | thumb_mcp | 0, 1.846, −0.853, 0.28 |
| index/middle/ring/pinky_dip | 对应 pip | 0, 2.192, −1.425, 0.747, −0.167 |

按它算被动角后，`index_thumb_pinch` 的拇指-食指 = **1.8 mm**，与 MuJoCo 记录的 1.77 mm 一致。

### 3.4 与 MuJoCo 的对齐结果

| 姿态 | 拇指-食指 | 拇指-小指 | 食指-中指 |
| :--- | ---: | ---: | ---: |
| open | 197.8 | 230.3 | 19.3 |
| pinch | 35.9 | 82.7 | 46.4 |
| power | 51.6 | 39.8 | 18.1 |
| fist | 57.7 | 34.3 | 17.6 |
| peace_fit | 122.0 | 21.3 | 33.9 |

上表 URDF-FK 与 MuJoCo 的 `R_*_tip` body 逐项相同（单位 mm，差 0.0）。注：之前记录的
"peace_fit 拇指-小指 1.3 mm"是**接触面/几何距离**，不是 tip 原点距离，两者不是一回事。

![网页同源模型渲染：peace_fit（同一份 hand.json 的 FK）](../../img/webgui_hand_peace_fit.png)

## 校验

```bash
python3 scripts/export_hand_web.py
cd webgui && npm install && npm run build
node webgui/scripts/check_fk.mjs        # 不开浏览器也能验模型
.venv/bin/pytest tests/test_webgui_export.py -q
```

- `hand.json`：24 links / 23 joints / 16 可动（10 主动 + 6 被动）/ 9 个网格。
- FK 与 MuJoCo 逐姿态误差 **< 0.5 mm**（实测 0.0）；预设姿态全部在官方限位内。
- `ruff check .`、`pytest`、`check_md_links.py`、`worklog_check.py`、`doc_index.py --check` 通过。

## 真机

**未涉及**。M1 是纯前端离线预览，不启动 `can0`、不下发任何指令。

## 限制与风险

1. **本机无浏览器**，UI 只做了构建与 FK 数值验证，实际渲染效果需要你在浏览器里看一眼。
2. 被动耦合系数取自官方 MJCF；若真机批次不同，`polycoef` 可能略有差异（接真机时以实测为准）。
3. 当前只画 4 指+拇指，视频那只手是 16 轴 4 指，我们是 5 指 10 主动，分组不同，交互一致。
4. M1 不做仿真与真机；接真机前必须完成 M4 的限速/看门狗/急停。

## 下一步

1. 你先在浏览器打开确认："拖滑条手会动、指尖距离合理、三个视角正常"。
2. M2：加 `backend/`（FastAPI + WebSocket + MuJoCo），网页姿态驱动仿真。
3. M3：手型曲线（Canvas 画一笔 → 多关节），这是帖子的核心交互。
4. M4：接真机（过 `SafeOmniHand`）。
