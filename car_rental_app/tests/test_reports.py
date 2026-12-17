
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal

import os
import psycopg
import pytest


@pytest.fixture
def report_data():
    suffix = uuid.uuid4().hex[:8]

    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        brand_id = conn.execute(
            "SELECT brand_id FROM brands WHERE name = 'Toyota'"
        ).fetchone()[0]

        client_id = conn.execute(
            """
            INSERT INTO clients (full_name, email, driver_license)
            VALUES (%s, %s, %s)
            RETURNING client_id
            """,
            (f"Report client {suffix}", f"report-{suffix}@example.com", f"RP-{suffix}"),
        ).fetchone()[0]

        category = f"ReportCat{suffix}"

        model_id = conn.execute(
            """
            INSERT INTO car_models (brand_id, name, category)
            VALUES (%s, %s, %s)
            RETURNING model_id
            """,
            (brand_id, f"ReportModel{suffix}", category),
        ).fetchone()[0]

        car_ids = []
        registrations = [f"R{suffix}A", f"R{suffix}B"]

        for registration, price in zip(registrations, (1000, 3000)):
            car_id = conn.execute(
                """
                INSERT INTO cars
                    (model_id, registration_number, year, daily_price, status)
                VALUES (%s, %s, 2024, %s, 'returned')
                RETURNING car_id
                """,
                (model_id, registration, price),
            ).fetchone()[0]

            car_ids.append(car_id)

        dates = [
            (datetime(2099, 7, 1, 10, tzinfo=timezone.utc),
             datetime(2099, 7, 2, 10, tzinfo=timezone.utc)),
            (datetime(2099, 7, 5, 10, tzinfo=timezone.utc),
             datetime(2099, 7, 6, 10, tzinfo=timezone.utc)),
            (datetime(2099, 7, 10, 10, tzinfo=timezone.utc),
             datetime(2099, 7, 11, 10, tzinfo=timezone.utc)),
        ]

        rental_ids = []

        for status, car_id, (start, end) in zip(
            ("completed", "completed", "cancelled"),
            (car_ids[0], car_ids[0], car_ids[1]),
            dates,
        ):
            rental_id = conn.execute(
                """
                INSERT INTO rentals (client_id, status)
                VALUES (%s, %s)
                RETURNING rental_id
                """,
                (client_id, status),
            ).fetchone()[0]

            conn.execute(
                """
                INSERT INTO rental_cars (rental_id, car_id, start_date, end_date)
                VALUES (%s, %s, %s, %s)
                """,
                (rental_id, car_id, start, end),
            )

            rental_ids.append(rental_id)

        for rental_id, amount in zip(rental_ids[:2], (60000, 40000)):
            conn.execute(
                """
                INSERT INTO payments (rental_id, amount, payment_date, payment_method)
                VALUES (%s, %s, %s, 'card')
                """,
                (rental_id, amount, date(2099, 7, 1)),
            )

    yield {
        "client_id": client_id,
        "client_name": f"Report client {suffix}",
        "model_id": model_id,
        "category": category,
        "car_ids": car_ids,
        "registrations": registrations,
        "rental_ids": rental_ids,
    }

    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        conn.execute("DELETE FROM rentals WHERE client_id = %s", (client_id,))
        conn.execute("DELETE FROM cars WHERE car_id = ANY(%s)", (car_ids,))
        conn.execute("DELETE FROM car_models WHERE model_id = %s", (model_id,))
        conn.execute("DELETE FROM clients WHERE client_id = %s", (client_id,))


def test_ranking_and_rental_gaps(client, report_data):
    response = client.get(
        "/api/reports/car-category-ranking",
        params={"category": report_data["category"]},
    )

    assert response.status_code == 200
    items = response.json()["items"]

    assert len(items) == 2

    ranking = {item["car_id"]: item for item in items}

    first_car, second_car = report_data["car_ids"]

    assert ranking[first_car]["rental_count"] == 2
    assert ranking[first_car]["category_rank"] == 1
    assert ranking[second_car]["rental_count"] == 0
    assert ranking[second_car]["category_rank"] == 2

    response = client.get(
        "/api/reports/rental-gaps",
        params={"registration_number": report_data["registrations"][0]},
    )

    assert response.status_code == 200
    items = response.json()["items"]

    assert len(items) == 1
    assert items[0]["rental_id"] == report_data["rental_ids"][1]
    assert items[0]["previous_end_date"] is not None
    assert items[0]["gap_between_rentals"] == "P3D"


def test_payment_reports(client, report_data):
    response = client.get(
        "/api/reports/client-payment-shares",
        params={"client_id": report_data["client_id"]},
    )

    assert response.status_code == 200
    items = response.json()["items"]

    assert len(items) == 2

    shares = sorted(
        Decimal(str(item["payment_share_percent"]))
        for item in items
    )

    assert shares == [Decimal("40.00"), Decimal("60.00")]

    response = client.get(
        "/api/reports/high-paying-clients",
        params={"full_name": report_data["client_name"]},
    )

    assert response.status_code == 200
    items = response.json()["items"]

    assert len(items) == 1
    assert items[0]["payment_count"] == 2
    assert Decimal(str(items[0]["total_paid"])) == Decimal("100000.00")


def test_car_and_client_reports(client, report_data):
    response = client.get(
        "/api/reports/above-average-car-rates",
        params={"category": report_data["category"]},
    )

    assert response.status_code == 200
    items = response.json()["items"]

    assert len(items) == 1
    assert items[0]["car_id"] == report_data["car_ids"][1]
    assert Decimal(str(items[0]["daily_price"])) == Decimal("3000.00")
    assert Decimal(str(items[0]["average_daily_price"])) == Decimal("2000.00")

    response = client.get(
        "/api/reports/clients-with-completed-rentals",
        params={"full_name": report_data["client_name"]},
    )

    assert response.status_code == 200
    items = response.json()["items"]

    assert len(items) == 1
    assert items[0]["client_id"] == report_data["client_id"]

    response = client.get(
        "/api/reports/unpaid-rentals",
        params={"status": "cancelled"},
    )

    assert response.status_code == 200

    items = response.json()["items"]
    assert any(
        item["rental_id"] == report_data["rental_ids"][2]
        for item in items
    )


def test_monthly_reports(client, report_data):
    params = {
        "month_from": "2099-07-01",
        "month_to": "2099-07-31",
    }

    # Обычный отчёт рассчитывается по актуальным данным.
    response = client.get("/api/reports/monthly-rental-stats", params=params)

    assert response.status_code == 200
    items = response.json()["items"]

    assert len(items) == 1

    item = items[0]

    assert item["rental_count"] == 3
    assert item["completed_count"] == 2
    assert item["cancelled_count"] == 1
    assert item["total_car_assignments"] == 3
    assert Decimal(str(item["total_payments"])) == Decimal("100000.00")

    # Материализованное представление хранит снимок на момент обновления.
    response = client.get(
        "/api/reports/monthly-rental-stats-snapshot",
        params=params,
    )

    assert response.status_code == 200
    assert response.json()["total"] == 0
