

-- очистка операционных таблиц
TRUNCATE TABLE
    rental_returns,
    payments,
    rental_cars,
    rentals,
    cars,
    clients
RESTART IDENTITY CASCADE;

INSERT INTO clients (full_name, phone, email, driver_license)
SELECT
    'Клиент ' || g,
    '+7900' || lpad(g::text, 7, '0'),
    'c' || g || '@ex.com',
    'DL' || lpad(g::text, 10, '0')
FROM generate_series(1, 25000) AS g;

INSERT INTO cars (model_id, registration_number, year, daily_price, status)
SELECT
    ((g - 1) % 24) + 1,
    'M' || lpad(g::text, 5, '0') || 'AA',
    2005 + (g % 20),
    (1500 + (g % 75) * 100)::numeric(10, 2),
    CASE WHEN g % 2 = 0 THEN 'returned' ELSE 'not_returned' END
FROM generate_series(1, 30000) AS g;

INSERT INTO rentals (client_id, status)
SELECT
    ((g - 1) % 25000) + 1,
    CASE
        WHEN g <= 25000 AND g % 7 = 0 THEN 'active'
        WHEN g % 4 = 0 THEN 'cancelled'
        WHEN g % 3 = 0 THEN 'planned'
        ELSE 'completed'
    END
FROM generate_series(1, 50000) AS g;

INSERT INTO rental_cars (rental_id, car_id, start_date, end_date)
SELECT
    r.rental_id,
    ((r.rental_id - 1) % 30000) + 1,
    now() - make_interval(days => (((r.rental_id - 1) / 30000) * 10 + 10)),
    now() - make_interval(days => (((r.rental_id - 1) / 30000) * 10 + 10))
        + make_interval(days => ((r.rental_id % 7) + 1))
FROM rentals r;

INSERT INTO payments (rental_id, amount, payment_date, payment_method)
SELECT
    r.rental_id,
    GREATEST(COALESCE(SUM(c.daily_price), 2000), 100)::numeric(10, 2),
    COALESCE(MAX(rc.start_date)::date, CURRENT_DATE),
    CASE r.rental_id % 3 WHEN 0 THEN 'card' WHEN 1 THEN 'sbp' ELSE 'cash' END
FROM rentals r
LEFT JOIN rental_cars rc ON rc.rental_id = r.rental_id
LEFT JOIN cars c ON c.car_id = rc.car_id
WHERE r.status <> 'cancelled'
GROUP BY r.rental_id;

INSERT INTO rental_returns (rental_car_id, actual_return_date, has_damage)
SELECT
    rc.rental_car_id,
    rc.end_date + interval '1 hour',
    (rc.rental_car_id % 6 = 0)
FROM rental_cars rc
JOIN rentals r ON r.rental_id = rc.rental_id
WHERE r.status = 'completed';

SELECT 'clients' t, count(*) FROM clients
UNION ALL SELECT 'cars', count(*) FROM cars
UNION ALL SELECT 'rentals', count(*) FROM rentals
UNION ALL SELECT 'rental_cars', count(*) FROM rental_cars
UNION ALL SELECT 'payments', count(*) FROM payments
UNION ALL SELECT 'rental_returns', count(*) FROM rental_returns;


-- до индексов
EXPLAIN (ANALYZE, BUFFERS)
SELECT c.client_id, c.full_name, SUM(p.amount) AS total_paid
FROM clients c
JOIN rentals r ON r.client_id = c.client_id
JOIN payments p ON p.rental_id = r.rental_id
GROUP BY c.client_id, c.full_name
HAVING SUM(p.amount) > 50000
ORDER BY total_paid DESC;

EXPLAIN (ANALYZE, BUFFERS)
SELECT c.car_id, c.registration_number, cm.category,
       COUNT(DISTINCT r.rental_id) AS rental_count,
       RANK() OVER (PARTITION BY cm.category ORDER BY COUNT(DISTINCT r.rental_id) DESC) AS category_rank
FROM cars c
JOIN car_models cm ON cm.model_id = c.model_id
LEFT JOIN rental_cars rc ON rc.car_id = c.car_id
LEFT JOIN rentals r ON r.rental_id = rc.rental_id AND r.status = 'completed'
GROUP BY c.car_id, c.registration_number, cm.category
ORDER BY cm.category, category_rank;

EXPLAIN (ANALYZE, BUFFERS)
SELECT date_trunc('month', rc.start_date)::date AS month,
       count(*) AS rental_count,
       sum(COALESCE(p.amount, 0)) AS total_payments
FROM rentals r
JOIN rental_cars rc ON rc.rental_id = r.rental_id
LEFT JOIN payments p ON p.rental_id = r.rental_id
GROUP BY 1
ORDER BY 1;


-- индексы 
CREATE INDEX IF NOT EXISTS idx_rentals_client_id ON rentals (client_id);
CREATE INDEX IF NOT EXISTS idx_rentals_status ON rentals (status);
CREATE INDEX IF NOT EXISTS idx_rental_cars_car_id ON rental_cars (car_id);
CREATE INDEX IF NOT EXISTS idx_rental_cars_rental_id ON rental_cars (rental_id);
CREATE INDEX IF NOT EXISTS idx_cars_model_id ON cars (model_id);

ANALYZE clients;
ANALYZE cars;
ANALYZE rentals;
ANALYZE rental_cars;
ANALYZE payments;


-- после индексов
EXPLAIN (ANALYZE, BUFFERS)
SELECT c.client_id, c.full_name, SUM(p.amount) AS total_paid
FROM clients c
JOIN rentals r ON r.client_id = c.client_id
JOIN payments p ON p.rental_id = r.rental_id
GROUP BY c.client_id, c.full_name
HAVING SUM(p.amount) > 50000
ORDER BY total_paid DESC;

EXPLAIN (ANALYZE, BUFFERS)
SELECT c.car_id, c.registration_number, cm.category,
       COUNT(DISTINCT r.rental_id) AS rental_count,
       RANK() OVER (PARTITION BY cm.category ORDER BY COUNT(DISTINCT r.rental_id) DESC) AS category_rank
FROM cars c
JOIN car_models cm ON cm.model_id = c.model_id
LEFT JOIN rental_cars rc ON rc.car_id = c.car_id
LEFT JOIN rentals r ON r.rental_id = rc.rental_id AND r.status = 'completed'
GROUP BY c.car_id, c.registration_number, cm.category
ORDER BY cm.category, category_rank;

EXPLAIN (ANALYZE, BUFFERS)
SELECT date_trunc('month', rc.start_date)::date AS month,
       count(*) AS rental_count,
       sum(COALESCE(p.amount, 0)) AS total_payments
FROM rentals r
JOIN rental_cars rc ON rc.rental_id = r.rental_id
LEFT JOIN payments p ON p.rental_id = r.rental_id
GROUP BY 1
ORDER BY 1;
