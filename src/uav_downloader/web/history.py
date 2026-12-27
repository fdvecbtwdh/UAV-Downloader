"""Watch history storage for the desktop UI.

Entries are de-duplicated by URL, newest first and capped at ``MAX_HISTORY``.
The live store is a SQLite database (WAL) derived from the legacy
``watch_history.json`` path; an existing JSON file is imported as a migration
source when the database does not exist yet.
"""
from __future__ import annotations

import json
import os
import threading
import time

from uav_downloader.core import state_db

HISTORY_FILENAME = 'watch_history.json'
MAX_HISTORY = 300
MAX_URL = 2048
MAX_TITLE = 1024
MAX_SITE = 80
MAX_THUMBNAIL = 2048
MAX_DURATION = 64

_path_lock = threading.Lock()
_SCHEMA = (
    'CREATE TABLE IF NOT EXISTS history_items ('
    'position INTEGER NOT NULL, '
    'url TEXT PRIMARY KEY, '
    'watched_at REAL NOT NULL, '
    'payload TEXT NOT NULL)',
)


def _clean_text(value, limit) -> str:
    if isinstance(value, str):
        return value[:limit]
    return ''


def _clean_entry(raw):
    if not isinstance(raw, dict):
        return None
    url = raw.get('url')
    if not isinstance(url, str):
        return None
    url = url.strip()
    if not url or len(url) > MAX_URL:
        return None
    try:
        watched_at = float(raw.get('watched_at') or 0)
    except (TypeError, ValueError):
        watched_at = 0.0
    if watched_at != watched_at or watched_at < 0:  # NaN or negative
        watched_at = 0.0
    return {
        'url': url,
        'title': _clean_text(raw.get('title'), MAX_TITLE),
        'site': _clean_text(raw.get('site'), MAX_SITE),
        'thumbnail': _clean_text(raw.get('thumbnail'), MAX_THUMBNAIL),
        'duration': _clean_text(raw.get('duration'), MAX_DURATION),
        'watched_at': watched_at,
    }


def _clean_items(raw_items) -> list:
    items = []
    seen = set()
    for raw in raw_items or []:
        entry = _clean_entry(raw)
        if entry is None or entry['url'] in seen:
            continue
        seen.add(entry['url'])
        items.append(entry)
        if len(items) >= MAX_HISTORY:
            break
    return items


def _load_legacy_json(path) -> list:
    try:
        with open(path, 'r', encoding='utf-8') as handle:
            data = json.load(handle)
    except Exception:
        return []
    raw_items = data.get('items') if isinstance(data, dict) else None
    if not isinstance(raw_items, list):
        return []
    return _clean_items(raw_items)


def load_history(path) -> list:
    db_path = state_db.db_path_for(path)
    if os.path.exists(db_path):
        conn = None
        try:
            conn = state_db.connect(db_path)
            rows = conn.execute(
                'SELECT payload FROM history_items ORDER BY position'
            ).fetchall()
        except Exception:
            return []
        finally:
            state_db.close_quietly(conn)
        raw_items = []
        for (payload,) in rows:
            try:
                raw_items.append(json.loads(payload))
            except Exception:
                continue
        return _clean_items(raw_items)
    return _load_legacy_json(path)


def _save_history(path, items) -> None:
    conn = None
    try:
        db_path = state_db.db_path_for(path)
        with state_db.WRITE_LOCK:
            conn = state_db.connect(db_path)
            conn.executescript(_SCHEMA[0])
            with conn:
                conn.execute('DELETE FROM history_items')
                conn.executemany(
                    'INSERT INTO history_items(position, url, watched_at, payload) '
                    'VALUES (?, ?, ?, ?)',
                    [
                        (index, item['url'], item['watched_at'], json.dumps(
                            item, ensure_ascii=False))
                        for index, item in enumerate(items)
                    ],
                )
    except Exception:
        # A read-only location must never break the history endpoint.
        pass
    finally:
        state_db.close_quietly(conn)


def record_history(path, *, url, title='', site='', thumbnail='',
                   duration='', watched_at=None) -> list:
    if not isinstance(url, str):
        raise ValueError('Invalid history URL')
    url = url.strip()
    if not 1 <= len(url) <= MAX_URL:
        raise ValueError('Invalid history URL')
    stamp = time.time() if watched_at is None else watched_at
    with _path_lock:
        items = load_history(path)
        entry = _clean_entry({
            'url': url,
            'title': title,
            'site': site,
            'thumbnail': thumbnail,
            'duration': duration,
            'watched_at': stamp,
        })
        if entry is None:
            raise ValueError('Invalid history entry')
        items = [old for old in items if old['url'] != entry['url']]
        items.insert(0, entry)
        items = items[:MAX_HISTORY]
        _save_history(path, items)
        return items


def clear_history(path) -> None:
    with _path_lock:
        _save_history(path, [])


__all__ = [
    'HISTORY_FILENAME', 'MAX_HISTORY', 'MAX_URL', 'MAX_TITLE', 'MAX_SITE',
    'MAX_THUMBNAIL', 'MAX_DURATION', 'load_history', 'record_history',
    'clear_history',
]
