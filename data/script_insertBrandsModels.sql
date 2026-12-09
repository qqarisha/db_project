BEGIN;

INSERT INTO brands (name)
VALUES
    ('Toyota'),
    ('Kia'),
    ('Hyundai'),
    ('BMW'),
    ('Volkswagen'),
    ('Mercedes-Benz'),
    ('Audi'),
    ('Skoda'),
    ('Nissan'),
    ('Mazda'),
    ('Ford'),
    ('Honda'),
    ('Renault'),
    ('Chery'),
    ('Geely')
ON CONFLICT (name) DO NOTHING;

INSERT INTO car_models (brand_id, name, category)
VALUES
    ((SELECT brand_id FROM brands WHERE name = 'Toyota'), 'Camry', 'Business'),
    ((SELECT brand_id FROM brands WHERE name = 'Toyota'), 'RAV4', 'SUV'),
    ((SELECT brand_id FROM brands WHERE name = 'Kia'), 'Rio', 'Economy'),
    ((SELECT brand_id FROM brands WHERE name = 'Kia'), 'Sportage', 'SUV'),
    ((SELECT brand_id FROM brands WHERE name = 'Hyundai'), 'Solaris', 'Economy'),
    ((SELECT brand_id FROM brands WHERE name = 'Hyundai'), 'Tucson', 'SUV'),
    ((SELECT brand_id FROM brands WHERE name = 'BMW'), '320i', 'Premium'),
    ((SELECT brand_id FROM brands WHERE name = 'BMW'), 'X5', 'Premium'),
    ((SELECT brand_id FROM brands WHERE name = 'Volkswagen'), 'Polo', 'Economy'),
    ((SELECT brand_id FROM brands WHERE name = 'Volkswagen'), 'Tiguan', 'SUV'),
    ((SELECT brand_id FROM brands WHERE name = 'Mercedes-Benz'), 'C-Class', 'Premium'),
    ((SELECT brand_id FROM brands WHERE name = 'Mercedes-Benz'), 'GLC', 'Premium'),
    ((SELECT brand_id FROM brands WHERE name = 'Audi'), 'A4', 'Business'),
    ((SELECT brand_id FROM brands WHERE name = 'Audi'), 'Q5', 'SUV'),
    ((SELECT brand_id FROM brands WHERE name = 'Skoda'), 'Octavia', 'Comfort'),
    ((SELECT brand_id FROM brands WHERE name = 'Skoda'), 'Kodiaq', 'SUV'),
    ((SELECT brand_id FROM brands WHERE name = 'Nissan'), 'Qashqai', 'SUV'),
    ((SELECT brand_id FROM brands WHERE name = 'Mazda'), 'CX-5', 'SUV'),
    ((SELECT brand_id FROM brands WHERE name = 'Ford'), 'Focus', 'Comfort'),
    ((SELECT brand_id FROM brands WHERE name = 'Honda'), 'Civic', 'Comfort'),
    ((SELECT brand_id FROM brands WHERE name = 'Renault'), 'Logan', 'Economy'),
    ((SELECT brand_id FROM brands WHERE name = 'Renault'), 'Duster', 'SUV'),
    ((SELECT brand_id FROM brands WHERE name = 'Chery'), 'Tiggo 7 Pro', 'SUV'),
    ((SELECT brand_id FROM brands WHERE name = 'Geely'), 'Coolray', 'SUV')
ON CONFLICT (brand_id, name) DO NOTHING;

COMMIT;