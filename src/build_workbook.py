"""P60 live-formula workbook (SAMPLE). Derived cells are Excel formulas
(SUM/AVERAGE/STDEVP (legacy name, no _xlfn needed)/MAX/MIN only — no post-2007 functions, so no
_xlfn. prefix is needed), inputs are values."""
import json
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"
HDR = PatternFill("solid", fgColor="24507A")
HFONT = Font(bold=True, color="FFFFFF")
BOLD = Font(bold=True)
PKR, NUM, PCT = '#,##0', '#,##0.00', '0.00'


def _sheet(wb, title, df, money=(), nums=()):
    ws = wb.create_sheet(title)
    for j, col in enumerate(df.columns, 1):
        c = ws.cell(row=1, column=j, value=col)
        c.fill, c.font = HDR, HFONT
        ws.column_dimensions[get_column_letter(j)].width = min(
            34, max(13, len(str(col)) + 2))
    for i, row in enumerate(df.itertuples(index=False), 2):
        for j, v in enumerate(row, 1):
            c = ws.cell(row=i, column=j, value=v)
            if df.columns[j - 1] in money:
                c.number_format = PKR
            elif df.columns[j - 1] in nums:
                c.number_format = NUM
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    return ws


def build():
    s = json.loads((OUT / "geospatial_summary_SAMPLE.json").read_text())
    stores = pd.read_csv(OUT / "store_catchment_SAMPLE.csv")
    terr = pd.read_csv(OUT / "territory_balance_SAMPLE.csv")
    cand = pd.read_csv(OUT / "candidate_sites_SAMPLE.csv")
    bands = pd.read_csv(OUT / "distance_bands_SAMPLE.csv")
    zones = pd.read_csv(OUT / "zone_assignment_SAMPLE.csv")
    pairs = pd.read_csv(OUT / "cannibalisation_pairs_SAMPLE.csv").head(15)

    wb = Workbook()
    ws = wb.active
    ws.title = "Dashboard"
    ws.column_dimensions["A"].width = 52
    ws.column_dimensions["B"].width = 26
    ws["A1"] = "P60 Geospatial Store Catchment & Territory — SAMPLE"
    ws["A1"].font = Font(bold=True, size=14)
    ws["A2"] = ("IndusMart Superstores (fictional) · straight-line km, "
                "not drive-time · all data SAMPLE")
    n_stores, n_terr, n_cand = len(stores), len(terr), len(cand)
    # Stores sheet columns: A store_id ... annual_sales_pkr is col I (9th
    # in store_catchment_SAMPLE.csv order); resolve by name instead.
    sales_col = get_column_letter(list(stores.columns).index(
        "annual_sales_pkr") + 1)
    catch_col = get_column_letter(list(stores.columns).index(
        "huff_catchment_pop") + 1)
    t_sales = get_column_letter(list(terr.columns).index("sales_pkr") + 1)
    rows = [
        ("Stores (SAMPLE)", f"=COUNTA(Stores!A2:A{n_stores + 1})", '#,##0'),
        ("Customer zones (SAMPLE)", f"=COUNTA(Zones!A2:A{len(zones) + 1})",
         '#,##0'),
        ("Total zone population", s["total_population"], PKR),
        ("Served population (<=25 km)", s["served_population"], PKR),
        ("Served population %", "=100*B7/B6", PCT),
        ("Underserved population (>15 km)",
         s["underserved_population_gt15km"], PKR),
        ("Total annual sales (PKR)",
         f"=SUM(Stores!{sales_col}2:{sales_col}{n_stores + 1})", PKR),
        ("Huff catchment population (total)",
         f"=SUM(Stores!{catch_col}2:{catch_col}{n_stores + 1})", PKR),
        ("Sales per 1,000 catchment pop (PKR)", "=1000*B10/B11", PKR),
        ("Territory sales CV",
         f"=STDEVP(Territories!{t_sales}2:{t_sales}{n_terr + 1})"
         f"/AVERAGE(Territories!{t_sales}2:{t_sales}{n_terr + 1})", '0.0000'),
        ("Territory max/min sales ratio",
         f"=MAX(Territories!{t_sales}2:{t_sales}{n_terr + 1})"
         f"/MIN(Territories!{t_sales}2:{t_sales}{n_terr + 1})", NUM),
        ("Top candidate score", f"=MAX(Candidates!{get_column_letter(list(cand.columns).index('total_score') + 1)}2:{get_column_letter(list(cand.columns).index('total_score') + 1)}{n_cand + 1})", NUM),
        ("Captured % of zone potential (modelled)",
         s["capture_pct_of_potential"], PCT),
        ("Verification checks passed", s.get("verification_checks", ""),
         '#,##0'),
    ]
    for i, (label, val, fmt) in enumerate(rows, 4):
        ws.cell(row=i, column=1, value=label).font = BOLD
        c = ws.cell(row=i, column=2, value=val)
        c.number_format = fmt
        c.alignment = Alignment(horizontal="right")
    notes = [
        f"Top cannibalisation pair: {s['cannibalisation_top_pair']} "
        f"({s['cannibalisation_top_distance_km']:.2f} km apart, overlap "
        f"{s['cannibalisation_top_overlap_pop']:,.0f} people).",
        f"#1 candidate: {s['top_candidate_zone']} — score "
        f"{s['top_candidate_score']:.2f}, "
        f"{s['top_candidate_pop_10km']:,} people within 10 km, nearest "
        f"store {s['top_candidate_nearest_store_km']:.1f} km.",
        "Huff model: P proportional to area / distance^2 within 25 km. "
        "Relative scores only — not a sales forecast. See Notes sheet.",
    ]
    for i, t in enumerate(notes, 19):
        ws.cell(row=i, column=1, value=t)

    _sheet(wb, "Stores", stores,
           money=("annual_sales_pkr", "modelled_captured_pkr",
                  "sales_per_1000_catchment_pop_pkr", "sales_per_sqft_pkr"),
           nums=("huff_catchment_pop", "sales_vs_modelled_pct"))
    _sheet(wb, "Territories", terr, money=("sales_pkr", "sales_per_store_pkr"),
           nums=("huff_catchment_pop",))
    cws = _sheet(wb, "Candidates", cand,
                 nums=("total_score", "score_population", "score_income",
                       "score_distance", "score_low_overlap"))
    # Live check: total = sum of components, per candidate row.
    comp = [get_column_letter(list(cand.columns).index(c) + 1) for c in
            ("score_population", "score_income", "score_distance",
             "score_low_overlap")]
    tot = get_column_letter(list(cand.columns).index("total_score") + 1)
    chk = len(cand.columns) + 1
    cws.cell(row=1, column=chk, value="score_check_must_be_0").fill = HDR
    cws.cell(row=1, column=chk).font = HFONT
    for i in range(2, len(cand) + 2):
        cws.cell(row=i, column=chk,
                 value=f"={tot}{i}-({'+'.join(f'{c}{i}' for c in comp)})")
    _sheet(wb, "Distance bands", bands,
           money=("potential_pkr", "captured_pkr"),
           nums=("capture_pct_of_potential",))
    _sheet(wb, "Cannibalisation", pairs,
           nums=("store_distance_km", "overlap_population",
                 "overlap_pct_of_smaller_catchment"))
    _sheet(wb, "Zones", zones, money=("potential_pkr", "captured_pkr"),
           nums=("nearest_km", "huff_top_probability", "capture_factor"))

    ws = wb.create_sheet("Notes & definitions")
    ws.column_dimensions["A"].width = 110
    lines = [
        "P60 Geospatial Store Catchment & Territory Pack — SAMPLE",
        "IndusMart Superstores is fictional. Store coordinates sit near "
        "real Pakistani city centres (SAMPLE locations); zones, "
        "populations, income proxies and sales are invented (seed 60).",
        "Distance = straight-line haversine km, NOT drive-time or road "
        "distance. A real engagement should use drive-time isochrones.",
        "Catchment radius 25 km: zones farther than that from every store "
        "are unserved, never silently allocated to a distant store.",
        "Huff model: P(zone -> store) proportional to selling area^1 / "
        "max(distance, 0.5 km)^2 over stores within 25 km.",
        "Zone potential = population x PKR 15,000 x income_index/100 "
        "(SAMPLE spend assumption). Capture factor = 0.65 x "
        "exp(-nearest_km/15), zero beyond 25 km.",
        "Sales per 1,000 catchment population uses Huff catchment "
        "population, so overlapping stores share people probabilistically.",
        "Cannibalisation overlap = sum over zones of min(p_a, p_b) x "
        "population; shared zones = both probabilities above 10%.",
        "Territory CV = population standard deviation / mean across the "
        "four territories (sales and catchment population).",
        "Candidate score (0-100, relative): distance-weighted population "
        "within 10 km (40) + distance/income-weighted population (25) + distance from nearest store "
        "capped at 60 km (20) + low overlap with served population (15). "
        "It ranks sites; it does not forecast sales, rent or payback.",
        "Never claimed as real client work.",
    ]
    for i, t in enumerate(lines, 1):
        c = ws.cell(row=i, column=1, value=t)
        c.alignment = Alignment(wrap_text=True, vertical="top")
        ws.row_dimensions[i].height = 30 if len(t) > 110 else 16
    ws["A1"].font = Font(bold=True, size=13)

    path = OUT / "geospatial_catchment_workbook_SAMPLE.xlsx"
    wb.save(path)
    return path


if __name__ == "__main__":
    print(build())
