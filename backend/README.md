# Anime Recommendation Backend (FastAPI)

## Requirements
- Python 3.10+
- See `requirements.txt`

## Install
```bash
python -m venv .venv
. .venv/Scripts/activate  # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Datasets
Place Kaggle datasets (merged/simplified) as CSVs under `backend/data/`:
- `anime.csv` with columns: `anime_id,title,genres,synopsis,image_url,score`
  - `genres` as comma-separated or pipe-separated values
- `ratings.csv` with columns: `user_id,anime_id,rating`

If not present, the service will boot with a tiny placeholder dataset for demo purposes.

## Run (dev)
```bash
uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000
```

## API
- GET `/health`
- GET `/genres` → `["Action", "Drama", ...]`
- GET `/search?q=naruto&limit=10` → list of Anime
- POST `/similar` body `{ "anime_id": 1, "top_k": 5 }`
- POST `/recommend` body `{ "query": "action titan", "genre": "Action", "watched_ids": [1,2], "top_k": 5 }`

## Notes
- Popularity uses weighted score; content-based uses TF-IDF + FAISS; collaborative uses Surprise SVD if ratings are available.
- Watched IDs are excluded server-side. 