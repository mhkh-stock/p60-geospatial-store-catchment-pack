-- P60 SAMPLE: territory balance (sales + Huff catchment population).
SELECT s.territory, COUNT(DISTINCT s.store_id) AS stores,
       SUM(s.annual_sales_pkr) AS sales_pkr
FROM stores s GROUP BY s.territory ORDER BY sales_pkr DESC;

SELECT s.territory,
       ROUND(SUM(sz.huff_probability * z.population)) AS catchment_pop
FROM stores s
JOIN store_zone sz ON sz.store_id = s.store_id
JOIN customer_zones z ON z.zone_id = sz.zone_id
GROUP BY s.territory ORDER BY catchment_pop DESC;

-- Underserved zones: no store within 15 km (straight-line).
SELECT z.zone_id, z.zone_name, z.population, z.income_index,
       ROUND((SELECT MIN(h.distance_km_sql) FROM store_zone_haversine h
              WHERE h.zone_id = z.zone_id), 1) AS nearest_store_km
FROM customer_zones z
WHERE nearest_store_km > 15
ORDER BY z.population DESC;
