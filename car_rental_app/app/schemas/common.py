import re
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Any, Generic, Literal, TypeVar

from pydantic import AwareDatetime, BaseModel, BeforeValidator, ConfigDict, Field, model_validator

MAX_INTEGER = 2_147_483_647
Id = Annotated[int, Field(gt=0, le=MAX_INTEGER)]
BodyId = Annotated[Id, Field(strict=True)]
Year = Annotated[int, Field(ge=2000, le=MAX_INTEGER)]
Money = Annotated[Decimal, Field(gt=0, max_digits=10, decimal_places=2)]
ShortName = Annotated[str, Field(min_length=1, max_length=50)]
CarStatus = Literal["returned", "not_returned"]
RentalStatus = Literal["planned", "active", "cancelled", "completed"]


def date_text(value: Any) -> Any:
    if type(value) is date or (isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value)):
        return value
    raise ValueError("Укажите дату в формате ГГГГ-ММ-ДД.")


def datetime_text(value: Any) -> Any:
    if isinstance(value, datetime) or (isinstance(value, str) and re.match(r"[0-9]{4}-[0-9]{2}-[0-9]{2}[Tt ]", value)):
        return value
    raise ValueError("Укажите дату и время в формате ISO 8601 с часовым поясом.")


CalendarDate = Annotated[date, BeforeValidator(date_text)]
ZonedDateTime = Annotated[AwareDatetime, BeforeValidator(datetime_text)]

Item = TypeVar("Item")
SortField = TypeVar("SortField", bound=str)


class Page(BaseModel, Generic[Item]):
    items: list[Item]
    total: int
    page: int
    page_size: int


class PageQuery(BaseModel, Generic[SortField]):
    model_config = ConfigDict(extra="forbid")

    page: int = Field(default=1, ge=1, le=MAX_INTEGER, description="Номер страницы")
    page_size: int = Field(default=20, ge=1, le=100, description="Размер страницы")
    sort_by: SortField | None = Field(default=None, description="Поле сортировки")
    order: Literal["ASC", "DESC"] | None = Field(default=None, description="Направление сортировки")

    @model_validator(mode="after")
    def check_ranges(self):
        for field in type(self).model_fields:
            if field.endswith("_from"):
                lower = getattr(self, field)
                upper = getattr(self, field.removesuffix("_from") + "_to")
                if lower is not None and upper is not None and lower > upper:
                    raise ValueError(f"{field} должно быть меньше или равно верхней границе.")
        return self


class InputBody(BaseModel):
    model_config = ConfigDict(extra="forbid")


def omitted() -> Any:
    # PATCH accepts an omitted field, and its annotation still validates any supplied value.
    return None


class PatchBody(InputBody):
    @model_validator(mode="after")
    def require_changes(self):
        if not self.model_fields_set:
            raise ValueError("Укажите хотя бы одно поле для изменения.")
        return self
