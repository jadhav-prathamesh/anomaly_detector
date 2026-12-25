import csv
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


CSV_COLUMN_ALIASES = {
    "timestamp": ("timestamp", "time", "@timestamp"),
    "service": ("service", "component", "app"),
    "response_time": ("response_time", "response_time_ms", "latency_ms"),
    "status_code": ("status_code", "status", "http_status"),
    "error_flag": ("error_flag", "is_error"),
}

TIMESTAMP_RE = re.compile(r"(?P<timestamp>\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2})")
LEVEL_RE = re.compile(r"\b(INFO|WARN|WARNING|ERROR|CRITICAL|DEBUG|FATAL)\b", re.IGNORECASE)
OPENSTACK_RE = re.compile(
    r"^(?P<source>\S+)\s+"
    r"(?P<timestamp>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})\.\d+\s+"
    r"\d+\s+(?P<level>INFO|WARN|WARNING|ERROR|CRITICAL|DEBUG|FATAL)\s+"
    r"(?P<service>[\w.]+)"
    r".*?(?:status:\s*(?P<status>\d{3}))?"
    r".*?(?:time:\s*(?P<duration>[0-9.]+))?$",
    re.IGNORECASE,
)
HADOOP_RE = re.compile(
    r"^(?P<timestamp>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}),(?P<millis>\d+)\s+"
    r"(?P<level>INFO|WARN|WARNING|ERROR|CRITICAL|DEBUG|FATAL)\s+"
    r"\[[^\]]+\]\s+(?P<service>[\w.$]+):",
    re.IGNORECASE,
)
SERVICE_RE = re.compile(
    r"^\s*(?:\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}\s+)?"
    r"(?:INFO|WARN|WARNING|ERROR|CRITICAL|DEBUG|FATAL)\s+"
    r"(?P<service>[\w./:-]+)",
    re.IGNORECASE,
)
STATUS_RE = re.compile(r"(?:status|status_code|http_status)[=: ](?P<status>\d{3})", re.IGNORECASE)
RESPONSE_RE = re.compile(
    r"(?:response_time|latency|duration)[=: ](?P<value>\d+)(?P<unit>ms|s)?",
    re.IGNORECASE,
)
TIMEOUT_RE = re.compile(r"after (?P<seconds>\d+)s", re.IGNORECASE)


@dataclass(slots=True)
class ParsedRecord:
    timestamp: datetime
    service: str
    response_time: float
    status_code: int
    error_flag: int
    source: str
    raw_message: str = ""
    expected_anomaly: str = ""


def _resolve_column(columns: list[str], aliases: tuple[str, ...]) -> str | None:
    lowered = {column.lower(): column for column in columns}
    for alias in aliases:
        if alias.lower() in lowered:
            return lowered[alias.lower()]
    return None


def _parse_timestamp(value: str) -> datetime:
    value = value.strip()
    for fmt in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    raise ValueError(f"Unsupported timestamp format: {value}")


def parse_csv_logs(path: Path, max_lines: int | None = None) -> list[ParsedRecord]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        fieldnames = reader.fieldnames or []
        timestamp_col = _resolve_column(fieldnames, CSV_COLUMN_ALIASES["timestamp"])
        service_col = _resolve_column(fieldnames, CSV_COLUMN_ALIASES["service"])
        response_col = _resolve_column(fieldnames, CSV_COLUMN_ALIASES["response_time"])
        status_col = _resolve_column(fieldnames, CSV_COLUMN_ALIASES["status_code"])
        error_col = _resolve_column(fieldnames, CSV_COLUMN_ALIASES["error_flag"])

        if timestamp_col is None or response_col is None:
            raise SystemExit(
                "CSV input must include timestamp and response_time style columns."
            )

        rows: list[ParsedRecord] = []
        for index, row in enumerate(reader, start=1):
            try:
                timestamp = _parse_timestamp(row[timestamp_col])
            except ValueError:
                continue

            status_code = int(float(row[status_col])) if status_col and row.get(status_col) else 200
            if error_col and row.get(error_col) is not None:
                error_flag = 1 if str(row[error_col]).strip().lower() in {"1", "true", "yes"} else 0
            else:
                error_flag = 1 if status_code >= 500 else 0

            rows.append(
                ParsedRecord(
                    timestamp=timestamp,
                    service=row.get(service_col, "unknown") if service_col else "unknown",
                    response_time=float(row[response_col]),
                    status_code=status_code,
                    error_flag=error_flag,
                    source=path.name,
                    expected_anomaly=row.get("expected_anomaly", ""),
                )
            )
            if max_lines is not None and index >= max_lines:
                break

    if not rows:
        raise SystemExit(f"Input file is empty or unparseable: {path}")
    return rows


