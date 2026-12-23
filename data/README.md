# P60 Data (SAMPLE)

Everything here is SAMPLE data for the fictional IndusMart Superstores
chain. Never real client data.

- `raw/stores_SAMPLE.csv` — 18 SAMPLE stores. Coordinates sit near real
  Pakistani city centres (SAMPLE locations); names, areas, opening
  years and sales are invented.
- `raw/customer_zones_SAMPLE.csv` — 170 SAMPLE customer zones around 13
  city anchors (including store-less Bahawalpur, Sukkur, Sargodha and
  Abbottabad, which is where the candidate/underserved story comes
  from). Centroids, populations, income proxies and postal codes are
  invented; postal codes are labelled `postal_code_SAMPLE` and are not
  real Pakistan Post codes.
- `processed/indusmart_SAMPLE.db` — SQLite database rebuilt by
  `python src/run_all.py` from `sql/00_schema.sql`; rebuildable and
  not shipped.

Generation is deterministic: `src/generate_data.py`, seed 60, with
planted patterns stated in the project README (Lahore cannibalising
pair, Bahawalpur gap, one-store West territory).
