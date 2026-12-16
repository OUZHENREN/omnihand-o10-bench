#!/usr/bin/env python3
"""项目管理台账：从 docs/manifest.yaml 生成 docs/index.md，并校验一致性。

用法：
    python3 scripts/doc_index.py --write    # 生成/更新 docs/index.md
    python3 scripts/doc_index.py --check    # CI：台账与文件不一致 / 有漏登记 → 退出码 1
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[1]
DOCS = REPO / "docs"
MANIFEST = DOCS / "manifest.yaml"
INDEX = DOCS / "index.md"

STATUS_ICON = {"done": "✅", "doing": "🚧", "pending": "⬜", "blocked": "⛔"}

HEADER = """# 项目总览（自动生成，不要手改）

> 本页由 `docs/manifest.yaml` 生成：`python3 scripts/doc_index.py --write`
> CI 会校验：漏登记 / 文件不存在 / 台账过期 → 直接失败。
> **新人先看 [开工手册](kickoff.md)。**

## 1. 现在到哪一步

"""


def load() -> dict:
    return yaml.safe_load(MANIFEST.read_text(encoding="utf-8")) or {}


def name_map(data: dict) -> dict[str, str]:
    return {p["id"]: p["name"] for p in data.get("people", [])}


def render(data: dict) -> str:
    names = name_map(data)
    out = [HEADER]

    out.append("| 阶段 | 内容 | 状态 | 说明 |")
    out.append("| :--- | :--- | :--- | :--- |")
    for s in data.get("stages", []):
        out.append(f"| {s['id']} | {s['name']} | {STATUS_ICON.get(s['status'], s['status'])} | {s.get('detail','')} |")
    out.append("")

    out.append("## 2. 谁负责什么\n")
    out.append("| 人 | 时间 | 主责 | 待办 |")
    out.append("| :--- | :--- | :--- | :--- |")
    for p in data.get("people", []):
        todo = ""
        if p["id"] != "lead":
            todo = f"[todos/{p['id']}.md](todos/{p['id']}.md)"
        else:
            todo = "[todos/lead.md](todos/lead.md)"
        out.append(f"| {p['name']} | {p['slot']} | {p['scope']} | {todo} |")
    out.append("")

    out.append("## 3. 文档台账（谁写、谁看、什么时候看）\n")
    out.append("| 文档 | 负责人 | 谁该看 | 什么时候看 | 备注 |")
    out.append("| :--- | :--- | :--- | :--- | :--- |")
    for d in data.get("docs", []):
        rel = d["path"]
        if rel.endswith("docs/index.md"):
            continue  # 本页自身不列
        target = rel[len("docs/"):] if rel.startswith("docs/") else rel
        aud = "、".join("所有人" if a == "all" else names.get(a, a) for a in d.get("audience", []))
        out.append(
            f"| [{d['title']}]({target}) | {names.get(d['owner'], d['owner'])} "
            f"| {aud} | {d.get('when','')} | {d.get('note','')} |"
        )
    out.append("")

    out.append("## 4. 脚本台账（按用途）\n")
    groups: dict[str, list[dict]] = {}
    for s in data.get("scripts", []):
        groups.setdefault(s.get("group", "其它"), []).append(s)
    for group, items in groups.items():
        out.append(f"**{group}**\n")
        out.append("| 脚本 | 作用 | 负责人 |")
        out.append("| :--- | :--- | :--- |")
        for s in items:
            out.append(f"| `{s['path']}` | {s['title']} | {names.get(s['owner'], s['owner'])} |")
        out.append("")

    out.append("## 5. 每日流程\n")
    out.append("```text\n"
               "09:00 站会 10 分钟 → 上机前 ./scripts/pre_demo_check.sh\n"
               "上午 高源真机（09:00–13:00） / 下午 冯连鹏真机（14:00–18:00）\n"
               "收工  python3 scripts/open_pose.py --yes → 断电 → git commit 存档 → 群里打卡\n"
               "       日志：有进展就追加 docs/worklogs/YYYY-MM/（一天一篇）→ 立刻 sync_obsidian.sh\n"
               "推送  本地 commit 随便存；远程只在“一块功能做完”时 git push origin dev/<名字>\n"
               "```\n")
    out.append("## 6. 关键决策（详见 [decisions.md](decisions.md)）\n")
    out.append("- 传输：**CAN-FD 1M/5M**（USB 只用于调试）\n"
               "- 控制：**stream 轨迹流送 50Hz**（46Hz 实测；旧的闭环写法不可用）\n"
               "- 力控：**官方混控在本机不生效** → 位置 + 电流监控 + 到限回退\n"
               "- 触觉：**标准版无触觉**（按压数据恒 0，数量接口不可信）\n"
               "- 语言：**继续 Python**（>100Hz 或 ROS2 实时节点再考虑 C++）\n")
    return "\n".join(out).rstrip() + "\n"


def check(data: dict, generated: str) -> int:
    problems: list[str] = []

    listed_docs = {d["path"] for d in data.get("docs", [])}
    for doc in sorted(DOCS.rglob("*.md")):
        rel = doc.relative_to(REPO).as_posix()
        if rel == "docs/index.md" or rel.startswith("docs/worklogs/"):
            continue
        if rel not in listed_docs:
            problems.append(f"文档未登记到 manifest：{rel}")

    listed_scripts = {s["path"] for s in data.get("scripts", [])}
    for folder in ("scripts", "sim", "print"):
        for f in sorted((REPO / folder).glob("*")):
            if f.suffix not in (".sh", ".py") or f.name.startswith("__"):
                continue
            rel = f.relative_to(REPO).as_posix()
            if rel not in listed_scripts:
                problems.append(f"脚本未登记到 manifest：{rel}")
    for f in sorted((REPO / "demos").rglob("*.py")):
        if f.name.startswith("__"):
            continue
        rel = f.relative_to(REPO).as_posix()
        if rel not in listed_scripts:
            problems.append(f"脚本未登记到 manifest：{rel}")

    for item in data.get("docs", []) + data.get("scripts", []):
        if not (REPO / item["path"]).exists():
            problems.append(f"manifest 里的文件不存在：{item['path']}")

    current = INDEX.read_text(encoding="utf-8") if INDEX.exists() else ""
    if current != generated:
        problems.append("docs/index.md 与 manifest 不一致（运行 --write 更新）")

    if problems:
        print("❌ 台账校验失败：", file=sys.stderr)
        for p in problems:
            print("   -", p, file=sys.stderr)
        return 1
    print("✅ 台账一致：文档/脚本全部登记，index.md 是最新的")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="项目台账生成与校验")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    data = load()
    generated = render(data)
    if args.write:
        INDEX.write_text(generated, encoding="utf-8")
        print(f"✅ 已生成 {INDEX.relative_to(REPO)}")
    if args.check:
        return check(data, generated)
    if not args.write:
        print(generated)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
