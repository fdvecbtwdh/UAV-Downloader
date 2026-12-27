#!/usr/bin/env python
# coding: utf-8
"""UAV Watcher — unattended downloader with site/category/date selection.

Supports JableTV, MissAV, SupJav, Hanime1, and Huangguo. The user picks sites and categories
(multi-select), and a baseline date. The worker scans selected categories
daily and downloads any new video it hasn't seen before.

Author: ALOS
"""

import calendar
import ctypes
import json
import multiprocessing
import os
import sys
import threading
import time
import re
import unicodedata
from collections import deque
from concurrent.futures import CancelledError
from itertools import count
from dataclasses import dataclass
from datetime import date, datetime, timezone, timedelta
from typing import Optional
from pathlib import Path

if __name__ == '__main__':
    # Dispatch frozen multiprocessing children before SSL, crash logging,
    # crawler, or Tk imports.  Translation workers must remain windowless.
    multiprocessing.freeze_support()

# --- issue #23: harden the SSL cert path before curl_cffi (pulled in by M3U8Sites)
# imports, so a non-UTF-8 OpenSSL/cert default path can't crash startup. ---
import os as _os, ssl as _ssl
try:
    import certifi as _certifi
    _ca = _certifi.where()
    if _ca and _os.path.exists(_ca):
        _os.environ.setdefault('SSL_CERT_FILE', _ca)
        _os.environ.setdefault('SSL_CERT_DIR', _os.path.dirname(_ca))
        try:
            _ssl.get_default_verify_paths()
        except (UnicodeDecodeError, SystemError):
            _dvp = _ssl.DefaultVerifyPaths(_ca, _os.path.dirname(_ca),
                                           'SSL_CERT_FILE', _ca,
                                           'SSL_CERT_DIR', _os.path.dirname(_ca))
            _ssl.get_default_verify_paths = lambda: _dvp
except Exception:
    pass

# issue #24: global crash logger -> crash_log.txt + copyable dialog
try:
    from uav_downloader.core import crashlog
    crashlog.install()
except Exception:
    pass


def _diagnostic_env(*names):
    for name in names:
        if name in os.environ:
            return os.environ.get(name)
    return None


def _run_translation_diagnostic_if_requested():
    whisper_input = _diagnostic_env(
        'UAV_WHISPER_DIAGNOSTIC_INPUT',
        'ALOS_WHISPER_DIAGNOSTIC_INPUT',
        'JABLE_WHISPER_DIAGNOSTIC_INPUT')
    whisper_output = _diagnostic_env(
        'UAV_WHISPER_DIAGNOSTIC_OUTPUT',
        'ALOS_WHISPER_DIAGNOSTIC_OUTPUT',
        'JABLE_WHISPER_DIAGNOSTIC_OUTPUT')
    if whisper_input is not None or whisper_output is not None:
        if not (whisper_input and whisper_input.strip()
                and whisper_output and whisper_output.strip()):
            raise SystemExit(2)
        try:
            input_path = os.path.abspath(whisper_input)
            output_path = os.path.abspath(whisper_output)
            if os.path.normcase(input_path) == os.path.normcase(output_path):
                raise ValueError('diagnostic input and output must differ')
            if not os.path.isfile(input_path):
                raise FileNotFoundError('diagnostic input is not a file')
            if (os.path.isdir(output_path)
                    or not os.path.isdir(os.path.dirname(output_path))):
                raise FileNotFoundError(
                    'diagnostic output directory is unavailable')
            try:
                os.remove(output_path)
            except FileNotFoundError:
                pass
            from uav_downloader.subtitles.engine import run_whisper_diagnostic
            run_whisper_diagnostic(input_path, output_path)
            if not os.path.isfile(output_path):
                raise RuntimeError('diagnostic did not produce its report')
        except (Exception, SystemExit):
            # Frozen verification is machine-consumed.  Keep failures
            # deterministic and never echo media paths, transcripts, or keys.
            raise SystemExit(2) from None
        raise SystemExit(0)

    local_output = _diagnostic_env(
        'UAV_LOCAL_TRANSLATION_DIAGNOSTIC_OUTPUT',
        'ALOS_LOCAL_TRANSLATION_DIAGNOSTIC_OUTPUT',
        'JABLE_LOCAL_TRANSLATION_DIAGNOSTIC_OUTPUT') or ''
    if local_output:
        try:
            output_path = os.path.abspath(local_output.strip())
            if (os.path.isdir(output_path)
                    or not os.path.isdir(os.path.dirname(output_path))):
                raise FileNotFoundError(
                    'diagnostic output directory is unavailable')
            try:
                os.remove(output_path)
            except FileNotFoundError:
                pass
            from uav_downloader.subtitles.engine import run_local_translation_diagnostic
            run_local_translation_diagnostic(output_path)
            if not os.path.isfile(output_path):
                raise RuntimeError('diagnostic did not produce its report')
        except (Exception, SystemExit):
            raise SystemExit(2) from None
        raise SystemExit(0)

    local_soak_output = _diagnostic_env(
        'UAV_LOCAL_TRANSLATION_SOAK_DIAGNOSTIC_OUTPUT',
        'ALOS_LOCAL_TRANSLATION_SOAK_DIAGNOSTIC_OUTPUT',
        'JABLE_LOCAL_TRANSLATION_SOAK_DIAGNOSTIC_OUTPUT') or ''
    if local_soak_output:
        try:
            output_path = os.path.abspath(local_soak_output.strip())
            if (os.path.isdir(output_path)
                    or not os.path.isdir(os.path.dirname(output_path))):
                raise FileNotFoundError(
                    'diagnostic output directory is unavailable')
            try:
                os.remove(output_path)
            except FileNotFoundError:
                pass
            from uav_downloader.subtitles.engine import (
                run_local_translation_worker_soak_diagnostic,
            )
            run_local_translation_worker_soak_diagnostic(output_path)
            if not os.path.isfile(output_path):
                raise RuntimeError('diagnostic did not produce its report')
        except (Exception, SystemExit):
            raise SystemExit(2) from None
        raise SystemExit(0)

    llm_output = _diagnostic_env(
        'UAV_LLM_TRANSLATION_DIAGNOSTIC_OUTPUT',
        'ALOS_LLM_TRANSLATION_DIAGNOSTIC_OUTPUT',
        'JABLE_LLM_TRANSLATION_DIAGNOSTIC_OUTPUT') or ''
    if llm_output:
        try:
            output_path = os.path.abspath(llm_output.strip())
            if (os.path.isdir(output_path)
                    or not os.path.isdir(os.path.dirname(output_path))):
                raise FileNotFoundError(
                    'diagnostic output directory is unavailable')
            try:
                os.remove(output_path)
            except FileNotFoundError:
                pass
            from uav_downloader.subtitles.engine import run_llm_translation_diagnostic
            run_llm_translation_diagnostic(output_path)
            if not os.path.isfile(output_path):
                raise RuntimeError('diagnostic did not produce its report')
        except (Exception, SystemExit):
            raise SystemExit(2) from None
        raise SystemExit(0)


if __name__ == '__main__':
    _run_translation_diagnostic_if_requested()

# Enable DPI awareness (Windows)
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    try:
        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass

from uav_downloader import sites as M3U8Sites
from uav_downloader.sites.jabletv import JableTVBrowser
from uav_downloader.sites.missav import MissAVBrowser
from uav_downloader.sites.supjav import SupJavBrowser
from uav_downloader.sites.base import (
    DownloadIncompleteError,
    MirrorsBlockedError,
    fetch_with_mirrors,
)
from uav_downloader.core import config
from uav_downloader.apps.downloads import classify_download_problem
from uav_downloader.apps.missav_roles import ROLE_TERMS, matched_role_ids
from uav_downloader.apps.huangguo_collection import (
    build_collection, group_collection_rows,
)
from uav_downloader.i18n.locales import T, set_lang, get_lang, ui_font, LANGUAGES
from uav_downloader.apps.watch_categories import (
    SITES,
    find_target,
    group_label,
    iter_targets,
    selection_key,
    target_label,
)
from uav_downloader.subtitles.presentation import translation_failure_message

# Keep the optional AI subtitle stack off UAV Watcher's startup path.  Frozen
# one-file builds should be able to paint the window before importing requests,
# FFmpeg discovery, and the subtitle runtime; those are only needed after a
# video has finished downloading.
_VALID_SUBTITLE_MODES = {'none', 'ja', 'en', 'zh', 'all'}


def normalize_subtitle_mode(value) -> str:
    mode = str(value or 'none').strip().lower()
    return mode if mode in _VALID_SUBTITLE_MODES else 'none'


def generate_subtitles(*args, **kwargs):
    from uav_downloader.subtitles.engine import generate_subtitles as _generate_subtitles
    return _generate_subtitles(*args, **kwargs)
from uav_downloader.core.video_identity import (
    DEFAULT_VERSION_PREFERENCE,
    VALID_VERSION_PREFERENCES,
    dedupe_video_candidates,
    normalize_source_subtitle_evidence,
    normalize_version_preference,
    site_from_url,
    trusted_chinese_subtitle_evidence,
    url_slug,
    video_code,
    video_versions,
)
from uav_downloader.core import paths as product_paths
from uav_downloader.core import state_db
from uav_downloader.core.storage import StorageWriteError
from uav_downloader.metadata import APP_DISPLAY_NAMES, VERSION

# Optional direct-fetch fallback for diagnostics / when cloudscraper struggles
try:
    import cloudscraper
    from bs4 import BeautifulSoup
except Exception:
    cloudscraper = None
    BeautifulSoup = None

