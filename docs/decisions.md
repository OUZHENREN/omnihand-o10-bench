# 决策台账（ADR 精简版）

> 每条记录：**结论 / 依据 / 影响 / 何时复核**。有争议时以这里为准，改了要写日期。

## D1 传输走 CAN-FD，USB 只做调试
- 结论：控制链路用 `socketcan` + CAN-FD（仲裁 1 Mbps@80%、数据 5 Mbps@75%）。
- 依据：USB CDC 下回读会回显指令、且 50Hz 下发被丢弃；CAN-FD 实测稳定 46Hz。
- 影响：所有真机脚本默认 `connection=socketcan`。
- 复核：换适配器/固件时。

## D2 控制用 stream 轨迹流送（50Hz），不用逐周期读反馈
- 结论：`trajectory_mode=stream`；读起点 → 定频流送 → 末端校验。
- 依据：开环流送实测 46Hz、0.94rad/0.25s、末端误差 0.02rad；旧的"每周期读反馈"把频率压到 ~8Hz 并会停滞。
- 影响：`min_command_interval` 只在 closed_loop 模式生效。
- 复核：固件升级后复测 50Hz。

## D3 官方混控在本机不生效 → 用"位置 + 电流监控"
- 结论：不使用 `mix_control_by_pt`；限力用 `squeeze_to_current`（位置流送 + 电流到限即停 + 回退 + 力收敛）。
- 依据：连发 10 帧混控，电机 ticks 不变、电流无响应。
- 影响：夹持力是开环近似，需要逐物体标定电流。
- 复核：换 ZLG 官方适配器或升级固件后复测混控。

## D4 触觉：标准版无触觉
- 结论：`get_num_of_tactile_sensors()` 返回 7 是**协议固定表**，不可信；按压后数据恒 0 才是判据。
- 依据：按压测试三轮 sum=0；SN 查询超时。
- 影响：接触/滑脱只能靠电流 + 位置误差 + 视觉。
- 复核：换触觉版时。

## D5 继续用 Python，不引入 C++
- 结论：位置控制 50Hz 用 Python 足够；C++ 仅在 >100Hz 硬实时 / ROS2 实时节点 / 视觉 >20ms 时考虑。
- 依据：实测 46Hz、抖动 1–2ms。
- 复核：上 ROS2 或需要高频力控时。

## D6 分支与权限模型：个人 dev/* 自由提交 + main 服务端硬保护
- 结论：仅保留 `main`、`dev/lead`、`dev/gaoyuan`、`dev/fenglianpeng` 四条分支（取消 `dev/integration` 与 `feat/*`）；本地随便 commit，块功能做完再推自己的 `dev/*`。
- 保护：GitHub 远端 `protect-main` 规则集对 `main` 强制生效——仅仓库 Admin（负责人）拥有 bypass 权限可在里程碑直接合并推送；两位师弟（`write` 权限）服务端禁推 `main`，若提 PR 也必须通过 CI 与负责人审批；同时 `bootstrap.sh` 自动安装本地 `pre-push` 钩子双保险。
- 依据：避免高频小改动反复开 PR 的心智负担，同时杜绝师弟误推 `main`。
- 复核：仓库转 Private 时需确认已开通 GitHub Pro/Student Pack 以保持服务端规则集生效。

## D7 温度保护：绝对 70℃ + 相对升温 15℃
- 结论：`max_temperature_c=70`、`max_temperature_rise_c=15`。
- 依据：本机空载读数就 37–45℃（静置 12 分钟不变），绝对阈值不可靠。
- 复核：确认传感器偏置量后。

## D8 接触判据：位置误差为主
- 结论：`contact_angle_error_rad=0.12` 主判据；电流绝对 300mA / 增量 250mA 辅助。
- 依据：空夹闭合本身 87–96mA、压桌面 190–221mA，纯电流会误判。
- 复核：夹不同刚度物体时微调。
