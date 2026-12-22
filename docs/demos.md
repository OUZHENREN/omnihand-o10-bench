# Demo 讲解、分工与节奏

> 更新：**2026-12-16**。分工口径：**Demo 1 与 Demo 2 归高源主责**（先通 Demo 1 再顺接 Demo 2），**Demo 3 归冯连鹏主责**（仿真为主），Demo 4 顺延年后；W1–W4 作为宽松参考节奏，按实际进度每周五对齐。

## 0.1 固定演示动作（可重复播放，交给师弟直接用）

一次性执行 `sudo ./scripts/setup_permissions.sh` 并激活 `source .venv/bin/activate` 后，以下命令均无需 `sudo`：

| 演示 | 命令 | 说明 |
| :--- | :--- | :--- |
| 张五指 | `python3 scripts/open_pose.py --yes` | 复位动作，演示开始/结束用 |
| **① 快速闭合/张开** | `python3 demos/demo1_grasp/fixed_demos.py --demo quick --yes --cycles 5 --speed 1.0` | 握拳 ↔ 张开，展示响应速度 |
| **② 食指+拇指捏合** | `python3 demos/demo1_grasp/fixed_demos.py --demo pinch --yes --cycles 3 --speed 0.5` | 食指与拇指捏合，**其余三指保持张开**（🤌） |
| **③ 比耶（V）** | `python3 demos/demo1_grasp/fixed_demos.py --demo peace --yes --cycles 2` | 食指+中指伸展、无名指+小指收拢、拇指压住；受机构限制 V 张角约 14° |
| **④ 连招：比耶→握拳→比中指** | `python3 demos/demo1_grasp/fixed_demos.py --demo flow --yes --cycles 1` | 段间不张开，speed 1.2（同比耶），每段停 1.0 s；结尾统一回全伸位 |
| 多形态抓取 | `python3 demos/demo1_grasp/grasp_demo.py --object 海绵块 --yes --squeeze-current 350` | Demo 1 主流程（限力挤压） |

演示前先跑：`./scripts/pre_demo_check.sh`（只读预检）。必读：[safety_audit.md](safety_audit.md)。

## 0. 当前状态

| Demo | 主责 | 状态 | 说明 |
| :--- | :--- | :--- | :--- |
| Demo 1 多形态物体抓取与抗扰动 | 高源 | **进行中** | 真机链路与脚本已跑通，开始标定与 4 类物体测试 |
| Demo 2 视觉 / AprilTag 引导 | 高源 | **Demo 1 后顺接** | 相机标定板与骨架代码已就绪，参考节奏 W3 上机 |
| Demo 3 手内转棱柱 | 冯连鹏 | **仿真进行中** | 仿真转 ≥90° 即达标，真机位置级演示为加分项 |
| Demo 4 拧螺母 | — | 年后顺延 | 不占寒假工期 |

## 1. 分工

| 成员 | 真机时段 | 主责 | 设备 |
| :--- | :--- | :--- | :--- |
| 负责人 | 联合验收 | 统筹排期、安全红线、代码评审、`main` 合并、工具链/CI/文档、难题支持 | — |
| 高源 | 上午 `09:00–13:00` | 硬件链路、桌面底座 CAD/打印、**Demo 1 抓取与抗扰动**、**Demo 2 视觉抓取** | RTX 3060 Laptop（6 GB） |
| 冯连鹏 | 下午 `14:00–18:00` | MuJoCo 基线、关节映射表、**Demo 3 手内转棱柱**（仿真为主） | RTX 5060 Laptop（8 GB） |

## 2. Demo 1（P0）：多形态 / 多刚度物体抓取与抗扰动

**一句话**：证明这只手能"该硬就硬、该软就软"地抓住不同东西，且拉得住。

### 2.1 测什么

| 物体 | 难点 | 判定 |
| :--- | :--- | :--- |
| 海绵块 | 太软，容易被捏扁 | 抓起来后回弹正常、无明显压痕 |
| 一次性纸杯 | 空心薄壁，力大就塌 | 杯身不塌陷、能提起 |
| 半瓶矿泉水 | 重、表面滑 | 不打滑、不掉 |
| 不同直径积木 | 尺寸跨度大 | 各尺寸都能稳定捏住 |

### 2.2 拆解（每步都能验收）

