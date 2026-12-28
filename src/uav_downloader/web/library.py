"""Library listing and on-demand cover cache for downloaded videos.

The HTML desktop UI lists the videos already downloaded into the app's
download directory.  This module scans the directory for top-level video
files, merges metadata from the download queue (and a small persisted JSON
index), and can fetch missing cover images on demand using the same thumbnail
transport as the Browse page.
"""
from __future__ import annotations

import json
import os
import re
import tempfile
import time
import webbrowser
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from uav_downloader.core import config

VIDEO_EXTENSIONS = (
    '.mp4', '.mkv', '.ts', '.mov', '.m4v', '.webm', '.avi',
)
COVER_SUFFIX = '.jpg'
INDEX_FILENAME = 'library_index.json'
MAX_COVER_BYTES = 12 * 1024 * 1024
MAX_SUBTITLE_BYTES = 16 * 1024 * 1024
MAX_ENTRIES = 2000
COVER_WORKERS = 4

_CONTROL_RE = re.compile(r'[\x00-\x1f\x7f]')
_SUBTITLE_SUFFIXES = (
    ('ja', '.ja.srt'),
    ('en', '.en.srt'),
    ('zh-TW', '.zh-TW.srt'),
)


def index_path() -> str:
    try:
        return os.path.join(
            os.path.dirname(config.queue_csv_path()), INDEX_FILENAME)
    except Exception:
        return os.path.join(os.path.expanduser('~'), INDEX_FILENAME)


def _fetch_cover_image(url: str, site: str = ''):
    """Fetch and decode a thumbnail through the Browse transport."""
    from uav_downloader.apps import browse as browse_module
    return browse_module._fetch_thumbnail(url, site, cache=False)


def _normalize(text) -> str:
    return ''.join(
        ch for ch in str(text or '').casefold() if ch.isalnum())


def _text(value) -> str:
    if value is None:
        return ''
    if isinstance(value, str):
        return value
    return str(value)


def _empty_index() -> dict:
    return {'version': 1, 'roots': {}}


def _load_index(path) -> dict:
    try:
        with open(path, 'r', encoding='utf-8') as handle:
            data = json.load(handle)
    except Exception:
        return _empty_index()
    if not isinstance(data, dict):
        return _empty_index()
    raw_roots = data.get('roots')
    if not isinstance(raw_roots, dict):
        return _empty_index()
    roots = {}
    for root_key, root_value in raw_roots.items():
        if not isinstance(root_key, str) or not isinstance(root_value, dict):
            continue
        raw_entries = root_value.get('entries')
        if not isinstance(raw_entries, dict):
            raw_entries = {}
        entries = {}
        for name, entry in raw_entries.items():
            if isinstance(name, str) and isinstance(entry, dict):
                entries[name] = entry
        roots[root_key] = {'entries': entries}
    return {'version': 1, 'roots': roots}


def _save_index(path, data) -> None:
    tmp_path = None
    try:
        directory = os.path.dirname(os.path.abspath(path)) or '.'
        os.makedirs(directory, exist_ok=True)
        fd, tmp_path = tempfile.mkstemp(
            prefix='.library_index.', suffix='.tmp', dir=directory)
        with os.fdopen(fd, 'w', encoding='utf-8') as handle:
            json.dump(data, handle, ensure_ascii=False, indent=2)
        os.replace(tmp_path, path)
        tmp_path = None
    except Exception:
        # A read-only or unavailable index location must never break listing.
        pass
    finally:
        if tmp_path:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass


def _site_name(url: str) -> str:
    try:
        from uav_downloader.apps.downloads import site_name
        return _text(site_name(url))
    except Exception:
        return ''


def _build_candidates(queue_items) -> list[dict]:
    candidates = []
    try:
        items = list(queue_items or [])
    except Exception:
        return candidates
    for item in items:
        try:
            raw_name = getattr(item, 'name', '')
        except Exception:
            raw_name = ''
        name = _text(raw_name)
        key = _normalize(name)
        if len(key) < 2:
            continue
        try:
            url = _text(getattr(item, 'url', ''))
        except Exception:
            url = ''
        try:
            site = _text(getattr(item, 'site', ''))
        except Exception:
            site = ''
        try:
            resolution = _text(getattr(item, 'resolution', ''))
        except Exception:
            resolution = ''
        try:
            thumbnail = _text(getattr(item, 'thumbnail', ''))
        except Exception:
            thumbnail = ''
        candidates.append({
            'key': key,
            'name': name,
            'url': url,
            'site': site,
            'resolution': resolution,
            'thumbnail': thumbnail,
        })
    return candidates


