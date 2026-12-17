from fastapi import FastAPI

from .errors import ErrorResponse, UnprocessableResponse, register_error_handlers
from .routers import reports
from .routers import catalog
from .routers import rentals

app = FastAPI(
    title="Аренда автомобилей",
    description="Управление справочниками, арендами, возвратами и платежами. Аналитические отчёты по данным PostgreSQL.",
    version="1.0.0",
    responses={
        422: {"model": UnprocessableResponse, "description": "Некорректные входные данные."},
        500: {"model": ErrorResponse, "description": "Ошибка приложения или подключения к PostgreSQL."},
    },
)
register_error_handlers(app)
app.include_router(catalog.router, prefix="/api")
app.include_router(rentals.router, prefix="/api")
app.include_router(reports.router, prefix="/api")
