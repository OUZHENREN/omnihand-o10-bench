# 项目总览（自动生成，不要手改）

> 本页由 `docs/manifest.yaml` 生成：`python3 scripts/doc_index.py --write`
> CI 会校验：漏登记 / 文件不存在 / 台账过期 → 直接失败。
> **新人先看 [开工手册](kickoff.md)。**

## 1. 现在到哪一步


| 阶段 | 内容 | 状态 | 说明 |
| :--- | :--- | :--- | :--- |
| P0 | 环境与链路 | ✅ | CAN-FD 1M/5M、限力挤压、免密、渲染 |
| P1 | Demo 1 抓取 | 🚧 | 4 类物体 ≥90%，高源主责 |
| P2 | Demo 2 视觉 | ⬜ | Demo 1 稳定后接上，相机标定 + AprilTag，高源主责 |
| P3 | Demo 3 手内转 | 🚧 | 仿真 ≥90° 达标、真机加分，冯连鹏主责 |
| P4 | 交付 | ⬜ | 视频 + 报告 + 彩排（参考节点 1.11 前） |

## 2. 谁负责什么

| 人 | 时间 | 主责 | 待办 |
| :--- | :--- | :--- | :--- |
| 负责人 | 统筹 | 架构 / 安全红线 / CI / 文档 / 评审 / 难题支持 | [todos/lead.md](todos/lead.md) |
| 高源 | 09:00–13:00 真机 | Demo 1 真机 / 标定 / 底座 CAD / Demo 2 视觉抓取 | [todos/gaoyuan.md](todos/gaoyuan.md) |
| 冯连鹏 | 14:00–18:00 真机，其余仿真 | MuJoCo / 关节映射 / Demo 3 手内转棱柱 | [todos/fenglianpeng.md](todos/fenglianpeng.md) |

## 3. 文档台账（谁写、谁看、什么时候看）

