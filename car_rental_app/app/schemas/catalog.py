from datetime import date
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, Field

from .common import (
    BodyId, CalendarDate, CarStatus, Id, InputBody, Money, PageQuery, PatchBody,
    ShortName, Year, omitted,
)

FullName = Annotated[str, Field(min_length=1, max_length=100)]
Phone = Annotated[str, Field(max_length=20)]
Email = Annotated[str, Field(max_length=50, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")]
RegistrationNumber = Annotated[str, Field(min_length=1, max_length=10)]
PaymentMethod = Annotated[str, Field(min_length=1, max_length=15)]


class ClientCreate(InputBody):
    full_name: FullName
    phone: Phone | None = None
    email: Email
    driver_license: ShortName


class ClientPatch(PatchBody):
    full_name: FullName = Field(default_factory=omitted)
    phone: Phone | None = None
    email: Email = Field(default_factory=omitted)
    driver_license: ShortName = Field(default_factory=omitted)


class Client(BaseModel):
    client_id: int
    full_name: str
    phone: str | None
    email: str
    driver_license: str


class ClientQuery(PageQuery[Literal["client_id", "full_name", "phone", "email", "driver_license"]]):
    full_name: FullName | None = None
    phone: Phone | None = None
    email: ShortName | None = None
    driver_license: ShortName | None = None


class BrandCreate(InputBody):
    name: ShortName


class BrandPatch(PatchBody):
    name: ShortName = Field(default_factory=omitted)


class Brand(BaseModel):
    brand_id: int
    name: str


class BrandQuery(PageQuery[Literal["brand_id", "name"]]):
    name: ShortName | None = None


class ModelCreate(InputBody):
    brand_id: BodyId
    name: ShortName
    category: ShortName


class ModelPatch(PatchBody):
    brand_id: BodyId = Field(default_factory=omitted)
    name: ShortName = Field(default_factory=omitted)
    category: ShortName = Field(default_factory=omitted)


class CarModel(BaseModel):
    model_id: int
    brand_id: int
    name: str
    category: str


class ModelQuery(PageQuery[Literal["model_id", "brand_id", "name", "category"]]):
    brand_id: Id | None = None
    name: ShortName | None = None
    category: ShortName | None = None


class CarCreate(InputBody):
    model_id: BodyId
    registration_number: RegistrationNumber
    year: Annotated[Year, Field(strict=True)]
    daily_price: Money


class CarPatch(PatchBody):
    model_id: BodyId = Field(default_factory=omitted)
    registration_number: RegistrationNumber = Field(default_factory=omitted)
    year: Annotated[Year, Field(strict=True)] = Field(default_factory=omitted)
    daily_price: Money = Field(default_factory=omitted)


class Car(BaseModel):
    car_id: int
    model_id: int
    registration_number: str
    year: int
    daily_price: Decimal
    status: CarStatus


class CarQuery(PageQuery[Literal["car_id", "model_id", "registration_number", "year", "daily_price", "status"]]):
    model_id: Id | None = None
    brand_id: Id | None = None
    category: ShortName | None = None
    registration_number: RegistrationNumber | None = None
    status: CarStatus | None = None
    price_from: Money | None = None
    price_to: Money | None = None
    year_from: Year | None = None
    year_to: Year | None = None


class PaymentCreate(InputBody):
    rental_id: BodyId
    amount: Money
    payment_date: CalendarDate
    payment_method: PaymentMethod


class PaymentPatch(PatchBody):
    rental_id: BodyId = Field(default_factory=omitted)
    amount: Money = Field(default_factory=omitted)
    payment_date: CalendarDate = Field(default_factory=omitted)
    payment_method: PaymentMethod = Field(default_factory=omitted)


class Payment(BaseModel):
    payment_id: int
    rental_id: int
    amount: Decimal
    payment_date: date
    payment_method: str


class PaymentQuery(PageQuery[Literal["payment_id", "rental_id", "amount", "payment_date", "payment_method"]]):
    rental_id: Id | None = None
    payment_method: PaymentMethod | None = None
    payment_date_from: CalendarDate | None = None
    payment_date_to: CalendarDate | None = None
