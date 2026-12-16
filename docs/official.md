# 官方资料、模型与可借鉴仓库

> 更新：**2026-12-11**。所有链接在整理时均可访问；若失效，用仓库名/页面标题搜索。

## 1. 产品与手册

| 资料 | 链接 | 用途 |
| :--- | :--- | :--- |
| 产品参数页（中英） | https://agibot.com/products/OmniHand_O10 | 两型号参数对比：标准版 vs 触觉版、开合时间 0.7 s、24 V / 峰值 3.5 A |
| 产品手册 / 下载中心 | https://agibot.com/DOCS/manuals | 使用说明书、规格书 PDF |
| 中文官网 | https://www.agibot.com.cn/ | 中文资料入口 |
| 官方文档中心（OS 下载） | https://www.agibot.com/DOCS/OS/omnihand | 固件/软件/手册下载入口 |
| AGILINK 产品页（O10） | https://www.agilink-ai.com/OmniHand/14.html | 产品规格与资料 |
| AGILINK 灵巧手系列 | https://www.agilink-ai.com/omni-hand3.html | 系列对比 |

**型号区别（重要）**：官方同时销售 **OmniHand 2025（标准版，无触觉）** 和 **OmniHand 2025 w/Tactile（400+ 触觉点，0~20 N）**。
本仓库实物为 **右手标准版（无触觉）**——**已用按压测试确认**（见下）。

> ⚠️ **重要坑（2026-12-16 实测）**：`get_num_of_tactile_sensors()` **不能用来判断型号**。
> 官方《OmniHand 灵巧手产品使用说明书》4.3 节的通信协议里，触觉传感器是**固定定义 1–7 路**
> （拇指/食指/中指/无名指/小指/手心/手背），所以**标准版固件同样会返回 7 路**
> （点数 16/18/18/18/18/78/102），但**数据恒为 0、序列号查询全部超时**。
>
> 判断有没有真触觉只有一个办法：**按压指尖后读数据**，数值仍全 0 就是没有传感器。
> 另外 USB 直连时该接口超时返回 0，CAN-FD 下返回 7——**两条路径行为不一致，都不可信**。

## 2. 官方代码仓库

| 仓库 | 链接 | 说明 |
| :--- | :--- | :--- |
| SDK（C++ / Python / ROS 2） | https://github.com/AgibotTech/agilink_omnihand_sdk | **安装见 [sdk_install.md](sdk_install.md)**；用 Release 压缩包（76 MB），不要 clone 整仓（2 GB） |
| 机器人描述（URDF / MJCF / STL） | https://github.com/AgibotTech/agilink_omnihand_description | **已整包入库**到 `assets/omnihand_description/` |
| 上位机工具箱（GUI） | https://github.com/AgibotTech/agilink_omnihand_toolbox | 快速验证、看曲线、手势测试，适合排查问题 |

### SDK 里最该读的几份文档

| 文件（在 `third_party/agilink_omnihand_sdk/` 下） | 内容 |
| :--- | :--- |
| `doc/zh_cn/QUICK_START.md` | 接线、供电、适配器选择 |
| `doc/zh_cn/SOCKETCAN_SETUP.md` | CAN-FD 参数（1M/5M，采样点 80%/75%）与 `can0` 配置 |
| `doc/zh_cn/API_PYTHON_O10.md` | **关节顺序、限位、速度表、触觉接口**（本仓库 `core_sdk/limits.py` 的数据来源） |
| `doc/zh_cn/API_ROS2_O10.md` | ROS 2 话题/服务与触觉话题 |
| `doc/zh_cn/TROUBLESHOOTING.md` | 连不上、没响应、报错的排查顺序 |

## 3. 已入库的模型资产

位置：`assets/omnihand_description/`（Apache-2.0，快照 commit `ddd053c`，详见目录内 `UPSTREAM.md`）

| 资源 | 文件 | 谁用 |
| :--- | :--- | :--- |
| URDF（右手） | `urdf/omnihand_right.urdf` | 限位校验、ROS 2 |
| xacro 源文件 | `urdf/xacro/*.xacro` | 改模型/生成 URDF |
| **MuJoCo 模型** | `mjcf/omnihand_right.xml`、`mjcf/scene.xml` | Demo 3 仿真（冯连鹏主用） |
| STL 网格 | `meshes/*.STL`、`meshes/collision/*` | 视觉/碰撞 |
| 凸分解碰撞模型 | `urdf_mesh_col/` | 精细接触仿真 |

关节构成：**10 主动 + 6 被动 = 16 个转动关节**。被动关节（`thumb_pip/dip`、`index/middle/ring/pinky_dip`）无电机，SDK 不单独读角度。

## 4. 关于"官方图纸 / CAD"

目前官方**公开**的只有 STL 网格（就是上面的 `meshes/`）和 URDF/MJCF，**没有 STEP / DWG 这类可编辑 CAD 源文件**。

- 需要精确外形/安装接口：先用 `meshes/*.STL` 反推或直接问供应商要 STEP。
- 需要二维图纸（底座安装孔位、法兰尺寸）：向供应商/销售索取，拿到后放 `assets/` 并在本页登记。
- 本仓库 `cad/` 是我们自己设计的桌面底座，跟官方图纸是两回事，别混。

## 5. 可借鉴的开源仓库

> 更完整的清单（按 Demo 分类、含许可证与官方仓库全景）见 [open_source.md](open_source.md)。

| 仓库 | 链接 | 能借鉴什么 |
| :--- | :--- | :--- |
| MuJoCo 官方文档 | https://mujoco.readthedocs.io/ | MJCF 写法、接触参数、`mj_step` 用法 |
| MuJoCo Menagerie | https://github.com/google-deepmind/mujoco_menagerie | 高质量机器人 MJCF 的组织方式与场景搭建套路 |
| dex-retargeting | https://github.com/dexsuite/dex-retargeting | 人手姿态 → 灵巧手关节角的重定向，Demo 3 的初始姿态与轨迹可以借用 |
| LEAP Hand API | https://github.com/leap-hand/LEAP_Hand_API | 开源灵巧手的控制/仿真结构，手内操作与 sim2real 思路可参考 |

## 6. 版本记录

| 日期 | 变更 |
| :--- | :--- |
| 2026-12-11 | 首次整理；入库 description 快照 `ddd053c`；核对产品参数与型号差异 |
