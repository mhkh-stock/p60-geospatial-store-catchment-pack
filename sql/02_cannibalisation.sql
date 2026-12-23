-- P60 SAMPLE: pairwise catchment overlap. Overlap population is
-- sum over shared zones of min(p_a, p_b) * zone population.
SELECT a.store_id AS store_a, b.store_id AS store_b,
       COUNT(*) AS shared_zones,
       ROUND(SUM(min(a.huff_probability, b.huff_probability)
                 * z.population)) AS overlap_population
FROM store_zone a
JOIN store_zone b ON b.zone_id = a.zone_id AND b.store_id > a.store_id
JOIN customer_zones z ON z.zone_id = a.zone_id
GROUP BY a.store_id, b.store_id
HAVING overlap_population > 0
ORDER BY overlap_population DESC;
