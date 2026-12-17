from typing import Annotated

from fastapi import APIRouter, Query, Response

from ..errors import CONFLICT, NOT_FOUND
from ..repositories import catalog
from ..schemas.catalog import (
    Brand, BrandCreate, BrandPatch, BrandQuery,
    Car, CarCreate, CarModel, CarPatch, CarQuery,
    Client, ClientCreate, ClientPatch, ClientQuery,
    ModelCreate, ModelPatch, ModelQuery,
    Payment, PaymentCreate, PaymentPatch, PaymentQuery,
)
from ..schemas.common import Id, Page

clients = APIRouter(prefix="/clients", tags=["Клиенты"])
brands = APIRouter(prefix="/brands", tags=["Марки"])
models = APIRouter(prefix="/car-models", tags=["Модели автомобилей"])
cars = APIRouter(prefix="/cars", tags=["Автомобили"])
payments = APIRouter(prefix="/payments", tags=["Платежи"])


@clients.get("", response_model=Page[Client], summary="Список клиентов")
def list_clients(params: Annotated[ClientQuery, Query()]):
    return catalog.clients.list(params)


@clients.post("", response_model=Client, status_code=201, summary="Создать клиента", responses=CONFLICT)
def create_client(body: ClientCreate):
    return catalog.clients.create(body.model_dump())


@clients.get("/{client_id}", response_model=Client, summary="Получить клиента", responses=NOT_FOUND)
def get_client(client_id: Id):
    return catalog.clients.get(client_id)


@clients.patch("/{client_id}", response_model=Client, summary="Изменить клиента", responses=NOT_FOUND | CONFLICT)
def update_client(client_id: Id, body: ClientPatch):
    return catalog.clients.update(client_id, body.model_dump(exclude_unset=True))


@clients.delete(
    "/{client_id}", status_code=204, response_class=Response, summary="Удалить клиента", responses=NOT_FOUND | CONFLICT,
)
def delete_client(client_id: Id):
    catalog.clients.delete(client_id)


@brands.get("", response_model=Page[Brand], summary="Список марок")
def list_brands(params: Annotated[BrandQuery, Query()]):
    return catalog.brands.list(params)


@brands.post("", response_model=Brand, status_code=201, summary="Создать марку", responses=CONFLICT)
def create_brand(body: BrandCreate):
    return catalog.brands.create(body.model_dump())


@brands.get("/{brand_id}", response_model=Brand, summary="Получить марку", responses=NOT_FOUND)
def get_brand(brand_id: Id):
    return catalog.brands.get(brand_id)


@brands.patch("/{brand_id}", response_model=Brand, summary="Изменить марку", responses=NOT_FOUND | CONFLICT)
def update_brand(brand_id: Id, body: BrandPatch):
    return catalog.brands.update(brand_id, body.model_dump(exclude_unset=True))


@brands.delete(
    "/{brand_id}", status_code=204, response_class=Response, summary="Удалить марку", responses=NOT_FOUND | CONFLICT,
)
def delete_brand(brand_id: Id):
    catalog.brands.delete(brand_id)


@models.get("", response_model=Page[CarModel], summary="Список моделей автомобилей")
def list_models(params: Annotated[ModelQuery, Query()]):
    return catalog.car_models.list(params)


@models.post("", response_model=CarModel, status_code=201, summary="Создать модель автомобиля", responses=CONFLICT)
def create_model(body: ModelCreate):
    return catalog.car_models.create(body.model_dump())


@models.get("/{model_id}", response_model=CarModel, summary="Получить модель автомобиля", responses=NOT_FOUND)
def get_model(model_id: Id):
    return catalog.car_models.get(model_id)


@models.patch(
    "/{model_id}", response_model=CarModel, summary="Изменить модель автомобиля", responses=NOT_FOUND | CONFLICT,
)
def update_model(model_id: Id, body: ModelPatch):
    return catalog.car_models.update(model_id, body.model_dump(exclude_unset=True))


@models.delete(
    "/{model_id}", status_code=204, response_class=Response, summary="Удалить модель автомобиля",
    responses=NOT_FOUND | CONFLICT,
)
def delete_model(model_id: Id):
    catalog.car_models.delete(model_id)


@cars.get("", response_model=Page[Car], summary="Список автомобилей")
def list_cars(params: Annotated[CarQuery, Query()]):
    return catalog.cars.list(params)


@cars.post(
    "", response_model=Car, status_code=201, summary="Добавить автомобиль",
    description="При создании автомобиль получает статус returned.",
    responses=CONFLICT,
)
def create_car(body: CarCreate):
    return catalog.cars.create({**body.model_dump(), "status": "returned"})


@cars.get("/{car_id}", response_model=Car, summary="Получить автомобиль", responses=NOT_FOUND)
def get_car(car_id: Id):
    return catalog.cars.get(car_id)


@cars.patch("/{car_id}", response_model=Car, summary="Изменить данные автомобиля", responses=NOT_FOUND | CONFLICT)
def update_car(car_id: Id, body: CarPatch):
    return catalog.cars.update(car_id, body.model_dump(exclude_unset=True))


@cars.delete(
    "/{car_id}", status_code=204, response_class=Response, summary="Удалить автомобиль", responses=NOT_FOUND | CONFLICT,
)
def delete_car(car_id: Id):
    catalog.cars.delete(car_id)


@payments.get("", response_model=Page[Payment], summary="Список платежей")
def list_payments(params: Annotated[PaymentQuery, Query()]):
    return catalog.payments.list(params)


@payments.post("", response_model=Payment, status_code=201, summary="Создать платёж", responses=CONFLICT)
def create_payment(body: PaymentCreate):
    return catalog.payments.create(body.model_dump())


@payments.get("/{payment_id}", response_model=Payment, summary="Получить платёж", responses=NOT_FOUND)
def get_payment(payment_id: Id):
    return catalog.payments.get(payment_id)


@payments.patch("/{payment_id}", response_model=Payment, summary="Изменить платёж", responses=NOT_FOUND | CONFLICT)
def update_payment(payment_id: Id, body: PaymentPatch):
    return catalog.payments.update(payment_id, body.model_dump(exclude_unset=True))


@payments.delete(
    "/{payment_id}", status_code=204, response_class=Response, summary="Удалить платёж", responses=NOT_FOUND | CONFLICT,
)
def delete_payment(payment_id: Id):
    catalog.payments.delete(payment_id)


router = APIRouter()
for resource in (clients, brands, models, cars, payments):
    router.include_router(resource)