# ── Constants ────────────────────────────────────────────────────────
APP_NAME = APP_DISPLAY_NAMES['watch']
APP_VERSION = VERSION
# Worker status colors (light, dark) that used to come from the retired Tk theme.
ACCENT = ('#C83E4B', '#F0525D')
SUCCESS = ('#2F7D4E', '#4FBA78')
WARNING = ('#A76812', '#DEA23C')
ERROR_C = ('#B63B47', '#EA6A75')
TEXT_DIM = ('#706B66', '#A5ABB5')
DEFAULT_WINDOW_WIDTH = 1180
DEFAULT_WINDOW_HEIGHT = 780
MIN_WINDOW_WIDTH = 620
MIN_WINDOW_HEIGHT = 440
_yesterday = (datetime.now(timezone.utc) - timedelta(days=1)).date()
DEFAULT_BASELINE_DATE = _yesterday.strftime('%Y-%m-%d')
DEFAULT_BASELINE_DT = datetime(_yesterday.year, _yesterday.month, _yesterday.day, tzinfo=timezone.utc)
PER_VIDEO_FETCH_DELAY_SEC = 0.3
PER_LISTING_FETCH_DELAY_SEC = 0.3
SCAN_RETRY_BACKOFF_SEC = 10 * 60
# A configured baseline can span thousands of listing pages. End-of-list,
# known entries, baseline dates and repeated pages bound each scan instead.
# Keep the optional limits available for diagnostics/tests, disabled by default.
MAX_SCAN_PAGES = None
DAILY_SCAN_PAGES = None
MAX_CONCURRENT = 2
DEFAULT_SCAN_INTERVAL_HOURS = 24
DEFAULT_DAILY_SCAN_TIME = '18:00'
MIN_SCAN_INTERVAL_HOURS = 1
MAX_SCAN_INTERVAL_HOURS = 168


def _format_elapsed(seconds: float) -> str:
    try:
        total = max(0, int(seconds))
    except (TypeError, ValueError, OverflowError):
        total = 0
    hours, remainder = divmod(total, 3600)
    minutes, secs = divmod(remainder, 60)
    return f'{hours:02d}:{minutes:02d}:{secs:02d}'


@dataclass(frozen=True)
class ScanSchedulePlan:
    due: bool
    delay_seconds: float
    target_local: datetime
    daily_slot: Optional[str] = None


def _normalize_scan_schedule(value) -> dict:
    raw = value if isinstance(value, dict) else {}
    mode = str(raw.get('mode') or 'interval').strip().lower()
    if mode not in {'interval', 'daily'}:
        mode = 'interval'

    try:
        interval_hours = int(raw.get(
            'interval_hours', DEFAULT_SCAN_INTERVAL_HOURS))
    except (TypeError, ValueError):
        interval_hours = DEFAULT_SCAN_INTERVAL_HOURS
    if not MIN_SCAN_INTERVAL_HOURS <= interval_hours <= MAX_SCAN_INTERVAL_HOURS:
        interval_hours = DEFAULT_SCAN_INTERVAL_HOURS

    daily_time = str(
        raw.get('daily_time') or DEFAULT_DAILY_SCAN_TIME).strip()
    match = re.fullmatch(r'(\d{2}):(\d{2})', daily_time)
    if (not match or int(match.group(1)) > 23 or
            int(match.group(2)) > 59):
        daily_time = DEFAULT_DAILY_SCAN_TIME

    return {
        'mode': mode,
        'interval_hours': interval_hours,
        'daily_time': daily_time,
    }


def _parse_utc_timestamp(value) -> Optional[datetime]:
    try:
        parsed = datetime.fromisoformat(str(value or ''))
    except (TypeError, ValueError):
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _plan_next_scan(
        cfg: dict,
        *,
        now_utc: Optional[datetime] = None,
        now_local: Optional[datetime] = None) -> ScanSchedulePlan:
    now_utc = now_utc or datetime.now(timezone.utc)
    if now_utc.tzinfo is None:
        now_utc = now_utc.replace(tzinfo=timezone.utc)
    else:
        now_utc = now_utc.astimezone(timezone.utc)
    now_local = now_local or datetime.now().astimezone()
    if now_local.tzinfo is None:
        now_local = now_local.astimezone()

    schedule = _normalize_scan_schedule(cfg.get('scan_schedule'))
    if schedule['mode'] == 'interval':
        last_check = _parse_utc_timestamp(cfg.get('last_check_iso'))
        if last_check is None:
            return ScanSchedulePlan(True, 0, now_local)
        target_utc = last_check + timedelta(
            hours=schedule['interval_hours'])
        delay = max(0.0, (target_utc - now_utc).total_seconds())
        return ScanSchedulePlan(
            delay <= 0,
            delay,
            target_utc.astimezone(now_local.tzinfo),
        )

    hour, minute = map(int, schedule['daily_time'].split(':'))
    today_target = now_local.replace(
        hour=hour, minute=minute, second=0, microsecond=0)
    today_slot = (
        f'daily|{schedule["daily_time"]}|{now_local.date().isoformat()}')
    if cfg.get('last_daily_slot') == today_slot:
        target = today_target + timedelta(days=1)
        slot = (
            f'daily|{schedule["daily_time"]}|{target.date().isoformat()}')
        return ScanSchedulePlan(
            False, max(0.0, (target - now_local).total_seconds()),
            target, slot)
    if now_local >= today_target:
        return ScanSchedulePlan(True, 0, today_target, today_slot)
    return ScanSchedulePlan(
        False, max(0.0, (today_target - now_local).total_seconds()),
        today_target, today_slot)


def _initial_window_size(
        work_width: int, work_height: int) -> tuple[int, int]:
    horizontal_margin = 24
    vertical_margin = 40 if work_height >= 600 else 24
    width = min(DEFAULT_WINDOW_WIDTH, max(
        320, int(work_width) - horizontal_margin))
    height = min(DEFAULT_WINDOW_HEIGHT, max(
        320, int(work_height) - vertical_margin))
    return width, height


def _settings_viewport_height(window_height: int | float) -> int:
    """Keep advanced settings usable without pushing the main controls away."""
    height = int(window_height)
    reserved = 300 if height < 560 else 270
    return max(104, min(720, height - reserved))


def _logical_work_area(window) -> tuple[int, int]:
    try:
        scaling = max(float(window._get_window_scaling()), 1.0)
    except Exception:
        scaling = 1.0
    if os.name == 'nt':
        class _RECT(ctypes.Structure):
            _fields_ = [
                ('left', ctypes.c_long),
                ('top', ctypes.c_long),
                ('right', ctypes.c_long),
                ('bottom', ctypes.c_long),
            ]

        rect = _RECT()
        try:
            if ctypes.windll.user32.SystemParametersInfoW(
                    0x0030, 0, ctypes.byref(rect), 0):
                return (
                    max(1, round((rect.right - rect.left) / scaling)),
                    max(1, round((rect.bottom - rect.top) / scaling)),
                )
        except Exception:
            pass
    return (
        max(1, round(window.winfo_screenwidth() / scaling)),
        max(1, round(window.winfo_screenheight() / scaling)),
    )

# ── Site / category registry ────────────────────────────────────────
# The grouped stable-ID registry lives in smalltool_categories.py.

if getattr(sys, 'frozen', False):
    APP_DIR = os.path.dirname(sys.executable)
else:
    APP_DIR = os.path.dirname(os.path.abspath(__file__))


def _default_output_folder() -> str:
    """Portable fallback used when the user has not selected a folder."""
    return os.path.join(APP_DIR, 'tmp')


