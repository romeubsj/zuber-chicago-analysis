-- Zuber / Chicago taxi market analysis
-- Dialect: PostgreSQL
-- Schema assumed by the TripleTen project:
--   trips, cabs, neighborhoods, weather_records
-- Dataset period: November 2017

-- 1) Number of trips by taxi company on November 15–16, 2017.
SELECT
    c.company_name,
    COUNT(t.trip_id) AS trips_amount
FROM trips AS t
JOIN cabs AS c
    ON c.cab_id = t.cab_id
WHERE t.start_ts >= TIMESTAMP '2017-11-15'
  AND t.start_ts <  TIMESTAMP '2017-11-17'
GROUP BY c.company_name
ORDER BY trips_amount DESC;


-- 2) Trips by companies whose names contain Yellow or Blue,
--    November 1–7, 2017.
SELECT
    c.company_name,
    COUNT(t.trip_id) AS trips_amount
FROM trips AS t
JOIN cabs AS c
    ON c.cab_id = t.cab_id
WHERE t.start_ts >= TIMESTAMP '2017-11-01'
  AND t.start_ts <  TIMESTAMP '2017-11-08'
  AND (
      c.company_name ILIKE '%Yellow%'
      OR c.company_name ILIKE '%Blue%'
  )
GROUP BY c.company_name
ORDER BY trips_amount DESC;


-- 3) Compare the two leading companies with all remaining companies
--    grouped into "Other", November 1–7, 2017.
SELECT
    CASE
        WHEN c.company_name = 'Flash Cab' THEN 'Flash Cab'
        WHEN c.company_name = 'Taxi Affiliation Services'
            THEN 'Taxi Affiliation Services'
        ELSE 'Other'
    END AS company,
    COUNT(t.trip_id) AS trips_amount
FROM trips AS t
JOIN cabs AS c
    ON c.cab_id = t.cab_id
WHERE t.start_ts >= TIMESTAMP '2017-11-01'
  AND t.start_ts <  TIMESTAMP '2017-11-08'
GROUP BY 1
ORDER BY trips_amount DESC;


-- 4) Average daily drop-offs by neighborhood for November 2017.
--    The calendar CTE includes zero-trip days, so the denominator is
--    30 days for every neighborhood and the result is comparable.
WITH november_days AS (
    SELECT generate_series(
        DATE '2017-11-01',
        DATE '2017-11-30',
        INTERVAL '1 day'
    )::date AS trip_date
),
daily_dropoffs AS (
    SELECT
        t.dropoff_location_id AS neighborhood_id,
        t.start_ts::date AS trip_date,
        COUNT(*) AS trips_count
    FROM trips AS t
    WHERE t.start_ts >= TIMESTAMP '2017-11-01'
      AND t.start_ts <  TIMESTAMP '2017-12-01'
    GROUP BY t.dropoff_location_id, t.start_ts::date
),
neighborhood_daily_counts AS (
    SELECT
        n.neighborhood_id,
        n.name AS dropoff_location_name,
        d.trip_date,
        COALESCE(dd.trips_count, 0) AS trips_count
    FROM neighborhoods AS n
    CROSS JOIN november_days AS d
    LEFT JOIN daily_dropoffs AS dd
        ON dd.neighborhood_id = n.neighborhood_id
       AND dd.trip_date = d.trip_date
)
SELECT
    dropoff_location_name,
    AVG(trips_count::numeric) AS average_trips
FROM neighborhood_daily_counts
GROUP BY neighborhood_id, dropoff_location_name
ORDER BY average_trips DESC;


-- 5) Convert hourly weather descriptions into Good/Bad groups.
--    This corresponds to the weather classification used in the test.
SELECT
    ts,
    CASE
        WHEN description ILIKE '%rain%'
          OR description ILIKE '%storm%' THEN 'Bad'
        ELSE 'Good'
    END AS weather_conditions
FROM weather_records
ORDER BY ts;


-- 6) Saturday rides from the Loop (pickup ID 50) to O'Hare (drop-off ID 63),
--    joined to the weather at the trip start time.
--    In PostgreSQL, EXTRACT(DOW) = 6 means Saturday.
SELECT
    t.start_ts AS start_ts,
    CASE
        WHEN w.description ILIKE '%rain%'
          OR w.description ILIKE '%storm%' THEN 'Bad'
        ELSE 'Good'
    END AS weather_conditions,
    t.duration_seconds
FROM trips AS t
JOIN weather_records AS w
    ON w.ts = t.start_ts
WHERE EXTRACT(DOW FROM t.start_ts) = 6
  AND t.pickup_location_id = 50
  AND t.dropoff_location_id = 63
ORDER BY t.trip_id;
