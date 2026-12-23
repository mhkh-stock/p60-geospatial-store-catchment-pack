"""Generate seeded SAMPLE stores + customer zones (P60).

IndusMart Superstores is fictional. Store coordinates sit near real
Pakistani city centres (labelled SAMPLE locations); zone centroids,
populations, income proxies and sales are invented (seed 60).

Planted patterns, stated openly:
- Lahore Gulberg + Lahore Liberty sit ~1.6 km apart and cannibalise.
- Bahawalpur has a large, high-income population cluster with no store
  within ~90 km -> should rank as the #1 new-store candidate.
- Quetta is a one-store territory -> territory imbalance.
- Karachi Clifton outperforms its modelled catchment; the cannibalising
  Lahore pair underperforms theirs.
"""
import csv
import math
from pathlib import Path

import numpy as np

import geo_model as gm

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
SEED = 60

# store_id, name, city, territory, lat, lon, selling_area_sqft, opened
STORES = [
    ("S01", "Karachi Clifton", "Karachi", "South", 24.8138, 67.0300, 42000, 2016),
    ("S02", "Karachi Gulshan", "Karachi", "South", 24.9200, 67.0900, 36000, 2018),
    ("S03", "Karachi North Nazimabad", "Karachi", "South", 24.9400, 67.0400, 30000, 2019),
    ("S04", "Karachi Korangi", "Karachi", "South", 24.8300, 67.1300, 26000, 2021),
    ("S05", "Hyderabad Latifabad", "Hyderabad", "South", 25.3800, 68.3700, 24000, 2020),
    ("S06", "Lahore Gulberg", "Lahore", "Central", 31.5100, 74.3450, 40000, 2015),
    ("S07", "Lahore Liberty", "Lahore", "Central", 31.5210, 74.3560, 34000, 2022),
    ("S08", "Lahore DHA", "Lahore", "Central", 31.4700, 74.4100, 38000, 2017),
    ("S09", "Lahore Johar Town", "Lahore", "Central", 31.4650, 74.2750, 32000, 2019),
    ("S10", "Faisalabad D Ground", "Faisalabad", "Central", 31.4100, 73.0900, 28000, 2018),
    ("S11", "Faisalabad Madina Town", "Faisalabad", "Central", 31.4500, 73.1300, 22000, 2023),
    ("S12", "Gujranwala Satellite Town", "Gujranwala", "Central", 32.1700, 74.1900, 24000, 2020),
    ("S13", "Multan Cantt", "Multan", "Central", 30.1900, 71.4600, 30000, 2017),
    ("S14", "Islamabad F-7", "Islamabad", "North", 33.7200, 73.0550, 34000, 2016),
    ("S15", "Islamabad G-11", "Islamabad", "North", 33.6650, 73.0100, 28000, 2021),
    ("S16", "Rawalpindi Saddar", "Rawalpindi", "North", 33.5950, 73.0450, 26000, 2018),
    ("S17", "Peshawar University Town", "Peshawar", "North", 34.0050, 71.4950, 26000, 2019),
    ("S18", "Quetta Cantt", "Quetta", "West", 30.1950, 67.0150, 20000, 2020),
]

# anchor label, lat, lon, n_zones, median_pop, income_base, SAMPLE postal base
ANCHORS = [
    ("Karachi", 24.8800, 67.0700, 28, 62000, 108, 74000),
    ("Hyderabad", 25.3800, 68.3700, 10, 48000, 92, 71000),
    ("Lahore", 31.5000, 74.3400, 28, 60000, 110, 54000),
    ("Faisalabad", 31.4300, 73.1100, 14, 52000, 98, 38000),
    ("Gujranwala", 32.1700, 74.1900, 10, 50000, 96, 52200),
    ("Multan", 30.2000, 71.4700, 12, 52000, 94, 60000),
    ("Islamabad-Rawalpindi", 33.6600, 73.0400, 16, 55000, 122, 44000),
    ("Peshawar", 34.0100, 71.5200, 10, 50000, 90, 25000),
    ("Quetta", 30.2000, 67.0100, 8, 42000, 86, 87300),
    ("Bahawalpur", 29.3950, 71.6830, 12, 95000, 112, 63100),
    ("Sukkur", 27.7050, 68.8580, 8, 68000, 88, 65200),
    ("Sargodha", 32.0830, 72.6720, 8, 54000, 90, 40100),
    ("Abbottabad", 34.1690, 73.2210, 6, 40000, 100, 22010),
]

SALES_FACTOR = {"S01": 1.14, "S06": 0.84, "S07": 0.84, "S18": 0.88}


def generate():
    rng = np.random.default_rng(SEED)
    RAW.mkdir(parents=True, exist_ok=True)

    zones = []
    zid = 0
    for label, alat, alon, n, med_pop, inc_base, postal in ANCHORS:
        for i in range(1, n + 1):
            zid += 1
            lat = alat + float(np.clip(rng.normal(0, 0.055), -0.14, 0.14))
            lon = alon + float(np.clip(rng.normal(0, 0.065), -0.16, 0.16))
            pop = int(np.clip(rng.lognormal(math.log(med_pop), 0.55),
                              8000, 190000))
            income = int(np.clip(rng.normal(inc_base, 14), 55, 165))
            zones.append({
                "zone_id": f"Z{zid:03d}",
                "zone_name": f"{label} Zone {i:02d} (SAMPLE)",
                "anchor_city": label,
                "postal_code_SAMPLE": str(postal + i),
                "lat": round(lat, 6), "lon": round(lon, 6),
                "population": pop, "income_index": income,
            })
    # Planted #1 candidate: dense, higher-income Bahawalpur centre zone.
    bwp = next(z for z in zones if z["anchor_city"] == "Bahawalpur")
    bwp.update(lat=29.3950, lon=71.6830, population=215000, income_index=121,
               zone_name="Bahawalpur Centre Zone (SAMPLE)")

    stores = [dict(zip(
        ("store_id", "store_name", "city", "territory", "lat", "lon",
         "selling_area_sqft", "opened_year"), row)) for row in STORES]

    # Modelled captured spend per store -> SAMPLE actual sales around it.
    modelled = {s["store_id"]: 0.0 for s in stores}
    for z in zones:
        probs = gm.huff_probabilities(z, stores)
        if not probs:
            continue
        nearest = min(gm.haversine_km(z["lat"], z["lon"], s["lat"], s["lon"])
                      for s in stores)
        captured = (gm.zone_potential_pkr(z["population"], z["income_index"])
                    * gm.capture_factor(nearest))
        for sid, p in probs.items():
            modelled[sid] += captured * p
    for s in stores:
        noise = float(np.clip(rng.normal(1.0, 0.07), 0.85, 1.18))
        factor = SALES_FACTOR.get(s["store_id"], 1.0) * noise
        s["annual_sales_pkr"] = int(round(modelled[s["store_id"]] * factor
                                          / 1000.0) * 1000)

    with open(RAW / "stores_SAMPLE.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(stores[0]))
        w.writeheader(); w.writerows(stores)
    with open(RAW / "customer_zones_SAMPLE.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(zones[0]))
        w.writeheader(); w.writerows(zones)
    return {"stores": len(stores), "zones": len(zones),
            "population": sum(z["population"] for z in zones)}


if __name__ == "__main__":
    print(generate())
