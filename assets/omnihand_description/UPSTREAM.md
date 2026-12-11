# 官方模型快照（只读，请勿手改）

- **上游仓库**：https://github.com/AgibotTech/agilink_omnihand_description
- **快照 commit**：`ddd053c4b09bd7eddc0ab28305d9107b49157808`（2026-11-12）
- **许可**：Apache-2.0（见上游 `package.xml`）
- **同步方式**：整包拷贝，未做任何修改。

## 包含内容

| 目录 | 内容 | 用途 |
| :--- | :--- | :--- |
| `urdf/` | 左右手 URDF + `xacro/` 源文件 | ROS 2 / MuJoCo 导入、限位校验 |
| `urdf_mesh_col/` | 凸分解碰撞模型 | 更精确的碰撞检测 |
| `mjcf/` | `omnihand_right.xml` / `omnihand_left.xml` / `scene.xml` | MuJoCo 直接加载 |
| `meshes/` | STL 网格（含 `collision/`） | 视觉与碰撞 |
| `launch/`、`rviz/` | ROS 2 可视化配置 | `ros2 launch` 查看模型 |

O10 共 **16 个转动关节**：10 主动 + 6 被动（`thumb_pip/dip`、`index/middle/ring/pinky_dip`）。
被动关节没有电机，SDK 读不到单独角度，MuJoCo 里要按被动自由度处理。

## 更新方式

```bash
git clone --depth 1 https://github.com/AgibotTech/agilink_omnihand_description /tmp/omnihand_desc
rsync -a --delete /tmp/omnihand_desc/ assets/omnihand_description/ --exclude .git
# 同步后更新本文件的 commit 号
```

升级后务必重跑：

```bash
python3 sim/urdf_check.py   # 校验 URDF 限位与真机 API 限位表是否仍然一致
```