def _match_queue_candidate(stem_key: str, candidates):
    if not stem_key:
        return None
    best = None
    best_common = -1
    best_url = ''
    for cand in candidates:
        key = cand.get('key', '')
        if len(key) < 2:
            continue
        if stem_key == key:
            common = len(key)
        else:
            shorter = min(len(stem_key), len(key))
            if shorter < 12:
                continue
            if not (stem_key.startswith(key) or key.startswith(stem_key)):
                continue
            common = shorter
        url = cand.get('url', '') or ''
        if (common > best_common or
                (common == best_common and
                 (best is None or url < best_url))):
            best = cand
            best_common = common
            best_url = url
    return best


def _merge_metadata(matched, saved, stem: str) -> dict:
    saved = saved if isinstance(saved, dict) else {}
    saved_title = _text(saved.get('title'))
    saved_url = _text(saved.get('url'))
    saved_site = _text(saved.get('site'))
    saved_resolution = _text(saved.get('resolution'))
    saved_cover_url = _text(saved.get('cover_url'))
    if matched is not None:
        title = matched['name'] or stem
        url = matched['url']
        site = matched['site']
        resolution = matched['resolution']
        cover_url = matched['thumbnail']
        if not title:
            title = saved_title or stem
        if not url:
            url = saved_url
        if not site:
            site = _site_name(url)
        if not site:
            site = saved_site
        if not resolution:
            resolution = saved_resolution
        if not cover_url:
            cover_url = saved_cover_url
        return {
            'title': title,
            'url': url,
            'site': site,
            'resolution': resolution,
            'cover_url': cover_url,
        }
    if saved:
        return {
            'title': saved_title or stem,
            'url': saved_url,
            'site': saved_site,
            'resolution': saved_resolution,
            'cover_url': saved_cover_url,
        }
    return {
        'title': stem,
        'url': '',
        'site': '',
        'resolution': '',
        'cover_url': '',
    }


def _entry_signature(entry):
    if not isinstance(entry, dict):
        return None
    return {key: value for key, value in entry.items() if key != 'updated_at'}


def _entries_unchanged(new_entries, saved_entries) -> bool:
    if not isinstance(saved_entries, dict) or set(new_entries) != set(saved_entries):
        return False
    for name, entry in new_entries.items():
        if _entry_signature(entry) != _entry_signature(saved_entries.get(name)):
            return False
    return True


def _abs_root(root) -> str:
    try:
        return os.path.abspath(os.path.expanduser(str(root)))
    except Exception:
        return os.path.abspath(str(root))


def _empty_payload(root_abs: str, index_file: str) -> dict:
    return {
        'dest': root_abs,
        'index_path': index_file,
        'items': [],
        'missing_covers': 0,
        'cover_sources': 0,
    }


