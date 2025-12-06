from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional, Dict, Any
import pandas as pd
import numpy as np
from pathlib import Path
import joblib

from ..config import settings
from ..schemas import Anime

# Optional heavy deps are imported lazily inside methods


@dataclass
class InternalAnime:
    anime_id: int
    title: str
    genres: List[str]
    synopsis: str
    image_url: Optional[str]
    score: Optional[float]


class RecommenderService:
    def __init__(self) -> None:
        self._initialized: bool = False
        self.anime_df: Optional[pd.DataFrame] = None
        self.ratings_df: Optional[pd.DataFrame] = None
        self.genre_list: List[str] = []
        self._tfidf = None
        self._tfidf_matrix = None
        self._faiss_index = None
        self._svd = None
        self._anime_id_to_idx: Dict[int, int] = {}
        self._idx_to_anime_id: Dict[int, int] = {}

    def initialize(self) -> None:
        if self._initialized:
            return
        self._load_data()
        self._build_popularity()
        self._build_content_based()
        self._build_collaborative()
        self._initialized = True

    def _load_data(self) -> None:
        data_dir = settings.data_dir
        data_dir.mkdir(parents=True, exist_ok=True)
        # Expected files (user to place Kaggle datasets accordingly)
        # - backend/data/anime.csv: columns [anime_id,title,genres,synopsis,image_url,score]
        # - backend/data/ratings.csv: columns [user_id,anime_id,rating]
        anime_path = data_dir / "anime.csv"
        ratings_path = data_dir / "ratings.csv"
        if not anime_path.exists():
            # Create a minimal placeholder if datasets are not present, to avoid crashes
            self.anime_df = pd.DataFrame(
                [
                    {
                        "anime_id": 1,
                        "title": "Fullmetal Alchemist: Brotherhood",
                        "genres": "Action, Adventure, Fantasy",
                        "synopsis": "Two brothers search for a Philosopher's Stone.",
                        "image_url": None,
                        "score": 9.2,
                    },
                    {
                        "anime_id": 2,
                        "title": "Death Note",
                        "genres": "Mystery, Supernatural, Thriller",
                        "synopsis": "A notebook grants the power to kill.",
                        "image_url": None,
                        "score": 8.6,
                    },
                    {
                        "anime_id": 3,
                        "title": "Attack on Titan",
                        "genres": "Action, Drama, Fantasy",
                        "synopsis": "Humanity fights titans behind walls.",
                        "image_url": None,
                        "score": 8.8,
                    },
                ]
            )
        else:
            self.anime_df = pd.read_csv(anime_path)

        # Standardize/rename common Kaggle column variants to our schema
        # anime.csv possible variants: MAL_ID, uid -> anime_id; name/title -> title;
        # genre/genres; synopsis/description; image_url/picture/img_url
        rename_map: Dict[str, str] = {}
        cols = {c.lower(): c for c in self.anime_df.columns}
        if "anime_id" not in self.anime_df.columns:
            if "mal_id" in cols:
                rename_map[cols["mal_id"]] = "anime_id"
            elif "uid" in cols:
                rename_map[cols["uid"]] = "anime_id"
        if "title" not in self.anime_df.columns:
            if "name" in cols:
                rename_map[cols["name"]] = "title"
        if "genres" not in self.anime_df.columns:
            if "genre" in cols:
                rename_map[cols["genre"]] = "genres"
        if "synopsis" not in self.anime_df.columns:
            if "description" in cols:
                rename_map[cols["description"]] = "synopsis"
            elif "summary" in cols:
                rename_map[cols["summary"]] = "synopsis"
        if "image_url" not in self.anime_df.columns:
            for cand in ["image_url", "img_url", "picture", "image", "cover"]:
                if cand in cols:
                    rename_map[cols[cand]] = "image_url"
                    break
        if "score" not in self.anime_df.columns:
            # Some datasets use 'rating' for average score
            if "score" in cols:
                pass
            elif "rating" in cols:
                rename_map[cols["rating"]] = "score"
        if rename_map:
            self.anime_df = self.anime_df.rename(columns=rename_map)

        # Ensure required columns exist
        for required, default in [
            ("anime_id", np.nan),
            ("title", ""),
            ("genres", ""),
            ("synopsis", ""),
            ("image_url", None),
            ("score", np.nan),
        ]:
            if required not in self.anime_df.columns:
                self.anime_df[required] = default

        # Normalize genres to list[str]
        self.anime_df["genres"] = (
            self.anime_df["genres"].fillna("").astype(str).apply(
                lambda g: [s.strip() for s in g.replace("|", ",").split(",") if s.strip()]
            )
        )
        self.anime_df["title"] = self.anime_df["title"].fillna("").astype(str)
        self.anime_df["synopsis"] = self.anime_df["synopsis"].fillna("").astype(str)
        if "score" not in self.anime_df.columns:
            self.anime_df["score"] = np.nan

        if ratings_path.exists():
            self.ratings_df = pd.read_csv(ratings_path)
            # Standardize ratings columns
            rcols = {c.lower(): c for c in self.ratings_df.columns}
            rrename: Dict[str, str] = {}
            if "user_id" not in self.ratings_df.columns:
                for cand in ["user_id", "user", "uid"]:
                    if cand in rcols:
                        rrename[rcols[cand]] = "user_id"
                        break
            if "anime_id" not in self.ratings_df.columns:
                for cand in ["anime_id", "item_id", "mal_id", "aid"]:
                    if cand in rcols:
                        rrename[rcols[cand]] = "anime_id"
                        break
            if "rating" not in self.ratings_df.columns:
                for cand in ["rating", "score"]:
                    if cand in rcols:
                        rrename[rcols[cand]] = "rating"
                        break
            if rrename:
                self.ratings_df = self.ratings_df.rename(columns=rrename)
            # Keep only needed cols and drop NAs
            for req in ["user_id", "anime_id", "rating"]:
                if req not in self.ratings_df.columns:
                    # If ratings format still not compatible, drop ratings usage later
                    self.ratings_df = pd.DataFrame(columns=["user_id", "anime_id", "rating"])
                    break
            # Some datasets mark unknown ratings as -1; drop them
            if "rating" in self.ratings_df.columns:
                try:
                    self.ratings_df = self.ratings_df[pd.to_numeric(self.ratings_df["rating"], errors="coerce").notna()]
                    self.ratings_df["rating"] = self.ratings_df["rating"].astype(float)
                    self.ratings_df = self.ratings_df[self.ratings_df["rating"] >= 0]
                except Exception:
                    pass
        else:
            self.ratings_df = pd.DataFrame(columns=["user_id", "anime_id", "rating"])  # empty

        # Index maps
        self._anime_id_to_idx = {aid: i for i, aid in enumerate(self.anime_df["anime_id"].tolist())}
        self._idx_to_anime_id = {i: aid for aid, i in self._anime_id_to_idx.items()}

        # Genres
        all_genres = set()
        for gs in self.anime_df["genres"].tolist():
            all_genres.update(gs)
        self.genre_list = sorted(all_genres)

    def _build_popularity(self) -> None:
        # IMDB weighted rating: weighted_score = (v/(v+m))*R + (m/(v+m))*C
        df = self.anime_df.copy()
        if self.ratings_df is not None and len(self.ratings_df) > 0:
            agg = self.ratings_df.groupby("anime_id").agg(v=("rating", "count"), R=("rating", "mean")).reset_index()
            df = df.merge(agg, on="anime_id", how="left")
        else:
            df["v"] = 0
            df["R"] = df["score"].fillna(df["score"].mean())

        C = df["R"].fillna(df["score"].mean()).mean()
        m = max(settings.popularity_min_votes, int(df["v"].fillna(0).quantile(0.80))) if "v" in df else settings.popularity_min_votes
        v = df["v"].fillna(0)
        R = df["R"].fillna(C)
        df["weighted_score"] = (v / (v + m)) * R + (m / (v + m)) * C
        self._popularity_df = df[["anime_id", "weighted_score"]].fillna(0)

    def _build_content_based(self) -> None:
        from sklearn.feature_extraction.text import TfidfVectorizer
        import faiss

        # Build content text robustly
        safe_title = self.anime_df["title"].fillna("").astype(str)
        safe_synopsis = self.anime_df["synopsis"].fillna("").astype(str)
        safe_genres = self.anime_df["genres"].apply(lambda gs: " ".join(gs) if isinstance(gs, list) else "")
        texts = safe_title + " " + safe_synopsis + " " + safe_genres
        self._tfidf = TfidfVectorizer(max_features=settings.tfidf_max_features, stop_words="english")
        self._tfidf_matrix = self._tfidf.fit_transform(texts.values)

        # Build FAISS index (use inner product on L2-normalized vectors)
        from sklearn.preprocessing import normalize

        mat = self._tfidf_matrix
        mat = normalize(mat)
        mat = mat.astype(np.float32)
        xb = mat.toarray()
        dim = xb.shape[1]
        index = faiss.IndexFlatIP(dim)
        index.add(xb)
        self._faiss_index = index

    def _build_collaborative(self) -> None:
        if self.ratings_df is None or len(self.ratings_df) == 0:
            self._svd = None
            return
        from surprise import Dataset, Reader, SVD

        reader = Reader(rating_scale=(float(self.ratings_df["rating"].min() or 1), float(self.ratings_df["rating"].max() or 10)))
        data = Dataset.load_from_df(
            self.ratings_df[["user_id", "anime_id", "rating"]], reader
        )
        trainset = data.build_full_trainset()
        algo = SVD(n_factors=100, n_epochs=20, biased=True, verbose=False)
        algo.fit(trainset)
        self._svd = algo

    def get_all_genres(self) -> List[str]:
        return self.genre_list

    def _to_api_anime(self, row: pd.Series) -> Anime:
        return Anime(
            anime_id=int(row["anime_id"]),
            title=str(row["title"]),
            genres=list(row["genres"]),
            synopsis=str(row.get("synopsis", "")) if row.get("synopsis", None) is not None else None,
            image_url=str(row.get("image_url")) if row.get("image_url", None) else None,
            score=float(row.get("score")) if not pd.isna(row.get("score", np.nan)) else None,
        )

    def search(self, q: str, limit: int = 10) -> List[Anime]:
        ql = q.lower()
        mask = self.anime_df["title"].astype(str).str.lower().str.contains(ql)
        results = self.anime_df[mask].head(limit)
        return [self._to_api_anime(row) for _, row in results.iterrows()]

    def similar(self, anime_id: int, top_k: int = 5) -> List[Anime]:
        # Use content-based index
        if self._faiss_index is None:
            return []
        idx = self._anime_id_to_idx.get(anime_id)
        if idx is None:
            return []
        import numpy as np
        from sklearn.preprocessing import normalize

        vec = self._tfidf_matrix[idx]
        vec = normalize(vec)
        vec = vec.astype(np.float32)
        qv = vec.toarray().astype(np.float32)
        D, I = self._faiss_index.search(qv, top_k + 1)
        # Exclude the item itself
        indices = [i for i in I[0].tolist() if i != idx][:top_k]
        rows = self.anime_df.iloc[indices]
        return [self._to_api_anime(row) for _, row in rows.iterrows()]

    def _content_based_query(self, query: str, top_k: int) -> List[int]:
        # Convert query into TF-IDF space and search FAISS
        if self._faiss_index is None or self._tfidf is None:
            return []
        from sklearn.preprocessing import normalize

        qv = self._tfidf.transform([query])
        qv = normalize(qv)
        qv = qv.astype(np.float32)
        qv = qv.toarray().astype(np.float32)
        D, I = self._faiss_index.search(qv, top_k)
        return I[0].tolist()

    def recommend(
        self,
        query: Optional[str] = None,
        genre: Optional[str] = None,
        watched_ids: Optional[List[int]] = None,
        top_k: int = 5,
    ) -> List[Anime]:
        watched_ids = set(watched_ids or [])

        # Candidate pool
        candidates = self.anime_df.copy()
        if genre:
            candidates = candidates[candidates["genres"].apply(lambda gs: genre in gs)]
        if query:
            indices = self._content_based_query(query, top_k=50)
            if indices:
                candidates = candidates.iloc[indices]

        # Score candidates with popularity as default
        scored = candidates.merge(self._popularity_df, on="anime_id", how="left").fillna({"weighted_score": 0})

        # Exclude watched
        scored = scored[~scored["anime_id"].isin(watched_ids)]

        # Top-K
        top = (
            scored.sort_values(by=["weighted_score"], ascending=False)
            .head(min(top_k, settings.max_recommendations))
        )
        return [self._to_api_anime(row) for _, row in top.iterrows()]


recommender_service = RecommenderService() 