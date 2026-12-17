BEGIN;

CREATE ROLE car_rental_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;

GRANT CONNECT ON DATABASE car_rental TO car_rental_app;
GRANT USAGE ON SCHEMA public TO car_rental_app;
ALTER ROLE car_rental_app IN DATABASE car_rental SET search_path = pg_catalog, public, pg_temp;

GRANT SELECT ON public.clients, public.brands, public.car_models, public.cars,
    public.rentals, public.rental_cars, public.rental_returns, public.payments,
    public.rentalinfo, public.clientpaymentshare, public.monthlyrentalstats
TO car_rental_app;

GRANT INSERT (full_name, phone, email, driver_license),
      UPDATE (full_name, phone, email, driver_license) ON public.clients TO car_rental_app;
GRANT INSERT (name), UPDATE (name) ON public.brands TO car_rental_app;
GRANT INSERT (brand_id, name, category), UPDATE (brand_id, name, category)
    ON public.car_models TO car_rental_app;
GRANT INSERT (model_id, registration_number, year, daily_price, status),
      UPDATE (model_id, registration_number, year, daily_price, status)
    ON public.cars TO car_rental_app;
GRANT INSERT (rental_id, amount, payment_date, payment_method),
      UPDATE (rental_id, amount, payment_date, payment_method)
    ON public.payments TO car_rental_app;
GRANT DELETE ON public.clients, public.brands, public.car_models, public.cars,
    public.payments, public.rentals
TO car_rental_app;

-- Права вызывающей роли для функций и триггеров.
GRANT INSERT (client_id, status), UPDATE (status) ON public.rentals TO car_rental_app;
GRANT INSERT (rental_id, car_id, start_date, end_date) ON public.rental_cars TO car_rental_app;
-- FOR UPDATE в register_return требует UPDATE хотя бы на один столбец позиции.
GRANT UPDATE (rental_car_id) ON public.rental_cars TO car_rental_app;
GRANT INSERT (rental_car_id, actual_return_date, has_damage) ON public.rental_returns TO car_rental_app;
GRANT INSERT (table_name, operation, old_data, new_data) ON public.audit_log TO car_rental_app;

GRANT USAGE ON SEQUENCE public.clients_client_id_seq, public.brands_brand_id_seq,
    public.car_models_model_id_seq, public.cars_car_id_seq, public.payments_payment_id_seq,
    public.rentals_rental_id_seq, public.rental_cars_rental_car_id_seq
TO car_rental_app;

GRANT EXECUTE ON FUNCTION public.create_rental(integer, integer[], timestamptz, timestamptz),
    public.register_return(integer, timestamptz, boolean)
TO car_rental_app;

COMMIT;
