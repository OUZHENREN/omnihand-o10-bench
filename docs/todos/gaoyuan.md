# 待办：高源（真机 09:00–13:00）

> 更新：2026-12-16。分支 `dev/gaoyuan`；主责 `demos/demo1_grasp/`、`demos/demo2_vision_grasp/` 与 `cad/`。

## W1（12.17–12.21，参考节奏）：复现与底座

- [ ] `./scripts/bootstrap.sh --role real` → `source .venv/bin/activate` → `./scripts/self_check.sh` 全绿
- [ ] `sudo ./scripts/setup_permissions.sh`（一次），之后确认 `pre_demo_check.sh` 与 `check_hardware.py` 不再要密码
- [ ] 复现基础动作：`check_hardware` / `open_pose` / `fixed_demos.py --demo quick|pinch`
- [ ] 通读 `docs/faq.md` 的 13 个坑，确认能自己排查
- [ ] 底座 CAD 出图 → PETG 打印第一版 → 桌夹固定（12-17 已出立姿底座 v1：`cad/O10_Stand_Base.step`；待打印/试装）
- [ ] 在 `dev/gaoyuan` 跑通一次本地 commit + `ruff check . && pytest` + `git push origin dev/gaoyuan`

## 附加（自选）：网页手势台 webgui

- [x] M1：three.js 本地预览 + 滑条/批量输入/预设手势/指尖距离（`webgui/`，12-19）
- [ ] M2：FastAPI + MuJoCo 桥（网页动作驱动仿真）
- [ ] M3：手型曲线（画一笔 → 多关节）
- [ ] M4：接真机（必须过 `SafeOmniHand`，限速/看门狗/急停）
- [ ] M5：自然语言 → 手势

## W2（12.22–12.28，参考节奏）：Demo 1 抓取与标定

- [ ] 用 `scripts/calibrate_poses.py` 标定 open/pre_grasp/pinch/power，写进 `config/poses.yaml`
- [ ] 用 `scripts/calibrate_grasp.py` 标定每类物体的限力电流窗口（记 `demos/demo1_grasp/results/`）
- [ ] 海绵块/纸杯/半瓶水/积木 各 10 次，`--record` 存 CSV
- [ ] `analyze_results.py --plot` 出成功率图，目标 **≥90%**
- [ ] 50 N 推拉力计测抗拉拔峰值，记进备注

## W3（12.29–01.04，参考节奏）：Demo 1 收口 + 顺接 Demo 2 视觉

- [ ] 补齐 Demo 1 抗扰动数据
- [ ] 用 `print/` 棋盘格完成相机内参标定（`calibrate_camera.py`）与 AprilTag 检测（`detect_tags.py`）
- [ ] 串联 `vision_grasp.py` 实现简单物体视觉引导抓取 ≥8/10

## W4（01.05–01.11，参考节奏）：联调与彩排

- [ ] 配合冯连鹏在 14:00–18:00 时段做 Demo 3 真机位置级验证
- [ ] 全流程彩排 2 次，记录每次失败点

## 每次上机必做

- [ ] 24 V / 1.50 A / 底座固定 / 周围无人
- [ ] `./scripts/pre_demo_check.sh` 通过
- [ ] 离场：`open_pose.py --yes` → 断电 → 本地 `git commit`（一块功能完成再 `git push origin dev/gaoyuan`）
