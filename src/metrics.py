"""P60 catchment / territory / candidate metrics (SAMPLE).

Builds the SQLite DB from sql/00_schema.sql, computes nearest-store and
Huff catchment assignment, cannibalisation overlap, territory balance,
underserved zones, distance-band decay and new-store candidate scores.
Writes outputs/*_SAMPLE.csv + geospatial_summary_SAMPLE.json.
"""
import itertools
import json
import math
import sqlite3
from pathlib import Path

import pandas as pd

import geo_model as gm

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"
DB = ROOT / "data" / "processed" / "indusmart_SAMPLE.db"
BANDS = [(0, 2), (2, 5), (5, 10), (10, 15), (15, 25), (25, float("inf"))]


def _load():
    stores = pd.read_csv(ROOT / "data/raw/stores_SAMPLE.csv")
    zones = pd.read_csv(ROOT / "data/raw/customer_zones_SAMPLE.csv")
    return stores, zones


def compute(stores, zones):
    """Pure computation, shared by metrics + checks variants."""
    srecs = stores.to_dict("records")
    zrecs = zones.to_dict("records")
    dist = {(s["store_id"], z["zone_id"]):
            gm.haversine_km(z["lat"], z["lon"], s["lat"], s["lon"])
            for s in srecs for z in zrecs}
    zone_rows = []
    for z in zrecs:
        ds = sorted(((dist[(s["store_id"], z["zone_id"])], s["store_id"])
                     for s in srecs))
        probs = gm.huff_probabilities(z, srecs)
        top = max(probs, key=probs.get) if probs else ""
        potential = gm.zone_potential_pkr(z["population"], z["income_index"])
        zone_rows.append({
            **z, "nearest_store_id": ds[0][1], "nearest_km": ds[0][0],
            "second_km": ds[1][0], "served": int(ds[0][0] <= gm.CATCHMENT_RADIUS_KM),
            "huff_top_store_id": top,
            "huff_top_probability": probs.get(top, 0.0) if top else 0.0,
            "potential_pkr": potential,
            "capture_factor": gm.capture_factor(ds[0][0]),
            "captured_pkr": potential * gm.capture_factor(ds[0][0]),
            "_probs": probs,
        })
    return srecs, zrecs, dist, zone_rows


