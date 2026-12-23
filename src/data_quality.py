"""Data-quality rules as code over the raw SAMPLE extracts (P60)."""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"


def run():
    s = pd.read_csv(ROOT / "data/raw/stores_SAMPLE.csv", dtype=str)
    z = pd.read_csv(ROOT / "data/raw/customer_zones_SAMPLE.csv", dtype=str)
    sn = s.apply(pd.to_numeric, errors="coerce")
    zn = z.apply(pd.to_numeric, errors="coerce")
    rules = [
        ("stores: 18 rows", len(s) == 18),
        ("zones: 170 rows", len(z) == 170),
        ("store_id unique", s.store_id.is_unique),
        ("zone_id unique", z.zone_id.is_unique),
        ("no missing store fields", bool(s.notna().all().all())),
        ("no missing zone fields", bool(z.notna().all().all())),
        ("store lat in Pakistan bounds 23-38",
         bool(sn.lat.between(23, 38).all())),
        ("store lon in Pakistan bounds 60-78",
         bool(sn.lon.between(60, 78).all())),
        ("zone lat in Pakistan bounds 23-38",
         bool(zn.lat.between(23, 38).all())),
        ("zone lon in Pakistan bounds 60-78",
         bool(zn.lon.between(60, 78).all())),
        ("no duplicate store coordinates",
         not s.duplicated(subset=["lat", "lon"]).any()),
        ("no duplicate zone coordinates",
         not z.duplicated(subset=["lat", "lon"]).any()),
        ("selling area positive", bool((sn.selling_area_sqft > 0).all())),
        ("annual sales positive", bool((sn.annual_sales_pkr > 0).all())),
        ("opened_year 2010-2026",
         bool(sn.opened_year.between(2010, 2026).all())),
        ("territory in {South,Central,North,West}",
         set(s.territory) <= {"South", "Central", "North", "West"}),
        ("population positive", bool((zn.population > 0).all())),
        ("income_index 40-200", bool(zn.income_index.between(40, 200).all())),
        ("SAMPLE postal codes are 5 digits",
         bool(z.postal_code_SAMPLE.str.fullmatch(r"\d{5}").all())),
        ("zone names labelled SAMPLE",
         bool(z.zone_name.str.contains("SAMPLE").all())),
        ("every anchor city has >=6 zones",
         bool((z.anchor_city.value_counts() >= 6).all())),
        ("sales are whole PKR thousands",
         bool((sn.annual_sales_pkr % 1000 == 0).all())),
    ]
    df = pd.DataFrame(rules, columns=["rule", "passed"])
    df["sample"] = "SAMPLE"
    OUT.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT / "data_quality_SAMPLE.csv", index=False)
    return df


if __name__ == "__main__":
    print(run().to_string(index=False))
