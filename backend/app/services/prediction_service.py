from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sqlalchemy.orm import Session

from app.config import settings
from app.models.prediction import Prediction
from app.schemas.prediction import PredictionCreate
from ml_pipeline.cleaning_features import FEATURE_COLUMNS, clean_dataframe, prepare_feature_row
from ml_pipeline.model import score_to_category

_model = None


def load_model():
    global _model
    if _model is None:
        model_path = Path(settings.model_path)
        if not model_path.exists():
            raise FileNotFoundError(
                f"Model artifact not found at {model_path}. Run: python -m ml_pipeline.train_model"
            )
        _model = joblib.load(model_path)
    return _model


def build_remark(score: float, category: str, payload: PredictionCreate) -> str:
    tips: list[str] = []
    if payload.study_hours < 3:
        tips.append("increase daily study time")
    if payload.attendance < 80:
        tips.append("improve class attendance")
    if payload.sleep_hours < 6:
        tips.append("get more consistent sleep")
    if payload.assignments_completed < 6:
        tips.append("complete more assignments on schedule")
    if payload.previous_score < 60:
        tips.append("revise weaker topics from previous exams")

    if not tips:
        tips.append("keep the current routine and revise regularly")

    tip_text = ", ".join(tips)
    return (
        f"Predicted performance is {category.replace('_', ' ')} "
        f"with an estimated score of {score:.1f}. Suggested focus: {tip_text}."
    )


def predict_and_store(db: Session, user_id: int, payload: PredictionCreate) -> Prediction:
    model = load_model()
    features = prepare_feature_row(payload.model_dump())
    raw_score = float(model.predict(np.array([features]))[0])
    score = round(min(100.0, max(0.0, raw_score)), 1)
    category = score_to_category(score)
    remark = build_remark(score, category, payload)

    record = Prediction(
        user_id=user_id,
        study_hours=payload.study_hours,
        attendance=payload.attendance,
        previous_score=payload.previous_score,
        sleep_hours=payload.sleep_hours,
        assignments_completed=payload.assignments_completed,
        predicted_score=score,
        category=category,
        remark=remark,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def clean_predict_and_store_batch(
    db: Session,
    user_id: int,
    dirty_data: pd.DataFrame,
) -> list[Prediction]:
    """Clean uploaded rows, predict each score, and save every result."""
    cleaned = clean_dataframe(dirty_data)
    if cleaned.empty:
        raise ValueError("The uploaded dataset has no data rows")

    model = load_model()
    raw_scores = model.predict(cleaned[FEATURE_COLUMNS].to_numpy(dtype=float))
    records: list[Prediction] = []

    for (_, row), raw_score in zip(cleaned.iterrows(), raw_scores, strict=True):
        values = {column: float(row[column]) for column in FEATURE_COLUMNS}
        payload = PredictionCreate(**values)
        score = round(min(100.0, max(0.0, float(raw_score))), 1)
        category = score_to_category(score)
        record = Prediction(
            user_id=user_id,
            **values,
            predicted_score=score,
            category=category,
            remark=build_remark(score, category, payload),
        )
        db.add(record)
        records.append(record)

    db.commit()
    for record in records:
        db.refresh(record)
    return records


def list_predictions(db: Session, user_id: int) -> list[Prediction]:
    return (
        db.query(Prediction)
        .filter(Prediction.user_id == user_id)
        .order_by(Prediction.created_at.desc(), Prediction.id.desc())
        .all()
    )


# Keep feature order available for debugging/tests.
FEATURE_ORDER = FEATURE_COLUMNS
