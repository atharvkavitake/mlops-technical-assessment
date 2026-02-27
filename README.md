# ML/MLOps Batch Job – Technical Assessment

## Overview
This project implements a reproducible batch processing job that:

- Loads configuration from YAML
- Processes OHLCV CSV data
- Computes rolling mean on close price
- Generates binary trading signal
- Produces structured metrics JSON
- Logs execution details
- Runs locally and via Docker

---

## Local Run

Install dependencies:

pip install -r requirements.txt

Run:

python run.py --input data.csv --config config.yaml --output metrics.json --log-file run.log

---

## Docker Build

docker build -t mlops-task .

## Docker Run

docker run --rm mlops-task

---

## Example metrics.json

{
  "version": "v1",
  "rows_processed": 9996,
  "metric": "signal_rate",
  "value": 0.4991,
  "latency_ms": 53,
  "seed": 42,
  "status": "success"
}