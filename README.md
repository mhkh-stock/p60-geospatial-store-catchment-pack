# P60 — Geospatial Store Catchment & Territory Pack: who serves whom, where stores cannibalise, where the next store goes

**Client (SAMPLE):** IndusMart Superstores — fictional Pakistani retail
chain · **Data:** 18 stores, 170 customer zones, 4 territories,
11,610,290 SAMPLE zone population · **Status: SAMPLE delivery on DEMO
data**
**Tools:** Python (pandas) · SQLite SQL (haversine in SQL too) · Excel
live formulas · reportlab · matplotlib
**Deliverable:** nearest-store and Huff-model catchment assignment,
catchment population and sales per 1,000 catchment population,
cannibalisation overlap between nearby stores, territory balance
(coefficient of variation), underserved zones, distance-band decay and
a scored new-store candidate shortlist — as CSVs + summary JSON +
`outputs/geospatial_catchment_workbook_SAMPLE.xlsx` (live-formula
dashboard) + `outputs/geospatial_catchment_report_SAMPLE.pdf` +
4 charts (incl. a map-style scatter with catchment rings) + rerunnable
pipeline with an independent verification suite

> ⚠️ **What this is and is not.** IndusMart Superstores is a fictional
> company and every number comes from synthetic data (seed 60) with
> openly planted patterns: two Lahore stores cannibalising each other,
> a large unserved Bahawalpur population cluster, and a one-store West
> territory. Store coordinates sit near real Pakistani city centres
> (SAMPLE locations); zones, populations, income proxies and sales are
> invented. This is never claimed as real client work. Distances are
> **straight-line** haversine km, not drive-time — a real engagement
> should use road/drive-time isochrones and calibrate the model on
> observed customer flows (loyalty/postcode data).

I built this pack the way I would deliver it to a paying client: every
headline is computed three ways — pandas, the SQL in `sql/` run against
the SQLite database (including a pure-SQL haversine view), and a plain
dict-loop recomputation in `src/checks.py` — plus hand-computed variant
inputs (haversine edge cases, Huff weights) that catch the classic
catchment-analysis mistakes.

## Business question it answers

> "Which customers does each store actually serve, which stores are
> stealing each other's catchment, are our territories balanced — and
> where should the next store go?"

## Findings (computed from the SAMPLE data)

- **Coverage:** 8,764,066 of 11,610,290 people (**75.49%**) live within
  25 km of a store; 34 of 170 zones are unserved and 2,950,502 people
  live more than 15 km from the nearest store. Total SAMPLE sales
  **PKR 61,389,576,000**; modelled capture is 34.99% of zone potential.
- **Cannibalisation: Lahore Gulberg + Lahore Liberty** sit 1.61 km
  apart, share 21 zones (both Huff probabilities above 10%) and overlap
  on **495,532** people — 83.81% of the smaller catchment. Both trade
  below their modelled catchment; one of them is mostly re-serving the
  other's customers.
- **Territory imbalance:** sales CV **0.6543**, catchment-population CV
  0.6384, largest/smallest territory sales ratio 13.64x (Central vs the
  one-store West). Territory targets set as if territories were equal
  would be unfair in both directions.
- **New-store candidate #1: Bahawalpur Centre Zone (SAMPLE)** — score
  **100.00**/100 (it sets the normalisation maximum on both population
  components), 1,088,609 people within 10 km, nearest existing store
  91.0 km away. Runner-up Bahawalpur Zone 04 (SAMPLE) scores 96.64.
  Scores rank sites relative to each other; they are not a sales
  forecast.
- **Sales intensity:** Lahore DHA leads at PKR 9,257,095 per 1,000
  catchment population; Peshawar University Town is lowest at
  PKR 4,645,743 — a 2x spread that raw sales league tables hide.
- **Distance decay:** captured share of zone potential falls from
  59.43% within 2 km of a store to 29.12% at 10–15 km, and to zero
  beyond the 25 km catchment radius (unserved, not allocated).

## Definitions that decide the numbers

Catchment radius 25 km straight-line; zones beyond it from every store
are unserved. Huff model: P(zone → store) proportional to selling
area¹ / max(distance, 0.5 km)² over stores within 25 km. Zone potential
= population × PKR 15,000 × income_index/100 (SAMPLE spend assumption);
capture factor = 0.65 × exp(−nearest_km/15), zero beyond 25 km.
Cannibalisation overlap = Σ min(p_a, p_b) × zone population. Territory
CV = population standard deviation ÷ mean across the 4 territories.
Candidate score (0–100, relative): distance-weighted population within
10 km (40) + distance/income-weighted population (25) + distance from
nearest store capped at 60 km (20) + low overlap with already-served
population (15); eligible sites are zone centroids ≥10 km from every
store. Full definitions and edge cases: `docs/method.md`.

## Structure

```
data/raw/       SAMPLE stores + customer zones CSVs
data/processed/ SQLite DB (rebuildable, not shipped)
sql/            00 schema+SQL haversine view, 01 catchment,
                02 cannibalisation, 03 territory/underserved
src/            geo_model, generate_data, metrics, data_quality, charts,
                build_workbook, build_report, checks, run_all
outputs/        summary JSON, CSVs, workbook, PDF report, 4 charts
docs/           data_dictionary.md, method.md
```

## How to rebuild

```bash
python src/run_all.py
```

Generates the SAMPLE data (seed 60), builds the SQLite database from
`sql/00_schema.sql`, computes catchments/overlap/territories/candidates,
runs data-quality rules, writes CSVs/JSON/charts/workbook/report, then
runs the verification suite.

## Honesty notes

- SAMPLE synthetic data, fictional company; never real client work.
- Straight-line distance, not drive-time or road distance; rivers,
  congestion and one-way systems are invisible to this model.
- Huff exponents, spend per capita and the capture curve are stated
  assumptions, not estimates fitted to observed customer flows.
- Candidate scores are a relative shortlist — no rent, staffing,
  cannibalisation-loss or payback modelling.
- Planted patterns are stated openly; finding them proves the method
  detects them, not that any real chain has them.