1. **道具与工位**：底座固定、物体摆放标记、推拉力计就位。
2. **姿态库**：`demos/demo1_grasp/poses.py` 已给起始值，用 `scripts/calibrate_poses.py` 在真机上标定并写入 `config/poses.yaml`。
3. **限力挤压与接触检测**：因官方 `mix_control_by_pt` 混控在本机固件上不驱动电机（见 [decisions.md](decisions.md) D3），本仓库统一采用「位置流送 + 电流/位置误差监控 + 到限回退 + 力收敛」实现限力（`squeeze_to_current` / `close_until_contact`），详见 [grasp_control.md](grasp_control.md)。
4. **电流标定**：用 `scripts/calibrate_grasp.py` 标定每类物体"不压扁又不滑脱"的电流窗口。
5. **抗扰动**：50 N 推拉力计 PEAK 模式缓慢拉拔，记录峰值。
6. **记录与汇总**：每次抓取加 `--record` 写 CSV；`analyze_results.py --plot` 一键出成功率和柱状图。

### 2.3 交付物

- `config/poses.yaml` / `demos/demo1_grasp/poses.py` 调好的参数 + `demos/demo1_grasp/results/` CSV
- `python3 demos/demo1_grasp/analyze_results.py --plot` 的结果
- 一段 1 分钟演示视频（放群文件，不入库）

### 2.4 验收

- 4 类物体，每类连续 10 次，成功率 **≥ 90 %**，无捏扁/滑脱；
- 每类给出"成功率最高的参数组合"并写清理由；
- 断电重上电后参数仍有效。

### 2.5 风险

- 纸杯/海绵的"刚好不塌"临界力很窄，需要多轮二分；建议先做积木和矿泉水把链路跑顺。
- 首次换新物体时用 `--speed-scale 0.4` 起步，确认无顶手/异响再加速。

## 3. Demo 2 与 Demo 3 说明

### Demo 2（视觉 / AprilTag 引导抓取，高源主责）

代码与标定板已就绪：`demos/demo2_vision_grasp/`（检测、选姿、相机标定、串联抓取）及 `print/` 棋盘格 PDF。
Demo 1 稳定、相机就位后顺接推进：先标定内参 → 跑通 `detect_tags.py` → 串联 `vision_grasp.py` 真机验证（目标：3 类物体/4 tag 抓取 ≥8/10、姿态切换 ≥95%）。

### Demo 3（手内转棱柱，冯连鹏主责）

官方 MJCF 模型与加载/冒烟脚本已就绪（`sim/load_model.py`、`sim/train_smoke.py`）。
先核对 `sim/JOINT_MAPPING.md`，再在 `sim/demo3/` 搭建场景，用脚本步态或 PPO 跑通手内连续旋转。
**验收标准**：仿真稳定转 **≥90°** 即达标；真机位置级演示 1 次为加分项。

### Demo 4（拧螺母）

顺延至春节后推进，寒假不占用工期与预算。

## 4. 两人之间的接口

1. **关节映射表**：`sim/JOINT_MAPPING.md`——确保 MuJoCo 关节名、正负方向、限位与真机完全一致。
2. **Demo 1 姿态**：高源调好真机姿态 → 冯连鹏可在 MuJoCo 里复现核对无穿模、不超限。
3. **安全参数**：`core_sdk/` 与 `config/o10_config.yaml` 的限速/限幅/电流红线由负责人统一把关，任何人不得私自改大。

## 5. 负责人每周固定动作

- 周一 10 分钟站会：确认本周交付物与卡点。
- 周三看一次 `git log` 和工作日志，及时纠偏。
- 周五验收与里程碑合并：核对本周产出，决定是否合入 `main`。
- 守住三条：**限位不越界、限速不放大、1.50 A 不松口**。

---

## 6. 参考节奏（2026-12-17 → 2027-01-11，宽松排期）

> 时间节点仅作参考，不卡死严格并行，每周五按实测进度动态调整；**1.1 不排任务**。

**真机时段固定**：高源 09:00–13:00；冯连鹏 14:00–18:00（其余时间做仿真，不需要真机）。

| 周（参考） | 高源（真机 + 视觉） | 冯连鹏（仿真 + 真机验证） | 负责人 |
| :--- | :--- | :--- | :--- |
| W1 12.17–12.21 | 新机环境复跑 + 复现固定演示；底座 CAD 出图打印 | WSL 仿真环境（cu128）+ 关节映射核对 + Demo 3 场景搭建 | 仓库与安全护栏、评审支持 |
| W2 12.22–12.28 | Demo 1 姿态/电流标定 + 4 类物体各 10 次（≥90%） | Demo 3 仿真：脚本步态/RL 转 ≥30° | Demo 1 数据复核与难点排查 |
| W3 12.29–01.04 | Demo 1 抗扰动测试；顺接 Demo 2 相机标定与真机抓取 | Demo 3 仿真 ≥90° + sim2real 参数导出 | 里程碑合并 `main`、演示联调 |
| W4 01.05–01.11 | 配合 Demo 3 真机位置级验证；全流程彩排 | 真机验证 + 仿真章节整理 | 终验合 `main`、报告与视频 |

**新同学先看**：[kickoff.md](kickoff.md) → [handover.md](handover.md) → [faq.md](faq.md)。
