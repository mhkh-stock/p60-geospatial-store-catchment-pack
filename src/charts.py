"""P60 charts (SAMPLE): map-style scatter, territory balance,
distance-band decay, candidate scores. Straight-line km, not drive-time."""
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import Ellipse

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"
NAVY, TEAL, ORANGE, GREY = "#24507A", "#1B998B", "#E4572E", "#8A8D93"


def _save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / name, dpi=160)
    plt.close(fig)
    return name


def build():
    s = json.loads((OUT / "geospatial_summary_SAMPLE.json").read_text())
    stores = pd.read_csv(ROOT / "data/raw/stores_SAMPLE.csv")
    zones = pd.read_csv(OUT / "zone_assignment_SAMPLE.csv")
    terr = pd.read_csv(OUT / "territory_balance_SAMPLE.csv")
    bands = pd.read_csv(OUT / "distance_bands_SAMPLE.csv")
    cand = pd.read_csv(OUT / "candidate_sites_SAMPLE.csv").head(10)
    names = []

    # 1. Map-style scatter: zones (size=population), stores, rings.
    fig, ax = plt.subplots(figsize=(9, 7))
    served = zones[zones.served == 1]
    unserved = zones[zones.served == 0]
    ax.scatter(served.lon, served.lat, s=served.population / 2500,
               c=TEAL, alpha=0.55, label="Served zone (<=25 km)")
    ax.scatter(unserved.lon, unserved.lat, s=unserved.population / 2500,
               c=ORANGE, alpha=0.75, label="Unserved zone (>25 km)")
    ax.scatter(stores.lon, stores.lat, marker="*", s=260, c=NAVY,
               edgecolors="white", linewidths=0.6, zorder=5,
               label="IndusMart store (SAMPLE)")
    # Catchment rings (5/10 km, degree-approx) on the cannibalising pair
    # and the #1 candidate, so the map stays readable.
    ring_pts = stores[stores.store_name.isin(
        ["Lahore Gulberg", "Lahore Liberty"])][["lat", "lon"]].values.tolist()
    top = cand.iloc[0]
    ring_pts.append([top.lat, top.lon])
    for lat, lon in ring_pts:
        for km in (5, 10):
            ax.add_patch(Ellipse(
                (lon, lat), width=2 * km / (111.32 * math.cos(math.radians(lat))),
                height=2 * km / 110.57, fill=False, ls="--",
                ec=GREY, lw=0.8, alpha=0.8))
    ax.annotate("Gulberg + Liberty\n(cannibalising pair)",
                xy=(74.35, 31.52), xytext=(72.6, 32.6),
                arrowprops=dict(arrowstyle="->", color=GREY), fontsize=9)
    ax.annotate(f"#1 candidate:\n{top.zone_name}",
                xy=(top.lon, top.lat), xytext=(68.2, 28.4),
                arrowprops=dict(arrowstyle="->", color=ORANGE, shrinkB=2), fontsize=9)
    for city, g in stores.groupby("city"):
        r = g.iloc[0]
        ax.annotate(city, (r.lon, r.lat), fontsize=7,
                    xytext=(3, 3), textcoords="offset points")
    ax.set_xlabel("Longitude"); ax.set_ylabel("Latitude")
    ax.set_title("IndusMart stores & customer zones — SAMPLE locations\n"
                 "bubble size = zone population; inset shows 5/10 km "
                 "straight-line rings")
    ax.legend(fontsize=8, loc="center left",
              bbox_to_anchor=(0.01, 0.34)); ax.grid(alpha=0.25)
    # Zoom inset: Lahore cannibalising pair with visible catchment rings
    # (5/10 km rings are sub-pixel at country scale).
    ins = fig.add_axes([0.10, 0.52, 0.27, 0.27])
    lz = zones[(zones.lon.between(74.15, 74.55))
               & (zones.lat.between(31.35, 31.65))]
    ins.scatter(lz.lon, lz.lat, s=lz.population / 2500, c=TEAL, alpha=0.55)
    ls = stores[stores.city == "Lahore"]
    ins.scatter(ls.lon, ls.lat, marker="*", s=180, c=NAVY,
                edgecolors="white", linewidths=0.6, zorder=5)
    for _, r in ls[ls.store_name.isin(
            ["Lahore Gulberg", "Lahore Liberty"])].iterrows():
        for km in (5, 10):
            ins.add_patch(Ellipse(
                (r.lon, r.lat),
                width=2 * km / (111.32 * math.cos(math.radians(r.lat))),
                height=2 * km / 110.57, fill=False, ls="--",
                ec=ORANGE, lw=1.0, alpha=0.9))
        ins.annotate(r.store_name.replace("Lahore ", ""), (r.lon, r.lat),
                     fontsize=7, xytext=(3, 3), textcoords="offset points")
    ins.set_xlim(74.15, 74.55); ins.set_ylim(31.35, 31.65)
    ins.set_title("Lahore pair zoom: 5/10 km rings", fontsize=8)
    ins.tick_params(labelsize=6); ins.grid(alpha=0.25)
    names.append(_save(fig, "catchment_map_SAMPLE.png"))

    # 2. Territory balance: sales vs catchment population (indexed).
    fig, ax = plt.subplots(figsize=(8, 4.6))
    x = range(len(terr))
    w = 0.38
    ax.bar([i - w / 2 for i in x], terr.sales_pkr / 1e9, w,
           color=NAVY, label="Sales (PKR bn)")
    ax2 = ax.twinx()
    ax2.bar([i + w / 2 for i in x], terr.huff_catchment_pop / 1e6, w,
            color=TEAL, label="Huff catchment pop (m)")
    ax.set_xticks(list(x)); ax.set_xticklabels(
        [f"{t}\n({n} stores)" for t, n in zip(terr.territory, terr.stores)])
    ax.set_ylabel("Sales PKR bn"); ax2.set_ylabel("Catchment pop (millions)")
    ax.set_title(f"Territory balance — SAMPLE (sales CV "
                 f"{s['territory_sales_cv']:.2f}, max/min "
                 f"{s['territory_max_min_sales_ratio']:.1f}x)")
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, fontsize=8); ax.grid(axis="y", alpha=0.25)
    names.append(_save(fig, "territory_balance_SAMPLE.png"))

    # 3. Distance-band decay.
    fig, ax = plt.subplots(figsize=(8, 4.6))
    ax.bar(bands.band, bands.population / 1e6, color=TEAL, alpha=0.75,
           label="Zone population (m)")
    ax2 = ax.twinx()
    ax2.plot(bands.band, bands.capture_pct_of_potential, color=ORANGE,
             marker="o", lw=2.2, label="Captured % of potential")
    ax.set_xlabel("Distance to nearest store (straight-line km)")
    ax.set_ylabel("Population (millions)")
    ax2.set_ylabel("Captured % of zone potential")
    ax.set_title("Distance-band decay — SAMPLE\ncapture falls with distance; "
                 "25+ km zones are unserved")
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, fontsize=8); ax.grid(axis="y", alpha=0.25)
    names.append(_save(fig, "distance_band_decay_SAMPLE.png"))

    # 4. Candidate scores, stacked components.
    fig, ax = plt.subplots(figsize=(8.6, 5))
    c = cand.iloc[::-1]
    left = [0] * len(c)
    for col, colour, label in [
            ("score_population", NAVY, "Wtd population 10 km (40)"),
            ("score_income", TEAL, "Wtd income pop (25)"),
            ("score_distance", ORANGE, "Distance from stores (20)"),
            ("score_low_overlap", GREY, "Low overlap (15)")]:
        ax.barh(c.zone_name, c[col], left=left, color=colour, label=label)
        left = [a + b for a, b in zip(left, c[col])]
    for i, v in enumerate(c.total_score):
        ax.text(v + 0.7, i, f"{v:.1f}", va="center", fontsize=9)
    ax.set_xlabel("Candidate score (0-100, relative shortlist score)")
    ax.set_title("New-store candidate shortlist — SAMPLE\n"
                 "relative score, not a sales forecast")
    ax.legend(fontsize=8, loc="lower right"); ax.grid(axis="x", alpha=0.25)
    names.append(_save(fig, "candidate_scores_SAMPLE.png"))
    return names


if __name__ == "__main__":
    print(build())
