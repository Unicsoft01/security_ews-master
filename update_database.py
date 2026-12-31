"""
Load the current dataset and retrained models into MySQL.

Run from the project root, after retrain.py:

    python update_database.py

Replaced: security_incidents and weekly_features, because each ACLED
file repeats the full history and revises some earlier weeks.
Added:    a dataset record, model results, risk assessments and alerts.
Kept:     users, roles, audit logs, reports, and earlier model results,
          assessments and alerts.
"""

import sys
from datetime import timedelta
from pathlib import Path

import pandas as pd

from config.settings import (
    MODEL_END_DATE,
    MODEL_START_DATE,
    RAW_DATA_PATH,
    TEST_START_DATE,
    TRAIN_END_DATE,
)
from database.connection import SessionLocal
from database.models import (
    Alert,
    Dataset,
    Location,
    ModelMetric,
    ModelRun,
    RiskAssessment,
    SecurityIncident,
    WeeklyFeature,
)
from database.repositories import get_or_create_incident_type
from services.alert_service import generate_latest_alerts
from services.database_import import none_if_nan
from services.model_database_service import (
    DECISION_TREE_METADATA,
    RANDOM_FOREST_METADATA,
    get_selected_model_name,
    load_json,
)
from services.preprocessing import preprocess_nigeria_dataset
from services.risk_assessment_service import save_latest_risk_assessments
from services.state_week_aggregation import create_state_week_dataset


FEATURE_FILE = Path(
    "data/processed/acled_nigeria_state_week_features.csv"
)

# The same columns that state_week_database_import.py stores.
WEEKLY_COLUMNS = [
    "total_events",
    "total_fatalities",
    "battles",
    "violence_against_civilians",
    "explosions_remote_violence",
    "riots",
    "protests",
    "strategic_developments",
    "abductions",
    "armed_clashes",
    "attacks",
]


def to_date(value):
    return pd.to_datetime(value).date()


def check_ready(incidents):
    """Make sure the dataset, settings and trained models agree."""

    latest = incidents["WEEK"].max().date()

    if latest != to_date(MODEL_END_DATE):
        sys.exit(
            f"STOPPED: the dataset ends at {latest}, but "
            f"MODEL_END_DATE is {MODEL_END_DATE}."
        )

    trained_to = pd.read_csv(FEATURE_FILE, usecols=["WEEK"])["WEEK"].max()

    if to_date(trained_to) != latest:
        sys.exit(
            f"STOPPED: the models were built on data to {trained_to}, "
            f"but the dataset ends at {latest}. Run retrain.py first."
        )


def replace_incidents(db, incidents, locations):
    file_name = Path(RAW_DATA_PATH).name

    db.query(SecurityIncident).delete()

    db.query(Dataset).filter(
        Dataset.file_name != file_name
    ).update({"status": "replaced"})

    dataset = (
        db.query(Dataset)
        .filter(Dataset.file_name == file_name)
        .first()
    )

    if dataset is None:
        dataset = Dataset(file_name=file_name, source="ACLED")
        db.add(dataset)

    dataset.record_count = len(incidents)
    dataset.start_date = incidents["WEEK"].min().date()
    dataset.end_date = incidents["WEEK"].max().date()
    dataset.status = "imported"
    db.flush()

    types = {}

    for pair in (
        incidents[["EVENT_TYPE", "SUB_EVENT_TYPE"]]
        .drop_duplicates()
        .itertuples(index=False, name=None)
    ):
        types[pair] = get_or_create_incident_type(
            db=db,
            event_type=pair[0],
            sub_event_type=pair[1],
        ).incident_type_id

    db.bulk_insert_mappings(
        SecurityIncident,
        [
            {
                "dataset_id": dataset.dataset_id,
                "location_id": locations[row["ADMIN1"]],
                "incident_type_id": types[
                    (row["EVENT_TYPE"], row["SUB_EVENT_TYPE"])
                ],
                "week": row["WEEK"].date(),
                "events": int(row["EVENTS"]),
                "fatalities": int(row["FATALITIES"]),
                "population_exposure": none_if_nan(
                    row["POPULATION_EXPOSURE"]
                ),
                "disorder_type": none_if_nan(row["DISORDER_TYPE"]),
                "acled_admin_id": none_if_nan(row["ID"]),
            }
            for row in incidents.to_dict("records")
        ],
    )


