"""
Retrain the system on the dataset named in RAW_DATA_PATH.

Run from the project root:

    python retrain.py

It checks the dataset, backs up the current models, rebuilds the
processed files, tunes both models and selects the better one.
It does not touch the database. Run update_database.py afterwards.
"""

import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

from config.settings import (
    MODEL_END_DATE,
    MODEL_START_DATE,
    RAW_DATA_PATH,
    TEST_START_DATE,
    TRAIN_END_DATE,
)
from services.data_loader import filter_nigeria, load_raw_dataset
from services.validator import validate_required_columns


ROOT = Path(__file__).resolve().parent

STEPS = [
    ("services.export_nigeria", "Extract Nigeria records"),
    ("services.preprocessing", "Clean the data"),
    ("services.state_week_aggregation", "Build state-week totals"),
    ("services.feature_engineering", "Build model features"),
    ("services.risk_labelling", "Label next-week risk"),
    ("services.decision_tree_tuning", "Train Decision Tree"),
    ("services.random_forest_tuning", "Train Random Forest (slow)"),
    ("services.model_comparison", "Compare and select model"),
]


def check_dataset():
    """Stop early if the dataset and settings do not agree."""

    print(f"Dataset: {RAW_DATA_PATH}")

    df = load_raw_dataset()

    columns = validate_required_columns(df)

    if not columns["valid"]:
        sys.exit(
            "STOPPED: the dataset is missing these columns: "
            f"{columns['missing_columns']}"
        )

    nigeria = filter_nigeria(df)
    weeks = pd.to_datetime(nigeria["WEEK"])
    latest = weeks.max().date().isoformat()
    states = nigeria["ADMIN1"].nunique()

    if states != 37:
        sys.exit(
            f"STOPPED: found {states} states/FCT, expected 37."
        )

    if latest != MODEL_END_DATE:
        sys.exit(
            f"STOPPED: the dataset ends at {latest}, but "
            f"MODEL_END_DATE is {MODEL_END_DATE}.\n"
            "Correct MODEL_END_DATE in config/settings.py. If the "
            "dataset itself is wrong, correct RAW_DATA_PATH in .env."
        )

    if not (
        MODEL_START_DATE
        < TRAIN_END_DATE
        < TEST_START_DATE
        < MODEL_END_DATE
    ):
        sys.exit(
            "STOPPED: the dates in config/settings.py are not in order."
        )

    print(f"Nigeria records: {len(nigeria):,}")
    print(f"Latest week:     {latest}")
    print(f"Training period: {MODEL_START_DATE} to {TRAIN_END_DATE}")
    print(f"Testing period:  {TEST_START_DATE} to {MODEL_END_DATE}")


def back_up_models():
    """Keep the current models and charts so they can be restored."""

    folder = ROOT / "backups" / datetime.now().strftime("%Y%m%d_%H%M%S")

    for name in ["models", "data/exports"]:
        if (ROOT / name).exists():
            shutil.copytree(ROOT / name, folder / name)

    print(f"Current models backed up to: {folder.relative_to(ROOT)}")


def main():
    check_dataset()
    back_up_models()

    for number, (module, description) in enumerate(STEPS, start=1):
        print(f"\n[{number}/{len(STEPS)}] {description}", flush=True)

        result = subprocess.run(
            [sys.executable, "-m", module],
            cwd=ROOT,
        )

        if result.returncode != 0:
            sys.exit(
                f"\nSTOPPED at step {number} ({module}). "
                "Your previous models are in the backups folder."
            )

    print("\nRETRAINING COMPLETE. Next: python update_database.py")


if __name__ == "__main__":
    main()
