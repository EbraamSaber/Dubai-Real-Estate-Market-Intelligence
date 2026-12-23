"""Group apartment areas by price level, yield, growth, activity and volatility.

Only apartments are clustered: too few villa areas have complete indicators.
Extreme values are capped at the 5th and 95th percentile so one area cannot form a group alone.
"""
from __future__ import annotations

from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from sklearn.cluster import DBSCAN, AgglomerativeClustering, KMeans
from sklearn.metrics import adjusted_rand_score, calinski_harabasz_score, davies_bouldin_score, silhouette_score
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[2]
DATABASE = ROOT / "data" / "processed" / "dubai.duckdb"
FEATURES = ["median_psf", "gross_yield_pct", "price_growth_pct", "rent_growth_pct", "sales",
            "volatility_pct"]
MIN_GROUP = 4


def prepare(frame: pd.DataFrame) -> np.ndarray:
    values = frame[FEATURES].astype(float).copy()
    values["median_psf"] = np.log(values["median_psf"])
    values["sales"] = np.log(values["sales"])
    values = values.clip(values.quantile(0.05), values.quantile(0.95), axis=1)
    return StandardScaler().fit_transform(values)


def stability(x: np.ndarray, labels: np.ndarray, k: int, rounds: int = 200, seed: int = 7) -> float:
    """Mean adjusted Rand index between the full solution and refits on 80% samples."""
    rng = np.random.default_rng(seed)
    scores = []
    for _ in range(rounds):
        index = rng.choice(len(x), int(len(x) * 0.8), replace=False)
        refit = KMeans(k, n_init=10, random_state=seed).fit_predict(x[index])
        scores.append(adjusted_rand_score(labels[index], refit))
    return float(np.mean(scores))


def compare(x: np.ndarray) -> pd.DataFrame:
    rows = []
    for k in range(2, 7):
        for method, model in (("kmeans", KMeans(k, n_init=50, random_state=7)),
                              ("hierarchical", AgglomerativeClustering(k, linkage="ward"))):
            labels = model.fit_predict(x)
            rows.append({"method": method, "k": k, "silhouette": silhouette_score(x, labels),
                         "davies_bouldin": davies_bouldin_score(x, labels),
                         "calinski_harabasz": calinski_harabasz_score(x, labels),
                         "smallest_group": int(np.bincount(labels).min()),
                         "stability": stability(x, labels, k) if method == "kmeans" else np.nan})
    for eps in (1.5, 2.0, 2.5):
        labels = DBSCAN(eps=eps, min_samples=4).fit_predict(x)
        groups = len(set(labels) - {-1})
        rows.append({"method": f"dbscan eps={eps}", "k": groups,
                     "silhouette": silhouette_score(x, labels) if groups > 1 else np.nan,
                     "smallest_group": int((labels == -1).sum())})
    return pd.DataFrame(rows)


def describe(profile: pd.DataFrame, overall: pd.Series) -> dict:
    """Name each cluster from what its medians actually show."""
    words = {"median_psf": ("higher-priced", "lower-priced"), "gross_yield_pct": ("higher yield", "lower yield"),
             "price_growth_pct": ("faster price growth", "slower price growth"),
             "rent_growth_pct": ("faster rent growth", "slower rent growth"),
             "sales": ("very active", "less active"), "volatility_pct": ("more volatile", "steadier")}
    spread = profile.std().replace(0, 1)
    names = {}
    for cluster, row in profile.iterrows():
        gaps = ((row - overall) / spread).sort_values(key=np.abs, ascending=False)
        traits = [words[f][0] if gap > 0 else words[f][1] for f, gap in gaps.head(2).items()]
        names[cluster] = ", ".join(traits).capitalize()
    return names


def run(database: Path = DATABASE):
    with duckdb.connect(str(database)) as con:
        frame = con.execute("SELECT * FROM score_area WHERE home_type = 'Apartment' ORDER BY area_key").df()
        x = prepare(frame)
        table = compare(x)
        usable = table[(table.method == "kmeans") & (table.smallest_group >= MIN_GROUP) & (table.k >= 3)]
        k = int(usable.sort_values("silhouette", ascending=False).iloc[0]["k"])
        frame["cluster"] = KMeans(k, n_init=50, random_state=7).fit_predict(x)
        profile = frame.groupby("cluster")[FEATURES].median()
        names = describe(profile, frame[FEATURES].median())
        frame["cluster_name"] = frame["cluster"].map(names)
        profile["cluster_name"] = profile.index.map(names)
        profile["areas"] = frame.groupby("cluster").size()
        for name, result in (("cluster_area", frame[["area_key", "label", "home_type", "cluster", "cluster_name"]]),
                             ("cluster_profile", profile.reset_index()), ("cluster_comparison", table)):
            con.register("frame", result)
            con.execute(f"CREATE OR REPLACE TABLE {name} AS SELECT * FROM frame")
            con.unregister("frame")
    return frame, profile, table, k


if __name__ == "__main__":
    frame, profile, table, k = run()
    print(table.round(3).to_string(index=False))
    print("chosen k =", k)
    print(profile.round(1).to_string())
