# Anime Recommendation System

Full-stack anime recommender using FastAPI (Python) and React (Vite) with Tailwind CSS.

## Architecture
- Backend: `backend/` (FastAPI, Pandas, scikit-learn, FAISS, Surprise)
  - `backend/app/main.py` - API endpoints and app wiring
  - `backend/app/schemas.py` - Pydantic models
  - `backend/app/config.py` - Settings and paths
  - `backend/app/services/recommender.py` - Data loading and recommendation logic
  - `backend/data/` - Place Kaggle CSVs (`anime.csv`, `ratings.csv`)
- Frontend: `frontend/` (React + Vite + Tailwind + Axios)
  - `frontend/src/App.jsx` - Single-page UI (search, genres, watched, recommendations)
  - `frontend/src/api/client.js` - Axios client
  - `frontend/src/components/AnimeCard.jsx` - Card component with "Already watched" action

## Prerequisites
- Python 3.10+
- Node.js 18+

## Backend Setup
```bash
python -m venv .venv
. .venv/Scripts/activate  # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000
```

## Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
Visit `http://localhost:5173` (Vite default). Ensure backend is at `http://localhost:8000`.

## Datasets
From Kaggle (MAL, Anime-Planet, recommendation datasets). Prepare merged CSVs:
- `backend/data/anime.csv` with: `anime_id,title,genres,synopsis,image_url,score`
- `backend/data/ratings.csv` with: `user_id,anime_id,rating`

## Features
- Popularity, content-based (TF-IDF + FAISS), collaborative (SVD) recommenders
- Search by title, filter by genre, exclude watched items
- Top-5 recommendations capped by server setting

## Docker
Build and run with Docker Compose (serves UI on 5173, API on 8000):
```bash
docker compose build
docker compose up -d
```
- Place your CSVs in `backend/data/` on the host before starting; they are mounted read-only.
- Open UI: `http://localhost:5173`
- API docs: `http://localhost:8000/docs`

To stop:
```bash
docker compose down
``` 