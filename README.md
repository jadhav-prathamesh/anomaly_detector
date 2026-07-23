<div align="center">
  <h1>📊 AI-Based Log Anomaly Detection System</h1>
  <p><strong>Lightweight Anomaly Detection for Operational Logs</strong></p>
  <p><em>Train on normal traffic. Detect outliers instantly. No labels required.</em></p>

  <p>
    <a href="#-highlights"><strong>Highlights</strong></a> •
    <a href="#-quick-start"><strong>Quick Start</strong></a> •
    <a href="#-architecture"><strong>Architecture</strong></a> •
    <a href="#-usage"><strong>Usage</strong></a> •
    <a href="#-model-design"><strong>Model</strong></a>
  </p>

  <p>
    <img src="https://img.shields.io/badge/python-3.10%2B-blue" alt="Python 3.10+">
    <img src="https://img.shields.io/badge/license-Apache%202.0-green" alt="Apache 2.0">
    <img src="https://img.shields.io/badge/model-Isolation%20Forest-orange" alt="Isolation Forest">
    <img src="https://img.shields.io/badge/input-CSV%20%7C%20Raw%20Logs-brightgreen" alt="CSV | Raw Logs">
    <img src="https://img.shields.io/badge/output-CLI%20%7C%20CSV-blueviolet" alt="CLI | CSV">
    <img src="https://img.shields.io/badge/PRs-welcome-important" alt="PRs welcome">
  </p>
</div>

---

## 💡 Why This Project?

**Every production system generates logs — but most anomaly detection solutions are either too academic or too infrastructure-heavy for local experimentation.**

This project bridges the gap: a clean, modular, production-ready anomaly detection pipeline built on `IsolationForest` that you can run on your laptop, understand fully, and extend for real DevOps and monitoring use cases.

### The Problem

- **Log volume is overwhelming.** Engineers can't manually identify unusual patterns in thousands of log lines per minute.
- **Labeled data is rare.** Most anomaly detection requires labeled training data. This system uses unsupervised learning.
- **Existing solutions are heavy.** ELK, Datadog, and Splunk are great — but they're complex, expensive, or cloud-dependent.
- **Experimentation is hard.** Most tutorials use toy datasets that don't reflect real operational patterns.

### The Solution

A lightweight, unsupervised anomaly detector that:

1. **Parses** CSV datasets and raw `.log` files (including OpenStack and Hadoop formats)
2. **Extracts** meaningful features — response times, error rates, request rates, spike scores
3. **Trains** an Isolation Forest model with automatic contamination tuning
4. **Detects** anomalies in streaming or batch mode
5. **Exports** structured results to CSV

---

## ✨ Highlights

- 🤖 **Unsupervised learning** — no labeled data required, works out of the box
- 📂 **Multi-format parsing** — CSV, raw logs, OpenStack, Hadoop, generic application logs
- 📈 **Rich feature engineering** — 9 features per record including rolling averages, spike scores, error rates
- ⚡ **Streaming detection** — process logs in chunks for near-real-time scoring
- 🎯 **Auto-contamination tuning** — finds optimal threshold using F1 score when labels exist
- 📊 **Severity scoring** — HIGH / MEDIUM / LOW severity based on anomaly score
- 🔌 **Kaggle integration** — optional helper for OpenStack log datasets
- 📁 **CSV export** — structured anomaly reports for downstream analysis

---

## 🚀 Quick Start

### Prerequisites

