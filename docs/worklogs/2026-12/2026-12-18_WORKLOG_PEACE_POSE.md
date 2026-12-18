# 2026-12-18 比耶（V）手势

## 一、结论

1. **新增 `peace` 姿态**：食指+中指伸展、无名指+小指收拢、拇指压在收起的两指上，即"比耶"。
2. **先在 MuJoCo 过一遍**：右手自身 0 接触、无穿模；拇指与无名指/小指留 ≥6 mm 间隙，食指-中指、拇指-食指均不接触。
3. **搞清了机构限制**：只有食指有侧摆自由度（-0.16 rad ≈ 9°）、中指没有侧摆，所以 V 张角只有约 14°、两指尖相距约 34 mm，比人手窄；这是硬件决定的，调参改变不了。
4. **`fixed_demos.py` 扩展为三个演示**：`quick` / `pinch` / `peace`，每个演示带推荐速度与保持时间，不填 `--speed` / `--hold` 时自动用推荐值。
5. **单测覆盖**：姿态语义（哪几指伸、哪几指屈、拇指位置）+ 演示入口配置 + 全姿态限位 + MuJoCo 轨迹逐条限位，全部通过。
6. **真机首跑通过**（更正：09:29 已跑，不再只是仿真）：`can0` 就绪、24.000 V、起始温度 34 ℃，低速 `speed 0.3` 跑 2 次，两次都 `completed`，闭合峰值电流仅 28 mA / 25 mA，结束自动张开。

## 二、时间线

| 时间 | 事件 | 结果 |
| :--- | :--- | :--- |
| 09:16 | 读 `poses.py` / `fixed_demos.py` / MuJoCo 模型，确定关节映射 | 10 主动关节顺序确认 |
| 09:19 | MuJoCo 里网格搜索拇指位置，评估 5 组候选 | 选定滚/收/屈 = 0.70 / -1.50 / 0.80 |
| 09:20 | 离屏渲染核对姿态外观 | 两指伸展、三指收拢，可辨认 V |
| 09:22 | 写入 `peace` 姿态 + `fixed_demos` 三个演示 | dry-run 输出正确 |
| 09:23 | 补单测、更新 3 份文档、存入渲染图 | 单测与文档检查通过 |
| 09:31–09:33 | 三档提速试跑（0.6 / 1.0 / 1.5） | 全部平滑，峰值 ≤31 mA；默认改 1.2 |
| 09:36–09:38 | 加 VS Code 一键任务 + bringup 已就绪复用 | 一键任务实跑 3/3 通过 |
| 10:30–10:35 | 拇指啮合参数分析 + 新增 `peace_tight` | 仿真 0.92 mm 贴合、无穿模 |
| 10:42–10:50 | 新增 MuJoCo 手调工具 `tune_pose_mujoco.py` | 滑块调速姿态、可 --save |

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

### 3.3 一键任务与 bringup 复用（09:36–09:38）

- 新增 VS Code 任务 `㉚ 一键比耶（speed 1.2）`：`bringup_can.sh` → `fixed_demos.py --demo peace --yes --cycles 3 --speed 1.2 --hold 1.0`。
- 发现问题：`bringup_can.sh` 即使 `can0` 已 UP 也会走 `sudo -E` 重跑，VS Code 任务里会弹密码甚至失败。
- 修法：脚本加「阶段 0.5」——若 `${IFACE}` 已 `state UP`、带 `<FD>` 且 `bitrate/dbitrate` 与目标一致，直接打印复用并 `exit 0`，不再要 root。
- 实跑：`can0 已 UP + FD（1000000/5000000），直接复用，无需 root`（0.04 s），随后任务 3/3 次 `completed`，峰值 32/28/25 mA，全程 11.5 s。

### 3.4 拇指啮合加强（10:30–10:35）

想让拇指更"啮合"（指腹压到收起的小指/无名指上），可动的只有拇指 3 个主动关节：

| 杠杆 | 现值 | 可调范围 | 效果 |
| :--- | ---: | :--- | :--- |
| `thumb_mcp`（屈曲） | 0.80 | 0.00–**0.84** | 最直接：指腹往掌心压，已接近上限 |
| `thumb_abad`（内收） | -1.50 | **-1.64**–0.05 | 把拇指横跨到收起手指上方 |
| `thumb_roll`（旋转） | 0.70 | -0.03–1.12 | 调指腹朝向；0.7→0.9 时拇指末端轴线与无名指夹角 66°→89° |

MuJoCo 试算（`拇指-小指` 表面间隙，0 附近=贴上；负=穿模）：

| 变体 | roll / abad / mcp | 拇指-无名指 | 拇指-小指 | 右手接触 |
| :--- | :--- | ---: | ---: | ---: |
| 当前 `peace` | 0.70 / -1.50 / 0.80 | 6.29 mm | 8.61 mm | 0 |
| **新增 `peace_tight`** | **0.80 / -1.60 / 0.84** | **3.82 mm** | **0.92 mm** | 4（拇指-小指相贴） |
| 更紧 | 0.85 / -1.64 / 0.84 | 5.51 mm | 0.19 mm | 4（可能已压紧） |

