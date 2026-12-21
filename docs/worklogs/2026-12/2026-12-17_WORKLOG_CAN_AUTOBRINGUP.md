# 2026-12-17 底座 CAD / 安全协议加固 / CAN 一键拉起

## 一、结论

1. **立姿桌面底座 v1 完成**：按用户提供的官方 O10 天机转接法兰（小号）建模，桌面放置 + 4 寸 G 型夹固定，用 ISO 9409-1-50-4-M6 侧竖装灵巧手；官方法兰腕侧不改。
2. **真机软件安全协议落地**：`init → preflight → SafeOmniHand 限幅运动 → hold 期体检 → safe_finish`，所有真机入口（Demo 1/2、标定、张开、冒烟）统一接入。
3. **先仿真后真机**：新增 MuJoCo 限位测试逐条校验 Demo 1 姿态与轨迹；电流/温度/固件标志由假手单测覆盖。
4. **真机首次低速张开通过**：preflight 温度 36 ℃、供电 24.000 V、10 关节正常；张开后角度近全伸，无停滞/越界/硬错误。
5. **硬物抓取自动判停生效**：两次闭合均由电流判据提前截停（增量 +476 mA / 绝对 301 mA），自动回退卸力后张开。
6. **CAN 一键拉起**：`bringup_can.sh` 改为自动 `usbipd attach` → `modprobe peak_usb/gs_usb` → 配置 1M/5M FD；`smoke_real.sh`、`pre_demo_check.sh` 缺接口时自动补齐。
7. **免密落地**：`setup_permissions.sh` 安装 CAN 免密 helper + sudoers，一键任务不再弹密码；VS Code 新增「🚀 真机一键上机」（默认 `Ctrl+Shift+B`）与「🔧 一次性免密初始化」。
8. **本次已把远端更新同步到本地**：GitHub `github.com` 直连超时，改用 API tarball 取 `main`；ruff / pytest / 文档链接 / 台账 / 日志结构全绿。

## 二、时间线

| 时间 | 事件 | 结果 |
| :--- | :--- | :--- |
| 10:15 | 底座 CAD v1 + 官方连接法兰导出、装配校验 | 无干涉，单实体 466 cm³ |
| 11:00 | 真机安全协议加固（safety_guard / 各入口 / MuJoCo 测试） | ruff + 129 passed |
| 11:10 | 连真机：`usbipd attach` → 用户重启 CAN 服务 → 只读预检 | can0 UP/1M-5M/FD，预检通过 |
| 11:11 | 首次低速张开 `open_pose --speed-scale 0.3` | 平滑张开，温度 35 ℃ |
| 11:14 | 硬物抓取两次（pinch，speed 0.3） | 两次均自动判停并回退 |
| 11:45 | 复现：`smoke_real.sh` 无 can0 直接退出 | 定位为"未 attach + 未加载" |
| 11:50 | WSL 内 `usbipd.exe attach` | can0 出现（DOWN） |
| 11:55 | 重写 `bringup_can.sh`（自动 attach/modprobe/配置 + `--attach-only`） | 语法与 attach 分支通过 |
| 12:00 | `smoke_real.sh`、`pre_demo_check.sh` 接入自动 bringup | 通过 |
| 12:03 | `setup_permissions.sh` 改免密 helper + sudoers | 语法通过 |
| 12:06 | 新增 `tests/test_scripts.py`，跑全套检查 | 全绿 |
| 12:16 | 用户装免密 helper 后拔插适配器重跑冒烟 | 自动恢复并冒烟通过 |
| 12:31 | 更新 `.vscode/tasks.json`（🚀 / 🔧 任务） | 任务方式复现通过 |
| 19:40 | 拉取远端更新（github.com 超时，改用 API tarball） | 12 个文件同步 + 任务合并 |

## 三、分节详情

### 3.1 底座 CAD 与官方连接法兰（10:15）

| 项目 | 结果 |
| :--- | :--- |
| 文件 | `cad/O10_Stand_Base.step`（单实体，mm）、`.stl`、`cad/O10_Stand_Assembly.step` |
| 外形 | 180 × 140 × 100 mm；底板 180×140×12、R12；顶面 Z=100 |
| 顶部接口 | 4× M6 热熔螺母，PCD50，45°/135°/225°/315°，孔 Φ8.0×深 14；4× M6×20 |
| 定位 | Φ32.0×2.2 沉台（配官方法兰 Φ31.5×1.8 凸台，FDM 留间隙） |
| 走线 | 中心 Φ27 通孔对法兰 Φ26；背面 +Y 18 mm C 形槽，z=22–58 |

