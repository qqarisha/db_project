\set ON_ERROR_STOP on
\encoding UTF8

BEGIN;

CREATE TEMP TABLE rentals_import_raw (
    csv_line integer GENERATED ALWAYS AS IDENTITY (START WITH 2),
    client_id text,
    status text
) ON COMMIT DROP;

\copy rentals_import_raw (client_id, status) FROM 'rentals_import.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')

CREATE TEMP TABLE rentals_import_parsed ON COMMIT DROP AS
WITH cleaned AS (
    SELECT
        csv_line,
        btrim(client_id) AS client_id,
        nullif(btrim(status), '') AS status
    FROM rentals_import_raw
)
SELECT
    csv_line,
    CASE WHEN client_id ~ '^[0-9]{1,10}$' THEN client_id::bigint END AS client_id,
    status,
    count(*) FILTER (WHERE status = 'active') OVER (PARTITION BY client_id) > 1 AS multiple_active_in_file
FROM cleaned;

DO $validate$
DECLARE
    -- Keep these values in sync with rentals.valid_rental_status.
    allowed_statuses CONSTANT text[] := ARRAY['planned', 'active', 'cancelled', 'completed'];
    validation_errors text;
BEGIN
    SELECT string_agg(format('Строка %s: %s', csv_line, problem), E'\n' ORDER BY csv_line)
    INTO validation_errors
    FROM (
        SELECT csv_line, CASE
            WHEN incoming.client_id IS NULL OR incoming.client_id > 2147483647
                 OR NOT EXISTS (
                     SELECT 1 FROM clients WHERE client_id = incoming.client_id
                 ) THEN 'нет клиента с таким client_id'
            WHEN incoming.status IS NULL OR NOT (incoming.status = ANY (allowed_statuses))
                THEN format('допустимые статусы: %s', array_to_string(allowed_statuses, ', '))
            WHEN incoming.status = 'active' AND incoming.multiple_active_in_file
                THEN 'у клиента не может быть более одной активной аренды в файле'
            WHEN incoming.status = 'active' AND EXISTS (
                SELECT 1
                FROM rentals
                WHERE client_id = incoming.client_id
                  AND status = 'active'
            ) THEN 'у клиента уже есть активная аренда в базе'
        END AS problem
        FROM rentals_import_parsed AS incoming
    ) AS checked
    WHERE problem IS NOT NULL;

    IF validation_errors IS NOT NULL THEN
        RAISE EXCEPTION USING
            MESSAGE = 'Пакет отклонён. Добавлено аренд: 0.',
            DETAIL = validation_errors;
    END IF;
END;
$validate$;

INSERT INTO rentals (client_id, status)
SELECT client_id::integer, status
FROM rentals_import_parsed
ORDER BY csv_line
RETURNING rental_id, client_id, status;

COMMIT;