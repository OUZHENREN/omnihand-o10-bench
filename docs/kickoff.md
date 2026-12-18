# 开工手册（给高源、冯连鹏）

> 目标：**照着做，第一天就能跑起来；第一周有可验收的产出。**
> 遇到任何报错：先查 [faq.md](faq.md)，还不行把报错 + `./scripts/pre_demo_check.sh` 输出发群里。

## 1. 分工一句话

| 人 | 时间 | 主责 | 看哪份待办 |
| :--- | :--- | :--- | :--- |
| 高源 | 09:00–13:00（真机） | Demo 1 真机抓取、标定、底座 CAD、Demo 2 视觉抓取 | [todos/gaoyuan.md](todos/gaoyuan.md) |
| 冯连鹏 | 14:00–18:00（真机）+ 其余仿真 | MuJoCo 仿真、关节映射、Demo 3 | [todos/fenglianpeng.md](todos/fenglianpeng.md) |

---

## 2. 第一天：3 步跑起来

```bash
# ① 拿代码（放在 WSL 家目录，不要放 /mnt/c 或 /mnt/e）
cd ~ && git clone https://github.com/OUZHENREN/omnihand-o10-bench.git
cd omnihand-o10-bench

# ② 一条命令装环境（高源 --role real；冯连鹏 --role sim；两者都要就 all）
./scripts/bootstrap.sh --role all

# ③ 一次性免密（只需一次，之后跑 CAN/真机都不再问密码）
sudo ./scripts/setup_permissions.sh
```

**判定标准（先激活 `.venv`，三条都过才算完成）**：

```bash
source .venv/bin/activate
./scripts/self_check.sh          # 最后一行：结果：通过
python3 sim/load_model.py        # 打印 nq=32 nu=20
python3 sim/train_smoke.py       # 打印 PPO ... 训练完成
```

> 真机同学额外：接上手后 `./scripts/pre_demo_check.sh` 要全绿。

---

## 3. 第一周任务（12.17–12.21）

### 高源

- [ ] 三条判定标准全过
- [ ] 通读一遍 `faq.md` 的 13 个坑（确认自己能排）
- [ ] 复现基础动作：
      `python3 scripts/open_pose.py --yes`
      `python3 demos/demo1_grasp/fixed_demos.py --demo quick --yes --cycles 3 --speed 1.0`
      `python3 demos/demo1_grasp/fixed_demos.py --demo pinch --yes --cycles 2 --speed 0.5`
- [ ] 底座 CAD 出图 → PETG 打印第一版 → 桌夹固定
- [ ] 在 `dev/gaoyuan` 分支跑通一次 `ruff check . && pytest` → `git commit` → `git push origin dev/gaoyuan`

### 冯连鹏

- [ ] 三条判定标准全过
- [ ] 确认渲染：`MUJOCO_GL=egl python3 sim/load_model.py`
- [ ] RTX 5060 装 CUDA 12.8 版 torch（`cu128`），确认 `torch.cuda.is_available()` 为 True
- [ ] 核对关节映射表：对照 `sim/JOINT_MAPPING.md` 完成 MuJoCo 侧与真机并排截图核验
- [ ] 搭 `sim/demo3/` 场景骨架（物体 + 奖励 + 指标）
- [ ] 在 `dev/fenglianpeng` 分支跑通一次 `ruff check . && pytest` → `git commit` → `git push origin dev/fenglianpeng`

---

## 4. 每天怎么干

| 时间 | 做什么 |
| :--- | :--- |
| 09:00 | 站会 10 分钟：昨天做了什么、今天做什么、卡在哪 |
| 上机前 | `./scripts/pre_demo_check.sh` 通过才动手 |
| 干活 | 只在自己的 `dev/<名字>` 分支上改；改完 `ruff check . && pytest` |
| 收工前 | `python3 scripts/open_pose.py --yes` → 断电 → 本地 `git commit` 存档（完成一块功能再 `git push origin dev/<名字>`）→ 群里打卡 |
| 收工后 | **有进展就记**：当天 `docs/worklogs/` 追加一节，然后立刻 `./scripts/sync_obsidian.sh` 同步 Obsidian（不用定时任务） |

