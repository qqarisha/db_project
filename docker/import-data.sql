\set ON_ERROR_STOP on
\encoding UTF8
\pset pager off

\cd /seed/clients
\i import_clients.sql

\cd /seed/cars
\i import_cars.sql

\cd /seed/rentals
\i import_rentals.sql

\cd /seed
\i generateDataToTable.sql