def scan_library(root: str, queue_items, index_file: str | None = None) -> dict:
    index_file = index_file or index_path()
    root_abs = _abs_root(root)
    if not os.path.isdir(root_abs):
        return _empty_payload(root_abs, index_file)

    index_data = _load_index(index_file)
    roots = index_data.get('roots')
    if not isinstance(roots, dict):
        roots = {}
        index_data['roots'] = roots
    root_key = os.path.normcase(root_abs)
    root_entry = roots.get(root_key)
    if not isinstance(root_entry, dict):
        root_entry = {}
    saved_entries = root_entry.get('entries')
    if not isinstance(saved_entries, dict):
        saved_entries = {}

    stats = []
    try:
        with os.scandir(root_abs) as it:
            for entry in it:
                try:
                    if not entry.is_file():
                        continue
                except OSError:
                    continue
                name = entry.name
                if not isinstance(name, str) or not name:
                    continue
                if name.startswith('.'):
                    continue
                if name.lower().endswith('.part'):
                    continue
                ext = os.path.splitext(name)[1].lower()
                if ext not in VIDEO_EXTENSIONS:
                    continue
                try:
                    st = entry.stat()
                    size = int(st.st_size)
                    mtime = float(st.st_mtime)
                except OSError:
                    continue
                stats.append((name, size, mtime))
    except OSError:
        stats = []

    candidates = _build_candidates(queue_items)
    items = []
    for name, size, mtime in stats:
        stem = os.path.splitext(name)[0]
        cover_name = stem + COVER_SUFFIX
        cover_path = os.path.join(root_abs, cover_name)
        try:
            has_cover = (
                os.path.isfile(cover_path) and
                os.path.getsize(cover_path) > 0)
        except OSError:
            has_cover = False
        subtitles = []
        for lang, suffix in _SUBTITLE_SUFFIXES:
            try:
                if os.path.isfile(os.path.join(root_abs, stem + suffix)):
                    subtitles.append(lang)
            except OSError:
                continue
        saved = saved_entries.get(name)
        if not isinstance(saved, dict):
            saved = {}
        matched = _match_queue_candidate(_normalize(stem), candidates)
        meta = _merge_metadata(matched, saved, stem)
        items.append({
            'name': name,
            'stem': stem,
            'title': meta['title'],
            'site': meta['site'],
            'resolution': meta['resolution'],
            'url': meta['url'],
            'size': size,
            'mtime': mtime,
            'cover': cover_name if has_cover else '',
            'has_cover': bool(has_cover),
            'cover_url': meta['cover_url'],
            'subtitles': subtitles,
        })

    items.sort(key=lambda item: (-item['mtime'], item['name']))
    if len(items) > MAX_ENTRIES:
        items = items[:MAX_ENTRIES]

    updated_at = time.time()
    entries = {}
    for item in items:
        entries[item['name']] = {
            'title': item['title'],
            'site': item['site'],
            'resolution': item['resolution'],
            'url': item['url'],
            'cover': item['cover'],
            'cover_url': item['cover_url'],
            'size': item['size'],
            'mtime': item['mtime'],
            'subtitles': list(item['subtitles']),
            'updated_at': updated_at,
        }
    present = {name for name, _size, _mtime in stats}
    for saved_name, saved_entry in saved_entries.items():
        if (isinstance(saved_name, str) and
                isinstance(saved_entry, dict) and
                saved_name in present and
                saved_name not in entries):
            entries[saved_name] = saved_entry
    existing_root = roots.get(root_key)
    unchanged = (
        isinstance(existing_root, dict) and
        _entries_unchanged(entries, existing_root.get('entries')))
    roots[root_key] = {'entries': entries}
    if not unchanged:
        try:
            _save_index(index_file, {'version': 1, 'roots': roots})
        except Exception:
            pass

    missing_covers = sum(
        1 for item in items if not item['has_cover'])
    cover_sources = sum(
        1 for item in items
        if not item['has_cover'] and item['cover_url'])
    return {
        'dest': root_abs,
        'index_path': index_file,
        'items': items,
        'missing_covers': missing_covers,
        'cover_sources': cover_sources,
    }


def fetch_missing_covers(root: str, queue_items,
                         index_file: str | None = None, *,
                         workers: int = COVER_WORKERS,
                         max_items: int = MAX_ENTRIES) -> dict:
    payload = scan_library(root, queue_items, index_file)
    root_abs = payload['dest']
    try:
        limit = max(0, int(max_items))
    except (TypeError, ValueError):
        limit = 0
    targets = [
        item for item in payload['items']
        if not item['has_cover'] and item['cover_url']
    ][:limit]

    downloaded = 0
    failed = 0
    if targets:
        def _fetch_one(item) -> bool:
            stem = os.path.splitext(item['name'])[0]
            cover_name = stem + COVER_SUFFIX
            target = os.path.join(root_abs, cover_name)
            temp_path = target + '.tmp'
            try:
                image = _fetch_cover_image(item['cover_url'], item['site'])
                if image is None:
                    return False
                image.convert('RGB').save(temp_path, 'JPEG', quality=85)
                os.replace(temp_path, target)
                return True
            except Exception:
                try:
                    if os.path.exists(temp_path):
                        os.unlink(temp_path)
                except OSError:
                    pass
                return False

        results = [False] * len(targets)
        try:
            worker_count = max(1, min(int(workers), len(targets)))
        except (TypeError, ValueError):
            worker_count = 1
        try:
            with ThreadPoolExecutor(max_workers=worker_count) as pool:
                futures = [
                    pool.submit(_fetch_one, item) for item in targets]
                for index, future in enumerate(futures):
                    try:
                        results[index] = bool(future.result())
                    except Exception:
                        results[index] = False
        except Exception:
            pass
        downloaded = sum(1 for ok in results if ok)
        failed = len(results) - downloaded

    refreshed = scan_library(root, queue_items, index_file)
    refreshed['downloaded'] = int(downloaded)
    refreshed['failed'] = int(failed)
    return refreshed


def _validate_name(name) -> str:
    if not isinstance(name, str):
        raise ValueError('Invalid file name')
    if not 1 <= len(name) <= 300:
        raise ValueError('Invalid file name')
    if _CONTROL_RE.search(name):
        raise ValueError('Invalid file name')
    if name in {'.', '..'}:
        raise ValueError('Invalid file name')
    if '/' in name or '\\' in name or ':' in name:
        raise ValueError('Invalid file name')
    if os.path.basename(name) != name:
        raise ValueError('Invalid file name')
    return name


