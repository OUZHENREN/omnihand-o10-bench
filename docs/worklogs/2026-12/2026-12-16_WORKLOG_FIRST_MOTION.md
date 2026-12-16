# 2026-12-16 WORKLOG FIRST_MOTION

## 结论

**首次让手动起来，并且成功**：张开（→ 全伸 0.02 rad）与闭合（→ 半握 0.44 rad）双向都通过，
速度减半、限位裁剪、停滞保护全程生效。同时查清了 USB 直连的一个硬限制：
**高频指令会被丢弃**，已用"最小指令间隔"修好，并把结论写进配置。

## 时间线

| 时间 | 事项 | 结果 |
| :--- | :--- | :--- |
| 10:20–10:23 | 插 Type-C、上电、Windows 识别 COM11 | 通过 |
| 10:23 | `usbipd attach --busid 1-4` | `/dev/ttyACM0` 出现 |
| 10:23 | `check_hardware --connection usb` | 通过（24.000 V / 10 关节 OK / 触觉 0） |
| 10:27 | 第一次 `open_pose` | **停滞**：手指被压在泡棉下 |
| 10:28–10:33 | 腾空手指后重跑 | 仍停滞 → 排除机械卡位 |
| 10:34 | 读错误码/电流/温度 | 全部正常（0 错误、4–16 mA、27–32 °C） |
| 10:35 | 手动 0.10 rad 单步测试 | **能动** → 指向指令频率问题 |
| 10:36 | 50 Hz / 10 Hz / 3.3 Hz 对比测试 | **50 Hz 只约 1/3 指令生效** |
| 10:37 | 加入"下发→等到位"逻辑 | 收尾阶段误判停滞（已修） |
| 10:39 | 改为最小指令间隔 0.12 s | 闭合 0.3 s、张开 0.7 s，双向通过 |

## 关键实测数据

**指令频率对比**（同一段 0.5 rad 行程）：

| 策略 | 25 条指令后实际位移 | 结论 |
| :--- | :--- | :--- |
| 50 Hz（20 ms） | 0.160 rad | 约 1/3 生效，其余被丢 |
| 10 Hz（100 ms） | 0.131 rad（已到机械端） | 生效 |
| 手动 0.25 插值 + 300 ms | 逐条都生效 | 稳定 |

**运动验证**（speed_scale=0.5，`min_command_interval=0.12`）：

```text
闭合到 pre_grasp : 0.3 s -> [0.152, -0.417, 0.245, -0.041, 0.438, 0.441, 0.016, 0.441, 0.018, 0.439]
张开回 0         : 0.7 s -> [0.002, -0.007, 0.002, -0.006, 0.017, 0.024, 0.004, 0.020, 0.006, 0.021]
```

每周期步长 = 名义速度 2.0 × 0.5 × 0.12 s = 0.12 rad，仍受 `max_step_rad=0.15` 兜底。

## 问题与解决

| 问题 | 根因 | 解决 |
| :--- | :--- | :--- |
| `open_pose` 停滞（第一次） | 手掌朝下压在泡棉上，蜷曲手指被自身重量压住 | 抬起/掌心朝上，指尖悬空 |
| 腾空后仍停滞 | USB 串口 50 Hz 下发时约 2/3 指令被固件丢弃 | 新增 `safety.min_command_interval`（USB 用 0.12） |
| 收尾阶段误报停滞 | 残差小于 0.02 rad 时不可能有"推进"，被判定卡住 | 停滞判定改为绝对弧度 + 残差阈值 0.08 rad |
| `move_to` 超时偏紧 | 预算按标称 dt 计算，未考虑伺服滞后 | 预算改为 `planned × interval × 5 + 5` |
| 手型误报"不一致" | 解析把 `Unknown]` 的 `]` 带进值里 | 正则取值，未知手型只提醒不阻塞 |

## 改动

- `core_sdk/safety_guard.py`：最小指令间隔、自适应超时、弧度制停滞判定、`OMNIHAND_CONNECTION` 覆盖
- `config/o10_config.yaml`：新增 `safety.min_command_interval: 0.12`（CAN 链路可改 0）
- `.vscode/tasks.json`（18 个任务）+ `.vscode/settings.json`
- `scripts/open_pose.py`、`smoke_test_socketcan.py`：新增 `--connection`
- `core_sdk/hardware.py`：手型解析修复
- 测试：90 项通过

## 真机

