# 新人入门：从零把开发环境跑起来

> 面向：完全没接触过 Linux / WSL / Git 的同学。
> 目标：读完并照着做，你就能在自己的 Windows 笔记本上跑通这个项目，并连上灵巧手。
> 更新：2026-12-11。

---

## 0. 先搞清楚我们要做什么

这个项目是**智元 OmniHand 2025（O10）右手**的桌面实验仓库：写 Python 控制灵巧手、在 MuJoCo 里做仿真、做三个 Demo（抓取、视觉引导抓取、手内转棱柱）。

开发环境长这样：

```text
Windows（你每天看到的桌面）
└── WSL2：Ubuntu 24.04（真正的开发环境，代码、Python、git 都在这里）
    └── VS Code（Windows 端）+ WSL 扩展，直接编辑 Ubuntu 里的文件
    └── DSH（AI 结对开发工具，在 Ubuntu 终端里跑，浏览器里用）
```

**一条最重要的规矩**：代码放在 Ubuntu 自己的目录（`~/omnihand-o10-bench`），**不要放在 `/mnt/c`、`/mnt/d`、`/mnt/e` 这些 Windows 盘里**。原因：跨盘读写慢 10 倍以上，git、Python 虚拟环境、文件权限都会出怪问题。

> 如果你之前把仓库放在 `E:\下载\...`，从现在起只用 WSL 里的那一份，Windows 盘上的可以删掉或只当备份。

---

## 1. 装 WSL2 + Ubuntu 24.04

### 1.1 检查 Windows 版本

需要 **Windows 10（2004 及以上）或 Windows 11**。按 `Win + R`，输入 `winver` 查看。

### 1.2 开启虚拟化

任务管理器 → 性能 → CPU，右下角看"虚拟化：已启用"。
如果是"已禁用"，重启进 BIOS，把 `Intel VT-x` / `AMD-V`（或 `SVM Mode`）打开。

### 1.3 一条命令装好（推荐）

右键开始菜单 → **终端(管理员)** 或 **PowerShell(管理员)**，执行：

```powershell
wsl --install -d Ubuntu-24.04
```

它会自动安装 WSL2 和 Ubuntu 24.04。装完**重启电脑**。
重启后 Ubuntu 会自动弹窗，让你设置**用户名**和**密码**（密码输入时屏幕不显示，是正常的，输完回车）。

> 如果命令报错说 WSL 已安装但版本旧，执行：
> ```powershell
> wsl --update
> wsl --set-default-version 2
> ```

### 1.4 验证

```powershell
wsl -l -v
```

应该看到 `Ubuntu-24.04`，`VERSION` 是 `2`。

### 1.5 图形界面和 Windows Terminal（可选但推荐）

- 从 Microsoft Store 安装 **Windows Terminal**，以后开 Ubuntu 就在这个终端里，复制粘贴、分屏都方便。
- 开始菜单里直接点 **Ubuntu 24.04** 也能进。

### 1.6 限制 WSL 吃满内存（重要）

WSL 默认可能占用你一半以上内存。在 Windows 的 `C:\Users\<你的用户名>\` 下新建文件 `.wslconfig`（注意前面有个点），内容：

```ini
[wsl2]
memory=8GB
processors=8
swap=4GB
localhostForwarding=true
```

- 笔记本 16 GB 内存 → `memory=8GB`
- 32 GB → `memory=12GB`
- 处理器数量写你物理核心数的一半左右

改完在 PowerShell 执行 `wsl --shutdown`，再重新打开 Ubuntu 生效。

---

## 2. 配好 Ubuntu（一次性，约 20 分钟）

打开 Ubuntu 终端，依次执行：

```bash
# 1. 更新系统
sudo apt update && sudo apt upgrade -y

# 2. 装常用工具（编译、git、Python 虚拟环境、CAN 工具）
sudo apt install -y build-essential git curl wget can-utils iproute2 python3-venv python3-pip

# 3. 配 git 身份（换成你自己的名字和邮箱，和 GitHub 账号一致）
git config --global user.name "你的名字"
git config --global user.email "你的邮箱@example.com"
git config --global init.defaultBranch main

