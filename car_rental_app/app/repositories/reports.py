from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from psycopg import sql

from ..schemas.common import PageQuery
from .common import Row, filtered_query, page_rows

QUERIES_PATH = Path(__file__).resolve().parents[3] / "db_project" / "analytical_queries.sql"


@lru_cache(maxsize=1)
def source_file() -> str:
    return QUERIES_PATH.read_text(encoding="utf-8-sig")


def report_statement(heading: str) -> sql.SQL:
    # Заголовки исходного файла выделяют запросы отчётов перед определениями представлений.
    _, marker, section = source_file().partition(f"--{heading}\n")
    statement, terminator, _ = section.partition(";\n")
    statement = statement.strip()
    if not marker or not terminator or not statement.startswith(("WITH ", "SELECT\n", "SELECT ")):
        raise RuntimeError(f"В analytical_queries.sql отсутствует запрос отчёта {heading!r}.")
    return sql.SQL(statement)


@dataclass(frozen=True)
class Report:
    order: tuple[tuple[str, str], ...]
    filters: dict[str, str]
    heading: str | None = None
    view: str | None = None

    def list(self, params: PageQuery) -> Row:
        if self.view is not None:
            query = sql.SQL("SELECT * FROM {}").format(sql.Identifier("public", self.view))
        else:
            query = report_statement(self.heading)
        source = sql.SQL("SELECT * FROM ({}) AS report").format(query)
        source, values = filtered_query(source, params, self.filters)
        return page_rows(source, values, params, self.order)


ranking = Report(
    (("category", "ASC"), ("category_rank", "ASC"), ("car_id", "ASC")),
    {"category": "category = %s"},
    heading="Рейтинг машин внутри каждой категории",
)
rental_gaps = Report(
    (("registration_number", "ASC"), ("start_date", "ASC"), ("rental_id", "ASC")),
    {"registration_number": "registration_number = %s", "rental_id": "rental_id = %s"},
    heading="Паузы между арендами одной машины",
)
payment_shares = Report(
    (("client_id", "ASC"), ("payment_share_percent", "DESC"), ("payment_id", "ASC")),
    {"client_id": "client_id = %s", "rental_id": "rental_id = %s"},
    view="clientpaymentshare",
)
high_paying_clients = Report(
    (("total_paid", "DESC"), ("client_id", "ASC")),
    {"full_name": "strpos(lower(full_name), lower(%s)) > 0"},
    heading="Клиенты, которые заплатили больше 50 000 ₽",
)
above_average_car_rates = Report(
    (("category", "ASC"), ("daily_price", "DESC"), ("car_id", "ASC")),
    {"category": "category = %s"},
    heading="Машины с тарифом выше среднего по категории",
)
completed_clients = Report(
    (("client_id", "ASC"),),
    {"full_name": "strpos(lower(full_name), lower(%s)) > 0"},
    heading="Клиенты с завершёнными арендами",
)
unpaid_rentals = Report(
    (("rental_id", "ASC"),),
    {"status": "status = %s"},
    heading="Аренды без оплаты",
)
monthly_stats = Report(
    (("month", "ASC"),),
    {"month_from": "month >= %s", "month_to": "month <= %s"},
    heading="Помесячная сводка по арендам",
)
monthly_snapshot = Report(monthly_stats.order, monthly_stats.filters, view="monthlyrentalstats")
