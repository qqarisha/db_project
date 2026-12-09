--Рейтинг машин внутри каждой категории
WITH car_rental_counts AS (
    SELECT
        c.car_id,
        c.registration_number,
        cm.category,
        COUNT(DISTINCT r.rental_id) AS rental_count
    FROM cars AS c
    JOIN car_models AS cm ON cm.model_id = c.model_id
    LEFT JOIN rental_cars AS rc ON rc.car_id = c.car_id
    LEFT JOIN rentals AS r
        ON r.rental_id = rc.rental_id
       AND r.status = 'completed'
    GROUP BY c.car_id, c.registration_number, cm.category
)
SELECT
    car_id,
    registration_number,
    category,
    rental_count,
    RANK() OVER (PARTITION BY category ORDER BY rental_count DESC) AS category_rank
FROM car_rental_counts
ORDER BY category, category_rank, car_id;


--Паузы между арендами одной машины
WITH consecutive_rentals AS (
    SELECT
        c.registration_number,
        rc.rental_id,
        rc.start_date,
        LAG(rc.end_date) OVER (
            PARTITION BY rc.car_id
            ORDER BY rc.start_date, rc.rental_car_id
        ) AS previous_end_date
    FROM rental_cars AS rc
    JOIN cars AS c ON c.car_id = rc.car_id
    JOIN rentals AS r ON r.rental_id = rc.rental_id
    WHERE r.status <> 'cancelled'
)
SELECT
    registration_number,
    rental_id,
    previous_end_date,
    start_date,
    start_date - previous_end_date AS gap_between_rentals
FROM consecutive_rentals
WHERE previous_end_date IS NOT NULL
ORDER BY registration_number, start_date, rental_id;


--доля каждой оплаты в общей сумме оплат клиента
WITH payment_totals AS (
    SELECT
        c.client_id,
        c.full_name,
        r.rental_id,
        p.payment_id,
        p.amount,
        SUM(p.amount) OVER (PARTITION BY c.client_id) AS total_paid
    FROM payments AS p
    JOIN rentals AS r ON r.rental_id = p.rental_id
    JOIN clients AS c ON c.client_id = r.client_id
)
SELECT
    client_id,
    full_name,
    rental_id,
    payment_id,
    amount,
    total_paid,
    ROUND(amount * 100.0 / NULLIF(total_paid, 0), 2) AS payment_share_percent
FROM payment_totals
ORDER BY client_id, payment_share_percent DESC, payment_id;


--Клиенты, которые заплатили больше 50 000 ₽
SELECT
    c.client_id,
    c.full_name,
    COUNT(p.payment_id) AS payment_count,
    SUM(p.amount) AS total_paid
FROM clients AS c
JOIN rentals AS r ON r.client_id = c.client_id
JOIN payments AS p ON p.rental_id = r.rental_id
GROUP BY c.client_id, c.full_name
HAVING SUM(p.amount) > 50000
ORDER BY total_paid DESC, c.client_id;


--Машины с тарифом выше среднего по категории
SELECT
    c.car_id,
    c.registration_number,
    cm.name AS model_name,
    cm.category,
    c.daily_price,
    ROUND(category_prices.average_daily_price, 2) AS average_daily_price
FROM cars AS c
JOIN car_models AS cm ON cm.model_id = c.model_id
JOIN (
    SELECT cm.category, AVG(c.daily_price) AS average_daily_price
    FROM cars AS c
    JOIN car_models AS cm ON cm.model_id = c.model_id
    GROUP BY cm.category
) AS category_prices ON category_prices.category = cm.category
WHERE c.daily_price > category_prices.average_daily_price
ORDER BY cm.category, c.daily_price DESC, c.car_id;


--Клиенты с завершёнными арендами
SELECT
    c.client_id,
    c.full_name
FROM clients AS c
WHERE EXISTS (
    SELECT 1
    FROM rentals AS r
    WHERE r.client_id = c.client_id
      AND r.status = 'completed'
)
ORDER BY c.client_id;


--Аренды без оплаты
SELECT
    r.rental_id,
    c.full_name,
    r.status
