from decimal import Decimal
from typing import Annotated, Literal

from pydantic import AwareDatetime, BaseModel, Field, StrictBool, field_validator, model_validator

from .catalog import Payment
from .common import BodyId, Id, InputBody, PageQuery, RentalStatus, ZonedDateTime


class RentalCreate(InputBody):
    client_id: BodyId
    car_ids: Annotated[list[BodyId], Field(min_length=1)]
    start_date: ZonedDateTime
    end_date: ZonedDateTime

    @field_validator("car_ids")
    @classmethod
    def unique_cars(cls, car_ids: list[int]) -> list[int]:
        if len(set(car_ids)) != len(car_ids):
            raise ValueError("Идентификаторы автомобилей в аренде должны быть уникальными.")
        return car_ids

    @model_validator(mode="after")
    def check_period(self):
        if self.end_date <= self.start_date:
            raise ValueError("Окончание аренды должно быть позже её начала.")
        return self


class RentalCreated(BaseModel):
    rental_id: int


class Rental(BaseModel):
    rental_id: int
    client_id: int
    status: RentalStatus


class RentalActivated(BaseModel):
    rental_id: int
    status: RentalStatus


class RentalReturn(BaseModel):
    rental_car_id: int
    actual_return_date: AwareDatetime
    has_damage: bool


class ReturnCreate(InputBody):
    actual_return_date: ZonedDateTime
    has_damage: StrictBool


class ReturnRegistered(BaseModel):
    rental_car_id: int
    car_id: int


class RentalCar(BaseModel):
    rental_car_id: int
    rental_id: int
    car_id: int
    start_date: AwareDatetime
    end_date: AwareDatetime


class RentalCarDetail(RentalCar):
    registration_number: str
    brand: str
    model: str
    category: str
    daily_price: Decimal
    return_info: RentalReturn | None


class RentalDetail(Rental):
    full_name: str
    cars: list[RentalCarDetail]
    payment: Payment | None


class RentalQuery(PageQuery[Literal["rental_id", "client_id", "status"]]):
    client_id: Id | None = None
    status: RentalStatus | None = None


class RentalCarQuery(PageQuery[Literal["rental_car_id", "rental_id", "car_id", "start_date", "end_date"]]):
    rental_id: Id | None = None
    car_id: Id | None = None
    start_date_from: ZonedDateTime | None = None
    start_date_to: ZonedDateTime | None = None


class RentalReturnQuery(PageQuery[Literal["rental_car_id", "actual_return_date", "has_damage"]]):
    rental_id: Id | None = None
    car_id: Id | None = None
    has_damage: bool | None = None
    actual_return_date_from: ZonedDateTime | None = None
    actual_return_date_to: ZonedDateTime | None = None
