from io import BytesIO
from pathlib import Path

import pandas as pd
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models.user import User
from app.schemas.prediction import BatchPredictionOut, PredictionCreate, PredictionOut
from app.services import prediction_service

router = APIRouter(tags=["predictions"])


@router.post("/predict", response_model=PredictionOut)
def predict(
    payload: PredictionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PredictionOut:
    return prediction_service.predict_and_store(db, current_user.id, payload)


@router.post("/predict/upload", response_model=BatchPredictionOut)
async def predict_upload(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> BatchPredictionOut:
    filename = file.filename or "uploaded_dataset"
    extension = Path(filename).suffix.lower()
    if extension not in {".xlsx", ".csv", ".json", ".tsv"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Upload an Excel (.xlsx), CSV (.csv), JSON (.json), or TSV (.tsv) file",
        )

    content = await file.read()
    if not content:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty")
    if len(content) > 5 * 1024 * 1024:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="File is larger than 5 MB")

    try:
        if extension == ".xlsx":
            frame = pd.read_excel(BytesIO(content), engine="openpyxl")
        elif extension == ".json":
            frame = pd.read_json(BytesIO(content), orient="records")
        elif extension == ".tsv":
            frame = pd.read_csv(BytesIO(content), sep="\t")
        else:
            frame = pd.read_csv(BytesIO(content))

        if len(frame) > 500:
            raise ValueError("Upload at most 500 data rows")
        records = prediction_service.clean_predict_and_store_batch(db, current_user.id, frame)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Could not read or clean the dataset: {exc}",
        ) from exc

    return BatchPredictionOut(
        source_file=filename,
        total_rows=len(records),
        cleaning_summary=(
            "Invalid text and missing values were replaced with column medians; "
            "out-of-range values were clipped to accepted limits."
        ),
        cleaned_rows=records,
    )


@router.get("/predictions", response_model=list[PredictionOut])
def predictions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[PredictionOut]:
    return prediction_service.list_predictions(db, current_user.id)
