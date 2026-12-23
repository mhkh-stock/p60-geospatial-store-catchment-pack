# P60 Data Dictionary (SAMPLE)

All data is SAMPLE. IndusMart Superstores is fictional; store
coordinates sit near real Pakistani city centres (SAMPLE locations),
everything else is invented (seed 60).

## data/raw/stores_SAMPLE.csv (18 rows)
| Column | Meaning |
|---|---|
| store_id | S01–S18 |
| store_name | SAMPLE store name (city + area) |
| city | City label |
| territory | South / Central / North / West |
| lat, lon | SAMPLE store location, decimal degrees |
| selling_area_sqft | Selling area; Huff attractiveness input |
| opened_year | SAMPLE opening year |
| annual_sales_pkr | SAMPLE annual sales, PKR (whole thousands) |

## data/raw/customer_zones_SAMPLE.csv (170 rows)
| Column | Meaning |
|---|---|
| zone_id | Z001–Z170 |
| zone_name | "<anchor> Zone NN (SAMPLE)" |
| anchor_city | City cluster the zone belongs to (incl. store-less Bahawalpur, Sukkur, Sargodha, Abbottabad) |
| postal_code_SAMPLE | Invented 5-digit SAMPLE postal code — not a real Pakistan Post code for that place |
| lat, lon | SAMPLE zone centroid, decimal degrees |
| population | SAMPLE zone population |
| income_index | SAMPLE income proxy, 100 = average |

## Outputs (all *_SAMPLE.*)
- `geospatial_summary_SAMPLE.json` — headline numbers + assumptions.
- `store_catchment_SAMPLE.csv` — per store: Huff/nearest catchment
  population, modelled captured spend, sales per 1,000 catchment
  population, sales vs modelled %, sales per sq ft.
- `territory_balance_SAMPLE.csv` — per territory balance table.
- `cannibalisation_pairs_SAMPLE.csv` — store pairs with overlap > 0.
- `underserved_zones_SAMPLE.csv` — zones >15 km from any store.
- `candidate_sites_SAMPLE.csv` — top 20 candidate sites with score
  components.
- `distance_bands_SAMPLE.csv` — decay by nearest-store distance band.
- `zone_assignment_SAMPLE.csv` — every zone: nearest store, Huff top
  store/probability, potential, capture factor, captured spend.
- `data_quality_SAMPLE.csv` — 22 data-quality rules and pass flags.
- `geospatial_catchment_workbook_SAMPLE.xlsx` — live-formula workbook.
- `geospatial_catchment_report_SAMPLE.pdf` + 4 chart PNGs.

## Database
`data/processed/indusmart_SAMPLE.db` is rebuildable from the raw CSVs
via `sql/00_schema.sql` and is not shipped. Tables: `stores`,
`customer_zones`, `store_zone` (pairs within 25 km with Huff
probability); view `store_zone_haversine` recomputes distance in SQL.
