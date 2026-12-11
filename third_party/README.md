# 第三方官方 SDK 存放目录

运行根目录的 `./scripts/setup_env.sh` 后，智元官方 SDK 会被拉取到本目录（已在 `.gitignore` 中忽略，不会提交）：

- `third_party/agilink_omnihand_sdk` —— C++ / Python / ROS 2 SDK，提供 `omnihand` Python 包

拉取完成后，请按 `third_party/agilink_omnihand_sdk/README_zh_cn.md` 指引：
1. 在 `.venv` 中安装对应架构（`linux/x64`）的 `omnihand` Python 包；
2. 执行一次 `sudo ./setup_udev.sh` 配置 CAN 设备权限。

> **URDF / MuJoCo / STL 模型不在本目录**：官方 `agilink_omnihand_description` 已整包入库到
> `assets/omnihand_description/`，可以直接离线使用，不需要再 clone。
