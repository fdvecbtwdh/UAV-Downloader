"""Watch history storage for the desktop UI.

A small JSON list of recently opened videos, stored next to the download
queue (``watch_history.json``). Entries are de-duplicated by URL, newest
first, capped at ``MAX_HISTORY`` items, and written atomically.
"""
from __future__ import annotations

import json
import os
import tempfile
import threading
import time

HISTORY_FILENAME = 'watch_history.json'
MAX_HISTORY = 300
MAX_URL = 2048
MAX_TITLE = 1024
MAX_SITE = 80
MAX_THUMBNAIL = 2048
MAX_DURATION = 64

_path_lock = threading.Lock()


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


def load_history(path) -> list:
    try:
        with open(path, 'r', encoding='utf-8') as handle:
            data = json.load(handle)
    except Exception:
        return []
    raw_items = data.get('items') if isinstance(data, dict) else None
    if not isinstance(raw_items, list):
        return []
    items = []
    seen = set()
    for raw in raw_items:
        entry = _clean_entry(raw)
        if entry is None or entry['url'] in seen:
            continue
        seen.add(entry['url'])
        items.append(entry)
        if len(items) >= MAX_HISTORY:
            break
    return items


def _save_history(path, items) -> None:
    tmp_path = None
    try:
        directory = os.path.dirname(os.path.abspath(path)) or '.'
        os.makedirs(directory, exist_ok=True)
        fd, tmp_path = tempfile.mkstemp(
            prefix='.watch_history.', suffix='.tmp', dir=directory)
        with os.fdopen(fd, 'w', encoding='utf-8') as handle:
            json.dump({'version': 1, 'items': items}, handle,
                      ensure_ascii=False, indent=2)
        os.replace(tmp_path, path)
        tmp_path = None
    except Exception:
        # A read-only location must never break the history endpoint.
        pass
    finally:
        if tmp_path:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass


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
