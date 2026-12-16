# 待办：高源（真机 09:00–13:00）

> 更新：2026-12-16。分支 `dev/gaoyuan`；主责 `demos/demo1_grasp/` 与真机。

## W1 12.17–12.21：复现与底座

- [ ] `./scripts/bootstrap.sh --role real` → `./scripts/self_check.sh` 全绿
- [ ] `sudo ./scripts/setup_permissions.sh`（一次），之后确认 `check_hardware.py` 不再要密码
- [ ] 复现今天全部动作：`check_hardware` / `open_pose` / `fixed_demos.py --demo quick|pinch`
- [ ] 手写一遍 `docs/faq.md` 的 12 个坑，确认能自己排掉
- [ ] 底座 CAD 出图 → PETG 打印第一版 → 桌夹固定
- [ ] 第一次 PR 演练（改一个注释即可）

## W2 12.22–12.28：Demo 1

- [ ] 用 `scripts/calibrate_poses.py` 标定 open/pre_grasp/pinch/power，写进 `config/poses.yaml`
- [ ] 用 `scripts/calibrate_grasp.py` 标定每类物体的电流窗口（记 `results/`）
- [ ] 海绵块/纸杯/半瓶水/积木 各 10 次，`--record` 存 CSV
- [ ] `analyze_results.py --plot` 出成功率图，目标 **≥90%**
- [ ] 50 N 推拉力计测抗拉拔峰值，记进备注

## W3 12.29–01.04：Demo 2 真机

- [ ] 配合负责人的视觉脚本，把检测位姿接到抓取流程
- [ ] 简单物体真机抓取 ≥8/10
- [ ] 补 Demo 1 抗扰动数据

## W4 01.05–01.11：Demo 3 + 彩排

- [ ] 冯给仿真参数后，做 Demo 3 真机位置级演示（14–18 段与冯共用）
- [ ] 全流程彩排 2 次，记录每次失败点

## 每次上机必做

- [ ] 24 V / 1.50 A / 底座固定 / 周围无人
- [ ] `./scripts/pre_demo_check.sh` 通过
- [ ] 离场：`open_pose.py` → 断电 → `git push`
