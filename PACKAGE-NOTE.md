# P60 — Package Note (Fiverr-ready)

**Gig title:** I will build your store catchment & territory pack — Huff-model catchments, cannibalisation overlap, underserved zones and a scored new-store shortlist, verified three ways

**What the client gets:** from their store list (location, selling
area, sales, territory) plus customer zones (centroid, population,
income proxy): nearest-store and Huff-model catchment assignment,
catchment population and sales per 1,000 catchment population per
store, pairwise cannibalisation overlap, territory balance with
coefficient of variation, underserved zones, distance-band decay, and
a ranked new-store candidate shortlist with score components — as a
live-formula Excel workbook, a PDF report with a map-style chart,
tidy CSVs, SQL that recomputes every headline (haversine in SQL too),
and a rerunnable pipeline with a verification suite.

**Honest note (in the repo, stated plainly):** this is a sample
delivery on synthetic data — IndusMart Superstores, a fictional
Pakistani chain, 18 stores and 170 zones (seed 60), planted patterns
stated openly. The skill and method are real, the business is not.
The sample proves the method works: the Lahore Gulberg + Liberty
cannibalising pair found (1.61 km apart, 495,532-person overlap,
83.81% of the smaller catchment), territory sales CV 0.6543 with a
13.64x largest/smallest ratio, 75.49% population coverage, and
Bahawalpur Centre ranked #1 candidate (score 100.00, 1,088,609 people
within 10 km, nearest store 91.0 km).

## Tiers (Hashir's band)

| Tier | Price | Delivery | Includes |
|---|---|---|---|
| Basic | $20 | 2 days | Catchment assignment (nearest + Huff) and sales per 1,000 catchment population from the client's store/zone extract: tidy CSVs, definitions sheet, reconciliation check |
| Standard | $65 | 4 days | Everything in Basic + cannibalisation overlap, territory balance, underserved zones, distance-band decay, live-formula Excel workbook, PDF report + map chart, SQL recomputation of headlines |
| Premium | $140 | 6 days | Everything in Standard + scored new-store candidate shortlist, data-quality rules as code, rerunnable pipeline + verification suite for refresh, and 1 revision round |

**What's NOT included:** drive-time/road-network isochrones or paid
mapping APIs (this pack is straight-line distance; drive-time needs a
routing data source agreed first); site visits, rent negotiation or
payback forecasting; calibrating Huff exponents on loyalty data the
client does not supply; access to production POS systems or credential
handling — work runs on an extract the client exports.

**Delivery time note:** counts from the day the client shares the store
and zone extracts and confirms the definitions that decide the numbers
— catchment radius, Huff exponents, spend/capture assumptions,
candidate eligibility — not from order placement.

**Proof this service works:** this repo's SAMPLE — catchment population
reconciled to served population with no double-counting, headlines
recomputed independently by dict-loop, SQL (including a pure-SQL
haversine view) and pandas, every zone assignment checked row by row,
hand-computed variant inputs (haversine, Huff weights) checked,
workbook formulas live, headline numbers in the docs machine-checked
against the computed summary, data-quality rules as code over every
raw row.
