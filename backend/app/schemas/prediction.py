from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class PredictionCreate(BaseModel):
    study_hours: float = Field(ge=0, le=16)
    attendance: float = Field(ge=0, le=100)
    previous_score: float = Field(ge=0, le=100)
    sleep_hours: float = Field(ge=0, le=14)
    assignments_completed: float = Field(ge=0, le=20)


class PredictionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    study_hours: float
    attendance: float
    previous_score: float
    sleep_hours: float
    assignments_completed: float
    predicted_score: float
    category: str
    remark: str
    created_at: datetime | None = None


class BatchPredictionOut(BaseModel):
    source_file: str
    total_rows: int
    cleaning_summary: str
    cleaned_rows: list[PredictionOut]
