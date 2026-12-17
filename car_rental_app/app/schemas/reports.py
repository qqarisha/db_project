from datetime import date, timedelta
from decimal import Decimal
from typing import Literal

from pydantic import AwareDatetime, BaseModel

from .catalog import FullName, RegistrationNumber
from .common import CalendarDate, Id, PageQuery, RentalStatus, ShortName


class CarRanking(BaseModel):
    car_id: int
    registration_number: str
    category: str
    rental_count: int
    category_rank: int


class RankingQuery(PageQuery[Literal["car_id", "registration_number", "category", "rental_count", "category_rank"]]):
    category: ShortName | None = None


class RentalGap(BaseModel):
    registration_number: str
    rental_id: int
    previous_end_date: AwareDatetime
    start_date: AwareDatetime
    gap_between_rentals: timedelta


class GapQuery(PageQuery[Literal[
    "registration_number", "rental_id", "previous_end_date", "start_date", "gap_between_rentals"
]]):
    registration_number: RegistrationNumber | None = None
    rental_id: Id | None = None


class ClientPaymentShare(BaseModel):
    client_id: int
    full_name: str
    rental_id: int
    payment_id: int
    amount: Decimal
    total_paid: Decimal
    payment_share_percent: Decimal | None


class ShareQuery(PageQuery[Literal[
    "client_id", "full_name", "rental_id", "payment_id", "amount", "total_paid", "payment_share_percent"
]]):
    client_id: Id | None = None
    rental_id: Id | None = None


class HighPayingClient(BaseModel):
    client_id: int
    full_name: str
    payment_count: int
    total_paid: Decimal


class HighSpendingQuery(PageQuery[Literal["client_id", "full_name", "payment_count", "total_paid"]]):
    full_name: FullName | None = None


class AboveAverageCarRate(BaseModel):
    car_id: int
    registration_number: str
    model_name: str
    category: str
    daily_price: Decimal
    average_daily_price: Decimal


class AboveAverageQuery(PageQuery[Literal[
    "car_id", "registration_number", "model_name", "category", "daily_price", "average_daily_price"
]]):
    category: ShortName | None = None


class ClientWithCompletedRentals(BaseModel):
    client_id: int
    full_name: str


class CompletedClientsQuery(PageQuery[Literal["client_id", "full_name"]]):
    full_name: FullName | None = None


class UnpaidRental(BaseModel):
    rental_id: int
    full_name: str
    status: RentalStatus


class UnpaidRentalsQuery(PageQuery[Literal["rental_id", "full_name", "status"]]):
    status: RentalStatus | None = None


class MonthlyRentalStats(BaseModel):
    month: date
    rental_count: int
    completed_count: int
    cancelled_count: int
    total_car_assignments: int
    total_payments: Decimal


class MonthlyQuery(PageQuery[Literal[
    "month", "rental_count", "completed_count", "cancelled_count", "total_car_assignments", "total_payments"
]]):
    month_from: CalendarDate | None = None
    month_to: CalendarDate | None = None
