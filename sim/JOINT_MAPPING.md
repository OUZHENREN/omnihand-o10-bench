# 真机 ↔ MuJoCo 关节映射表（2026-12-16 真机微动实测已核对）

> 维护：**冯连鹏**（MuJoCo 侧）/ **高源**（真机侧）。
> 2026-12-16 已在 CAN-FD 链路（`speed_scale=0.35`）对 10 个主动关节逐一施加安全小幅位移并对照 `assets/omnihand_description/mjcf/scene.xml` 完成符号与限位核对；冯连鹏在 W1 只需补齐 MuJoCo 可视化与真机照片并排存档即可。

## 为什么要这张表

MuJoCo 里验证过的姿态，上真机前必须保证：**关节顺序、正负方向、限位**三者一致。
任何一项反了，仿真里"轻轻一碰"到了真机就是"直接顶死"。

## 主动关节（10 个，有电机）

| 索引 | 关节名（官方） | MuJoCo joint 名 | 方向与限位一致 | API 下限~上限 (rad) | MJCF 限位 (rad) | 真机实测（命令 → 读回，2026-12-16） |
| :---: | :--- | :--- | :---: | :---: | :---: | :--- |
| 0 | `R_thumb_roll_joint` | `R_thumb_roll_joint` | ✅ | `-0.03 ~ +1.12` | `-0.030 ~ +1.121` | `+0.250 → +0.2348`（err 0.015，11 mA） |
| 1 | `R_thumb_abad_joint` | `R_thumb_abad_joint` | ✅ | `-1.64 ~ +0.05` | `-1.642 ~ +0.045` | `-0.250 → -0.2186`（err 0.031，88 mA） |
| 2 | `R_thumb_mcp_joint` | `R_thumb_mcp_joint` | ✅ | `+0.00 ~ +0.84` | `+0.000 ~ +0.841` | `+0.200 → +0.1944`（err 0.006，70 mA） |
| 3 | `R_index_abad_joint` | `R_index_abad_joint` | ✅ | `-0.16 ~ +0.00` | `-0.164 ~ +0.000` | `-0.100 → -0.0938`（err 0.006，14 mA） |
| 4 | `R_index_pip_joint` | `R_index_pip_joint` | ✅ | `+0.00 ~ +1.48` | `+0.000 ~ +1.484` | `+0.250 → +0.2292`（err 0.021，98 mA） |
| 5 | `R_middle_pip_joint` | `R_middle_pip_joint` | ✅ | `+0.00 ~ +1.48` | `+0.000 ~ +1.484` | `+0.250 → +0.2303`（err 0.020，90 mA） |
| 6 | `R_ring_abad_joint` | `R_ring_abad_joint` | ✅ | `+0.00 ~ +0.17` | `+0.000 ~ +0.169` | `+0.100 → +0.0563`（err 0.044，13 mA，侧摆死区略大） |
| 7 | `R_ring_pip_joint` | `R_ring_pip_joint` | ✅ | `+0.00 ~ +1.48` | `+0.000 ~ +1.484` | `+0.250 → +0.2292`（err 0.021，83 mA） |
| 8 | `R_pinky_abad_joint` | `R_pinky_abad_joint` | ✅ | `+0.00 ~ +0.19` | `+0.000 ~ +0.185` | `+0.100 → +0.0968`（err 0.003，12 mA） |
| 9 | `R_pinky_pip_joint` | `R_pinky_pip_joint` | ✅ | `+0.00 ~ +1.48` | `+0.000 ~ +1.484` | `+0.250 → +0.2292`（err 0.021，93 mA） |

> 上表限位来自官方 Python API 文档（`core_sdk/limits.py`）与 `assets/omnihand_description/mjcf/scene.xml` 实测读出；
> URDF 侧的一致性可随时用 `python3 sim/urdf_check.py` 验证（容差 ≤0.02 rad）。10 关节单动最大非目标关节串扰 ≤0.018 rad。

## 被动关节（6 个，无电机）

| 关节名 | MuJoCo joint 名 | 下限(rad) | 上限(rad) | 说明 |
| :--- | :--- | ---: | ---: | :--- |
| R_thumb_pip_joint | R_thumb_pip_joint | 0.00 | 1.13 | 随动，SDK 读不到单独角度 |
| R_thumb_dip_joint | R_thumb_dip_joint | 0.00 | 1.13 | 随动 |
| R_index_dip_joint | R_index_dip_joint | 0.00 | 1.75 | 随动 |
| R_middle_dip_joint | R_middle_dip_joint | 0.00 | 1.75 | 随动 |
| R_ring_dip_joint | R_ring_dip_joint | 0.00 | 1.75 | 随动 |
| R_pinky_dip_joint | R_pinky_dip_joint | 0.00 | 1.75 | 随动 |

> 被动关节在 MJCF `<equality>` 中由多项式耦合驱动（参见 `sim/tune_pinch.py` 顶部公式），真机上由连杆机构带动；Demo 3 需注意接触时的耦合偏差。

## 复核标准

- [x] 10 个主动关节方向与真机读回响应全部核对（10/10 一致，2026-12-16）
- [x] API 限位表与 URDF/MJCF 限位一致（`sim/urdf_check.py` 通过）
- [ ] 用同一组姿态角，补存 MuJoCo 渲染截图与真机照片并排对照（冯连鹏 W1 补齐）
