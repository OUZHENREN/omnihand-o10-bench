#!/usr/bin/env bash
# 把工作日志和几份规划文档同步到 Obsidian 库。
# Obsidian 不能直接打开 WSL 的 \\wsl.localhost 路径（UNC 无法监视），所以只镜像到 Windows 云盘。
# /mnt/h 挂载失效时自动走 Windows 侧 PowerShell 兜底（逐文件重试 + 校验）。
# 用法：./scripts/sync_obsidian.sh [目标目录]
set -uo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VAULT="${1:-${OMNIHAND_OBSIDIAN_VAULT:-}}"
if [ -z "${VAULT}" ]; then
    echo "❌ 未指定 Obsidian 目标目录（或 OMNIHAND_OBSIDIAN_VAULT 未设置）" >&2
    exit 2
fi

PS="${PS:-/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe}"

emit_index() {
    cat <<'IDXEOF'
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
IDXEOF
}

# 要同步的 (源, 目标相对路径) 列表
collect_pairs() {
    ( cd "${REPO_ROOT}/docs/worklogs"; find . -type f -name '*.md' -print0 |
      while IFS= read -r -d '' f; do printf '%s\t%s\n' "${REPO_ROOT}/docs/worklogs/${f#./}" "工作日志/${f#./}"; done )
    printf '%s\t%s\n' "${REPO_ROOT}/docs/demos.md"        "规划/项目排期与Demo分工.md"
    printf '%s\t%s\n' "${REPO_ROOT}/docs/readiness.md"    "规划/上机就绪清单.md"
    printf '%s\t%s\n' "${REPO_ROOT}/docs/GIT_WORKFLOW.md" "规划/Git协作规范.md"
    printf '%s\t%s\n' "${REPO_ROOT}/docs/todos/lead.md"   "规划/负责人待办.md"
    printf '%s\t%s\n' "${REPO_ROOT}/docs/first_power_on.md" "规划/首次上电与接线.md"
    printf '%s\t%s\n' "${REPO_ROOT}/docs/sdk_install.md"  "规划/官方SDK安装.md"
}

if [ -d "${VAULT}" ]; then
    mkdir -p "${VAULT}/工作日志" "${VAULT}/规划"
    echo "[1/3] 工作日志 → ${VAULT}/工作日志/"
    collect_pairs | while IFS=$'\t' read -r src dst; do
        mkdir -p "$(dirname "${VAULT}/${dst}")"
        cp -f "${src}" "${VAULT}/${dst}" || echo "  ❌ ${dst}" >&2
    done
    echo "[2/3] 规划类文档 → ${VAULT}/规划/"
    echo "[3/3] 生成索引 → ${VAULT}/00_索引.md"
    emit_index > "${VAULT}/00_索引.md"
    echo "✅ 同步完成：$(date '+%Y-%m-%d %H:%M:%S')"
    exit 0
fi

# ---- Windows 兜底（/mnt/h 挂载不可用）----
if [[ ! "${VAULT}" =~ ^/mnt/([a-zA-Z])/(.*)$ ]] || [ ! -x "${PS}" ]; then
    echo "❌ 目标不存在且无法走 Windows 兜底：${VAULT}" >&2
    exit 1
fi
DRIVE="${BASH_REMATCH[1]^}"
SUBPATH="${BASH_REMATCH[2]}"
WIN="${DRIVE}:\\${SUBPATH//\//\\}"
echo "⚠️ ${VAULT} 挂载不可用 → 改用 Windows 写入：${WIN}"

copy_win_once() {
    local src="$1" dst="$2" out
    out="$("${PS}" -NoProfile -Command "
        [Console]::OutputEncoding=[Text.Encoding]::UTF8
        \$d='${WIN}\\${dst//\//\\}'
        New-Item -ItemType Directory -Force -Path (Split-Path -Parent \$d) | Out-Null
        Copy-Item -LiteralPath '$(wslpath -w "${src}")' -Destination \$d -Force -ErrorAction Stop
        if (Test-Path -LiteralPath \$d) { 'OK' } else { 'FAIL' }
    " 2>&1 < /dev/null)"
    [[ "${out}" == *OK* ]]
}

FAILED=0
copy_win_retry() {
    local src="$1" dst="$2" i
    for i in 1 2 3; do
        if copy_win_once "${src}" "${dst}"; then return 0; fi
        sleep 1
    done
    return 1
}

sync_group() {
    local prefix="$1" src dst
    while IFS=$'\t' read -r src dst; do
        [[ "${dst}" == "${prefix}"* ]] || continue
        if copy_win_retry "${src}" "${dst}"; then
            echo "  ✅ ${dst}"
        else
            echo "  ❌ ${dst}" >&2
            FAILED=$((FAILED + 1))
        fi
    done < <(collect_pairs)
}

echo "[1/3] 工作日志 → ${WIN}\\工作日志\\"
sync_group "工作日志/"
echo "[2/3] 规划类文档 → ${WIN}\\规划\\"
sync_group "规划/"

echo "[3/3] 生成索引"
IDX_TMP="$(mktemp -t obsidx.XXXXXX.md)"
emit_index > "${IDX_TMP}"
if copy_win_retry "${IDX_TMP}" "00_索引.md"; then echo "  ✅ 00_索引.md"; else echo "  ❌ 00_索引.md" >&2; FAILED=$((FAILED + 1)); fi
rm -f "${IDX_TMP}"

if [ "${FAILED}" -gt 0 ]; then
    echo "⚠️ 完成，但有 ${FAILED} 个文件失败（再跑一次通常能过）：$(date '+%F %T')" >&2
    exit 3
fi
echo "✅ 同步完成：$(date '+%Y-%m-%d %H:%M:%S')"
