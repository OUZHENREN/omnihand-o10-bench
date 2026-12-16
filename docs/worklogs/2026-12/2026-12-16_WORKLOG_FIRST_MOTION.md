# 2026-12-16 首次运动 · CAN-FD · 力控 · 交付基建

## 一、结论

1. **手动起来了**：张开/闭合双向通过，限位裁剪、停滞保护、温度保护全程生效。
2. **50 Hz 不是硬件问题**：USB 与 CAN 都能 46 Hz 流送；卡顿来自"每周期读反馈"的旧闭环写法，已改为 `stream` 模式。
3. **CAN-FD 打通**：1 Mbps / 5 Mbps，H/L 曾接反，对调后正常。
4. **标准版无触觉**：数量接口恒返回 7 路，按压读数恒 0，判据是"按压无响应"。
5. **官方混控在本机不生效**：改用"位置流送 + 电流监控 + 到限回退"，软物挤压真机验证有效。
6. **交付链贯通**：两个固定演示、23 项安全审计、整机环境脚本、开工手册、台账体系、v0.2.0/v0.2.1 发布。

## 二、时间线

| 时间 | 事件 | 结果 |
| :--- | :--- | :--- |
| 10:20–10:27 | Type-C 接入、`usbipd attach`、`check_hardware` | 通过（24.000 V / 10 关节） |
| 10:27–10:35 | 首次 `open_pose` 停滞 → 腾空手指仍停滞 → 排除机械卡位 | 指向指令频率 |
| 10:36–10:39 | 50/10/3.3 Hz 对比；加最小指令间隔 0.12 s | 双向通过 |
| 下午 | MiniCANFD 接入（PCAN 模式，无需刷固件）、`can0` 1M/5M | 链路就绪 |
| 下午 | H/L 接反排查 → 对调 → 10 关节可读 | CAN 应答恢复 |
| 下午 | 触觉真伪排查（序号超时 + 按压恒 0） | 确认无触觉 |
| 13:05–13:10 | CAN 上动作验证（0.12/0.06/0.02 s） | 50 Hz 停滞 → 当时误判"硬件不支持" |
| 13:15–13:30 | 开环流送定位真因（46 Hz、误差 0.02 rad） | 改 `trajectory_mode=stream` |
| 14:00–14:50 | 力控/标定/冒烟补齐；混控失效确认 | 改"位置+电流"路线 |
| 15:00–15:40 | 两个固定演示 + 安全审计 + 仓库基建 | 演示真机通过 |
| 16:10 | 断电重启复检 | 通信/温度两项降级为告警 |
| 17:00–19:15 | 合并 PR、v0.2.0/v0.2.1 发布、打印件、台账、流程简化 | 全部完成 |
| 20:00–22:15 | 安全清单单页、整手 STL、SW 网格答疑、日志流程改即时 | 全部完成 |
| 22:15–22:35 | 官方是否提供 STEP 核查；掌体尺寸实测 | 只有 STL；输出尺寸表 |

## 三、白天：让手动起来

### 3.1 USB 首次运动（10:20–10:40）

| 问题 | 根因 | 解决 |
| :--- | :--- | :--- |
| `open_pose` 停滞（第一次） | 掌心朝下压在泡棉上，手指被自重压住 | 抬起、掌心朝上、指尖悬空 |
| 腾空后仍停滞 | 50 Hz 下发约 2/3 指令被丢弃 | 新增 `safety.min_command_interval=0.12` |
| 收尾误报停滞 | 残差 <0.02 rad 时不可能有"推进" | 停滞判定改为绝对弧度 + 残留阈值 0.08 rad |
| `move_to` 超时偏紧 | 预算按标称 dt 算，未计伺服滞后 | 预算改为 `planned × interval × 5 + 5` |
| 手型误报不一致 | 解析把 `Unknown]` 的 `]` 带进值 | 正则取值，未知手型只提醒 |

指令频率对比（同一段 0.5 rad）：

