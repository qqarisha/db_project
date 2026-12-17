#!/bin/bash
set -e

psql \
    --username "$POSTGRES_USER" \
    --dbname "$POSTGRES_DB" \
    --set=ON_ERROR_STOP=1 \
    --set=app_password="$APP_DB_PASSWORD" <<'EOSQL'
ALTER ROLE car_rental_app WITH PASSWORD :'app_password';
EOSQL