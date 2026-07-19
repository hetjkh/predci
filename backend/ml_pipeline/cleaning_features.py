"""Cleaning and feature selection for student performance data."""

from __future__ import annotations

from typing import Iterable

import numpy as np
import pandas as pd

FEATURE_COLUMNS = [
    "study_hours",
    "attendance",
    "previous_score",
    "sleep_hours",
    "assignments_completed",
]

TARGET_COLUMN = "final_score"

HEADER_ALIASES = {
    "study_hours_per_day": "study_hours",
    "study_hour": "study_hours",
    "attendance_percentage": "attendance",
    "attendance_percent": "attendance",
    "previous_exam_score": "previous_score",
    "previous_marks": "previous_score",
    "sleep_hours_per_day": "sleep_hours",
    "completed_assignments": "assignments_completed",
    "assignments": "assignments_completed",
}

FEATURE_BOUNDS = {
    "study_hours": (0.0, 16.0),
    "attendance": (0.0, 100.0),
    "previous_score": (0.0, 100.0),
    "sleep_hours": (0.0, 14.0),
    "assignments_completed": (0.0, 20.0),
    "final_score": (0.0, 100.0),
}


def normalize_headers(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize common spreadsheet headings into model feature names."""
    working = df.copy()
    normalized = {
        column: str(column).strip().lower().replace("%", "percent").replace("-", "_").replace(" ", "_")
        for column in working.columns
    }
    working = working.rename(columns=normalized)
    return working.rename(columns=HEADER_ALIASES)


def clean_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Drop unused columns, fill missing values, and clip outliers."""
    working = normalize_headers(df)
    required = FEATURE_COLUMNS + ([TARGET_COLUMN] if TARGET_COLUMN in working.columns else [])

    for column in required:
        if column not in working.columns:
            raise ValueError(f"Missing required column: {column}")

    working = working[required]
    working = working.replace([np.inf, -np.inf], np.nan)

    for column in required:
        working[column] = pd.to_numeric(working[column], errors="coerce")
        median = working[column].median()
        if np.isnan(median):
            median = 0.0
        working[column] = working[column].fillna(median)
        low, high = FEATURE_BOUNDS[column]
        working[column] = working[column].clip(lower=low, upper=high)

    return working.reset_index(drop=True)


def select_features(df: pd.DataFrame) -> tuple[np.ndarray, np.ndarray | None]:
    """Return feature matrix and optional target vector."""
    cleaned = clean_dataframe(df)
    features = cleaned[FEATURE_COLUMNS].to_numpy(dtype=float)
    target = None
    if TARGET_COLUMN in cleaned.columns:
        target = cleaned[TARGET_COLUMN].to_numpy(dtype=float)
    return features, target


def prepare_feature_row(values: dict) -> list[float]:
    """Prepare a single inference row in the trained feature order."""
    row = {column: values[column] for column in FEATURE_COLUMNS}
    frame = pd.DataFrame([row])
    features, _ = select_features(frame)
    return features[0].tolist()


def validate_feature_names(columns: Iterable[str]) -> None:
    missing = [column for column in FEATURE_COLUMNS if column not in columns]
    if missing:
        raise ValueError(f"Dataset is missing feature columns: {missing}")