| 策略 | 25 条后位移 | 结论 |
| :--- | ---: | :--- |
| 50 Hz（20 ms） | 0.160 rad | 约 1/3 生效 |
| 10 Hz（100 ms） | 0.131 rad（已到端） | 生效 |
| 0.25 插值 + 300 ms | 逐条生效 | 稳定 |

### 3.2 CAN-FD 接入（下午）

| 步骤 | 结果 |
| :--- | :--- |
| `usbipd list` | `0c72:0012 XCAN-USB FD`（PEAK 厂商号 → **PCAN 兼容模式**） |
| bind / attach | 成功，内核自动加载 `peak_usb`，`can0` 注册 |
| `bringup_can.sh` | `bitrate 1M / sample-point 0.80`、`dbitrate 5M / 0.75`、`<FD>`、`ERROR-ACTIVE` |

- **不需要刷 gs_usb 固件**，出厂即 PCAN 模式。
- 限制：`peak_usb` 不支持 loopback，无法自环空跑。
- 接线：手侧插头为 3 孔壳体 / 2 触点（宽 4.95 mm，疑似 GH1.25 3P）→ 剪线接 `H`/`L`、`G` 空；
  **H/L 曾接反**，对调后恢复。长期换 PH2.0/GH1.25 带线插头。

### 3.3 触觉真伪（结论：标准版无触觉）

| 证据 | 结果 |
| :--- | :--- |
| `get_num_of_tactile_sensors()` | 7（CAN）/ 0（USB 超时） |
| 各行点数 | THUMB 16 / INDEX 18 / MIDDLE 18 / RING 18 / LITTLE 18 / PALM 78 / DORSUM 102 |
| 序列号查询 | 全部超时 |
| **按压指尖** | **三轮 sum=0 / peak=0** |

官方说明书 4.3 节说明触觉是**协议固定 1–7 路**，故数量接口不可信。

### 3.4 CAN 上的动作与 50 Hz 真因

| 指令间隔 | 闭合 | 张开 | 结果 |
| ---: | ---: | ---: | :--- |
| 0.12 s | 0.70 s | 0.70 s | ✅ |
| 0.06 s | 1.57 s | 1.07 s | ✅ |
| 0.02 s（50 Hz） | 停滞 | 停滞 | ❌（当时的旧闭环写法） |

**更正记录**：当时结论"50 Hz 硬件不支持"是错的。改为开环流送后：

| 实验 | 结果 |
| :--- | :--- |
| 50 条开环流送 | 1.09 s = **46 Hz**，末端误差 0.017 rad |
| 0.94 rad / 0.25 s（≈3.5 rad/s） | 跟得上，误差 0.02 rad |
| 旧闭环 `move_to` | 被读回拖到 ~8 Hz，命令堆积 → 停滞 |

修复：`trajectory_mode: stream`（默认）。真机验证：

| speed_scale | 闭合 | 张开 | 末端误差 |
| ---: | ---: | ---: | ---: |
| 0.5 | 1.19 s | 1.18 s | 0.02 rad |
| 1.0 | **0.67 s** | **0.66 s** | 0.02 rad |
| 1.5 | 0.50 s | 0.49 s | 0.03 rad |

## 四、力控与演示

### 4.1 软件补齐（14:00–14:40）

| 项 | 交付 |
| :--- | :--- |
| 力/电流 | `get_currents` / `hold_with_current` / `close_until_contact` / `squeeze_to_current` / `release` / `settle` |
| 夹持标定 | `scripts/calibrate_grasp.py` + `docs/grasp_control.md`（1.50 A 实测表） |
| 姿态标定 | `scripts/calibrate_poses.py` → `config/poses.yaml` |
| 冒烟 | `scripts/smoke_real.sh`（默认只读） |

踩坑：官方 `active_joint_pos_to_actuator_input` 收到 numpy 标量会**静默返回空**，必须传 Python `float`。

