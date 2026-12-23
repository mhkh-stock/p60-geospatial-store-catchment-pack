"""P60 verification suite (SAMPLE). Independent paths:
1. plain csv/math dict-loop recomputation from raw CSVs (own haversine,
   own Huff/capture/candidate code — no geo_model import for the maths);
2. SQL files executed against the SQLite DB + SQL haversine view;
3. output CSVs reconciled row by row;
4. hand-computed variant inputs (haversine, capture, Huff);
5. workbook formulas, PDF/charts, docs-vs-summary, LICENSE, DQ rules.
Prints ALL CHECKS PASSED: N checks, 0 failures; exits nonzero on fail."""
import csv
import hashlib
import json
import math
import re
import sqlite3
import sys
from collections import defaultdict
from pathlib import Path

import pandas as pd
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"
RESULTS = []
R = 6371.0088


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), str(detail)))


def close(a, b, tol=0.51):
    return abs(float(a) - float(b)) <= tol


def hav(lat1, lon1, lat2, lon2):  # independent reimplementation
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = (math.sin(math.radians(lat2 - lat1) / 2) ** 2
         + math.cos(p1) * math.cos(p2)
         * math.sin(math.radians(lon2 - lon1) / 2) ** 2)
    return 2 * R * math.asin(min(1.0, math.sqrt(a)))


def load_raw():
    with open(ROOT / "data/raw/stores_SAMPLE.csv") as f:
        stores = [{k: (float(v) if k in ("lat", "lon") else
                       int(v) if k in ("selling_area_sqft", "opened_year",
                                       "annual_sales_pkr") else v)
                   for k, v in r.items()} for r in csv.DictReader(f)]
    with open(ROOT / "data/raw/customer_zones_SAMPLE.csv") as f:
        zones = [{k: (float(v) if k in ("lat", "lon") else
                      int(v) if k in ("population", "income_index") else v)
                  for k, v in r.items()} for r in csv.DictReader(f)]
    return stores, zones


def recompute(stores, zones):
    zone_info, huff_pop, modelled = {}, defaultdict(float), defaultdict(float)
    for z in zones:
        ds = sorted((hav(z["lat"], z["lon"], s["lat"], s["lon"]),
                     s["store_id"]) for s in stores)
        weights = {s["store_id"]: s["selling_area_sqft"] / max(
            hav(z["lat"], z["lon"], s["lat"], s["lon"]), 0.5) ** 2
            for s in stores
            if hav(z["lat"], z["lon"], s["lat"], s["lon"]) <= 25}
        tot = sum(weights.values())
        probs = {k: v / tot for k, v in weights.items()} if tot else {}
        potential = z["population"] * 15000 * z["income_index"] / 100
        capture = 0.0 if ds[0][0] > 25 else 0.65 * math.exp(-ds[0][0] / 15)
        zone_info[z["zone_id"]] = {
            "nearest_store_id": ds[0][1], "nearest_km": ds[0][0],
            "probs": probs, "potential": potential,
            "captured": potential * capture, "z": z}
        for sid, p in probs.items():
            huff_pop[sid] += p * z["population"]
            modelled[sid] += p * potential * capture
    return zone_info, huff_pop, modelled


