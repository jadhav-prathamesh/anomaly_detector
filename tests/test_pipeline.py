from datetime import datetime
from pathlib import Path

import pytest

from anomaly_detector.alerts import save_anomalies
from anomaly_detector.features import FEATURE_COLUMNS, build_feature_rows, feature_matrix
from anomaly_detector.model import load_model, predict_anomalies, train_model
from anomaly_detector.parser import ParsedRecord, load_logs

DATA_DIR = Path(__file__).resolve().parent.parent / "anomaly_detector" / "data"


def test_build_feature_rows_handles_empty_input():
    assert build_feature_rows([]) == []


def test_build_feature_rows_computes_bucket_metrics():
    records = [
        ParsedRecord(datetime(2026, 4, 7, 10, 0, 10), "api", 100.0, 200, 0, "t"),
        ParsedRecord(datetime(2026, 4, 7, 10, 0, 20), "api", 500.0, 500, 1, "t"),
    ]
    rows = build_feature_rows(records)
    assert len(rows) == 2
    assert rows[0].request_rate == 2.0
    assert rows[0].error_rate == pytest.approx(0.5)
    assert rows[1].response_delta == pytest.approx(400.0)
    mat = feature_matrix(rows)
    assert mat.shape == (2, len(FEATURE_COLUMNS))


def test_train_save_load_predict_and_export(tmp_path):
    train_rows = build_feature_rows(load_logs(DATA_DIR / "dataset.csv"))
    bundle = train_model(train_rows, contamination=0.12)
    assert 0.05 <= bundle.contamination <= 0.20

    model_path = tmp_path / "model.pkl"
    bundle.save(model_path)
    loaded = load_model(model_path)

    stream_rows = build_feature_rows(load_logs(DATA_DIR / "sample_stream.log"))
    preds = predict_anomalies(loaded, stream_rows)
    assert len(preds) == len(stream_rows)
    assert all(p.label in {"NORMAL", "ANOMALY"} for p in preds)
    assert predict_anomalies(loaded, []) == []

    out_csv = tmp_path / "nested" / "anomalies.csv"
    anomalies = [p for p in preds if p.label == "ANOMALY"]
    save_anomalies(anomalies, out_csv)
    assert out_csv.exists()
    assert "anomaly_score" in out_csv.read_text(encoding="utf-8").splitlines()[0]


def test_load_missing_model_exits(tmp_path):
    with pytest.raises(SystemExit):
        load_model(tmp_path / "missing.pkl")
