import os
import uuid
from datetime import datetime, timedelta, timezone
import psycopg
import pytest


@pytest.fixture
def rental_data():
    suffix = uuid.uuid4().hex[:8]

    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        model_id = conn.execute(
            """
            SELECT model_id FROM car_models
            WHERE name = 'Camry'
              AND brand_id = (SELECT brand_id FROM brands WHERE name = 'Toyota')
            """
        ).fetchone()[0]

        client_id = conn.execute(
            """
            INSERT INTO clients (full_name, email, driver_license)
            VALUES (%s, %s, %s)
            RETURNING client_id
            """,
            (f"Тестовый клиент {suffix}", f"{suffix}@test.com", f"TST-{suffix}"),
        ).fetchone()[0]

        car_ids = []

        for i in range(2):
            car_id = conn.execute(
                """
                INSERT INTO cars
                    (model_id, registration_number, year, daily_price, status)
                VALUES (%s, %s, 2024, 1500.00, 'returned')
                RETURNING car_id
                """,
                (model_id, f"T{suffix[:7]}{i}"),
            ).fetchone()[0]

            car_ids.append(car_id)

    yield {"client_id": client_id, "car_ids": car_ids}

    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        conn.execute("DELETE FROM rentals WHERE client_id = %s", (client_id,))
        conn.execute("DELETE FROM cars WHERE car_id = ANY(%s)", (car_ids,))
        conn.execute("DELETE FROM clients WHERE client_id = %s", (client_id,))


def rental_dates():
    start = datetime.now(timezone.utc) + timedelta(days=10)
    end = start + timedelta(days=3)
    return start.isoformat(), end.isoformat()


def test_rental_lifecycle(client, rental_data):
    start, end = rental_dates()

    body = {
        "client_id": rental_data["client_id"],
        "car_ids": [rental_data["car_ids"][0]],
        "start_date": start,
        "end_date": end,
    }

    # Оформление аренды
    response = client.post("/api/rentals", json=body)
    assert response.status_code == 201

    rental_id = response.json()["rental_id"]

    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        rental_car_id = conn.execute(
            """
            SELECT rental_car_id FROM rental_cars
            WHERE rental_id = %s
            """,
            (rental_id,),
        ).fetchone()[0]

    # Возврат до активации запрещён
    response = client.post(
        f"/api/rental-cars/{rental_car_id}/return",
        json={
            "actual_return_date": (
                datetime.fromisoformat(start) + timedelta(hours=2)
            ).isoformat(),
            "has_damage": False,
        },
    )
    assert response.status_code == 409

    # Активация аренды
    response = client.post(f"/api/rentals/{rental_id}/activate")
    assert response.status_code == 200
    assert response.json()["status"] == "active"

    # Повторная активация запрещена
    response = client.post(f"/api/rentals/{rental_id}/activate")
    assert response.status_code == 409

    # Регистрация возврата
    response = client.post(
        f"/api/rental-cars/{rental_car_id}/return",
        json={
            "actual_return_date": (
                datetime.fromisoformat(start) + timedelta(hours=2)
            ).isoformat(),
            "has_damage": False,
        },
    )

    assert response.status_code == 201
    assert response.json()["car_id"] == rental_data["car_ids"][0]

    # Повторный возврат запрещён
    response = client.post(
        f"/api/rental-cars/{rental_car_id}/return",
        json={
            "actual_return_date": (
                datetime.fromisoformat(start) + timedelta(hours=3)
            ).isoformat(),
            "has_damage": False,
        },
    )
    assert response.status_code == 409

    # Проверяем изменения непосредственно в БД
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        car_status = conn.execute(
            "SELECT status FROM cars WHERE car_id = %s",
            (rental_data["car_ids"][0],),
        ).fetchone()[0]

        return_exists = conn.execute(
            "SELECT EXISTS (SELECT 1 FROM rental_returns WHERE rental_car_id = %s)",
            (rental_car_id,),
        ).fetchone()[0]

    assert car_status == "returned"
    assert return_exists is True


def test_rental_validation(client, rental_data):
    start, end = rental_dates()

    body = {
        "client_id": rental_data["client_id"],
        "car_ids": [rental_data["car_ids"][0]],
        "start_date": start,
        "end_date": start,
    }

    # Некорректный период
    response = client.post("/api/rentals", json=body)
    assert response.status_code == 422

    # Повтор одного автомобиля
    body["car_ids"] = [
        rental_data["car_ids"][0],
        rental_data["car_ids"][0],
    ]
    body["end_date"] = end

    response = client.post("/api/rentals", json=body)
    assert response.status_code == 422


