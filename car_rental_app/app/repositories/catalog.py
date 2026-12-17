from .common import Table

clients = Table(
    "clients", "client_id", "Клиент не найден.",
    {
        "full_name": "strpos(lower(entity.full_name), lower(%s)) > 0",
        "phone": "strpos(entity.phone, %s) > 0",
        "email": "strpos(lower(entity.email), lower(%s)) > 0",
        "driver_license": "entity.driver_license = %s",
    },
)
brands = Table(
    "brands", "brand_id", "Марка не найдена.",
    {"name": "strpos(lower(entity.name), lower(%s)) > 0"},
)
car_models = Table(
    "car_models", "model_id", "Модель автомобиля не найдена.",
    {
        "brand_id": "entity.brand_id = %s",
        "name": "strpos(lower(entity.name), lower(%s)) > 0",
        "category": "entity.category = %s",
    },
)
cars = Table(
    "cars", "car_id", "Автомобиль не найден.",
    {
        "model_id": "entity.model_id = %s",
        "brand_id": "model.brand_id = %s",
        "category": "model.category = %s",
        "registration_number": "entity.registration_number = %s",
        "status": "entity.status = %s",
        "price_from": "entity.daily_price >= %s",
        "price_to": "entity.daily_price <= %s",
        "year_from": "entity.year >= %s",
        "year_to": "entity.year <= %s",
    },
    joins=" JOIN public.car_models AS model ON model.model_id = entity.model_id",
)
payments = Table(
    "payments", "payment_id", "Платёж не найден.",
    {
        "rental_id": "entity.rental_id = %s",
        "payment_method": "entity.payment_method = %s",
        "payment_date_from": "entity.payment_date >= %s",
        "payment_date_to": "entity.payment_date <= %s",
    },
)
