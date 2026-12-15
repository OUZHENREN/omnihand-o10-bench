#!/usr/bin/env bash
# 把工作日志和几份规划文档同步到 Obsidian 库（轻量版）。
# 注意：Obsidian 不能直接打开 WSL 的 \\wsl.localhost 路径（UNC 无法监视，会报 EISDIR），
# 所以只把日志/规划镜像到 Windows 云盘 vault；仓库文档请直接用 VS Code 看。
# 用法：./scripts/sync_obsidian.sh [目标目录]
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VAULT="${1:-/mnt/h/我的云端硬盘/Obsidian_Vault/OY/Do be do be do/04-课题与项目/06_omnihand灵巧手开发}"

if [ ! -d "${VAULT}" ]; then
    echo "❌ 找不到 Obsidian 目录：${VAULT}" >&2
    echo "   请确认 H: 盘已挂载（/mnt/h），或把目标目录作为第一个参数传入。" >&2
    exit 1
fi

mkdir -p "${VAULT}/工作日志" "${VAULT}/规划"

echo "[1/3] 工作日志 → ${VAULT}/工作日志/"
(
    cd "${REPO_ROOT}/docs/worklogs"
    find . -type f -name '*.md' -print0 | while IFS= read -r -d '' src; do
        rel="${src#./}"
        dest="${VAULT}/工作日志/${rel}"
        mkdir -p "$(dirname "${dest}")"
        cp -f "${src}" "${dest}"
    done
)

echo "[2/3] 规划类文档 → ${VAULT}/规划/"
cp -f "${REPO_ROOT}/docs/demos.md"        "${VAULT}/规划/项目排期与Demo分工.md"
cp -f "${REPO_ROOT}/docs/readiness.md"    "${VAULT}/规划/上机就绪清单.md"
cp -f "${REPO_ROOT}/docs/GIT_WORKFLOW.md" "${VAULT}/规划/Git协作规范.md"
cp -f "${REPO_ROOT}/docs/todos/lead.md"       "${VAULT}/规划/负责人待办.md"
cp -f "${REPO_ROOT}/docs/first_power_on.md"  "${VAULT}/规划/首次上电与接线.md"
cp -f "${REPO_ROOT}/docs/sdk_install.md"     "${VAULT}/规划/官方SDK安装.md"

echo "[3/3] 生成索引 → ${VAULT}/00_索引.md"
cat > "${VAULT}/00_索引.md" <<'EOF'
# omnihand-o10-bench 项目日志

> 由仓库 `scripts/sync_obsidian.sh` 同步，以仓库为准。
> 仓库里的文档（README、docs/*.md）请直接用 VS Code 打开看，不往这里搬。

## 工作日志
- `工作日志/YYYY-MM/日期_WORKLOG_主题.md`

## 规划
- [项目排期与Demo分工](规划/项目排期与Demo分工.md)
- [上机就绪清单](规划/上机就绪清单.md)
- [Git协作规范](规划/Git协作规范.md)
- [负责人待办](规划/负责人待办.md)

## 常用命令
```bash
cd ~/omnihand-o10-bench
./scripts/sync_obsidian.sh         # 重新同步
python3 scripts/check_hardware.py  # 上机只读自检
```
EOF

echo "✅ 同步完成：$(date '+%Y-%m-%d %H:%M:%S')"