---

## 5. 常用命令速查

| 目的 | 命令 |
| :--- | :--- |
| 环境自检 | `./scripts/self_check.sh` |
| 上机前预检（只读） | `./scripts/pre_demo_check.sh` |
| 只读读硬件 | `python3 scripts/check_hardware.py` |
| 张开五指 | `python3 scripts/open_pose.py --yes` |
| 固定演示①快速开合 | `python3 demos/demo1_grasp/fixed_demos.py --demo quick --yes --cycles 5 --speed 1.0` |
| 固定演示②食指+拇指捏合 | `python3 demos/demo1_grasp/fixed_demos.py --demo pinch --yes --cycles 3 --speed 0.5` |
| 固定演示③比耶手势 | `python3 demos/demo1_grasp/fixed_demos.py --demo peace --yes --cycles 2` |
| 抓取（Demo 1） | `python3 demos/demo1_grasp/grasp_demo.py --object 海绵块 --yes --record` |
| 姿态标定 | `python3 scripts/calibrate_poses.py --show` / `--capture 名字` |
| 夹持电流标定 | `python3 scripts/calibrate_grasp.py --object 海绵块 --interactive --yes` |
| 仿真冒烟 | `python3 sim/train_smoke.py` |
| MuJoCo 手调姿态（拖滑块） | `python3 scripts/tune_pose_mujoco.py --init peace --save peace_tuned` |
| 跑测试 | `ruff check . && pytest` |

---

## 6. 安全红线（背下来）

1. **24 V、限流 1.50 A**——先设限流再上电，任何异常 0.5 s 内按 `ON/OFF` 断电；
2. **底座固定、手周围 30 cm 无人**；
3. **只用 `core_sdk.SafeOmniHand`** 下发命令，不碰底层 SDK；
4. **不私自调大** `config/o10_config.yaml` 的限速/限幅/电流；
5. 离场必做：`open_pose.py` → 断电。

> 完整风险清单见 [safety_audit.md](safety_audit.md)（25 项，含"混控不可用""无触觉""掉线保持姿态"等已知限制）。

---

## 7. 出问题怎么办

| 现象 | 先做什么 |
| :--- | :--- |
| 请求全超时 / `ERROR-PASSIVE` | 看电源电流是否 ≈0.2 A → 对调 CAN_H/L → 重做线头 |
| `usbipd` 掉线、`can0` 消失 | 重新 `usbipd attach --wsl --busid <id>`，再 `./scripts/bringup_can.sh` |
| 命令总要密码 | `sudo ./scripts/setup_permissions.sh`（一次） |
| 其它 | 查 [faq.md](faq.md)（13 条），仍不行把报错发群里 |

**报错时请附三样**：完整报错文本、执行的命令、`./scripts/pre_demo_check.sh` 输出。

---

## 8. 分支与提交（简化版）

```bash
git switch dev/gaoyuan            # 只维护自己这一条分支
# 改代码，随时本地存档（不用 push）：
git add -A && git commit -m "wip: 调海绵块姿态"
```

- **本地 commit 随便频繁**——这就是你的存档；
- **远程只在"一块功能做完"时推**：`git push origin dev/gaoyuan`；
- **main 只在里程碑更新**（Demo 验收 / 周五 / 演示前一天），由负责人本地合并后推。
- 不需要每个改动开 PR，也不需要 `feat/*` 分支（已取消）。

---

## 9. 第一周验收（周五）

| 人 | 验收物 |
| :--- | :--- |
| 高源 | 三条判定标准 ✅ + 两个固定演示跑通录像 + 底座 CAD 文件与打印件 + `dev/gaoyuan` 首次推送通过 CI |
| 冯连鹏 | 三条判定标准 ✅ + 关节映射表复核 + `sim/demo3/` 场景能跑 + `dev/fenglianpeng` 首次推送通过 CI |
