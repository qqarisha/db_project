--оформить аренду
CREATE OR REPLACE FUNCTION create_rental(
    p_client_id INTEGER,
    p_car_ids INTEGER[],
    p_start_date TIMESTAMPTZ,
    p_end_date TIMESTAMPTZ
)
RETURNS INTEGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_rental_id INTEGER;
BEGIN
    IF COALESCE(cardinality(p_car_ids), 0) = 0 THEN
        RAISE EXCEPTION 'Укажите хотя бы одну машину.' USING ERRCODE = '22023';
    END IF;

    IF p_start_date < CURRENT_TIMESTAMP THEN
        RAISE EXCEPTION 'Дата начала аренды не может быть в прошлом.'
            USING ERRCODE = '22023';
    END IF;

    INSERT INTO rentals (client_id, status)
    VALUES (p_client_id, 'planned')
    RETURNING rental_id INTO v_rental_id;

    INSERT INTO rental_cars (rental_id, car_id, start_date, end_date)
    SELECT v_rental_id, selected_car.car_id, p_start_date, p_end_date
    FROM unnest(p_car_ids) AS selected_car(car_id)
    ORDER BY selected_car.car_id;

    RETURN v_rental_id;
END;
$$;


--принять возврат автомобиля
CREATE OR REPLACE FUNCTION register_return(
    p_rental_car_id INTEGER,
    p_actual_return_date TIMESTAMPTZ,
    p_has_damage BOOLEAN
)
RETURNS INTEGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_car_id INTEGER;
    v_rental_status VARCHAR(15);
BEGIN
    SELECT rc.car_id, r.status
    INTO v_car_id, v_rental_status
    FROM rental_cars AS rc
    JOIN rentals AS r ON r.rental_id = rc.rental_id
    WHERE rc.rental_car_id = p_rental_car_id
    FOR UPDATE OF rc, r;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Позиция аренды % не найдена.', p_rental_car_id;
    END IF;

    IF v_rental_status <> 'active' THEN
        RAISE EXCEPTION 'Возврат возможен только для действующей аренды. Текущий статус: %.', v_rental_status;
    END IF;

    INSERT INTO rental_returns (rental_car_id, actual_return_date, has_damage)
    VALUES (p_rental_car_id, p_actual_return_date, p_has_damage);

    UPDATE cars
    SET status = 'returned'
    WHERE car_id = v_car_id;

    RETURN v_car_id;
END;
$$;


-- активировать аренду и выдать автомобили
CREATE OR REPLACE FUNCTION public.activate_rental(p_rental_id INTEGER)
RETURNS VOID
LANGUAGE plpgsql
AS $$
DECLARE
    v_status VARCHAR(15);
    v_car_id INTEGER;
BEGIN
    SELECT r.status
    INTO v_status
    FROM public.rentals AS r
    WHERE r.rental_id = p_rental_id
    FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Аренда % не найдена.', p_rental_id
            USING ERRCODE = 'P0002';
    END IF;

    IF v_status <> 'planned' THEN
        RAISE EXCEPTION 'Активировать можно только запланированную аренду.'
            USING ERRCODE = '23514';
    END IF;

    FOR v_car_id IN
        SELECT DISTINCT rc.car_id
        FROM public.rental_cars AS rc
        WHERE rc.rental_id = p_rental_id
        ORDER BY rc.car_id
    LOOP
        UPDATE public.cars
        SET status = 'not_returned'
        WHERE car_id = v_car_id
          AND status = 'returned';

        IF NOT FOUND THEN
            RAISE EXCEPTION 'Автомобиль % ещё не возвращён.', v_car_id
                USING ERRCODE = '23514';
        END IF;
    END LOOP;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'В аренде % нет автомобилей.', p_rental_id
            USING ERRCODE = '23514';
    END IF;

    UPDATE public.rentals
    SET status = 'active'
    WHERE rental_id = p_rental_id;
END;
$$;


