# 开源复用与参考仓库（不要重复造轮子）

> 更新：**2026-12-11**。原则：**先查、再抄、带出处**；能复用官方 demo 的，不自己写底层。

## 1. 复用规则（写进项目底层约定）

1. **先查再用**：写新功能前，按顺序查三处——官方 SDK demo（`third_party/agilink_omnihand_sdk/.../demo/omnihand_2025/`）、本文第 2 节的仓库、本仓库 `core_sdk/` 已有封装。
2. **复制必须带出处**：文件头注明 `来源：<仓库>/<路径>（commit/日期）`，改过的地方写清楚。
3. **不整包拷贝**：只摘需要的片段，避免体积和许可证问题。
4. **许可证要看清**：官方 SDK 是 **Mulan PSL v2**；`assets/omnihand_description` 是 **Apache-2.0**；其余仓库以各自 `LICENSE` 为准，拿不准先问负责人。
5. **能复用就不重写**：通信、协议、关节换算这类底层，官方 demo 已经跑通过，自己重写属于浪费工期。

## 2. 官方 SDK 里的现成 demo（最优先复用）

路径：`third_party/agilink_omnihand_sdk/windows/x64/python/demo/omnihand_2025/`
（运行 `./scripts/setup_env.sh` 后才有；共 24 个）

| 分类 | 文件 | 能直接借什么 |
| :--- | :--- | :--- |
| 连接 / SocketCAN | `demo_socketcan.py` | 最小连接与收发，排查链路第一份参考 |
| 连接 / 适配器 | `demo_canfd_id.py`、`demo_canfd_serial.py` | ZLG/HCAN 适配器识别，换适配器时用 |
| 多点 / 多通道 | `demo_set_motor_via_multicans.py`、`demo_set_motor_via_multichannels.py`、`demo_set_motor_via_multisocketcans.py` | 多手/多通道控制结构 |
| 硬件信息 | `demo_get_hardware_info.py` | 机型/固件信息读取（我们 `check_hardware.py` 的参考） |
| 基础运动 | `demo_set_angle.py`、`demo_set_motor.py`、`demo_set_motion.py` | 关节角下发、手势、运动序列 |
| 关节扫描 | `demo_joint_rad_sweep.py` | 单关节从下限扫到上限——**Demo 1 调姿态时直接改这个** |
| 混合控制 | `demo_mix_ctrl_pos_torque.py`、`demo_mix_ctrl_pos_vel_torque.py` | 位置+电流 / 位置+速度+电流，Demo 1 加夹持力时用 |
| 监控 | `demo_monitor_current.py`、`demo_monitor_temperature.py`、`demo_monitor_error.py` | 电流/温度/错误码，判断"是否夹住"的关键信号 |
| 记录 / 可靠性 | `demo_set_get_reliability_csv.py`、`demo_set_get_fist_reliability_csv.py`、`demo_100set_and_20tactile_reliability.py` | 批量测试 + CSV 记录的结构，可直接套 |
| 触觉（本机无） | `demo_tactile_sensor.py`、`demo_tactile_sensor_raw.py` 等 | 标准版无触觉，只作了解，不接 |

> 用法：先读 demo → 把关键片段搬进 `demos/demo1_grasp/` 或 `core_sdk/`，文件头标注来源，再补测试。

## 3. 可拉取的开源仓库

一键拉到本地 `references/`（**不入库**，`.gitignore` 已忽略）：

```bash
./scripts/fetch_references.sh          # 全部
./scripts/fetch_references.sh leap     # 只拉某个
```

| 仓库 | 地址 | 用在哪 | 备注 |
| :--- | :--- | :--- | :--- |
| MuJoCo Menagerie | https://github.com/google-deepmind/mujoco_menagerie | MJCF 组织、场景搭建参考 | 模型多，别整包拷 |
| dex-retargeting | https://github.com/dexsuite/dex-retargeting | 人手→灵巧手关节重定向 | Demo 3 启动后再用 |
| LEAP Hand API | https://github.com/leap-hand/LEAP_Hand_API | 开源灵巧手控制/仿真结构 | 手内操作思路参考 |
| robosuite | https://github.com/ARISE-Initiative/robosuite | 操作任务仿真框架 | Demo 3 备选 |
| ManiSkill | https://github.com/haosulab/ManiSkill | GPU 并行仿真 | Demo 3 备选 |
| IsaacLab | https://github.com/isaac-sim/IsaacLab | 大规模 RL 训练 | 很重，按需 |

> 这些仓库**不随项目分发**，只用来看/借思路；真要拷代码片段，按第 1 节规则标出处并确认许可证。

## 4. 官方资料与模型

- 产品手册、SDK 文档、URDF/MJCF 模型：见 [official.md](official.md)。
- 模型快照（已入库）：`assets/omnihand_description/`，只读，升级走目录内 `UPSTREAM.md`。

## 5. 当前复用情况自查

- [x] `core_sdk/limits.py` 的限位表来自官方 API 文档，未自己猜
- [x] `scripts/check_hardware.py` 参考官方 `demo_get_hardware_info.py` 的字段
- [x] `sim/load_model.py` 直接用官方 MJCF，不重建模型
- [x] `demos/demo1_grasp` 的姿态/限速借用 SDK demo 的控制方式
- [ ] Demo 1 加夹持力时，复用 `demo_mix_ctrl_pos_torque.py`（未开始）
- [ ] Demo 3 启动时，先评估 dex-retargeting / LEAP 可复用部分（暂停中）
