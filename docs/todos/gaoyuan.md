# 待办：高源（主力 A，上午真机）

> 只改自己的文件，避免冲突。更新日期：2026-12-11。
> 分支：`dev/gaoyuan`；当前主责：硬件链路、底座 CAD、**Demo 1**（Demo 2 暂停）。

## 12.14–12.15：只做环境

- [ ] 按 `docs/onboarding.md` 装好 WSL + VS Code + DSH + Obsidian
- [ ] `git clone` 到 WSL 家目录，`./scripts/setup_env.sh`，`pytest` 全过
- [ ] `./scripts/self_check.sh` 全绿（CAN 相关黄色可接受，硬件还没到）
- [ ] 装官方 `omnihand` 包（按 SDK 的 `README_zh_cn.md`）

## 硬件到货后

- [ ] `./scripts/bringup_can.sh` 拉起 can0，`ip -details link show can0` 截图存档
- [ ] `python3 scripts/check_hardware.py` 通过，记录触觉数量（应为 0）
- [ ] 桌面底座 CAD 初版（PETG），打印第一版并上桌夹
- [ ] 第一次上电：只读脚本 → `open_pose.py`，全程 < 1.50 A

## Demo 1（当前唯一主线）

- [ ] 微调 `demos/demo1_grasp/poses.py` 的四组姿态，记录到工作日志
- [ ] 四类物体各 10 次抓取，`--record` 写 CSV
- [ ] `python3 demos/demo1_grasp/analyze_results.py --plot` 出成功率图
- [ ] 50 N 推拉力计测抗拉拔峰值，补进 CSV 备注
- [ ] 给出每类物体的最优参数组合

## Demo 2（暂停，不投入时间）

代码已就绪（`demos/demo2_vision_grasp/`），等 Demo 1 稳定 + 相机到货后再启动。

## 安全自查

- [ ] 每次上机：限流 1.50 A、底座固定、手部无人
- [ ] 只用 `SafeOmniHand` 下发，不直接碰底层 SDK
- [ ] 离场：`open_pose.py` → 断电 → `git push` → 群打卡
