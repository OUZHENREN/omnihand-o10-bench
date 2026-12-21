#!/usr/bin/env python3
"""检查工作日志结构，防"越写越乱"。

规则（对应 AGENTS.md §6）：
1. 一天一篇：docs/worklogs/YYYY-MM/ 下同一天只能有一个 _WORKLOG_ 文件；
2. 每篇只能有一个「时间线」小节；
3. 小节标题不得重复（例如出现两个「验证」）；
4. 小节总数 ≤ 20，单篇 ≤ 300 行；
5. 「分节详情」中的时间段必须递增（允许并列）。

用法：python3 scripts/worklog_check.py [文件...]      # 不给文件则检查全部
"""

from __future__ import annotations

import re
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ROOT = REPO / "docs" / "worklogs"
TIME = re.compile(r"(\d{1,2}):(\d{2})")


def norm(title: str) -> str:
    """去掉序号/时间段，得到小节语义名，用于查重。"""
    t = re.sub(r"^\s*[0-9一二三四五六七八九十]+[.、]\s*", "", title)
    t = re.sub(r"[（(][^）)]*[）)]", "", t)
    t = TIME.sub("", t)
    return t.strip(" —-·:：")


def check(path: Path) -> list[str]:
    errs: list[str] = []
    lines = path.read_text(encoding="utf-8").splitlines()
    heads = [ln[3:].strip() for ln in lines if ln.startswith("## ")]

    if not heads:
        return [f"{path.name}: 没有二级标题"]

    timeline = [h for h in heads if "时间线" in h]
    if len(timeline) > 1:
        errs.append(f"「时间线」出现 {len(timeline)} 次（只能 1 个）")

    dup = [t for t, n in Counter(norm(h) for h in heads).items() if n > 1 and t]
    if dup:
        errs.append("小节重复：" + "、".join(dup))

    if len(heads) > 20:
        errs.append(f"小节 {len(heads)} 个（>20，说明堆得太多，考虑合并）")
    if len(lines) > 300:
        errs.append(f"行数 {len(lines)}（>300）")

    # 时间段递增（找形如 "## 3. 13:15–13:30 xxx" 的小节）
    last = -1
    for h in heads:
        m = TIME.search(h)
        if not m:
            continue
        cur = int(m.group(1)) * 60 + int(m.group(2))
        if cur < last:
            errs.append(f"时间倒序：「{h}」")
        last = max(last, cur)
    return errs


def main() -> int:
    files = [Path(a) for a in sys.argv[1:]] or sorted(ROOT.rglob("*_WORKLOG*.md"))
    problems: list[str] = []

    seen: dict[str, Path] = {}
    for f in files:
        m = re.match(r"(\d{4}-\d{2}-\d{2})_", f.name)
        if m:
            if m.group(1) in seen and seen[m.group(1)] != f:
                problems.append(f"{m.group(1)} 有多篇日志：{seen[m.group(1)].name} / {f.name}")
            seen[m.group(1)] = f
        for e in check(f):
            problems.append(f"{f.relative_to(REPO)}: {e}")

    if problems:
        print("❌ 工作日志结构有问题：", file=sys.stderr)
        for p in problems:
            print("   -", p, file=sys.stderr)
        return 1
    print(f"✅ 工作日志结构正常（{len(files)} 篇）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
