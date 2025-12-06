# evaluate.py
import pandas as pd
import joblib
import numpy as np
from evaluate.metrics import rmse, mae, get_top_n, precision_recall_at_k, ndcg_at_k
from surprise import Dataset, Reader, SVD
from surprise.model_selection import KFold
from collections import defaultdict

# -----------------------------
# Config / File Paths
# -----------------------------
RATINGS_FILE = "backend/data/rating.csv"
ANIME_META_FILE = "backend/data/anime.csv"

TOP_K = 10
RELEVANCE_THRESHOLD = 7
N_FOLDS = 5

# -----------------------------
# Load Data
# -----------------------------
ratings = pd.read_csv(RATINGS_FILE)
anime_meta = pd.read_csv(ANIME_META_FILE)

# Convert to Surprise dataset
reader = Reader(rating_scale=(ratings.rating.min(), ratings.rating.max()))
data = Dataset.load_from_df(ratings[['user_id', 'anime_id', 'rating']], reader)

# -----------------------------
# Cross-Validation Setup
# -----------------------------
kf = KFold(n_splits=N_FOLDS, random_state=42, shuffle=True)

rmse_scores = []
mae_scores = []
precision_scores = []
recall_scores = []
ndcg_scores = []

print(f"Running {N_FOLDS}-fold cross-validation...")

for fold, (trainset, testset) in enumerate(kf.split(data), 1):
    print(f"\nFold {fold}...")
    
    # Train SVD
    model = SVD()
    model.fit(trainset)
    
    # Predict on testset
    predictions = model.test(testset)
    
    # Rating metrics
    y_true = [pred.r_ui for pred in predictions]
    y_pred = [pred.est for pred in predictions]
    rmse_scores.append(rmse(y_true, y_pred))
    mae_scores.append(mae(y_true, y_pred))
    
    # Top-N metrics
    top_n = get_top_n(predictions, n=TOP_K)
    precision, recall = precision_recall_at_k(top_n, testset, k=TOP_K, threshold=RELEVANCE_THRESHOLD)
    ndcg = ndcg_at_k(top_n, testset, k=TOP_K, threshold=RELEVANCE_THRESHOLD)
    precision_scores.append(precision)
    recall_scores.append(recall)
    ndcg_scores.append(ndcg)

# -----------------------------
# Print averaged results
# -----------------------------
print("\n=== Cross-Validation Results ===")
print(f"RMSE: {np.mean(rmse_scores):.4f}")
print(f"MAE: {np.mean(mae_scores):.4f}")
print(f"Precision@{TOP_K}: {np.mean(precision_scores):.4f}")
print(f"Recall@{TOP_K}: {np.mean(recall_scores):.4f}")
print(f"NDCG@{TOP_K}: {np.mean(ndcg_scores):.4f}")
print("Evaluation complete!")
