"""P60 PDF report (SAMPLE) via reportlab."""
import json
from pathlib import Path

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (Image, PageBreak, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"
NAVY = colors.HexColor("#24507A")


def _table(df, widths=None):
    data = [[str(c) for c in df.columns]] + [
        [f"{v:,.0f}" if isinstance(v, (int, float)) and abs(v) >= 100
         else f"{v:,.2f}" if isinstance(v, float) else str(v)
         for v in row] for row in df.itertuples(index=False)]
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#B9C4D0")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.white, colors.HexColor("#EEF3F8")]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    return t


def build():
    s = json.loads((OUT / "geospatial_summary_SAMPLE.json").read_text())
    stores = pd.read_csv(OUT / "store_catchment_SAMPLE.csv")
    terr = pd.read_csv(OUT / "territory_balance_SAMPLE.csv")
    cand = pd.read_csv(OUT / "candidate_sites_SAMPLE.csv").head(10)
    bands = pd.read_csv(OUT / "distance_bands_SAMPLE.csv")
    under = pd.read_csv(OUT / "underserved_zones_SAMPLE.csv").head(10)
    pairs = pd.read_csv(OUT / "cannibalisation_pairs_SAMPLE.csv").head(8)
    st = getSampleStyleSheet()
    H, B = st["Heading1"], st["BodyText"]
    story = [
        Paragraph("P60 — Geospatial Store Catchment &amp; Territory Pack "
                  "(SAMPLE)", H),
        Paragraph(
            f"<b>Client (SAMPLE):</b> {s['company_SAMPLE']} — a fictional "
            f"Pakistani retail chain, {s['stores']} stores, {s['zones']} "
            f"customer zones, {s['territories']} territories. Store "
            "coordinates sit near real city centres (SAMPLE locations); "
            "populations, income proxies and sales are synthetic "
            "(seed 60) with openly planted patterns. Never real client "
            "work. Distances are straight-line haversine km, not "
            "drive-time.", B),
        Spacer(1, 4 * mm),
        Paragraph("Headlines", st["Heading2"]),
        Paragraph(
            f"Served population {s['served_population']:,} of "
            f"{s['total_population']:,} ({s['served_population_pct']:.2f}%) "
            f"within 25 km of a store; {s['unserved_zones']} zones are "
            f"unserved and {s['underserved_population_gt15km']:,} people "
            "live more than 15 km from the nearest store. Total SAMPLE "
            f"sales PKR {s['total_sales_pkr']:,}; modelled capture is "
            f"{s['capture_pct_of_potential']:.2f}% of zone potential.", B),
        Paragraph(
            f"<b>Cannibalisation:</b> {s['cannibalisation_top_pair']} are "
            f"{s['cannibalisation_top_distance_km']:.2f} km apart, share "
            f"{s['cannibalisation_top_shared_zones']} zones (both Huff "
            f"probabilities above 10%) and overlap on "
            f"{s['cannibalisation_top_overlap_pop']:,.0f} people — "
            f"{s['cannibalisation_top_overlap_pct_smaller']:.2f}% of the "
            "smaller catchment.", B),
        Paragraph(
            f"<b>Territory imbalance:</b> sales CV "
            f"{s['territory_sales_cv']:.4f}, catchment-population CV "
            f"{s['territory_catchment_pop_cv']:.4f}, largest/smallest "
            f"territory sales ratio {s['territory_max_min_sales_ratio']:.2f}x "
            f"({s['largest_territory']} vs {s['smallest_territory']}).", B),
        Paragraph(
            f"<b>New-store candidate #1:</b> {s['top_candidate_zone']} — "
            f"score {s['top_candidate_score']:.2f}/100, "
            f"{s['top_candidate_pop_10km']:,} people within 10 km, nearest "
            f"existing store {s['top_candidate_nearest_store_km']:.1f} km "
            f"away. Runner-up: {s['second_candidate_zone']} "
            f"({s['second_candidate_score']:.2f}). Scores rank sites "
            "relative to each other; they are not sales forecasts.", B),
        Paragraph(
            f"<b>Sales intensity:</b> {s['top_store_sales_per_1000']} leads "
            f"at PKR {s['top_store_sales_per_1000_pkr']:,.0f} per 1,000 "
            f"catchment population; {s['bottom_store_sales_per_1000']} is "
            f"lowest at PKR {s['bottom_store_sales_per_1000_pkr']:,.0f}. "
            f"Capture decays from {s['band_capture_0_2km_pct']:.2f}% of "
            f"potential within 2 km to {s['band_capture_10_15km_pct']:.2f}% "
            "at 10-15 km.", B),
        Spacer(1, 3 * mm),
        Image(str(OUT / "catchment_map_SAMPLE.png"), width=170 * mm,
              height=132 * mm),
        PageBreak(),
        Paragraph("Store catchments (Huff assignment)", st["Heading2"]),
        Paragraph("P(zone to store) is proportional to selling area / "
                  "distance squared over stores within 25 km. Sales per "
                  "1,000 uses Huff catchment population, so overlapping "
                  "stores share people probabilistically rather than "
                  "double-counting them.", B),
        Spacer(1, 3 * mm),
        _table(stores[["store_name", "territory", "annual_sales_pkr",
                       "huff_catchment_pop",
                       "sales_per_1000_catchment_pop_pkr",
                       "sales_vs_modelled_pct"]].round(0)),
        Spacer(1, 4 * mm),
        Paragraph("Cannibalisation pairs (top 8 by overlap)", st["Heading2"]),
        _table(pairs[["store_a_name", "store_b_name", "store_distance_km",
                      "shared_zones_both_p_gt_10pct", "overlap_population",
                      "overlap_pct_of_smaller_catchment"]].round(2)),
        PageBreak(),
        Paragraph("Territory balance", st["Heading2"]),
        _table(terr.round(0)),
        Spacer(1, 3 * mm),
        Image(str(OUT / "territory_balance_SAMPLE.png"), width=165 * mm,
              height=95 * mm),
        Spacer(1, 3 * mm),
        Paragraph("Distance-band decay", st["Heading2"]),
        _table(bands.round(2)),
        Spacer(1, 3 * mm),
        Image(str(OUT / "distance_band_decay_SAMPLE.png"), width=165 * mm,
              height=95 * mm),
        PageBreak(),
        Paragraph("Underserved zones (top 10 by population, &gt;15 km)",
                  st["Heading2"]),
        _table(under[["zone_name", "population", "income_index",
                      "nearest_store_id", "nearest_km"]].round(1)),
        Spacer(1, 4 * mm),
        Paragraph("New-store candidate shortlist (top 10)", st["Heading2"]),
        Paragraph("Score = distance-weighted population within 10 km (40) + "
                  "distance/income-weighted "
                  "population (25) + distance from nearest store capped at "
                  "60 km (20) + low overlap with already-served population "
                  "(15). Eligible sites are zone centroids at least 10 km "
                  "from every existing store.", B),
        Spacer(1, 3 * mm),
        _table(cand[["rank", "zone_name", "pop_within_10km",
                     "nearest_store_km", "total_score"]].round(2)),
        Spacer(1, 3 * mm),
        Image(str(OUT / "candidate_scores_SAMPLE.png"), width=170 * mm,
              height=99 * mm),
        PageBreak(),
        Paragraph("Method, assumptions &amp; honesty notes", st["Heading2"]),
        Paragraph(
            "Straight-line haversine distance throughout — not road "
            "distance or drive-time; rivers, congestion and one-way "
            "systems are invisible to this SAMPLE model. Catchment radius "
            "25 km; zones beyond it are unserved, never allocated to a "
            "far store. Huff exponents (area 1, distance 2), spend per "
            "capita PKR 15,000 at income index 100, capture factor "
            "0.65 x exp(-nearest_km/15) are stated assumptions, not "
            "estimates fitted to observed customer flows — a real "
            "engagement would calibrate them on loyalty/postcode data. "
            "Candidate scores are a relative shortlist, not a forecast of "
            "sales, rent, cannibalisation loss or payback. Planted "
            "patterns (Lahore pair, Bahawalpur gap, one-store West "
            "territory) are stated openly; finding them proves the method "
            "detects them, not that any real chain has them. "
            f"Verification: {s.get('verification_checks', '')} independent "
            "checks (dict-loop recomputation, SQL haversine, hand-computed "
            "variants) — see src/checks.py.", B),
    ]
    path = OUT / "geospatial_catchment_report_SAMPLE.pdf"
    SimpleDocTemplate(str(path), pagesize=A4,
                      title="P60 Geospatial Catchment (SAMPLE)",
                      author="Hashir — SAMPLE pack").build(story)
    return path


if __name__ == "__main__":
    print(build())
