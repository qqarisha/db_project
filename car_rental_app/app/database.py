from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

import psycopg
from psycopg import IsolationLevel
from psycopg.rows import dict_row

from .config import database_url

DatabaseConnection = psycopg.Connection[dict[str, Any]]


@contextmanager
def connection(*, read_only: bool = False) -> Iterator[DatabaseConnection]:
    with psycopg.connect(database_url(), row_factory=dict_row, connect_timeout=5) as conn:
        if read_only:
            conn.read_only = True
            conn.isolation_level = IsolationLevel.REPEATABLE_READ
        yield conn
