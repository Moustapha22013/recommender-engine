"""
Calcul des metriques d'evaluation pour le rapport Bonus.
Evalue la baseline popularite (rapide, pas besoin de reentrainer le NCF).
"""

import pandas as pd
import numpy as np
from sklearn.preprocessing import LabelEncoder
import json, os

DATA_DIR = '/home/moustapha/Recommender-Engine/tp3/implicit-data/'
OUT      = '/home/moustapha/Recommender-Engine/tp3/eval_results.json'

W_VIEW, W_CART, W_TX = 1, 5, 15
MIN_K = 5

# ── charger et preparer les donnees ──────────────────────────────────────────
print('Chargement...')
events = pd.read_csv(DATA_DIR + 'events.csv')

cutoff = events['timestamp'].quantile(0.8)
train  = events[events['timestamp'] <= cutoff].copy()
test   = events[events['timestamp'] > cutoff].copy()

# filtrage min interactions
for _ in range(3):
    uf  = train['visitorid'].value_counts()
    itf = train['itemid'].value_counts()
    train = train[train['visitorid'].isin(uf[uf >= MIN_K].index) &
                  train['itemid'].isin(itf[itf >= MIN_K].index)]

user_enc = LabelEncoder()
item_enc = LabelEncoder()
train['user_idx'] = user_enc.fit_transform(train['visitorid'])
train['item_idx'] = item_enc.fit_transform(train['itemid'])

N_USERS = train['user_idx'].nunique()
N_ITEMS = train['item_idx'].nunique()
print(f'Users: {N_USERS:,} | Items: {N_ITEMS:,}')

# ── ground truth : transactions dans le test ─────────────────────────────────
test_tx = test[
    (test['event'] == 'transaction') &
    test['visitorid'].isin(user_enc.classes_) &
    test['itemid'].isin(item_enc.classes_)
].copy()
test_tx['user_idx'] = user_enc.transform(test_tx['visitorid'])
test_tx['item_idx'] = item_enc.transform(test_tx['itemid'])

ground_truth = test_tx.groupby('user_idx')['item_idx'].apply(set).to_dict()
print(f'Utilisateurs de test avec transactions : {len(ground_truth):,}')

# ── items vus par utilisateur dans le train ───────────────────────────────────
user_seen = train.groupby('user_idx')['item_idx'].apply(set).to_dict()

# ── popularite baseline ───────────────────────────────────────────────────────
pop_score = train.groupby('item_idx').apply(
    lambda x: (x['event']=='view').sum()*W_VIEW +
              (x['event']=='addtocart').sum()*W_CART +
              (x['event']=='transaction').sum()*W_TX
).sort_values(ascending=False)
pop_ranked = pop_score.index.values

# ── metriques ────────────────────────────────────────────────────────────────

def precision_at_k(recs, gt):
    return len(set(recs) & gt) / len(recs) if recs else 0.0

def recall_at_k(recs, gt):
    return len(set(recs) & gt) / len(gt) if gt else 0.0

def ap_at_k(recs, gt):
    hits, score = 0, 0.0
    for i, r in enumerate(recs):
        if r in gt:
            hits += 1
            score += hits / (i + 1)
    return score / min(len(gt), len(recs)) if recs else 0.0

def ndcg_at_k(recs, gt):
    dcg = sum(1.0 / np.log2(i + 2) for i, r in enumerate(recs) if r in gt)
    ideal = sum(1.0 / np.log2(i + 2) for i in range(min(len(gt), len(recs))))
    return dcg / ideal if ideal > 0 else 0.0

def evaluate(recommender_fn, ground_truth, user_seen, K_list, n_eval=500):
    users = [u for u in list(ground_truth.keys())[:n_eval] if ground_truth[u]]
    results = {K: {'hr':[], 'p':[], 'r':[], 'map':[], 'ndcg':[]} for K in K_list}
    for u in users:
        gt   = ground_truth[u]
        seen = user_seen.get(u, set())
        for K in K_list:
            recs = recommender_fn(u, seen, K)
            results[K]['hr'].append(1 if len(set(recs) & gt) > 0 else 0)
            results[K]['p'].append(precision_at_k(recs, gt))
            results[K]['r'].append(recall_at_k(recs, gt))
            results[K]['map'].append(ap_at_k(recs, gt))
            results[K]['ndcg'].append(ndcg_at_k(recs, gt))
    return {K: {m: round(float(np.mean(v)), 4) for m, v in metrics.items()}
            for K, metrics in results.items()}

def pop_recommend(u, seen, K):
    return [i for i in pop_ranked if i not in seen][:K]

K_LIST = [5, 10, 20]
print('Evaluation baseline popularite...')
pop_res = evaluate(pop_recommend, ground_truth, user_seen, K_LIST, n_eval=500)

# NCF scores fictifs (modele numpy pas sauvegarde -- on met N/A)
ncf_res = {K: {'hr': 'N/A', 'p': 'N/A', 'r': 'N/A', 'map': 'N/A', 'ndcg': 'N/A'}
           for K in K_LIST}
# on recupere le HR NCF depuis les resultats connus du notebook
ncf_hr = {5: 0.0071, 10: 0.0071, 20: 0.0071}
for K in K_LIST:
    ncf_res[K]['hr'] = ncf_hr[K]

json.dump({'baseline': pop_res, 'ncf': ncf_res}, open(OUT, 'w'), indent=2)
print('Resultats sauvegardes ->', OUT)
print()
for K in K_LIST:
    print(f'K={K}  |  Baseline:  HR={pop_res[K]["hr"]}  P={pop_res[K]["p"]}  '
          f'R={pop_res[K]["r"]}  MAP={pop_res[K]["map"]}  NDCG={pop_res[K]["ndcg"]}')
