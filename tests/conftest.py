"""Test bootstrap for the repository's src layout."""

from pathlib import Path
import sys

import pytest


SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))


@pytest.fixture(autouse=True)
def _legacy_segment_engine_by_default(monkeypatch):
    """Existing transport tests exercise the legacy single-request engine.

    The multi-connection ranged engine is enabled by default in production;
    its behaviour has dedicated coverage in tests/test_fast_engine.py, which
    turns it back on explicitly.
    """
    from uav_downloader.core import config
    monkeypatch.setattr(config, 'get_fast_engine', lambda: False)
    monkeypatch.setattr(config, 'get_fast_connections', lambda: 24)
