"""SQLite (WAL) runtime-state storage: migration, durability, legacy import."""
import json
import sqlite3

from uav_downloader.apps import watch as watch_app
from uav_downloader.core import config, state_db


def _journal_mode(path):
    with sqlite3.connect(path) as conn:
        return conn.execute('PRAGMA journal_mode').fetchone()[0].lower()


def test_state_db_path_is_derived_from_legacy_path():
    assert state_db.db_path_for(r'C:\x\download_queue.csv') == (
        r'C:\x\download_queue.sqlite3')
    assert state_db.db_path_for('watch_history.json') == 'watch_history.sqlite3'


def test_watcher_config_legacy_json_is_read_then_written_to_sqlite(
        monkeypatch, tmp_path):
    state_dir = tmp_path / 'state'
    state_dir.mkdir()
    legacy = state_dir / 'config.json'
    legacy.write_text(json.dumps({
        'output_folder': str(tmp_path / 'videos'),
        'subtitle_mode': 'ja',
    }), encoding='utf-8')
    monkeypatch.setattr(watch_app, 'STATE_DIR', str(state_dir))
    monkeypatch.setattr(watch_app, 'CONFIG_PATH', str(legacy))

    cfg = watch_app.load_config()
    assert cfg['subtitle_mode'] == 'ja'

    watch_app.save_config(cfg)
    db_path = state_dir / 'config.sqlite3'
    assert db_path.is_file()
    assert _journal_mode(db_path) == 'wal'
    with sqlite3.connect(db_path) as conn:
        payload = conn.execute(
            'SELECT payload FROM watcher_config WHERE id = 1').fetchone()[0]
    assert json.loads(payload)['subtitle_mode'] == 'ja'

    # After migration the legacy JSON is no longer authoritative.
    legacy.write_text(json.dumps({'output_folder': str(tmp_path / 'old'),
                                  'subtitle_mode': 'none'}), encoding='utf-8')
    assert watch_app.load_config()['subtitle_mode'] == 'ja'


def test_watcher_seen_round_trips_through_sqlite_rows(monkeypatch, tmp_path):
    state_dir = tmp_path / 'state'
    state_dir.mkdir()
    seen_path = state_dir / 'seen.json'
    monkeypatch.setattr(watch_app, 'STATE_DIR', str(state_dir))
    monkeypatch.setattr(watch_app, 'SEEN_PATH', str(seen_path))

    # Legacy JSON is imported as a migration source.
    seen_path.write_text(json.dumps({'jable:abc': {'at': 1}}),
                         encoding='utf-8')
    assert watch_app.load_seen() == {'jable:abc': {'at': 1}}

    watch_app.save_seen({'missav:x': [1, 2], 'jable:abc': {'at': 2}})
    db_path = state_dir / 'seen.sqlite3'
    assert db_path.is_file()
    assert _journal_mode(db_path) == 'wal'
    with sqlite3.connect(db_path) as conn:
        rows = conn.execute(
            'SELECT key FROM watcher_seen ORDER BY key').fetchall()
    assert [row[0] for row in rows] == ['jable:abc', 'missav:x']
    assert watch_app.load_seen() == {
        'missav:x': [1, 2], 'jable:abc': {'at': 2}}
    # Legacy JSON change is ignored once the SQLite store exists.
    seen_path.write_text('{}', encoding='utf-8')
    assert watch_app.load_seen()['jable:abc'] == {'at': 2}


def test_appdata_derived_paths_use_sqlite_sidecars(monkeypatch, tmp_path):
    monkeypatch.setenv('APPDATA', str(tmp_path))
    root = tmp_path / 'UAV Downloader'
    assert state_db.db_path_for(config.queue_csv_path()) == str(
        root / 'download_queue.sqlite3')
