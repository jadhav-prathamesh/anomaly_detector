from dataclasses import dataclass
from datetime import datetime

import numpy as np

from anomaly_detector.parser import ParsedRecord


FEATURE_COLUMNS = [
    "response_time",
    "status_code",
    "error_flag",
    "request_rate",
    "error_rate",
    "rolling_response_avg",
    "response_delta",
    "status_5xx_count",
    "spike_score",
]
WINDOW_SIZE = 5


@dataclass(slots=True)
class FeatureRow:
    timestamp: datetime
    service: str
    response_time: float
    status_code: int
    error_flag: int
    request_rate: float
    error_rate: float
    rolling_response_avg: float
    response_delta: float
    status_5xx_count: float
    spike_score: float
    source: str
    raw_message: str = ""
    expected_anomaly: str = ""
    anomaly_score: float = 0.0
    label: str = "NORMAL"
    severity: str = "INFO"

    def feature_vector(self) -> list[float]:
        return [
            self.response_time,
            float(self.status_code),
            float(self.error_flag),
            self.request_rate,
            self.error_rate,
            self.rolling_response_avg,
            self.response_delta,
            self.status_5xx_count,
            self.spike_score,
        ]


def build_feature_rows(records: list[ParsedRecord]) -> list[FeatureRow]:
    ordered = sorted(records, key=lambda item: item.timestamp)
    if not ordered:
        return []

    bucket_counts: dict[datetime, int] = {}
    bucket_error_counts: dict[datetime, int] = {}
    bucket_5xx_counts: dict[datetime, int] = {}

    for record in ordered:
        minute_bucket = record.timestamp.replace(second=0, microsecond=0)
        bucket_counts[minute_bucket] = bucket_counts.get(minute_bucket, 0) + 1
        bucket_error_counts[minute_bucket] = bucket_error_counts.get(minute_bucket, 0) + record.error_flag
        bucket_5xx_counts[minute_bucket] = bucket_5xx_counts.get(minute_bucket, 0) + (
            1 if record.status_code >= 500 else 0
        )

    rows: list[FeatureRow] = []
    previous_response = ordered[0].response_time
    window: list[float] = []

    for record in ordered:
        minute_bucket = record.timestamp.replace(second=0, microsecond=0)
        window.append(record.response_time)
        window = window[-WINDOW_SIZE:]
        rolling_response_avg = float(np.mean(window))
        response_delta = abs(record.response_time - previous_response)
        previous_response = record.response_time
        request_rate = float(bucket_counts[minute_bucket])
        error_rate = bucket_error_counts[minute_bucket] / bucket_counts[minute_bucket]
        status_5xx_count = float(bucket_5xx_counts[minute_bucket])
        spike_score = abs(record.response_time - rolling_response_avg) + response_delta + (error_rate * 1000)

        rows.append(
            FeatureRow(
                timestamp=record.timestamp,
                service=record.service,
                response_time=record.response_time,
                status_code=record.status_code,
                error_flag=record.error_flag,
                request_rate=request_rate,
                error_rate=error_rate,
                rolling_response_avg=rolling_response_avg,
                response_delta=response_delta,
                status_5xx_count=status_5xx_count,
                spike_score=spike_score,
                source=record.source,
                raw_message=record.raw_message,
                expected_anomaly=record.expected_anomaly,
            )
        )
    return rows


def feature_matrix(rows: list[FeatureRow]) -> np.ndarray:
    return np.array([row.feature_vector() for row in rows], dtype=float)
