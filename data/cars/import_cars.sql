\set ON_ERROR_STOP on
\encoding UTF8

BEGIN;

CREATE TEMP TABLE cars_import_raw (
    csv_line integer GENERATED ALWAYS AS IDENTITY (START WITH 2),
    model_id text,
    registration_number text,
    year text,
    daily_price text,
    status text
) ON COMMIT DROP;

\copy cars_import_raw (model_id, registration_number, year, daily_price, status) FROM 'cars_import_example.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')

-- Convert values only after checking that they can be parsed safely.
CREATE TEMP TABLE cars_import_parsed ON COMMIT DROP AS
WITH cleaned AS (
    SELECT
        csv_line,
        btrim(model_id) AS model_id,
        nullif(btrim(registration_number), '') AS registration_number,
        btrim(year) AS year,
        btrim(daily_price) AS daily_price,
        nullif(btrim(status), '') AS status
    FROM cars_import_raw
)
SELECT
    csv_line,
    CASE WHEN model_id ~ '^[0-9]{1,10}$' THEN model_id::bigint END AS model_id,
    registration_number,
    CASE WHEN year ~ '^[0-9]{1,10}$' THEN year::bigint END AS year,
    CASE WHEN daily_price ~ '^-?[0-9]{1,8}([.][0-9]{1,2})?$'
        THEN daily_price::numeric
    END AS daily_price,
    status,
    count(*) OVER (PARTITION BY registration_number) > 1 AS duplicate_in_file
FROM cleaned;

DO $validate$
DECLARE
    -- Keep these values in sync with cars.valid_car_status.
    allowed_statuses CONSTANT text[] := ARRAY['returned', 'not_returned'];
    validation_errors text;
BEGIN
    SELECT string_agg(format('Строка %s: %s', csv_line, problem), E'\n' ORDER BY csv_line)
    INTO validation_errors
    FROM (
        SELECT csv_line, CASE
            WHEN incoming.model_id IS NULL OR NOT EXISTS (
                SELECT 1 FROM car_models WHERE model_id = incoming.model_id
            ) THEN 'нет модели с таким model_id'
            WHEN incoming.registration_number IS NULL
                 OR char_length(incoming.registration_number) > 10
                THEN 'госномер должен содержать от 1 до 10 символов'
            WHEN incoming.duplicate_in_file
                THEN 'госномер повторяется в файле'
            WHEN EXISTS (
                SELECT 1 FROM cars WHERE registration_number = incoming.registration_number
            ) THEN 'госномер уже есть в базе'
            WHEN incoming.year IS NULL OR incoming.year NOT BETWEEN 2000 AND 2147483647
                THEN 'укажите целый год выпуска от 2000 в диапазоне INTEGER'
            WHEN incoming.daily_price IS NULL
                THEN 'цена должна быть числом с максимум 8 цифрами до точки и 2 после'
            WHEN incoming.daily_price <= 0
                THEN 'цена должна быть больше нуля'
            WHEN incoming.status IS NULL OR NOT (incoming.status = ANY (allowed_statuses))
                THEN format('допустимые статусы: %s', array_to_string(allowed_statuses, ', '))
        END AS problem
        FROM cars_import_parsed AS incoming
    ) AS checked
    WHERE problem IS NOT NULL;

    IF validation_errors IS NOT NULL THEN
        RAISE EXCEPTION USING
            MESSAGE = 'Пакет отклонён. Добавлено машин: 0.',
            DETAIL = validation_errors;
    END IF;
END;
$validate$;

INSERT INTO cars (model_id, registration_number, year, daily_price, status)
SELECT model_id::integer, registration_number, year::integer, daily_price, status
FROM cars_import_parsed
ORDER BY csv_line
RETURNING car_id, registration_number, daily_price;

COMMIT;