### 4.2 力控真机验证（14:10–14:50）

| 项 | 结果 |
| :--- | :--- |
| 读角 / 换算往返 | 10 关节 ✅，误差 0.005 rad |
| 读电流 | 10 路 ✅（悬空 5–10 mA） |
| 空夹 `close_until_contact` | 绝对电流阈值误判（空夹 221 mA）→ 改**位置误差主判据**（0.053 rad，不误报） |
| `mix_control_by_pt` | **连发 10 帧电机不动**（`ctrl_mode=3` 但 `tgt_posi=0`）→ 放弃混控 |

替代方案真机结果：

| 场景 | 结果 |
| :--- | :--- |
| 揉成团的手套 | 电流 60 → **343 mA**，确实在挤压 |
| 一包纸巾（限 250 mA） | 停在 286 mA，回退 0.03 rad 后保持 ~13 mA |
| 空夹 | `contacted=False`，不误报 |

### 4.3 固定演示 + 安全审计（15:00–15:40）

- 姿态：`fist`、`index_thumb_pinch`（食指+拇指捏合，其余三指保持张开）
- 脚本：`demos/demo1_grasp/fixed_demos.py --demo quick|pinch`
- 真机：quick 2 次（43/45 mA）、pinch 2 次（50/52 mA），温度峰值 45 ℃
- 新增 `scripts/pre_demo_check.sh`（演示前只读预检）

安全加固：

| 新增 | 作用 |
| :--- | :--- |
| 停止自动回退 0.05 rad | 硬物顶住卸力（700 mA → 14 mA） |
| `check_temperature()` | ≥70 ℃ 中止 |
| `preflight()` | 硬错误阻断，通讯残留告警 |
| smoothstep 缓动 | 起停平滑，时长 ×1.5 保证峰值速度 |
| `hold_current_ma` 200 → 350 | 厚软物体不一碰就停 |

## 五、断电复检与加固（16:10）

| 项 | 结果 |
| :--- | :--- |
| CAN/驱动/电压/关节 | ✅ 正常（错误计数 0） |
| `commu_except` | ⚠️ 7–8 关节为 True，但 5 次查询 0 超时、集合每次变化 → 固件标志未清零，降级告警 |
| 温度 | ⚠️ 空载 37–45 ℃，重启后不降 → 传感器偏置 |

据此改为 **绝对 70 ℃ + 相对升温 15 ℃** 双判据（S24、S25）。

## 六、交付基建（17:00–19:15）

### 6.1 发布

| 动作 | 结果 |
| :--- | :--- |
| PR #5/#6/#7 合并 | `main = 0107e40` |
| `v0.2.0` Release | SDK 76.18 MB + `requirements-lock.txt` 已上传 |
| `v0.2.1` Release | 说明自动生成（台账/开工手册/棋盘格） |

### 6.2 三个坑

1. **脚本在 git 里全是 100644** → 师弟 clone 后 Permission denied。
   修：`git update-index --chmod=+x` 修正 21 个脚本 + CI 加执行位检查。
   （本机 `core.fileMode=false`，`chmod` 不进 git。）
2. **`requirements-lock.txt` 含本地路径**（`file:///home/oy/...`）→ 别人装必炸。
   修：过滤本项目/官方包/torch，重生成 129 个包、0 本地路径；文档补"先装 torch 再装 lock"。
3. **大文件上传 408** → `gh_release_upload.sh` 改为复用 Release + 3 次重试 + 关 `Expect:`。

### 6.3 打印件（相机标定）

| 文件 | 纸张 | 内角点 | 方格 |
| :--- | :--- | :--- | :--- |
| `chessboard_A4_9x6_25mm.pdf` | A4 横向 | 9×6 | 25 mm |
| `chessboard_A3_15x10_20mm.pdf` | A3 横向 | 15×10 | 20 mm |
| `chessboard_A4_15x10_15mm.pdf` | A4 横向 | 15×10 | 15 mm |