- **Python 3.10+** — [Download](https://www.python.org/downloads/)
- **scikit-learn** — `python -m pip install scikit-learn`

### Get Started in 30 Seconds

```bash
# Clone and install
git clone https://github.com/jadhav-prathamesh/anomaly_detector.git
cd anomaly_detector
python -m pip install scikit-learn

# Run detection on bundled sample dataset
python -m anomaly_detector --detect anomaly_detector/data/dataset.csv
```

### Expected Output

```text
Detection Results
Records analyzed: 250
Anomalies detected: 4

timestamp            service        resp_ms  status req_rate err_rate      spike    score severity
2026-03-15 14:23:45  api-gateway      2450.0    500     45.0     0.60    12345.6 -0.7124    HIGH
2026-03-15 14:45:12  payment-svc      3200.0    503     38.0     0.55    15200.3 -0.7345    HIGH
...
```

---

## 🏗️ Architecture

```
                    ┌─────────────────────────────────────┐
                    │          Input Sources               │
                    │  ┌────────┐ ┌──────────┐ ┌────────┐ │
                    │  │  CSV   │ │ Raw Logs │ │Kaggle  │ │
                    │  │ Dataset│ │ (.log)   │ │Dataset │ │
                    │  └────┬───┘ └────┬─────┘ └────┬───┘ │
                    └───────┼──────────┼────────────┼──────┘
                            │          │            │
                    ┌───────▼──────────▼────────────▼──────┐
                    │         Parser Layer                 │
                    │  ┌────────┐ ┌──────────┐ ┌────────┐ │
                    │  │  CSV   │ │ OpenStack│ │ Hadoop │ │
                    │  │ Parser │ │  Parser  │ │ Parser │ │
                    │  └────────┘ └──────────┘ └────────┘ │
                    └────────────────┬─────────────────────┘
                                     │
                    ┌────────────────▼─────────────────────┐
                    │      Feature Engineering             │
                    │  • response_time    • status_code    │
                    │  • error_flag       • request_rate   │
                    │  • error_rate       • rolling_avg    │
                    │  • response_delta   • 5xx_count      │
                    │  • spike_score                       │
                    └────────────────┬─────────────────────┘
                                     │
                    ┌────────────────▼─────────────────────┐
                    │   Isolation Forest Pipeline          │
                    │  ┌────────────────────────────────┐  │
                    │  │ StandardScaler → IsolationForest│  │
                    │  │  (contamination: auto-tuned)    │  │
                    │  └────────────────────────────────┘  │
                    └────────────────┬─────────────────────┘
                                     │
                    ┌────────────────▼─────────────────────┐
                    │      Output Layer                    │
                    │  ┌────────┐ ┌────────┐ ┌──────────┐ │
                    │  │ CLI    │ │ CSV    │ │ Alerts   │ │
                    │  │ Report │ │ Export │ │ (HIGH)   │ │
                    │  └────────┘ └────────┘ └──────────┘ │
                    └─────────────────────────────────────┘
```

---

## 📖 Usage

### 🔹 Train a Model

```bash
# Train on bundled sample dataset
python -m anomaly_detector --train --input anomaly_detector/data/dataset.csv

# Train with custom contamination
python -m anomaly_detector --train --input data.csv --contamination 0.08
```

### 🔹 Detect Anomalies

```bash
# Detect on bundled dataset
python -m anomaly_detector --detect anomaly_detector/data/dataset.csv

# Detect on raw logs in streaming mode
python -m anomaly_detector --detect anomaly_detector/data/sample_stream.log --stream --chunk-size 3

# Save results to custom path
python -m anomaly_detector --detect data.log --output results.csv
```

### 🔹 Kaggle OpenStack Workflow

```bash
# Train on OpenStack normal logs
python -m anomaly_detector --train-kaggle --kaggle-source openstack --kaggle-max-lines 4000

# Detect anomalies on OpenStack abnormal logs
python -m anomaly_detector --detect-kaggle --kaggle-source openstack --kaggle-max-lines 3000 --stream --chunk-size 500
```

### 🔹 Package Mode

```bash
# Use the package directly
python -m anomaly_detector --detect anomaly_detector/data/dataset.csv
```

---

## 🧠 Model Design

The detector uses **Isolation Forest** with `StandardScaler` in a small pipeline:

### Why Isolation Forest?

- **Fast** — linear time complexity, ideal for baseline anomaly detection
- **Unsupervised** — no labeled data required
- **Lightweight** — runs locally, no GPU needed
- **Interpretable** — anomaly scores map to severity levels

### Feature Engineering

Each log record is transformed into a 9-dimensional feature vector:

| Feature | Description |
|---------|-------------|
| `response_time` | Raw response time in ms |
| `status_code` | HTTP/application status code |
| `error_flag` | Binary indicator (1 if error) |
| `request_rate` | Requests per minute bucket |
| `error_rate` | Error ratio per minute bucket |
| `rolling_response_avg` | Rolling average of last 5 responses |
| `response_delta` | Absolute change from previous response |
| `status_5xx_count` | 5xx errors per minute bucket |
| `spike_score` | Composite score = delta + error_rate*1000 |

### Auto-Contamination Tuning

When `expected_anomaly` labels exist in the training data, the system automatically tests multiple contamination values (0.05–0.20) and selects the one that maximizes F1 score.

---

## 📁 Repository Structure

```
anomaly_detector/
├── main.py                          # CLI entrypoint
├── anomaly_detector/
│   ├── __init__.py
│   ├── __main__.py                  # `python -m anomaly_detector` support
│   ├── parser.py                    # CSV, raw log, OpenStack, Hadoop parsers
│   ├── features.py                  # Feature engineering (9 features)
│   ├── model.py                     # Isolation Forest training, tuning, scoring
│   ├── alerts.py                    # CLI reporting, CSV export, alerts
│   ├── kaggle_data.py               # Kaggle OpenStack dataset helper
│   ├── data/
│   │   ├── dataset.csv              # Bundled sample dataset (250 records)
│   │   └── sample_stream.log        # Raw log sample for streaming demo
│   └── models/
│       └── model.pkl                # Pre-trained model artifact
├── .gitignore
├── LICENSE                          # Apache 2.0
├── pyproject.toml                   # Package metadata
├── CONTRIBUTING.md                  # Contribution guidelines
├── CODE_OF_CONDUCT.md               # Community standards
├── SECURITY.md                      # Security policy
└── .github/                         # Issue & PR templates
```

---

## ⚙️ CLI Options

| Flag | Description | Default |
|------|-------------|---------|
| `--train` | Train and save a new model | off |
| `--detect` | Detect anomalies in file | off |
| `--input` | Training input file | `dataset.csv` |
| `--model-path` | Path to model pickle | `models/model.pkl` |
| `--output` | CSV path for anomalies | `anomalies.csv` |
| `--contamination` | Fallback contamination value | `0.12` |
| `--stream` | Process in chunks (streaming mode) | off |
| `--chunk-size` | Chunk size for streaming mode | `5` |
| `--max-lines` | Cap on lines parsed | unlimited |
| `--train-kaggle` | Train on Kaggle OpenStack dataset | off |
| `--detect-kaggle` | Detect on Kaggle abnormal split | off |
| `--kaggle-source` | Kaggle source | `openstack` |
| `--kaggle-max-lines` | Kaggle line cap | `30000` |

---

## 🧪 Real-World Scenario

> **Scenario:** An e-commerce platform during Black Friday traffic. Orders are failing, latency is spiking, and the on-call engineer needs to find anomalies fast.

The engineer runs the detector against the last 10 minutes of aggregated logs:

```bash
python -m anomaly_detector --detect black_friday_traffic.log --stream --chunk-size 10
```

The detector instantly flags:
- 🔴 **HIGH severity** — Payment service response times spiking to 3.2s (baseline: 200ms)
- 🟠 **MEDIUM severity** — Inventory service returning 503 errors at 15% error rate
- 🔴 **HIGH severity** — Cart service showing 5x normal request rate with correlated errors

The engineer immediately investigates the payment and cart services, discovering a database connection pool exhaustion. Problem identified in seconds, not minutes.

---

## 🗺️ Roadmap

- [ ] **Dedicated package** — `pip install anomaly-detector`
- [ ] **Richer OpenStack & Hadoop features** — more granular extraction
- [ ] **Model evaluation metrics** — precision, recall, ROC curves
- [ ] **Markdown/JSON report export** — shareable anomaly reports
- [ ] **Monitoring hooks** — webhook integration for PagerDuty, Slack
- [ ] **GitHub Actions CI** — automated testing and model validation

---

## 🤝 Contributing

We ❤️ contributions! Whether it's a new parser format, a better feature, or documentation — you're welcome.

👉 See [CONTRIBUTING.md](CONTRIBUTING.md) for detailed guidelines.

---

## 📜 License

This project is licensed under the **Apache License 2.0** — see [LICENSE](LICENSE) for details.

---

<div align="center">
  <sub>Built with ❤️ for practical anomaly detection | Made better by the community</sub>
</div>

