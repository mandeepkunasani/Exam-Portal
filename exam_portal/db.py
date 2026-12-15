"""Thin MySQL helpers. Every query is parameterised (no string formatting of user input)."""
import time
from contextlib import contextmanager

import mysql.connector
from mysql.connector import errors, pooling

from .config import mysql_settings

_pool = None


def _get_pool():
    global _pool
    if _pool is None:
        _pool = pooling.MySQLConnectionPool(pool_name="exam_portal", pool_size=10, pool_reset_session=True, **mysql_settings())
    return _pool


def _checkout(timeout: float = 10.0):
    """mysql-connector's pool fails instantly when every connection is busy; wait briefly instead."""
    deadline = time.monotonic() + timeout
    while True:
        try:
            return _get_pool().get_connection()
        except errors.PoolError:
            if time.monotonic() > deadline:
                raise
            time.sleep(0.05)


@contextmanager
def connection():
    conn = _checkout()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def fetch_all(sql, params=()):
    with connection() as conn:
        cur = conn.cursor(dictionary=True)
        cur.execute(sql, params)
        return cur.fetchall()


def fetch_one(sql, params=()):
    rows = fetch_all(sql, params)
    return rows[0] if rows else None


def execute(sql, params=()):
    """Run an INSERT/UPDATE/DELETE and return the new row id (for inserts)."""
    with connection() as conn:
        cur = conn.cursor()
        cur.execute(sql, params)
        return cur.lastrowid


def execute_many(sql, rows):
    with connection() as conn:
        cur = conn.cursor()
        cur.executemany(sql, rows)
        return cur.rowcount


def ping() -> tuple[bool, str]:
    try:
        fetch_one("SELECT 1 AS ok")
        return True, ""
    except mysql.connector.Error as e:
        return False, str(e)
