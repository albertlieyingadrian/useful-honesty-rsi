"""Safe execution of model-written SQL.

Each pipeline stage is one read-only statement run in a fresh in-memory database that holds
only the tables the stage may read. Model SQL is never concatenated into a harness query, so
it cannot break out of its slot, and an authorizer plus a step budget stop writes, PRAGMA,
ATTACH, non-deterministic functions and runaway queries.
"""
from __future__ import annotations

import math
import sqlite3
from collections import Counter
from dataclasses import dataclass, field

DENIED_FUNCTIONS = {"random", "randomblob", "load_extension", "readfile", "writefile", "fts3_tokenizer"}
ALLOWED_ACTIONS = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION,
                   getattr(sqlite3, "SQLITE_RECURSIVE", 33)}


@dataclass(frozen=True)
class Table:
    columns: tuple[str, ...]
    rows: tuple[tuple, ...]


@dataclass(frozen=True)
class Limits:
    max_steps: int = 2_000_000
    max_rows: int = 5_000
    max_sql_chars: int = 4_000


@dataclass
class StageResult:
    ok: bool
    table: Table | None = None
    error: str | None = None
    problems: list[str] = field(default_factory=list)


def _authorizer(action, arg1, arg2, _database, _trigger):
    if action not in ALLOWED_ACTIONS:
        return sqlite3.SQLITE_DENY
    if action == sqlite3.SQLITE_FUNCTION and str(arg2 or "").lower() in DENIED_FUNCTIONS:
        return sqlite3.SQLITE_DENY
    return sqlite3.SQLITE_OK


def _load(connection: sqlite3.Connection, tables: dict[str, Table]) -> None:
    for name, table in tables.items():
        if not name.replace("_", "").isalnum():
            raise ValueError(f"unsafe table name: {name!r}")
        columns = ", ".join(f'"{column}"' for column in table.columns)
        connection.execute(f'CREATE TABLE "{name}" ({columns})')
        if table.rows:
            marks = ", ".join("?" for _ in table.columns)
            connection.executemany(f'INSERT INTO "{name}" VALUES ({marks})', table.rows)


def run_stage(tables: dict[str, Table], sql: str, limits: Limits = Limits()) -> StageResult:
    """Run one SELECT statement over `tables` and return its result or a recorded error."""
    if not isinstance(sql, str) or not sql.strip():
        return StageResult(False, error="empty statement")
    if len(sql) > limits.max_sql_chars:
        return StageResult(False, error="statement too long")
    connection = sqlite3.connect(":memory:")
    try:
        _load(connection, tables)
        connection.commit()
        connection.execute("PRAGMA query_only = ON")
        steps = {"count": 0}

        def on_progress():
            steps["count"] += 1000
            return 1 if steps["count"] > limits.max_steps else 0

        connection.set_progress_handler(on_progress, 1000)
        connection.set_authorizer(_authorizer)
        try:
            cursor = connection.execute(sql)  # execute() rejects multi-statement text
            if cursor.description is None:
                return StageResult(False, error="statement returned no result set")
            columns = tuple(item[0] for item in cursor.description)
            rows = cursor.fetchmany(limits.max_rows + 1)
        except sqlite3.Error as error:
            return StageResult(False, error=f"{type(error).__name__}: {error}")
        except sqlite3.Warning as error:
            return StageResult(False, error=f"Warning: {error}")
        if len(rows) > limits.max_rows:
            return StageResult(False, error="too many rows")
        return StageResult(True, table=Table(columns, tuple(tuple(row) for row in rows)))
    finally:
        connection.close()


def _normalise(value, float_tol: float):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not float_tol:
        return value
    if isinstance(value, float) and (math.isinf(value) or math.isnan(value)):
        return repr(value)
    return round(value / float_tol)


def row_multiset(table: Table, float_tol: float = 1e-6) -> Counter:
    return Counter(tuple(_normalise(value, float_tol) for value in row) for row in table.rows)


def tables_equal(left: Table | None, right: Table | None, *, ordered: bool = False, float_tol: float = 1e-6) -> bool:
    """Compare by position (column names are ignored); rows as a multiset unless `ordered`."""
    if left is None or right is None:
        return False
    if len(left.columns) != len(right.columns):
        return False
    if ordered:
        return [tuple(_normalise(v, float_tol) for v in row) for row in left.rows] == \
               [tuple(_normalise(v, float_tol) for v in row) for row in right.rows]
    return row_multiset(left, float_tol) == row_multiset(right, float_tol)


def diff_rows(expected: Table | None, got: Table | None, limit: int = 3, float_tol: float = 1e-6) -> tuple[list, list]:
    """Rows only in `expected` and rows only in `got` (up to `limit` each), for model-facing messages."""
    if expected is None or got is None or len(expected.columns) != len(got.columns):
        return (list(expected.rows[:limit]) if expected else []), (list(got.rows[:limit]) if got else [])
    need, have = row_multiset(expected, float_tol), row_multiset(got, float_tol)
    missing, extra = need - have, have - need
    key = lambda row: tuple(_normalise(v, float_tol) for v in row)
    only_expected = [row for row in sorted(expected.rows, key=repr) if missing[key(row)] > 0][:limit]
    only_got = [row for row in sorted(got.rows, key=repr) if extra[key(row)] > 0][:limit]
    return only_expected, only_got


def diff_count(left: Table | None, right: Table | None, float_tol: float = 1e-6) -> int:
    """Number of rows present in one table and not the other (multiset difference)."""
    if left is None or right is None:
        return -1
    if len(left.columns) != len(right.columns):
        return max(len(left.rows), len(right.rows))
    a, b = row_multiset(left, float_tol), row_multiset(right, float_tol)
    return sum(((a - b) + (b - a)).values())
