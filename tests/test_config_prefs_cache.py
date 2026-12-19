"""Tests for the ui_prefs.json read cache in core.config."""
import json

from uav_downloader.core import config


def test_load_prefs_reuses_parse_and_invalidates_on_change(
        tmp_path, monkeypatch):
    path = tmp_path / 'ui_prefs.json'
    monkeypatch.setattr(config, '_ui_prefs_path', lambda: str(path))
    config.set_theme('dark')

    parses = []
    real_load = json.load

    def counting_load(*args, **kwargs):
        parses.append(1)
        return real_load(*args, **kwargs)

    monkeypatch.setattr(config.json, 'load', counting_load)
    assert config.get_theme() == 'dark'
    assert len(parses) == 1
    # Repeated getters reuse the cached parse instead of reading the file again.
    assert config.get_theme() == 'dark'
    assert config.get_subtitle_pref() == 'none'
    assert getattr(config, 'get_ui_mode')() == 'video'
    assert len(parses) == 1

    # Saving clears the cache so the next getter sees the new value.
    config.set_theme('light')
    assert config.get_theme() == 'light'
    assert len(parses) == 2

    # An external rewrite is picked up because the file stamp changed.
    path.write_text(
        json.dumps({'theme': 'dark', 'lang': 'zh-Hans'}),
        encoding='utf-8')
    assert config.get_theme() == 'dark'
    assert config.get_ui_lang() == 'zh-Hans'
    assert len(parses) == 3


def test_missing_prefs_file_returns_empty_without_parsing(tmp_path, monkeypatch):
    path = tmp_path / 'missing.json'
    monkeypatch.setattr(config, '_ui_prefs_path', lambda: str(path))
    assert config._load_prefs() == {}
    assert not path.exists()
