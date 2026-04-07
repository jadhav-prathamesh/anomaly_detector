import csv
from pathlib import Path

from anomaly_detector.features import FeatureRow


OUTPUT_COLUMNS = [
    "timestamp",
    "service",
    "response_time",
    "status_code",
    "request_rate",
    "error_rate",
    "spike_score",
    "anomaly_score",
    "severity",
    "label",
]


def print_detection_report(results: list[FeatureRow], heading: str = "Detection Results") -> None:
    anomalies = [row for row in results if row.label == "ANOMALY"]
    print(heading)
    print(f"Records analyzed: {len(results)}")
    print(f"Anomalies detected: {len(anomalies)}")
    print()

    if not anomalies:
        print("No anomalies detected.")
        print()
        return

    print(
        f"{'timestamp':19} {'service':14} {'resp_ms':>8} {'status':>6} "
        f"{'req_rate':>8} {'err_rate':>8} {'spike':>10} {'score':>8} {'severity':>8}"
    )
    for row in sorted(anomalies, key=lambda item: item.anomaly_score):
        print(
            f"{row.timestamp.strftime('%Y-%m-%d %H:%M:%S')} "
            f"{row.service[:14]:14} "
            f"{row.response_time:8.1f} "
            f"{row.status_code:6} "
            f"{row.request_rate:8.1f} "
            f"{row.error_rate:8.2f} "
            f"{row.spike_score:10.1f} "
            f"{row.anomaly_score:8.4f} "
            f"{row.severity:8}"
        )
    print()


def print_alerts(anomalies: list[FeatureRow]) -> None:
    high = [row for row in anomalies if row.severity == "HIGH"]
    for row in high:
        print(
            f"ALERT: HIGH severity anomaly at {row.timestamp} for {row.service} "
            f"(score={row.anomaly_score:.4f}, response_time={row.response_time}, "
            f"status={row.status_code})"
        )
    if high:
        print()


def save_anomalies(anomalies: list[FeatureRow], output_path: Path) -> None:
    if str(output_path.parent) not in {"", "."}:
        output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=OUTPUT_COLUMNS)
        writer.writeheader()
        for row in anomalies:
            writer.writerow(
                {
                    "timestamp": row.timestamp.isoformat(sep=" "),
                    "service": row.service,
                    "response_time": row.response_time,
                    "status_code": row.status_code,
                    "request_rate": row.request_rate,
                    "error_rate": round(row.error_rate, 4),
                    "spike_score": round(row.spike_score, 4),
                    "anomaly_score": round(row.anomaly_score, 6),
                    "severity": row.severity,
                    "label": row.label,
                }
            )