def _months_before(base_date: date, months: int) -> date:
    """Return a calendar-month offset, clamping to the target month's last day."""
    if months < 0:
        raise ValueError('months must be non-negative')
    month_index = base_date.year * 12 + base_date.month - 1 - months
    year, month_zero = divmod(month_index, 12)
    month = month_zero + 1
    day = min(base_date.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def _missav_video_code(video: dict) -> str:
    candidate = dict(video)
    candidate['_site'] = 'MissAV'
    return video_code(candidate)


def _missav_video_version(video: dict) -> str:
    candidate = dict(video)
    candidate['_site'] = 'MissAV'
    versions = video_versions(candidate)
    if 'chinese-subtitle' in versions:
        return 'chinese-subtitle'
    if 'uncensored' in versions:
        return 'uncensored'
    return 'standard'


def _dedupe_missav_candidates(
        videos: list[dict],
        preference: str = DEFAULT_VERSION_PREFERENCE):
    """Backward-compatible wrapper for older tests and integrations."""
    return dedupe_video_candidates(videos, preference)


def _fallback_state_dir() -> str:
    product_root = product_paths.product_data_dir()
    current = product_root / 'watch'
    # product_data_dir() first imports the old v2 tree as "smalltool".  Copy
    # that state into its v3 name without deleting the original recovery copy.
    product_paths.migrate_directory(product_root / 'smalltool', current)
    return str(current)


def _state_dir_is_readable(path: str) -> bool:
    try:
        return os.path.isdir(path) and os.access(path, os.R_OK)
    except Exception:
        return False


def _state_dir_is_writable(path: str) -> bool:
    probe = os.path.join(path, f'.write_test_{os.getpid()}')
    try:
        os.makedirs(path, exist_ok=True)
        with open(probe, 'w', encoding='utf-8') as f:
            f.write('ok')
        os.remove(probe)
        return True
    except Exception:
        try:
            if os.path.exists(probe):
                os.remove(probe)
        except Exception:
            pass
        return False


def _select_state_dir() -> str:
    portable = str(product_paths.select_portable_state_dir(APP_DIR))
    try:
        if _state_dir_is_readable(portable):
            return portable
        if _state_dir_is_writable(portable):
            return portable
    except Exception:
        pass
    try:
        return _fallback_state_dir()
    except Exception:
        return portable


STATE_DIR = _select_state_dir()
CONFIG_PATH = os.path.join(STATE_DIR, 'config.json')
SEEN_PATH = os.path.join(STATE_DIR, 'seen.json')
_VALID_RESOLUTION_PREFS = {'highest', 'lowest', '1080', '720', '480', '360'}


def _normalize_version_pref(cfg: dict) -> str:
    value = cfg.get(
        'version_preference', cfg.get('missav_version_preference'))
    return normalize_version_preference(value)


def _targets_for_scan(targets: list[dict], version_preference: str) -> list[dict]:
    """Fold role choices into one recent-feed pass; a full feed takes precedence."""
    expanded = []
    role_ids = {f'role:{slug}': slug for slug in ROLE_TERMS}
    missav_ids = [t.get('id') for t in targets if t.get('site') == 'MissAV']
    role_slugs = tuple(dict.fromkeys(role_ids[i] for i in missav_ids
                                     if isinstance(i, str) and i in role_ids))
    roles_emitted = False
    for target in targets:
        target_id = str(target.get('id') or '')
        if target.get('site') == 'MissAV' and target_id in role_ids:
            if not roles_emitted and 'feed:latest' not in missav_ids:
                expanded.append({**target, '_role_slugs': role_slugs})
                roles_emitted = True
            continue
        if (target.get('site') == 'MissAV' and
                version_preference == 'chinese-subtitle' and
                target_id.startswith(('genres:', 'makers:', 'provider:'))):
            preferred = dict(target)
            preferred['_missav_filter'] = 'chinese-subtitle'
            expanded.append(preferred)
        expanded.append(target)
    return expanded

# ── Persistence ──────────────────────────────────────────────────────
_CONFIG_LOCK = threading.RLock()


def _ensure_state_dir() -> None:
    try:
        os.makedirs(STATE_DIR, exist_ok=True)
    except Exception:
        pass


def _atomic_write(path: str, text: str) -> None:
    tmp = f'{path}.{os.getpid()}.{threading.get_ident()}.tmp'
    try:
        with open(tmp, 'w', encoding='utf-8') as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        try:
            if os.path.exists(tmp):
                os.remove(tmp)
        except OSError:
            pass


def _default_config() -> dict:
    return {
        'output_folder': _default_output_folder(),
        'baseline_date': DEFAULT_BASELINE_DATE,
        # Optional per-site overrides.  Missing fields inherit the two global
        # values above so existing configurations keep their exact behaviour.
        'site_settings': {},
        'version_preference': DEFAULT_VERSION_PREFERENCE,
        'subtitle_mode': 'none',
        'huangguo_collection': False,
        'scan_schedule': _normalize_scan_schedule(None),
        'first_run_done': False,
        # list of {"site": "JableTV", "id": "category:chinese-subtitle", ...}
        'selected_targets': [],
    }


def _valid_baseline_date(value) -> bool:
    try:
        datetime.strptime(str(value or '').strip(), '%Y-%m-%d')
    except (TypeError, ValueError):
        return False
    return True


def _normalize_site_settings(value) -> dict:
    if not isinstance(value, dict):
        return {}
    normalized = {}
    for site_name, raw in value.items():
        if site_name not in SITES or not isinstance(raw, dict):
            continue
        item = {}
        folder = str(raw.get('output_folder') or '').strip()
        if folder:
            item['output_folder'] = folder
        baseline = str(raw.get('baseline_date') or '').strip()
        if _valid_baseline_date(baseline):
            item['baseline_date'] = baseline
        if item:
            normalized[site_name] = item
    return normalized


def _resolve_site_settings(cfg: dict, site_name: str) -> dict:
    global_folder = (
        str(cfg.get('output_folder') or '').strip() or
        _default_output_folder()
    )
    global_date = str(cfg.get('baseline_date') or '').strip()
    if not _valid_baseline_date(global_date):
        global_date = DEFAULT_BASELINE_DATE
    site_settings = _normalize_site_settings(cfg.get('site_settings'))
    override = site_settings.get(site_name, {})
    return {
        'output_folder': override.get('output_folder', global_folder),
        'baseline_date': override.get('baseline_date', global_date),
    }


def _normalize_loaded_config(cfg: dict) -> dict:
    if not str(cfg.get('output_folder') or '').strip():
        cfg['output_folder'] = _default_output_folder()
    if not _valid_baseline_date(cfg.get('baseline_date')):
        cfg['baseline_date'] = DEFAULT_BASELINE_DATE
    cfg['site_settings'] = _normalize_site_settings(
        cfg.get('site_settings'))
    cfg['version_preference'] = _normalize_version_pref(cfg)
    cfg['subtitle_mode'] = normalize_subtitle_mode(
        cfg.get('subtitle_mode'))
    cfg['huangguo_collection'] = cfg.get('huangguo_collection') is True
    cfg['scan_schedule'] = _normalize_scan_schedule(
        cfg.get('scan_schedule'))
    cfg.pop('missav_version_preference', None)
    return cfg


_CONFIG_SCHEMA = (
    'CREATE TABLE IF NOT EXISTS watcher_config ('
    'id INTEGER PRIMARY KEY CHECK (id = 1), payload TEXT NOT NULL)'
)
_SEEN_SCHEMA = (
    'CREATE TABLE IF NOT EXISTS watcher_seen ('
    'key TEXT PRIMARY KEY, value TEXT NOT NULL)'
)


def _write_config_db(cfg: dict) -> None:
    conn = None
    try:
        with state_db.WRITE_LOCK:
            conn = state_db.connect(state_db.db_path_for(CONFIG_PATH))
            with conn:
                conn.execute(_CONFIG_SCHEMA)
                conn.execute(
                    'INSERT INTO watcher_config(id, payload) VALUES (1, ?) '
                    'ON CONFLICT(id) DO UPDATE SET payload = excluded.payload',
                    (json.dumps(cfg, ensure_ascii=False),),
                )
    finally:
        state_db.close_quietly(conn)


def _load_config_unlocked() -> dict:
    _ensure_state_dir()
    db_path = state_db.db_path_for(CONFIG_PATH)
    if os.path.exists(db_path):
        conn = None
        row = None
        try:
            conn = state_db.connect(db_path)
            row = conn.execute(
                'SELECT payload FROM watcher_config WHERE id = 1').fetchone()
        except Exception:
            row = None
        finally:
            state_db.close_quietly(conn)
        if row is not None:
            try:
                cfg = json.loads(row[0])
                if isinstance(cfg, dict):
                    return _normalize_loaded_config(cfg)
            except Exception:
                pass
    # Legacy JSON file (pre-SQLite state directory) is a migration source.
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
                cfg = json.load(f)
            if isinstance(cfg, dict):
                return _normalize_loaded_config(cfg)
        except Exception:
            pass
    return _default_config()


def load_config() -> dict:
    with _CONFIG_LOCK:
        return _load_config_unlocked()


def save_config(cfg: dict) -> None:
    with _CONFIG_LOCK:
        _ensure_state_dir()
        normalized = _normalize_loaded_config(dict(cfg))
        _write_config_db(normalized)


def update_config(patch: dict, *, remove: tuple[str, ...] = ()) -> dict:
    """Atomically merge preferences/runtime state without stale overwrites."""
    with _CONFIG_LOCK:
        cfg = _load_config_unlocked()
        cfg.update(dict(patch))
        for key in remove:
            cfg.pop(key, None)
        cfg = _normalize_loaded_config(cfg)
        _write_config_db(cfg)
        return cfg


def _normalize_resolution_pref(cfg: dict) -> str:
    pref = cfg.get('resolution')
    if isinstance(pref, str):
        pref = pref.strip().lower()
        if pref in _VALID_RESOLUTION_PREFS:
            return pref
    if 'resolution' not in cfg:
        return 'lowest' if cfg.get('prefer_lowest_res', False) else 'highest'
    return 'highest'


def load_seen() -> dict:
    _ensure_state_dir()
    db_path = state_db.db_path_for(SEEN_PATH)
    if os.path.exists(db_path):
        conn = None
        rows = None
        try:
            conn = state_db.connect(db_path)
            rows = conn.execute(
                'SELECT key, value FROM watcher_seen').fetchall()
        except Exception:
            rows = None
        finally:
            state_db.close_quietly(conn)
        if rows is not None:
            seen = {}
            for key, value in rows:
                try:
                    seen[key] = json.loads(value)
                except Exception:
                    continue
            return seen
    # Legacy JSON file (pre-SQLite state directory) is a migration source.
    if os.path.exists(SEEN_PATH):
        try:
            with open(SEEN_PATH, 'r', encoding='utf-8') as f:
                seen = json.load(f)
            return seen if isinstance(seen, dict) else {}
        except Exception:
            pass
    return {}


def save_seen(seen: dict) -> None:
    _ensure_state_dir()
    conn = None
    try:
        with state_db.WRITE_LOCK:
            conn = state_db.connect(state_db.db_path_for(SEEN_PATH))
            with conn:
                conn.execute(_SEEN_SCHEMA)
                conn.execute('DELETE FROM watcher_seen')
                conn.executemany(
                    'INSERT INTO watcher_seen(key, value) VALUES (?, ?)',
                    [(str(key), json.dumps(value, ensure_ascii=False))
                     for key, value in dict(seen or {}).items()],
                )
    finally:
        state_db.close_quietly(conn)


# ── Downloader core ──────────────────────────────────────────────────
class SmallToolWorker:
    """Background worker that scans selected site/category combos and downloads new videos."""

    def __init__(self, log_fn, status_fn=None):
        self._log = log_fn
        self._status = status_fn
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._control = threading.Condition(threading.RLock())
        self._run_generation = 0
        self._thread_local = threading.local()
        self._mode: Optional[str] = None
        self._scan_active = False
        self._manual_requested = False
        self._schedule_revision = 0
        self._seen = load_seen()
        self._seen_lock = threading.Lock()
        self._progress = None  # (done, total, speed_bps, title) or None
        self._progress_lock = threading.Lock()
        self._scan_state = None  # (site, category, page, eligible_count) or None
        self._scan_state_lock = threading.Lock()
        self._scan_lock = threading.Lock()
        self._active_site = None
        self._active_site_lock = threading.Lock()
        self._subtitle_mode = 'none'

    def _set_status(self, key: str, color: str = TEXT_DIM):
        if not self._status:
            return
        generation = getattr(self._thread_local, 'generation', None)
        with self._control:
            if (generation is not None and
                    generation != self._run_generation):
                return
        try:
            self._status(key, color, generation)
        except TypeError:
            # Backward compatibility for integrations using the former
            # two-argument callback.
            self._status(key, color)

    def get_progress(self):
        with self._progress_lock:
            return self._progress

    def get_scan_state(self):
        with self._scan_state_lock:
            return self._scan_state

    def _set_scan_state(self, site=None, category='', page=0, eligible_count=0):
        with self._scan_state_lock:
            self._scan_state = (
                (site, category, page, eligible_count) if site else None)

    def _halt_for_storage_error(self, error):
        # Keep the current video pending and preserve validated segment files.
        # A damaged/full destination requires an explicit user retry, never a
        # scheduled retry that could repeatedly write to the failing device.
        self._log(f'[STORAGE-ERR] {error}')
        with self._control:
            self._stop.set()
            self._manual_requested = False
            self._control.notify_all()
        self._set_status('st_storage_failed', ERROR_C)

    @property
    def run_generation(self) -> int:
        with self._control:
            return self._run_generation

    def _start(self, mode: str) -> bool:
        with self._control:
            if ((self._thread and self._thread.is_alive()) or
                    self._scan_lock.locked()):
                return False
            self._stop.clear()
            self._manual_requested = False
            self._run_generation += 1
            generation = self._run_generation
            self._mode = mode
            target = self._run if mode == 'monitor' else self._run_once
            self._thread = threading.Thread(
                target=target, args=(generation,), daemon=True)
            thread = self._thread
        thread.start()
        return True

    def start_monitoring(self) -> bool:
        return self._start('monitor')

    def start_once(self) -> bool:
        return self._start('once')

    def start(self):
        """Backward-compatible alias for continuous monitoring."""
        return self.start_monitoring()

    def stop(self):
        with self._control:
            self._stop.set()
            self._manual_requested = False
            # Invalidate callbacks already queued by the old run.
            self._run_generation += 1
            self._control.notify_all()
        self._set_scan_state()

    def cancel_active_download(self):
        with self._active_site_lock:
            site_obj = self._active_site
        if site_obj and hasattr(site_obj, 'cancel_download'):
            try:
                site_obj.cancel_download(cleanup=False)
            except Exception:
                pass

    def is_running(self) -> bool:
        with self._control:
            return self._thread is not None and self._thread.is_alive()

    def is_monitoring(self) -> bool:
        with self._control:
            return (
                self._mode == 'monitor' and self._thread is not None and
                self._thread.is_alive())

    def is_scanning(self) -> bool:
        with self._control:
            return self._scan_active

    def wait_until_stopped(self, timeout: Optional[float] = None) -> bool:
        with self._control:
            thread = self._thread
        if thread is not None and thread is not threading.current_thread():
            thread.join(timeout=timeout)
        return thread is None or not thread.is_alive()

    def request_scan_now(self) -> str:
        with self._control:
            if self._thread is not None and self._thread.is_alive():
                if self._scan_active:
                    return 'running'
            if (self._mode != 'monitor' or self._thread is None or
                    not self._thread.is_alive()):
                return 'stopped'
            self._manual_requested = True
            self._control.notify_all()
            return 'queued'

    def notify_schedule_changed(self):
        with self._control:
            self._schedule_revision += 1
            self._control.notify_all()

    def _finish_run(self):
        with self._control:
            self._scan_active = False
            if self._thread is threading.current_thread():
                self._mode = None
            self._control.notify_all()

    def _wait_for_control(
            self, delay_seconds: float, generation: int,
            schedule_revision: int):
        with self._control:
            self._control.wait_for(
                lambda: (
                    self._stop.is_set()
                    or generation != self._run_generation
                    or self._manual_requested
                    or schedule_revision != self._schedule_revision
                ),
                timeout=max(0.01, min(float(delay_seconds), 60.0)),
            )

    def _perform_scan(self, generation: int) -> bool:
        with self._control:
            if (self._stop.is_set() or
                    generation != self._run_generation):
                return False
            self._scan_active = True
        try:
            # Always load immediately before the scan. Preferences may have
            # changed while the monitor was waiting.
            cfg = load_config()
            self._thread_local.config_loader = load_config
            try:
                # Keep the historical one-argument call contract so existing
                # integrations that replace this private scan hook continue to
                # work. The real implementation reads the thread-local loader.
                scan_ok = self._scan_and_download(cfg)
            finally:
                self._thread_local.config_loader = None
            if scan_ok and not self._stop.is_set():
                self._record_scan_success(cfg)
            return scan_ok
        finally:
            with self._control:
                self._scan_active = False
                self._control.notify_all()

    def _record_scan_success(
            self,
            cfg: dict,
            *,
            now_utc: Optional[datetime] = None,
            now_local: Optional[datetime] = None):
        now_utc = now_utc or datetime.now(timezone.utc)
        if now_utc.tzinfo is None:
            now_utc = now_utc.replace(tzinfo=timezone.utc)
        else:
            now_utc = now_utc.astimezone(timezone.utc)
        now_local = now_local or datetime.now().astimezone()
        if now_local.tzinfo is None:
            now_local = now_local.astimezone()

        latest = load_config()
        schedule = _normalize_scan_schedule(latest.get('scan_schedule'))
        patch = {
            'first_run_done': True,
            'last_check_iso': now_utc.isoformat(),
        }
        if schedule['mode'] == 'daily':
            hour, minute = map(int, schedule['daily_time'].split(':'))
            target = now_local.replace(
                hour=hour, minute=minute, second=0, microsecond=0)
            if now_local >= target:
                patch['last_daily_slot'] = (
                    f'daily|{schedule["daily_time"]}|'
                    f'{now_local.date().isoformat()}')
        update_config(patch)
        cfg.update(patch)

    # ── Main loop ────────────────────────────────────────────────────
    def _run_once(self, generation: int):
        self._thread_local.generation = generation
        try:
            scan_ok = self._perform_scan(generation)
            if (not self._stop.is_set() and
                    generation == self.run_generation):
                self._set_status(
                    'st_idle' if scan_ok else 'st_detect_failed',
                    TEXT_DIM if scan_ok else WARNING)
        except Exception as e:
            self._log(f'[ERROR] scan failed: {e}')
            self._set_status('st_detect_failed', WARNING)
        finally:
            self._finish_run()

    def _run(self, generation: int):
        self._thread_local.generation = generation
        self._log(T('st_worker_started'))
        retry_deadline = None
        try:
            while not self._stop.is_set():
                with self._control:
                    if generation != self._run_generation:
                        break
                    manual = self._manual_requested
                    self._manual_requested = False
                    schedule_revision = self._schedule_revision

                due = manual
                delay = 0.0
                if not due and retry_deadline is not None:
                    delay = max(0.0, retry_deadline - time.monotonic())
                    due = delay <= 0
                elif not due:
                    plan = _plan_next_scan(load_config())
                    due = plan.due
                    delay = plan.delay_seconds

                if not due:
                    self._set_status('st_waiting_schedule', SUCCESS)
                    self._wait_for_control(
                        delay, generation, schedule_revision)
                    continue

                try:
                    scan_ok = self._perform_scan(generation)
                except Exception as e:
                    scan_ok = False
                    self._log(f'[ERROR] scan failed: {e}')
                if (self._stop.is_set() or
                        generation != self.run_generation):
                    break
                if scan_ok:
                    retry_deadline = None
                    self._set_status('st_running', SUCCESS)
                else:
                    retry_deadline = (
                        time.monotonic() + SCAN_RETRY_BACKOFF_SEC)
                    self._set_status('st_detect_failed', WARNING)
        finally:
            self._log(T('st_worker_stopped'))
            self._finish_run()

    # Chinese numerals → int
    _CN_NUMS = {
        '一': 1, '二': 2, '兩': 2, '三': 3, '四': 4, '五': 5,
        '六': 6, '七': 7, '八': 8, '九': 9, '十': 10,
    }

    @classmethod
    def _parse_cn_number(cls, s: str) -> Optional[int]:
        if not s:
            return None
        if '十' in s:
            parts = s.split('十')
            left = parts[0]
            right = parts[1] if len(parts) > 1 else ''
            tens = cls._CN_NUMS.get(left, 1) if left else 1
            ones = cls._CN_NUMS.get(right, 0) if right else 0
            return tens * 10 + ones
        if len(s) == 1 and s in cls._CN_NUMS:
            return cls._CN_NUMS[s]
        return None

    @classmethod
    def _parse_relative_date(cls, rel_text: str, now: Optional[datetime] = None) -> Optional[datetime]:
        if not rel_text:
            return None
        if now is None:
            now = datetime.now(timezone.utc)
        text = rel_text.strip()

        def _apply_delta(n: int, unit: str) -> Optional[datetime]:
            if unit in ('秒', 'second'):
                delta = timedelta(seconds=n)
            elif unit in ('分鐘', '分', 'minute'):
                delta = timedelta(minutes=n)
            elif unit in ('小時', '時間', 'hour'):
                delta = timedelta(hours=n)
            elif unit in ('天', '日', 'day'):
                delta = timedelta(days=n)
            elif unit in ('星期', '週', '周', '週間', 'week'):
                delta = timedelta(weeks=n)
            elif unit in ('月', '個月', 'ヶ月', 'か月', 'カ月', 'month'):
                delta = timedelta(days=n * 30)
            elif unit in ('年', '個年', 'year'):
                delta = timedelta(days=n * 365)
            else:
                return None
            return now - delta

        m = re.match(
            r'\s*(\d+|[一二兩三四五六七八九十]+)'
            r'\s*(個)?\s*'
            r'(分鐘|小時|天|星期|週|周|個?月|個?年)\s*前',
            text,
        )
        if m:
            num_raw = m.group(1)
            if num_raw.isdigit():
                n = int(num_raw)
            else:
                n = cls._parse_cn_number(num_raw)
                if n is None:
                    return None
            return _apply_delta(n, m.group(3))

        low = text.lower()
        if low in ('just now', 'today'):
            return now
        if low == 'yesterday':
            return now - timedelta(days=1)
        if low == 'a minute ago':
            return now - timedelta(minutes=1)
        if low == 'an hour ago':
            return now - timedelta(hours=1)
        m = re.match(
            r'\s*(\d+)\s*'
            r'(second|minute|hour|day|week|month|year)s?\s+ago',
            low,
            re.I,
        )
        if m:
            return _apply_delta(int(m.group(1)), m.group(2).lower())

        if text == '今日':
            return now
        if text == '昨日':
            return now - timedelta(days=1)
        m = re.match(r'\s*(\d+)\s*(秒|分|時間|週間|日|ヶ月|か月|カ月|年)\s*前', text)
        if m:
            return _apply_delta(int(m.group(1)), m.group(2))
        return None

    def _fetch_video_date(self, vurl: str) -> tuple[Optional[datetime], str]:
        """Fetch a video detail page and extract its post datetime (JableTV only)."""
        if cloudscraper is None or BeautifulSoup is None:
            return (None, '')
        try:
            scraper = JableTVBrowser._get_scraper()
            def _validate(resp):
                s = BeautifulSoup(resp.content, 'html.parser')
                return bool(s.find(class_='info-header'))
            r, host, reason = fetch_with_mirrors(scraper, vurl, 'jable', _validate, timeout=30)
            if reason == 'blocked':
                return (None, 'BLOCKED')
            if reason != 'ok':
                return (None, '')
            soup = BeautifulSoup(r.content, 'html.parser')
            info = soup.find(class_='info-header')
            if not info:
                return (None, '')
            span = info.find('span', class_='mr-3')
            if not span:
                return (None, '')
            rel_text = span.get_text(strip=True)
            return (self._parse_relative_date(rel_text), rel_text)
        except Exception as e:
            return (None, f'ERR:{type(e).__name__}')

    def _fetch_missav_video_date(self, vurl: str) -> tuple[Optional[datetime], str]:
        """Fetch a MissAV video page and extract its release date."""
        if BeautifulSoup is None:
            return (None, '')
        try:
            scraper = MissAVBrowser._get_scraper()
            def _validate(resp):
                s = BeautifulSoup(resp.content, 'html.parser')
                page_text = s.get_text(' ', strip=True)
                return bool(re.search(r'(発売日|發售日|配信開始日|Release\s*Date|上架日期|更新)', page_text, re.I) or
                            s.find('meta', property='og:title') or 'og:title' in resp.text)
            r, host, reason = fetch_with_mirrors(scraper, vurl, 'missav', _validate, timeout=30)
            if reason == 'blocked':
                return (None, 'BLOCKED')
            if reason != 'ok':
                return (None, '')

            soup = BeautifulSoup(r.content, 'html.parser')
            page_text = soup.get_text(' ', strip=True)

            # Method 1: date near known keywords (発売日, Release Date, etc.)
            for pat in [
                r'(?:発売日|發售日|配信開始日|Release\s*Date|上架日期|更新)\s*[:：]?\s*(\d{4})[/-](\d{1,2})[/-](\d{1,2})',
                r'(\d{4})[/-](\d{1,2})[/-](\d{1,2})\s*(?:発売|release|上架)',
            ]:
                m = re.search(pat, page_text, re.I)
                if m:
                    y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
                    if 2000 <= y <= 2099 and 1 <= mo <= 12 and 1 <= d <= 31:
                        return (datetime(y, mo, d, tzinfo=timezone.utc),
                                f'{y}-{mo:02d}-{d:02d}')

            # Method 2: meta tags (og / video release_date)
            for meta in soup.find_all('meta'):
                prop = (meta.get('property') or meta.get('name') or '').lower()
                if any(k in prop for k in ('release', 'date', 'published')):
                    m = re.match(r'(\d{4})-(\d{2})-(\d{2})', meta.get('content', ''))
                    if m:
                        return (datetime(int(m.group(1)), int(m.group(2)),
                                         int(m.group(3)), tzinfo=timezone.utc),
                                m.group(0))

            # Method 3: <time> element
            time_el = soup.find('time', attrs={'datetime': True})
            if time_el:
                m = re.match(r'(\d{4})-(\d{2})-(\d{2})', time_el['datetime'])
                if m:
                    return (datetime(int(m.group(1)), int(m.group(2)),
                                     int(m.group(3)), tzinfo=timezone.utc),
                            m.group(0))

            return (None, '')
        except Exception as e:
            return (None, f'ERR:{type(e).__name__}')

    def _fetch_hanime1_video_date(self, vurl: str) -> tuple[Optional[datetime], str]:
        """Confirm a Hanime1 date when a compact genre card omits it."""
        try:
            date_text = SITES['Hanime1']['browser'].fetch_video_date(vurl)
            if not date_text:
                return (None, '')
            parsed = datetime.strptime(date_text, '%Y-%m-%d').replace(
                tzinfo=timezone.utc)
            return (parsed, date_text)
        except Exception as exc:
            return (None, f'ERR:{type(exc).__name__}')

    @staticmethod
    def _parse_huangguo_listing_date(value: str) -> Optional[datetime]:
        if not isinstance(value, str):
            return None
        try:
            return datetime.strptime((value or '').strip(), '%Y-%m-%d').replace(
                tzinfo=timezone.utc)
        except (TypeError, ValueError):
            return None

    def _fetch_huangguo_video_date(self, vurl: str) -> tuple[Optional[datetime], str]:
        """Never infer a series/episode date from its title or numeric URL."""
        try:
            date_text = SITES['Huangguo']['browser'].fetch_video_date(
                vurl, cancel_check=self._stop.is_set)
            return self._parse_huangguo_listing_date(date_text), date_text
        except CancelledError:
            raise
        except Exception as exc:
            return None, f'ERR:{type(exc).__name__}'

    @staticmethod
    def _parse_supjav_listing_date(value: str) -> Optional[datetime]:
        try:
            return datetime.strptime((value or '').strip(), '%Y/%m/%d').replace(
                tzinfo=timezone.utc)
        except (TypeError, ValueError):
            return None

    def _fetch_page_for_site(self, site_name: str, url: str) -> list:
        """Fetch a listing page using the appropriate browser for the site."""
        browser = SITES[site_name]['browser']
        # The scan loop distinguishes a real empty page from a failed request.
        # Converting failures to [] would incorrectly complete the first scan.
        if site_name == 'Huangguo':
            return browser.fetch_page(url, cancel_check=self._stop.is_set)
        return browser.fetch_page(url)

    def _category_fetch_url(self, site_name: str, cat_name: str, cat_url: str) -> str:
        if site_name == 'MissAV':
            lang = T('missav_lang')
            if lang:
                # Insert the language segment after /dm{N}/ (same scheme as MissAVBrowser),
                # independent of localized display names.
                new_url = re.sub(r'(/dm\d+/)', rf'\1{lang}/', cat_url)
                return new_url
            return cat_url
        if site_name == 'SupJav':
            return SupJavBrowser._with_lang(cat_url, T('supjav_lang'))
        # JableTV does not expose language-specific listing variants.
        return cat_url

    def _build_page_url(self, site_name: str, base_url: str, page: int) -> str:
        """Build paginated URL for the given site."""
        if page <= 1:
            return base_url
        if site_name == 'JableTV':
            # JableTV uses ?sort_by=post_date&from=N
            if '?' in base_url:
                return f'{base_url}&from={page}'
            return f'{base_url}?from={page}'
        return SITES[site_name]['browser'].page_url(base_url, page)

    def _scan_and_download(self, cfg: dict, *, config_loader=None):
        if not self._scan_lock.acquire(blocking=False):
            self._log(f'[WAIT] {T("st_scan_running")}')
            return False
        if config_loader is None:
            config_loader = getattr(
                self._thread_local, 'config_loader', None)
        try:
            return self._scan_and_download_locked(
                cfg, config_loader=config_loader)
        except StorageWriteError as exc:
            self._halt_for_storage_error(exc)
            return False
        finally:
            self._set_scan_state()
            self._scan_lock.release()

    def _scan_and_download_locked(self, cfg: dict, *, config_loader=None):
        dest = str(cfg.get('output_folder') or '').strip() or _default_output_folder()
        cfg['output_folder'] = dest
        if not _valid_baseline_date(cfg.get('baseline_date')):
            cfg['baseline_date'] = DEFAULT_BASELINE_DATE
        cfg['site_settings'] = _normalize_site_settings(
            cfg.get('site_settings'))
        version_preference = _normalize_version_pref(cfg)
        cfg['version_preference'] = version_preference
        subtitle_mode = normalize_subtitle_mode(cfg.get('subtitle_mode'))
        cfg['subtitle_mode'] = subtitle_mode
        self._subtitle_mode = subtitle_mode
        collection_mode = cfg.get('huangguo_collection') is True
        collection_resolution = _normalize_resolution_pref(cfg)
        cfg.pop('missav_version_preference', None)
        targets = cfg.get('selected_targets', [])
        if not targets:
            self._log(f'[WAIT] {T("st_no_targets_selected")}')
            return True

        site_runtime = {
            site_name: _resolve_site_settings(cfg, site_name)
            for site_name in {
                target.get('site') for target in targets
                if target.get('site') in SITES
            }
        }
        for settings in site_runtime.values():
            try:
                os.makedirs(settings['output_folder'], exist_ok=True)
            except OSError as exc:
                raise StorageWriteError(settings['output_folder'], exc) from exc

        first_run = not cfg.get('first_run_done', False)
        is_jable_site = any(t['site'] == 'JableTV' for t in targets)

        self._set_status('st_scanning', ACCENT)
        date_summary = ', '.join(
            f'{site_name} {settings["baseline_date"]}'
            for site_name, settings in site_runtime.items()
        )
        self._log(f'{"First run" if first_run else "Daily check"} — '
                  f'{len(targets)} target(s), baseline {date_summary}')

        all_new_videos = []
        scan_blocked = False
        scan_failed = False
        scan_had_success = False
        legacy_sources_by_site = {name: set() for name in site_runtime}
        with self._seen_lock:
            for url, entry in self._seen.items():
                if (isinstance(entry, dict) and entry.get('skipped') is True
                        and not entry.get('reason')):
                    pending = legacy_sources_by_site.get(site_from_url(url))
                    if pending is not None:
                        pending.add(url)

        for target in _targets_for_scan(targets, version_preference):
            if self._stop.is_set():
                return False
            site_name = target['site']
            if site_name not in SITES:
                self._log(f'[WARN] site not found: {site_name}')
                continue
            settings = site_runtime[site_name]
            baseline_str = settings['baseline_date']
            baseline_dt = datetime.strptime(
                baseline_str, '%Y-%m-%d').replace(tzinfo=timezone.utc)
            site_dest = settings['output_folder']
            cat = find_target(site_name, target.get('id'), target.get('category'))
            if not cat:
                cat_name = target.get('category') or target.get('id') or '?'
                self._log(f'[WARN] category not found: {site_name}/{cat_name}')
                continue
            cat_name = target_label(cat)
            cat_url = cat['url']
            role_slugs = ()
            if site_name == 'MissAV' and cat.get('role_slug'):
                role_slugs = target.get('_role_slugs') or (cat['role_slug'],)
                cat_name = T('st_missav_title_roles') + ': ' + ', '.join(
                    target_label(find_target('MissAV', f'role:{slug}')) for slug in role_slugs)

            self._log(f'── {site_name} / {cat_name} ──')

            base_url = self._category_fetch_url(site_name, cat_name, cat_url)
            preferred_filter = target.get('_missav_filter')
            if preferred_filter:
                sep = '&' if '?' in base_url else '?'
                base_url = f'{base_url}{sep}filters={preferred_filter}'
                cat_name = f'{cat_name} · {T("st_pref_chinese")}'
            if site_name == 'JableTV' and 'sort_by=' not in base_url:
                sep = '&' if '?' in base_url else '?'
                base_url = f'{base_url}{sep}sort_by=post_date'

            max_pages = MAX_SCAN_PAGES if first_run else DAILY_SCAN_PAGES
            if role_slugs:
                # A rare role may never match. Do not walk the provider's entire
                # catalogue or issue a detail request for every unrelated card.
                max_pages = min(10, max_pages) if max_pages is not None else 10
            reached_baseline = False
            consecutive_skips = 0
            skipped_series = set()
            listing_fingerprints = set()
            # A successful first page must not hide legacy false-skips on
            # later pages. Only the affected site needs this recovery scan;
            # normal all-seen stopping resumes once its candidates are found.
            legacy_source_urls = legacy_sources_by_site[site_name]

            pages = count(1) if max_pages is None else range(1, max_pages + 1)
            for page in pages:
                if self._stop.is_set():
                    return False
                if reached_baseline:
                    break
                if page > 1 and self._stop.wait(PER_LISTING_FETCH_DELAY_SEC):
                    return False

                page_url = self._build_page_url(site_name, base_url, page)
                self._set_scan_state(
                    site_name, cat_name, page, len(all_new_videos))
                self._log(f'  Page {page}: {page_url}')
                try:
                    videos = self._fetch_page_for_site(site_name, page_url)
                    has_next = getattr(videos, 'has_next', True)
                    if site_name == 'Huangguo' and collection_mode:
                        # Group the full public episode set BEFORE per-episode
                        # history/date filtering. Old EP1 history is not a
                        # completed collection and must not suppress conversion.
                        videos = group_collection_rows(videos)
                except CancelledError:
                    return False
                except MirrorsBlockedError:
                    scan_blocked = True
                    self._log(f'  [BLOCKED] Cloudflare blocked all mirrors: {page_url}')
                    break
                except StorageWriteError:
                    raise
                except Exception as exc:
                    scan_failed = True
                    self._log(f'  [ERR] {site_name} listing fetch failed: {exc}')
                    break
                scan_had_success = True
                if not videos:
                    self._log(f'  Page {page}: no videos — end.')
                    break
                fingerprint = frozenset(
                    str(video.get('url') or '').strip() for video in videos
                    if video.get('url'))
                if not fingerprint or fingerprint in listing_fingerprints:
                    self._log(f'  Page {page}: repeated listing or no usable URLs — end.')
                    break
                listing_fingerprints.add(fingerprint)

                if role_slugs:
                    matches = []
                    for row in videos:
                        hits = matched_role_ids(row.get('title'), role_slugs)
                        if hits:
                            matches.append({**row, '_matched_role_slugs': hits})
                    videos = matches

                target_id = str(cat.get('id') or target.get('id') or '')
                for video in videos:
                    video['_site'] = site_name
                    if role_slugs:
                        hits = video['_matched_role_slugs']
                        video['_target_id'] = 'role:' + hits[0]
                        video['_category'] = ', '.join(
                            target_label(find_target('MissAV', 'role:' + slug)) for slug in hits)
                    else:
                        video['_target_id'] = target_id
                        video['_category'] = cat_name
                    video['_download_dest'] = site_dest
                    if video.get('_huangguo_collection'):
                        video['_collection_resolution'] = collection_resolution

                self._log(f'  Page {page}: {len(videos)} video(s)')
                page_all_seen = True
                series_dates = {}

                for v in videos:
                    if self._stop.is_set():
                        return False
                    vurl = v.get('url', '')
                    if not vurl:
                        continue
                    legacy_source_urls.discard(vurl)
                    with self._seen_lock:
                        seen_entry = (None if v.get('_huangguo_collection')
                                      else self._seen.get(vurl))
                    if isinstance(seen_entry, dict):
                        known_versions = set(video_versions(v))
                        stored_versions = seen_entry.get('versions', [])
                        if isinstance(stored_versions, str):
                            stored_versions = [stored_versions]
                        if isinstance(stored_versions, (list, tuple, set)):
                            known_versions.update(
                                value for value in stored_versions
                                if value in VALID_VERSION_PREFERENCES)
                        reconsider_preferred = (
                            seen_entry.get('reason') == 'duplicate-version' and
                            (version_preference == 'all' or
                             version_preference in known_versions))
                        # Older versions persisted all source-resolution
                        # failures as skipped without a reason. Reconsider
                        # only those legacy entries, preserving real history
                        # and explicit date/version exclusions on disk.
                        reconsider_source_failure = (
                            seen_entry.get('skipped') is True
                            and not seen_entry.get('reason'))
                        reconsider_older_baseline = False
                        if seen_entry.get('reason') == 'before-baseline':
                            release_date = seen_entry.get('release_date')
                            if release_date:
                                try:
                                    release_dt = datetime.strptime(
                                        release_date, '%Y-%m-%d').replace(
                                            tzinfo=timezone.utc)
                                    reconsider_older_baseline = (
                                        release_dt >= baseline_dt)
                                except (TypeError, ValueError):
                                    reconsider_older_baseline = True
                        if not (reconsider_preferred or
                                reconsider_older_baseline or
                                reconsider_source_failure):
                            continue
                    elif seen_entry:
                        continue
                    page_all_seen = False

                    # Date check for JableTV (has detail pages with relative dates)
                    if site_name == 'JableTV':
                        video_dt, rel_text = self._fetch_video_date(vurl)
                        time.sleep(PER_VIDEO_FETCH_DELAY_SEC)
                        if rel_text == 'BLOCKED':
                            self._log(f'    [BLOCKED] defer date check: {vurl}')
                            continue
                        if video_dt is None:
                            self._log(f'    [SKIP] no date ({rel_text!r}): {vurl}')
                            consecutive_skips += 1
                            if consecutive_skips >= 10:
                                self._log(f'  10 consecutive skips — moving to next category.')
                                reached_baseline = True
                                break
                            continue
                        if video_dt < baseline_dt:
                            v['_release_date'] = video_dt.date().isoformat()
                            slug = vurl.rstrip('/').split('/')[-1]
                            self._log(f'    [STOP] {slug} — {rel_text} (before {baseline_str})')
                            self._mark_seen(
                                vurl, v.get('title', ''), skipped=True,
                                reason='before-baseline', video=v)
                            reached_baseline = True
                            break
                        consecutive_skips = 0
                        self._log(f'    [KEEP] {vurl.rstrip("/").split("/")[-1]} — {rel_text}')
                    elif site_name == 'MissAV':
                        # MissAV: fetch detail page for release date.
                        video_dt, rel_text = self._fetch_missav_video_date(vurl)
                        time.sleep(PER_VIDEO_FETCH_DELAY_SEC)
                        if rel_text == 'BLOCKED':
                            self._log(f'    [BLOCKED] defer date check: {vurl}')
                            continue
                        if video_dt is None:
                            self._log(f'    [SKIP] no confirmed date ({rel_text!r}): {vurl}')
                            consecutive_skips += 1
                            if consecutive_skips >= 10:
                                self._log(f'  10 consecutive skips — moving to next category.')
                                reached_baseline = True
                                break
                            continue
                        if video_dt is not None and video_dt < baseline_dt:
                            v['_release_date'] = video_dt.date().isoformat()
                            slug = vurl.rstrip('/').split('/')[-1]
                            self._log(f'    [SKIP] {slug} — {rel_text} (before {baseline_str})')
                            self._mark_seen(
                                vurl, v.get('title', ''), skipped=True,
                                reason='before-baseline', video=v)
                            consecutive_skips += 1
                            if consecutive_skips >= 10:
                                self._log(f'  10 consecutive skips — moving to next category.')
                                reached_baseline = True
                                break
                            continue
                        consecutive_skips = 0
                        self._log(f'    [KEEP] {vurl.rstrip("/").split("/")[-1]} — {rel_text}')
                    else:
                        # SupJav exposes an absolute listing date.  Most
                        # Hanime1 cards expose a relative date, while the
                        # compact 裏番/泡麵番 grids require detail confirmation.
                        # Huangguo uses ISO dates; missing dates need the same
                        # conservative confirmation, never a guessed "today".
                        rel_text = v.get('date', '')
                        video_dt = (
                            self._parse_relative_date(rel_text)
                            if site_name == 'Hanime1'
                            else self._parse_huangguo_listing_date(rel_text)
                            if site_name == 'Huangguo'
                            else self._parse_supjav_listing_date(rel_text))
                        if site_name == 'Hanime1' and video_dt is None:
                            video_dt, rel_text = self._fetch_hanime1_video_date(
                                vurl)
                            time.sleep(PER_VIDEO_FETCH_DELAY_SEC)
                        if site_name == 'Huangguo':
                            # Listings expand one series into many episodes. Its
                            # update date and skip budget belong to the series.
                            series = v.get('series_id') or vurl
                            if video_dt is None:
                                if series not in series_dates:
                                    try:
                                        series_dates[series] = self._fetch_huangguo_video_date(vurl)
                                    except CancelledError:
                                        return False
                                    if self._stop.wait(PER_VIDEO_FETCH_DELAY_SEC):
                                        return False
                                video_dt, rel_text = series_dates[series]
                                if rel_text.startswith('ERR:'):
                                    scan_failed = True
                        if video_dt is None or video_dt < baseline_dt:
                            if video_dt is None:
                                self._log(f'    [SKIP] no confirmed date ({rel_text!r}): {vurl}')
                            else:
                                v['_release_date'] = video_dt.date().isoformat()
                                slug = vurl.rstrip('/').split('/')[-1]
                                self._log(f'    [SKIP] {slug} — {rel_text} (before {baseline_str})')
                                if not v.get('_huangguo_collection'):
                                    self._mark_seen(
                                        vurl, v.get('title', ''), skipped=True,
                                        reason='before-baseline', video=v)
                            if site_name == 'Huangguo':
                                skipped_series.add(series)
                            else:
                                consecutive_skips += 1
                            if consecutive_skips >= 10:
                                self._log('  10 consecutive skips — moving to next category.')
                                reached_baseline = True
                                break
                            continue
                        consecutive_skips = 0
                        skipped_series.clear()
                        self._log(f'    [KEEP] {vurl.rstrip("/").split("/")[-1]} — {rel_text}')

                    all_new_videos.append(v)

                if len(skipped_series) >= 10:
                    self._log('  10 consecutive series skipped — moving to next category.')
                    reached_baseline = True
                self._set_scan_state(
                    site_name, cat_name, page, len(all_new_videos))

                if not has_next:
                    self._log(f'  Page {page}: last page reached.')
                    break
                if (not first_run and page_all_seen and not reached_baseline and not role_slugs
                        and not legacy_source_urls
                        and not (site_name == 'Huangguo' and collection_mode)):
                    self._log('  All seen on this page — stopping.')
                    break

        if not all_new_videos:
            self._log(f'No new videos found.')
            if scan_blocked or scan_failed or not scan_had_success:
                self._log('[WARN] Scan incomplete — will retry before marking first run done.')
                return False
            cfg['first_run_done'] = True
            return True

        # Root URLs are also EP1 identities in ordinary video deduplication.
        # Collections therefore have a separate cache/receipt lifecycle and
        # never enter the individual-episode seen/deduplication pipeline.
        collections = {}
        individual_videos = []
        for video in all_new_videos:
            if not video.get('_huangguo_collection'):
                individual_videos.append(video)
                continue
            series = video['series_id']
            if series in collections:
                merged = group_collection_rows(
                    collections[series]['_collection_episodes'] +
                    video['_collection_episodes'])[0]
                collections[series].update(merged)
            else:
                collections[series] = dict(video)
        candidate_codes = {
            code for code in (video_code(video) for video in individual_videos)
            if code
        }
        prior_downloads = self._successful_seen_candidates(candidate_codes)
        kept_candidates, dedupe_decisions = dedupe_video_candidates(
            prior_downloads + individual_videos, version_preference)
        for dropped, kept, code in dedupe_decisions:
            dropped_slug = video_code(dropped) or url_slug(dropped.get('url', ''))
            kept_slug = video_code(kept) or url_slug(kept.get('url', ''))
            self._log(
                f'  [DEDUP] {code}: keep {kept_slug}; skip {dropped_slug} '
                f'(preference: {version_preference})')
            dropped_url = dropped.get('url', '')
            if (not dropped.get('_already_seen') and dropped_url and
                    dropped_url != kept.get('url', '')):
                self._mark_seen(
                    dropped_url, dropped.get('title', ''), skipped=True,
                    reason='duplicate-version', video=dropped)

        all_new_videos = [
            video for video in kept_candidates
            if not video.get('_already_seen')
        ] + list(collections.values())

        if not all_new_videos:
            self._log('No new videos remain after cross-site deduplication.')
            if scan_blocked or scan_failed or not scan_had_success:
                self._log('[WARN] Scan incomplete — will retry before marking first run done.')
                return False
            cfg['first_run_done'] = True
            return True

        self._set_scan_state()
        self._set_status('st_downloading', ACCENT)
        self._log(f'Found {len(all_new_videos)} new video(s). Downloading...')
        download_blocked = False
        download_incomplete = False
        source_failed = False
        subtitle_incomplete = False
        collection_incomplete = False
        for v in all_new_videos:
            if self._stop.is_set():
                return False
            download_dest = str(v.get('_download_dest') or dest)
            if config_loader is not None:
                try:
                    latest_cfg = config_loader()
                    site_name = v.get('_site')
                    if isinstance(latest_cfg, dict) and site_name in SITES:
                        latest_dest = str(_resolve_site_settings(
                            latest_cfg, site_name)['output_folder'])
                        if latest_dest != download_dest:
                            self._log(
                                f'  [SETTINGS] {site_name} output folder '
                                f'updated during scan: {latest_dest}')
                        download_dest = latest_dest
                except Exception as exc:
                    self._log(
                        f'  [WARN] could not refresh output folder: {exc}')
            if version_preference == 'all' and not v.get('_huangguo_collection'):
                # Code-only filenames otherwise collide across versions of
                # the same release. Keep the selected site's base directory.
                variant = '+'.join(sorted(video_versions(v)))
                download_dest = os.path.join(download_dest, 'versions', variant)
            try:
                os.makedirs(download_dest, exist_ok=True)
            except OSError as exc:
                self._halt_for_storage_error(StorageWriteError(download_dest, exc))
                return False
            result = self._download_one(
                v, download_dest)
            if self._stop.is_set():
                return False
            if result in ('storage_failed', 'cancelled'):
                return False
            elif result == 'blocked':
                download_blocked = True
            elif result == 'download_incomplete':
                download_incomplete = True
            elif result == 'source_failed':
                source_failed = True
            elif result == 'subtitle_failed':
                subtitle_incomplete = True
            elif result == 'collection_failed':
                collection_incomplete = True

        if collection_incomplete:
            self._log('[COLLECTION] Incomplete — previous collection and completed episode cache preserved; will retry.')
            return False

        if download_blocked:
            self._log('[WARN] Download blocked — will retry before marking first run done.')
            return False
        if download_incomplete:
            self._log(
                '[WARN] Download incomplete — saved segments will resume on '
                'the next check.')
            return False
        if source_failed:
            self._log(
                '[WARN] Source resolution failed — not marked as downloaded; '
                'will retry on the next check.')
            return False
        if subtitle_incomplete:
            self._log(f'[WARN] {T("subtitle_retry_pending")}')
            return False
        if scan_blocked or scan_failed or not scan_had_success:
            self._log('[WARN] Scan incomplete — first run flag not updated.')
            return False
        cfg['first_run_done'] = True
        return True

    def _download_one(self, video: dict, dest: str, subtitle_mode: Optional[str] = None):
        if self._stop.is_set():
            return 'cancelled'
        if video.get('_huangguo_collection'):
            return self._download_huangguo_collection(video, dest, subtitle_mode)
        vurl = video['url']
        title = video.get('title', '') or vurl.rstrip('/').split('/')[-1]
        site = video.get('_site', '?')
        self._log(f'↓ [{site}] {title}')

        # Show "preparing" state on progress bar
        with self._progress_lock:
            self._progress = (0, 0, 0, title)

        site_obj = None
        try:
            site_kwargs = {}
            if video.get('_collection_part'):
                # Freeze quality for this series even if the user changes
                # the global preference while a later EP is being fetched.
                site_kwargs['resolution'] = video['_collection_resolution']
            site_obj = M3U8Sites.CreateSite(vurl, dest, **site_kwargs)
            if self._stop.is_set():
                return 'cancelled'
            source_subtitle_evidence = (
                trusted_chinese_subtitle_evidence(video))
            if (
                    site_obj is not None
                    and hasattr(site_obj, 'add_source_video_metadata')):
                site_obj.add_source_video_metadata(video)
            if site_obj is None:
                self._log('  [SOURCE-ERR] unsupported URL; not marked as downloaded')
                return 'source_failed'
            if not site_obj.is_url_vaildate():
                err = getattr(site_obj, '_last_error', None)
                if isinstance(err, (MirrorsBlockedError, StorageWriteError)):
                    raise err
                # Do not echo exception text: network libraries can include
                # signed media URLs, proxy credentials, or response bodies.
                code = classify_download_problem(err).code
                detail = {
                    'network': 'network/proxy connection failed',
                    'blocked': 'site blocked the request',
                    'video_missing': 'page or source was not found',
                }.get(code, 'no supported public media source or page format changed')
                self._log(f'  [SOURCE-ERR] {detail}; will retry on the next check')
                return 'source_failed'

            # Wire up progress callback for the progress bar
            def _on_progress(done, total, speed):
                with self._progress_lock:
                    self._progress = (done, total, speed, title)

            site_obj._progress_callback = _on_progress
            with self._active_site_lock:
                self._active_site = site_obj
            ok = site_obj.start_download()
            if ok is False and not getattr(site_obj, '_cancel_job', False):
                self._log('  [ERR] download failed')
                return

            if getattr(site_obj, '_cancel_job', False):
                self._log('  [CANCELLED]')
                return
            subtitle_mode = normalize_subtitle_mode(
                self._subtitle_mode if subtitle_mode is None else subtitle_mode)
            if subtitle_mode != 'none':
                subtitle_started = time.monotonic()
                last_stage = [None]
                stage_keys = {
                    'queued': 'subtitle_stage_queued',
                    'runtime': 'subtitle_stage_runtime',
                    'model': 'subtitle_stage_model',
                    'translation_model': 'subtitle_stage_translation_model',
                    'audio': 'subtitle_stage_audio',
                    'transcribe_ja': 'subtitle_stage_transcribe_ja',
                    'translate_en': 'subtitle_stage_translate_en',
                    'translate_zh': 'subtitle_stage_translate_zh',
                    'done': 'subtitle_stage_done',
                }

                def _subtitle_progress(stage, percent):
                    key = stage_keys.get(stage, 'subtitle_stage_queued')
                    phase = T(key)
                    if stage != last_stage[0]:
                        self._log(f'  [SUBTITLE] {phase}')
                        last_stage[0] = stage
                    elapsed = T(
                        'subtitle_elapsed',
                        elapsed=_format_elapsed(
                            time.monotonic() - subtitle_started),
                    )
                    detail = f'{phase} · {elapsed}'
                    with self._progress_lock:
                        if percent is None:
                            self._progress = (
                                0, -1, -1, f'{title} · {detail}')
                        else:
                            self._progress = (
                                percent, 100, -1, f'{title} · {detail}')
                    self._set_status('st_subtitling', ACCENT)

                try:
                    from uav_downloader.subtitles.engine import SubtitleCancelled
                except Exception as exc:
                    self._log(
                        f'  [SUBTITLE-ERR] '
                        f'{T("subtitle_failed", error=translation_failure_message(exc))}')
                    return 'subtitle_failed'

                try:
                    evidence = set(source_subtitle_evidence)
                    evidence_getter = getattr(
                        site_obj, 'source_subtitle_evidence', None)
                    if callable(evidence_getter):
                        evidence.update(normalize_source_subtitle_evidence(
                            evidence_getter()))
                    evidence = normalize_source_subtitle_evidence(evidence)
                    subtitle_kwargs = {
                        'progress_callback': _subtitle_progress,
                        'cancel_check': lambda: (
                            self._stop.is_set()
                            or bool(getattr(
                                site_obj, '_cancel_job', False))),
                    }
                    if evidence:
                        subtitle_kwargs[
                            'source_subtitle_evidence'] = evidence
                    subtitle_result = generate_subtitles(
                        site_obj._get_video_savename(), subtitle_mode,
                        **subtitle_kwargs)
                    if subtitle_result.satisfied_by_source:
                        self._log(
                            f'  [SUBTITLE] '
                            f'{T("subtitle_source_chinese_skip")}')
                    if subtitle_result.no_speech:
                        self._log(f'  [SUBTITLE] {T("subtitle_no_speech")}')
                    elif not subtitle_result.files:
                        if not subtitle_result.satisfied_by_source:
                            self._log(
                                f'  [SUBTITLE-ERR] '
                                f'{T("subtitle_failed", error=T("subtitle_empty_result"))}')
                            return 'subtitle_failed'
                    else:
                        self._log(T(
                            'subtitle_ready', count=len(subtitle_result.files)))
                except SubtitleCancelled:
                    self._log(f'  [CANCELLED] {T("subtitle_cancelled")}')
                    return
                except StorageWriteError:
                    raise
                except Exception as exc:
                    self._log(f'  [SUBTITLE-ERR] {T("subtitle_failed", error=str(exc))}')
                    return 'subtitle_failed'
            self._log(f'  [OK] {title}')
            if video.get('_collection_part'):
                video['_downloaded_path'] = site_obj._get_video_savename()
                return 'episode_ready'
            self._mark_seen(vurl, title, video=video)
        except StorageWriteError as exc:
            self._halt_for_storage_error(exc)
            return 'storage_failed'
        except DownloadIncompleteError as e:
            # Each crawler stores validated segments in a URL-specific temp
            # folder.  Preserve those files so the next unattended check only
            # requests the missing tail instead of restarting a large video.
            if classify_download_problem(e).code == 'segment_access_denied':
                self._log(f'  [HTTP 403] {T("problem_segment_access_denied")} · {e}')
            else:
                self._log(f'  [RETRY] {e}')
            return 'download_incomplete'
        except MirrorsBlockedError as e:
            self._log(f'  [BLOCKED] {e}')
            return 'blocked'
        except Exception as e:
            self._log(f'  [ERR] {e}')
        finally:
            with self._active_site_lock:
                if self._active_site is site_obj:
                    self._active_site = None
            with self._progress_lock:
                self._progress = None

    def _download_huangguo_collection(self, video, dest, subtitle_mode=None):
        """One series transaction; individual histories remain untouched."""
        from uav_downloader.sites.base import locate_ffmpeg
        from uav_downloader.core.media_concat import MediaConcatError
        title = video.get('title') or f'HG{video["series_id"]}'
        self._log(f'[COLLECTION] {title} — refreshing currently public episodes')
        resolution = video.get('_collection_resolution', 'highest')
        failure = [None]
        completion = ['ok']

        def finalize(output):
            # Kept inside the series lock: a second Watcher must not replace
            # the MP4 while this one reads its audio or publishes subtitles.
            from uav_downloader.subtitles.engine import (
                SubtitleCancelled, invalidate_stale_managed_subtitles,
            )
            try:
                invalidate_stale_managed_subtitles(
                    str(output), cancel_check=self._stop.is_set)
                mode = normalize_subtitle_mode(
                    self._subtitle_mode if subtitle_mode is None else subtitle_mode)
                if mode == 'none':
                    return
                self._set_status('st_subtitling', ACCENT)
                with self._progress_lock:
                    self._progress = (0, -1, -1, f'{title} · subtitles')
                result = generate_subtitles(
                    str(output), mode, cancel_check=self._stop.is_set)
                if (not result.files and not result.no_speech
                        and not result.satisfied_by_source):
                    completion[0] = 'subtitle_failed'
            except StorageWriteError:
                raise
            except (CancelledError, SubtitleCancelled):
                completion[0] = 'cancelled'
            except Exception as exc:
                if self._stop.is_set():
                    completion[0] = 'cancelled'
                else:
                    self._log(f'[COLLECTION SUBTITLE] {translation_failure_message(exc)}')
                    completion[0] = 'subtitle_failed'

        def download_episode(episode, attempt_dir):
            if self._stop.is_set():
                raise CancelledError()
            part = dict(episode, _site='Huangguo', _collection_part=True,
                        _collection_resolution=resolution)
            result = self._download_one(part, str(attempt_dir), subtitle_mode='none')
            failure[0] = result
            if self._stop.is_set():
                raise CancelledError()
            if result != 'episode_ready' or not part.get('_downloaded_path'):
                raise ValueError('Episode download incomplete; collection is pending')
            failure[0] = None
            with self._progress_lock:
                self._progress = (0, -1, -1, f'{title} · collection')
            return Path(part['_downloaded_path'])

        try:
            # A unique numeric revision bypasses the short metadata TTL without
            # clearing another Browser/Watcher consumer's cache globally.
            episodes = SITES['Huangguo']['browser'].fetch_episodes(
                video['url'], cancel_check=self._stop.is_set,
                revision=str(time.time_ns()))
            refreshed = group_collection_rows(episodes)
            if (len(refreshed) != 1 or
                    refreshed[0]['series_id'] != video['series_id']):
                raise ValueError('Episode membership does not match the requested series')
            # Do not replace a longer collection after a transiently shortened
            # listing. New complete membership may add EPs but not lose them.
            expected = {ep['url'] for ep in video['_collection_episodes']}
            if not expected.issubset({ep['url'] for ep in episodes}):
                raise ValueError('Episode list became incomplete; retry on the next scan')
            with self._progress_lock:
                self._progress = (0, -1, -1, f'{title} · collection')
            output = build_collection(
                episodes, dest, resolution=resolution,
                download_episode=download_episode, ffmpeg=locate_ffmpeg(),
                cancel_check=self._stop.is_set, log=self._log, on_ready=finalize)
            if self._stop.is_set():
                return 'cancelled'
            if completion[0] != 'ok':
                return completion[0]
            self._log(f'[COLLECTION OK] {len(episodes)} EP → {output}')
            return 'ok'
        except StorageWriteError as exc:
            self._halt_for_storage_error(exc)
            return 'storage_failed'
        except CancelledError:
            return ('storage_failed' if failure[0] == 'storage_failed'
                    else 'cancelled')
        except (ValueError, MediaConcatError) as exc:
            self._log(f'[COLLECTION] {exc}')
            return 'collection_failed'
        except Exception:
            # Network exceptions may contain signed media URLs; don't echo.
            self._log('[COLLECTION] Could not resolve or combine all public episodes; will retry.')
            return 'collection_failed'
        finally:
            with self._progress_lock:
                self._progress = None

    def _successful_seen_candidates(self, candidate_codes: set[str]) -> list[dict]:
        """Return successful prior downloads that can collide with this scan."""
        if not candidate_codes:
            return []
        with self._seen_lock:
            seen_items = list(self._seen.items())

        candidates = []
        for url, entry in seen_items:
            if not isinstance(entry, dict) or entry.get('skipped'):
                continue
            candidate = {
                'url': url,
                'title': entry.get('title', ''),
                '_site': entry.get('site') or site_from_url(url),
                '_code': entry.get('code', ''),
                '_versions': entry.get('versions', []),
                '_already_seen': True,
            }
            code = video_code(candidate)
            if code and code in candidate_codes:
                candidate['_code'] = code
                candidates.append(candidate)
        return candidates

    def _mark_seen(self, url: str, title: str, skipped: bool = False,
                   reason: Optional[str] = None,
                   video: Optional[dict] = None):
        with self._seen_lock:
            entry = {
                'title': title,
                'at': datetime.now(timezone.utc).isoformat(),
                'skipped': skipped,
            }
            if reason:
                entry['reason'] = reason
            if video:
                site = video.get('_site') or site_from_url(url)
                code = video_code(video)
                versions = sorted(video_versions(video))
                if site:
                    entry['site'] = site
                if code:
                    entry['code'] = code
                if versions:
                    entry['versions'] = versions
                release_date = video.get('_release_date')
                if release_date:
                    entry['release_date'] = str(release_date)
            self._seen[url] = entry
            save_seen(self._seen)


# ── GUI ──────────────────────────────────────────────────────────────
def _category_search_text(value: str) -> str:
    return ' '.join(unicodedata.normalize('NFKC', value).casefold().split())


def _category_search_index(site, group, group_name, target, label) -> str:
    slug = target.get('role_slug')
    if site != 'MissAV' or group['id'] != 'roles' or not slug:
        return _category_search_text(label)
    from uav_downloader.apps.missav_roles import ROLE_TERMS
    from uav_downloader.i18n.sites import TAG_GROUPS, TAGS
    terms = (label, target['name'], slug, slug.replace('-', ' '), group_name, group['name'],
             'roles', 'บทบาท', *TAG_GROUPS['角色'].values(),
             *TAGS.get(slug, {}).values(), *ROLE_TERMS.get(slug, ()))
    return '\n'.join(dict.fromkeys(_category_search_text(term) for term in terms))