### 6.4 台账与手册

- `docs/manifest.yaml` → `scripts/doc_index.py --write` 生成 `docs/index.md`，CI `--check` 防漏登记
- `docs/decisions.md` D1–D8；`docs/kickoff.md` 开工手册；`docs/safety_checklist.md` 单页清单
- 修掉 4 处与新版排期冲突的表述（Demo2/3 是否暂停等）

### 6.5 流程简化

本地随时 commit，远程只在"一块功能做完"时推，main 仅里程碑合并；删除 `dev/integration` 与 `feat/*`。

## 七、晚间（20:00–22:15）

| 项 | 交付 |
| :--- | :--- |
| 安全清单 | `docs/safety_checklist.md`（22 项）+ `print/safety_checklist_A4.pdf`（一页，带签字栏） |
| 整手 STL | `scripts/export_hand_stl.py` → 左右各一个单文件 STL（mm，包围盒 71.9×179.8×188.5） |
| 掌体平滑 | `print/r_palm_smooth_mm.stl`（67,954 → 25,000 面，Taubin 20 轮） |
| 日志流程 | **取消定时任务**，改为"有进展即记 + 立即同步 Obsidian"，写入 `AGENTS.md` 等 |

坑：官方 `omnihand_right.xml` 的 `<include>` 被注释，单独加载报 `unknown default class name 'plastic_collision'`；
脚本自动补齐资产，临时 XML 写 `/tmp`（`assets/` 保持只读）。

### 7.5 掌体尺寸实测（22:15–22:35）

- 核查官方渠道：description 仓库 21 个 STL、SDK 无 release、官网只给 URDF+3D 模型 → **官方无 STEP/B-rep**（第三方有付费转换件，标注"不可修改、无参数"）。
- 从 `r_palm.STL` 实测（薄壳网格）：外包络 **63.4 × 85.9 × 113.5 mm**；沿 Z 截面表；腕端面约 47 × 58 mm；
  端面两处空腔等效 φ16.6 / φ18.8。
- **4×M4 孔距无法从网格得到**（外壳未建孔），需实物拓印/卡尺。
- 产出：`docs/palm_dimensions.md` + `print/palm_3views.png`（三视图）。

## 八、验证

```text
ruff check .                ✅
pytest                      ✅ 112 passed（干净 venv 同样 112 passed）
doc_index.py --check        ✅ 台账一致
check_md_links.py           ✅
干净 clone（dev/lead）      ✅ 执行位 755、112 passed、编译通过
左右整手 STL                ✅ 包围盒一致、预览渲染正常
```

## 九、真机状态

- 白天：**有动作**（张开/闭合、握拳、捏合、挤压），限流 1.50 A，手部悬空。
- 晚间：只读待机 **24.00 V / 0.105 A / 2.52 W**。
- 待办：线束加固（端子拧紧 + 电工胶布 + CAN/电源分束）。

## 十、限制与风险

1. 无真实力闭环（混控失效），夹持力靠电流标定近似。
2. 无触觉（标准版），滑脱检测只能靠电流/位置/视觉。
3. 电源限流 1.5 A < 峰值 3.5 A，五指的合力受限。
4. 掉线后手保持当前姿态；无硬件急停（软件停止 ≠ 断电）。
5. 温度读数偏置大（37–45 ℃ 基线），只能做粗保护。
6. PCAN 模式不支持 loopback，空跑自检不可用。
7. 完整清单见 `docs/safety_audit.md`（23 项，S1–S25）。

## 十一、下一步

1. **W1（12.17 起）**：高源 `--role real` 复跑全部动作 + 底座 CAD；冯连鹏 `--role sim` + 关节映射。
2. 关掉 `protect-main` 规则集，里程碑本地合并后直接推 main。
3. 打印棋盘格；相机到货后 `calibrate_camera.py` 标定。
4. 线束加固；GH1.25/PH2.0 带线插头到货后替换剪线接法。