- 采用 `peace_tight = [0.80, -1.60, 0.84, -0.16, 0, 0, 0.16, 1.42, 0.18, 1.42]`：贴上但留 0.9 mm 余量，避免真机一上来就顶死。
- 再紧就要 `abad -1.64`（到下限），真机风险是拇指持续出力 → 电流升高、连杆受载，建议一次只动一个关节、低速试。
- 注意：模型里"拇指-掌心"恒为 -15.7 mm，那是网格/凸包近似导致的固定偏差，不参与判断。

### 3.5 MuJoCo 手调工具（10:42–10:50）

- 需求：想在 MuJoCo 里拖滑块手动调姿态，再把结果存成 pose。`sim/load_model.py --viewer` 只能看、没滑块、也取不到角度。
- 关键发现：官方 MJCF 给每个主动关节都配了 `position` 执行器（`gain=5, bias=-5`，`ctrlrange` 就是关节限位），
  所以被动查看器的 **Control 面板滑块 = 关节角（rad）**，拖滑块即可调姿态。
- 新增 `scripts/tune_pose_mujoco.py`：`launch_passive` 打开窗口 + 自己跑 `mj_step`，
  每 1.5 s 打印右手 10 个角度；关窗口打印最终值；`--save NAME` 直接写 `config/poses.yaml`（复用 `calibrate_poses.write_override`，自动裁剪超限噪声）。
- 实跑验证：`--init peace` 打开成功，角度从 `[0.700, -1.500, 0.794, ...]` 起随仿真稳定在 peace 附近，打印正常。

## 校验

```bash
.venv/bin/python demos/demo1_grasp/fixed_demos.py --demo peace   # dry-run，输出姿态序列
.venv/bin/pytest tests/test_demos.py tests/test_safety_mujoco.py -q
```

- `peace` / `peace_tight` 姿态在官方限位内；`open → peace` 的全部插值指令逐条对照 MJCF 限位通过。
- dry-run 打印：`peace [0.7, -1.5, 0.8, -0.16, 0.0, 0.0, 0.16, 1.42, 0.18, 1.42]`。
- 真机：2/2 次 `completed`，峰值电流 28 mA / 25 mA，温度 34 ℃，无 SafetyError。

![MuJoCo 比耶姿态](../../img/pose_peace_mujoco.png)

## 真机

**有动作**（更正：09:28–09:29 实跑，原先写"未动作"作废）。

| 项 | 结果 |
| :--- | :--- |
| 链路 | `can0` UP、`<FD>`、1 Mbps / 5 Mbps、ERROR-ACTIVE；适配器 `2-1` 已 attach |
| 电源 | `Supply Voltage: 24000mV`，限流 1.50 A |
| 起始状态 | 10 关节读回全部 OK、接近全伸位（0.008–0.026 rad）；温度峰值 34 ℃ |
| 动作 | `--demo peace --yes --cycles 2 --speed 0.3 --hold 1.5` |
| 结果 | 2/2 `completed`；闭合峰值电流 28 mA / 25 mA；结束自动张开五指 |
| 观察 | 启动时 `preflight` 报 9 个关节 `commu_except=True`（S25 已知固件标志残留，不阻断）；`GetAllErrorReport` 有一次 50 ms 超时但随后正常 |

**提速试跑（同日 09:31–09:33，2 次/档）**：

| speed_scale | hold | 总耗时（含启动） | 峰值电流 | 结果 |
| ---: | ---: | ---: | ---: | :--- |
| 0.3 | 1.5 s | — | 28 / 25 mA | 2/2 completed |
| 0.6 | 1.5 s | 14.8 s | 25 / 30 mA | 2/2 completed |
| 1.0 | 1.2 s | 10.5 s | 27 / 29 mA | 2/2 completed |
| 1.5 | 1.0 s | 6.9 s | 29 / 31 mA | 2/2 completed，仍平滑 |

- 结论：这个手势在 **1.5（配置允许的试跑上限）** 下依然平滑、电流 ≤31 mA，无抖动/异响/错误。
- `peace` 演示默认速度因此从 0.4 提到 **1.2**、保持 1.0 s；想更快用 `--speed 1.5`，不要超过 1.5。

- 电流只有 20 多 mA，说明拇指与收起的两指没有顶住（与仿真 6 mm 间隙一致），姿态是"轻贴"不是"压紧"。
- 未做照片/视频记录；如需验收素材，下次上机补拍。

## 限制与风险

1. **V 张角只有约 14°**：中指没有侧摆自由度，只有食指能摆 9°，人手那种大开 V 做不到。
2. **拇指压在收起的两指上**：MuJoCo 留 6 mm 间隙，真机若因连杆间隙顶住会看到电流上升；首试建议 `--speed 0.4` 以下，异常立即断电。
3. 标准版无触觉，拇指是否真的贴住只能靠电流和肉眼判断。
4. 仿真不含柔性/摩擦细节，真机姿态可能略有偏差，可用 `calibrate_poses.py --capture peace` 录实测值覆盖。

## 下一步

1. 真机接好后：`./scripts/smoke_real.sh` → `--demo peace --yes --cycles 2 --hold 1.5`，先低速看电流与外观。
2. 手感可以后 `calibrate_poses.py --capture peace_tuned` 存标定值，再把演示改成用标定名。
3. 若要更明显的 V，需要改机构（给中指加侧摆）——不在本次范围。
