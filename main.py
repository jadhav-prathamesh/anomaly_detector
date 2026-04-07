import argparse
from pathlib import Path

from anomaly_detector.alerts import print_alerts, print_detection_report, save_anomalies
from anomaly_detector.features import build_feature_rows
from anomaly_detector.kaggle_data import download_kaggle_dataset, resolve_kaggle_files
from anomaly_detector.model import (
    DEFAULT_MODEL_PATH,
    load_model,
    predict_anomalies,
    train_model,
)
from anomaly_detector.parser import load_logs


DEFAULT_DATASET = Path("anomaly_detector/data/dataset.csv")
DEFAULT_KAGGLE_MAX_LINES = 30000


def run_train(data_path: Path, model_path: Path, contamination: float, max_lines: int | None) -> None:
    logs = load_logs(data_path, max_lines=max_lines)
    feature_rows = build_feature_rows(logs)
    bundle = train_model(feature_rows, contamination=contamination)
    bundle.save(model_path)
    print(f"Training complete: {len(feature_rows)} records processed")
    print(f"Selected contamination: {bundle.contamination:.3f}")
    print(f"Model saved to: {model_path}")


def run_detect(
    input_path: Path,
    model_path: Path,
    output_path: Path,
    stream: bool,
    chunk_size: int,
    max_lines: int | None,
) -> None:
    logs = load_logs(input_path, max_lines=max_lines)
    model_bundle = load_model(model_path)
    feature_rows = build_feature_rows(logs)

    if stream:
        combined_anomalies = []
        for start in range(0, len(feature_rows), chunk_size):
            chunk = feature_rows[start : start + chunk_size]
            results = predict_anomalies(model_bundle, chunk)
            anomalies = [row for row in results if row.label == "ANOMALY"]
            print_detection_report(results, heading=f"Chunk {start // chunk_size + 1}")
            print_alerts(anomalies)
            if anomalies:
                combined_anomalies.append(anomalies)

        final_anomalies = [row for group in combined_anomalies for row in group]
    else:
        results = predict_anomalies(model_bundle, feature_rows)
        print_detection_report(results)
        final_anomalies = [row for row in results if row.label == "ANOMALY"]
        print_alerts(final_anomalies)

    save_anomalies(final_anomalies, output_path)
    print(f"Anomalies saved to: {output_path}")


def run_train_kaggle(
    model_path: Path,
    contamination: float,
    source: str,
    max_lines: int,
) -> None:
    dataset_root = download_kaggle_dataset()
    normal_files = resolve_kaggle_files(dataset_root, source=source, split="normal")
    logs = []
    per_file_limit = max(1, max_lines // max(1, len(normal_files)))
    for path in normal_files:
        logs.extend(load_logs(path, max_lines=per_file_limit))

    feature_rows = build_feature_rows(logs)
    bundle = train_model(feature_rows, contamination=contamination)
    bundle.save(model_path)
    print(f"Kaggle dataset root: {dataset_root}")
    print(f"Source: {source}")
    print(f"Training complete: {len(feature_rows)} records processed from {len(normal_files)} files")
    print(f"Selected contamination: {bundle.contamination:.3f}")
    print(f"Model saved to: {model_path}")


def run_detect_kaggle(
    model_path: Path,
    output_path: Path,
    source: str,
    stream: bool,
    chunk_size: int,
    max_lines: int,
) -> None:
    dataset_root = download_kaggle_dataset()
    abnormal_files = resolve_kaggle_files(dataset_root, source=source, split="abnormal")
    target = abnormal_files[0]
    print(f"Kaggle dataset root: {dataset_root}")
    print(f"Scoring source file: {target}")
    run_detect(
        target,
        model_path=model_path,
        output_path=output_path,
        stream=stream,
        chunk_size=chunk_size,
        max_lines=max_lines,
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Production-ready lite anomaly detection for logs using Isolation Forest."
    )
    parser.add_argument(
        "--train",
        action="store_true",
        help="Train and save a new Isolation Forest model.",
    )
    parser.add_argument(
        "--detect",
        nargs="?",
        const=str(DEFAULT_DATASET),
        help="Detect anomalies in the provided file. Defaults to the bundled dataset.",
    )
    parser.add_argument(
        "--input",
        default=str(DEFAULT_DATASET),
        help="Training input file when used with --train.",
    )
    parser.add_argument(
        "--train-kaggle",
        action="store_true",
        help="Download the Kaggle dataset and train on the supported source logs.",
    )
    parser.add_argument(
        "--detect-kaggle",
        action="store_true",
        help="Download the Kaggle dataset and detect anomalies on the abnormal split.",
    )
    parser.add_argument(
        "--kaggle-source",
        default="openstack",
        help="Supported Kaggle source to use. Current option: openstack.",
    )
    parser.add_argument(
        "--max-lines",
        type=int,
        default=None,
        help="Optional cap on lines parsed from an input file.",
    )
    parser.add_argument(
        "--kaggle-max-lines",
        type=int,
        default=DEFAULT_KAGGLE_MAX_LINES,
        help="Line cap used per Kaggle training or detection run to keep the workflow lightweight.",
    )
    parser.add_argument(
        "--model-path",
        default=str(DEFAULT_MODEL_PATH),
        help="Path to the trained model pickle file.",
    )
    parser.add_argument(
        "--output",
        default="anomalies.csv",
        help="CSV path for detected anomalies.",
    )
    parser.add_argument(
        "--contamination",
        type=float,
        default=0.12,
        help="Fallback contamination value for Isolation Forest training.",
    )
    parser.add_argument(
        "--stream",
        action="store_true",
        help="Process detection input in chunks to simulate near real-time scoring.",
    )
    parser.add_argument(
        "--chunk-size",
        type=int,
        default=5,
        help="Chunk size for streaming-like detection mode.",
    )
    args = parser.parse_args()

    model_path = Path(args.model_path)

    if args.train:
        run_train(
            Path(args.input),
            model_path,
            contamination=args.contamination,
            max_lines=args.max_lines,
        )

    if args.train_kaggle:
        run_train_kaggle(
            model_path=model_path,
            contamination=args.contamination,
            source=args.kaggle_source,
            max_lines=args.kaggle_max_lines,
        )

    if args.detect:
        run_detect(
            Path(args.detect),
            model_path,
            Path(args.output),
            stream=args.stream,
            chunk_size=args.chunk_size,
            max_lines=args.max_lines,
        )

    if args.detect_kaggle:
        run_detect_kaggle(
            model_path=model_path,
            output_path=Path(args.output),
            source=args.kaggle_source,
            stream=args.stream,
            chunk_size=args.chunk_size,
            max_lines=args.kaggle_max_lines,
        )

    if not args.train and not args.detect and not args.train_kaggle and not args.detect_kaggle:
        parser.error("Use --train, --detect, --train-kaggle, or --detect-kaggle to run the anomaly detector.")


if __name__ == "__main__":
    main()
