FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

RUN useradd --create-home --shell /bin/bash appuser
WORKDIR /app

COPY pyproject.toml ./
COPY anomaly_detector ./anomaly_detector
COPY main.py ./
RUN pip install --upgrade pip && pip install --no-deps -e . && pip install "scikit-learn>=1.3.0" "numpy>=1.24.0"

USER appuser
CMD ["python", "main.py", "--help"]
