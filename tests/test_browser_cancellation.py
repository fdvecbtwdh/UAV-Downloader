"""Cancellation reaches metadata work, not just the final UI callback."""
from concurrent.futures import CancelledError
from types import SimpleNamespace

import pytest

from uav_downloader.apps import browse


def test_huangguo_page_helper_forwards_cancel_and_does_not_swallow_it(monkeypatch):
    def cancelled():
        return True

    def fetch(url, *, cancel_check):
        assert cancel_check is cancelled
        raise CancelledError()

    monkeypatch.setattr(browse.HuangguoBrowser, 'fetch_page', fetch)
    with pytest.raises(CancelledError):
        browse.fetch_page_data(browse.HuangguoBrowser, 'https://huangguoai.com/ai-duanju/',
                               cancel_check=cancelled)


def test_page_helper_preserves_other_site_fetch_signature():
    browser = SimpleNamespace(fetch_page=lambda url: [{'url': url}])
    assert browse.fetch_page_data(browser, 'fixture', cancel_check=lambda: False) == {
        'videos': [{'url': 'fixture'}]}
