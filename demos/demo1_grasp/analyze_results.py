"""Demo 1 抓取记录汇总：成功率统计 + 可选图表。

用法::

    python3 demos/demo1_grasp/analyze_results.py
    python3 demos/demo1_grasp/analyze_results.py --plot
    python3 demos/demo1_grasp/analyze_results.py --dir demos/demo1_grasp/results
"""

from __future__ import annotations

import argparse
import csv
import sys
from collections import defaultdict
from pathlib import Path

RESULTS_DIR = Path(__file__).resolve().parent / "results"


def load_rows(paths: list[Path]) -> list[dict]:
    rows: list[dict] = []
    for path in paths:
        with open(path, encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                row["_file"] = path.name
                rows.append(row)
    return rows


def is_grasp_record(path: Path) -> bool:
    """判断 CSV 是否是抓取记录（表头含 object/result）。

    结果目录里还会混有 grasp_calib_*/其它 CSV，若不加过滤会被当成失败样本，把成功率算错。
    """
    try:
        with open(path, encoding="utf-8-sig", newline="") as f:
            header = f.readline()
    except OSError:
        return False
    return "object" in header and "result" in header


def success(row: dict) -> bool:
    return str(row.get("result", "")).strip().lower() == "ok"


def summarize(rows: list[dict]) -> dict:
    """按 物体 / 姿态 统计次数与成功率。"""
    total = len(rows)
    ok_count = sum(1 for r in rows if success(r))

    by_object: dict[str, dict[str, int]] = defaultdict(lambda: {"total": 0, "ok": 0})
    by_pose: dict[str, dict[str, int]] = defaultdict(lambda: {"total": 0, "ok": 0})
    for row in rows:
        for bucket, key in ((by_object, row.get("object", "?")), (by_pose, row.get("pose", "?"))):
            bucket[key]["total"] += 1
            bucket[key]["ok"] += int(success(row))

    def rate(entry: dict[str, int]) -> float:
        return entry["ok"] / entry["total"] if entry["total"] else 0.0

    return {
        "total": total,
        "ok": ok_count,
        "rate": ok_count / total if total else 0.0,
        "by_object": {k: {**v, "rate": rate(v)} for k, v in sorted(by_object.items())},
        "by_pose": {k: {**v, "rate": rate(v)} for k, v in sorted(by_pose.items())},
    }


def render_markdown(summary: dict) -> str:
    lines = [
        "## Demo 1 抓取记录汇总",
        "",
        f"- 总次数：**{summary['total']}**",
        f"- 成功：**{summary['ok']}**",
        f"- 总成功率：**{summary['rate']:.1%}**",
        "",
        "### 按物体",
        "",
        "| 物体 | 次数 | 成功 | 成功率 |",
        "| :--- | ---: | ---: | ---: |",
    ]
    for name, entry in summary["by_object"].items():
        lines.append(f"| {name} | {entry['total']} | {entry['ok']} | {entry['rate']:.1%} |")

    lines += [
        "",
        "### 按姿态",
        "",
        "| 姿态 | 次数 | 成功 | 成功率 |",
        "| :--- | ---: | ---: | ---: |",
    ]
    for name, entry in summary["by_pose"].items():
        lines.append(f"| {name} | {entry['total']} | {entry['ok']} | {entry['rate']:.1%} |")
    return "\n".join(lines)


def plot(summary: dict, out: Path) -> None:
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError as exc:  # pragma: no cover
        raise SystemExit("需要 matplotlib：pip install matplotlib（或 pip install -e '.[sim]'）") from exc

    names = list(summary["by_object"])
    rates = [summary["by_object"][n]["rate"] * 100 for n in names]

    fig, ax = plt.subplots(figsize=(6, 4))
    bars = ax.bar(names, rates, color="#4c72b0")
    ax.set_ylabel("success rate (%)")
    ax.set_ylim(0, 105)
    ax.set_title(f"Demo 1 grasp success (n={summary['total']})")
    for bar, rate in zip(bars, rates, strict=True):
        ax.text(bar.get_x() + bar.get_width() / 2, rate + 2, f"{rate:.0f}%", ha="center", fontsize=9)
    fig.tight_layout()
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=150)
    print(f"[plot] {out}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Demo 1 结果汇总")
    parser.add_argument("--dir", default=str(RESULTS_DIR), help="CSV 目录")
    parser.add_argument("--plot", action="store_true", help="额外输出柱状图 PNG")
    parser.add_argument("--out", default=None, help="图表输出路径，默认同目录 success_rate.png")
    args = parser.parse_args()

    paths = [p for p in sorted(Path(args.dir).glob("*.csv")) if is_grasp_record(p)]
    if not paths:
        print(
            f"没有找到抓取记录 CSV（需含 object/result 列）：{args.dir}（先跑 grasp_demo.py --record）",
            file=sys.stderr,
        )
        return 1

    summary = summarize(load_rows(paths))
    print(render_markdown(summary))

    if args.plot:
        out = Path(args.out) if args.out else Path(args.dir) / "success_rate.png"
        plot(summary, out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
