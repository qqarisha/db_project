from typing import Annotated

from fastapi import APIRouter, Query, Response

from ..errors import CONFLICT, NOT_FOUND, ErrorResponse
from ..repositories import rentals as repository
from ..schemas.common import Id, Page
from ..schemas.rentals import (
    Rental, RentalActivated, RentalCar, RentalCarQuery, RentalCreate, RentalCreated, RentalDetail,
    RentalQuery, RentalReturn, RentalReturnQuery, ReturnCreate, ReturnRegistered,
)
from ..services import rentals as service

rentals = APIRouter(prefix="/rentals", tags=["Аренды"])
cars = APIRouter(prefix="/rental-cars", tags=["Позиции аренды"])
returns = APIRouter(prefix="/rental-returns", tags=["Возвраты"])


@rentals.get("", response_model=Page[Rental], summary="Список аренд")
def list_rentals(params: Annotated[RentalQuery, Query()]):
    return repository.rentals.list(params)


@rentals.post(
    "", response_model=RentalCreated, status_code=201, summary="Оформить аренду",
    description="Вызывает create_rental и возвращает идентификатор запланированной аренды.",
    responses=CONFLICT,
)
def create_rental(body: RentalCreate):
    return service.create_rental(body)


@rentals.get("/{rental_id}", response_model=RentalDetail, summary="Получить подробности аренды", responses=NOT_FOUND)
def get_rental(rental_id: Id):
    return repository.rental_detail(rental_id)


@rentals.delete(
    "/{rental_id}", status_code=204, response_class=Response, summary="Удалить аренду",
    description="Удаление активной аренды запрещено. При удалении остальных аренд каскадно удаляются позиции, возвраты и связанный платёж.",
    responses=NOT_FOUND | CONFLICT,
)
def delete_rental(rental_id: Id):
    repository.delete_rental(rental_id)


@rentals.post(
    "/{rental_id}/activate",
    response_model=RentalActivated,
    summary="Активировать аренду",
    description="Вызывает activate_rental и возвращает статус аренды, прочитанный в той же транзакции.",
    responses=NOT_FOUND | CONFLICT | {
        501: {"model": ErrorResponse, "description": "Функция активации пока отсутствует."},
    },
)
def activate_rental(rental_id: Id):
    return service.activate_rental(rental_id)


@cars.get("", response_model=Page[RentalCar], summary="Список позиций аренды")
def list_rental_cars(params: Annotated[RentalCarQuery, Query()]):
    return repository.rental_cars.list(params)


@cars.get("/{rental_car_id}", response_model=RentalCar, summary="Получить позицию аренды", responses=NOT_FOUND)
def get_rental_car(rental_car_id: Id):
    return repository.rental_cars.get(rental_car_id)


@cars.post(
    "/{rental_car_id}/return",
    response_model=ReturnRegistered,
    status_code=201,
    summary="Зарегистрировать возврат автомобиля",
    description="Вызывает register_return и возвращает идентификаторы позиции и автомобиля.",
    responses=NOT_FOUND | CONFLICT,
)
def register_return(rental_car_id: Id, body: ReturnCreate):
    return service.register_return(rental_car_id, body)


@returns.get("", response_model=Page[RentalReturn], summary="Список возвратов автомобилей")
def list_rental_returns(params: Annotated[RentalReturnQuery, Query()]):
    return repository.rental_returns.list(params)


@returns.get(
    "/{rental_car_id}", response_model=RentalReturn, summary="Получить возврат автомобиля", responses=NOT_FOUND,
)
def get_rental_return(rental_car_id: Id):
    return repository.rental_returns.get(rental_car_id)


router = APIRouter()
for resource in (rentals, cars, returns):
    router.include_router(resource)