**有动作**：张开 + 闭合各一次，全程 `speed_scale=0.5`、限流 1.50 A、手部悬空。

## CAN-FD 适配器接入（当天下午）

MiniCANFD 到货，接入过程与结果：

| 步骤 | 结果 |
| :--- | :--- |
| `usbipd list` 识别 | `1-6  0c72:0012  XCAN-USB FD`（PEAK 厂商号 → **PCAN 兼容模式**） |
| `usbipd bind --busid 1-6`（Windows 管理员） | 成功，状态变 Shared |
| `usbipd attach --wsl --busid 1-6` | 成功 |
| 内核自动绑定 | `peak_usb` 自动加载，`dmesg` 显示 `PEAK-System PCAN-USB FD v2 fw v3.2.0`，`can0` 注册 |
| `bringup_can.sh` | **参数全部被接受**：`bitrate 1000000 sample-point 0.800` / `dbitrate 5000000 dsample-point 0.750` / `<FD>` / `ERROR-ACTIVE` |

**结论**：板子、驱动、CAN-FD 配置链路已就绪，只差手侧 CAN 线的物理转接。
**不需要刷 gs_usb 固件**——出厂即 PCAN 模式。

已知限制：`peak_usb` **不支持 loopback 控制模式**（`ip link ... loopback on` 报错），
因此无法"空跑自环"，收发验证必须等接上手。

待办：手侧 CAN 插头为 **3 孔壳体 / 2 个金属触片**（宽 4.95 mm，疑似 GH1.25 3P），
需买带线插头（已列采购清单），到货后接 `H` / `L`、`G` 空。

## 触觉真伪排查（下午，结论：确认无触觉）

CAN 通了以后 `check_hardware.py` 报"7 个触觉传感器"，一度误判为触觉版。逐层验证后推翻：

| 证据 | 结果 |
| :--- | :--- |
| `get_num_of_tactile_sensors()` | 7（CAN）/ 0（USB，查询超时） |
| 各路点数 | THUMB 16 / INDEX 18 / MIDDLE 18 / RING 18 / LITTLE 18 / PALM 78 / DORSUM 102 |
| 序列号查询 | **全部超时，SN 为空** |
| **按压指尖后读数** | **三轮全部 sum=0、peak=0** |

查官方《OmniHand 灵巧手产品使用说明书》4.3 节：通信协议里触觉传感器是**固定定义 1–7 路**，
所以标准版固件同样返回完整传感器表——**数量接口不可信**。按压无响应才是判据。
**结论：实物为标准版（无触觉），与采购一致。**

已修正：README / official.md / first_power_on.md 的表述，`check_hardware.py` 现在打印
7 路点数与 sum/peak，并提示"按压复测"。

## CAN-FD 下的动作验证（13:05–13:10）

H/L 对调后 CAN 应答恢复，`check_hardware` 读满 10 关节。随后在 CAN 上做动作测试：

| 指令间隔 | 闭合到 pre_grasp | 张开回 0 | 结果 |
| ---: | ---: | ---: | :--- |
| 0.12 s | 0.70 s | 0.70 s | ✅ |
| 0.06 s | 1.57 s | 1.07 s | ✅ |
| 0.02 s（50 Hz） | 停滞 | 停滞 | ❌ |

**结论**：50 Hz 高频下发在这只手的固件/SDK 版本上不可靠，**USB 与 CAN 表现一致**，
与传输层无关。`safety.min_command_interval` 保持 **0.12**（当前最快且稳定）。
实际关节速度约 0.6–0.7 rad/s（speed_scale=0.5，名义 1.0 rad/s），与限速模型吻合。

## 50 Hz 问题的真正原因与修复（13:15–13:30）

先前结论"50 Hz 不可靠"**是错的**，真因在自研封装而不是硬件。

| 实验 | 结果 |
| :--- | :--- |
| 开环流送 50 条（不读反馈） | 耗时 1.09 s = **46 Hz**，末端误差 0.017 rad |
| 0.94 rad / 0.25 s（≈3.5 rad/s） | 仍跟得上，末端误差 0.02 rad |
| 旧闭环 move_to（每周期读反馈） | 被读回往返拖到 ~8 Hz，高频时命令堆积 → 停滞 |

**结论：手的通信与伺服本身支持 50 Hz，是"每周期读一次反馈"的闭环写法把频率压死了。**

修复：`core_sdk` 新增 `trajectory_mode: stream`（默认）——读一次起点，按 `control_hz`
定频流送插值轨迹，逐点过限位，末端读回校验并告警。旧写法保留为 `closed_loop`。

