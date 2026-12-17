# 2026-12-17 CAN 一键拉起（usbipd 自动 attach + 驱动 + 配置）

## 一、结论

1. **问题定位**：插好真机后 `smoke_real.sh` 仍报"没有 can0"直接退出——脚本只检查不拉起，且 `usbipd` 里适配器处于 `Shared`（绑定过、本次未 attach）。
2. **根因**：一键任务缺"自动 attach + 加载驱动"这两步；手动要依次 `usbipd attach` → `modprobe` → `bringup_can.sh`。
3. **`bringup_can.sh` 改为全自动**：缺接口时先 `usbipd attach`（用户身份），再 `modprobe peak_usb/gs_usb`，等接口后配置 1M/5M FD；新增 `--attach-only` 供自检。
4. **一键脚本接入**：`smoke_real.sh`、`pre_demo_check.sh` 在 `can0` 未就绪时自动调用 bringup，不再直接失败。
5. **免密落地**：`setup_permissions.sh` 安装 `/usr/local/sbin/omnihand-can-up.sh` + `/etc/sudoers.d/omnihand-can`（NOPASSWD），跑过一次后一键任务不弹密码。
6. **实测**：WSL 内可直接调 `usbipd.exe attach --busid 1-4`（无需管理员）令 `can0` 出现；拔线→消失→直接跑 `smoke_real.sh`，自动 attach + 免密配置后 `can0` 为 `UP / <FD> / 1M-5M / ERROR-ACTIVE`，冒烟通过。
7. **校验**：新增脚本冒烟测试；ruff / pytest / 文档链接 / 台账 / 工作日志结构全部通过。
8. **venv 重建后免密失效**：setcap 绑定的是旧解释器，重建 venv 即丢；且系统 `python3.12` 不能直接加 cap（会让 ROS `rclpy` 失效）。改为复制解释器 `.venv/bin/python3-cap` 单独加能力，venv `python3` 软链过去；新增 `scripts/fix_can_capability.sh`（幂等修复）与 `scripts/canpy.sh`（显式入口）。
9. **VS Code 一键任务**：`.vscode/tasks.json` 新增「🚀 真机一键上机」（并设为 `Ctrl+Shift+B` 默认）与「🔧 一次性免密初始化」，CAN 相关任务说明同步改为自动 attach + 驱动。

## 二、时间线

| 时间 | 事件 | 结果 |
| :--- | :--- | :--- |
| 11:45 | 复现：smoke 无 can0 直接退出；`usbipd list` 显示 1-4 `XCAN-USB FD` 为 `Shared` | 定位为"未 attach + 未加载" |
| 11:50 | WSL 内调 `usbipd.exe attach --busid 1-4` | `can0` 随即出现（DOWN） |
| 11:55 | 重写 `bringup_can.sh`（自动 attach / modprobe / 接口探测 / 配置 + `--attach-only`） | 语法 + attach 分支实测通过 |
| 12:00 | `smoke_real.sh`、`pre_demo_check.sh` 接入自动 bringup；`self_check.sh` 提示更新 | 代码通过 |
| 12:03 | `setup_permissions.sh` 改为免密 helper（helper + sudoers，去掉旧 systemd 开机服务） | 语法通过；helper 分支用假 sudo 验证 |
| 12:06 | 新增 `tests/test_scripts.py`；跑 ruff / pytest / 文档 / 台账检查 | 全绿 |
| 12:16 | 用户输入密码安装免密 helper；拔适配器再跑 `smoke_real.sh` | 自动恢复：`can0` UP/1M-5M/FD，冒烟通过 |
| 12:31 | 更新 `.vscode/tasks.json`（新增 🚀 一键上机 / 🔧 免密初始化）；用 `/bin/bash -c './scripts/smoke_real.sh'` 复现任务 | detach→自动恢复→冒烟退出 0 |
| 12:50 | PR #10 合并后 CI 红：`Script exec bits` 失败（两个 `.py` 无执行位）；修 mode → PR #11 合并 | `main` CI 全绿（3.10/3.12 均 success） |
| 15:30 | 重建 venv 后 CAN 又报 `Permission denied` | 定位：setcap 加在旧解释器上，venv 重建即失效 |
| 15:40 | 方案确定：系统 python 不加 cap（会破坏 ROS `rclpy`）→ 复制为 `.venv/bin/python3-cap` 单独加能力 | venv `python3` 指向该副本 |
| 15:45 | 新增 `scripts/fix_can_capability.sh`（幂等恢复）与 `scripts/canpy.sh`（显式入口） | 免密创建 CAN raw socket 成功 |
| 20:50 | 清理根目录误留的 `py-cap`；补登记台账 / FAQ；补写本节日志 | 台账一致、链接通过 |
| 21:30 | 负责人反馈 Obsidian 里看不到今日日志 | 定位：兜底分支 PowerShell 吞 stdin，只同步了第一篇 |
| 21:49 | 重写 `sync_obsidian.sh`（重试+校验+索引+分组修复）并重跑 | 5 日志 + 6 规划 + 索引全部写入，字节核对一致 |