- 装配校验：Φ31.5 凸台进 Φ32.0 沉台、法兰 ISO 面与顶盘贴平、Φ26 对 Φ27、CAD 无干涉。
- 官方法兰复制到 `cad/official/`（SLDPRT/STEP/STL，几何未改）；未标注许可证，再分发前需确认授权。
- 待确认：手掌朝向/线束出口方向、M6 热熔螺母需另备、手侧接头大于 Φ27 时先穿线。

### 3.2 真机安全协议加固（11:00–11:05）

- `core_sdk/safety_guard.py`：新增 `check_error_flags()`、`check_health()`、`hold()`；`settle()` 走带体检的 `hold()`；
  stream 末端未到位改为抛 `SafetyError`；新增 `safe_finish()`（release + 张开，失败提示立即按稳压电源 ON/OFF 断电）。
- 真机入口 `grasp_demo.py`、`sweep_grasp.py`、`fixed_demos.py`、`vision_grasp.py`、`calibrate_grasp.py`、
  `calibrate_poses.py`、`open_pose.py`、`smoke_test_socketcan.py` 统一补齐 preflight / 保持期体检 / 收尾。
- 新增 `tests/test_safety_mujoco.py`：用官方 MJCF 校验 Demo 1 姿态与 SafeOmniHand 轨迹每一条指令的限位。
- 仿真先验：`mujoco 4.1.0` 下通过；电流/温度/固件标志无法在 MuJoCo 复现，由假手测试覆盖。

### 3.3 真机连接与首次低速张开（11:10–11:11）

- Windows 侧 `XCAN-USB FD`（`0c72:0012`，busid `2-1`）原为 `Shared` 未 attach；`usbipd attach --wsl --busid 2-1` 后出现 `can0`。
- `can0` 起初 DOWN；用户 `sudo systemctl restart omnihand-can.service` 后 `UP / ERROR-ACTIVE / 1M-5M / FD`。
- `pre_demo_check.sh` 通过：10 关节正常、24.000 V、温度峰值 36 ℃、最大电流 195 mA；无硬错误、无限位越界。
- 手型仍上报 `UNKNOWN`（按配置 RIGHT 使用，需实物核对）；`commu_except` 残留告警按 S25 不阻断。
- 首次动作（用户确认 24 V / 1.50 A、底座固定、周围无人）：

```bash
.venv/bin/python scripts/open_pose.py --speed-scale 0.3 --yes
```

- 从 `[0.0, -0.7748, 0.8324, -0.0771, 1.2939, 1.4033, 0.0802, 1.3947, 0.0929, 1.4262]` 平滑张开到近全伸
  `[…, 0.0048, 0.0256, 0.0074, 0.0283]`；后检温度 35 ℃、最大电流 11 mA，无停滞/越界/硬错误。

### 3.4 硬物抓取自动堵转识别（11:14–11:15）

- 两次执行 `grasp_demo --object 硬物 --pose pinch --speed-scale 0.3 --hold 0.5 --yes`，均在闭合阶段 `contacted=True`：
  - 第 1 次 `reason=contact: 电流增量 +476 mA ≥ 250 mA`
  - 第 2 次 `reason=contact: 电流 301 mA ≥ 300 mA`
- 两次都自动回退卸力、保持 0.5 s 后张开，无 SafetyError；测后角度近全伸、温度 33 ℃、最大电流 26 mA。
- 结论：电流/增量兜底先于位置误差（0.12 rad）触发；测后未出现固件 `stalled`，软件在持续堵转前已截停。
  专验 `stalled` 需另设计受控堵塞测试，不靠调大限值制造堵转。

### 3.5 问题复现：一键冒烟缺 can0（11:45–11:50）

| 现象 | 根因 |
| :--- | :--- |
| `smoke_real.sh` 报"没有 can0"退出 1 | 脚本只 `ip link show can0` 检查，未 attach / 加载 / 配置 |
| `usbipd list` 中适配器为 `Shared` | 绑定过一次，但本次未 `attach` |

- `usbipd bind` 只需在 Windows 管理员终端做一次；每次插拔/重启 WSL 都必须重新 `attach`——这是一键任务失配的来源。

### 3.6 自动拉起与免密实现（11:50–12:03）

