# P60 Method (SAMPLE)

## Distance
Straight-line haversine distance, Earth radius 6,371.0088 km, computed
identically in Python (`src/geo_model.py`), in pure SQL
(`store_zone_haversine` view in `sql/00_schema.sql`) and independently
in `src/checks.py`. This is **not** road distance or drive-time.

## Catchment assignment
- **Nearest store:** the closest store by straight-line km. A zone is
  *served* only if its nearest store is within the 25 km catchment
  radius; otherwise it is *unserved* and is never allocated to a far
  store.
- **Huff model:** for a served zone, P(zone → store) ∝
  selling_area¹ / max(distance, 0.5 km)² over stores within 25 km.
  The 0.5 km distance floor stops a store at a zone centroid taking
  infinite weight. Probabilities sum to 1 per served zone, so Huff
  catchment populations sum exactly to served population — overlapping
  stores share people instead of double-counting them.
- **Sales per 1,000 catchment population** = annual sales ÷ Huff
  catchment population × 1,000.

## Zone potential and capture (stated assumptions)
- Potential = population × PKR 15,000 × income_index/100 per year.
- Capture factor = 0.65 × exp(−nearest_km/15), zero beyond 25 km.
- Modelled captured spend per zone = potential × capture factor,
  allocated to stores by Huff probability. "Sales vs modelled %" compares
  SAMPLE actual sales with this modelled figure. These parameters are
  assumptions, not estimates fitted to observed flows.

## Cannibalisation
For each store pair, overlap population = Σ over zones of
min(p_a, p_b) × zone population. Reported also as % of the smaller
store's Huff catchment, with shared zones = zones where both
probabilities exceed 10%.

## Territory balance
Per territory: stores, sales, Huff catchment population, sales per
store, sales per 1,000 catchment population. Imbalance is summarised by
the coefficient of variation (population standard deviation ÷ mean)
across the 4 territories, plus the largest/smallest sales ratio.

## Underserved zones and distance bands
Underserved = nearest store more than 15 km away, ranked by population.
Distance bands (0–2, 2–5, 5–10, 10–15, 15–25, 25+ km) report zones,
population, potential, modelled captured spend and capture % — the
decay curve the capture assumption implies, shown rather than hidden.

## New-store candidate scoring
Eligible sites are zone centroids at least 10 km from every existing
store. Score (0–100, relative shortlist only):
- 40 × distance-weighted population within 10 km ÷ best eligible
  (weights exp(−d/5 km), so a dense centre outranks its own fringe);
- 25 × distance- and income-weighted population within 10 km ÷ best;
- 20 × min(nearest-store km, 60) ÷ 60;
- 15 × (1 − share of the 10 km population already within 10 km of an
  existing store).
No rent, staffing, sales-transfer or payback modelling. A score of
100 means "best on every component among eligible SAMPLE sites", not
"guaranteed success".

## Edge cases handled
Zone at a store centroid (distance floor), zone beyond every catchment
(unserved, capture zero), single-store territory (CV still defined),
candidate ties broken by distance-weighted population, Huff
probabilities checked to sum to 1 per served zone in SQL.
