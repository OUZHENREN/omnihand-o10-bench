# 交接：新机器 5 步跑起来

> 给第一次拿到这台手/这个仓库的人。**照顺序做，每步都有判定标准**。

## 0. 前提

- Windows 10/11，已装 WSL2 + Ubuntu 24.04（`wsl -l -v` 看到 VERSION=2）
- 已装 VS Code + 扩展 `Python`、`Pylance`、`Ruff`、`Markdown Preview`
- 已装 Node.js + DSH（用 `dsh` 命令进入本会话）

## 1. 克隆 + 一条命令装环境

```bash
git clone https://github.com/OUZHENREN/omnihand-o10-bench.git
cd omnihand-o10-bench
./scripts/bootstrap.sh --role all
source .venv/bin/activate
```

判定：`./scripts/self_check.sh` 末尾打印 `结果：通过`（未接硬件时 CAN 项黄色可接受）。

## 2. 一次性授权（只需一次，后面不再要密码）

```bash
sudo ./scripts/setup_permissions.sh
```

判定：`python3 scripts/check_hardware.py` 不再提示 `[sudo] password`。

## 3. 接真机（只做真机的人需要）

```powershell
# Windows 管理员 PowerShell，只做一次（找到 CAN-FD 适配器如 XCAN-USB FD 的 BUSID）
usbipd list
usbipd bind --busid <适配器BUSID>
usbipd attach --wsl --busid <适配器BUSID>
```

```bash
./scripts/pre_demo_check.sh     # 只读预检
```

判定：`can0` UP、10 个关节可读、电压 ≈24000 mV。

## 4. 跑两个固定演示

```bash
source .venv/bin/activate
# ① 快速闭合/张开
python3 demos/demo1_grasp/fixed_demos.py --demo quick --yes --cycles 3 --speed 1.0
# ② 食指+拇指捏合（其余三指不动）
python3 demos/demo1_grasp/fixed_demos.py --demo pinch --yes --cycles 2 --speed 0.5
```

## 5. 收工与日志

有进展就记：当天 `docs/worklogs/` 追加一节，记完**立刻**跑 `./scripts/sync_obsidian.sh`（不使用定时任务）。

## 6. 收工

```bash
python3 scripts/open_pose.py --yes   # 张开
# 按电源 ON/OFF 断电
git add -A && git commit -m "..."      # 本地存档即可；远程等一块功能做完再 push
```

---

## 常见问题

先看 [faq.md](faq.md)。仍有问题：把 `./scripts/pre_demo_check.sh` 的完整输出发到群里。
