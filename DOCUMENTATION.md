# P60 Documentation (SAMPLE)

## What this pack is
A geospatial store-catchment and territory analysis for a fictional
Pakistani retail chain (IndusMart Superstores), 18 stores, 170 customer
zones, 4 territories, synthetic data (seed 60). It demonstrates the
method a client would receive on their own store/zone extracts.
Distances are straight-line haversine km, not drive-time.

## Pipeline
`python src/run_all.py` runs, in order: generate_data (seeded SAMPLE
CSVs) → metrics (SQLite DB from sql/00_schema.sql, catchments, overlap,
territories, bands, candidates, summary JSON + CSVs) → data_quality
(22 rules as code) → charts (4 PNG) → build_workbook (live-formula
xlsx) → build_report (PDF) → checks (independent verification; count
recorded in the summary, workbook/report rebuilt, checks re-run).

## Key outputs
- outputs/geospatial_summary_SAMPLE.json — headline numbers
- outputs/store_catchment_SAMPLE.csv, territory_balance_SAMPLE.csv,
  cannibalisation_pairs_SAMPLE.csv, underserved_zones_SAMPLE.csv,
  candidate_sites_SAMPLE.csv, distance_bands_SAMPLE.csv,
  zone_assignment_SAMPLE.csv, data_quality_SAMPLE.csv
- outputs/geospatial_catchment_workbook_SAMPLE.xlsx — Dashboard (live
  formulas), Stores, Territories, Candidates (with live score-check
  column), Distance bands, Cannibalisation, Zones, Notes & definitions
- outputs/geospatial_catchment_report_SAMPLE.pdf + 4 chart PNGs
  (catchment map with 5/10 km rings, territory balance, distance-band
  decay, candidate scores)

## Definitions
See docs/method.md (Huff model, capture curve, overlap, CV, candidate
score) and docs/data_dictionary.md (every raw column). Package tiers:
PACKAGE-NOTE.md. Data provenance: data/README.md.

## Honesty
SAMPLE synthetic data, fictional company, planted patterns stated in
README.md. Never real client work. Straight-line distance only;
candidate scores are a relative shortlist, not a sales forecast.
