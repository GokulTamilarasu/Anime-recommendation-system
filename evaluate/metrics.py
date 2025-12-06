# metrics.py
import numpy as np
from collections import defaultdict
from sklearn.metrics import mean_squared_error, mean_absolute_error

# -----------------------------
# Rating Prediction Metrics
# -----------------------------
def rmse(y_true, y_pred):
    return np.sqrt(mean_squared_error(y_true, y_pred))

def mae(y_true, y_pred):
    return mean_absolute_error(y_true, y_pred)

# -----------------------------
# Top-N Recommendation Metrics
# -----------------------------
# metrics.py

def get_top_n(predictions, n=10):
    """Convert Surprise predictions into top-N recommendations per user"""
    from collections import defaultdict
    top_n = defaultdict(list)
    for pred in predictions:
        uid = pred.uid
        iid = pred.iid
        est = pred.est
        top_n[uid].append((iid, est))
    
    for uid, user_ratings in top_n.items():
        user_ratings.sort(key=lambda x: x[1], reverse=True)
        top_n[uid] = [iid for iid, _ in user_ratings[:n]]
    
    return top_n


def precision_recall_at_k(top_n, testset, k=10, threshold=7):
    hits, total_recommended, total_relevant = 0, 0, 0
    test_truth = defaultdict(set)
    for uid, iid, true_r in testset:
        if true_r >= threshold:
            test_truth[uid].add(iid)

    for uid, user_recs in top_n.items():
        recommended = set(user_recs[:k])
        relevant = test_truth[uid]
        hits += len(recommended & relevant)
        total_recommended += len(recommended)
        total_relevant += len(relevant)

    precision = hits / total_recommended if total_recommended else 0
    recall = hits / total_relevant if total_relevant else 0
    return precision, recall

def ndcg_at_k(top_n, testset, k=10, threshold=7):
    test_truth = defaultdict(set)
    for uid, iid, true_r in testset:
        if true_r >= threshold:
            test_truth[uid].add(iid)

    ndcg_total = 0
    users = 0
    for uid, user_recs in top_n.items():
        dcg, idcg = 0, 0
        for i, iid in enumerate(user_recs[:k]):
            if iid in test_truth[uid]:
                dcg += 1 / np.log2(i + 2)
        for i in range(min(len(test_truth[uid]), k)):
            idcg += 1 / np.log2(i + 2)
        if idcg > 0:
            ndcg_total += dcg / idcg
            users += 1
    return ndcg_total / users if users > 0 else 0
