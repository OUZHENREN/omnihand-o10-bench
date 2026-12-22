# MuJoCo 仿真对齐目录（冯连鹏主责）

## 已有资源

官方模型已随仓库入库，**不需要另外下载**：

- `assets/omnihand_description/mjcf/omnihand_right.xml`：右手 MJCF 模型
- `assets/omnihand_description/mjcf/omnihand_left.xml`：左手
- `assets/omnihand_description/mjcf/scene.xml`：双手 + 地面场景
- `assets/omnihand_description/meshes/`：STL 网格

## W1 目标（12.17–12.21，参考节奏）

1. 在 WSL 下跑通 `sim/load_model.py`（`nq=32, nu=20`）与 `sim/train_smoke.py`（RTX 5060 装 `cu128` 版 torch）。
2. 对照 `sim/JOINT_MAPPING.md` 完成 MuJoCo 与真机关节方向/限位的并排截图确认。
3. 在 `sim/demo3/` 搭起桌面与棱柱刚体场景，让手指能稳定接触物体。

## 加载与可视化

```bash
python3 sim/load_model.py            # 打印 nq/nv/nu 与关节表（需要 pip install mujoco）
python3 sim/load_model.py --static   # 只用 XML 解析，不装 MuJoCo 也能跑
python3 sim/load_model.py --viewer   # 打开可视化窗口（WSLg 下可用，默认 1.0x 实时）
python3 sim/load_model.py --viewer --speed 2   # 2 倍速
python3 sim/load_model.py --viewer --speed 0   # 逐帧单步（旧行为，看起来像慢动作）
```

注意：官方 `omnihand_right.xml` 里 `<include file="omnihand_asset.xml"/>` 被注释掉了，
**单独加载会报 `unknown default class name`**；请用 `scene.xml`（加载器默认值）或 `--scene`。
scene 里同时有左右手，`nq=32`；只看右手时用 joint 名过滤即可。

### 本机实测（AMD RX 550 + WSL2）

- CPU 仿真正常；窗口可通过 WSLg 打开（`--viewer` 能起窗）。
- 离屏渲染可用（默认 EGL），出图正常。
- 不需要 CUDA；PyTorch 训练请放到有 NVIDIA 显卡的机器（高源 3060 / 冯连鹏 5060）。

## 已有工具：URDF 限位一致性校验

上真机前先跑（纯标准库解析，不需要 MuJoCo）：

```bash
python3 sim/urdf_check.py
```

它会：
- 统计 URDF 里的转动关节（应为 16 个）；
- 把 10 个主动关节的上下限与官方 API 限位表逐项对比（默认容差 0.02 rad）；
- 列出 6 个被动关节（无电机，SDK 不单独读角度）。

出现「缺少主动关节」或「限位不一致」时，MuJoCo 里验证过的姿态上真机就可能撞限位，必须先查清楚。

## 抓取姿态筛选（Demo 1，仿真先行）

`sim/demo1_grasp_screen.py`：给一个物体刚体，扫「闭合缩放 + 物体摆放」，查手-物体接触与穿透，
输出每类物体的候选姿态/闭合量。**只做几何/接触筛选，不做动力学**；电流/温度/夹持力在 MuJoCo 里没有模型，仍需真机标定。

```bash
python3 sim/demo1_grasp_screen.py --quick          # 快速跑通
python3 sim/demo1_grasp_screen.py                  # 全部物体（粗扫 + 局部细化）
python3 sim/demo1_grasp_screen.py --object 酸奶瓶 --json sim/demo1_grasp_candidates.json
```

判定口径：需要接触的手指（捏合=拇指+食指；包握=拇指+食指+中指）都接触、无越界手指/错误部位接触、
穿透在 0.2–8 mm（有夹持压入、又不至于直接穿过去）。

物体几何在 `OBJECTS` 里可改（尺寸/朝向/抓法）。行输出为「拇/食/中/无/小/掌」接触数、「越界」接触数、「穿透 mm」。
注意：这是近似刚体，软物（海绵）的压缩、真实指腹变形不能建模，结果作为"上真机前的几何先验"，不是最终力控参数。

## 最小抓取 RL 环境（冒烟，非最终策略）

`sim/grasp_rl_env.py` + `sim/train_grasp_rl.py`：把"闭合夹住"做成最小 Gym 环境，用 SB3 PPO 短训验证链路。

```bash
python3 sim/train_grasp_rl.py --object 酸奶瓶 --steps 4096   # 训练前后成功率对比
```

- 观测 16 维（10 关节角 + 物体相对掌心位置 3 + 物体速度 3），动作 10 维（关节目标增量）。
- 默认 `fixed_object=True`：物体被"夹具"固定，只考察闭合策略能否夹住；改 `False` 可做动态撒手测试。
- 奖励 = 拇指+食指接触 + 物体靠近保持点 − 物体速度 − 动作幅度。
- **仅冒烟**：没建模摩擦/质量/电流，训练出来的策略不能直接上真机。
