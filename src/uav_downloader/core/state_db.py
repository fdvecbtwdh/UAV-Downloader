"""SQLite (WAL) storage for runtime state, with legacy JSON/CSV migration.

The desktop app used to keep the download queue, watch history and Watcher
state in plain JSON/CSV files.  Those files are still accepted as *migration
sources* and remain available for export, but the live runtime store is a
SQLite database (WAL journal, transactions, crash-safe commits) placed next to
the legacy path (``download_queue.csv`` -> ``download_queue.sqlite3``).

``legacy_path`` remains the public handle used by callers and tests, so a
monkeypatched state path automatically isolates its database too.
"""
from __future__ import annotations

import os
import sqlite3
import threading

WRITE_LOCK = threading.RLock()


def db_path_for(legacy_path) -> str:
    """Return the SQLite file path derived from a legacy runtime file path."""
    root, _ext = os.path.splitext(str(legacy_path))
    return root + '.sqlite3'


def connect(db_path: str, *, timeout: float = 5.0) -> sqlite3.Connection:
    """Open a WAL SQLite connection, creating the parent folder if needed."""
    directory = os.path.dirname(os.path.abspath(str(db_path))) or '.'
    if directory and not os.path.isdir(directory):
        os.makedirs(directory, exist_ok=True)
    conn = sqlite3.connect(str(db_path), timeout=timeout)
    try:
        conn.execute('PRAGMA journal_mode=WAL')
        conn.execute('PRAGMA synchronous=NORMAL')
        conn.execute('PRAGMA busy_timeout=5000')
    except sqlite3.Error:
        conn.close()
        raise
    return conn


def close_quietly(conn) -> None:
    if conn is None:
        return
    try:
        conn.close()
    except Exception:
        pass