| 文档 | 负责人 | 谁该看 | 什么时候看 | 备注 |
| :--- | :--- | :--- | :--- | :--- |
| [决策台账（ADR）](decisions.md) | 负责人 | 所有人 | 有争议/改方案时 | D1-D8 结论与依据 |
| [旧文档入口（保留兼容）](README.md) | 负责人 | 所有人 | 老链接 | 已改为指向 index.md |
| [开工手册](kickoff.md) | 负责人 | 高源、冯连鹏 | 第一天 | 3 步装好 + 第一周任务 |
| [交接单](handover.md) | 负责人 | 所有人 | 换机器/新人 | clone→bootstrap→自检 |
| [新人入门（装 WSL/VS Code/DSH）](onboarding.md) | 负责人 | 所有人 | 从零开始 | 已装好可跳过 |
| [Git 分支与协作](GIT_WORKFLOW.md) | 负责人 | 所有人 | 第一次提交前 | 个人 dev/* + main 保护与里程碑合并 |
| [首次上电与接线](first_power_on.md) | 高源 | 高源、冯连鹏 | 第一次上真机 | 接线/限流/自检/附录 |
| [上机安全清单（单页）](safety_checklist.md) | 负责人 | 所有人 | 每场演示前 | 22 项勾选 + 签字栏，可打印 |
| [安全审计（25 项风险）](safety_audit.md) | 负责人 | 所有人 | 每次演示前 | 必读 + 检查清单 |
| [抓取力控与标定](grasp_control.md) | 高源 | 高源 | 调抓取参数 | 接触判据/电流标定/1.5A 表 |
| [Demo 说明与分工排期](demos.md) | 负责人 | 所有人 | 规划与验收 | W1–W4 排期 |
| [Demo 1 上机执行清单](demo1_execution_checklist.md) | 高源 | 高源 | 每次上机前 | 4 类物体参数/记录/判定 |
| [上机就绪清单](readiness.md) | 负责人 | 所有人 | 开工前 | 现状已更新 |
| [常见坑（13 条）](faq.md) | 负责人 | 所有人 | 出问题先查 | 报错对照表 |
| [仿真环境（WSL）](sim_setup_wsl.md) | 冯连鹏 | 冯连鹏 | 装仿真环境 | MUJOCO_GL/CUDA/SB3 |
| [技术栈与实时性](tech_stack.md) | 负责人 | 所有人 | 讨论是否上 C++ | 结论：继续 Python |
| [开源复用清单](open_source.md) | 负责人 | 所有人 | 写新功能前查 | 许可证与可借点 |
| [官方资料与型号](official.md) | 负责人 | 所有人 | 查手册 | SDK/URDF/官网页 |
| [安装官方 SDK](sdk_install.md) | 负责人 | 所有人 | 换机器 | 一般 bootstrap 已代劳 |
| [待办·负责人](todos/lead.md) | 负责人 | 负责人 | 每天 |  |
| [待办·高源](todos/gaoyuan.md) | 高源 | 高源 | 每天 |  |
| [待办·冯连鹏](todos/fenglianpeng.md) | 冯连鹏 | 冯连鹏 | 每天 |  |

## 4. 脚本台账（按用途）

**环境**

| 脚本 | 作用 | 负责人 |
| :--- | :--- | :--- |
| `scripts/bootstrap.sh` | 新机器一条命令装齐 | 负责人 |
| `scripts/setup_workstation.sh` | 按角色装依赖 | 负责人 |
| `scripts/setup_permissions.sh` | 一次性免密（setcap/udev） | 负责人 |
| `scripts/fetch_sdk.sh` | 下载安装官方 SDK | 负责人 |
| `scripts/setup_env.sh` | 旧版一键环境（兼容保留） | 负责人 |
| `scripts/export_env.sh` | 导出 requirements-lock | 负责人 |
| `scripts/self_check.sh` | 环境体检 | 负责人 |
| `scripts/check_md_links.py` | 文档相对链接检查 | 负责人 |
| `scripts/worklog_check.py` | 工作日志结构校验 | 负责人 |
| `scripts/doc_index.py` | 生成本总览 + 台账校验 | 负责人 |

**真机**

| 脚本 | 作用 | 负责人 |
| :--- | :--- | :--- |
| `scripts/bringup_can.sh` | 拉起 can0（1M/5M） | 高源 |
| `scripts/can_diag.sh` | CAN 链路体检 | 高源 |
| `scripts/can_probe.sh` | 波特率探测（只读） | 高源 |
| `scripts/check_hardware.py` | 只读自检（关节/电压/触觉） | 高源 |
| `scripts/open_pose.py` | 张开五指（复位） | 高源 |
| `scripts/pre_demo_check.sh` | 演示前只读预检 | 高源 |
| `scripts/smoke_real.sh` | 真机冒烟 | 高源 |
| `scripts/smoke_test_socketcan.py` | SocketCAN 冒烟 | 负责人 |

**标定**

| 脚本 | 作用 | 负责人 |
| :--- | :--- | :--- |
| `scripts/calibrate_poses.py` | 姿态标定 → poses.yaml | 高源 |
| `scripts/calibrate_grasp.py` | 夹持电流标定 → CSV | 高源 |

**工具**

| 脚本 | 作用 | 负责人 |
| :--- | :--- | :--- |
| `scripts/sync_obsidian.sh` | 同步日志到 Obsidian | 负责人 |
| `scripts/fetch_references.sh` | 拉取参考开源仓库 | 负责人 |
| `scripts/install_git_hooks.sh` | 装 pre-push 钩子 | 负责人 |
| `scripts/release.sh` | 打 tag + 生成 Release 说明 | 负责人 |
| `scripts/export_hand_stl.py` | 导出整手合并 STL | 负责人 |
| `scripts/tune_pose_mujoco.py` | MuJoCo 手动调姿态（滑块）→ pose | 高源 |
| `scripts/export_hand_web.py` | 导出网页手势台模型 hand.json | 高源 |
| `print/make_chessboard.py` | 生成棋盘格 PDF | 负责人 |
| `print/make_safety_checklist.py` | 生成安全清单 PDF | 负责人 |
| `scripts/gh_release_upload.sh` | 上传 Release 附件 | 负责人 |
| `scripts/export_hand_stl.py` | 导出整手合并 STL | 负责人 |
| `print/make_chessboard.py` | 生成棋盘格标定板 PDF | 负责人 |

**Demo1**

| 脚本 | 作用 | 负责人 |
| :--- | :--- | :--- |
| `demos/demo1_grasp/grasp_demo.py` | 抓取主流程 | 高源 |
| `demos/demo1_grasp/fixed_demos.py` | 两个固定演示 | 高源 |
| `demos/demo1_grasp/sweep_grasp.py` | 参数扫描 | 高源 |
| `demos/demo1_grasp/analyze_results.py` | 结果分析出图 | 高源 |
| `demos/demo1_grasp/poses.py` | 姿态库 | 高源 |

**Demo2**

| 脚本 | 作用 | 负责人 |
| :--- | :--- | :--- |
| `demos/demo2_vision_grasp/calibrate_camera.py` | 相机标定 | 高源 |
| `demos/demo2_vision_grasp/detect_tags.py` | AprilTag 检测 | 高源 |
| `demos/demo2_vision_grasp/select.py` | 抓取位姿选择 | 高源 |
| `demos/demo2_vision_grasp/vision_grasp.py` | 视觉抓取串联 | 高源 |

**仿真**

| 脚本 | 作用 | 负责人 |
| :--- | :--- | :--- |
| `sim/load_model.py` | 加载 MuJoCo 模型 | 冯连鹏 |
| `sim/urdf_check.py` | URDF 与限位一致性 | 冯连鹏 |
| `sim/tune_pinch.py` | 搜捏合姿态 | 冯连鹏 |
| `sim/train_smoke.py` | RL 训练冒烟 | 冯连鹏 |
| `sim/demo1_grasp_screen.py` | Demo1 抓取姿态仿真筛选 | 高源 |
| `sim/grasp_rl_env.py` | 最小抓取 RL 环境 | 高源 |
| `sim/train_grasp_rl.py` | 抓取 RL 短训验证 | 高源 |

## 5. 每日流程

```text
09:00 站会 10 分钟 → 上机前 ./scripts/pre_demo_check.sh
上午 高源真机（09:00–13:00） / 下午 冯连鹏真机（14:00–18:00）
收工  python3 scripts/open_pose.py --yes → 断电 → git commit 存档 → 群里打卡
       日志：有进展就追加 docs/worklogs/YYYY-MM/（一天一篇）→ 立刻 sync_obsidian.sh
推送  本地 commit 随便存；远程只在“一块功能做完”时 git push origin dev/<名字>
```

## 6. 关键决策（详见 [decisions.md](decisions.md)）

- 传输：**CAN-FD 1M/5M**（USB 只用于调试）
- 控制：**stream 轨迹流送 50Hz**（46Hz 实测；旧的闭环写法不可用）
- 力控：**官方混控在本机不生效** → 位置 + 电流监控 + 到限回退
- 触觉：**标准版无触觉**（按压数据恒 0，数量接口不可信）
- 语言：**继续 Python**（>100Hz 或 ROS2 实时节点再考虑 C++）
