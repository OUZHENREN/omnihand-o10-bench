#!/usr/bin/env python3
"""生成棋盘格标定板 PDF（精确尺寸，可直接打印）。

用法示例：
  python3 print/make_chessboard.py --inner-cols 9  --inner-rows 6  --square-mm 25 --paper A4
  python3 print/make_chessboard.py --inner-cols 15 --inner-rows 10 --square-mm 20 --paper A3

规则：方格数 = 内角点数 + 1；整个板子必须能放进所选纸张（横向），否则报错并给出建议。
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.backends.backend_pdf import PdfPages  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

MM = 1 / 25.4
PAPERS = {"A4": (297.0, 210.0), "A3": (420.0, 297.0)}


def main() -> int:
    ap = argparse.ArgumentParser(description="生成棋盘格标定板")
    ap.add_argument("--inner-cols", type=int, default=9)
    ap.add_argument("--inner-rows", type=int, default=6)
    ap.add_argument("--square-mm", type=float, default=25.0)
    ap.add_argument("--paper", choices=sorted(PAPERS), default="A4")
    ap.add_argument("--outdir", default="print")
    args = ap.parse_args()

    cols, rows = args.inner_cols + 1, args.inner_rows + 1
    bw, bh = cols * args.square_mm, rows * args.square_mm
    page_w, page_h = PAPERS[args.paper]
    usable_w, usable_h = page_w - 16, page_h - 34  # 下方要留约 30 mm 写说明与标尺
    if bw > usable_w or bh > usable_h:
        print(f"❌ {cols}×{rows} 格 × {args.square_mm} mm = {bw:.0f}×{bh:.0f} mm，"
              f"放不进 {args.paper} 横向（可用约 {usable_w:.0f}×{usable_h:.0f} mm）", file=sys.stderr)
        return 1

    x0 = (page_w - bw) / 2
    y0 = (page_h - bh) / 2 + 9

    def draw(ax):
        ax.set_xlim(0, page_w)
        ax.set_ylim(0, page_h)
        ax.set_aspect("equal")
        ax.axis("off")
        for r in range(rows):
            for c in range(cols):
                if (r + c) % 2 == 0:
                    ax.add_patch(Rectangle((x0 + c * args.square_mm, y0 + r * args.square_mm),
                                           args.square_mm, args.square_mm,
                                           facecolor="black", edgecolor="none"))
        ax.add_patch(Rectangle((x0, y0), bw, bh, fill=False, edgecolor="black", lw=0.3))
        ax.text(x0, y0 - 11,
                f"Calibration target: {args.inner_cols} x {args.inner_rows} inner corners, "
                f"{args.square_mm:g} mm squares", fontsize=8, va="top")
        ax.text(x0, y0 - 16.5,
                f"PRINT: {args.paper} LANDSCAPE, scale 100% / Actual size (no fit-to-page). "
                f"Check one square = {args.square_mm:g} mm.", fontsize=7, va="top")
        ax.text(x0, y0 - 21,
                f"OpenCV: --cols {args.inner_cols} --rows {args.inner_rows} --square {args.square_mm/1000:g}",
                fontsize=7, va="top")
        ax.plot([x0, x0 + 100], [y0 - 26, y0 - 26], color="black", lw=1.2)
        ax.text(x0 + 103, y0 - 27.5, "100 mm", fontsize=7, va="top")

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    stem = f"chessboard_{args.paper}_{args.inner_cols}x{args.inner_rows}_{args.square_mm:g}mm"
    pdf_path = outdir / f"{stem}.pdf"
    png_path = outdir / f"{stem}_preview.png"

    with PdfPages(pdf_path) as pdf:
        fig = plt.figure(figsize=(page_w * MM, page_h * MM))
        draw(fig.add_axes([0, 0, 1, 1]))
        pdf.savefig(fig, dpi=300)
        plt.close(fig)

    fig = plt.figure(figsize=(page_w * MM, page_h * MM), dpi=140)
    draw(fig.add_axes([0, 0, 1, 1]))
    fig.savefig(png_path, dpi=140, facecolor="white")
    plt.close(fig)

    print(f"✅ {pdf_path}  （{bw:.0f}×{bh:.0f} mm 板面，{args.paper} 横向）")
    print(f"   预览 {png_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
