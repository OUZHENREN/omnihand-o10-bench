#!/usr/bin/env python3
"""把 docs/safety_checklist.md 渲染成 A4 单页 PDF（勾选框 + 签字栏）。"""

from __future__ import annotations

import re
import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from matplotlib.backends.backend_pdf import PdfPages  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
SRC = REPO / "docs" / "safety_checklist.md"
OUT = REPO / "print" / "safety_checklist_A4.pdf"


def setup_font() -> None:
    for path in Path("~/.local/share/fonts").expanduser().glob("*.tt[cf]"):
        try:
            font_manager.fontManager.addfont(str(path))
        except Exception:
            pass
    names = {f.name for f in font_manager.fontManager.ttflist}
    for cand in ("WenQuanYi Micro Hei", "Noto Sans CJK SC", "Source Han Sans SC", "DejaVu Sans"):
        if cand in names:
            plt.rcParams["font.family"] = cand
            return


def clean(text: str) -> str:
    text = text.replace("**", "").replace("`", "")
    text = text.replace("℃", "°C").replace("≥", "≥")
    return text.strip()


def parse() -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    section = ""
    for line in SRC.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if s.startswith("## "):
            section = clean(s[3:])
            if "签字" in section:
                continue
            out.append(("h2", section))
        elif re.match(r"^- \[ \] ", s):
            out.append(("item", clean(s[6:])))
        elif s.startswith("|") and s.count("|") >= 3 and "签字" not in section:
            cells = [c.strip() for c in s.strip("|").split("|")]
            if len(cells) < 2 or set(cells[0]) <= set("-: ") or cells[0] in ("现象", "角色"):
                continue
            out.append(("row", clean(f"{cells[0]}：{cells[1]}")))
    return out


def main() -> int:
    setup_font()
    blocks = parse()
    W, H = 210 / 25.4, 297 / 25.4
    fig = plt.figure(figsize=(W, H))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 210)
    ax.set_ylim(0, 297)
    ax.axis("off")

    y = 285.0
    ax.text(105, y, "上机安全清单", ha="center", fontsize=19, fontweight="bold")
    y -= 8
    ax.text(105, y, "每场演示前逐项确认 · 未勾完不得上电", ha="center", fontsize=10.5, color="#444")
    y -= 7
    ax.plot([14, 196], [y, y], color="black", lw=0.9)
    y -= 8

    for kind, text in blocks:
        if kind == "h2":
            y -= 5
            ax.text(14, y, text, fontsize=13, fontweight="bold")
            ax.plot([14, 40], [y - 2.4, y - 2.4], color="black", lw=0.5)
            y -= 7.5
        elif kind == "item":
            ax.add_patch(Rectangle((14, y - 0.8), 3.6, 3.6, fill=False, lw=1.0))
            for line in textwrap.wrap(text, 42):
                ax.text(20.5, y, line, fontsize=10.6)
                y -= 5.2
            y -= 0.8
        else:  # row
            for line in textwrap.wrap(text, 46):
                ax.text(17, y, line, fontsize=9.8, color="#222")
                y -= 4.8

    y -= 6
    ax.plot([14, 196], [y + 4, y + 4], color="#999", lw=0.6)
    ax.text(14, y, "签字：操作人 ____________    日期 ____________    监护人 ____________",
            fontsize=10)
    y -= 5.6
    ax.text(14, y, "异常处理：通信全超时 → 查电流≈0.2 A、对调 CAN_H/L、重做线头；"
                   "失控 / 异响 / 冒烟 → 立刻断电。", fontsize=9, color="#333")
    y -= 4.6
    ax.text(14, y, "完整风险分析见 docs/safety_audit.md（23 项）。", fontsize=9, color="#333")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with PdfPages(OUT) as pdf:
        pdf.savefig(fig, dpi=300)
    fig.savefig(OUT.with_name(OUT.stem + "_preview.png"), dpi=110, facecolor="white")
    plt.close(fig)
    print(f"✅ {OUT.relative_to(REPO)}（条目 {sum(1 for k, _ in blocks if k == 'item')} 项）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
