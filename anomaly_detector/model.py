import pickle
from dataclasses import dataclass
from pathlib import Path

from sklearn.ensemble import IsolationForest
from sklearn.metrics import f1_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from anomaly_detector.features import FEATURE_COLUMNS, FeatureRow, feature_matrix


DEFAULT_MODEL_PATH = Path("anomaly_detector/models/model.pkl")


@dataclass(slots=True)
class ModelBundle:
    pipeline: Pipeline
    contamination: float
    feature_names: list[str]

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("wb") as handle:
            pickle.dump(self, handle)


def _build_pipeline(contamination: float) -> Pipeline:
    return Pipeline(
        steps=[
            ("scale", StandardScaler()),
            (
                "isolation_forest",
                IsolationForest(
                    contamination=contamination,
                    random_state=42,
                    n_estimators=200,
                ),
            ),
        ]
    )


def _choose_contamination(rows: list[FeatureRow], fallback: float) -> float:
    expected = [row.expected_anomaly.strip().lower() in {"1", "true", "yes"} for row in rows]
    if sum(expected) == 0:
        return fallback

    x = feature_matrix(rows)
    best_value = fallback
    best_score = -1.0
    for candidate in (0.05, 0.08, 0.10, 0.12, 0.15, 0.18, 0.20):
        pipeline = _build_pipeline(candidate)
        predicted = pipeline.fit_predict(x) == -1
        score = f1_score(expected, predicted, zero_division=0)
        if score > best_score:
            best_score = score
            best_value = candidate
    return best_value


def train_model(rows: list[FeatureRow], contamination: float) -> ModelBundle:
    tuned = _choose_contamination(rows, fallback=contamination)
    pipeline = _build_pipeline(tuned)
    pipeline.fit(feature_matrix(rows))
    return ModelBundle(pipeline=pipeline, contamination=tuned, feature_names=FEATURE_COLUMNS)


def load_model(path: Path) -> ModelBundle:
    if not path.exists() or not path.is_file():
        raise SystemExit(f"Model file not found: {path}. Run training first.")
    with path.open("rb") as handle:
        return pickle.load(handle)


def _score_to_severity(score: float) -> str:
    if score <= -0.68:
        return "HIGH"
    if score <= -0.58:
        return "MEDIUM"
    return "LOW"


def predict_anomalies(model_bundle: ModelBundle, rows: list[FeatureRow]) -> list[FeatureRow]:
    if not rows:
        return []

    matrix = feature_matrix(rows)
    predictions = model_bundle.pipeline.predict(matrix)
    scores = model_bundle.pipeline.score_samples(matrix)

    for row, prediction, score in zip(rows, predictions, scores, strict=True):
        row.anomaly_score = float(score)
        row.label = "ANOMALY" if prediction == -1 else "NORMAL"
        row.severity = _score_to_severity(row.anomaly_score) if row.label == "ANOMALY" else "INFO"
    return rows
