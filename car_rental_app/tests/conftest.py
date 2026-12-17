
import os
from pathlib import Path
from urllib.parse import urlsplit

import psycopg
import pytest
from dotenv import load_dotenv
from fastapi.testclient import TestClient


root_dir = Path(__file__).resolve().parents[1]
test_env = root_dir / ".env.test"

if not test_env.is_file():
    raise RuntimeError("Файл .env.test не найден.")

load_dotenv(test_env, override=True)

database_url = os.getenv("DATABASE_URL")

if not database_url:
    raise RuntimeError("DATABASE_URL не задан.")

parsed_url = urlsplit(database_url)

if (
    parsed_url.username != "car_rental_test_app"
    or parsed_url.path.lstrip("/") != "car_rental_test"
    or parsed_url.hostname != "127.0.0.1"
):
    raise RuntimeError("Запрещено подключение к этой базе данных.")

with psycopg.connect(database_url) as conn:
    user, database = conn.execute(
        "SELECT current_user, current_database()"
    ).fetchone()

if user != "car_rental_test_app" or database != "car_rental_test":
    raise RuntimeError("Подключение к неправильной базе данных.")

from app.main import app


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as test_client:
        yield test_client