真机验证（CAN-FD）：

| speed_scale | 闭合（pinch） | 张开 | 末端误差 |
| ---: | ---: | ---: | ---: |
| 0.5 | 1.19 s | 1.18 s | 0.02 rad |
| 1.0 | **0.67 s** | **0.66 s** | 0.02 rad |
| 1.5 | 0.50 s | 0.49 s | 0.03 rad |

测试：95 项通过。

## 软件补齐：力控 / 标定 / 冒烟（14:00–14:40）

| 项 | 交付 |
| :--- | :--- |
| 力/电流闭环 | `get_currents` / `hold_with_current`（`mix_control_by_pt`）/ `close_until_contact` / `release`；角度↔编码换算封装 |
| 夹持标定 | `scripts/calibrate_grasp.py` + `docs/grasp_control.md`（含 1.50 A 实测记录表） |
| 姿态标定 | `scripts/calibrate_poses.py` → `config/poses.yaml`，`get_pose` 自动优先标定值 |
| 中途反馈 | stream 模式每 N 周期读电流，超阈值提前停止（`last_move_info`） |
| 冒烟 | `scripts/smoke_real.sh`（默认只读，`--move` 才动） |
| 文档修正 | AGENTS.md 的 SDK demo 路径改为实际 `third_party/omnihand_sdk/linux/...` |

踩坑：官方 Solver 的 `active_joint_pos_to_actuator_input` 收到 numpy 标量会**静默返回空向量**，
必须传纯 Python `float`——已在封装里强制转换并加断言。

测试：102 项通过（fake hand）。

### 力控真机验证（14:10–14:50）

手恢复供电后逐项验证：

| 项 | 结果 |
| :--- | :--- |
| 读关节角 | 10 个 ✅ |
| 角度↔编码往返 | 误差 **0.005 rad** ✅ |
| 读电流 | 10 路 ✅（悬空 5–10 mA） |
| `hold_with_current(100)` | 混控下发成功，实测电流跟随 ✅ |
| 空夹 `close_until_contact` | 首版用绝对电流阈值 → **误判接触**（空夹 221 mA） |

**关键修正**：接触判据从"电流绝对值"改为"**位置误差**"——空夹时角度误差仅 0.053 rad，
被挡住会迅速拉大。三判据并存（角度误差 0.12 rad / 电流绝对 300 mA / 增量 250 mA）。

复测：空夹 `contacted=False, completed`，角度误差 0.053 rad ✅ 不再误报。

**又一个大坑：混控在本机不生效。** 连发 10 帧 `mix_control_by_pt`（位置改动明显、
电流 300–400 mA），`get_all_joint_positions()` 一个 tick 都不变；返回的 `MixCtrl`
`ctrl_mode=3` 但 `tgt_posi=0`，与下发值不符。官方 demo 同参数也无法驱动。
→ 放弃混控，改为**「位置流送 + 电流监控 + 到限回退」**（`squeeze_to_current`），
这条路真机验证有效：

| 场景 | 结果 |
| :--- | :--- |
| 揉成团的手套 | 电流从 ~60 升到 **343 mA**（说明确实在挤压软物） |
| 一包纸巾（限 250 mA） | 停在 **286 mA**，回退 0.03 rad 后保持电流 ~13 mA |
| 空夹 pre_grasp | `contacted=False`，角度误差 0.053 rad，不误报 |

## 固定演示动作 + 安全审计（15:00–15:40）

**两个固定演示（按负责人需求定稿）**
- 姿态：`fist`（五指全屈）、`index_thumb_pinch`（食指+拇指捏合，其余三指 pip≈0.02 保持张开）
- 脚本：`demos/demo1_grasp/fixed_demos.py --demo quick|pinch`
  - `quick`：握拳 ↔ 张开，`--speed 1.0`，展示响应速度
  - `pinch`：食指+拇指捏合，其余三指不动（🤌），`--speed 0.5`
  - 均带 preflight、电流保护、`try/finally` 张开
- 真机验证：quick 2 次（43/45 mA）、pinch 2 次（50/52 mA），温度峰值 45 ℃
- 新增 `scripts/pre_demo_check.sh`：演示前只读预检（接口/驱动/电压/温度/错误标志）

**安全加固（对应 `docs/safety_audit.md`）**

