import argparse
import yaml
import pandas as pd
import numpy as np
import logging
import json
import sys
import time
import csv
from pathlib import Path


def setup_logging(log_file):
    logging.basicConfig(
        filename=log_file,
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s"
    )


def load_config(config_path):
    if not Path(config_path).exists():
        raise FileNotFoundError("Config file not found")

    with open(config_path, "r") as f:
        config = yaml.safe_load(f)

    required_fields = ["seed", "window", "version"]
    for field in required_fields:
        if field not in config:
            raise ValueError(f"Missing config field: {field}")

    return config


def load_dataset(input_path):
    if not Path(input_path).exists():
        raise FileNotFoundError("Input CSV file not found")

    try:
        # Step 1: Read raw file manually
        with open(input_path, "r", encoding="utf-8") as f:
            lines = f.readlines()

        # Step 2: Remove outer quotes from each line if present
        cleaned_lines = []
        for line in lines:
            line = line.strip()
            if line.startswith('"') and line.endswith('"'):
                line = line[1:-1]  # remove first and last quote
            cleaned_lines.append(line)

        # Step 3: Convert cleaned text into DataFrame
        from io import StringIO
        cleaned_text = "\n".join(cleaned_lines)
        df = pd.read_csv(StringIO(cleaned_text), sep=",")

        # Step 4: Clean column names
        df.columns = df.columns.str.strip().str.lower()

    except Exception as e:
        raise ValueError(f"Invalid CSV format: {str(e)}")

    if df.empty:
        raise ValueError("Input CSV is empty")

    if "close" not in df.columns:
        raise ValueError(f"Missing required column: close. Found columns: {list(df.columns)}")

    return df


def write_metrics(output_path, metrics):
    with open(output_path, "w") as f:
        json.dump(metrics, f, indent=4)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--config", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--log-file", required=True)
    args = parser.parse_args()

    setup_logging(args.log_file)
    logging.info("Job started")

    start_time = time.time()

    try:
        # Load config
        config = load_config(args.config)
        seed = config["seed"]
        window = config["window"]
        version = config["version"]

        np.random.seed(seed)
        logging.info(f"Config loaded: seed={seed}, window={window}, version={version}")

        # Load dataset
        df = load_dataset(args.input)
        logging.info(f"Rows loaded: {len(df)}")

        # Ensure close is numeric
        df["close"] = pd.to_numeric(df["close"], errors="coerce")

        # Rolling mean
        logging.info("Computing rolling mean")
        df["rolling_mean"] = df["close"].rolling(window=window).mean()

        # Signal generation
        logging.info("Generating signal")
        df["signal"] = np.where(df["close"] > df["rolling_mean"], 1, 0)

        # Drop initial NaN rows from rolling
        df = df.dropna(subset=["rolling_mean"])

        rows_processed = len(df)
        signal_rate = df["signal"].mean()

        latency_ms = int((time.time() - start_time) * 1000)

        metrics = {
            "version": version,
            "rows_processed": rows_processed,
            "metric": "signal_rate",
            "value": round(float(signal_rate), 4),
            "latency_ms": latency_ms,
            "seed": seed,
            "status": "success"
        }

        write_metrics(args.output, metrics)

        logging.info(f"Metrics summary: {metrics}")
        logging.info("Job completed successfully")

        print(json.dumps(metrics))
        sys.exit(0)

    except Exception as e:
        latency_ms = int((time.time() - start_time) * 1000)

        error_metrics = {
            "version": "v1",
            "status": "error",
            "error_message": str(e)
        }

        write_metrics(args.output, error_metrics)

        logging.error(f"Job failed: {str(e)}")
        logging.info(f"Latency before failure: {latency_ms} ms")

        print(json.dumps(error_metrics))
        sys.exit(1)


if __name__ == "__main__":
    main()