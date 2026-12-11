# 2026-12-11 WORKLOG DAY1：仓库落地到 Demo 1 底座

## 结论

一天内把仓库从"空骨架"做成了"可上机、可仿真、可协作"的底子：安全封装补齐限位/限速、
官方模型入库、文档与分工落地、分支保护启用、ruff 与 CI 接入、Demo 1 抓取与扫描工具就绪。
**全程未接真机，无任何动作。**

## 时间线

| 时间 | 事项 | 产出 / commit |
| :--- | :--- | :--- |
| 18:54–18:57 | 仓库体检、首次提交与推送 | `d544de8`、`f812c9a` |
| 18:57–19:07 | 安全层补齐（P0/P1）：限位、限速、自检、测试、CI | `62e0f9e`、`9ebe078` |
| 19:07–19:18 | 机型核实、历史清理、迁 WSL、官方模型入库、文档体系 | `a803e09` |
| 19:18–19:27 | Demo 1/2 骨架、MuJoCo 加载器、上机清单、Obsidian 同步 | `1ca482f` |
| 19:27–19:33 | 范围收紧到 Demo 1、环境体检、数据分析、CI 检查 | `3d11c02` |
| 19:33–19:41 | 分支保护启用并验证、ruff 接入 | `598fb5c` |
| 19:41–19:46 | 开源复用机制、Demo 1 深度扫描 | `d187e10` |
| 19:47–19:52 | 日志合并规范、官方仓库与 Demo 开源实现排查 | `afa7c82` |
| 19:52–20:15 | MuJoCo 本机适配（AMD RX550）、查看器实时化 | `bf47131`、`52b9e3e` |

## 1. 18:54–18:57 仓库体检与首次推送

- 检查 18 个文件的骨架，发现三个问题：`hand_type` 拼错会静默回退为左手、CAN-FD 缺采样点、
  脚本没有可执行位（新克隆 `./scripts/setup_env.sh` 会 permission denied）。
- 修掉后初始化仓库、推送 GitHub，32 个文件入库。

## 2. 18:57–19:07 安全层补齐

- `core_sdk/limits.py`：官方左右手各 10 关节限位表 + 速度列存档，越界裁剪并告警。
- `core_sdk/safety_guard.py`：闭环限速 `move_to()`、`open_pose()`、超时保护、`SafetyError/Warning`。
- `scripts/check_hardware.py`（只读自检）、`scripts/open_pose.py`（替代 `return_zero`）。
- `pyproject.toml`、MIT LICENSE、`tests/`、GitHub Actions。
- **限速口径修正两次**：官方 API 表写 0.164/0.308 rad/s，与产品页"最小开合 0.7 s"矛盾；
  先按 3.0 推算，再按更保守的 0.7 s 修正为 **2.0 rad/s**，并保留 `speed_scale` 供实测微调。

## 3. 19:07–19:18 机型、历史与资产

- 核实触觉：官方同型号分"标准版 / w-Tactile"，本机为标准右手；`check_hardware.py` 会打印触觉数量（应为 0）。
- 文档姓名清理并**重写 Git 历史**，公开仓库历史里不再出现个人姓名。
- 仓库从 E 盘迁到 WSL `~/omnihand-o10-bench`（E 盘那份作废）。
- 官方 `agilink_omnihand_description` 整包入库：URDF / xacro / MJCF / STL（Apache-2.0，commit `ddd053c`）。
- 文档收窄为 5 个：导航、官方资料、新人入门、Demo 分工、工作日志。

## 4. 19:18–19:27 Demo 骨架与仿真

- `demos/demo1_grasp/`：姿态库（导入即校验限位）、抓取脚本（默认 dry-run）。
- `demos/demo2_vision_grasp/`：检测、选姿、映射、标定、抓取（后因范围调整暂停）。
- `sim/load_model.py`（MuJoCo 加载/静态检查）、`sim/JOINT_MAPPING.md`（映射表模板）。
- `docs/readiness.md` 上机就绪清单；`scripts/sync_obsidian.sh` 同步日志到 Obsidian。

## 5. 19:27–19:33 范围收紧与工具

- 按决定：**只推进 Demo 1**，Demo 2/3 暂停，排期改为"只定大概"，12.14–12.15 只做环境。
- 新增 `scripts/self_check.sh`（环境体检）、`demos/demo1_grasp/analyze_results.py`（成功率表 + 图）。
- CI 增加 Markdown 链接检查、模型静态检查、Demo 1 dry-run。

