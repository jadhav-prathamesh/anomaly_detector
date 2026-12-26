<div align="center">

<img src="assets/banner.svg" width="100%" alt="Log Anomaly Detector Banner"/>

<br/>

<img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=22&pause=1000&color=F59E0B&center=true&vCenter=true&width=680&height=44&lines=Unlabeled%20Logs%20-%3E%209%20Rolling%20%26%20Bucket%20Features;StandardScaler%20%2B%20IsolationForest%20%28200%20Trees%29;CSV%2C%20OpenStack%2C%20Hadoop%20%26%20Streaming%20Mode" alt="Log Anomaly Detector Typing Animation"/>

<br/>

[![CI](https://github.com/jadhav-prathamesh/anomaly_detector/actions/workflows/ci.yml/badge.svg?style=for-the-badge)](https://github.com/jadhav-prathamesh/anomaly_detector/actions/workflows/ci.yml)
[![Tests](https://img.shields.io/badge/tests-8%20passing-10b981?style=for-the-badge&logo=pytest&logoColor=white)](tests/)
[![Explore the diagram](https://img.shields.io/badge/Explore%20the%20diagram-GitDiagram-6d28d9?style=for-the-badge&logo=mermaid&logoColor=white)](https://gitdiagram.com/jadhav-prathamesh/anomaly_detector)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](pyproject.toml)
[![scikit-learn](https://img.shields.io/badge/Isolation%20Forest-scikit--learn-F7931E?style=for-the-badge&logo=scikitlearn&logoColor=white)](anomaly_detector/model.py)
[![License](https://img.shields.io/badge/License-Apache%202.0-f59e0b?style=for-the-badge)](LICENSE)

<br/>

**Lightweight unsupervised anomaly detection for operational logs — supports structured CSV, raw application logs (including OpenStack/Hadoop patterns), chunked streaming mode, severity alerts, and CSV export.**

[📐 **Architecture**](#-architecture) &nbsp;·&nbsp;
[⚙️ **Quick Start**](#-quick-start) &nbsp;·&nbsp;
[📊 **Verified Output**](#-verified-cli-output) &nbsp;·&nbsp;
[🔧 **Options**](#-cli-options--configuration) &nbsp;·&nbsp;
[⚠️ **Limitations**](#-limitations)

</div>

---

## 🎯 The Problem

Operational incidents rarely come with pre-labeled training data. Threshold alerts miss subtle combinations of latency spikes, error bursts, and request-rate changes. This CLI tool extracts **9 rolling operational features** from CSV or raw logs, fits a **StandardScaler + Isolation Forest** pipeline, assigns `HIGH` / `MEDIUM` / `LOW` severities, and writes scored anomalies to CSV.

---

## 📐 Architecture

```mermaid
flowchart LR
    classDef input fill:#334155,stroke:#94a3b8,color:#ffffff,stroke-width:1.5px
    classDef proc fill:#1d4ed8,stroke:#93c5fd,color:#ffffff,stroke-width:1.5px
    classDef model fill:#b45309,stroke:#fcd34d,color:#ffffff,stroke-width:2px
    classDef out fill:#047857,stroke:#6ee7b7,color:#ffffff,stroke-width:1.5px

    In["CSV / Raw Logs<br/>(incl. OpenStack, Hadoop)"]:::input
    Parse["parser.py<br/>load_logs() + max_lines"]:::proc
    Feat["features.py<br/>9 minute-bucket &amp;<br/>rolling window features"]:::proc
    Model["model.py<br/>StandardScaler +<br/>IsolationForest (200 trees)"]:::model
    Alert["alerts.py<br/>Report + HIGH alerts<br/>+ CSV export"]:::out

    In --> Parse --> Feat --> Model --> Alert
```

### Extracted Features (`FEATURE_COLUMNS`)
`response_time`, `status_code`, `error_flag`, `request_rate`, `error_rate`, `rolling_response_avg` *(window = 5)*, `response_delta`, `status_5xx_count`, `spike_score`.

---

## ⚙️ Quick Start

```bash
git clone https://github.com/jadhav-prathamesh/anomaly_detector.git
cd anomaly_detector

python -m venv .venv
source .venv/bin/activate          # Windows: .\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"

# 1. Train on bundled CSV (22 records)
python main.py --train --model-path anomaly_detector/models/model.pkl

# 2. Score raw logs in streaming chunks
python main.py --detect anomaly_detector/data/sample_stream.log --stream --chunk-size 4 --output anomalies.csv

# 3. Run unit tests
python -m pytest tests/ -v
```

### Run with Docker *(optional)*

```bash
docker build -t anomaly-detector .
docker run --rm anomaly-detector --train --model-path /tmp/model.pkl
```

> *Note:* Docker is not installed on the authoring machine, so verify `docker build` in a Docker-enabled environment.

---

## 📊 Verified CLI Output

Output from running `--train` on `anomaly_detector/data/dataset.csv` and `--detect --stream --chunk-size 4` on `anomaly_detector/data/sample_stream.log`:

```text
Training complete: 22 records processed
Selected contamination: 0.100

Chunk 1 — Records analyzed: 4 | Anomalies detected: 1
  2026-04-07 11:00:17 worker      1400.0ms  500  score=-0.6803  HIGH

Chunk 2 — Records analyzed: 3 | Anomalies detected: 3
  2026-04-07 11:00:22 payments   30000.0ms  500  score=-0.6915  HIGH
  2026-04-07 11:00:36 api-gateway 2200.0ms  503  score=-0.6915  HIGH
  2026-04-07 11:00:29 auth         121.0ms  200  score=-0.6499  MEDIUM
```

---

## 🔧 CLI Options & Configuration

No API keys or `.env` files are required (optional `--train-kaggle` / `--detect-kaggle` requires installing the `kaggle` extra and Kaggle credentials).

| Flag | Default | Purpose |
| :--- | :--- | :--- |
| `--train` | `false` | Train and save a new Isolation Forest `ModelBundle` |
| `--detect [PATH]` | `dataset.csv` | Score CSV or raw log file |
| `--input PATH` | `dataset.csv` | Training file path for `--train` |
| `--model-path PATH` | `anomaly_detector/models/model.pkl` | Saved model pickle path |
| `--output PATH` | `anomalies.csv` | Output CSV for detected anomalies |
| `--contamination FLOAT` | `0.12` | Fallback contamination (auto-tuned when labels exist) |
| `--stream` / `--chunk-size N` | `false` / `5` | Chunked scoring simulation |
| `--max-lines N` | `None` | Optional cap on lines parsed (CSV & raw logs) |
| `--train-kaggle` / `--detect-kaggle` | `false` | Optional Kaggle dataset download workflow |

---

## 📂 Project Structure

```text
.
├── .github/workflows/ci.yml        # pytest + CLI train/detect smoke test (Python 3.12)
├── anomaly_detector/
│   ├── data/
│   │   ├── dataset.csv             # Bundled synthetic training CSV (22 rows)
│   │   └── sample_stream.log       # Bundled raw log sample (7 lines)
│   ├── alerts.py                   # Console reports, HIGH alerts & CSV export
│   ├── features.py                 # 9 rolling / minute-bucket feature builders
│   ├── kaggle_data.py              # Optional Kaggle download helper
│   ├── main.py                     # CLI argument parsing & orchestration
│   ├── model.py                    # StandardScaler + IsolationForest pipeline
│   └── parser.py                   # CSV, generic, OpenStack & Hadoop log parser
├── tests/
│   ├── test_parser.py              # CSV aliases, max_lines, raw logs & error paths
│   └── test_pipeline.py            # Feature buckets, train/save/load/predict & alerts
├── main.py                         # Root entrypoint wrapper
├── Dockerfile
├── pyproject.toml                  # Standard setuptools.build_meta packaging
└── LICENSE                         # Apache 2.0
```

---

## ⚠️ Limitations

- **Tiny bundled dataset (`22` CSV rows, `7` log lines):** Included strictly for quick local verification — real deployments should train on substantially larger normal-traffic windows.
- **Cross-record delta carry-over:** Because `response_delta = |t_i - t_{i-1}|` is computed globally across sorted records, a healthy line immediately after a `30s` timeout spike (e.g., `auth 121ms 200` above) inherits a large delta and can be flagged as `MEDIUM`.
- **Optional Kaggle workflow:** Not exercised in CI (requires `kagglehub` extra and network/credentials).

---

<div align="center">

Built by [Prathamesh Jadhav](https://github.com/jadhav-prathamesh) · [LinkedIn](https://www.linkedin.com/in/prathmesh--jadhav) · [Apache 2.0 License](LICENSE)

<sub><em>Train on normal traffic · surface latency & 5xx outliers fast.</em></sub>

</div>
