# REST API аренды автомобилей

Приложение для работы с существующей PostgreSQL `car_rental`. API позволяет вести клиентов, автопарк и платежи, оформлять и активировать аренды, регистрировать возвраты и получать аналитические отчёты. Стек проекта — Python 3.12, FastAPI, Pydantic 2, синхронный psycopg 3 и Uvicorn.

## Структура

| Файл | Назначение |
|---|---|
| `app/main.py` | FastAPI, подключение маршрутов и OpenAPI |
| `app/config.py` | Чтение `DATABASE_URL` из окружения и `.env` |
| `app/database.py` | Соединения и транзакции PostgreSQL |
| `app/errors.py` | Преобразование ошибок в HTTP-ответы |
| `app/routers/catalog.py` | CRUD клиентов, марок, моделей, автомобилей и платежей |
| `app/routers/rentals.py` | Аренды, позиции и возвраты |
| `app/routers/reports.py` | Маршруты отчётов |
| `app/schemas/common.py` | Общие типы, параметры списков и правила проверки данных |
| `app/schemas/catalog.py` | Схемы CRUD, фильтров и ответов |
| `app/schemas/rentals.py` | Схемы бизнес-операций и связанных сущностей |
| `app/schemas/reports.py` | Схемы результатов и фильтров отчётов |
| `app/repositories/common.py` | CRUD SQL, параметризованные фильтры, сортировка и пагинация |
| `app/repositories/catalog.py` | Описание таблиц и фильтров CRUD |
| `app/repositories/rentals.py` | SQL-вызовы функций и чтение аренд, позиций и возвратов |
| `app/repositories/reports.py` | Выполнение исходных аналитических SELECT и чтение представлений |
| `app/services/rentals.py` | Транзакции оформления, активации и возврата |
| `sql/setup_role.sql` | Создание роли приложения и выдача привилегий |
| `requirements.txt` | Зависимости Python |
| `.env.example` | Шаблон подключения |
| `.gitignore` | Исключения для локальной конфигурации, окружения и кэша |
| `README.md` | Настройка, запуск и описание API |

Держите `car_rental_app/` и `db_project/` рядом, как в репозитории. Маршруты отчётов читают SELECT из исходного [analytical_queries.sql](../db_project/analytical_queries.sql).

## Установка и запуск