| 新增 | 作用 |
| :--- | :--- |
| 停止后自动回退 0.05 rad | 硬物顶住时卸力（实测 700 mA → 14 mA） |
| `check_temperature()` | 每 N 周期测温，≥70 ℃ 中止 |
| `preflight()` | 硬错误（过温/过流/堵转/电机异常）阻断；通讯残留告警；角度越界告警 |
| smoothstep 缓动 | 起停平滑，且时长补偿保证峰值速度=名义上限 |
| `hold_current_ma` 200 → 350 | 厚软物体不再"一碰就停" |

**记录在案、软件无法修复**（详见文档 S12–S23）：无真实力闭环（混控失效）、无触觉、
电源 1.5 A vs 峰值 3.5 A、掉线后手保持姿态、无硬件急停、零位未标定、
PCAN 模式不支持 loopback 等。

测试：111 项通过。

## 断电重启后的复检（16:10）

| 项 | 结果 |
| :--- | :--- |
| CAN/驱动/电压/关节 | ✅ 全部正常（错误计数 0，10 关节可读） |
| `commu_except` | ⚠️ 仍有 7–8 个关节为 True，但 5 次查询 **0 次超时**，且集合每次变化 → 固件标志未清零/语义为"曾发生"，降级为告警 |
| 温度 | ⚠️ 空载读数 **37–45 ℃**，与刚重启不符 → 疑似传感器偏置 |

**据此加固**：温度保护改为"绝对 70 ℃ **+ 相对升温 15 ℃**"双判据（`max_temperature_rise_c`），
避免绝对阈值把正常状态判成过热。已记入 `docs/safety_audit.md` S24、S25。

## 仓库基建与"零折腾"改造（15:00–15:40）

| 交付 | 说明 |
| :--- | :--- |
| `.gitattributes` | `*.STL -text`、`*.xml eol=lf`，防 Windows/WSL 交叉 clone 损坏模型 |
| `.github/CODEOWNERS` + PR/Issue 模板 | 文件归属与"怎么验证"的强制格式 |
| `scripts/bootstrap.sh` | 一条命令：系统包→venv→torch→依赖→SDK→自检 |
| `scripts/setup_workstation.sh --role sim\|real\|all` | 按角色安装；自动写 `MUJOCO_GL=egl`；检测 GPU 选 cu124/CPU |
| `scripts/setup_permissions.sh` | 一次性 setcap + udev + systemd，之后 CAN 不再要 sudo |
| `scripts/export_env.sh` + `requirements-lock.txt` | 环境导出，便于迁移到师弟电脑 |
| `scripts/fetch_sdk.sh` | SDK 下载/安装独立出来，`setup_env.sh` 改为调用 |
| `docs/handover.md` / `faq.md` / `sim_setup_wsl.md` / `tech_stack.md` | 新人 5 步、12 个坑、仿真环境、技术栈结论 |
| `.vscode/tasks.json` | 纳入版本管理；**29 个任务全部去掉 sudo** |

验证：`check_hardware.py` 免密通过（24000 mV / 10 关节）；`MUJOCO_GL=egl` 与 `osmesa` 均渲染成功；
`sim/train_smoke.py` PPO 32 步 0.1 s 完成；112 项测试通过。


## 晚间收尾：发布 / 打印件 / 台账 / 流程简化（17:00–19:15）

### 发布链路

| 动作 | 结果 |
| :--- | :--- |
| 合并 PR #5/#6/#7，main 更新 | `main = 0107e40`（含全部今日改动） |
| 打 tag `v0.2.0` + Release | 附件 `omnihand_sdk_v1.1.13.zip`（76.18 MB）+ `requirements-lock.txt` 已上传 |
| 打 tag `v0.2.1` + Release | 说明自动生成（管理台账/开工手册/棋盘格） |
| 修复大文件上传 408 | `gh_release_upload.sh` 改为复用已有 Release + 3 次重试 + 关 `Expect:` |

### 发现的坑（重要）

1. **脚本在 git 里全是 100644**：师弟 clone 后 `./scripts/*.sh` 直接 Permission denied。
   修复：`git update-index --chmod=+x` 修正 21 个脚本，并在 CI 加"执行位检查"。
   注意：本机 `core.fileMode=false`，`chmod` 不会进 git，必须用 `update-index --chmod`。
2. **`requirements-lock.txt` 含本地路径**（`omnihand @ file:///home/oy/...`），师弟装必炸。
   修复：`export_env.sh` 过滤本项目/官方包/torch；重生成 129 个包、0 本地路径；
   文档补充"先装 torch 再装 lock"（否则拉 2 GB CUDA 版）。