def _resolve_video(root: str, name: str) -> str:
    name = _validate_name(name)
    ext = os.path.splitext(name)[1].lower()
    if ext not in VIDEO_EXTENSIONS:
        raise ValueError('Unsupported video file')
    root_abs = _abs_root(root)
    path = os.path.abspath(os.path.join(root_abs, name))
    if os.path.islink(path):
        raise ValueError('Links are not opened from the library')
    if not os.path.isfile(path):
        raise KeyError(name)
    return path


def subtitle_files(root: str, name: str) -> dict:
    """Return ``{lang: absolute_path}`` for safe sidecar SRT subtitles."""
    _validate_name(name)
    root_abs = _abs_root(root)
    stem = os.path.splitext(name)[0]
    found = {}
    for lang, suffix in _SUBTITLE_SUFFIXES:
        path = os.path.join(root_abs, stem + suffix)
        try:
            if os.path.islink(path) or not os.path.isfile(path):
                continue
            if os.path.getsize(path) > MAX_SUBTITLE_BYTES:
                continue
        except OSError:
            continue
        found[lang] = os.path.abspath(path)
    return found


def video_details(root: str, name: str, queue_items,
                  index_file: str | None = None) -> dict:
    """Resolve one library video with metadata and sidecar subtitles."""
    path = _resolve_video(root, name)
    root_abs = _abs_root(root)
    index_file = index_file or index_path()
    stem = os.path.splitext(name)[0]
    saved = {}
    try:
        index_data = _load_index(index_file)
        roots = index_data.get('roots') if isinstance(index_data, dict) else None
        root_entry = roots.get(os.path.normcase(root_abs)) if isinstance(roots, dict) else None
        entries = root_entry.get('entries') if isinstance(root_entry, dict) else None
        if isinstance(entries, dict) and isinstance(entries.get(name), dict):
            saved = entries[name]
    except Exception:
        saved = {}
    candidates = _build_candidates(queue_items)
    matched = _match_queue_candidate(_normalize(stem), candidates)
    meta = _merge_metadata(matched, saved, stem)
    try:
        size = os.path.getsize(path)
    except OSError:
        size = 0
    cover_name = stem + COVER_SUFFIX
    cover_path = os.path.join(root_abs, cover_name)
    try:
        has_cover = (
            not os.path.islink(cover_path)
            and os.path.isfile(cover_path)
            and os.path.getsize(cover_path) > 0)
    except OSError:
        has_cover = False
    return {
        'name': name,
        'path': path,
        'stem': stem,
        'title': meta['title'],
        'site': meta['site'],
        'resolution': meta['resolution'],
        'url': meta['url'],
        'size': size,
        'cover': cover_name if has_cover else '',
        'has_cover': bool(has_cover),
        'subtitles': subtitle_files(root, name),
    }


def find_video_for_url(root: str, url: str, queue_items,
                       index_file: str | None = None) -> str:
    """Return the library file name matched to a download-queue URL."""
    if not isinstance(url, str) or not url or len(url) > 2048:
        return ''
    payload = scan_library(root, queue_items, index_file)
    for item in payload.get('items') or []:
        if isinstance(item, dict) and item.get('url') == url:
            return str(item.get('name') or '')
    return ''


def cover_file(root: str, name: str) -> bytes | None:
    name = _validate_name(name)
    root_abs = _abs_root(root)
    stem = os.path.splitext(name)[0]
    cover_path = os.path.join(root_abs, stem + COVER_SUFFIX)
    try:
        if os.path.islink(cover_path):
            return None
        if not os.path.isfile(cover_path):
            return None
        if os.path.getsize(cover_path) > MAX_COVER_BYTES:
            return None
        with open(cover_path, 'rb') as handle:
            return handle.read()
    except OSError:
        return None


def _default_opener(path: str) -> None:
    if hasattr(os, 'startfile'):
        os.startfile(path)
    else:
        webbrowser.open(Path(path).as_uri())


def open_video(root: str, name: str, *, opener=None) -> bool:
    path = _resolve_video(root, name)
    try:
        (opener or _default_opener)(path)
    except Exception as exc:
        raise ValueError('Could not open video') from exc
    return True


__all__ = [
    'VIDEO_EXTENSIONS', 'COVER_SUFFIX', 'INDEX_FILENAME',
    'MAX_COVER_BYTES', 'MAX_ENTRIES', 'COVER_WORKERS',
    'MAX_SUBTITLE_BYTES',
    'index_path', 'scan_library', 'fetch_missing_covers',
    'cover_file', 'open_video', 'subtitle_files', 'video_details',
    'find_video_for_url',
]
