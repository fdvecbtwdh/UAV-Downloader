"""Web backend for the merged in-app Watcher page.

The Watcher scheduling/download worker already lives in
``uav_downloader.apps.watch`` (shared with the legacy Tk entry point).  This
module wraps that worker and its on-disk Watcher configuration
(``watch/config.json`` and ``watch/seen.json``) for the HTML desktop UI so one
application can browse, download and run scheduled category watching.
"""
from __future__ import annotations

import os
import re
import threading
from collections import deque
from datetime import datetime, timedelta

from uav_downloader.core import config

_MAX_LOGS = 800
_CONFIG_KEYS = frozenset({
    'output_folder', 'baseline_date', 'site_settings', 'version_preference',
    'subtitle_mode', 'huangguo_collection', 'scan_schedule', 'selected_targets',
})
_CONTROL_RE = re.compile(r'[\x00-\x1f\x7f]')
_TIME_RE = re.compile(r'(\d{2}):(\d{2})')


class WatcherService:
    """Background Watcher worker + JSON state for the HTML SPA."""

    def __init__(self):
        self._lock = threading.RLock()
        self._modules = None
        self._worker = None
        self._logs = deque(maxlen=_MAX_LOGS)
        self._log_seq = 0
        self._status_key = 'st_idle'
        self._status_color = ''
        self._status_generation = 0

    # ── Lazy imports (avoid pulling Tk into non-Watcher sessions) ─────
    def _get_modules(self):
        with self._lock:
            if self._modules is None:
                from uav_downloader.apps import watch as app_watch
                from uav_downloader.apps import watch_categories as categories
                self._modules = (app_watch, categories)
            return self._modules

    def _ensure_worker(self):
        with self._lock:
            if self._worker is None:
                app_watch, _categories = self._get_modules()
                self._worker = app_watch.SmallToolWorker(
                    log_fn=self._on_log, status_fn=self._on_status)
            return self._worker

    # ── Logs / status callbacks ──────────────────────────────────────
    def _append_log(self, message):
        stamp = datetime.now().strftime('%H:%M:%S')
        line = f'[{stamp}] {message}'
        with self._lock:
            self._log_seq += 1
            self._logs.append((self._log_seq, line))

    def _on_log(self, message):
        self._append_log(message)

    def _on_status(self, key, color='', worker_generation=None):
        with self._lock:
            if worker_generation is not None and self._worker is not None:
                try:
                    if int(worker_generation) != self._worker.run_generation:
                        return
                except Exception:
                    pass
            self._status_key = str(key or 'st_idle')
            self._status_color = str(color or '')
            try:
                self._status_generation = int(worker_generation or 0)
            except (TypeError, ValueError):
                self._status_generation = 0

    def _t(self, key, **kwargs):
        app_watch, _categories = self._get_modules()
        try:
            return app_watch.T(key, **kwargs)
        except Exception:
            return key

    # ── Catalog / config helpers ─────────────────────────────────────
    def catalog(self) -> dict:
        _app_watch, categories = self._get_modules()
        sites = []
        for site_name, site_info in categories.SITES.items():
            groups = []
            for group in site_info.get('groups', []):
                targets = []
                for target in group.get('targets', []):
                    targets.append({
                        'id': target['id'],
                        'key': categories.selection_key(site_name, target['id']),
                        'name': target['name'],
                        'label': categories.target_label(target),
                    })
                groups.append({
                    'id': group['id'],
                    'name': group['name'],
                    'label': categories.group_label(group),
                    'targets': targets,
                })
            sites.append({'name': site_name, 'groups': groups})
        return {'sites': sites}

    def _normalize_selected_targets(self, raw) -> list:
        _app_watch, categories = self._get_modules()
        result = []
        seen = set()
        if not isinstance(raw, list):
            return result
        for item in raw[:5000]:
            if not isinstance(item, dict):
                continue
            site_name = str(item.get('site') or '')
            if site_name not in categories.SITES:
                continue
            target = categories.find_target(
                site_name, item.get('id'), item.get('category'))
            if not target:
                continue
            key = categories.selection_key(site_name, target['id'])
            if key in seen:
                continue
            seen.add(key)
            result.append({
                'site': site_name,
                'id': target['id'],
                'category': target['name'],
            })
        return result

    @staticmethod
    def _timezone_info() -> dict:
        local = datetime.now().astimezone()
        zone = local.tzname() or 'Local'
        offset = local.utcoffset() or timedelta(0)
        total_minutes = int(offset.total_seconds() // 60)
        sign = '+' if total_minutes >= 0 else '-'
        total_minutes = abs(total_minutes)
        return {
            'name': zone,
            'offset': f'{sign}{total_minutes // 60:02d}:{total_minutes % 60:02d}',
        }

    # ── State / config API ───────────────────────────────────────────
    def state(self, since=0) -> dict:
        if isinstance(since, bool) or not isinstance(since, int) or since < 0:
            raise ValueError('Invalid watcher log cursor')
        app_watch, categories = self._get_modules()
        worker = self._ensure_worker()
        try:
            cfg = dict(app_watch.load_config())
        except Exception:
            cfg = dict(app_watch._default_config())
        selected_targets = self._normalize_selected_targets(
            cfg.get('selected_targets'))
        cfg['selected_targets'] = selected_targets
        selected_keys = [
            categories.selection_key(item['site'], item['id'])
            for item in selected_targets
        ]
        schedule = app_watch._normalize_scan_schedule(cfg.get('scan_schedule'))
        cfg['scan_schedule'] = schedule
        try:
            plan = app_watch._plan_next_scan(cfg)
            next_scan = plan.target_local.isoformat()
            due = bool(plan.due)
            delay = float(plan.delay_seconds)
        except Exception:
            next_scan = ''
            due = False
            delay = 0.0
        if schedule['mode'] == 'daily':
            summary = self._t(
                'st_schedule_summary_daily', time=schedule['daily_time'])
        else:
            summary = self._t(
                'st_schedule_summary_interval', hours=schedule['interval_hours'])

        progress = worker.get_progress()
        if isinstance(progress, (list, tuple)) and len(progress) >= 4:
            progress_payload = {
                'done': int(progress[0] or 0),
                'total': int(progress[1] or 0),
                'speed': float(progress[2] or 0),
                'title': str(progress[3] or ''),
            }
        else:
            progress_payload = None
        scan = worker.get_scan_state()
        if isinstance(scan, (list, tuple)) and len(scan) >= 4:
            scan_payload = {
                'site': str(scan[0] or ''),
                'category': str(scan[1] or ''),
                'page': int(scan[2] or 0),
                'eligible_count': int(scan[3] or 0),
            }
        else:
            scan_payload = None

        running = bool(worker.is_running())
        monitoring = bool(worker.is_monitoring())
        scanning = bool(worker.is_scanning())
        with self._lock:
            status_key = self._status_key
            status_color = self._status_color
            status_generation = self._status_generation
            log_rows = [
                line for seq, line in self._logs if seq > since
            ]
            log_seq = self._log_seq
        if not running and status_key == 'st_stopping':
            status_key = 'st_stopped'
        public_cfg = {
            'output_folder': str(cfg.get('output_folder') or ''),
            'baseline_date': str(cfg.get('baseline_date') or ''),
            'site_settings': cfg.get('site_settings') or {},
            'version_preference': str(cfg.get('version_preference') or ''),
            'subtitle_mode': str(cfg.get('subtitle_mode') or 'none'),
            'huangguo_collection': cfg.get('huangguo_collection') is True,
            'scan_schedule': schedule,
            'selected_targets': selected_targets,
            'first_run_done': cfg.get('first_run_done') is True,
            'last_check_iso': str(cfg.get('last_check_iso') or ''),
        }
        return {
            'config': public_cfg,
            'selected_keys': selected_keys,
            'worker': {
                'running': running,
                'monitoring': monitoring,
                'scanning': scanning,
                'progress': progress_payload,
                'scan_state': scan_payload,
                'status': {
                    'key': status_key,
                    'color': status_color,
                    'generation': status_generation,
                    'text': self._t(status_key),
                },
            },
            'schedule': {
                'mode': schedule['mode'],
                'interval_hours': schedule['interval_hours'],
                'daily_time': schedule['daily_time'],
                'summary': summary,
                'due': due,
                'delay_seconds': delay,
                'next_scan': next_scan,
            },
            'timezone': self._timezone_info(),
            'logs': log_rows,
            'log_seq': log_seq,
        }

    def save_config(self, patch) -> dict:
        if not isinstance(patch, dict) or not patch:
            raise ValueError('Invalid watcher config')
        if not set(patch) <= _CONFIG_KEYS:
            raise ValueError('Invalid watcher config')
        app_watch, categories = self._get_modules()
        worker = self._ensure_worker()
        current = app_watch.load_config()
        update = {}
        for key, value in patch.items():
            if key == 'output_folder':
                if not isinstance(value, str) or len(value) > 2048:
                    raise ValueError('Invalid watcher output folder')
                text = value.strip()
                if not text:
                    text = app_watch._default_output_folder()
                if _CONTROL_RE.search(text):
                    raise ValueError('Invalid watcher output folder')
                update['output_folder'] = text
            elif key == 'baseline_date':
                if not isinstance(value, str):
                    raise ValueError('Invalid baseline date')
                text = value.strip()
                if not app_watch._valid_baseline_date(text):
                    raise ValueError('Invalid baseline date')
                update['baseline_date'] = text
            elif key == 'site_settings':
                if not isinstance(value, dict):
                    raise ValueError('Invalid site settings')
                normalized = {}
                for site_name, raw in value.items():
                    if site_name not in categories.SITES:
                        continue
                    if raw is None:
                        continue
                    if not isinstance(raw, dict):
                        raise ValueError('Invalid site settings')
                    item = {}
                    folder = raw.get('output_folder')
                    if folder not in (None, ''):
                        if not isinstance(folder, str) or len(folder) > 2048:
                            raise ValueError('Invalid site folder')
                        folder = folder.strip()
                        if _CONTROL_RE.search(folder):
                            raise ValueError('Invalid site folder')
                        if folder:
                            item['output_folder'] = folder
                    baseline = raw.get('baseline_date')
                    if baseline not in (None, ''):
                        if (not isinstance(baseline, str)
                                or not app_watch._valid_baseline_date(baseline.strip())):
                            raise ValueError('Invalid site baseline date')
                        item['baseline_date'] = baseline.strip()
                    if item:
                        normalized[site_name] = item
                update['site_settings'] = normalized
            elif key == 'version_preference':
                if not isinstance(value, str):
                    raise ValueError('Invalid version preference')
                pref = app_watch.normalize_version_preference(value)
                previous = app_watch._normalize_version_pref(current)
                update['version_preference'] = pref
                if pref != previous:
                    update['first_run_done'] = False
            elif key == 'subtitle_mode':
                update['subtitle_mode'] = app_watch.normalize_subtitle_mode(value)
            elif key == 'huangguo_collection':
                if not isinstance(value, bool):
                    raise ValueError('Invalid Huangguo collection preference')
                update['huangguo_collection'] = value
                if (current.get('huangguo_collection') is True) != value:
                    update['first_run_done'] = False
            elif key == 'scan_schedule':
                if not isinstance(value, dict):
                    raise ValueError('Invalid scan schedule')
                mode = str(value.get('mode') or 'interval').strip().lower()
                if mode not in {'interval', 'daily'}:
                    raise ValueError('Invalid scan schedule mode')
                try:
                    hours = int(value.get(
                        'interval_hours',
                        app_watch.DEFAULT_SCAN_INTERVAL_HOURS))
                except (TypeError, ValueError):
                    raise ValueError('Invalid scan interval') from None
                if not (app_watch.MIN_SCAN_INTERVAL_HOURS <= hours
                        <= app_watch.MAX_SCAN_INTERVAL_HOURS):
                    raise ValueError('Invalid scan interval')
                daily_time = str(
                    value.get('daily_time', app_watch.DEFAULT_DAILY_SCAN_TIME)
                    or '').strip()
                match = _TIME_RE.fullmatch(daily_time)
                if (not match or int(match.group(1)) > 23
                        or int(match.group(2)) > 59):
                    raise ValueError('Invalid daily scan time')
                update['scan_schedule'] = app_watch._normalize_scan_schedule({
                    'mode': mode,
                    'interval_hours': hours,
                    'daily_time': daily_time,
                })
            elif key == 'selected_targets':
                if not isinstance(value, list):
                    raise ValueError('Invalid watcher selections')
                update['selected_targets'] = self._normalize_selected_targets(value)
        if update:
            remove = ('missav_version_preference',) if 'version_preference' in update else ()
            app_watch.update_config(update, remove=remove)
            if 'scan_schedule' in update:
                try:
                    worker.notify_schedule_changed()
                except Exception:
                    pass
        return {'ok': True}

    # ── Worker actions ───────────────────────────────────────────────
    def _prepare_run(self):
        app_watch, categories = self._get_modules()
        cfg = app_watch.load_config()
        targets = self._normalize_selected_targets(cfg.get('selected_targets'))
        if not targets:
            return None, {
                'ok': False,
                'code': 'no_targets',
                'error': self._t('st_no_cat_msg'),
            }
        folder = str(cfg.get('output_folder') or '').strip() or (
            app_watch._default_output_folder())
        try:
            os.makedirs(folder, exist_ok=True)
        except OSError as exc:
            return None, {
                'ok': False,
                'code': 'folder_error',
                'error': app_watch.T(
                    'st_folder_error_msg', path=folder, error=str(exc)),
            }
        selected_sites = {
            item['site'] for item in targets
            if item['site'] in categories.SITES
        }
        for site_name in selected_sites:
            site_folder = app_watch._resolve_site_settings(
                cfg, site_name)['output_folder']
            try:
                os.makedirs(site_folder, exist_ok=True)
            except OSError as exc:
                return None, {
                    'ok': False,
                    'code': 'folder_error',
                    'error': app_watch.T(
                        'st_folder_error_msg', path=site_folder, error=str(exc)),
                }
        baseline = str(cfg.get('baseline_date') or '').strip()
        if not app_watch._valid_baseline_date(baseline):
            return None, {
                'ok': False,
                'code': 'bad_date',
                'error': self._t('st_bad_date_msg'),
            }
        try:
            shared_res = app_watch._normalize_resolution_pref(
                {'resolution': config.get_resolution_pref()})
            if cfg.get('resolution') != shared_res:
                app_watch.update_config({'resolution': shared_res})
                cfg['resolution'] = shared_res
        except Exception:
            pass
        return cfg, None

    def start(self) -> dict:
        app_watch, _categories = self._get_modules()
        worker = self._ensure_worker()
        if worker.is_running():
            return {'ok': False, 'code': 'running'}
        cfg, error = self._prepare_run()
        if error is not None:
            return error
        targets = self._normalize_selected_targets(cfg.get('selected_targets'))
        sites_summary = ', '.join(sorted({
            item['site'] for item in targets
        }))
        self._append_log(app_watch.T(
            'st_target_log',
            sites=sites_summary,
            categories=f"{len(targets)} categories"))
        self._append_log(app_watch.T(
            'st_baseline_log', date=str(cfg.get('baseline_date') or '')))
        if not worker.start_monitoring():
            self._append_log(app_watch.T('st_scan_running'))
            return {'ok': False, 'code': 'running'}
        try:
            plan = app_watch._plan_next_scan(cfg)
            key = 'st_scanning' if plan.due else 'st_waiting_schedule'
        except Exception:
            key = 'st_waiting_schedule'
        with self._lock:
            self._status_key = key
        self._append_log(app_watch.T('st_started_msg'))
        return {'ok': True}

    def stop(self) -> dict:
        worker = self._ensure_worker()
        if not worker.is_running():
            with self._lock:
                self._status_key = 'st_stopped'
            return {'ok': True, 'was_running': False}
        worker.stop()
        worker.cancel_active_download()
        with self._lock:
            self._status_key = 'st_stopping'
        return {'ok': True, 'was_running': True}

    def scan_now(self) -> dict:
        app_watch, _categories = self._get_modules()
        worker = self._ensure_worker()
        if worker.is_monitoring():
            result = worker.request_scan_now()
            self._append_log(app_watch.T(
                'st_scan_queued' if result == 'queued' else 'st_scan_running'))
            return {'ok': True, 'mode': result}
        if worker.is_running():
            self._append_log(app_watch.T('st_scan_running'))
            return {'ok': True, 'mode': 'running'}
        _cfg, error = self._prepare_run()
        if error is not None:
            return error
        if not worker.start_once():
            self._append_log(app_watch.T('st_scan_running'))
            return {'ok': True, 'mode': 'running'}
        with self._lock:
            self._status_key = 'st_scanning'
        self._append_log(app_watch.T('st_checking_now'))
        return {'ok': True, 'mode': 'started'}

    def shutdown(self):
        worker = self._worker
        if worker is None:
            return
        try:
            worker.stop()
            worker.cancel_active_download()
            worker.wait_until_stopped(timeout=1.5)
        except Exception:
            pass


__all__ = ['WatcherService']
