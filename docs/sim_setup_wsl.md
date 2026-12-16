# 仿真环境（WSL + MuJoCo + RL）

> 面向负责仿真的同学。**全部在 WSL 里做**，不装 Windows 原生 Python。

## 1. 安装

```bash
cd ~/omnihand-o10-bench
./scripts/setup_workstation.sh --role sim
```

它会装：`mujoco`、`gymnasium`、`stable-baselines3`、`pandas`、`tensorboard`、`jupyterlab`、`trimesh`、`ffmpeg`，并写入 `MUJOCO_GL=egl`。

## 2. 无头渲染（WSL 必须）

```bash
export MUJOCO_GL=egl        # 新终端会自动带上（已写入 ~/.bashrc）
python3 sim/load_model.py
```

判定：打印模型结构（nq=32, nu=20）。渲染测试：

```bash
MUJOCO_GL=egl python3 - <<'EOF'
import mujoco
m = mujoco.MjModel.from_xml_path("assets/omnihand_description/mjcf/scene.xml")
d = mujoco.MjData(m); mujoco.mj_forward(m, d)
r = mujoco.Renderer(m, 240, 320); r.update_scene(d)
print("render ok:", r.render().shape)
EOF
```

兜底：装了 `libosmesa6` 后可用 `MUJOCO_GL=osmesa`。

## 3. GPU 训练（RTX 5060）

1. Windows 侧更新 **NVIDIA 驱动**（WSL 用 Windows 驱动，不要在 WSL 里装 Linux 驱动）；
2. WSL 里 `nvidia-smi` 能看到显卡；
3. 装 CUDA 12.8 版 torch（同时支持 RTX 3060 与 RTX 5060 Blackwell `sm_120`，不要装 `cu124`）：
   ```bash
   .venv/bin/pip install torch --index-url https://download.pytorch.org/whl/cu128
   ```
4. 验证：`.venv/bin/python -c "import torch; print(torch.cuda.is_available())"` → `True`。

## 4. 训练

```bash
.venv/bin/python sim/train_smoke.py        # 冒烟：PPO 跑 32 步，验证链路
tensorboard --logdir logs/                 # 看曲线
```

## 5. 录视频

```bash
ffmpeg -f x11grab -video_size 1280x720 -i :0 -t 10 out.mp4   # WSLg 录屏（可选）
```

## 6. 注意事项

- 训练产物（模型、日志）放 `logs/`（已 gitignore）；要交的模型放 `data/` 之外的 `models/` 并说明；
- 不要提交大文件；用 Release 或群文件；
- 仿真与真机参数对齐时，以 `config/o10_config.yaml` 的限位/限速为准。