# 4. 检查
python3 --version    # 应为 3.12.x
git --version
```

### 2.1 拿到代码

```bash
cd ~
git clone https://github.com/OUZHENREN/omnihand-o10-bench.git
cd omnihand-o10-bench
```

如果仓库以后改成私有，需要 GitHub 登录：第一次 `git push` 时 VS Code 会弹窗让你授权，跟着点就行。

### 2.2 一键初始化项目环境（含下载官方 SDK）

> 官方 SDK 约 76 MB，脚本会自动下载发布包并安装 Python 包。
> 手动步骤与排错见 [sdk_install.md](sdk_install.md)。

```bash
./scripts/setup_env.sh
source .venv/bin/activate
```

这个脚本会：装系统依赖 → 建 `.venv` → 安装本仓库 Python 包 → 把官方 SDK 拉到 `third_party/`。

> 官方 URDF / MuJoCo 模型**已经放在仓库的 `assets/` 里**，不需要再拉。

### 2.3 跑通第一组检查（不需要硬件）

```bash
./scripts/self_check.sh       # 环境体检：缺什么一眼看清
python3 sim/urdf_check.py     # 校验模型限位
pytest                        # 单元测试全过
```

看到 `✅` 和 `passed` 就说明环境 OK。

---

## 3. VS Code：日常写代码的地方

### 3.1 安装

1. 官网下载 Windows 版：https://code.visualstudio.com/
2. 装好后打开，左侧扩展栏（`Ctrl+Shift+X`）搜索并安装：
   - **WSL**（作者 Microsoft，必装）
   - **Python**（Microsoft）
   - **Pylance**
   - **Markdown All in One**（看/写 md 舒服）
   - 可选：**GitLens**、**Even Better TOML**

### 3.2 打开项目

在 Ubuntu 终端里：

```bash
cd ~/omnihand-o10-bench
code .
```

VS Code 会以 **WSL 模式**打开这个目录（左下角显示 `WSL: Ubuntu-24.04`）。
以后每天就这样打开，不要用"文件 → 打开文件夹"去选 `\\wsl$` 路径，容易绕晕。

### 3.3 集成终端

VS Code 里按 `` Ctrl+` `` 打开终端，它默认就在 Ubuntu 里、当前目录就是项目目录，可以直接跑 `git`、`pytest`、`python3`。

### 3.4 常用快捷键

