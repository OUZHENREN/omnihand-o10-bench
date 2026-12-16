# 上机就绪清单（正式开工前逐项勾）

> 更新：**2026-12-16**。环境与真机链路已打通（CAN-FD / 限力挤压 / 免密 / 仿真栈全部验证通过），最新进度见 §7；下方 §1–§6 保留作新人复现核对模板。
> 负责人：逐项确认；✅=完成，⬜=未做，⚠️=有风险。

## 1. 硬件（只有线下能确认）

| 项 | 状态 | 说明 |
| :--- | :---: | :--- |
| OmniHand 2025 右手（标准版） | ⬜ | 到货后核对手性、外观、铭牌 |
| 24 V 稳压电源（可限流） | ⬜ | 必须能设 **1.50 A** 限流，先限流再上电 |
| CAN-FD 适配器 | ⬜ | 官方推荐 ZLG USBCANFD（100U/200U）；SocketCAN 也可 |
| CAN-FD 线（CAN_H/CAN_L） | ⬜ | 接反会完全无响应 |
| 1080p 2.8 mm 90° USB 相机 | ⬜ | Demo 2 用 |
| 50 N 数显推拉力计 | ⬜ | Demo 1 抗拉拔 |
| 桌夹 / 底座 | ⬜ | 高源 CAD 打印，PETG |
| 测试道具 | ⬜ | 海绵块、纸杯、半瓶水、积木（多直径） |

## 2. 软件环境（每台笔记本都要过一遍）

| 项 | 状态 | 命令 / 说明 |
| :--- | :---: | :--- |
| WSL2 + Ubuntu 24.04 | ⬜ | `wsl -l -v`，见 `docs/onboarding.md` |
| 仓库在 WSL 家目录 | ⬜ | `~/omnihand-o10-bench`，不要在 `/mnt/e` |
| `.venv` + 依赖 | ⬜ | `./scripts/setup_env.sh && source .venv/bin/activate` |
| 官方 `omnihand` Python 包 | ⬜ | `./scripts/setup_env.sh` 自动下载 v1.1.13 并装 wheel；见 [sdk_install.md](sdk_install.md) |
| `can0` 能拉起 | ⬜ | `./scripts/bringup_can.sh` → `ip -details link show can0` |
| 只读自检 | ⬜ | `python3 scripts/check_hardware.py`（10 关节 OK；标准版触觉按压恒 0） |
| 单测 | ⬜ | `pytest`（全绿通过） |
| MuJoCo（冯连鹏） | ⬜ | `pip install -e ".[sim]"`；`python3 sim/load_model.py` |
| AprilTag（高源） | ⬜ | `pip install -e ".[vision]"`；`python3 demos/demo2_vision_grasp/detect_tags.py` |

## 3. 仓库与协作

| 项 | 状态 | 说明 |
| :--- | :---: | :--- |
| `main` 分支保护 | ⬜ | GitHub → Settings → Branches → Require PR |
| 两位 collaborator | ⬜ | 高源、冯连鹏 |
| 分支 `dev/gaoyuan`、`dev/fenglianpeng` | ⬜ | 第一次 `git checkout -b` |
| 每人 TODO 文件已认领 | ⬜ | `docs/todos/*.md` |
| DSH 可用 | ⬜ | `dsh web`，API Key 私下发放 |

## 4. 安全（缺一不可）

| 项 | 状态 | 说明 |
| :--- | :---: | :--- |
| 限流 1.50 A 已验证 | ⬜ | 用万用表/电源面板确认 |
| 底座固定、桌面无障碍 | ⬜ | 桌夹压紧，垫橡胶/纸板 |
| 上机安全清单打印上墙 | ⬜ | `docs/onboarding.md` 第 9 节 |
| 急停方式明确 | ⬜ | 电源开关位置、拔线顺序写清楚 |
| 首次上电只跑只读脚本 | ⬜ | `check_hardware.py`，确认不动机器 |

## 5. 首次上机顺序（照做即可）

```bash
cd ~/omnihand-o10-bench && source .venv/bin/activate
./scripts/bringup_can.sh
python3 scripts/check_hardware.py          # 只读，确认 10 关节、tactile=0
python3 scripts/smoke_test_socketcan.py   # 只读
python3 scripts/open_pose.py              # 第一次动作，低速度，手边留人
```

任何一步失败，先查 `docs/official.md` 里的 `TROUBLESHOOTING.md`，不要反复上电试。

## 6. 当前已知风险

1. **限速基准 2.0 rad/s 是推算值**，首次上真机要用 `speed_scale` 从 0.5 起试。
2. **标准版无触觉**，Demo 3 只能靠位置/电流间接判断接触，方案上已按此设计。
3. **被动关节**在仿真里是自由自由度，真机由连杆带动，姿态会有偏差。
4. **手眼标定**尚未做，Demo 2 先用"固定工位 + 人工摆位"近似。
5. 网络偶发 TLS 抖动，`git push` 失败时重试即可。

---

## 7. 现状更新（2026-12-16，已完成项）

| 项 | 状态 | 证据 |
| :--- | :---: | :--- |
| CAN-FD 链路 | ✅ | `can0` UP、1 Mbps/5 Mbps、H/L 已对正、收发 0 错误 |
| 关节读取与方向 | ✅ | 10 关节在限位内；编码往返误差 0.005 rad；10 关节方向已核对 |
| 触觉 | ✅ 确认无 | 按压后数据仍全 0（标准版） |
| 位置控制 | ✅ | 0.67 s 开合（speed 1.0），末端误差 0.02 rad |
| 接触检测 | ✅ | 位置误差为主判据，空夹不误报 |
| 限力挤压 | ✅ | 电流到限即停并回退（700 mA → 14 mA） |
| 两个固定演示 | ✅ | `quick` / `pinch`（食指+拇指）真机跑通 |
| 环境（Python/RL） | ✅ | torch/gymnasium/SB3/pandas/… 已装，PPO 冒烟通过 |
| 渲染 | ✅ | `MUJOCO_GL=egl` 与 `osmesa` 均可离屏渲染 |
| 免密 | ✅ | `check_hardware.py` / `pre_demo_check.sh` 免 sudo 通过 |
| 协作基建 | ✅ | `main` 规则集保护（仅 Admin bypass）+ 协作者 + `CODEOWNERS` + 四分支已对齐 |
| 待办 | ⬜ | 底座 CAD 打印、Demo 1 标定采集、Demo 2 顺接、Demo 3 仿真 |