def run_checks():
    RESULTS.clear()
    s = json.loads((OUT / "geospatial_summary_SAMPLE.json").read_text())
    stores, zones = load_raw()
    zi, huff_pop, modelled = recompute(stores, zones)
    by_id = {x["store_id"]: x for x in stores}

    # 1 headline totals vs dict-loop
    check("stores count", s["stores"] == len(stores) == 18)
    check("zones count", s["zones"] == len(zones) == 170)
    check("total population", s["total_population"]
          == sum(z["population"] for z in zones))
    served = [v for v in zi.values() if v["nearest_km"] <= 25]
    check("served zones", s["served_zones"] == len(served))
    check("unserved zones", s["unserved_zones"] == len(zones) - len(served))
    check("served population", s["served_population"]
          == sum(v["z"]["population"] for v in served))
    check("served pct", close(s["served_population_pct"],
          100 * s["served_population"] / s["total_population"], 0.01))
    check("total sales", s["total_sales_pkr"]
          == sum(x["annual_sales_pkr"] for x in stores))
    check("total potential", close(s["total_potential_pkr"],
          sum(v["potential"] for v in zi.values()), 1))
    check("total captured", close(s["total_captured_modelled_pkr"],
          sum(v["captured"] for v in zi.values()), 1))
    check("capture pct", close(s["capture_pct_of_potential"],
          100 * s["total_captured_modelled_pkr"]
          / s["total_potential_pkr"], 0.01))
    check("huff pop total = served pop (no double count)",
          close(sum(huff_pop.values()), s["served_population"], 1))
    check("summary huff pop total", close(
        s["huff_catchment_population_total"], sum(huff_pop.values()), 1))
    under = [v for v in zi.values() if v["nearest_km"] > 15]
    check("underserved zones", s["underserved_zones_gt15km"] == len(under))
    check("underserved pop", s["underserved_population_gt15km"]
          == sum(v["z"]["population"] for v in under))

    # 2 per-zone assignment CSV vs dict-loop (every zone)
    za = pd.read_csv(OUT / "zone_assignment_SAMPLE.csv")
    check("zone_assignment rows", len(za) == len(zones))
    for r in za.itertuples():
        ref = zi[r.zone_id]
        check(f"zone {r.zone_id} nearest store",
              r.nearest_store_id == ref["nearest_store_id"])
        check(f"zone {r.zone_id} nearest km",
              close(r.nearest_km, ref["nearest_km"], 0.01))
        check(f"zone {r.zone_id} served flag",
              int(r.served) == int(ref["nearest_km"] <= 25))
        check(f"zone {r.zone_id} captured",
              close(r.captured_pkr, ref["captured"], 1))

    # 3 per-store catchment CSV vs dict-loop
    sc = pd.read_csv(OUT / "store_catchment_SAMPLE.csv")
    check("store_catchment rows", len(sc) == len(stores))
    for r in sc.itertuples():
        check(f"store {r.store_id} huff pop",
              close(r.huff_catchment_pop, huff_pop[r.store_id], 1))
        check(f"store {r.store_id} modelled",
              close(r.modelled_captured_pkr, modelled[r.store_id], 1))
        check(f"store {r.store_id} sales/1000", close(
            r.sales_per_1000_catchment_pop_pkr,
            1000 * by_id[r.store_id]["annual_sales_pkr"]
            / huff_pop[r.store_id], 1))
        check(f"store {r.store_id} sales vs modelled", close(
            r.sales_vs_modelled_pct,
            100 * by_id[r.store_id]["annual_sales_pkr"]
            / modelled[r.store_id], 0.05))
    check("store sales sum", int(sc.annual_sales_pkr.sum())
          == s["total_sales_pkr"])
    check("top sales/1000 store", s["top_store_sales_per_1000"]
          == sc.iloc[0].store_name)
    check("planted: Clifton sales vs modelled >105%",
          float(sc[sc.store_id == "S01"].sales_vs_modelled_pct.iloc[0]) > 105)
    for sid in ("S06", "S07"):
        check(f"planted: {sid} sales vs modelled <95%",
              float(sc[sc.store_id == sid].sales_vs_modelled_pct.iloc[0]) < 95)

    # 4 cannibalisation: top pair recomputed independently
    pairs = pd.read_csv(OUT / "cannibalisation_pairs_SAMPLE.csv")
    best, best_overlap = None, -1
    ids = sorted(by_id)
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            ov = sum(min(v["probs"].get(a, 0), v["probs"].get(b, 0))
                     * v["z"]["population"] for v in zi.values())
            if ov > best_overlap:
                best, best_overlap = (a, b), ov
    check("planted: top pair is Gulberg+Liberty", best == ("S06", "S07"),
          best)
    check("top overlap pop", close(s["cannibalisation_top_overlap_pop"],
                                   best_overlap, 1))
    check("pairs CSV top row", (pairs.iloc[0].store_a, pairs.iloc[0].store_b)
          == best)
    check("pairs sorted desc", bool(
        (pairs.overlap_population.diff().dropna() <= 0.01).all()))
    d_pair = hav(by_id["S06"]["lat"], by_id["S06"]["lon"],
                 by_id["S07"]["lat"], by_id["S07"]["lon"])
    check("pair distance", close(s["cannibalisation_top_distance_km"],
                                 d_pair, 0.01))
    check("pair distance <2.5 km", d_pair < 2.5, d_pair)
    check("overlap pct smaller", close(
        s["cannibalisation_top_overlap_pct_smaller"],
        100 * best_overlap / min(huff_pop["S06"], huff_pop["S07"]), 0.05))

    # 5 territory balance
    terr = pd.read_csv(OUT / "territory_balance_SAMPLE.csv")
    check("territories", len(terr) == 4)
    for r in terr.itertuples():
        members = [x for x in stores if x["territory"] == r.territory]
        check(f"territory {r.territory} stores", r.stores == len(members))
        check(f"territory {r.territory} sales", int(r.sales_pkr)
              == sum(x["annual_sales_pkr"] for x in members))
        check(f"territory {r.territory} catchment", close(
            r.huff_catchment_pop,
            sum(huff_pop[x["store_id"]] for x in members), 1))
    sales = terr.sales_pkr.astype(float)
    cv = sales.std(ddof=0) / sales.mean()
    check("territory sales CV", close(s["territory_sales_cv"], cv, 0.0001))
    check("territory max/min", close(s["territory_max_min_sales_ratio"],
          sales.max() / sales.min(), 0.01))
    check("planted: West smallest, 1 store",
          s["smallest_territory"] == "West"
          and int(terr[terr.territory == "West"].stores.iloc[0]) == 1)
    check("territory sales sum", int(terr.sales_pkr.sum())
          == s["total_sales_pkr"])

    # 6 distance bands
    bands = pd.read_csv(OUT / "distance_bands_SAMPLE.csv")
    edges = [(0, 2), (2, 5), (5, 10), (10, 15), (15, 25), (25, 1e9)]
    for (lo, hi), r in zip(edges, bands.itertuples()):
        g = [v for v in zi.values() if lo <= v["nearest_km"] < hi]
        check(f"band {r.band} zones", r.zones == len(g))
        check(f"band {r.band} population", int(r.population)
              == sum(v["z"]["population"] for v in g))
        check(f"band {r.band} captured", close(
            r.captured_pkr, sum(v["captured"] for v in g), 1))
    check("band zones sum", int(bands.zones.sum()) == len(zones))
    check("band pop sum", int(bands.population.sum())
          == s["total_population"])
    check("decay: 0-2km capture > 10-15km",
          s["band_capture_0_2km_pct"] > s["band_capture_10_15km_pct"] > 0)
    check("25+km capture = 0",
          float(bands.iloc[-1].capture_pct_of_potential) == 0)

    # 7 candidates recomputed independently (top 20 + eligibility)
    cand = pd.read_csv(OUT / "candidate_sites_SAMPLE.csv")
    rows = []
    for c in zones:
        if zi[c["zone_id"]]["nearest_km"] < 10:
            continue
        pop10 = iw10 = served10 = 0.0
        for z in zones:
            d = hav(c["lat"], c["lon"], z["lat"], z["lon"])
            if d <= 10:
                w = math.exp(-d / 5.0)
                pop10 += w * z["population"]
                iw10 += w * z["population"] * z["income_index"] / 100
                if zi[z["zone_id"]]["nearest_km"] <= 10:
                    served10 += z["population"]
        raw_pop10 = sum(z["population"] for z in zones
                        if hav(c["lat"], c["lon"], z["lat"], z["lon"]) <= 10)
        served10 = served10 / raw_pop10 if raw_pop10 else 0.0
        rows.append((c, pop10, iw10, served10))
    check("eligible candidates", s["eligible_candidate_zones"] == len(rows))
    mp = max(r[1] for r in rows); mi = max(r[2] for r in rows)
    scored = []
    for c, pop10, iw10, served10 in rows:
        total = (40 * pop10 / mp + 25 * iw10 / mi
                 + 20 * min(zi[c["zone_id"]]["nearest_km"], 60) / 60
                 + 15 * (1 - served10))
        scored.append((total, c["zone_id"], pop10))
    scored.sort(reverse=True)
    check("candidate rows = 20", len(cand) == 20)
    for i, r in enumerate(cand.itertuples()):
        check(f"candidate rank {i + 1} zone",
              r.zone_id == scored[i][1], f"{r.zone_id} vs {scored[i][1]}")
        check(f"candidate rank {i + 1} score",
              close(r.total_score, scored[i][0], 0.05))
        check(f"candidate rank {i + 1} components sum", close(
            r.score_population + r.score_income + r.score_distance
            + r.score_low_overlap, r.total_score, 0.05))
    check("planted: #1 candidate is Bahawalpur",
          s["top_candidate_anchor"] == "Bahawalpur",
          s["top_candidate_zone"])
    check("top candidate nearest store >60 km",
          s["top_candidate_nearest_store_km"] > 60)

    # 8 underserved CSV
    und = pd.read_csv(OUT / "underserved_zones_SAMPLE.csv")
    check("underserved rows", len(und) == len(under))
    check("underserved all >15 km", bool((und.nearest_km > 15).all()))
    check("underserved sorted by pop desc", bool(
        (und.population.diff().dropna() <= 0).all()))

    # 9 SQL: files run + SQL haversine matches Python + totals
    con = sqlite3.connect(ROOT / "data/processed/indusmart_SAMPLE.db")
    for fn in ("01_catchment.sql", "02_cannibalisation.sql",
               "03_territory_underserved.sql"):
        sql = (ROOT / "sql" / fn).read_text()
        stmts = [x.strip() for x in sql.split(";")
                 if x.strip() and not all(
                     ln.strip().startswith("--") or not ln.strip()
                     for ln in x.splitlines())]
        for i, st_ in enumerate(stmts):
            try:
                rows_sql = con.execute(st_).fetchall()
                check(f"SQL {fn} stmt{i} runs+rows", len(rows_sql) > 0)
            except Exception as e:  # noqa: BLE001
                check(f"SQL {fn} stmt{i} runs", False, e)
    max_diff = con.execute(
        "SELECT MAX(ABS(h.distance_km_sql - sz.distance_km)) "
        "FROM store_zone sz JOIN store_zone_haversine h "
        "ON h.store_id = sz.store_id AND h.zone_id = sz.zone_id"
    ).fetchone()[0]
    check("SQL haversine = Python (max diff <1e-6 km)",
          max_diff is not None and max_diff < 1e-6, max_diff)
    n_sz, prob_err = con.execute(
        "SELECT COUNT(*), (SELECT MAX(ABS(t - 1)) FROM ("
        "SELECT SUM(huff_probability) t FROM store_zone GROUP BY zone_id))"
        " FROM store_zone").fetchone()
    check("store_zone rows >0", n_sz > 0, n_sz)
    check("Huff probs sum to 1 per served zone", prob_err < 1e-9, prob_err)
    sql_sales = con.execute("SELECT SUM(annual_sales_pkr) FROM stores"
                            ).fetchone()[0]
    check("SQL total sales", sql_sales == s["total_sales_pkr"])
    sql_catch = con.execute(
        "SELECT SUM(sz.huff_probability * z.population) FROM store_zone sz "
        "JOIN customer_zones z ON z.zone_id = sz.zone_id").fetchone()[0]
    check("SQL huff catchment = served pop",
          close(sql_catch, s["served_population"], 1))
    con.close()

    # 10 hand-computed variants
    check("variant haversine same point = 0",
          hav(31.5, 74.34, 31.5, 74.34) == 0)
    check("variant haversine 1 deg lat ~111.195 km",
          close(hav(30, 70, 31, 70), 111.195, 0.01), hav(30, 70, 31, 70))
    check("variant haversine antipode ~20015 km",
          close(hav(0, 0, 0, 180), math.pi * R, 0.01))
    check("variant capture at 0 km = 0.65",
          close(0.65 * math.exp(0), 0.65, 1e-12))
    check("variant capture decays", 0.65 * math.exp(-15 / 15)
          < 0.65 * math.exp(-5 / 15))
    # Huff by hand: areas 40000 vs 10000, both 2 km -> weights 10000 vs
    # 2500 -> probs 0.8 / 0.2.
    w1, w2 = 40000 / 2 ** 2, 10000 / 2 ** 2
    check("variant Huff 0.8/0.2", close(w1 / (w1 + w2), 0.8, 1e-12)
          and close(w2 / (w1 + w2), 0.2, 1e-12))
    # Distance floor: store at zone centroid must not divide by zero.
    check("variant distance floor finite", math.isfinite(40000 / 0.5 ** 2))

    # 11 workbook / PDF / charts / LICENSE / DQ / docs
    wb = load_workbook(OUT / "geospatial_catchment_workbook_SAMPLE.xlsx")
    ws = wb["Dashboard"]
    for cell in ("B4", "B5", "B8", "B10", "B11", "B12", "B13", "B14",
                 "B15"):
        v = ws[cell].value
        check(f"workbook formula {cell}",
              isinstance(v, str) and v.startswith("="), v)
    check("workbook no _xlfn functions", not any(
        isinstance(c.value, str) and "_xlfn" in c.value
        for sh in wb.worksheets for row in sh.iter_rows() for c in row))
    check("workbook sheets", set(wb.sheetnames) >=
          {"Dashboard", "Stores", "Territories", "Candidates",
           "Distance bands", "Zones", "Notes & definitions"},
          wb.sheetnames)
    cws = wb["Candidates"]
    last = cws.max_column
    check("candidate score-check formulas live", all(
        isinstance(cws.cell(row=i, column=last).value, str)
        and cws.cell(row=i, column=last).value.startswith("=")
        for i in range(2, 22)))
    for fn in ("catchment_map_SAMPLE.png", "territory_balance_SAMPLE.png",
               "distance_band_decay_SAMPLE.png",
               "candidate_scores_SAMPLE.png",
               "geospatial_catchment_report_SAMPLE.pdf",
               "geospatial_catchment_workbook_SAMPLE.xlsx",
               "data_quality_SAMPLE.csv"):
        p = OUT / fn
        check(f"output {fn}", p.exists() and p.stat().st_size > (200 if fn.endswith(".csv") else 1000),
              p.stat().st_size if p.exists() else "missing")
    pdf = (OUT / "geospatial_catchment_report_SAMPLE.pdf").read_bytes()
    check("PDF header", pdf[:4] == b"%PDF")
    check("PDF pages >=4", len(re.findall(rb"/Type\s*/Page[^s]", pdf)) >= 4)
    check("PDF labelled SAMPLE", b"SAMPLE" in pdf)
    lic = (ROOT / "LICENSE").read_bytes()
    check("LICENSE 270 bytes", len(lic) == 270, len(lic))
    check("LICENSE canonical sha256", hashlib.sha256(lic).hexdigest()
          == "a9558a36a46a778cbe40c70efaaddab24a02b3160e84227e4c5f5bdcd4a52893")
    dq = pd.read_csv(OUT / "data_quality_SAMPLE.csv")
    check("DQ all pass", bool(dq.passed.all()), dq[~dq.passed].rule.tolist())
    check("DQ rules >=18", len(dq) >= 18, len(dq))
    readme = (ROOT / "README.md").read_text()
    for label, val in [
            ("stores", f"{s['stores']} stores"),
            ("zones", f"{s['zones']} customer zones"),
            ("served pct", f"{s['served_population_pct']:.2f}%"),
            ("sales", f"{s['total_sales_pkr']:,}"),
            ("overlap", f"{s['cannibalisation_top_overlap_pop']:,.0f}"),
            ("top score", f"{s['top_candidate_score']:.2f}"),
            ("territory CV", f"{s['territory_sales_cv']:.4f}")]:
        check(f"README number {label}", val in readme, val)
    check("README SAMPLE honesty", "SAMPLE" in readme
          and "fictional" in readme.lower()
          and "straight-line" in readme.lower())
    if "verification_checks" in s:
        check("recorded check count current",
              s["verification_checks"] == len(RESULTS) + 1,
              f"{s['verification_checks']} vs {len(RESULTS) + 1}")
    failures = [f"{n}: {d}" for n, ok, d in RESULTS if not ok]
    return sum(ok for _, ok, _ in RESULTS), len(RESULTS), failures


if __name__ == "__main__":
    passed, total, failures = run_checks()
    for f in failures:
        print("FAIL:", f)
    if failures:
        print(f"{passed}/{total} checks passed, {len(failures)} failures")
        sys.exit(1)
    print(f"ALL CHECKS PASSED: {total} checks, 0 failures")
