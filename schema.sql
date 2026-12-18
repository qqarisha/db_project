CREATE TABLE clients
(
    client_id SERIAL PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL,
    phone VARCHAR(20),
    email VARCHAR(50) NOT NULL UNIQUE,
    driver_license VARCHAR(50) NOT NULL UNIQUE
);

CREATE TABLE brands
(
	brand_id SERIAL PRIMARY KEY,
	name VARCHAR(50) NOT NULL UNIQUE 
);

CREATE TABLE car_models
(
	model_id SERIAL PRIMARY KEY,
	brand_id INTEGER NOT NULL REFERENCES brands (brand_id) ON DELETE RESTRICT,
	name VARCHAR(50) NOT NULL,
	category VARCHAR(50) NOT NULL,
	UNIQUE (brand_id, name)
);

CREATE TABLE cars
(
	car_id SERIAL PRIMARY KEY,
	model_id INTEGER NOT NULL REFERENCES car_models (model_id) ON DELETE RESTRICT,
	registration_number VARCHAR(10) NOT NULL UNIQUE,
	year INTEGER NOT NULL CHECK (year >= 2000),
	daily_price NUMERIC(10,2) NOT NULL CHECK (daily_price > 0),
	status VARCHAR(15) NOT NULL CONSTRAINT valid_car_status CHECK (status IN ('returned', 'not_returned'))
);

CREATE TABLE rentals
(
	rental_id SERIAL PRIMARY KEY,
	client_id INTEGER NOT NULL REFERENCES clients (client_id) ON DELETE RESTRICT,
	created_at TIMESTAMPTZ DEFAULT now(),
	status VARCHAR(15) NOT NULL CONSTRAINT valid_rental_status CHECK (status IN ('planned', 'active', 'cancelled', 'completed'))
);

CREATE TABLE payments
(
	payment_id SERIAL PRIMARY KEY,
	rental_id INTEGER NOT NULL UNIQUE REFERENCES rentals (rental_id) ON DELETE CASCADE,
	amount NUMERIC(10,2) NOT NULL CHECK (amount > 0),
	payment_date DATE NOT NULL,
	payment_method VARCHAR(15) NOT NULL
);

CREATE TABLE rental_cars
(
    rental_car_id SERIAL PRIMARY KEY,
    rental_id INTEGER NOT NULL REFERENCES rentals (rental_id) ON DELETE CASCADE,
    car_id INTEGER NOT NULL REFERENCES cars (car_id) ON DELETE RESTRICT,
    start_date TIMESTAMPTZ NOT NULL,
    end_date TIMESTAMPTZ NOT NULL CHECK (end_date > start_date)
);

CREATE TABLE rental_returns (
    rental_car_id INTEGER PRIMARY KEY REFERENCES rental_cars(rental_car_id) ON DELETE CASCADE,
    actual_return_date TIMESTAMPTZ NOT NULL,
    has_damage BOOLEAN NOT NULL
);


-- 2. нетривиальные ограничения
-- 1
CREATE EXTENSION IF NOT EXISTS btree_gist;
ALTER TABLE rental_cars
ADD CONSTRAINT rental_cars_no_overlap
EXCLUDE USING gist (
    car_id WITH =,
    tstzrange(start_date, end_date, '[)') WITH &&
);
-- 2
CREATE UNIQUE INDEX rentals_one_active_per_client
ON rentals (client_id)
WHERE status = 'active';
-- 3 это наша дата начала аренды не позже даты конца (при создании таблицы)
