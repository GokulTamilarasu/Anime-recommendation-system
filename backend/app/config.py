from pathlib import Path
from pydantic import BaseModel


class Settings(BaseModel):
    data_dir: Path = Path("backend/data")
    artifacts_dir: Path = Path("backend/artifacts")
    max_recommendations: int = 5
    tfidf_max_features: int = 50000
    faiss_nlist: int = 100
    popularity_min_votes: int = 50


settings = Settings()
settings.artifacts_dir.mkdir(parents=True, exist_ok=True) 