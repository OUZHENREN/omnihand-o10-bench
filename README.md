# omnihand-o10-bench

智元 **OmniHand 2025（O10）右手**桌面固定工位专项仓库。
项目周期 2026-12-11 ~ 2027-01-11；**环境已于 12.16 打通**，12.17 起进入 W1（详见 [docs/index.md](docs/index.md)）。

## 机型与边界
- **实物**：OmniHand 2025（O10），**右手**，**标准（非触觉）版**；10 主动 + 6 被动自由度，24V DC。
- **触觉**：官方同时销售「标准版」与「触觉版（with Tactile）」两个型号，本仓库实物为**标准版，无触觉**。
  **注意**：`get_num_of_tactile_sensors()` 在标准版上也会返回 **7**（协议固定定义 7 路），
  数据恒为 0、SN 查询超时。**判断真伪只能靠"按压指尖看数据是否变化"**，
  详见 [docs/official.md](docs/official.md)。
- **通信**：全员统一走 **CAN-FD**（Ubuntu 24.04 + Linux SocketCAN `can0`，仲裁 1 Mbps / 数据 5 Mbps，
  采样点 80% / 75%），不经过 RS485 过渡。
- **寒假范围**：不上 CS625 机械臂，桌面固定工位按 W1–W4 参考节奏推进——高源主责 **Demo 1**（多形态抓取与抗扰动），稳定后顺接 **Demo 2**（AprilTag 视觉引导抓取）；冯连鹏同步推进 MuJoCo 仿真对齐与 **Demo 3**（手内转棱柱，仿真 ≥90° 达标、真机加分）；Demo 4 顺延至年后。
- **官方仓库参考**：
  - SDK（C++/Python/ROS 2）：https://github.com/AgibotTech/agilink_omnihand_sdk
  - URDF / 3D 模型：https://github.com/AgibotTech/agilink_omnihand_description
  - 上位机工具箱：https://github.com/AgibotTech/agilink_omnihand_toolbox

## 安全红线（上机前必读）
1. 真机动作一律经 `core_sdk.SafeOmniHand` 下发，禁止绕过安全封装直接操作底层 `omnihand` 对象。
2. 目标角先按**官方机械限位**裁剪（左右手同名关节限位符号相反），越界会告警，不会静默执行。
3. 下发速率同时受 `max_step_rad`（单步上限）与 `control_hz`（控制环频）约束，不会一步跳到极限。
4. 首次上机：稳压电源锁 **24.0 V / 1.50 A** 限流，底座固定，手部无人。
5. `hand_type` 非法直接报错，**不自动猜左右手**（猜错等于按反向关节定义驱动真机）。

## 排班与分工（详见 [docs/demos.md](docs/demos.md)）
| 成员 | 真机时段 | 主责模块 | 设备 |
| :--- | :--- | :--- | :--- |
| 负责人 | 联合验收 | 统筹排期、安全红线、代码评审、`main` 合并、CI 与文档支持 | — |
| 高源 | 上午 `09:00–13:00` | 硬件链路、桌面底座 CAD/打印、**Demo 1 抓取**与 **Demo 2 视觉抓取** | RTX 3060 Laptop（6 GB） |
| 冯连鹏 | 下午 `14:00–18:00` | MuJoCo 仿真对齐、关节映射、**Demo 3 手内转棱柱** | RTX 5060 Laptop（8 GB） |

> 第三名成员未定，暂不排班；文档、道具与第 5 周陌生人复现验收由负责人兜底。

## 快速上手（Ubuntu 24.04，两台笔记本统一执行）
```bash
# 0. 环境体检（新人第一天先跑这个）
./scripts/self_check.sh

# 1. 一键初始化：系统依赖 + .venv + PyTorch + 本包依赖 + 官方 SDK + Git 钩子
#    （官方 URDF / MJCF / STL 已随仓库放在 assets/，无需再拉）
./scripts/bootstrap.sh --role all
sudo ./scripts/setup_permissions.sh   # 一次性免密（setcap/udev + CAN 免密 helper），之后 CAN/真机不再要 sudo
source .venv/bin/activate

# 2. 拉起 SocketCAN 接口（1 Mbps 仲裁域 / 5 Mbps 数据域，采样点 80%/75%）
#    会自动 usbipd attach + 加载 peak_usb/gs_usb 驱动；插好真机后可直接 ./scripts/smoke_real.sh
./scripts/bringup_can.sh

# 3. 只读自检：机型、左右手、关节限位、触觉传感器配置（不驱动电机）
python3 scripts/check_hardware.py

# 4. 最小连通性自检（默认只读）
python3 scripts/smoke_test_socketcan.py

# 5. 校验官方 URDF 与真机限位表是否一致（上真机前必跑）
python3 sim/urdf_check.py

# 6. 离场前张开五指，然后断电
python3 scripts/open_pose.py

# 7. 无硬件也能跑的单元测试
pytest
```

## 目录结构
- `config/`：硬件与手型配置（`hand_type`、`hand_device_id`、`can_interface`、安全参数）
- `core_sdk/`：安全封装层
  - `limits.py`：官方关节限位/速度表（左右手各一份）+ 裁剪逻辑
  - `safety_guard.py`：限位 + 限速 + 平滑收尾（`SafeOmniHand`）
  - `hardware.py`：只读探测（机型、触觉传感器）
  - `urdf.py`：URDF 解析与限位对照
