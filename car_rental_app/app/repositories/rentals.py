from datetime import datetime

from psycopg.errors import UndefinedFunction

from ..database import DatabaseConnection, connection
from ..errors import ActivationUnavailable, OperationConflict
from .common import Row, Table, require_row

rentals = Table(
    "rentals", "rental_id", "Аренда не найдена.",
    {"client_id": "entity.client_id = %s", "status": "entity.status = %s"},
)
rental_cars = Table(
    "rental_cars", "rental_car_id", "Позиция аренды не найдена.",
    {
        "rental_id": "entity.rental_id = %s",
        "car_id": "entity.car_id = %s",
        "start_date_from": "entity.start_date >= %s",
        "start_date_to": "entity.start_date <= %s",
    },
)
rental_returns = Table(
    "rental_returns", "rental_car_id", "Возврат не найден.",
    {
        "rental_id": "assignment.rental_id = %s",
        "car_id": "assignment.car_id = %s",
        "has_damage": "entity.has_damage = %s",
        "actual_return_date_from": "entity.actual_return_date >= %s",
        "actual_return_date_to": "entity.actual_return_date <= %s",
    },
    joins=" JOIN public.rental_cars AS assignment ON assignment.rental_car_id = entity.rental_car_id",
)


def create_rental(
    conn: DatabaseConnection, client_id: int, car_ids: list[int], start_date: datetime, end_date: datetime
) -> int:
    row = conn.execute(
        "SELECT public.create_rental(%s::integer, %s::integer[], %s, %s) AS rental_id",
        (client_id, car_ids, start_date, end_date),
    ).fetchone()
    return row["rental_id"]


def activate_rental(conn: DatabaseConnection, rental_id: int) -> None:
    try:
        conn.execute("SELECT activate_rental(%s)", (rental_id,))
    except UndefinedFunction as exc:
        if exc.diag.context:
            raise
        raise ActivationUnavailable() from exc


def get_rental_status(conn: DatabaseConnection, rental_id: int) -> Row:
    row = conn.execute(
        "SELECT rental_id, status FROM public.rentals WHERE rental_id = %s", (rental_id,)
    ).fetchone()
    return require_row(row, rentals.not_found)


def register_return(
    conn: DatabaseConnection, rental_car_id: int, actual_return_date: datetime, has_damage: bool
) -> int:
    row = conn.execute(
        "SELECT public.register_return(%s::integer, %s, %s) AS car_id",
        (rental_car_id, actual_return_date, has_damage),
    ).fetchone()
    return row["car_id"]

def delete_rental(rental_id: int) -> None:
    with connection() as conn:
        row = conn.execute(
            """
            SELECT status
            FROM public.rentals
            WHERE rental_id = %s
            FOR UPDATE
            """,
            (rental_id,),
        ).fetchone()

        row = require_row(row, rentals.not_found)

        if row["status"] == "active":
            raise OperationConflict("Нельзя удалить активную аренду.")

        conn.execute(
            "DELETE FROM public.rentals WHERE rental_id = %s",
            (rental_id,),
        )

def rental_detail(rental_id: int) -> Row:
    with connection(read_only=True) as conn:
        rows = conn.execute(
            """
            SELECT info.*, rr.actual_return_date, rr.has_damage,
                   p.payment_id, p.amount, p.payment_date, p.payment_method
            FROM public.rentalinfo AS info
            LEFT JOIN public.rental_returns AS rr ON rr.rental_car_id = info.rental_car_id
            LEFT JOIN public.payments AS p ON p.rental_id = info.rental_id
            WHERE info.rental_id = %s
            ORDER BY info.rental_car_id
            """,
            (rental_id,),
        ).fetchall()
    header = require_row(next(iter(rows), None), rentals.not_found)
    cars = [
        {**row, "return_info": row if row["actual_return_date"] is not None else None}
        for row in rows
        if row["rental_car_id"] is not None
    ]
    return {
        "rental_id": header["rental_id"],
        "client_id": header["client_id"],
        "status": header["rental_status"],
        "full_name": header["full_name"],
        "payment": header if header["payment_id"] is not None else None,
        "cars": cars,
    }
