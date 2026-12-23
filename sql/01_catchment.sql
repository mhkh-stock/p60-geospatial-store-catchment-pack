-- P60 SAMPLE: Huff catchment population + sales per 1,000 catchment pop.
SELECT s.store_id, s.store_name, s.territory, s.annual_sales_pkr,
       ROUND(SUM(sz.huff_probability * z.population)) AS huff_catchment_pop,
       ROUND(1000.0 * s.annual_sales_pkr
             / SUM(sz.huff_probability * z.population)) AS sales_per_1000_pop_pkr,
       COUNT(*) AS zones_in_radius
FROM stores s
JOIN store_zone sz ON sz.store_id = s.store_id
JOIN customer_zones z ON z.zone_id = sz.zone_id
GROUP BY s.store_id
ORDER BY sales_per_1000_pop_pkr DESC;

-- Nearest-store assignment (served zones only: nearest within 25 km).
SELECT store_id, COUNT(*) AS nearest_zones, SUM(population) AS nearest_pop
FROM (
    SELECT z.zone_id, z.population, sz.store_id, sz.distance_km,
           ROW_NUMBER() OVER (PARTITION BY z.zone_id
                              ORDER BY sz.distance_km) AS rn
    FROM customer_zones z JOIN store_zone sz ON sz.zone_id = z.zone_id
) WHERE rn = 1
GROUP BY store_id
ORDER BY nearest_pop DESC;
