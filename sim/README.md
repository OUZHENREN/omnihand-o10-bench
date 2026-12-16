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
