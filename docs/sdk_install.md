# 安装官方 SDK（OmniHand 2025 / O10）

> 官方仓库：https://github.com/AgibotTech/agilink_omnihand_sdk
> 当前版本：**v1.1.13**（2026-12-04 发布）
> 许可证：Mulan PSL v2

## 0. 先搞清楚一件事：不用 clone 整个仓库

官方 SDK 仓库里**包含预编译二进制**，整仓约 **2 GB**。真正需要的是 Release 里的
**发布压缩包（约 76 MB）**，里面已经有 C++ 库、Python wheel、demo 和测试。

| 方式 | 体积 | 什么时候用 |
| :--- | :--- | :--- |
| **Release 压缩包（推荐）** | ~76 MB | 正常开发，二进制都在 |
| `git clone` 整仓 | ~2 GB | 想看 SDK 源码历史/提 issue 时 |

## 1. 一键安装（推荐）

在 WSL 里：

```bash
cd ~/omnihand-o10-bench
./scripts/setup_env.sh
```

脚本会依次：装系统依赖 → 建 `.venv` → 装本项目依赖 → **下载 SDK 发布包到
`third_party/omnihand_sdk/`** → 自动挑选匹配 Python 版本的 wheel 并安装。

指定其他版本：

```bash
OMNIHAND_SDK_VERSION=v1.1.12 ./scripts/setup_env.sh
```

## 2. 手动安装（脚本失败时照这个来）

### 2.1 下载

x86_64（我们两台笔记本都是）：

```bash
cd ~/omnihand-o10-bench
mkdir -p third_party && cd third_party

curl -fL -o sdk.zip \
  https://github.com/AgibotTech/agilink_omnihand_sdk/releases/download/v1.1.13/omnihand_sdk_release_v1.1.13_ubuntu22_x64.zip

unzip -q sdk.zip
mv omnihand_sdk_release_v1.1.13_ubuntu22_x64 omnihand_sdk
```

ARM 机器（树莓派/Jetson）把 URL 里的 `x64` 换成 `aarch64`。

也可以在网页手动下：
https://github.com/AgibotTech/agilink_omnihand_sdk/releases/tag/v1.1.13

### 2.2 安装 Python 包

```bash
cd ~/omnihand-o10-bench
source .venv/bin/activate

# 自动选匹配当前 Python 的 wheel
ls third_party/omnihand_sdk/linux/x64/python/
# omnihand-1.1.13-cp310-cp310-linux_x86_64.whl
# omnihand-1.1.13-cp311-...
# omnihand-1.1.13-cp312-cp312-linux_x86_64.whl   ← Python 3.12 用这个
# omnihand-1.1.13-cp313-...  cp314-...

pip install third_party/omnihand_sdk/linux/x64/python/omnihand-1.1.13-cp312-cp312-linux_x86_64.whl
```

wheel 对应关系：`cp310/cp311/cp312/cp313/cp314` = Python 3.10–3.14，**必须匹配**，否则报
`not a supported wheel on this platform`。

### 2.3 验证

```bash
python3 -c "from omnihand import OmniHand2025, HandType; print(HandType.RIGHT)"
```

能打印 `HandType.RIGHT` 就说明装好了（此时还没连硬件，只验证导入）。

### 2.4 C++ SDK 与 USB 权限（需要 sudo）

只用 Python 的话 C++ 可跳，但 **udev 权限建议做**（CAN 适配器/串口要用）：

```bash
cd ~/omnihand-o10-bench/third_party/omnihand_sdk/linux/x64

./install.sh                 # C++ SDK 装到 /usr/local（可跳过）
sudo ./setup_udev.sh         # ⚠️ 先插上 CAN 适配器再跑，脚本按当前 USB 设备生成规则
# 然后注销并重新登录（或重启 WSL：在 Windows 执行 wsl --shutdown）
```

## 2.5 两种连接方式（看你的 CAN 盒是哪种）

| 适配器 | 配置 `connection` | 需要做什么 |
| :--- | :--- | :--- |
| **ZLG USBCANFD**（100U-mini / 100U / 200U） | `zlgcan` | 无需 `can0`、无需 root；wheel 里已带 `libusbcanfd.so`。首次插上后跑一次 `sudo ./setup_udev.sh` 给 USB 权限 |
| 任何有 SocketCAN 驱动的 CAN 卡 | `socketcan` | 先 `./scripts/bringup_can.sh` 拉起 `can0`，操作 `can0` 需要权限 |
| **包装自带 USB Type-C 线**（过渡） | `usb` | 只需插 Type-C，无需 CAN 盒；Ubuntu 下设备一般是 `/dev/ttyACM0`。仍需 24 V XT30 供电 |

改 `config/o10_config.yaml`：

```yaml
connection: zlgcan     # 或 socketcan
canfd_channel_id: 0    # 200U 双通道：0/1；100U 恒为 0
```

临时切换不改文件：

```bash
python3 scripts/check_hardware.py --connection zlgcan
```

### USB 直连（CAN 盒未到时的过渡方案）

```bash
# 1. 插上 Type-C 后确认设备节点
ls /dev/ttyACM*
lsusb | grep -i -E "serial|cdc"

# 2. 只读自检（不改配置文件，临时切连接方式）
python3 scripts/check_hardware.py --connection usb
```

注意：**USB 线只传数据，不供电**，手必须同时接 24 V XT30 供电。
若设备节点不是 `/dev/ttyACM0`，用 `--connection usb` 前先在配置里改 `uart_port`。

## 3. 接上硬件之后的顺序

```bash
cd ~/omnihand-o10-bench && source .venv/bin/activate
./scripts/bringup_can.sh            # 拉起 can0（1M/5M，采样点 80%/75%）
python3 scripts/check_hardware.py   # 只读自检：机型/关节/触觉数量
```

## 4. 常见问题

| 现象 | 原因 / 解决 |
| :--- | :--- |
| `No module named 'omnihand'` | 没激活 `.venv`，或 wheel 没装 |
| `not a supported wheel` | wheel 的 `cpXXX` 和当前 Python 版本不匹配 |
| `python3 -m venv` 失败，提示装 `python3.12-venv` | `sudo apt install python3.12-venv python3-pip` |
| 下载很慢/失败 | 重试几次；或用浏览器下 Release 再拷进 WSL（`cp /mnt/c/Users/你/Downloads/xxx.zip .`） |
| 装了 SDK 还是连不上手 | 先查 can0 是否 UP、CAN_H/L 是否接反、电源是否 24 V |
| udev 规则没生效 | 规则里写的是设备序列号；必须**插着设备**跑 `setup_udev.sh`，然后注销重登 |

## 5. 版本记录

| 日期 | SDK 版本 | 结果 |
| :--- | :--- | :--- |
| 2026-12-15 | v1.1.13 | 下载 76 MB 包、解压正常；`cp312` wheel 在 Python 3.12 下导入成功，`create_hand_socketcan` / `get_all_active_joint_angles` 等接口齐全 |