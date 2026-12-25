from pathlib import Path

import pytest

from anomaly_detector.parser import load_logs, parse_csv_logs, parse_raw_logs

DATA_DIR = Path(__file__).resolve().parent.parent / "anomaly_detector" / "data"


def test_parse_bundled_csv_and_respects_max_lines():
    all_rows = parse_csv_logs(DATA_DIR / "dataset.csv")
    assert len(all_rows) == 22
    limited = load_logs(DATA_DIR / "dataset.csv", max_lines=5)
    assert len(limited) == 5


def test_parse_raw_sample_stream_log():
    rows = parse_raw_logs(DATA_DIR / "sample_stream.log")
    assert len(rows) == 7
    assert any(r.status_code == 503 and r.response_time == 2200.0 for r in rows)
    # "after 30s" timeout line converts to 30000ms
    assert any(r.response_time == 30_000.0 and r.error_flag == 1 for r in rows)


def test_missing_required_csv_columns_exits(tmp_path):
    bad = tmp_path / "bad.csv"
    bad.write_text("foo,bar\n1,2\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        parse_csv_logs(bad)


def test_missing_file_exits(tmp_path):
    with pytest.raises(SystemExit):
        load_logs(tmp_path / "does_not_exist.csv")
