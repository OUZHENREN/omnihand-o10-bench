# 2026-12-18 比耶（V）手势

## 一、结论

1. **新增 `peace` 姿态**：食指+中指伸展、无名指+小指收拢、拇指压在收起的两指上，即"比耶"。
2. **先在 MuJoCo 过一遍**：右手自身 0 接触、无穿模；拇指与无名指/小指留 ≥6 mm 间隙，食指-中指、拇指-食指均不接触。
3. **搞清了机构限制**：只有食指有侧摆自由度（-0.16 rad ≈ 9°）、中指没有侧摆，所以 V 张角只有约 14°、两指尖相距约 34 mm，比人手窄；这是硬件决定的，调参改变不了。
4. **`fixed_demos.py` 扩展为三个演示**：`quick` / `pinch` / `peace`，每个演示带推荐速度与保持时间，不填 `--speed` / `--hold` 时自动用推荐值。
5. **单测覆盖**：姿态语义（哪几指伸、哪几指屈、拇指位置）+ 演示入口配置 + 全姿态限位 + MuJoCo 轨迹逐条限位，全部通过。
6. **真机还没跑**：本轮只做仿真与脚本，真机需要按 24 V / 1.50 A、底座固定、周围无人再低俗试。

## 二、时间线

| 时间 | 事件 | 结果 |
| :--- | :--- | :--- |
| 09:16 | 读 `poses.py` / `fixed_demos.py` / MuJoCo 模型，确定关节映射 | 10 主动关节顺序确认 |
| 09:19 | MuJoCo 里网格搜索拇指位置，评估 5 组候选 | 选定滚/收/屈 = 0.70 / -1.50 / 0.80 |
| 09:20 | 离屏渲染核对姿态外观 | 两指伸展、三指收拢，可辨认 V |
| 09:22 | 写入 `peace` 姿态 + `fixed_demos` 三个演示 | dry-run 输出正确 |
| 09:23 | 补单测、更新 3 份文档、存入渲染图 | 单测与文档检查通过 |

## 三、分节详情

### 3.1 姿态参数怎么定的（09:16–09:20）

右手 10 主动关节顺序：`thumb_roll, thumb_abad, thumb_mcp, index_abad, index_pip, middle_pip, ring_abad, ring_pip, pinky_abad, pinky_pip`。

| 关节 | 取值 | 理由 |
| :--- | ---: | :--- |
| thumb_roll | 0.70 | 拇指转向掌心 |
| thumb_abad | -1.50 | 内收，跨到无名指/小指上方（限位 -1.64） |
| thumb_mcp | 0.80 | 屈曲压住收起的两指（限位 0.84） |
| index_abad | -0.16 | 取满侧摆，把 V 拉到最大（限位 -0.16） |
| index_pip / middle_pip | 0.0 / 0.0 | 食指、中指伸直 |
| ring_abad / pinky_abad | 0.16 / 0.18 | 与握拳一致的小幅内收 |
| ring_pip / pinky_pip | 1.42 / 1.42 | 与已上机验证过的 `fist` 同值，收进掌心 |

候选对比（MuJoCo 测距，mm；正值=有间隙）：

| 候选 | 拇指-无名指 | 拇指-小指 | 拇指-食指 | 右手接触 |
| :--- | ---: | ---: | ---: | ---: |
| mcp 0.84 / abad -1.60 | 2.02 | 2.84 | 8.50 | 0 |
| **mcp 0.80 / abad -1.50（采用）** | **6.29** | **8.61** | **8.50** | **0** |
| mcp 0.78 / abad -1.45 | 8.43 | 11.65 | 8.50 | 0 |

选中间那组：视觉上拇指贴着收起的两指，但留 6 mm 余量，真机不会一上来就顶住。

### 3.2 代码与文档改动（09:22–09:23）

| 文件 | 改动 |
| :--- | :--- |
| `demos/demo1_grasp/poses.py` | 新增 `peace` 姿态，注释写明机构限制与 MuJoCo 核对结果 |
| `demos/demo1_grasp/fixed_demos.py` | `DEMOS` 改为含 pose/desc/speed/hold；`--speed`/`--hold` 不填用推荐值；新增 `peace` |
| `tests/test_demos.py` | 新增 `test_peace_pose_semantics`、`test_fixed_demos_has_peace_entry` |
| `docs/demos.md`、`docs/kickoff.md`、`demos/demo1_grasp/README.md` | 补第 ③ 个演示命令与姿态说明 |
| `docs/img/pose_peace_mujoco*.png` | MuJoCo 渲染图，便于对照 |

## 校验

```bash
.venv/bin/python demos/demo1_grasp/fixed_demos.py --demo peace   # dry-run，输出姿态序列
.venv/bin/pytest tests/test_demos.py tests/test_safety_mujoco.py -q
```

- `peace` 姿态在官方限位内；`open → peace` 的全部插值指令逐条对照 MJCF 限位通过。
- dry-run 打印：`peace [0.7, -1.5, 0.8, -0.16, 0.0, 0.0, 0.16, 1.42, 0.18, 1.42]`。

![MuJoCo 比耶姿态](../../img/pose_peace_mujoco.png)

## 真机

**未动作**。本轮只做仿真与脚本；`can0` 当前不存在，适配器 `2-1` 为 `Shared` 未 attach。

## 限制与风险

1. **V 张角只有约 14°**：中指没有侧摆自由度，只有食指能摆 9°，人手那种大开 V 做不到。
2. **拇指压在收起的两指上**：MuJoCo 留 6 mm 间隙，真机若因连杆间隙顶住会看到电流上升；首试建议 `--speed 0.4` 以下，异常立即断电。
3. 标准版无触觉，拇指是否真的贴住只能靠电流和肉眼判断。
4. 仿真不含柔性/摩擦细节，真机姿态可能略有偏差，可用 `calibrate_poses.py --capture peace` 录实测值覆盖。

## 下一步

1. 真机接好后：`./scripts/smoke_real.sh` → `--demo peace --yes --cycles 2 --hold 1.5`，先低速看电流与外观。
2. 手感可以后 `calibrate_poses.py --capture peace_tuned` 存标定值，再把演示改成用标定名。
3. 若要更明显的 V，需要改机构（给中指加侧摆）——不在本次范围。
