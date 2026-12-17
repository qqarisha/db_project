from typing import Annotated

from fastapi import APIRouter, Query

from ..repositories import reports
from ..schemas.common import Page
from ..schemas.reports import (
    AboveAverageCarRate, AboveAverageQuery, CarRanking, ClientPaymentShare, ClientWithCompletedRentals,
    CompletedClientsQuery, GapQuery, HighPayingClient, HighSpendingQuery, MonthlyQuery, MonthlyRentalStats,
    RankingQuery, RentalGap, ShareQuery, UnpaidRental, UnpaidRentalsQuery,
)

router = APIRouter(prefix="/reports", tags=["Аналитические отчёты"])


@router.get("/car-category-ranking", response_model=Page[CarRanking], summary="Рейтинг автомобилей по категориям")
def car_category_ranking(params: Annotated[RankingQuery, Query()]):
    return reports.ranking.list(params)


@router.get("/rental-gaps", response_model=Page[RentalGap], summary="Интервалы между арендами автомобиля")
def rental_gaps(params: Annotated[GapQuery, Query()]):
    return reports.rental_gaps.list(params)


@router.get(
    "/client-payment-shares", response_model=Page[ClientPaymentShare], summary="Доля платежа в сумме оплат клиента",
)
def client_payment_shares(params: Annotated[ShareQuery, Query()]):
    return reports.payment_shares.list(params)


@router.get("/high-paying-clients", response_model=Page[HighPayingClient], summary="Клиенты с оплатой свыше 50 000 ₽")
def high_paying_clients(params: Annotated[HighSpendingQuery, Query()]):
    return reports.high_paying_clients.list(params)


@router.get(
    "/above-average-car-rates", response_model=Page[AboveAverageCarRate], summary="Автомобили с тарифом выше среднего",
)
def above_average_car_rates(params: Annotated[AboveAverageQuery, Query()]):
    return reports.above_average_car_rates.list(params)


@router.get(
    "/clients-with-completed-rentals",
    response_model=Page[ClientWithCompletedRentals],
    summary="Клиенты с завершёнными арендами",
)
def clients_with_completed_rentals(params: Annotated[CompletedClientsQuery, Query()]):
    return reports.completed_clients.list(params)


@router.get("/unpaid-rentals", response_model=Page[UnpaidRental], summary="Аренды без оплаты")
def unpaid_rentals(params: Annotated[UnpaidRentalsQuery, Query()]):
    return reports.unpaid_rentals.list(params)


@router.get("/monthly-rental-stats", response_model=Page[MonthlyRentalStats], summary="Помесячная сводка по арендам")
def monthly_stats(params: Annotated[MonthlyQuery, Query()]):
    return reports.monthly_stats.list(params)


@router.get(
    "/monthly-rental-stats-snapshot",
    response_model=Page[MonthlyRentalStats],
    summary="Сохранённая помесячная сводка",
    description="Возвращает данные с момента последнего обновления представления monthlyrentalstats.",
)
def monthly_stats_snapshot(params: Annotated[MonthlyQuery, Query()]):
    return reports.monthly_snapshot.list(params)
