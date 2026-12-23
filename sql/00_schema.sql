-- P60 SAMPLE schema. IndusMart Superstores is fictional; all rows SAMPLE.
-- Distances are straight-line haversine km, not drive-time.
DROP VIEW IF EXISTS store_zone_haversine;
DROP TABLE IF EXISTS store_zone;
DROP TABLE IF EXISTS customer_zones;
DROP TABLE IF EXISTS stores;

CREATE TABLE stores (
    store_id           TEXT PRIMARY KEY,
    store_name         TEXT NOT NULL,
    city               TEXT NOT NULL,
    territory          TEXT NOT NULL,
    lat                REAL NOT NULL CHECK (lat BETWEEN 23 AND 38),
    lon                REAL NOT NULL CHECK (lon BETWEEN 60 AND 78),
    selling_area_sqft  INTEGER NOT NULL CHECK (selling_area_sqft > 0),
    opened_year        INTEGER NOT NULL,
    annual_sales_pkr   INTEGER NOT NULL CHECK (annual_sales_pkr > 0)
);

CREATE TABLE customer_zones (
    zone_id             TEXT PRIMARY KEY,
    zone_name           TEXT NOT NULL,
    anchor_city         TEXT NOT NULL,
    postal_code_SAMPLE  TEXT NOT NULL,
    lat                 REAL NOT NULL CHECK (lat BETWEEN 23 AND 38),
    lon                 REAL NOT NULL CHECK (lon BETWEEN 60 AND 78),
    population          INTEGER NOT NULL CHECK (population > 0),
    income_index        INTEGER NOT NULL CHECK (income_index BETWEEN 1 AND 300)
);

-- One row per store-zone pair inside the 25 km catchment radius,
-- with the Huff probability computed by the pipeline.
CREATE TABLE store_zone (
    store_id         TEXT NOT NULL REFERENCES stores(store_id),
    zone_id          TEXT NOT NULL REFERENCES customer_zones(zone_id),
    distance_km      REAL NOT NULL CHECK (distance_km >= 0),
    huff_probability REAL NOT NULL CHECK (huff_probability BETWEEN 0 AND 1),
    PRIMARY KEY (store_id, zone_id)
);

-- Haversine recomputed in pure SQL, independent of the Python pipeline.
CREATE VIEW store_zone_haversine AS
SELECT s.store_id, z.zone_id,
       2 * 6371.0088 * asin(min(1.0, sqrt(
           power(sin(radians(z.lat - s.lat) / 2), 2)
           + cos(radians(s.lat)) * cos(radians(z.lat))
             * power(sin(radians(z.lon - s.lon) / 2), 2)
       ))) AS distance_km_sql
FROM stores s CROSS JOIN customer_zones z;
