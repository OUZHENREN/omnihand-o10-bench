"""Demo 1 结果汇总脚本测试（用合成 CSV，不需要真机）。"""

from __future__ import annotations

import csv
from pathlib import Path

from demos.demo1_grasp.analyze_results import (
    is_grasp_record,
    load_rows,
    render_markdown,
    summarize,
)

HEADER = ["timestamp", "operator", "object", "pose", "speed_scale", "hold_s", "result", "notes"]


def make_csv(tmp_path: Path, rows: list[list[str]]) -> Path:
    path = tmp_path / "demo1_test.csv"
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(HEADER)
        writer.writerows(rows)
    return path


def test_summarize_counts_success_rate():
    rows = [
        {"object": "海绵块", "pose": "power", "result": "ok"},
        {"object": "海绵块", "pose": "power", "result": "failed"},
        {"object": "纸杯", "pose": "pinch", "result": "ok"},
    ]
    summary = summarize(rows)

    assert summary["total"] == 3
    assert summary["ok"] == 2
    assert summary["rate"] == 2 / 3
    assert summary["by_object"]["海绵块"] == {"total": 2, "ok": 1, "rate": 0.5}
    assert summary["by_object"]["纸杯"]["rate"] == 1.0
    assert summary["by_pose"]["power"]["total"] == 2


def test_summarize_empty_is_safe():
    summary = summarize([])
    assert summary["total"] == 0
    assert summary["rate"] == 0.0
    assert summary["by_object"] == {}


def test_load_rows_reads_utf8_bom_csv(tmp_path):
    path = make_csv(
        tmp_path,
        [["2026-12-20T10:00:00", "高源", "纸杯", "pinch", "1.0", "1.0", "ok", ""]],
    )
    # 模拟 Windows Excel 另存的 BOM
    path.write_bytes(b"\xef\xbb\xbf" + path.read_bytes())

    rows = load_rows([path])
    assert len(rows) == 1
    assert rows[0]["object"] == "纸杯"
    assert rows[0]["_file"] == path.name


def test_render_markdown_contains_key_numbers():
    summary = summarize([{"object": "海绵块", "pose": "power", "result": "ok"}])
    text = render_markdown(summary)
    assert "Demo 1 抓取记录汇总" in text
    assert "总次数：**1**" in text
    assert "海绵块" in text
    assert "100.0%" in text


def test_is_grasp_record_filters_out_calibration_csv(tmp_path):
    grasp = make_csv(tmp_path, [["t", "op", "纸杯", "pinch", "1", "1", "ok", ""]])
    assert is_grasp_record(grasp) is True

    calib = tmp_path / "grasp_calib_test.csv"
    calib.write_text("timestamp,object,pose,current_cmd_ma,peak_current_ma,mean_current_ma,angles_after,slipped,notes\n", encoding="utf-8")
    assert is_grasp_record(calib) is False
