#!/usr/bin/env python3
"""Exploratory clustering of the seed corpus (Stage A, scaffolding only).

TF-IDF(title+abstract) -> TruncatedSVD(60) -> KMeans(K) for a first look
at the corpus's natural themes, to inform taxonomy design (Stage B). Also
flags a candidate "classical/no-agent-LM-signal" bleed set for manual
review. Not the paper's taxonomy -- reclassify_corpus.py implements that.

Output: artifacts/corpus_seed_clustered.csv (adds cluster_id column)
        prints top terms + sample titles per cluster
"""
import csv
import re
import sys
from pathlib import Path

import numpy as np
from sklearn.cluster import KMeans
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "artifacts" / "corpus_seed.csv"
OUT = ROOT / "artifacts" / "corpus_seed_clustered.csv"
K = int(sys.argv[1]) if len(sys.argv) > 1 else 18

rows = list(csv.DictReader(open(SRC)))
docs = [r["title"] + " " + r["summary"] for r in rows]

vec = TfidfVectorizer(max_features=30000, stop_words="english", sublinear_tf=True,
                       ngram_range=(1, 2), min_df=3)
X = vec.fit_transform(docs)
svd = TruncatedSVD(n_components=60, random_state=0)
Xs = svd.fit_transform(X)

km = KMeans(n_clusters=K, random_state=0, n_init=10)
labels = km.fit_predict(Xs)

terms = np.array(vec.get_feature_names_out())
# project cluster centroids (in SVD space) back via svd.components_ to get top terms
centroids_full = km.cluster_centers_ @ svd.components_

for k in range(K):
    idx = np.where(labels == k)[0]
    top_terms = terms[np.argsort(centroids_full[k])[::-1][:12]]
    print(f"\n=== cluster {k} (n={len(idx)}) ===")
    print("  top terms:", ", ".join(top_terms))
    sample = idx[:6]
    for i in sample:
        print(f"    - {rows[i]['title'][:95]}")

for r, l in zip(rows, labels):
    r["cluster_id"] = int(l)

fields = list(rows[0].keys())
with open(OUT, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    w.writerows(rows)
print(f"\nwrote {OUT}")
