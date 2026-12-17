
import os
import uuid

import psycopg


def test_client_crud(client):
    suffix = uuid.uuid4().hex[:10]

    body = {
        "full_name": f"Тестовый клиент {suffix}",
        "phone": "+79990000001",
        "email": f"test-{suffix}@example.com",
        "driver_license": f"TST-{suffix}",
    }

    client_id = None
    deleted = False

    try:
        # Создание
        response = client.post("/api/clients", json=body)
        assert response.status_code == 201

        created = response.json()
        client_id = created["client_id"]

        assert created["full_name"] == body["full_name"]
        assert created["email"] == body["email"]

        # Проверка записи непосредственно в PostgreSQL
        with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
            row = conn.execute(
                "SELECT full_name, email FROM clients WHERE client_id = %s",
                (client_id,),
            ).fetchone()

        assert row == (body["full_name"], body["email"])

        # Получение по ID
        response = client.get(f"/api/clients/{client_id}")
        assert response.status_code == 200
        assert response.json()["client_id"] == client_id

        # Поиск в списке
        response = client.get(
            "/api/clients",
            params={"full_name": body["full_name"], "page": 1, "page_size": 10},
        )
        assert response.status_code == 200
        assert response.json()["total"] == 1

        # Изменение
        response = client.patch(
            f"/api/clients/{client_id}",
            json={"full_name": "Изменённый тестовый клиент"},
        )
        assert response.status_code == 200
        assert response.json()["full_name"] == "Изменённый тестовый клиент"

        # Удаление
        response = client.delete(f"/api/clients/{client_id}")
        assert response.status_code == 204
        deleted = True

        # Проверка отсутствия записи
        response = client.get(f"/api/clients/{client_id}")
        assert response.status_code == 404

    finally:
        if client_id is not None and not deleted:
            client.delete(f"/api/clients/{client_id}")


def test_duplicate_client_email(client):
    suffix = uuid.uuid4().hex[:10]
    email = f"duplicate-{suffix}@example.com"

    body = {
        "full_name": "Первый клиент",
        "email": email,
        "driver_license": f"LIC1-{suffix}",
    }

    client_id = None

    try:
        response = client.post("/api/clients", json=body)
        assert response.status_code == 201
        client_id = response.json()["client_id"]

        second_body = {
            "full_name": "Второй клиент",
            "email": email,
            "driver_license": f"LIC2-{suffix}",
        }

        response = client.post("/api/clients", json=second_body)
        assert response.status_code == 409

    finally:
        if client_id is not None:
            client.delete(f"/api/clients/{client_id}")


def test_invalid_client_email(client):
    response = client.post(
        "/api/clients",
        json={
            "full_name": "Некорректный клиент",
            "email": "wrong-email",
            "driver_license": "TEST-INVALID",
        },
    )

    assert response.status_code == 422
