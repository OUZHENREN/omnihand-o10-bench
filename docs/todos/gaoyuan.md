# 待办：高源（主力 A，上午真机）

> 只改自己的文件，避免冲突。更新日期：2026-12-11。
> 分支：`dev/gaoyuan`；主责：硬件链路、底座 CAD、Demo 1 & Demo 2。

## 准备期（12.11–12.13）

- [ ] 按 `docs/onboarding.md` 装好 WSL + VS Code + DSH + Obsidian
- [ ] `git clone` 仓库到 WSL 家目录，跑通 `./scripts/setup_env.sh` 和 `pytest`
- [ ] 领硬件：CAN-FD 适配器、24 V 电源、相机、推拉力计、道具

## 第 1 周（12.14–12.20）

- [ ] `./scripts/bringup_can.sh` 拉起 can0，`ip -details link show can0` 截图存档
- [ ] `python3 scripts/check_hardware.py` 通过，记录触觉数量（应为 0）
- [ ] 桌面底座 CAD 初版（PETG），打印第一版并上桌夹
- [ ] 写一条工作日志到 `docs/worklogs/2026-12/`

## 第 2 周（12.21–12.27）

- [ ] Demo 1 预抓握姿态库（张开/半握/对捏）
- [ ] 四类物体各 10 次抓取，记 CSV 到 `demos/demo1_grasp/results/`
- [ ] 输出《抓握参数库》交给冯连鹏做仿真复现

## 第 3–4 周

- [ ] Demo 2：相机标定 + AprilTag 检测 + 物体→范式映射
- [ ] 自动切换抓取联调，20 次连续测试
- [ ] 配合冯连鹏核对关节映射表（真机方向/限位为准）

## 安全自查

- [ ] 每次上机前：限流 1.50 A、底座固定、手部无人
- [ ] 只用 `SafeOmniHand` 下发指令，不直接碰底层 SDK
- [ ] 离场：`open_pose.py` → 断电 → `git push` → 群打卡