1. В PowerShell из корня репозитория установите зависимости в окружение Python 3.12.

   ```powershell
   Set-Location car_rental_app
   py -3.12 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

2. Убедитесь, что в `car_rental` уже существуют таблицы, представления и материализованное представление, функции `create_rental` и `register_return`, триггеры и `audit_log`. Если база развёрнута только из `schema_dump.sql`, для установки серверной логики используйте первые два определения функций из [functions.sql](../db_project/functions.sql) и определения из [triggers.sql](../db_project/triggers.sql). В `functions.sql` после комментария `--проверка ошибок` идут демонстрационные операции, включая `COMMIT`.

3. Администратор базы однократно создаёт роль `car_rental_app` и задаёт ей пароль через psql.

   ```powershell
   psql -h localhost -p 5432 -U postgres -d car_rental -v ON_ERROR_STOP=1 -f sql/setup_role.sql
   psql -h localhost -p 5432 -U postgres -d car_rental -c '\password car_rental_app'
   ```

   Если `psql` отсутствует в PATH, укажите полный путь к `psql.exe`. Скрипт выдаёт права на отдельные таблицы, представления, последовательности, функции и столбцы. Право `UPDATE` на `rental_cars.rental_car_id` требуется для блокировки строки в `register_return`. Роль также получает права, выданные в базе группе `PUBLIC`. [Документация PostgreSQL о правах для SELECT FOR UPDATE](https://www.postgresql.org/docs/18/sql-select.html)

4. Создайте локальный `.env` и укажите пароль роли `car_rental_app`.

   ```powershell
   Copy-Item .env.example .env
   ```

   ```dotenv
   DATABASE_URL=postgresql://car_rental_app:YOUR_PASSWORD@localhost:5432/car_rental
   ```

   Если пароль содержит специальные символы URI, закодируйте их в URL. Переменная окружения `DATABASE_URL` имеет приоритет над `.env`.

5. Запустите FastAPI из `car_rental_app/`.

   ```powershell
   .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
   ```

   [Swagger UI](http://127.0.0.1:8000/docs) и [OpenAPI JSON](http://127.0.0.1:8000/openapi.json) доступны после запуска.

## Маршруты API

| Коллекция | Маршруты |
|---|---|
| Клиенты | `GET`, `POST /api/clients` и `GET`, `PATCH`, `DELETE /api/clients/{client_id}` |
| Марки | `GET`, `POST /api/brands` и `GET`, `PATCH`, `DELETE /api/brands/{brand_id}` |
| Модели | `GET`, `POST /api/car-models` и `GET`, `PATCH`, `DELETE /api/car-models/{model_id}` |
| Автомобили | `GET`, `POST /api/cars` и `GET`, `PATCH`, `DELETE /api/cars/{car_id}` |
| Платежи | `GET`, `POST /api/payments` и `GET`, `PATCH`, `DELETE /api/payments/{payment_id}` |
| Аренды | `GET`, `POST /api/rentals`, `GET`, `DELETE /api/rentals/{rental_id}`, `POST /api/rentals/{rental_id}/activate` |
| Позиции аренды | `GET /api/rental-cars`, `GET /api/rental-cars/{rental_car_id}`, `POST /api/rental-cars/{rental_car_id}/return` |
| Возвраты | `GET /api/rental-returns`, `GET /api/rental-returns/{rental_car_id}` |

При создании автомобиль получает `returned`. Статусы автомобиля и аренды обновляются бизнес-операциями PostgreSQL. `GET /api/rentals/{rental_id}` читает `rentalinfo` и возвращает клиента, позиции, возвраты и платёж. Удаление аренды каскадно удаляет её позиции, возвраты и платёж по ограничениям PostgreSQL. Связанные клиенты, марки, модели и автомобили защищены ограничениями `ON DELETE RESTRICT`.

Каждая коллекция принимает `page` (по умолчанию 1), `page_size` (по умолчанию 20, максимум 100), `sort_by` и `order` (`ASC` или `DESC`). Swagger показывает допустимые поля сортировки и фильтры. Ответ списка содержит `items`, `total`, `page` и `page_size`. Денежные значения в ответах представлены десятичными строками. Для `TIMESTAMPTZ` передавайте ISO 8601 с часовым поясом, для даты платежа — `ГГГГ-ММ-ДД`.

### Аналитика

| GET-маршрут | Результат |
|---|---|
| `/api/reports/car-category-ranking` | Рейтинг автомобилей в каждой категории |
| `/api/reports/rental-gaps` | Интервалы между арендами автомобиля |
| `/api/reports/client-payment-shares` | Доля каждого платежа в сумме оплат клиента из `clientpaymentshare` |
| `/api/reports/high-paying-clients` | Клиенты, заплатившие больше 50 000 ₽ |
| `/api/reports/above-average-car-rates` | Автомобили с тарифом выше среднего по категории |
| `/api/reports/clients-with-completed-rentals` | Клиенты с завершёнными арендами |
| `/api/reports/unpaid-rentals` | Аренды без оплаты |
| `/api/reports/monthly-rental-stats` | Помесячная сводка по текущим данным |
| `/api/reports/monthly-rental-stats-snapshot` | Помесячная сводка из `monthlyrentalstats` |

Сохранённая сводка отражает результат последнего `REFRESH MATERIALIZED VIEW public.monthlyrentalstats`. Обновление выполняет администратор базы. После восстановления схемы с `WITH NO DATA` представление нужно заполнить перед первым чтением.

## Примеры запросов

В Swagger подставьте идентификаторы существующих записей и доступные даты.

**Оформление аренды** — `POST /api/rentals` вызывает `create_rental`, фиксирует транзакцию и возвращает `201` с идентификатором аренды.

```json
{
  "client_id": 1,
  "car_ids": [12, 35],
  "start_date": "2030-07-04T10:00:00+03:00",
  "end_date": "2030-07-06T10:00:00+03:00"
}
```

**Активация аренды** — `POST /api/rentals/{rental_id}/activate` принимает идентификатор в пути. API вызывает `activate_rental` и возвращает `rental_id` и актуальный `status` после успешной фиксации транзакции. До установки функции маршрут возвращает `501`, а приложение и Swagger доступны. Когда команда установит функцию, администратор может явно выдать роли право вызова.

```sql
GRANT EXECUTE ON FUNCTION public.activate_rental(integer) TO car_rental_app;
```

**Возврат автомобиля** — `POST /api/rental-cars/{rental_car_id}/return` вызывает `register_return` и возвращает `201` с `rental_car_id` и `car_id`. Позиции можно получить из подробностей аренды. После последнего возврата триггер завершает аренду.

```json
{
  "actual_return_date": "2030-07-06T09:30:00+03:00",
  "has_damage": false
}
```

Другие примеры

- `GET /api/clients?full_name=Иванов&sort_by=full_name&order=ASC`
- `GET /api/cars?category=SUV&brand_id=1&status=returned&price_to=5000&sort_by=daily_price&order=ASC&page=1&page_size=10`
- `GET /api/payments?rental_id=1&payment_date_from=2030-07-01&payment_method=card`
- `GET /api/reports/unpaid-rentals?status=planned`

Для CRUD успешное создание возвращает `201`, удаление — `204`. Код `404` означает отсутствие запрошенной записи, `409` — конфликт с данными, `422` — ошибку входных значений, `500` — ошибку приложения или подключения, `501` — отсутствие функции активации.
