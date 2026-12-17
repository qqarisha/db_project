from collections.abc import Sequence
from typing import Any

from psycopg import sql

from ..database import connection
from ..errors import RecordNotFound
from ..schemas.common import PageQuery

Row = dict[str, Any]


def require_row(row: Row | None, detail: str) -> Row:
    if row is None:
        raise RecordNotFound(detail)
    return row


def filtered_query(
    source: sql.Composable,
    params: PageQuery,
    allowed_filters: dict[str, str],
) -> tuple[sql.Composable, tuple[Any, ...]]:
    conditions = []
    values = []
    for field, condition in allowed_filters.items():
        value = getattr(params, field)
        if value is not None:
            conditions.append(sql.SQL(condition))
            values.append(value)
    if conditions:
        source = source + sql.SQL(" WHERE ") + sql.SQL(" AND ").join(conditions)
    return source, tuple(values)


def page_rows(
    source: sql.Composable,
    values: tuple[Any, ...],
    params: PageQuery,
    default_order: Sequence[tuple[str, str]],
) -> Row:
    first_column, first_order = default_order[0]
    sort_column = params.sort_by or first_column
    ordering = {sort_column: params.order or (first_order if params.sort_by is None else "ASC")}
    for column, direction in default_order:
        ordering.setdefault(column, direction)
    order_by = sql.SQL(", ").join(
        sql.Identifier(column) + (sql.SQL(" DESC") if direction == "DESC" else sql.SQL(" ASC"))
        for column, direction in ordering.items()
    )
    count_sql = sql.SQL("SELECT COUNT(*) AS total FROM ({}) AS rows").format(source)
    page_sql = sql.SQL("SELECT * FROM ({}) AS rows ORDER BY {} LIMIT %s OFFSET %s").format(source, order_by)
    offset = (params.page - 1) * params.page_size

    with connection(read_only=True) as conn:
        total = conn.execute(count_sql, values).fetchone()["total"]
        rows = conn.execute(page_sql, (*values, params.page_size, offset)).fetchall()
    return {"items": rows, "total": total, "page": params.page, "page_size": params.page_size}


class Table:
    def __init__(
        self,
        name: str,
        key: str,
        not_found: str,
        filters: dict[str, str],
        *,
        joins: str = "",
    ) -> None:
        self.name = sql.Identifier("public", name)
        self.key = sql.Identifier(key)
        self.order = ((key, "ASC"),)
        self.not_found = not_found
        self.filters = filters
        self.source = sql.SQL("SELECT entity.* FROM {} AS entity").format(self.name) + sql.SQL(joins)

    def list(self, params: PageQuery) -> Row:
        source, values = filtered_query(self.source, params, self.filters)
        return page_rows(source, values, params, self.order)

    def get(self, record_id: int) -> Row:
        query = sql.SQL("SELECT * FROM {} WHERE {} = %s").format(self.name, self.key)
        with connection(read_only=True) as conn:
            return require_row(conn.execute(query, (record_id,)).fetchone(), self.not_found)

    def create(self, data: Row) -> Row:
        query = sql.SQL("INSERT INTO {} ({}) VALUES ({}) RETURNING *").format(
            self.name,
            sql.SQL(", ").join(map(sql.Identifier, data)),
            sql.SQL(", ").join(sql.Placeholder() for _ in data),
        )
        with connection() as conn:
            return conn.execute(query, tuple(data.values())).fetchone()

    def update(self, record_id: int, changes: Row) -> Row:
        assignments = sql.SQL(", ").join(sql.SQL("{} = %s").format(sql.Identifier(field)) for field in changes)
        query = sql.SQL("UPDATE {} SET {} WHERE {} = %s RETURNING *").format(self.name, assignments, self.key)
        with connection() as conn:
            row = conn.execute(query, (*changes.values(), record_id)).fetchone()
            return require_row(row, self.not_found)

    def delete(self, record_id: int) -> None:
        query = sql.SQL("DELETE FROM {} WHERE {} = %s RETURNING {}").format(self.name, self.key, self.key)
        with connection() as conn:
            require_row(conn.execute(query, (record_id,)).fetchone(), self.not_found)