## 三、分节详情

### 3.1 问题复现（11:45–11:50）

| 现象 | 根因 |
| :--- | :--- |
| `smoke_real.sh` 报"没有 can0"并退出 1 | 脚本只 `ip link show can0` 检查，未 attach / 加载 / 配置 |
| `usbipd list` 中 1-4 为 `Shared` | 绑定过一次，但本次未 `attach`，WSL 内没有 `can0` |

- `usbipd bind` 只在 Windows 管理员终端做一次；每次插拔/重启 WSL 都必须再 `attach`，这正是"每次连好真机都挂不上"的来源。

### 3.2 自动拉起实现（11:50–12:03）

| 文件 | 改动 |
| :--- | :--- |
| `scripts/bringup_can.sh` | 自动 `usbipd attach`（调用者身份）→ `modprobe peak_usb/gs_usb` → 等接口 → 配置 1M/5M FD；`--attach-only` 只做 attach / 等接口 |
| `scripts/smoke_real.sh` | `can0` 未就绪先自动 bringup 再继续；`can_ready` 校验 `state UP` + `<FD>` |
| `scripts/pre_demo_check.sh` | 同样在缺接口时自动 bringup |
| `scripts/self_check.sh` | 提示改为"会自动 usbipd attach" |
| `scripts/setup_permissions.sh` | 安装免密 helper + `/etc/sudoers.d/omnihand-can` |
| `.vscode/tasks.json` | 新增「🚀 真机一键上机」（默认构建）与「🔧 一次性免密初始化」；CAN 任务说明改为全自动 |

- attach 关键点：`usbipd.exe` 始终以 `SUDO_USER`（Windows 用户）身份执行，避免 root 下 WSL interop 问题。

### 3.3 测试与检查（12:06）

| 检查 | 结果 |
| :--- | :--- |
| `bash -n` 全部脚本 | 通过 |
| `tests/test_scripts.py`（语法 + `--help` + 非法参数） | 通过 |
| `ruff check .` / `pytest` | 全绿 |
| `check_md_links.py` / `doc_index.py --check` / `worklog_check.py` | 通过 |

### 3.4 CI 失败与修复（12:41–12:50）

| 现象 | 根因 | 解决 |
| :--- | :--- | :--- |
| PR #10 合并后 CI 红叉，卡在 "Script exec bits" | `scripts/export_hand_stl.py`、`scripts/worklog_check.py` 带 shebang 但 git 记录为 `100644`（`core.fileMode=false`，本地 chmod 不入库） | `git update-index --chmod=+x` 改为 `100755` |
| 以为"合并失败" | 其实合并成功（`origin/main=780098e` Merge PR #10），只是 CI 红 | 补执行位后 PR #11 合并 |

- PR #11：`dev/lead → main`；合并提交 `3ff82e4`，`main` CI（Python 3.10 / 3.12）全绿。
- 顺带在 AGENTS §4 记录：负责人授权 AI 助手代为创建 PR 并合并 `main`（仍走 PR，不直推）。

### 3.5 venv 重建后的 CAN 能力恢复（15:30–16:00）

**现象**：重建 `.venv` 后，`check_hardware.py` 又报 `Permission denied`（bind CAN 接口），明明之前已经免密。

**根因**：`setcap cap_net_raw` 是绑在**具体文件**上的；venv 重建后 `python3` 是新文件，能力丢了。
而直接把能力加到系统 `/usr/bin/python3.12` 会破坏 ROS 的 `rclpy`（之前踩过，见 CS625 手册），所以不能走这条路。

**做法**（幂等，可反复执行）：

```text
1) 复制 /usr/bin/python3.12 → .venv/bin/python3-cap
2) 只给这份副本加 cap_net_raw：sudo setcap cap_net_raw+ep .venv/bin/python3-cap
3) venv 内 python3 / python3.12 / python 全部软链到 python3-cap
4) 脚本 scripts/fix_can_capability.sh 完成以上三步并自检 omnihand 可导入
5) scripts/canpy.sh 作为显式入口：等价于激活 venv 后跑 python
```