## 6. 19:33–19:41 分支保护与 ruff

- `protect-main` 规则集启用（限制删除/阻碍力推/必须 PR/审批数 0/对话解决）。
- 实测拒绝：`GH013: Changes must be made through a pull request`。
- 接入 ruff：50 个问题清零（39 自动 + 11 手动补 `zip(strict=)`），CI 增加 `ruff check`。
  期间验证分支保护时误用 `reset --hard` 清掉未提交改动，已重做。

## 7. 19:41–19:46 复用机制与 Demo 1 扫描

- `docs/open_source.md`：24 个官方 SDK demo 索引 + 6 个参考仓库 + 复用规则。
- `scripts/fetch_references.sh`：按需拉参考仓库到 `references/`（不入库）。
- `AGENTS.md`：项目约定（只做 Demo 1、复用优先、安全红线、提交检查）。
- `demos/demo1_grasp/sweep_grasp.py`：预抓握→目标姿态按深度扫描，逐次记录成功率。

## 真机

未接真机，无任何动作。

## 验证

```bash
ruff check .                 # 通过
python3 -m pytest            # 78 passed
python3 scripts/check_md_links.py   # 通过
python3 sim/urdf_check.py    # 左右手限位一致
./scripts/self_check.sh      # 本机 1 项待修（无 .venv），7 个提醒
```

## 限制 / 风险

- 本机还没有 `.venv`、`omnihand` 包、`can0`、CAN 适配器；环境在 12.14–12.15 装。
- 限速 2.0 rad/s 是推算值，姿态库与扫描流程都没上过真机。
- Demo 2/3 暂停，代码保留但不维护。
- `main` 受保护，本批改动在 `dev/lead` 分支等 PR 合并。

## 8. 19:47–19:52 官方仓库全景与 Demo 开源实现

- **日志规范修正**：一天一篇、按时间分节；5 篇合并为本文，Obsidian 同步清理。
- **官方仓库排查**（AgiBotTech 组织，2026-12-11）：除已在用的 SDK / description 外，梳理出
  toolbox（HMI/数据采集/固件）、firmware、Pro/Lite 的 description+firmware、omniglove（数据手套/遥操作）、
  genie_sim（官方仿真）、IsaacCapture（遥操作数据）、AgentSDK 示例；人形机器人相关标记为无关。
- **Demo 开源实现排查**：
  - Demo 1：BODex / DexGraspBench / DexLearn / ADG-Net / Lightning Grasp（后两者与 BODex 许可需确认，Lightning 为 CC BY-NC）
  - Demo 2：apriltag_ros（BSD-2）、easy_handeye2（LGPL-3.0）、VISP
  - Demo 3：IsaacGymEnvs（ShadowHand）、ManiSkill（Apache-2.0）、robosuite（MIT）、dex-retargeting（MIT）、LEAP（CC BY-NC）
- `scripts/fetch_references.sh` 改为分组拉取（base / grasp / vision / sim / all），仍不入库。

## 9. 19:52–20:15 MuJoCo 本机适配

- 本机 i7-13700KF / 16 GB / **AMD RX 550 4 GB**，无 CUDA。
- 实测：`mujoco 4.1.0` 可装；`scene.xml` 可加载（nq=32）；WSLg 下窗口可开；EGL 离屏渲染成功。
- 发现官方 `omnihand_right.xml` 的 `<include file="omnihand_asset.xml"/>` 被注释，单独加载报
  `unknown default class name` → 加载器默认改用 `scene.xml`，报错时给出提示。
- "帧率低"实为**仿真推进慢**：旧循环每帧只走 2 ms（0.43x 实时），渲染本身 214 FPS。
  已改为按墙钟时间推进（实测 1.00x），并加 `--speed`（2 倍速 / 0 逐帧）。
- Isaac Sim 要求 16 GB 显存、32 GB 内存、RTX 40/50 级别显卡，本机与 5060 笔记本均不建议；
  Demo 3 仍用 MuJoCo。

## 下一步（12.14 环境日）

两位师兄按 `docs/onboarding.md` 装环境、跑 `self_check.sh`；负责人合并 PR 并给规则集加状态检查。
