# 真机 ↔ MuJoCo 关节映射表（模板，待填）

> 负责人：**冯连鹏**；真机核对：**高源**。
> 填完放回本文件（删掉"待核对"字样），并在周五验收时演示：MuJoCo 摆一个姿态 → 真机跟到相同姿态。

## 为什么要这张表

MuJoCo 里验证过的姿态，上真机前必须保证：**关节顺序、正负方向、限位**三者一致。
任何一项反了，仿真里"轻轻一碰"到了真机就是"直接顶死"。

## 主动关节（10 个，有电机）

| 索引 | 关节名（官方） | MuJoCo joint 名 | 方向是否一致 | 下限(rad) | 上限(rad) | 真机核对 |
| :---: | :--- | :--- | :---: | ---: | ---: | :--- |
| 0 | R_thumb_roll_joint | R_thumb_roll_joint | 待核对 | -0.03 | 1.12 | 待核对 |
| 1 | R_thumb_abad_joint | R_thumb_abad_joint | 待核对 | -1.64 | 0.05 | 待核对 |
| 2 | R_thumb_mcp_joint | R_thumb_mcp_joint | 待核对 | 0.00 | 0.84 | 待核对 |
| 3 | R_index_abad_joint | R_index_abad_joint | 待核对 | -0.16 | 0.00 | 待核对 |
| 4 | R_index_pip_joint | R_index_pip_joint | 待核对 | 0.00 | 1.48 | 待核对 |
| 5 | R_middle_pip_joint | R_middle_pip_joint | 待核对 | 0.00 | 1.48 | 待核对 |
| 6 | R_ring_abad_joint | R_ring_abad_joint | 待核对 | 0.00 | 0.17 | 待核对 |
| 7 | R_ring_pip_joint | R_ring_pip_joint | 待核对 | 0.00 | 1.48 | 待核对 |
| 8 | R_pinky_abad_joint | R_pinky_abad_joint | 待核对 | 0.00 | 0.19 | 待核对 |
| 9 | R_pinky_pip_joint | R_pinky_pip_joint | 待核对 | 0.00 | 1.48 | 待核对 |

> 上表限位来自官方 Python API 文档，已写入 `core_sdk/limits.py`；
> URDF 侧的实际值可用 `python3 sim/urdf_check.py` 打印，两者允许 ≤0.02 rad 的四舍五入差。

## 被动关节（6 个，无电机）

| 关节名 | MuJoCo joint 名 | 下限(rad) | 上限(rad) | 说明 |
| :--- | :--- | ---: | ---: | :--- |
| R_thumb_pip_joint | R_thumb_pip_joint | 0.00 | 1.13 | 随动，SDK 读不到单独角度 |
| R_thumb_dip_joint | R_thumb_dip_joint | 0.00 | 1.13 | 随动 |
| R_index_dip_joint | R_index_dip_joint | 0.00 | 1.75 | 随动 |
| R_middle_dip_joint | R_middle_dip_joint | 0.00 | 1.75 | 随动 |
| R_ring_dip_joint | R_ring_dip_joint | 0.00 | 1.75 | 随动 |
| R_pinky_dip_joint | R_pinky_dip_joint | 0.00 | 1.75 | 随动 |

> 被动关节在 MuJoCo 里是自由自由度，真机上由连杆机构带动。
> 仿真时如果不加约束，姿态会和真机有偏差——这是已知限制，Demo 3 里要单独评估。

## 怎么核对方向（高源执行）

1. 真机：`open_pose` 后，只给**一个**关节发一个小角度（例如 +0.2 rad），观察手指往哪边动。
2. 仿真：在 MuJoCo 里把同一个 joint 加到同样的角度，截图对比。
3. 一致就在"方向是否一致"填 ✅，不一致填 ❌ 并记录实际符号，同时改 `core_sdk/limits.py` 或用映射表里的符号位换算。
4. 全部 10 个过一遍，填完把本文件提交。

## 完成标准

- [ ] 10 个主动关节方向全部核对（✅/❌ 有结论）
- [ ] 限位与 `core_sdk/limits.py` 一致（或用 `urdf_check.py` 的输出说明差异）
- [ ] 用同一组关节角，MuJoCo 截图与真机照片并排存档（放 `docs/worklogs/` 对应日志里）
