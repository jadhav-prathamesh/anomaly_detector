from pathlib import Path


KAGGLE_CACHE_ROOT = Path.home() / ".cache" / "kagglehub" / "datasets" / "krishd123" / "log-data-for-anomaly-detection" / "versions" / "2"
OPENSTACK_FILES = {
    "normal": [
        Path("OpenStack_log/OpenStack_log/openstack_normal1.log"),
        Path("OpenStack_log/OpenStack_log/openstack_normal2.log"),
    ],
    "abnormal": [
        Path("OpenStack_log/OpenStack_log/openstack_abnormal.log"),
    ],
}


def download_kaggle_dataset() -> Path:
    if KAGGLE_CACHE_ROOT.exists():
        return KAGGLE_CACHE_ROOT

    import kagglehub

    path = kagglehub.dataset_download("krishd123/log-data-for-anomaly-detection")
    return Path(path)


def resolve_kaggle_files(dataset_root: Path, source: str, split: str) -> list[Path]:
    source_key = source.lower()
    split_key = split.lower()

    if source_key != "openstack":
        raise SystemExit(f"Unsupported Kaggle source: {source}. Supported: openstack")

    relative_paths = OPENSTACK_FILES.get(split_key)
    if not relative_paths:
        raise SystemExit(f"Unsupported Kaggle split: {split}. Supported: normal, abnormal")

    paths = [dataset_root / relative_path for relative_path in relative_paths]
    missing = [str(path) for path in paths if not path.exists()]
    if missing:
        raise SystemExit(
            "Expected Kaggle files were not found:\n" + "\n".join(missing)
        )
    return paths
