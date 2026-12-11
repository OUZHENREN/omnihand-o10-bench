# omnihand-o10-bench

智元 **OmniHand 2025 灵动款（O10，非触觉版）** 桌面固定工位专项仓库（2026-12-11 ~ 2027-01-11）。

## 项目边界与目标
- **硬件**：OmniHand 2025（10 主动自由度 / 16 总自由度，24V DC，待机 0.2A，峰值 3.5A）。
- **通信路线**：全员统一走 **CAN-FD（Ubuntu 24.04 + Linux SocketCAN `can0`，1M/5M）**，不经过 RS485 过渡。
- **寒假前范围**：不上 CS625 机械臂，桌面固定工位完成 **Demo 1–3** 并通过第 5 周陌生人复现验收（Demo 4 拧螺母顺延至年后）。
- **官方仓库参考**：
  - SDK（C++/Python/ROS 2）：https://github.com/AgibotTech/agilink_omnihand_sdk
  - URDF / 3D 模型：https://github.com/AgibotTech/agilink_omnihand_description
  - 上位机工具箱：https://github.com/AgibotTech/agilink_omnihand_toolbox

## 排班与分工
| 成员 | 角色 | 真机时段 | 主责模块 |
| :--- | :--- | :--- | :--- |
| 负责人 | 项目统管 | 联合验收 | `main` 分支合并、安全红线、周验收 |
| 主力 A | 主力 A | 上午 `09:00–13:00` | 硬件链路、桌面底座 CAD/打印、Demo 1 & Demo 2 |
| 主力 B | 主力 B | 下午 `14:00–18:00` | MuJoCo 仿真对齐、手内操作、Demo 3 |
| 机动备选 | 机动备选 | 按需协助 | 文档/FAQ、测试道具准备、第 5 周陌生人复现验收 |

## 快速上手（Ubuntu 24.04，两台笔记本统一执行）
```bash
# 1. 一键初始化 Python 虚拟环境、安装依赖并拉取官方 SDK 与 URDF 到 third_party/
./scripts/setup_env.sh
source .venv/bin/activate

# 2. 拉起 SocketCAN 接口（1 Mbps 仲裁域 / 5 Mbps 数据域）
./scripts/bringup_can.sh

# 3. 只读连通性测试（不驱动电机，先确认设备信息与关节角度可读）
python3 scripts/smoke_test_socketcan.py

# 4. 离场前归零（确认电源限流已设为 1.50A 后执行）
python3 scripts/return_zero.py
```

## 目录结构
- `config/`：硬件与手型配置（`hand_type`、`hand_device_id`、`can_interface`）
- `core_sdk/`：带步长限幅与安全检查的 Python SDK 封装
- `scripts/`：环境初始化、CAN-FD 拉起、只读自检、离场归零脚本
- `third_party/`：存放官方 `agilink_omnihand_sdk` 与 `agilink_omnihand_description`（已加入 `.gitignore`，不入库）
- `sim/`：MuJoCo 仿真模型与关节映射表
- `demos/`：Demo 1–3 实现代码与验收记录（含年后 Demo 4 预留）
- `cad/`：桌面三姿态快拆底座与支架 CAD
- `docs/`：Git 分支规范与日常交接打卡模板
