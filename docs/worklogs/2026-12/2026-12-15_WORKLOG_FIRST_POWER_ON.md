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

## 下一步

1. `python3 scripts/open_pose.py --speed-scale 0.5` 首次张开五指，录视频。
2. 用视频向导师申请拓竹 A1。
3. CAN-FD 模块到货后：`bringup_can.sh` + 默认 socketcan 自检。
