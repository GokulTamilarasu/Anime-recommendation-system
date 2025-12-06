from pydantic import BaseModel
from typing import List, Optional


class Anime(BaseModel):
    anime_id: int
    title: str
    genres: List[str]
    synopsis: Optional[str] = None
    image_url: Optional[str] = None
    score: Optional[float] = None


class SearchRequest(BaseModel):
    q: str
    limit: int = 10


class SimilarRequest(BaseModel):
    anime_id: int
    top_k: int = 5


class RecommendRequest(BaseModel):
    query: Optional[str] = None
    genre: Optional[str] = None
    watched_ids: Optional[List[int]] = None
    top_k: int = 5


class RecommendResponse(BaseModel):
    recommendations: List[Anime] 