def _parse_raw_line(line: str, source_name: str) -> ParsedRecord | None:
    openstack_match = OPENSTACK_RE.match(line.strip())
    if openstack_match:
        level = openstack_match.group("level").upper().replace("WARNING", "WARN")
        status_code = int(openstack_match.group("status")) if openstack_match.group("status") else (
            500 if level in {"ERROR", "CRITICAL", "FATAL"} else 200
        )
        duration = float(openstack_match.group("duration")) * 1000 if openstack_match.group("duration") else 0.0
        return ParsedRecord(
            timestamp=_parse_timestamp(openstack_match.group("timestamp")),
            service=openstack_match.group("service"),
            response_time=duration,
            status_code=status_code,
            error_flag=1 if status_code >= 500 or level in {"ERROR", "CRITICAL", "FATAL"} else 0,
            source=source_name,
            raw_message=line.strip(),
        )

    hadoop_match = HADOOP_RE.match(line.strip())
    if hadoop_match:
        level = hadoop_match.group("level").upper().replace("WARNING", "WARN")
        status_code = 500 if level in {"ERROR", "CRITICAL", "FATAL"} else (429 if level == "WARN" else 200)
        return ParsedRecord(
            timestamp=_parse_timestamp(hadoop_match.group("timestamp")),
            service=hadoop_match.group("service"),
            response_time=0.0,
            status_code=status_code,
            error_flag=1 if status_code >= 500 else 0,
            source=source_name,
            raw_message=line.strip(),
        )

    timestamp_match = TIMESTAMP_RE.search(line)
    if not timestamp_match:
        return None

    level_match = LEVEL_RE.search(line)
    service_match = SERVICE_RE.search(line)
    status_match = STATUS_RE.search(line)
    response_match = RESPONSE_RE.search(line)
    timeout_match = TIMEOUT_RE.search(line)

    timestamp = _parse_timestamp(timestamp_match.group("timestamp"))
    level = (level_match.group(1).upper() if level_match else "INFO").replace("WARNING", "WARN")

    if response_match:
        value = float(response_match.group("value"))
        response_time = value * 1000 if response_match.group("unit") == "s" else value
    elif timeout_match:
        response_time = float(timeout_match.group("seconds")) * 1000
    else:
        response_time = 0.0

    if status_match:
        status_code = int(status_match.group("status"))
    elif level in {"ERROR", "CRITICAL", "FATAL"}:
        status_code = 500
    elif level == "WARN":
        status_code = 429
    else:
        status_code = 200

    return ParsedRecord(
        timestamp=timestamp,
        service=service_match.group("service") if service_match else "unknown",
        response_time=response_time,
        status_code=status_code,
        error_flag=1 if status_code >= 500 or level in {"ERROR", "CRITICAL", "FATAL"} else 0,
        source=source_name,
        raw_message=line.strip(),
    )


def parse_raw_logs(path: Path, max_lines: int | None = None) -> list[ParsedRecord]:
    rows: list[ParsedRecord] = []
    with path.open("r", encoding="utf-8", errors="replace") as handle:
        for index, line in enumerate(handle, start=1):
            parsed = _parse_raw_line(line, path.name)
            if parsed is not None:
                rows.append(parsed)
            if max_lines is not None and index >= max_lines:
                break

    if not rows:
        raise SystemExit(f"No parseable raw log entries found in: {path}")
    return rows


def load_logs(path: Path, max_lines: int | None = None) -> list[ParsedRecord]:
    if not path.exists() or not path.is_file():
        raise SystemExit(f"Input file not found: {path}")
    if path.suffix.lower() == ".csv":
        return parse_csv_logs(path, max_lines=max_lines)
    return parse_raw_logs(path, max_lines=max_lines)
