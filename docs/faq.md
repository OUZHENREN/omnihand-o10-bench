# 常见坑（照着查，别自己摸索）

| # | 现象 | 原因 | 处理 |
| :-- | :--- | :--- | :--- |
| 1 | `ERROR-PASSIVE`、请求全超时 | 手没上电 / CAN_H·L 接反 / 端子虚接 | 先看 24 V 电流（≈0.2 A）→ 对调 H/L → 重做线头 |
| 2 | `usbipd attach` 后过一会 `can0 removed` | 碰了 USB 线，或在 Windows 侧重新插拔 | 重新 `usbipd attach --wsl --busid <id>`；或直接跑 `./scripts/bringup_can.sh` / `./scripts/smoke_real.sh`（自动 attach + 配置） |
| 3 | `usbipd bind` 报 `requires administrator privileges` | 不是管理员 | 用「终端(管理员)」跑一次 bind（只需一次） |
| 4 | `usbipd` 警告 `Unknown USB filter 'hrdevmon'` | 第三方 USB 过滤驱动 | 一般不影响；真失败时 `usbipd bind --force --busid <id>` |
| 5 | `mix_control_by_pt` 调用成功但手不动 | 本机固件不支持混控（实测） | 用 `squeeze_to_current`（位置+电流监控），不要依赖混控 |
| 6 | 空手闭合就"接触" | 绝对电流阈值太低（空夹本身 80–220 mA） | 主判据用位置误差（`contact_angle_error_rad`），别只看电流 |
| 7 | 温度一上来就 40 ℃+ | 读数粗、各关节基线不同 | 看**相对升温**（`max_temperature_rise_c`），别只看绝对值 |
| 8 | 编码换算返回空列表 | SDK 的 nanobind 收到 numpy 标量会静默返回空 | 已在 `angles_to_encoders` 里强制 `float()`；自己写代码时也照做 |
| 9 | Windows 上 clone 后 STL 打不开 | Git 把二进制当文本转换 | 仓库有 `.gitattributes`；若历史 clone 过，重新 clone 一次 |
| 10 | `pandas` 装不上 / 装了巨大 torch | `--index-url` 全局覆盖了源 | 先 `pip install --index-url .../cpu torch`，再装其它（见 bootstrap.sh） |
| 11 | `/mnt/h` 掉挂载（同步 Obsidian 失败） | 云盘客户端重连导致 drvfs 失效 | `sudo umount /mnt/h && sudo mount -t drvfs H: /mnt/h`，或直接跑 `./scripts/sync_obsidian.sh`（有 Windows 兜底） |
| 12 | 命令总要输 sudo 密码 | 没做一次性授权 | `sudo ./scripts/setup_permissions.sh`（venv 的 python 是软链，需对真实解释器 setcap） |
| 13 | 私有仓库里规则集提示"不会强制执行" | GitHub 免费账户不支持私有仓库分支保护 | 学生可申请 GitHub Student Pack 免费升 Pro；或改回 public；或装本地钩子 `./scripts/install_git_hooks.sh` |
| 14 | 跑标定/演示时 `❌ 安全层中止：温度读回数量异常：期望 10，实际 0`，SDK 日志 `request timeout (50ms)` | CAN 单帧接收超时（SDK 默认 50ms）；经 usbipd 转发或 50Hz 流送+高频读回时偶发 >50ms 抖动，SDK 返回空列表 | 已在 `config/o10_config.yaml` 的 `comm.frame_recv_timeout_ms: 150` + `read_retries: 3` 兜住；再执行 `sudo ip link set can0 txqueuelen 1000`（或重跑 `./scripts/bringup_can.sh`） |

> **"插好真机后一键任务报没有 can0"**：现在 `bringup_can.sh` / `smoke_real.sh` / `pre_demo_check.sh`
> 都会自动补上 `usbipd attach` → 加载驱动 → 配置 1M/5M FD。要做到**不弹密码**，先做一次性：
> `sudo ./scripts/setup_permissions.sh`（装 CAN 免密 helper）。仍失败时看它打印的提示（多半是首次需
> 在 Windows 管理员终端 `usbipd bind --busid <BUSID>`，或适配器被串口助手占用）。
