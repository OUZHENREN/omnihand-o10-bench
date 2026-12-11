# 2026-12-11 WORKLOG REPO_BOOTSTRAP

## 结论

仓库完成从"空骨架"到"可上机、可仿真、可交接"的第一版：
安全封装补齐限位与限速，官方模型入库，文档/日志/分工落地，CI 全绿。

## 改动

**代码与环境**

- `core_sdk/limits.py`：官方 O10 左右手 10 关节限位表 + 速度表（存档），越界裁剪
- `core_sdk/safety_guard.py`：闭环限速 `move_to()`、`open_pose()`、超时保护、`SafetyError/Warning`
- `core_sdk/hardware.py`：触觉/机型只读探测
- `core_sdk/urdf.py`：URDF 解析与限位对照
- `scripts/check_hardware.py`、`scripts/open_pose.py`（替代 `return_zero.py`）
- `config/o10_config.yaml`：固定右手，新增 `max_joint_speed_rad_s: 2.0`
- `pyproject.toml`、`LICENSE`（MIT）、`.github/workflows/ci.yml`
- `tests/`：52 项纯逻辑测试

**官方资产**

- `assets/omnihand_description/`：官方 URDF / xacro / MJCF / STL 快照（Apache-2.0，commit `ddd053c`）
- 同步方式与许可写在 `assets/omnihand_description/UPSTREAM.md`

**文档**

- `docs/README.md`（导航）、`docs/official.md`（官方资料）、`docs/onboarding.md`（新人入门）、`docs/demos.md`（Demo 讲解与分工）
- `docs/worklogs/`（本目录）

## 命令与结果

```bash
python3 -m pytest                  # 52 passed
python3 sim/urdf_check.py          # 16 关节，10 主动限位与 API 一致
python3 -m compileall -q core_sdk scripts sim   # OK
bash -n scripts/*.sh               # OK
```

GitHub Actions：Python 3.10 / 3.12 双矩阵，`success`。

## 真机

**未接真机，无任何动作。**

## 限制 / 风险

- 触觉数量尚未在实物上验证，首次上机用 `check_hardware.py` 确认（标准版应为 0）。
- 限速基准 2.0 rad/s 由官方"最小开合时间 0.7 s"推算，尚未实测；首周按 `speed_scale` 微调。
- `demos/`、`cad/` 仍无实现代码，等两位主力学。
- 仓库已迁到 WSL `~/omnihand-o10-bench`；Windows `E:\下载\...` 那份只作历史备份，不再开发。

## 明天第一件事

高源拉起 `can0` 跑 `check_hardware.py`；冯连鹏在 MuJoCo 里加载 `mjcf/omnihand_right.xml`。