**验证**：不激活 venv、不要 sudo，直接

```python
socket.socket(socket.AF_CAN, socket.SOCK_RAW, socket.CAN_RAW)   # ✅ 创建成功
```

当前 `can0` 不存在是适配器未 attach（`bringup_can.sh` 会自动挂载），与能力无关。

**清理**：根目录误留的实验文件 `py-cap`（8 MB 副本）与最初的 `canpy` 已整理——后者移到 `scripts/canpy.sh` 并登记台账。

### 3.6 Obsidian 只同步了一篇（21:30–21:50）

**现象**：负责人反馈 `H:\...\06_omnihand灵巧手开发` 里看不到今天的日志。

**排查**：
- `H:` 在 WSL 里没挂载（`/mnt/h` → No such device），走的是 PowerShell 兜底分支；
- 兜底分支里 `copy_win` 在 `while read` 循环内调用 `powershell.exe`，**PowerShell 吞掉了循环的 stdin**，导致只处理第一篇就退出；
- 更早还有一层：`grep '\t工作日志/'` 用了字面量反斜杠，分组过滤不生效；
- 索引因此完全没生成（`00_索引.md` 停在 12-16）。

**修复**（重写 `scripts/sync_obsidian.sh`）：
1. PowerShell 调用加 `< /dev/null`，不再吞 stdin；
2. 分组用 bash `case/[[ ]]` 前缀匹配，不再依赖 grep 转义；
3. 逐文件 **3 次重试 + `Test-Path` 校验**（失败计数、退出码 3）；
4. 兜底分支也生成 `00_索引.md`（先写临时文件再复制）；
5. 输出每个文件的 ✅/❌，便于核对。

**验证**：重跑后 5 个日志 + 6 份规划 + 索引全部 ✅；再用 PowerShell 按字节核对，四个日志大小与仓库完全一致（含 12-17 的 9412 B）。

## 验证

- **真实 attach 分支**：`usbipd detach --busid 1-4` 后 `can0` 消失，跑 `./scripts/bringup_can.sh --attach-only` 输出"自动 attach 到 WSL → can 接口已就绪：can0"，退出 0。
- **免密 + 一键**：装好 helper 后，`usbipd detach` 使 `can0` 消失，直接跑 `./scripts/smoke_real.sh`：自动 attach → 免密 helper 配置 → `can0` 为 `state UP`、`<FD>`、`bitrate 1000000`、`dbitrate 5000000`、`ERROR-ACTIVE`；只读自检读回 10 关节，冒烟退出 0。
- **竞态修复**：attach 后 `can0` 注册有几百毫秒延迟，已加"等接口"逻辑，避免 helper 抢跑；修复前该场景会失败。
- **免密能力**：venv 重建后用 `scripts/fix_can_capability.sh` 恢复；不加 sudo 直接 `socket(AF_CAN, SOCK_RAW)` 创建成功（`getcap .venv/bin/python3-cap` = `cap_net_raw=ep`）。
- **VS Code 任务复现**：先 `usbipd detach` 使 `can0` 消失，再用 `/bin/bash -c './scripts/smoke_real.sh'`（与 VS Code 任务执行方式一致）跑：自动 attach → 免密配置 → 冒烟通过，退出 0。

## 限制与风险

- `peak_usb`（PCAN 模式）不支持 loopback，无法空跑自环；真正收发要上电且接对端。
- 自动 attach 依赖 Windows 侧 usbipd 服务与一次性 `usbipd bind`（管理员）；未 bind 时脚本只给提示、无法代办。
- 免密 helper 需一次性 `sudo ./scripts/setup_permissions.sh`；不装也能用，只是会提示输一次 sudo 密码。
- 若接口名不是 `can0`（如 `can1`），脚本会自动改用并提醒同步 `config/o10_config.yaml` 的 `can_interface`。

## 下一步

- 本次已装好免密 helper；以后插拔/重启 WSL 直接 `./scripts/smoke_real.sh` 即可（全自动、免密）。
- 上电后跑 `./scripts/smoke_real.sh --move` 复核一次张开动作。
- 以后凡是重建 venv（`bootstrap.sh` / `setup_env.sh`），顺手跑一次 `./scripts/fix_can_capability.sh`。
