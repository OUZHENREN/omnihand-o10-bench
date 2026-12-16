# 开源复用与参考仓库（不要重复造轮子）

> 更新：**2026-12-11**。原则：**先查、再抄、带出处**；能复用官方 demo 的，不自己写底层。

## 1. 复用规则（写进项目底层约定）

1. **先查再用**：写新功能前，按顺序查——官方 SDK demo（`third_party/agilink_omnihand_sdk/.../demo/omnihand_2025/`）、本文的仓库、本仓库 `core_sdk/` 已有封装。
2. **复制必须带出处**：文件头注明 `来源：<仓库>/<路径>（commit/日期）`，改过的地方写清楚。
3. **不整包拷贝**：只摘需要的片段，避免体积和许可证问题。
4. **许可证要看清**：官方 SDK 是 **Mulan PSL v2**；`assets/omnihand_description` 是 **Apache-2.0**；其余见下表，**标"需确认/无 LICENSE"的不要直接搬进项目**。
5. **能复用就不重写**：通信、协议、关节换算这类底层，官方 demo 已经跑通过，自己重写属于浪费工期。

## 2. 官方 SDK 里的现成 demo（最优先复用）

路径：`third_party/omnihand_sdk/linux/x64/python/demo/omnihand_2025/`（24 个）

| 分类 | 文件 | 能直接借什么 |
| :--- | :--- | :--- |
| 连接 / SocketCAN | `demo_socketcan.py` | 最小连接与收发，排查链路第一份参考 |
| 连接 / 适配器 | `demo_canfd_id.py`、`demo_canfd_serial.py` | ZLG/HCAN 适配器识别 |
| 多点 / 多通道 | `demo_set_motor_via_multicans.py`、`demo_set_motor_via_multichannels.py`、`demo_set_motor_via_multisocketcans.py` | 多手/多通道结构 |
| 硬件信息 | `demo_get_hardware_info.py` | 机型/固件读取（`check_hardware.py` 的参考） |
| 基础运动 | `demo_set_angle.py`、`demo_set_motor.py`、`demo_set_motion.py` | 关节角下发、手势、序列 |
| 关节扫描 | `demo_joint_rad_sweep.py` | 单关节限位扫描，**Demo 1 调姿态直接改这个** |
| 混合控制 | `demo_mix_ctrl_pos_torque.py`、`demo_mix_ctrl_pos_vel_torque.py` | 位置+电流 / 位置+速度+电流，**加夹持力时用** |
| 监控 | `demo_monitor_current.py`、`demo_monitor_temperature.py`、`demo_monitor_error.py` | 电流/温度/错误码，判断"是否夹住" |
| 记录 / 可靠性 | `demo_set_get_reliability_csv.py`、`demo_set_get_fist_reliability_csv.py`、`demo_100set_and_20tactile_reliability.py` | 批量测试 + CSV 结构 |
| 触觉（本机无） | `demo_tactile_sensor*.py` 等 | 标准版无触觉，只作了解 |

## 3. 我们三个 Demo 的开源实现参考

### Demo 1：多形态物体抓取

| 仓库 | 地址 | 能借什么 | 许可证 |
| :--- | :--- | :--- | :--- |
| BODex | https://github.com/JYChen18/BODex | 灵巧手抓取的仿真-真机基准，含抓取位姿/评测流程 | NVIDIA 自定义（**引用前确认**） |
| DexGraspBench | https://github.com/JYChen18/DexGraspBench | 抓取质量评测指标 | 无 LICENSE 文件（默认保留权利，只看思路） |
| DexLearn | https://github.com/JYChen18/DexLearn | 配套训练/评估代码 | 无 LICENSE 文件（只看思路） |
| ADG-Net | https://github.com/huikul/adgnet | RGB-D 抓取参数 + 触觉修正的 sim2real 流程 | 无 LICENSE 文件 |
| Lightning Grasp | https://github.com/zhaohengyin/lightning-grasp | 快速抓取合成 | **CC BY-NC（禁止商用）** |
| 官方 SDK | `demo_mix_ctrl_pos_torque.py` 等 | 夹持力与位置混合控制 | Mulan PSL v2 |

> 我们的 Demo 1 是"固定手 + 桌面物体 + 位置控制"，**先用官方 demo 的手法和本仓库姿态库**；
> BODex/DexGraspBench 主要用于之后做量化评测时参考指标，不急于接。

### Demo 2：视觉 / AprilTag 引导抓取

| 仓库 | 地址 | 能借什么 | 许可证 |
| :--- | :--- | :--- | :--- |
| apriltag_ros | https://github.com/AprilRobotics/apriltag_ros | ROS 2 下的 tag 检测节点写法 | BSD-2-Clause |
| easy_handeye2 | https://github.com/marcoesposito1988/easy_handeye2 | 手眼标定流程（eye-in-hand/eye-to-hand） | LGPL-3.0（动态链接才可商用） |
| VISP | https://github.com/lagadic/visp | eye-to-hand 视觉伺服示例 | 需确认 |
| pupil-apriltags | https://github.com/pupil-labs/apriltags | 我们已用的 Python 检测库 | 需确认 |

> 我们是"相机固定 + 桌面 tag"的简化场景，标定用 OpenCV 棋盘格即可；
> easy_handeye2 留作以后上机械臂时参考。

### Demo 3：手内转棱柱（仿真进行中）