| 快捷键 | 作用 |
| :--- | :--- |
| `` Ctrl+` `` | 打开/关闭终端 |
| `Ctrl+P` | 快速打开文件 |
| `Ctrl+Shift+P` | 命令面板 |
| `Ctrl+Shift+V` | 预览当前 md 文件 |
| `Ctrl+Shift+F` | 全局搜索 |

### 3.5 一键任务（VS Code 任务面板）

仓库自带 `.vscode/tasks.json`。按 `Ctrl+Shift+B` 或「终端 → 运行任务…」即可点：

| 任务 | 作用 |
| :--- | :--- |
| 🚀 真机一键上机（自动挂驱动 + 只读冒烟） | **插好真机点它**：自动 `usbipd attach` → 加载 `peak_usb/gs_usb` → 配置 `can0`（1M/5M FD）→ 只读自检。`Ctrl+Shift+B` 默认就是这个 |
| 🔧 一次性免密初始化（只跑一次） | 跑一次 `setup_permissions.sh`，之后一键任务不再弹 sudo 密码 |
| ⑤ 挂载并拉起 CAN（自动 attach + 驱动） | 只做 attach + 驱动 + `can0` 配置 |
| ㉑ / ㉒ 真机冒烟 | 只读 / 低速张开；缺 `can0` 会自动补齐 |

> 第一次先点一次「🔧 一次性免密初始化」（输入一次 sudo 密码）。之后插拔真机直接点 🚀 即可。

---

## 4. DSH：AI 结对开发

DSH（DeepSeek Harness）是团队统一的 AI 开发工具，可以在仓库里直接让 AI 读代码、改代码、跑命令。

### 4.1 装 Node.js

```bash
curl -fsSL https://deb.nodesource.com/setup_22.x | sudo -E bash -
sudo apt install -y nodejs
node --version    # 应为 v22.x
```

### 4.2 安装 DSH

团队统一版本（当前 `0.2.2-rc.5`）：

```bash
sudo npm install -g @deepseek-ai/dsh@0.2.2-rc.5
dsh --version
```

> 如果公司/学校网络装不上，可以临时用：`npx @deepseek-ai/dsh@0.2.2-rc.5 web`

### 4.3 启动

在项目目录里：

```bash
cd ~/omnihand-o10-bench
dsh web
```

终端会打印一个地址，一般是 **http://127.0.0.1:3080**，用 Windows 浏览器打开即可。
WSL2 会自动把 localhost 转发到 Windows，不用配置。

**安全提醒：不要用 `dsh web --host 0.0.0.0`**，那会把服务暴露到局域网。

### 4.4 第一次使用的配置

打开页面后，按界面提示配置模型和 API Key（团队统一提供的账号/Key 由负责人私下发，**不要写进仓库、不要发群里**）。

### 4.5 其他模式（知道有就行）

| 命令 | 用途 |
| :--- | :--- |
| `dsh web` | 浏览器界面，日常首选 |
| `dsh tui` | 纯终端界面（无图形） |
| `dsh headless "任务描述"` | 跑一次任务、打印结果就退出，适合脚本化 |

### 4.6 用 DSH 的正确姿势

- 让它先读 `docs/` 和 `README.md`，再动手改代码。
- 改完必须自己跑 `pytest`；AI 说"改好了"不算数，测试过了才算。
- 涉及真机的代码，先让它解释清楚再运行，**任何会让手动的命令，运行前确认电源限流 1.50 A、手固定、周围没人**。

---

## 5. 看 Markdown 文档：三种方式

### 方式一：VS Code 预览（最快）

打开任意 `.md` 文件，按 `Ctrl+Shift+V` 右侧预览；`Ctrl+K V` 可以左右分屏。

### 方式二：Obsidian（只看日志和规划）

Obsidian **不能直接打开 WSL 的 `\\wsl.localhost\...` 路径**（监视不了 UNC，会报 `EISDIR`）。
所以分工是：

- **仓库文档**（README、`docs/*.md`）：直接用 VS Code 打开，`Ctrl+Shift+V` 预览，不折腾。
- **日志汇总**：在 WSL 里配置 `OMNIHAND_OBSIDIAN_VAULT` 后跑 `./scripts/sync_obsidian.sh`，即可把工作日志和规划镜像到你自己的 Obsidian 目录（例如 `/mnt/h/你的库路径/omnihand`）。

### 方式三：GitHub 网页

仓库推上去后，直接在 GitHub 上看渲染效果，适合给别人发链接。

---

## 6. Git：每天怎么提交

### 6.1 分支

- `main`：受 GitHub 规则集与本地钩子保护，师弟不直接推，里程碑由负责人合并推送。
- 你的分支：`dev/gaoyuan`（高源）、`dev/fenglianpeng`（冯连鹏）。

```bash
git switch dev/gaoyuan        # 切换到自己的开发分支
```

### 6.2 日常提交与推送

```bash
git status                 # 看改了哪些文件
git add -A
git commit -m "feat(demo1): 完成海绵块抓取参数初版"
# 本地可随时多次 commit 存档；一块功能验证通过后再推远程：
git push origin dev/gaoyuan
```

**`main` 受规则集保护，不能直接 push**。如果 push 报 `protected branch` 或被本地钩子拦截，说明切到了 `main`，切回 `dev/<你的名字>` 再推即可。详见 [GIT_WORKFLOW.md](GIT_WORKFLOW.md)。

提交信息用 `feat/fix/docs/test/chore` 开头，一句话说清做了什么。

### 6.3 不要提交的东西

`.venv/`、`__pycache__/`、数据文件（放 `data/raw/`，已被忽略）、任何密钥/密码。
`git status` 里不认识的文件，先问清楚再 `git add`。

---

## 7. 连真机

> **第一次上电前先读 [first_power_on.md](first_power_on.md)**：接线顺序、稳压电源空载限流 5 步、
> 上电后看电流表的判断标准、异常处置，都在里面。

### 7.0 CAN-FD 链路

### 7.1 接线

1. 24 V 稳压电源接灵巧手，**先设限流 1.50 A**，再上电。
2. CAN-FD 适配器 USB 插电脑，CAN_H 接 CAN_H、CAN_L 接 CAN_L（接反了完全没反应）。
3. 确认 `hand_device_id`（默认 1）和左右手配置 `config/o10_config.yaml`。

### 7.2 确认你的 CAN 适配器类型

- **ZLG USBCANFD**：把 `config/o10_config.yaml` 的 `connection` 改成 `zlgcan`，跳过 `can0`
  （见 [sdk_install.md](sdk_install.md#25-两种连接方式看你的-can-盒是哪种)）。
- **SocketCAN 类**：继续下一步拉起 `can0`。
- **都没有、只有包装自带的 Type-C 线**：用过渡方案 `connection: usb`（设备一般是 `/dev/ttyACM0`），
  仍需 24 V 供电；命令 `python3 scripts/check_hardware.py --connection usb`。

### 7.3 拉起 can0

```bash
./scripts/bringup_can.sh
```

这条命令现在是**全自动**的：先按需 `usbipd attach` 把适配器挂进 WSL，再 `modprobe peak_usb/gs_usb`，
最后把 `can0` 设成 1 Mbps / 5 Mbps、采样点 80% / 75%、`fd on`。
所以插好真机后，直接跑 `./scripts/smoke_real.sh` 也会自动补上这一步，不用先手动 attach。

> 若已跑过 `sudo ./scripts/setup_permissions.sh`，配置这步免密；一键任务里不会弹密码。

检查：

```bash
ip -details link show can0     # 应看到 UP 和 can-fd 参数
```

### 7.4 只读自检（不动机器）

```bash
python3 scripts/check_hardware.py
```

它会打印：厂商信息、设备信息、10 个关节角、**触觉传感器原始数据**（标准版固件同样固定报 7 路，但按压后数据恒为 0）。
如果初始化失败，先查：电源是否 24 V、`can0` 是否 UP、CAN_H/L 是否接反。

### 7.5 第一次让它动

```bash
python3 scripts/open_pose.py    # 张开五指，慢速、安全
```

确认手周围没人、底座固定后再执行。

### 7.6 离场

`open_pose.py` → 关电源 → 拔 USB → `git push` → 群里打卡。

---

## 8. 常见坑

| 现象 | 原因 / 解决 |
| :--- | :--- |
| `./scripts/xxx.sh: Permission denied` | 脚本没有执行权限：`chmod +x scripts/*.sh` |
| `can0` 不存在 | 适配器驱动没装好，或 USB 没插稳；`ls /sys/class/net` 看有没有 `can0` |
| `Permission denied` 操作 can0 | 需要 `sudo`，或按 SDK 文档配 udev 规则 |
| Python 报 `No module named omnihand` | 没激活虚拟环境：`source .venv/bin/activate`；或 SDK 没装 |
| 在 `/mnt/e` 里跑特别慢 | 不要在 Windows 盘里开发，换到 `~/omnihand-o10-bench` |
| 文件全是 CRLF / 脚本报 `\r` | 在 WSL 里用 `sed -i 's/\r$//' 文件` 或重新 checkout |
| VS Code 左下角不是 WSL | 从 Ubuntu 终端 `code .` 打开，而不是从 Windows 里点开文件夹 |
| WSL 时间不对导致 git 报错 | `sudo hwclock -s` |
| `dsh` 命令找不到 | Node 没装或 `npm i -g` 没成功，重看第 4 节 |
| MuJoCo 报 `unknown default class name` | 官方右手 XML 的 asset include 被注释，改用 `sim/load_model.py`（默认加载 scene.xml） |
| MuJoCo 开窗黑屏/失败 | WSLg 没起来：Windows 端 `wsl --update` 后重启；或先跑无窗口的 `--static` |
| AMD 显卡能不能跑 MuJoCo | 能。MuJoCo 吃 CPU，图形用 WSLg/EGL，不需要 CUDA；训练类任务放 NVIDIA 机器 |

---

## 9. 第一次上机安全检查清单（打印出来贴桌上）

- [ ] 24 V 电源，**限流 1.50 A**，电压表确认
- [ ] 手固定在底座上，周围 30 cm 无人
- [ ] `can0` UP，`check_hardware.py` 通过，触觉数量符合预期
- [ ] 先跑只读脚本，再跑 `open_pose.py`
- [ ] 出现异响/发烫/抖动，立刻断电，不要试图"再试一次"
- [ ] 离场前 `open_pose.py` + 断电 + `git push`

---

## 10. 遇到问题怎么办

1. 先看 [官方资料](official.md) 里的 `TROUBLESHOOTING.md`。
2. 再看本文第 8 节。
3. 还不行，把**完整报错**、你执行的命令、`git log -1` 发到群里，或直接问负责人。
4. 不要自己闷头折腾超过 30 分钟——卡住就先问。