def replace_weekly_features(db, weekly, locations):
    db.query(WeeklyFeature).delete()

    db.bulk_insert_mappings(
        WeeklyFeature,
        [
            {
                "location_id": locations[row["ADMIN1"]],
                "week": row["WEEK"].date(),
                **{name: int(row[name]) for name in WEEKLY_COLUMNS},
            }
            for row in weekly.to_dict("records")
        ],
    )


def add_model_results(db):
    """
    Record this training round and mark the winner as selected.
    Returns False if this same round is already recorded.
    """

    selected_name = get_selected_model_name()
    period = {
        "training_start": to_date(MODEL_START_DATE),
        "training_end": to_date(TRAIN_END_DATE),
        "testing_start": to_date(TEST_START_DATE),
        "testing_end": to_date(MODEL_END_DATE),
    }
    models = [
        ("Decision Tree", DECISION_TREE_METADATA, "decision_tree.pkl"),
        ("Random Forest", RANDOM_FOREST_METADATA, "random_forest.pkl"),
    ]
    results = {
        name: load_json(path)["test_metrics"]
        for name, path, _ in models
    }

    current = (
        db.query(ModelRun, ModelMetric)
        .join(
            ModelMetric,
            ModelMetric.model_run_id == ModelRun.model_run_id,
        )
        .filter(ModelRun.selected == True)  # noqa: E712
        .order_by(ModelRun.model_run_id.desc())
        .first()
    )

    if current:
        run, metric = current
        if (
            run.model_name == selected_name
            and all(getattr(run, k) == v for k, v in period.items())
            and abs(
                metric.f1_score - results[selected_name]["f1_macro"]
            ) < 0.00001
        ):
            return False

    db.query(ModelRun).update({"selected": False})

    for name, _, file_name in models:
        run = ModelRun(
            model_name=name,
            model_file=f"models/{file_name}",
            selected=name == selected_name,
            **period,
        )
        db.add(run)
        db.flush()

        metrics = results[name]
        db.add(
            ModelMetric(
                model_run_id=run.model_run_id,
                accuracy=metrics["accuracy"],
                precision=metrics["precision_macro"],
                recall=metrics["recall_macro"],
                f1_score=metrics["f1_macro"],
                high_risk_recall=metrics["high_risk_recall"],
            )
        )

    return True


def clear_superseded_forecast(db):
    """
    If another model already forecast this same week, remove that
    forecast and its alerts. Otherwise each state would appear twice.
    """

    forecast_week = to_date(MODEL_END_DATE) + timedelta(days=7)

    ids = [
        row[0]
        for row in db.query(RiskAssessment.assessment_id).filter(
            RiskAssessment.forecast_week == forecast_week
        )
    ]

    if ids:
        db.query(Alert).filter(
            Alert.assessment_id.in_(ids)
        ).delete(synchronize_session=False)
        db.query(RiskAssessment).filter(
            RiskAssessment.assessment_id.in_(ids)
        ).delete(synchronize_session=False)


def main():
    print(f"Dataset: {RAW_DATA_PATH}")
    print("Reading and checking the dataset...")

    incidents, _ = preprocess_nigeria_dataset()
    check_ready(incidents)
    weekly = create_state_week_dataset()

    print(
        "\nThis replaces the incident and weekly records in your "
        "database.\nExport a backup from phpMyAdmin first."
    )

    if input("Type YES when you have a backup: ").strip() != "YES":
        sys.exit("Cancelled. Nothing was changed.")

    db = SessionLocal()

    # One transaction: if anything fails, nothing is changed.
    try:
        locations = {
            item.admin1: item.location_id
            for item in db.query(Location).all()
        }
        unknown = set(incidents["ADMIN1"]) - set(locations)

        if unknown:
            raise ValueError(
                f"States not in the locations table: {sorted(unknown)}"
            )

        replace_incidents(db, incidents, locations)
        replace_weekly_features(db, weekly, locations)

        if add_model_results(db):
            clear_superseded_forecast(db)

        db.commit()

    except Exception:
        db.rollback()
        print("\nFAILED. The database was left as it was.")
        raise

    finally:
        db.close()

    print(f"\nIncident records: {len(incidents):,}")
    print(f"Weekly records:   {len(weekly):,}")

    save_latest_risk_assessments()
    alerts = generate_latest_alerts()

    print(f"\nNew alerts: {alerts['created']}")
    print(f"Forecast week: {alerts['forecast_week']}")
    print("\nDATABASE UPDATE COMPLETE. Restart the application.")


if __name__ == "__main__":
    main()