| 文件 | 改动 |
| :--- | :--- |
| `scripts/bringup_can.sh` | 自动 `usbipd attach`（调用者身份）→ `modprobe peak_usb/gs_usb` → 等接口 → 配置 1M/5M FD；`--attach-only` |
| `scripts/smoke_real.sh` | 未就绪先自动 bringup 再继续；`can_ready` 校验 `state UP` + `<FD>` |
| `scripts/pre_demo_check.sh` | 缺接口时自动 bringup |
| `scripts/setup_permissions.sh` | 安装 `/usr/local/sbin/omnihand-can-up.sh` + `/etc/sudoers.d/omnihand-can`（NOPASSWD），去掉旧 systemd 服务 |
| `.vscode/tasks.json` | 新增 🚀 真机一键上机（默认构建）/ 🔧 一次性免密初始化；CAN 任务说明改全自动 |

- attach 关键点：`usbipd.exe` 以 `SUDO_USER`（Windows 用户）身份执行，避免 root 下 WSL interop 问题。

### 3.7 测试与检查（12:06）

| 检查 | 结果 |
| :--- | :--- |
| `bash -n` 全部脚本 / `tests/test_scripts.py` | 通过 |
| `ruff check .` / `pytest` | 全绿 |
| `check_md_links.py` / `doc_index.py --check` / `worklog_check.py` | 通过 |

### 3.8 拉取远端更新（19:40–20:10）

- `git fetch` 报 `GnuTLS recv error (-110)`、`curl https://github.com` 超时；`api.github.com` 与 codeload 可用。
- 改用 API tarball 取 `main`（`3ff82e4c6`，25.6 MB）落地核对，同步 12 个文件：
  `.vscode/tasks.json`、`AGENTS.md`、`README.md`、`.github/workflows/ci.yml`、`docs/{faq,first_power_on,handover,kickoff,onboarding,manifest,worklogs/README}`、
  `docs/worklogs/2026-12/2026-12-17_WORKLOG_CAN_AUTOBRINGUP.md`、`print/README.md`、
  `scripts/{bringup_can,pre_demo_check,self_check,setup_permissions,smoke_real}.sh`、`scripts/doc_index.py`、
  `scripts/worklog_check.py`、`scripts/export_hand_stl.py`、`tests/test_scripts.py`、`print/*assembled*.stl` 等。
- `.vscode/tasks.json` 以远端为底，保留本地 3 个任务（DSH Web / MuJoCo 查看器 / ㉙ CAN 自检），共 33 个任务。
- 保留本地更新的文件不动：`cad/README.md`、`docs/todos/gaoyuan.md`（本地领先远端 CAD 提交），以及本地未提交的安全层改动。
- 合并后按新规则把当天两篇日志并为本篇；`doc_index.py --write` 重新生成 `docs/index.md`。

## 校验

- **真实 attach 分支**：`usbipd detach` 后 `can0` 消失，`./scripts/bringup_can.sh --attach-only` 输出"自动 attach → can 接口已就绪：can0"，退出 0。
- **免密 + 一键**：装好 helper 后 detach 再跑 `./scripts/smoke_real.sh`：自动 attach → 免密配置 → `can0` UP/`<FD>`/1M-5M/ERROR-ACTIVE，只读自检读回 10 关节，退出 0。
- **竞态修复**：attach 后 `can0` 注册有几百毫秒延迟，已加"等接口"逻辑，避免 helper 抢跑。
- **任务复现**：以 `/bin/bash -c './scripts/smoke_real.sh'`（同 VS Code 任务执行方式）验证自动恢复。

## 验证

```bash
.venv/bin/ruff check .                    # 通过
.venv/bin/pytest                          # 129 passed
python3 scripts/check_md_links.py         # 通过
python3 scripts/doc_index.py --check      # 通过
python3 scripts/worklog_check.py          # 通过（一天一篇）
```

## 限制与风险

- `peak_usb`（PCAN 模式）不支持 loopback，无法空跑自环；真正收发需上电并接对端。
- 自动 attach 依赖 Windows 侧 usbipd 服务与一次性 `usbipd bind`（管理员）；未 bind 时只能提示。
- 免密 helper 需一次性 `sudo ./scripts/setup_permissions.sh`；不装也能用，只是会提示输密码。
- 接口名若非 `can0`（如 `can1`），脚本自动改用并提醒同步 `config/o10_config.yaml`。
- 真机侧既有风险不变：无触觉、无力闭环、掉线保持姿态、无硬件急停；仍需人工守在电源旁。

## 下一步

- 插拔/重启 WSL 后直接 `./scripts/smoke_real.sh` 即可全自动免密拉起；上电后 `--move` 复核一次张开。
- 后续抓握/保持测试复核 `hold()` 回读频率与过温/过流阈值；stream 末端"未到位"阈值结合实测调整。
- 本地安全层与底座 CAD 提交后推 `dev/gaoyuan`。