FROM rentals AS r
JOIN clients AS c ON c.client_id = r.client_id
WHERE NOT EXISTS (
    SELECT 1
    FROM payments AS p
    WHERE p.rental_id = r.rental_id
)
ORDER BY r.rental_id;


--Помесячная сводка по арендам
WITH rental_summary AS (
    SELECT
        r.rental_id,
        r.status,
        MIN(rc.start_date) AS rental_start,
        COUNT(DISTINCT rc.car_id) AS car_count
    FROM rentals AS r
    JOIN rental_cars AS rc ON rc.rental_id = r.rental_id
    GROUP BY r.rental_id, r.status
), rentals_by_month AS (
    SELECT
        DATE_TRUNC('month', rs.rental_start)::date AS month,
        rs.status,
        rs.car_count,
        COALESCE(p.amount, 0) AS payment_amount
    FROM rental_summary AS rs
    LEFT JOIN payments AS p ON p.rental_id = rs.rental_id
)
SELECT
    month,
    COUNT(*) AS rental_count,
    COUNT(*) FILTER (WHERE status = 'completed') AS completed_count,
    COUNT(*) FILTER (WHERE status = 'cancelled') AS cancelled_count,
    SUM(car_count) AS total_car_assignments,
    SUM(payment_amount) AS total_payments
FROM rentals_by_month
GROUP BY month
ORDER BY month;


--Представление 1. rentalinfo
CREATE OR REPLACE VIEW rentalinfo AS
SELECT
    r.rental_id,
    r.status AS rental_status,
    cl.client_id,
    cl.full_name,
    rc.rental_car_id,
    c.car_id,
    c.registration_number,
    b.name AS brand,
    cm.name AS model,
    cm.category,
    rc.start_date,
    rc.end_date,
    c.daily_price
FROM rentals AS r
JOIN clients AS cl ON cl.client_id = r.client_id
LEFT JOIN rental_cars AS rc ON rc.rental_id = r.rental_id
LEFT JOIN cars AS c ON c.car_id = rc.car_id
LEFT JOIN car_models AS cm ON cm.model_id = c.model_id
LEFT JOIN brands AS b ON b.brand_id = cm.brand_id;


--Представление 2. ClientPaymentShare
CREATE OR REPLACE VIEW clientpaymentshare AS
WITH payment_totals AS (
    SELECT
        c.client_id,
        c.full_name,
        r.rental_id,
        p.payment_id,
        p.amount,
        SUM(p.amount) OVER (PARTITION BY c.client_id) AS total_paid
    FROM payments AS p
    JOIN rentals AS r ON r.rental_id = p.rental_id
    JOIN clients AS c ON c.client_id = r.client_id
)
SELECT
    client_id,
    full_name,
    rental_id,
    payment_id,
    amount,
    total_paid,
    ROUND(amount * 100.0 / NULLIF(total_paid, 0), 2) AS payment_share_percent
FROM payment_totals;


--Материализованное представление «Помесячная сводка по арендам»
CREATE MATERIALIZED VIEW IF NOT EXISTS monthlyrentalstats AS
WITH rental_summary AS (
    SELECT
        r.rental_id,
        r.status,
        MIN(rc.start_date) AS rental_start,
        COUNT(DISTINCT rc.car_id) AS car_count
    FROM rentals AS r
    JOIN rental_cars AS rc ON rc.rental_id = r.rental_id
    GROUP BY r.rental_id, r.status
), rentals_by_month AS (
    SELECT
        DATE_TRUNC('month', rs.rental_start)::date AS month,
        rs.status,
        rs.car_count,
        COALESCE(p.amount, 0) AS payment_amount
    FROM rental_summary AS rs
    LEFT JOIN payments AS p ON p.rental_id = rs.rental_id
)
SELECT
    month,
    COUNT(*) AS rental_count,
    COUNT(*) FILTER (WHERE status = 'completed') AS completed_count,
    COUNT(*) FILTER (WHERE status = 'cancelled') AS cancelled_count,
    SUM(car_count) AS total_car_assignments,
    SUM(payment_amount) AS total_payments
FROM rentals_by_month
GROUP BY month
WITH NO DATA;

REFRESH MATERIALIZED VIEW monthlyrentalstats;
