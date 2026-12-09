\set ON_ERROR_STOP on
\encoding UTF8

BEGIN;

CREATE TEMP TABLE clients_import_raw (
    csv_line integer GENERATED ALWAYS AS IDENTITY (START WITH 2),
    full_name text,
    phone text,
    email text,
    driver_license text
) ON COMMIT DROP;

\copy clients_import_raw (full_name, phone, email, driver_license) FROM 'clients_import.csv' WITH (FORMAT csv, HEADER true, ENCODING 'UTF8')

CREATE TEMP TABLE clients_import_parsed ON COMMIT DROP AS
WITH cleaned AS (
    SELECT
        csv_line,
        nullif(btrim(full_name), '') AS full_name,
        nullif(btrim(phone), '') AS phone,
        nullif(lower(btrim(email)), '') AS email,
        nullif(btrim(driver_license), '') AS driver_license
    FROM clients_import_raw
)
SELECT
    csv_line,
    full_name,
    phone,
    email,
    driver_license,
    count(*) OVER (PARTITION BY email) > 1 AS duplicate_email_in_file,
    count(*) OVER (PARTITION BY driver_license) > 1 AS duplicate_license_in_file
FROM cleaned;

DO $validate$
DECLARE
    validation_errors text;
BEGIN
    SELECT string_agg(format('Строка %s: %s', csv_line, problem), E'\n' ORDER BY csv_line)
    INTO validation_errors
    FROM (
        SELECT csv_line, CASE
            WHEN incoming.full_name IS NULL OR char_length(incoming.full_name) > 100
                THEN 'ФИО обязательно и должно содержать до 100 символов'
            WHEN incoming.phone IS NOT NULL AND char_length(incoming.phone) > 20
                THEN 'телефон должен содержать не более 20 символов'
            WHEN incoming.email IS NULL OR char_length(incoming.email) > 50
                 OR incoming.email !~ '^[^@\s]+@[^@\s]+\.[^@\s]+$'
                THEN 'укажите корректный email длиной до 50 символов'
            WHEN incoming.duplicate_email_in_file
                THEN 'email повторяется в файле'
            WHEN EXISTS (
                SELECT 1 FROM clients WHERE lower(email) = incoming.email
            ) THEN 'email уже есть в базе'
            WHEN incoming.driver_license IS NULL OR char_length(incoming.driver_license) > 50
                THEN 'водительское удостоверение обязательно и должно быть до 50 символов'
            WHEN incoming.duplicate_license_in_file
                THEN 'водительское удостоверение повторяется в файле'
            WHEN EXISTS (
                SELECT 1 FROM clients WHERE driver_license = incoming.driver_license
            ) THEN 'водительское удостоверение уже есть в базе'
        END AS problem
        FROM clients_import_parsed AS incoming
    ) AS checked
    WHERE problem IS NOT NULL;

    IF validation_errors IS NOT NULL THEN
        RAISE EXCEPTION USING
            MESSAGE = 'Пакет отклонён. Добавлено клиентов: 0.',
            DETAIL = validation_errors;
    END IF;
END;
$validate$;

INSERT INTO clients (full_name, phone, email, driver_license)
SELECT full_name, phone, email, driver_license
FROM clients_import_parsed
ORDER BY csv_line
RETURNING client_id, full_name, email;

COMMIT;