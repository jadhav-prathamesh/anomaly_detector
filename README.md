# AI-Based Log Anomaly Detection System

A practical anomaly detection project for operational logs built with Python and `IsolationForest`.

The goal of this project is to keep log anomaly detection lightweight, understandable, and useful for real engineering workflows. It supports CSV and raw log ingestion, extracts operational features, and flags unusual behavior without requiring labeled training data.

## Highlights

- Parses CSV datasets and raw `.log` files
- Builds request-rate and spike-oriented features
- Trains and loads an Isolation Forest model
- Labels events as `NORMAL` or `ANOMALY` with severity levels
- Supports chunked detection for streaming-style workflows
- Exports detected anomalies to `anomalies.csv`

## Why This Project

Many anomaly detection examples are either too academic or too infrastructure-heavy for local experimentation. This project focuses on a middle ground: a clean, modular baseline that is easy to run, inspect, and extend for DevOps and monitoring use cases.

## Quick Start

Install the core dependency:

```powershell
python -m pip install scikit-learn
```

Run detection on the bundled sample dataset:

```powershell
python main.py --detect anomaly_detector/data/dataset.csv
```

Run detection on sample raw logs in streaming-style mode:

```powershell
python main.py --detect anomaly_detector/data/sample_stream.log --stream --chunk-size 3
```

## Repository Layout

- `main.py`: CLI entrypoint for training and detection
- `anomaly_detector/parser.py`: CSV and raw log parsing
- `anomaly_detector/features.py`: feature engineering
- `anomaly_detector/model.py`: model training, tuning, save/load, scoring
- `anomaly_detector/alerts.py`: CLI reporting and anomaly export
- `anomaly_detector/kaggle_data.py`: Kaggle dataset helper for cached OpenStack log training and detection
- `anomaly_detector/data/dataset.csv`: bundled sample dataset
- `anomaly_detector/data/sample_stream.log`: bundled raw log sample for streaming-style detection
- `anomaly_detector/models/model.pkl`: trained Isolation Forest model artifact

## Supported Inputs

### CSV

The CSV parser expects log-like records with at least:

- `timestamp`
- `response_time`

It also supports aliases such as:

- `response_time_ms`
- `status`
- `status_code`
- `http_status`
- `service`
- `component`
- `error_flag`

### Raw logs

The raw log parser currently supports:

- generic timestamped application logs
- OpenStack-style logs with `status:` and `time:` fields
- Hadoop-style logs with timestamp, severity, and service class

## Feature Engineering

Each record is converted into a numeric feature vector using:

- `response_time`
- `status_code`
- `error_flag`
- request rate per minute bucket
- error rate per minute bucket
- rolling average of response time
- response time delta between consecutive events
- 5xx count per time bucket
- composite spike score

This keeps the model simple while still surfacing operational instability patterns.

## Model Design

The detector uses `IsolationForest` with a `StandardScaler` in a small pipeline.

Why this works well here:

- it is fast for baseline anomaly detection
- it does not require labeled data to function
- it is lightweight enough for local and batch use

The implementation also supports contamination tuning against bundled expected labels when they exist.

## Installation

Requirements:

- Python 3.10+
- `scikit-learn`
- `numpy`
- `kagglehub` if you want the Kaggle OpenStack workflow

Optional Kaggle helper:

```powershell
python -m pip install kagglehub
```

## Usage

### Train on the bundled sample dataset

```powershell
python main.py --train --input anomaly_detector/data/dataset.csv
```

### Detect anomalies on the bundled sample dataset

```powershell
python main.py --detect anomaly_detector/data/dataset.csv
```

### Detect anomalies on raw logs in streaming-like mode

```powershell
python main.py --detect anomaly_detector/data/sample_stream.log --stream --chunk-size 3
```

### Train using the Kaggle OpenStack logs

```powershell
python main.py --train-kaggle --kaggle-source openstack --kaggle-max-lines 4000
```

### Detect on the Kaggle abnormal OpenStack split

```powershell
python main.py --detect-kaggle --kaggle-source openstack --kaggle-max-lines 3000 --stream --chunk-size 500
```

You can also run the package form if you prefer:

```powershell
python -m anomaly_detector --detect anomaly_detector/data/dataset.csv
```

## Output

The detector prints structured CLI summaries like:

- records analyzed
- anomalies detected
- anomaly score
- severity
- derived rate and spike signals

It also writes flagged anomalies to:

```text
anomalies.csv
```

High-severity anomalies generate alert-style console messages for faster triage.

## Kaggle Dataset Notes

This project includes an optional helper for:

```python
import kagglehub
path = kagglehub.dataset_download("krishd123/log-data-for-anomaly-detection")
```

The current integration focuses on the OpenStack logs because they provide a practical and lightweight path to real-data training without introducing a heavy preprocessing stack.

If the dataset has already been cached locally, the helper reuses the cached copy rather than forcing another network call.

## Design Goals

This version is intentionally optimized for:

- simple local execution
- low operational overhead
- easy future integration with ELK, Grafana, or custom pipelines
- readable modular code rather than framework-heavy orchestration

## Future Improvements

- dedicated repo-level packaging for standalone distribution
- richer OpenStack and Hadoop feature extraction
- model-specific evaluation metrics and benchmark scripts
- optional markdown or JSON report export for detection runs
- connector hooks for external monitoring pipelines
