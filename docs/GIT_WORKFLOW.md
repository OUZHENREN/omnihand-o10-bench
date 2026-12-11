# Git 分支规范与每日交接打卡

## 分支规则
- `main`：受保护主分支，**禁止任何人直接 push**，仅由负责人在每周验收通过后通过 PR 合并。
- 个人开发分支（按角色固定，人员变动不用改分支名）：
  - `dev/primary-a`
  - `dev/primary-b`
  - `dev/backup`

## 代码上真机准入制
1. 新动作或新控制逻辑必须先在 `sim/`（MuJoCo）验证无自碰撞与反向限位问题；
   上真机前跑 `python3 sim/urdf_check.py`，确认官方 URDF 与真机限位表一致。
2. 真机控制必须经由 `core_sdk.safety_guard.SafeOmniHand` 下发指令，禁止绕过安全封装直接发极限位置。
3. 首次真机运行前：`python3 scripts/check_hardware.py` 只读自检通过，稳压电源硬件限流锁在 `1.50 A`。

## 每日离场交接打卡模板（13:00 / 18:00）
离场前依次完成：运行 `python3 scripts/open_pose.py` → 按稳压电源 `ON/OFF` 断电 → 拔下己方电脑端 USB 延长线 → `git push` → 群内发送：
```text
[交接打卡] 人员 / 时段 / 硬件状态（正常/异常） / 今日最新 Commit / 明日阻塞点
```