--проверка ошибок 4.4, 5.1
BEGIN;

DO $demo$
DECLARE
    v_start TIMESTAMPTZ;
    v_end TIMESTAMPTZ;
    v_rentals_before BIGINT;
    v_rentals_after BIGINT;
BEGIN
    SELECT GREATEST(CURRENT_TIMESTAMP, MAX(end_date)) + INTERVAL '1 day'
    INTO v_start
    FROM rental_cars
    WHERE car_id IN (12, 35);

    v_end := v_start + INTERVAL '2 days';

    -- Занимаем машину 35.
    PERFORM create_rental(1, ARRAY[35], v_start, v_end);

    SELECT COUNT(*) INTO v_rentals_before
    FROM rentals
    WHERE client_id = 1;

    -- Пытаемся оформить одну аренду на свободную и занятую машины.
    BEGIN
        PERFORM create_rental(1, ARRAY[12, 35], v_start, v_end);
        RAISE EXCEPTION 'Проверка не пройдена: ожидалась ошибка пересечения дат.';
    EXCEPTION
        WHEN exclusion_violation THEN
            RAISE NOTICE 'Ожидаемая ошибка: %', SQLERRM;
    END;

    SELECT COUNT(*) INTO v_rentals_after
    FROM rentals
    WHERE client_id = 1;

    IF v_rentals_after <> v_rentals_before OR EXISTS (
        SELECT 1
        FROM rental_cars
        WHERE car_id = 12 AND start_date = v_start AND end_date = v_end
    ) THEN
        RAISE EXCEPTION 'Проверка не пройдена: остались записи ошибочной аренды.';
    END IF;

    RAISE NOTICE 'Проверка пройдена. Аренд до ошибки: %, после: %. Машина 12 не забронирована.',
        v_rentals_before, v_rentals_after;
END;
$demo$;

ROLLBACK;


-- 5.2, 5.3, 5.5 открываем две независимые вкладки Query Tool

-- 1. Обе вкладки. Ожидается is_free = true. запоминаем число аренд клиента 2.
SELECT NOT EXISTS (
    SELECT 1
    FROM rental_cars
    WHERE car_id = 35
      AND start_date < TIMESTAMPTZ '2027-01-17 10:00:00+03'
      AND end_date > TIMESTAMPTZ '2027-01-15 10:00:00+03'
) AS is_free,
    (SELECT COUNT(*) FROM rentals WHERE client_id = 2) AS client_2_rental_count;

-- 2. Вкладка A
BEGIN;

SELECT create_rental(
    1,
    ARRAY[35],
    TIMESTAMPTZ '2027-01-15 10:00:00+03',
    TIMESTAMPTZ '2027-01-17 10:00:00+03'
) AS test_rental_id;

-- 3. Вкладка B
-- Когда запрос начнёт ждать, переключаемся на вкладку A
BEGIN;

SELECT create_rental(
    2,
    ARRAY[35],
    TIMESTAMPTZ '2027-01-15 10:00:00+03',
    TIMESTAMPTZ '2027-01-17 10:00:00+03'
);

-- 4. Вкладка A. выполняем только эту команду, пока запрос в B ждёт
COMMIT;

-- 5. Вкладка B. После ошибки 23P01 завершаем
ROLLBACK;

-- 6. Любая вкладка. ожидаем строку с client_id = 1.
-- client_2_rental_count должен совпасть с числом из шага 1
SELECT
    r.rental_id,
    r.client_id,
    rc.car_id,
    (SELECT COUNT(*) FROM rentals WHERE client_id = 2) AS client_2_rental_count
FROM rental_cars AS rc
JOIN rentals AS r ON r.rental_id = rc.rental_id
WHERE rc.car_id = 35
  AND rc.start_date = TIMESTAMPTZ '2027-01-15 10:00:00+03'
  AND rc.end_date = TIMESTAMPTZ '2027-01-17 10:00:00+03';