- `scripts/`：环境初始化、CAN 拉起、上机自检、张开五指
- `tests/`：纯逻辑单测（不需要真机，CI 自动跑）
- `sim/`：MuJoCo 目录——`load_model.py`（加载/静态检查/可视化）、`urdf_check.py`（限位校验）、`tune_pinch.py`、`train_smoke.py`、`JOINT_MAPPING.md`
- `demos/`：Demo 1 抓握/演示/扫描脚本、Demo 2 视觉检测与标定脚本、Demo 3/4 说明
- `print/`：相机标定棋盘格 PDF 与生成脚本 `make_chessboard.py`
- `references/`：按需拉取的开源参考仓库（`scripts/fetch_references.sh`，不入库）
- `cad/`：桌面三姿态快拆底座与支架 CAD
- `assets/omnihand_description/`：官方 URDF / xacro / **MuJoCo 模型** / STL 网格快照（Apache-2.0，可离线用）
- `third_party/`：官方 `agilink_omnihand_sdk`（由脚本拉取，已加入 `.gitignore`，不入库）
- `docs/`：文档入口与台账（总览见 [docs/index.md](docs/index.md)）

## 文档入口
- [docs/README.md](docs/README.md)：总导航 + 本周待办
- [docs/onboarding.md](docs/onboarding.md)：新人从零装环境（WSL / VS Code / DSH / Obsidian / Git / CAN）
- [docs/official.md](docs/official.md)：官方手册、SDK 文档、模型资产
- [docs/open_source.md](docs/open_source.md)：**复用指南**（官方 demo 索引、可拉取仓库、防重复造轮子规则）
- [docs/demos.md](docs/demos.md)：Demo 1–4 讲解、排期与两人分工
- [docs/readiness.md](docs/readiness.md)：上机就绪清单（硬件/环境/协作/安全）
- [docs/first_power_on.md](docs/first_power_on.md)：**首次上电与接线**（USB 过渡 → CAN-FD）
- [docs/worklogs/](docs/worklogs/README.md)：工作日志规范与每日记录（`./scripts/sync_obsidian.sh` 同步到 Obsidian）
- [docs/todos/](docs/todos/)：每人一份待办（负责人 / 高源 / 冯连鹏），避免同文件冲突
- [docs/GIT_WORKFLOW.md](docs/GIT_WORKFLOW.md)：分支、PR 与冲突处理
- [AGENTS.md](AGENTS.md)：项目约定（范围、复用优先、安全红线、提交检查）

## 运动控制说明
`SafeOmniHand.move_to()` 默认采用 **`stream` 轨迹流送**（50 Hz 定时插值 + smoothstep 缓动 + 逐点限位裁剪 + 中途过温/接触监控 + 末端读回校验，CAN-FD 实测稳定 46 Hz）；旧的逐周期读反馈模式保留为 `closed_loop`（高频下易受读回往返拖慢）。

限速基准取自官方产品页的**最小开合时间 0.7 s（Typ）**：1.48 rad / 0.7 s ≈ 2.1 rad/s，
保守取整为默认 `safety.max_joint_speed_rad_s: 2.0`（另有规格书写 0.5 s，取更保守的一版）。
官方 Python API 表的「速度限制」列写的是 0.164 / 0.308 rad/s，与开合时间对不上（差一个数量级），
因此该列**只作存档、不参与限速**。

上机后可按实测微调 `safety.speed_scale`（0.5 → 1.0 → 1.5 逐档试，以跟手、不抖动、不失步为准），
不要直接删掉限速。

`open_pose()` 是**张开五指**（全伸位，目标角 0.0 rad），不是把手指收拢；每日离场断电前执行。

## 开发
```bash
pip install -e ".[dev]"
pytest
```
CI 见 `.github/workflows/ci.yml`：Python 3.10 / 3.12 跑纯逻辑单测 + 脚本语法/执行位/台账校验，不接硬件。

## 已知限制
- 官方 `mix_control_by_pt` 混控在本机固件上不驱动电机，限力抓取改用 `squeeze_to_current`（位置流送 + 电流监控 + 到限回退 + 力收敛）。
- 标准版无触觉，Demo 1/2/3 的接触反馈只能靠电流、位置误差与视觉间接判断。
- 桌面底座 CAD 与 Demo 3 仿真环境待师弟在 W1–W3 落地。

## 环境与交付（2026-12-16 起）

```bash
./scripts/bootstrap.sh --role all      # 新机器一条命令装齐（WSL）
sudo ./scripts/setup_permissions.sh    # 一次性免密（之后不再要 sudo）
./scripts/pre_demo_check.sh            # 演示前只读预检
python3 sim/train_smoke.py             # 仿真训练冒烟（MuJoCo+SB3）
./scripts/export_env.sh [--wheels]     # 导出环境，便于迁移
```

**总入口**：[项目总览 docs/index.md](docs/index.md)（文档台账/脚本清单/阶段状态，自动生成）

文档：[开工手册](docs/kickoff.md) · [交接单](docs/handover.md) · [常见坑](docs/faq.md) · [安全审计](docs/safety_audit.md) ·
[仿真环境](docs/sim_setup_wsl.md) · [技术栈](docs/tech_stack.md) · [抓取力控](docs/grasp_control.md)
