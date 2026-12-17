import logging

import psycopg
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from psycopg import errors
from pydantic import BaseModel

from .config import DatabaseConfigurationError

logger = logging.getLogger(__name__)


class ErrorResponse(BaseModel):
    detail: str


class ValidationIssue(BaseModel):
    loc: list[str | int]
    msg: str
    type: str


class UnprocessableResponse(BaseModel):
    detail: str | list[ValidationIssue]


NOT_FOUND = {404: {"model": ErrorResponse, "description": "Запись не найдена."}}
CONFLICT = {409: {"model": ErrorResponse, "description": "Конфликт с текущими данными или ограничениями PostgreSQL."}}


class RecordNotFound(Exception):
    pass


class ActivationUnavailable(Exception):
    pass


class OperationConflict(Exception):
    pass


class OperationInputError(Exception):
    pass


DATABASE_ERRORS = (
    (errors.UniqueViolation, 409, "Запись с таким уникальным значением уже существует."),
    (errors.ForeignKeyViolation, 409, "Нарушена связь между записями. Проверьте связанные данные."),
    (errors.RestrictViolation, 409, "Запись нельзя удалить, пока на неё ссылаются другие записи."),
    (errors.CheckViolation, 409, "Значение нарушает ограничение базы данных."),
    (errors.NotNullViolation, 422, "Для обязательного поля требуется значение."),
    (errors.ExclusionViolation, 409, "Запись конфликтует с существующими данными, например по периоду аренды."),
    (errors.InvalidTextRepresentation, 422, "Некорректный формат значения."),
    (errors.InvalidParameterValue, 422, "База данных отклонила значение параметра операции."),
    (errors.StringDataRightTruncation, 422, "Текст слишком длинный для поля."),
    (errors.NumericValueOutOfRange, 422, "Число выходит за допустимые пределы поля."),
    (errors.DatetimeFieldOverflow, 422, "Дата выходит за допустимые пределы поля."),
    (errors.NoDataFound, 404, "Запись не найдена."),
    (errors.UndefinedFunction, 500, "В базе данных отсутствует функция, необходимая для операции."),
    (psycopg.OperationalError, 500, "Не удалось выполнить операцию с базой данных."),
)


def error_response(status_code: int, detail: str) -> JSONResponse:
    return JSONResponse(status_code=status_code, content={"detail": detail})


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(RecordNotFound)
    def handle_not_found(request: Request, exc: RecordNotFound) -> JSONResponse:
        return error_response(404, str(exc))

    @app.exception_handler(ActivationUnavailable)
    def handle_missing_activation(request: Request, exc: ActivationUnavailable) -> JSONResponse:
        return error_response(
            501, "Активация пока недоступна. В базе данных отсутствует функция activate_rental(integer)."
        )

    @app.exception_handler(OperationConflict)
    def handle_operation_conflict(request: Request, exc: OperationConflict) -> JSONResponse:
        return error_response(409, str(exc))

    @app.exception_handler(OperationInputError)
    def handle_operation_input_error(request: Request, exc: OperationInputError) -> JSONResponse:
        return error_response(422, str(exc))

    @app.exception_handler(DatabaseConfigurationError)
    def handle_missing_configuration(request: Request, exc: DatabaseConfigurationError) -> JSONResponse:
        logger.error("Database configuration is missing")
        return error_response(500, "Подключение к базе данных не настроено.")

    @app.exception_handler(psycopg.Error)
    def handle_database_error(request: Request, exc: psycopg.Error) -> JSONResponse:
        for error_type, status_code, detail in DATABASE_ERRORS:
            if isinstance(exc, error_type):
                if status_code == 500:
                    logger.error("PostgreSQL operation failed (%s, SQLSTATE %s)", type(exc).__name__, exc.sqlstate)
                return error_response(status_code, detail)

        logger.error("Unexpected PostgreSQL error (%s, SQLSTATE %s)", type(exc).__name__, exc.sqlstate)
        return error_response(500, "Внутренняя ошибка при работе с базой данных.")

    @app.exception_handler(Exception)
    def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        return error_response(500, "Внутренняя ошибка приложения.")
