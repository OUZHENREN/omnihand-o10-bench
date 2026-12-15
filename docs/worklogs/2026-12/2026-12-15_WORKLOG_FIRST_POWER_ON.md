# 2026-12-15 WORKLOG FIRST_POWER_ON

## 结论

OmniHand 2025 右手**首次通电成功**，SDK 初始化通过，只读自检全绿：
24.000 V 供电、10 个主动关节读数全部在限位内、**触觉数量 0（确认为标准非触觉版）**。
全程**未驱动任何电机**。

## 时间线

| 时间 | 事项 | 结果 |
| :--- | :--- | :--- |
| 16:14–16:40 | 装 `python3.12-venv`/`python3-pip`、建 `.venv`、装依赖 | 完成 |
| 16:40–16:56 | 下载 SDK v1.1.13（76 MB）、解压、装 `cp312` wheel | 完成 |
| 16:56–17:21 | 认线材、XT30 极性确认、稳压电源空载 24.00 V / 1.50 A | 完成 |
| 17:21–17:25 | 接线：XT30 接电源、线束白插头进腕部、Type-C 进电脑 | 完成 |
| 17:25–17:30 | 上电，`C.V` 24.0 V、待机电流正常 | 完成 |
| 17:30–17:32 | WSL 下 USB 透传（usbipd）与 dialout 权限 | 完成 |
| 17:32 | `check_hardware.py --connection usb` | 通过 |

## 硬件实测信息

```text
Product Model : OmniHand 2025
Serial Number : AHB6RUJIKX2512200268
Hardware Ver  : 3.0.0.0
Software Ver  : 1.2.7.0
Supply Voltage: 24000 mV
Active DoF    : 10
Hand Device ID: 1
Hand Type     : Unknown（设备未上报，已人工确认为右手）
product_type  : 0
触觉传感器数量: 0  → 标准非触觉版
```

读回的 10 个主动关节角（rad，当时为屈指姿态）：0.0000 / -0.7839 / 0.8323 / -0.0851 /
1.2941 / 1.4035 / 0.0807 / 1.3947 / 0.0976 / 1.4264 —— **全部在官方限位内**。

## 遇到的问题与解决

| 问题 | 原因 | 解决 |
| :--- | :--- | :--- |
| WSL 里没有 `/dev/ttyACM*` | WSL2 不自动透传 USB；Windows 已识别为 COM11（VID_0483/PID_5740） | `winget install usbipd-win` → `usbipd bind/attach --busid 1-4` |
| `Permission denied` 打开串口 | `/dev/ttyACM0` 属 `root:dialout`，用户不在 dialout 组 | 临时 `chmod 666`；永久 `sudo usermod -aG dialout $USER` 后重启 WSL |
| `Hand Type: Unknown` | 设备不通过串口上报手型 | 人工确认为**右手**；`check_hardware` 新增手型告警 |

## 改动

- `core_sdk/hardware.py`：新增 `reported_hand_type()`、`hand_type_verdict()`（设备未上报/与配置不一致时告警）
- `scripts/check_hardware.py`：打印手型核对结论，不一致时返回码 3
- `tests/test_hardware.py`：新增 5 项手型解析测试（共 88 项）
- `docs/first_power_on.md`：附录 A（万用表极性）、附录 B（usbipd 透传）

## 真机

**只读，无任何动作。**

## 限制 / 风险

- 设备自报 `Arbitration/Data Bitrate = 125 Kbps`（USB 串口路径的显示值）；切到 CAN-FD 后应显示 1 Mbps / 5 Mbps，届时需复核。
- 尚未执行任何运动；首次动作前需确认手周围无人、限流 1.50 A。
- USB 直连是过渡方案，CAN 模块到货后要切换并重新自检。

## 团队同步（队友如何快速复现今天的初始化）

Git 仓库**只带代码、配置、脚本、文档、模型资产**（125 个受控文件）；
`.venv/`、`third_party/`（SDK 压缩包与解包）、`references/` 均在 `.gitignore` 中，**不会随 git 同步**。

所以队友的"快速初始化"不是拷贝 SDK 目录，而是：

```bash
git clone https://github.com/OUZHENREN/omnihand-o10-bench.git
cd omnihand-o10-bench && git switch main && git pull
./scripts/setup_env.sh          # 自动下载 SDK v1.1.13 + 装 wheel + 建 .venv
source .venv/bin/activate && pytest
```

再做三件只有本机能做的事：`usermod -aG dialout`、`usbipd attach`、接线限流 1.50 A。
完整步骤见 `docs/first_power_on.md` 附录 C。

**对照基线**（负责人机器实测）：HW 3.0.0.0 / SW 1.2.7.0 / 24.000 V / 触觉 0 / 右手。
队友机器上这四项应一致，不一致先停下排查。

## 当天收尾

- 当日 **未做任何运动测试**：USB 线已拔除，`open_pose` 顺延到下次上机。
- 手保持在屈曲（装箱）姿态断电，机械上无影响；下次上电第一件事仍是低速张开。
- 收工状态：`dev/lead` 比 `main` 多 10 个提交，工作区干净，88 项测试通过。

## 下次上机开工清单（照顺序）

1. 插好 Type-C、确认稳压电源 24.00 V / **1.50 A**、`ON/OFF` 关断 → 上电，看电流 ≈0.20 A。
2. **Windows PowerShell**：`usbipd list` → `usbipd attach --wsl --busid 1-4`。
3. WSL：`ls -l /dev/ttyACM*` 有节点；若 `Permission denied` 先 `sudo chmod 666 /dev/ttyACM0`
   （根治：`sudo usermod -aG dialout $USER` 后重启 WSL）。
4. `python3 scripts/check_hardware.py --connection usb` 复跑一遍确认。
5. `python3 scripts/open_pose.py --speed-scale 0.5`，录视频。
6. 用视频向导师申请拓竹 A1。

## 后续

- CAN-FD 模块到货后：`bringup_can.sh` + 默认 socketcan 自检，复核 1 Mbps / 5 Mbps。