def test_overlapping_rentals_rejected(client, rental_data):
    start, end = rental_dates()

    body = {
        "client_id": rental_data["client_id"],
        "car_ids": [rental_data["car_ids"][0]],
        "start_date": start,
        "end_date": end,
    }

    first = client.post("/api/rentals", json=body)
    assert first.status_code == 201

    second_start = (
        datetime.fromisoformat(start) + timedelta(hours=1)
    ).isoformat()

    body["start_date"] = second_start

    response = client.post("/api/rentals", json=body)
    assert response.status_code == 409

    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        count = conn.execute(
            "SELECT COUNT(*) FROM rentals WHERE client_id = %s",
            (rental_data["client_id"],),
        ).fetchone()[0]

    assert count == 1


def test_activation_rollback(client, rental_data):
    car_ids = rental_data["car_ids"]
    start, end = rental_dates()

    # Второй автомобиль уже не возвращён
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        conn.execute(
            "UPDATE cars SET status = 'not_returned' WHERE car_id = %s",
            (car_ids[1],),
        )

    response = client.post(
        "/api/rentals",
        json={
            "client_id": rental_data["client_id"],
            "car_ids": car_ids,
            "start_date": start,
            "end_date": end,
        },
    )
    assert response.status_code == 201

    rental_id = response.json()["rental_id"]

    # Активация должна завершиться ошибкой
    response = client.post(f"/api/rentals/{rental_id}/activate")
    assert response.status_code == 409

    # Проверяем откат изменений
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        statuses = conn.execute(
            "SELECT status FROM cars WHERE car_id = ANY(%s) ORDER BY car_id",
            (car_ids,),
        ).fetchall()

        rental_status = conn.execute(
            "SELECT status FROM rentals WHERE rental_id = %s",
            (rental_id,),
        ).fetchone()[0]

    assert [row[0] for row in statuses] == ["returned", "not_returned"]
    assert rental_status == "planned"


def test_create_rental_rollback(client, rental_data):
    start, end = rental_dates()

    response = client.post(
        "/api/rentals",
        json={
            "client_id": rental_data["client_id"],
            "car_ids": [rental_data["car_ids"][0], 2147483647],
            "start_date": start,
            "end_date": end,
        },
    )

    assert response.status_code == 409

    # Заголовок аренды тоже должен откатиться
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        count = conn.execute(
            "SELECT COUNT(*) FROM rentals WHERE client_id = %s",
            (rental_data["client_id"],),
        ).fetchone()[0]

    assert count == 0

def test_delete_active_rental_rejected(client, rental_data):
    start, end = rental_dates()

    # Создаём аренду с двумя автомобилями
    response = client.post(
        "/api/rentals",
        json={
            "client_id": rental_data["client_id"],
            "car_ids": rental_data["car_ids"],
            "start_date": start,
            "end_date": end,
        },
    )
    assert response.status_code == 201

    rental_id = response.json()["rental_id"]

    # Активируем аренду
    response = client.post(f"/api/rentals/{rental_id}/activate")
    assert response.status_code == 200
    assert response.json()["status"] == "active"

    # Запоминаем позиции аренды
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        positions_before = conn.execute(
            """
            SELECT rental_car_id, car_id, start_date, end_date
            FROM rental_cars
            WHERE rental_id = %s
            ORDER BY rental_car_id
            """,
            (rental_id,),
        ).fetchall()

    assert len(positions_before) == 2

    # Пытаемся удалить активную аренду
    response = client.delete(f"/api/rentals/{rental_id}")
    assert response.status_code == 409
    assert response.json()["detail"] == "Нельзя удалить активную аренду."

    # Проверяем сохранность данных в БД
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        rental = conn.execute(
            """
            SELECT status FROM rentals
            WHERE rental_id = %s
            """,
            (rental_id,),
        ).fetchone()

        positions_after = conn.execute(
            """
            SELECT rental_car_id, car_id, start_date, end_date
            FROM rental_cars
            WHERE rental_id = %s
            ORDER BY rental_car_id
            """,
            (rental_id,),
        ).fetchall()

    assert rental is not None
    assert rental[0] == "active"
    assert positions_after == positions_before