3. tag `v0.2.1` 建在 `dev/lead`（合并前），但该提交已在 main 历史内，内容一致，未重打。

### 打印件（相机标定）

`print/` 生成三张 A4/A3 棋盘格 + 通用生成器 `make_chessboard.py`：

| 文件 | 纸张 | 内角点 | 方格 |
| :--- | :--- | :--- | :--- |
| `chessboard_A4_9x6_25mm.pdf` | A4 横向 | 9×6 | 25 mm（默认） |
| `chessboard_A3_15x10_20mm.pdf` | A3 横向 | 15×10 | 20 mm |
| `chessboard_A4_15x10_15mm.pdf` | A4 横向 | 15×10 | 15 mm（无 A3 备用） |

要求 100% 实际大小打印，打完量一格校验；已复制到 `C:\Users\Public\`。

### 文档管理（台账化）

- `docs/manifest.yaml` 为唯一事实来源 → `scripts/doc_index.py --write` 生成 `docs/index.md`；
  CI 跑 `--check`，漏登记/文件缺失/台账过期直接红。
- `docs/index.md`：阶段状态 / 分工 / 文档台账（负责人·受众·时机）/ 脚本台账 / 每日流程 / 关键决策。
- `docs/decisions.md`：D1–D8（CAN-FD、stream 50Hz、混控不可用、无触觉、Python、分支、温度、接触判据）。
- `docs/kickoff.md`：师弟第一天 3 步 + 第一周任务 + 命令速查 + 安全红线。
- 修掉 4 处与新版排期的矛盾（AGENTS/demos/readiness/open_source 仍写"Demo2/3 暂停"）。

### 流程简化（按负责人要求）

今天为了合并反复手动点 PR 太繁琐。改为：**本地随时 commit 存档，远程只在"一块功能做完"时 push，main 只在里程碑合并一次**。
删除 `dev/integration`，取消 `feat/*`；建议关闭 `protect-main` 规则集。

### 验证

```text
ruff check .              ✅
pytest                    ✅ 112 passed（干净 venv 同样 112 passed）
doc_index.py --check      ✅ 台账一致
check_md_links.py         ✅
干净 clone（dev/lead）    ✅ 执行位 755、112 passed、编译通过
```

### 真机

只读状态：24.00 V / 0.105 A / 2.52 W 待机（晚间未做动作）。
线束加固待办：端子拧紧 + 电工胶布 + CAN/电源分束。

## 限制 / 风险

- **USB 直连不适合精细操作**：控制频率实测量级 ~8 Hz，且回读会先回显指令值；
  CAN-FD 已打通，正式链路用它。
- 50 Hz 已可用（stream 模式），限制解除；但**力矩闭环**尚未实现，
  Demo 1 的抗扰动仍按"位置 + 电流限幅"处理，后续可用 `mix_control_by_pt/pvt` 升级。
- 官方定位：CAN-FD 是控制主链路（1 Mbps / 5 Mbps），USB 是调试/过渡。
- CAN 模块到货后需重新验证限位与速度，并把 `min_command_interval` 调回 0。

## 下一步

1. 明天 W1 开始：高源 `bootstrap.sh --role real` 复跑全部动作 + 底座 CAD；冯连鹏 `--role sim` + 关节映射。
2. 关闭 `protect-main` 规则集（Settings → Rules → Rulesets → Disable），以后里程碑本地合并后直接推 main。
3. 打印棋盘格（`print/` 三张，A4 9×6 25 mm 为默认），相机到货后做 `calibrate_camera.py`。
4. 线束加固：绿色端子拧紧 + PVC 电工胶布缠 3–4 层 + CAN 与 XT30 分束固定（避免拉力落在铜丝上）。
5. 长期：GH1.25 3P / PH2.0 带线插头到货后替换剪线接法。

---

## 交接前全仓逐文件审计、代码修复与真机复测（19:20–20:10）

### 修复清单

| 维度 | 修复内容 |
| :--- | :--- |
| 核心安全层 (`core_sdk/`) | 修复 `squeeze_to_current` 缺初始化/温度检查、负向关节外推方向反向与力收敛微调符号反转；修复 `_move_to_stream` 接触回退覆盖 `last_move_info` 与零距离未重置状态；移除 `_move_to_closed_loop` 双重 sleep |
| Demo 业务脚本 (`demos/`) | 修复 `grasp_demo.py --record` 因 `CSV_HEADER` 缺 `grasp_mode` 崩溃与 `final_angles` 在张开后才读；修正 `fixed_demos.py` `--connection` 误写 `rs485`；补齐 `sweep_grasp.py` / `vision_grasp.py` 的 `preflight`/`release`/保持时间与张开后再等人工输入；`detect_tags.py --save-frame` 补绘检测框 |
| 运维与标定脚本 (`scripts/`, `sim/`, `print/`) | 修复 `self_check.sh` `head()` 覆盖 `/usr/bin/head`；修复 `bootstrap.sh` 不解析空格参数 `--role sim/real` 并自动装本地 `pre-push` 钩子；修复 `setup_permissions.sh` 用 `-type f` 找不到 `.venv` 软链；GPU torch 索引由 `cu124` 升级为 `cu128`（兼容 RTX 5060 Blackwell `sm_120`）；`pre_demo_check.sh`/`smoke_real.sh` 支持免 sudo 与 `peak_usb`/`gs_usb` 双驱动；`calibrate_grasp.py` 补 `try/finally` 与干跑拦截并切换为 `squeeze_to_current`；`calibrate_poses.py --capture` 增加边界噪声裁剪；`sim/load_model.py --static` 递归展开 `<include>` 真实检出 32 关节；补齐 `print/make_chessboard.py` 执行位 |
| 协作、文档与脱敏 | 全仓统一分工（Demo 1 & 2 归高源，Demo 3 归冯连鹏，W1–W4 宽松参考节奏）与新版简化 Git 流程；补全 `.github/CODEOWNERS`（`@HO0633` 高源、`@triste3041` 冯连鹏）；清理 `.vscode/tasks.json` 重复项；`sync_obsidian.sh` 与 `onboarding.md` 去除个人云盘路径改用 `OMNIHAND_OBSIDIAN_VAULT`；历史日志与上电文档序列号脱敏 |
| 远端 `main` 强保护 | 保持仓库 Public 使免费版服务端保护生效；改造 `protect-main` 规则集仅放行仓库 Admin（`@OUZHENREN`）直推 `main`，协作者禁推且 PR 须负责人审批 + CI 通过 |

### 真机复测（24.00 V / 限流 1.50 A，免 sudo）

- 免密只读预检：`./scripts/pre_demo_check.sh` 与 `./scripts/smoke_real.sh` 均无需 `sudo` 全绿通过（温度峰值 44 ℃，空载电流 0–8 mA）。
- **10 主动关节逐一微动核对**（`speed_scale=0.35`）：10/10 方向与限位均与 `core_sdk/limits.py` 及 MuJoCo `scene.xml` 一致，最大非目标串扰 ≤0.018 rad，数据已记入 `sim/JOINT_MAPPING.md`。
- 端到端业务实测：`fixed_demos`（`quick` 41–46 mA / `pinch` 57–60 mA）、`grasp_demo --record` 接触与挤压两路均正常落盘并复核 CSV 后清理临时文件，最终 `open_pose.py --yes` 平滑回全伸位。

---

## 晚间 CAN-FD 真机接通与首次 CAN-FD 张开（20:20–20:55）

### 结论

`XCAN-USB FD` 已通过 usbipd 挂到 WSL，`can0` 以 CAN-FD 1 Mbps / 5 Mbps 正常工作；只读自检与 `pre_demo_check.sh` 均通过，并用 `--speed-scale 0.5` 成功张开五指。**真机已能在 CAN-FD 链路上动作。**

### 时间线

| 时间 | 事项 | 结果 |
| :--- | :--- | :--- |
| 20:20–20:22 | 本地仓库与 `origin/main` 对齐 | `dev/ho`、`main` → `e55d586`；原本地改动备份到 `backup/dev-ho-20261216-202200` |
| 20:35–20:45 | Windows 安装 usbipd-win 5.3.0，bind/attach CAN 适配器 | BUSID `2-1`；`usbipd list` 显示 `Attached` |
| 20:45–20:46 | WSL 识别 USB 设备 | WSL 内 `1-1: 0c72:0012 XCAN-USB FD`；`peak_usb` 绑定并生成 `can0` |
| 20:46–20:50 | `can0` 拉起与链路体检 | `UP`；1 Mbps / 5 Mbps，采样点 0.8 / 0.75，`ERROR-ACTIVE`，收发错误 0 |
| 20:48 | 只读自检 | 24.000 V；HW 3.0.0.0 / SW 1.2.7.0；10 关节 OK；触觉 7 路全 0 |
| 20:50 | 一次性免密 + 演示前预检 | `setup_permissions.sh` 完成；预检通过（温度峰值 45 ℃，`commu_except` 残留告警） |
| 20:51 | 首次 CAN-FD 张开 | `open_pose.py --speed-scale 0.5` 成功，从屈曲姿态平滑到全伸位 |
| 20:55 | VS Code 任务 | `.vscode/tasks.json` 新增「㉙ 只读自检 · CAN-FD（can0 已就绪）」 |

### 1. usbipd 透传

- 适配器在 Windows 上是 `XCAN-USB FD`（`0C72:0012`，PCAN 兼容模式）；设备管理器最初为 Code 28（无 Windows 驱动），不影响 usbipd 透传。
- 安装 usbipd-win 5.3.0 后，`usbipd bind --busid 2-1 --force` 提示已共享，`usbipd attach --wsl --busid 2-1` 提示已挂载；`usbipd list` 确认 `2-1` 状态为 `Attached`。
- WSL 侧（`WSL_DISTRO_NAME=Ubuntu-24.04`）枚举为 `1-1`，`dmesg` 显示 `PEAK-System PCAN-USB FD v2 fw v3.2.0`，`can0` 自动生成。**注意**：Windows 侧 BUSID 是 `2-1`，WSL 内总线号是 `1-1`，不要混用。
- Windows 上首次安装 usbipd 后必须新开终端，旧终端里可能仍找不到 `usbipd`。

### 2. 只读自检与预检

- `.venv/bin/python scripts/check_hardware.py` 通过：`OMNIHAND-2025`、`Supply Voltage: 24000mV`、10 个主动关节全部在限位内；`Hand Type: Unknown`（按配置 `RIGHT` 使用，需按铭牌人工确认右手）。
- 触觉：数量 7、序列号全空、7 路 `sum=0 / peak=0`，与已确认的标准（非触觉）版一致；按压后仍为 0 才是最终判据。
- 设备信息自报 `Arbitration/Data Bitrate: 125Kbps`，与 `can0` 实际参数（1 Mbps / 5 Mbps）不一致，属设备上报字段，忽略。
- 免密：`setup_permissions.sh` 给 `/usr/bin/python3.12`（`.venv/bin/python` 指向它）与 can-utils 加 `CAP_NET_RAW`，并启用 `omnihand-can.service`。
- `pre_demo_check.sh` 通过；`commu_except` 在 9 个关节上仍为 `True`（1–6、8–10），但查询无超时，属已知固件残留标志（S25），仅告警；温度峰值 45 ℃。

### 3. 首次 CAN-FD 张开

- 启动时 10 关节：`[0.0, -0.7839, 0.8324, -0.0771, 1.2937, 1.4033, 0.0807, 1.3945, 0.0933, 1.4262]` rad。
- 执行：`source .venv/bin/activate && python3 scripts/open_pose.py --speed-scale 0.5`，确认后平滑张开，脚本返回成功，无越界/停滞告警。
- 操作者按 24.0 V / 限流 1.50 A 执行，手已固定、周围无人。

### 4. 环境与工具

- 两次 `python3` 报 `No module named 'omnihand'`：系统 Python 没装 SDK；`.venv` 内已装 `omnihand 1.1.13`。新开终端必须 `source .venv/bin/activate`，或直接写 `.venv/bin/python`。`pre_demo_check.sh` 内部用的是 `.venv/bin/python`，不受影响。
- 新增 VS Code 任务「㉙ 只读自检 · CAN-FD（can0 已就绪）」，工作目录 `${workspaceFolder}`，命令为 `source .venv/bin/activate && python3 scripts/check_hardware.py`；只读，不重新拉起接口。`.vscode/tasks.json` 改动随本日志一起本地提交。
- WSL 缺少 `usbutils`（`lsusb` 不可用），`can_diag.sh` 第 2 步会提示；不影响 CAN，可选 `sudo apt install -y usbutils`。

### 验证

```bash
.venv/bin/python scripts/check_hardware.py         # 通过，未驱动电机
./scripts/pre_demo_check.sh                        # 通过
python3 scripts/open_pose.py --speed-scale 0.5     # 需已激活 .venv，成功
ruff check . && pytest                             # 提交前检查
python3 scripts/check_md_links.py                  # 文档链接
python3 scripts/doc_index.py --check               # 台账一致性
```

### 真机

**有动作**：`open_pose` 张开一次，`speed_scale=0.5`，24 V / 限流 1.50 A，手固定、周围无人。动作结束已回到全伸位，等待断电。

### 限制 / 风险

- Windows 侧 XCAN 无驱动（Code 28），控制完全依赖 usbipd；**每次重插适配器、重启 WSL 或 `usbipd detach` 后都要重新 attach**，attach 后不一定自动重新拉起 `can0`，需再跑 `./scripts/bringup_can.sh` 或依赖 `omnihand-can.service`。
- `commu_except` 残留标志未清零，仍按 S25 处理（仅告警，建议下次断电重启后复核）。
- 无触觉、无力闭环、掉线保持姿态、无硬件急停等既有风险不变。
- 设备自报 125 Kbps 与实际链路不一致，后续以 `ip -details link show can0` 为准。
- 本机 `usbutils` 缺失，`can_diag.sh` 的 USB 设备段落不完整。

### 下一步

1. 完成离场：保持张开 → 按电源 `ON/OFF` 断电（如需断开，Windows 侧 `usbipd detach --busid 2-1`）。
2. 明天 W1 开始：高源/冯连鹏按 `docs/kickoff.md` 第一天流程各自跑环境与验收；负责人协助首推并盯 CI。
3. 下次上机先 `./scripts/pre_demo_check.sh`，再跑 `fixed_demos.py --demo quick|pinch`（低速）。

---

## 夜间环境补齐与安全清单合入（20:58–21:25）

### 结论

补齐了三块缺口：合入 `origin/dev/lead` 的上机安全清单、安装 sim/RL 依赖（torch cu128 等）、安装本地 pre-push 钩子；同时修正了 SDK 目录别名和 `MUJOCO_GL`。`sim/train_smoke.py` 已用 RTX 3060 实测通过。

### 1. 安全清单合入

- `git merge --no-ff origin/dev/lead` → merge commit `3467d0b`：新增 `docs/safety_checklist.md`、`print/make_safety_checklist.py`、`print/safety_checklist_A4.pdf` 与 preview，并同步 manifest/index/print README。
- `python3 scripts/doc_index.py --check`、`python3 scripts/check_md_links.py` 通过。

### 2. 仿真与 RL 依赖

- PyTorch 官方 wheel 下载过慢（实测约 230 KB/s），改用 Aliyun 镜像并复用已下载的依赖 wheel。
- 已装：`torch 2.11.0+cu128`（CUDA 可用，RTX 3060 Laptop GPU）、`gymnasium 1.4.0`、`stable_baselines3 2.9.2`、`pandas 3.1.2`、`mujoco 4.1.0`、tensorboard / trimesh / jupyterlab 等。
- `pip install -e ".[sim,dev]"` 把本项目元数据从 0.2.0 更新到 0.2.2。
- `MUJOCO_GL=egl` 已追加到 `~/.bashrc`。
- 验证：`.venv/bin/python sim/train_smoke.py` → `✅ PPO 32 步训练完成，用时 2.5s`（GPU 对 MLP 策略增益不大的警告属正常）。

### 3. 本地工具

- `./scripts/install_git_hooks.sh` 安装 `.git/hooks/pre-push`（阻止误推 main）。
- `third_party/omnihand_sdk` 软链到已有 `third_party/agilink_omnihand_sdk`，匹配 `.vscode/tasks.json` 与 `fetch_sdk.sh` 的路径；SDK 本体未重复下载。
- `usbutils` 仍缺失（安装需要 sudo）；`can0` 当前不存在（Windows 上 XCAN 仅剩 Persisted，适配器未连接）。

### 验证

```text
ruff check .                 通过
pytest                       119 passed
check_md_links.py            通过
doc_index.py --check         通过
sim/train_smoke.py           PPO 32 步通过（CUDA 可用）
self_check.sh                通过（2 个提醒：venv 未激活 / can0 不存在）
```

### 真机

无动作。最后一次动作仍是 20:51 的 `open_pose`；当前适配器未连接、`can0` 不存在。

### 下一步

1. 需要 CAN 时重新挂载适配器并拉起 `can0`。
2. 需要 `lsusb` 时 `sudo apt install -y usbutils`。
3. 12.17 W1 按 `kickoff.md`：两人复跑环境与验收，负责人协助首次推送。
