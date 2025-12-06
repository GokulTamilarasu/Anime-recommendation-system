from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional

from .schemas import Anime, SearchRequest, SimilarRequest, RecommendRequest, RecommendResponse
from .services.recommender import recommender_service

app = FastAPI(title="Anime Recommendation API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def on_startup() -> None:
    recommender_service.initialize()


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}


@app.get("/genres", response_model=List[str])
async def get_genres() -> List[str]:
    return recommender_service.get_all_genres()


@app.get("/search", response_model=List[Anime])
async def search_anime(q: str = Query(..., min_length=1), limit: int = 10) -> List[Anime]:
    return recommender_service.search(q=q, limit=limit)


@app.post("/similar", response_model=List[Anime])
async def similar_anime(req: SimilarRequest) -> List[Anime]:
    return recommender_service.similar(anime_id=req.anime_id, top_k=req.top_k)


@app.post("/recommend", response_model=RecommendResponse)
async def recommend(req: RecommendRequest) -> RecommendResponse:
    recs = recommender_service.recommend(
        query=req.query,
        genre=req.genre,
        watched_ids=req.watched_ids or [],
        top_k=req.top_k,
    )
    return RecommendResponse(recommendations=recs) 