def candidate_scores(zones_df, zone_rows, srecs):
    """Score eligible zone centroids (>=10 km from any store) as sites.

    Components (max points): distance-weighted population within 10 km
    (40; exp(-d/5 km) weights, so a dense centre beats its own fringe),
    distance- and income-weighted population within 10 km (25), distance
    from nearest existing store capped at 60 km (20), low overlap with
    already-served population within 10 km (15). Normalised by the best
    eligible site for the two population components — a relative
    shortlist score, not a sales forecast."""
    zrecs = zones_df.to_dict("records")
    nearest = {r["zone_id"]: r["nearest_km"] for r in zone_rows}
    rows = []
    for c in zrecs:
        if nearest[c["zone_id"]] < 10:
            continue
        pop10 = iw10 = served10 = wpop10 = wiw10 = 0.0
        for z in zrecs:
            d = gm.haversine_km(c["lat"], c["lon"], z["lat"], z["lon"])
            if d <= 10:
                w = math.exp(-d / 5.0)
                pop10 += z["population"]
                iw10 += z["population"] * z["income_index"] / 100.0
                wpop10 += w * z["population"]
                wiw10 += w * z["population"] * z["income_index"] / 100.0
                if nearest[z["zone_id"]] <= 10:
                    served10 += z["population"]
        rows.append({**c, "nearest_store_km": nearest[c["zone_id"]],
                     "pop_within_10km": pop10,
                     "income_wtd_pop_10km": iw10,
                     "distance_wtd_pop_10km": wpop10,
                     "distance_income_wtd_pop_10km": wiw10,
                     "served_share_10km": served10 / pop10 if pop10 else 0.0})
    max_pop = max(r["distance_wtd_pop_10km"] for r in rows)
    max_iw = max(r["distance_income_wtd_pop_10km"] for r in rows)
    for r in rows:
        r["score_population"] = 40 * r["distance_wtd_pop_10km"] / max_pop
        r["score_income"] = 25 * r["distance_income_wtd_pop_10km"] / max_iw
        r["score_distance"] = 20 * min(r["nearest_store_km"], 60) / 60
        r["score_low_overlap"] = 15 * (1 - r["served_share_10km"])
        r["total_score"] = (r["score_population"] + r["score_income"]
                            + r["score_distance"] + r["score_low_overlap"])
    return pd.DataFrame(rows).sort_values(
        "total_score", ascending=False).reset_index(drop=True)


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    DB.parent.mkdir(parents=True, exist_ok=True)
    stores, zones = _load()
    srecs, zrecs, dist, zone_rows = compute(stores, zones)
    zdf = pd.DataFrame([{k: v for k, v in r.items() if k != "_probs"}
                        for r in zone_rows])

    # ---- SQLite DB (rebuildable, local only, never shipped) ----
    if DB.exists():
        DB.unlink()
    con = sqlite3.connect(DB)
    con.executescript((ROOT / "sql/00_schema.sql").read_text())
    stores.to_sql("stores", con, if_exists="append", index=False)
    zones.to_sql("customer_zones", con, if_exists="append", index=False)
    sz = [{"store_id": sid, "zone_id": r["zone_id"],
           "distance_km": dist[(sid, r["zone_id"])],
           "huff_probability": p}
          for r in zone_rows for sid, p in r["_probs"].items()]
    pd.DataFrame(sz).to_sql("store_zone", con, if_exists="append", index=False)
    con.commit(); con.close()

    # ---- per-store catchment ----
    srows = []
    for s in srecs:
        sid = s["store_id"]
        huff_pop = sum(r["_probs"].get(sid, 0) * r["population"]
                       for r in zone_rows)
        modelled = sum(r["_probs"].get(sid, 0) * r["captured_pkr"]
                       for r in zone_rows)
        nearest_z = [r for r in zone_rows
                     if r["nearest_store_id"] == sid and r["served"]]
        srows.append({
            **s, "huff_catchment_pop": huff_pop,
            "nearest_catchment_pop": sum(r["population"] for r in nearest_z),
            "nearest_zones": len(nearest_z),
            "zones_in_25km": sum(1 for r in zone_rows if sid in r["_probs"]),
            "modelled_captured_pkr": modelled,
            "sales_per_1000_catchment_pop_pkr":
                1000 * s["annual_sales_pkr"] / huff_pop if huff_pop else 0,
            "sales_vs_modelled_pct":
                100 * s["annual_sales_pkr"] / modelled if modelled else 0,
            "sales_per_sqft_pkr": s["annual_sales_pkr"] / s["selling_area_sqft"],
        })
    sdf = pd.DataFrame(srows).sort_values(
        "sales_per_1000_catchment_pop_pkr", ascending=False)

    # ---- cannibalisation pairs ----
    by_id = {s["store_id"]: s for s in srecs}
    catch = {r["store_id"]: r["huff_catchment_pop"] for r in srows}
    pairs = []
    for a, b in itertools.combinations(sorted(by_id), 2):
        overlap = sum(min(r["_probs"].get(a, 0), r["_probs"].get(b, 0))
                      * r["population"] for r in zone_rows)
        if overlap <= 0:
            continue
        shared = sum(1 for r in zone_rows
                     if r["_probs"].get(a, 0) > 0.10
                     and r["_probs"].get(b, 0) > 0.10)
        pairs.append({
            "store_a": a, "store_a_name": by_id[a]["store_name"],
            "store_b": b, "store_b_name": by_id[b]["store_name"],
            "store_distance_km": gm.haversine_km(
                by_id[a]["lat"], by_id[a]["lon"],
                by_id[b]["lat"], by_id[b]["lon"]),
            "shared_zones_both_p_gt_10pct": shared,
            "overlap_population": overlap,
            "overlap_pct_of_smaller_catchment":
                100 * overlap / min(catch[a], catch[b]),
        })
    pdf_pairs = pd.DataFrame(pairs).sort_values(
        "overlap_population", ascending=False).reset_index(drop=True)

    # ---- territory balance ----
    trows = []
    for terr, g in sdf.groupby("territory"):
        trows.append({
            "territory": terr, "stores": len(g),
            "sales_pkr": int(g.annual_sales_pkr.sum()),
            "huff_catchment_pop": g.huff_catchment_pop.sum(),
            "sales_per_store_pkr": g.annual_sales_pkr.mean(),
            "sales_per_1000_catchment_pop_pkr":
                1000 * g.annual_sales_pkr.sum() / g.huff_catchment_pop.sum(),
        })
    tdf = pd.DataFrame(trows).sort_values("sales_pkr", ascending=False)

    def cv(series):
        return float(series.std(ddof=0) / series.mean())

    # ---- underserved + bands + candidates ----
    underserved = zdf[zdf.nearest_km > 15].sort_values(
        "population", ascending=False)
    band_rows = []
    for lo, hi in BANDS:
        g = zdf[(zdf.nearest_km >= lo) & (zdf.nearest_km < hi)]
        band_rows.append({
            "band": f"{lo:g}-{hi:g} km" if hi != float("inf") else "25+ km",
            "zones": len(g), "population": int(g.population.sum()),
            "potential_pkr": g.potential_pkr.sum(),
            "captured_pkr": g.captured_pkr.sum(),
            "capture_pct_of_potential":
                100 * g.captured_pkr.sum() / g.potential_pkr.sum()
                if g.potential_pkr.sum() else 0.0,
            "avg_income_index": g.income_index.mean() if len(g) else 0.0,
        })
    bdf = pd.DataFrame(band_rows)
    cand = candidate_scores(zones, zone_rows, srecs)
    top20 = cand.head(20).copy()
    top20.insert(0, "rank", range(1, len(top20) + 1))

    sdf.round(2).to_csv(OUT / "store_catchment_SAMPLE.csv", index=False)
    tdf.round(2).to_csv(OUT / "territory_balance_SAMPLE.csv", index=False)
    pdf_pairs.round(2).to_csv(OUT / "cannibalisation_pairs_SAMPLE.csv",
                              index=False)
    underserved.round(2).to_csv(OUT / "underserved_zones_SAMPLE.csv",
                                index=False)
    top20.round(2).to_csv(OUT / "candidate_sites_SAMPLE.csv", index=False)
    bdf.round(2).to_csv(OUT / "distance_bands_SAMPLE.csv", index=False)
    zdf.round(4).to_csv(OUT / "zone_assignment_SAMPLE.csv", index=False)

    top_pair = pdf_pairs.iloc[0]
    top_cand = top20.iloc[0]
    served = zdf[zdf.served == 1]
    summary = {
        "sample": True,
        "company_SAMPLE": "IndusMart Superstores (fictional)",
        "seed": 60,
        "stores": int(len(stores)), "zones": int(len(zones)),
        "territories": int(stores.territory.nunique()),
        "total_population": int(zones.population.sum()),
        "served_zones": int(len(served)),
        "unserved_zones": int(len(zdf) - len(served)),
        "served_population": int(served.population.sum()),
        "served_population_pct": round(
            100 * served.population.sum() / zones.population.sum(), 2),
        "underserved_zones_gt15km": int(len(underserved)),
        "underserved_population_gt15km": int(underserved.population.sum()),
        "total_sales_pkr": int(stores.annual_sales_pkr.sum()),
        "total_potential_pkr": round(float(zdf.potential_pkr.sum()), 0),
        "total_captured_modelled_pkr": round(float(zdf.captured_pkr.sum()), 0),
        "capture_pct_of_potential": round(
            100 * zdf.captured_pkr.sum() / zdf.potential_pkr.sum(), 2),
        "huff_catchment_population_total": round(
            float(sdf.huff_catchment_pop.sum()), 0),
        "top_store_sales_per_1000": sdf.iloc[0].store_name,
        "top_store_sales_per_1000_pkr": round(
            float(sdf.iloc[0].sales_per_1000_catchment_pop_pkr), 0),
        "bottom_store_sales_per_1000": sdf.iloc[-1].store_name,
        "bottom_store_sales_per_1000_pkr": round(
            float(sdf.iloc[-1].sales_per_1000_catchment_pop_pkr), 0),
        "cannibalisation_top_pair":
            f"{top_pair.store_a_name} + {top_pair.store_b_name}",
        "cannibalisation_top_distance_km": round(
            float(top_pair.store_distance_km), 2),
        "cannibalisation_top_overlap_pop": round(
            float(top_pair.overlap_population), 0),
        "cannibalisation_top_overlap_pct_smaller": round(
            float(top_pair.overlap_pct_of_smaller_catchment), 2),
        "cannibalisation_top_shared_zones": int(
            top_pair.shared_zones_both_p_gt_10pct),
        "territory_sales_cv": round(cv(tdf.sales_pkr), 4),
        "territory_catchment_pop_cv": round(cv(tdf.huff_catchment_pop), 4),
        "territory_max_min_sales_ratio": round(
            float(tdf.sales_pkr.max() / tdf.sales_pkr.min()), 2),
        "largest_territory": tdf.iloc[0].territory,
        "smallest_territory": tdf.iloc[-1].territory,
        "top_candidate_zone": top_cand.zone_name,
        "top_candidate_anchor": top_cand.anchor_city,
        "top_candidate_score": round(float(top_cand.total_score), 2),
        "top_candidate_pop_10km": int(top_cand.pop_within_10km),
        "top_candidate_nearest_store_km": round(
            float(top_cand.nearest_store_km), 1),
        "second_candidate_zone": top20.iloc[1].zone_name,
        "second_candidate_score": round(float(top20.iloc[1].total_score), 2),
        "eligible_candidate_zones": int(len(cand)),
        "band_capture_0_2km_pct": round(
            float(bdf.iloc[0].capture_pct_of_potential), 2),
        "band_capture_10_15km_pct": round(
            float(bdf.iloc[3].capture_pct_of_potential), 2),
        "assumptions": {
            "distance": "straight-line haversine, not drive-time",
            "catchment_radius_km": gm.CATCHMENT_RADIUS_KM,
            "huff_alpha_area": gm.HUFF_ALPHA, "huff_beta_distance": gm.HUFF_BETA,
            "spend_per_capita_pkr_at_income100": gm.SPEND_PER_CAPITA_PKR,
            "capture_at_zero": gm.CAPTURE_AT_ZERO,
            "capture_decay_km": gm.CAPTURE_DECAY_KM,
        },
    }
    (OUT / "geospatial_summary_SAMPLE.json").write_text(
        json.dumps(summary, indent=2) + "\n")
    return summary


if __name__ == "__main__":
    print(json.dumps(build(), indent=2))