| 仓库 | 地址 | 能借什么 | 许可证 |
| :--- | :--- | :--- | :--- |
| IsaacGymEnvs（ShadowHand） | https://github.com/isaac-sim/IsaacGymEnvs | 手内旋转的标准 RL 环境与奖励设计 | 需确认（通常 BSD-3） |
| ManiSkill | https://github.com/haosulab/ManiSkill | 手内操作任务与 GPU 并行仿真 | Apache-2.0 |
| robosuite | https://github.com/ARISE-Initiative/robosuite | 操作仿真框架与控制器 | MIT |
| dex-retargeting | https://github.com/dexsuite/dex-retargeting | 人手姿态→灵巧手关节角 | MIT |
| LEAP Hand API | https://github.com/leap-hand/LEAP_Hand_API | 开源灵巧手控制/仿真结构 | **CC BY-NC（禁止商用）** |

## 4. AgiBot 官方仓库全景（2026-12-11 核对）

| 仓库 | 用途 | 对本项目 | 备注 |
| :--- | :--- | :--- | :--- |
| `agilink_omnihand_sdk` | C++/Python/ROS2 API | ✅ **已用**（脚本拉取） | 主 SDK |
| `agilink_omnihand_description` | URDF/MJCF/STL | ✅ **已用**（整包入库） | 官方模型 |
| `agilink_omnihand_toolbox` | HMI、数据采集、固件升级 | 🟡 **计划** | 调试与采数据很有用 |
| `agilink_omnihand_firmware` | 2025/3 固件 | ⚪ 备用 | 升级时才用 |
| `agilink_omnihand_pro_description` / `pro_firmware` | Pro 2025（O12） | ⚪ 以后 | 换手/加购再评估 |
| `agilink_omnihand_3_lite_s_description` / `3_lite_firmware` | Lite S/M | ⚪ 以后 | 换手再评估 |
| `agilink_omniglove_sdk` / `omniglove_toolbox` | 数据手套、遥操作 | ⚪ 以后 | 做示教/模仿学习时可能用 |
| `genie_sim` / `genie_sim_robot_model` | 官方仿真平台 | ⚪ 以后 | Demo 3 若 MuJoCo 不够可评估 |
| `IsaacCapture` | 遥操作/第一视角数据采集 | ⚪ 以后 | 数据采集阶段看 |
| `agibot_agentsdk_sample_code` | Agent SDK 示例 | ⚪ 以后 | 上层应用时才用 |
| `aimrt_mujoco_sim_a3`、`A3-*`、`agibot_x1_*` | 人形机器人 | ⛔ 无关 | 别混进来 |

## 5. 一键拉取

```bash
./scripts/fetch_references.sh base      # menagerie + dex-retargeting + leap
./scripts/fetch_references.sh grasp     # BODex + DexGraspBench + DexLearn + adgnet + lightning
./scripts/fetch_references.sh vision    # easy_handeye2 + apriltag_ros
./scripts/fetch_references.sh sim       # IsaacGymEnvs + ManiSkill + robosuite
./scripts/fetch_references.sh all       # 全部（体积较大，按需）
```

都拉到 `references/`，**不入库**（`.gitignore` 已忽略）。这些仓库只用于阅读/借鉴，
真要拷代码片段，按第 1 节规则标出处并确认许可证。

## 6. 官方资料与模型

产品手册、SDK 文档、URDF/MJCF 模型：见 [official.md](official.md)。
模型快照：`assets/omnihand_description/`（只读，升级走目录内 `UPSTREAM.md`）。

## 7. 复用情况自查

- [x] 限位表来自官方 API 文档，未自己猜
- [x] `check_hardware.py` 参考官方 `demo_get_hardware_info.py`
- [x] `sim/load_model.py` 直接用官方 MJCF
- [x] Demo 1 姿态/限速借用 SDK demo 的控制方式
- [ ] Demo 1 加夹持力时复用 `demo_mix_ctrl_pos_torque.py`（未开始）
- [ ] Demo 2 标定参考 easy_handeye2 的流程（W3 启动）
- [ ] Demo 3 仿真栈评估：优先 MuJoCo+SB3，IsaacGymEnvs/ManiSkill 备选

## 5. 补充清单（2026-12-16 复扫，仿真/视觉专用）

| 用途 | 仓库 | 许可证 | 建议 |
| :--- | :--- | :--- | :--- |
| 官方模型库（对照接触/惯量参数） | `google-deepmind/mujoco_menagerie` | Apache-2.0 | **可直接用** |
| RL 算法实现 | `DLR-RM/stable-baselines3` | MIT | **直接用**（Demo 3） |
| 环境接口 | `Farama-Foundation/Gymnasium` | MIT | **直接用** |
| GPU 加速仿真 | `google-deepmind/mjx` | Apache-2.0 | 可选（训练提速） |
| 手内操作任务/奖励设计 | `haosulab/ManiSkill` | Apache-2.0 | 借鉴 |
| 操作仿真框架 | `ARISE-Initiative/robosuite` | MIT | 借鉴 |
| 人手 → 灵巧手关节映射 | `dexsuite/dex-retargeting` | MIT | 借鉴（示教数据） |
| AprilTag 检测（Python） | `pupil-labs/apriltags` | 需确认 | 已用 |
| AprilTag ROS 节点 | `AprilRobotics/apriltag_ros` | BSD-2 | 借鉴 |
| 手眼标定 | `marcoesposito1988/easy_handeye2` | LGPL-3.0 | 只看 |
| 手内旋转 RL 环境 | `isaac-sim/IsaacGymEnvs` | 需确认 | 只看 |
| 开源灵巧手软件栈 | `leap-hand/LEAP_Hand_API` | **CC BY-NC** | 只看思路，不搬代码 |
| 抓取合成 | `zhaohengyin/lightning-grasp` | **CC BY-NC** | 只看思路 |
