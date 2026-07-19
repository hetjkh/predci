from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Student Performance Prediction API"
    secret_key: str = "student-performance-demo-secret-key"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 12
    database_url: str = f"sqlite:///{(BACKEND_DIR / 'student_performance.db').as_posix()}"
    model_path: str = str(BACKEND_DIR / "ml_pipeline" / "artifacts" / "model.joblib")
    demo_name: str = "Demo Student"
    demo_email: str = "demo@student.com"
    demo_password: str = "demo123"


settings = Settings()
