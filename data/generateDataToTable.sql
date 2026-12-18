BEGIN;

WITH numbered_rentals AS (
    SELECT
        rental_id,
        row_number() OVER (ORDER BY rental_id) AS rn
    FROM rentals
),
cars_pool AS (
    SELECT
        car_id,
        count(*) OVER () AS total_cars,
        row_number() OVER (ORDER BY car_id) - 1 AS car_idx
    FROM cars
),
slots AS (
    SELECT
        r.rental_id,
        c.car_id,
        ((((r.rn - 1) / GREATEST(c.total_cars, 1)) * 10 + 10))::integer AS days_ago_start,
        (((r.rn % 7) + 1))::integer AS duration_days
    FROM numbered_rentals r
    JOIN cars_pool c
      ON c.car_idx = ((r.rn - 1) % GREATEST(c.total_cars, 1))
)
INSERT INTO rental_cars (rental_id, car_id, start_date, end_date)
SELECT
    rental_id,
    car_id,
    (now() - make_interval(days => days_ago_start)) AS start_date,
    (now() - make_interval(days => days_ago_start) + make_interval(days => duration_days)) AS end_date
FROM slots
WHERE NOT EXISTS (
    SELECT 1
    FROM rental_cars rc
    WHERE rc.rental_id = slots.rental_id
      AND rc.car_id = slots.car_id
);

COMMIT;


BEGIN;

WITH calc AS (
    SELECT
        r.rental_id,
        r.status,
        GREATEST(
            COALESCE(
                SUM(
                    c.daily_price * GREATEST(
                        CEIL(EXTRACT(EPOCH FROM (rc.end_date - rc.start_date)) / 86400.0),
                        1
                    )
                ),
                2000.00
            ),
            100.00
        )::numeric(10, 2) AS amount,
        COALESCE(MAX(rc.start_date)::date, CURRENT_DATE) AS payment_date
    FROM rentals r
    LEFT JOIN rental_cars rc ON rc.rental_id = r.rental_id
    LEFT JOIN cars c ON c.car_id = rc.car_id
    WHERE r.status <> 'cancelled'
    GROUP BY r.rental_id, r.status
)
INSERT INTO payments (rental_id, amount, payment_date, payment_method)
SELECT
    rental_id,
    amount,
    payment_date,
    CASE (rental_id % 3)
        WHEN 0 THEN 'card'
        WHEN 1 THEN 'sbp'
        ELSE 'cash'
    END
FROM calc
ON CONFLICT (rental_id) DO NOTHING;

COMMIT;


BEGIN;

INSERT INTO rental_returns (rental_car_id, actual_return_date, has_damage)
SELECT
    rc.rental_car_id,
    rc.end_date + CASE
        WHEN rc.rental_car_id % 4 = 0 THEN interval '3 hours'
        ELSE interval '30 minutes'
    END AS actual_return_date,
    (rc.rental_car_id % 6 = 0) AS has_damage
FROM rental_cars rc
JOIN rentals r ON r.rental_id = rc.rental_id
WHERE r.status = 'completed'
ON CONFLICT (rental_car_id) DO NOTHING;

WITH active_cars AS (
    SELECT DISTINCT rc.car_id
    FROM public.rental_cars AS rc
    JOIN public.rentals AS r ON r.rental_id = rc.rental_id
    LEFT JOIN public.rental_returns AS rr ON rr.rental_car_id = rc.rental_car_id
    WHERE r.status = 'active'
      AND rr.rental_car_id IS NULL
), expected_status AS (
    SELECT c.car_id,
           CASE WHEN ac.car_id IS NULL THEN 'returned' ELSE 'not_returned' END AS status
    FROM public.cars AS c
    LEFT JOIN active_cars AS ac ON ac.car_id = c.car_id
)
UPDATE public.cars AS c
SET status = es.status
FROM expected_status AS es
WHERE c.car_id = es.car_id
AND c.status <> es.status;

COMMIT;