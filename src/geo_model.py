"""Shared geospatial model constants + primitives (P60 SAMPLE).

IndusMart Superstores is a fictional Pakistani retail chain. Every
location, population and sales figure in this pack is SAMPLE data.
Distances are straight-line (haversine), NOT drive-time.
"""
import math

EARTH_R_KM = 6371.0088
CATCHMENT_RADIUS_KM = 25.0      # stores beyond this get no Huff share
HUFF_ALPHA = 1.0                # attractiveness exponent (selling area)
HUFF_BETA = 2.0                 # distance-decay exponent
DIST_FLOOR_KM = 0.5             # avoids divide-by-zero at a store's door
SPEND_PER_CAPITA_PKR = 15_000   # SAMPLE annual grocery spend at income=100
CAPTURE_AT_ZERO = 0.65          # max share of zone potential captured
CAPTURE_DECAY_KM = 15.0         # e-folding distance for capture factor


def haversine_km(lat1, lon1, lat2, lon2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_R_KM * math.asin(min(1.0, math.sqrt(a)))


def zone_potential_pkr(population, income_index):
    return population * SPEND_PER_CAPITA_PKR * income_index / 100.0


def capture_factor(nearest_km):
    """Share of a zone's potential the chain captures at all.

    0.65 at the store door, decaying exponentially; zero beyond the
    catchment radius (zone is unserved, not silently allocated)."""
    if nearest_km > CATCHMENT_RADIUS_KM:
        return 0.0
    return CAPTURE_AT_ZERO * math.exp(-nearest_km / CAPTURE_DECAY_KM)


def huff_probabilities(zone, stores):
    """Huff-style choice probabilities for one zone over nearby stores.

    P(store) proportional to area^alpha / max(dist, floor)^beta,
    stores beyond CATCHMENT_RADIUS_KM excluded. Returns {store_id: p};
    empty dict means the zone is unserved."""
    weights = {}
    for s in stores:
        d = haversine_km(zone["lat"], zone["lon"], s["lat"], s["lon"])
        if d <= CATCHMENT_RADIUS_KM:
            weights[s["store_id"]] = (
                s["selling_area_sqft"] ** HUFF_ALPHA
                / max(d, DIST_FLOOR_KM) ** HUFF_BETA)
    total = sum(weights.values())
    if total <= 0:
        return {}
    return {k: v / total for k, v in weights.items()}
