"""Offline tests for browse filters, homepage explore and their API routes."""
from __future__ import annotations

import json
import threading
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

from uav_downloader.web import browse
from uav_downloader.web import desktop_service
from uav_downloader.web.desktop_server import make_server
from uav_downloader.web.desktop_service import DesktopService

TOKEN = 'test-only-Z9k2W5m8P3r6D1v4J7x0N2c5'


def _http(base, path, *, method=None, data=None, auth=False):
    body = None
    headers = {}
    if method is None:
        method = 'GET' if data is None else 'POST'
    if data is not None:
        body = json.dumps(data).encode('utf-8')
        headers['Content-Type'] = 'application/json'
    if auth:
        headers['Authorization'] = 'Bearer ' + TOKEN
    request = Request(base + path, data=body, headers=headers, method=method)
    try:
        with urlopen(request, timeout=10) as response:
            return response.status, dict(response.headers), response.read()
    except HTTPError as exc:
        return exc.code, dict(exc.headers), exc.read()


# ── Filter catalogs ──────────────────────────────────────────────────────
def test_hanime_filter_catalog_uses_fallback_and_localizes(monkeypatch):
    monkeypatch.setattr(
        browse.hanime_mod.Hanime1Browser, 'fetch_filter_catalog',
        classmethod(lambda cls: (_ for _ in ()).throw(RuntimeError('offline'))))
    catalog = browse.filter_catalog('Hanime1')
    assert catalog['site'] == 'Hanime1'
    assert catalog['explore'] is True
    facets = {facet['key']: facet for facet in catalog['facets']}
    assert set(facets) == {'genre', 'sort', 'date', 'duration', 'tags'}
    assert facets['genre']['kind'] == 'select'
    assert facets['tags']['kind'] == 'tags'
    assert all(option['value'] for option in facets['genre']['options'])
    assert any(option['label'] for option in facets['genre']['options'])
    assert facets['tags']['labelKey'] == 'filterTags'


def test_jable_filter_catalog_has_hot_time_and_tag_groups():
    catalog = browse.filter_catalog('JableTV')
    assert catalog['explore'] is True
    facets = {facet['key']: facet for facet in catalog['facets']}
    assert facets['hot_time']['labelKey'] == 'filterHotTime'
    assert [option['value'] for option in facets['hot_time']['options']] == [
        'today', 'week', 'month']
    assert catalog['links']
    first_group = catalog['links'][0]
    assert first_group['title']
    assert first_group['options']
    assert all(option['url'].startswith('https://jable.tv/tags/')
               for option in first_group['options'])


def test_missav_and_other_filter_catalogs():
    catalog = browse.filter_catalog('MissAV')
    facets = {facet['key']: facet for facet in catalog['facets']}
    assert [o['value'] for o in facets['filters']['options']] == [
        'individual', 'jav', 'asiaav', 'uncensored-leak', 'uncensored',
        'chinese-subtitle']
    assert [o['value'] for o in facets['sort_by']['options']] == [
        'released_at', 'published_at', 'saved', 'today_views',
        'weekly_views', 'monthly_views', 'views']
    assert browse.filter_catalog('SupJav')['explore'] is True
    assert browse.filter_catalog('Huangguo')['explore'] is False
    with pytest.raises(ValueError):
        browse.filter_catalog('Unknown')


# ── Filtered URL building ────────────────────────────────────────────────
def test_build_filtered_urls_per_site_and_validation():
    url = browse.build_filtered_url(
        'Hanime1', query='abc', genre='裏番', sort='觀看次數',
        date='過去 24 小時', duration='10 分鐘 +', tags=['無碼', '中文字幕'])
    assert url.startswith('https://hanime1.me/search?')
    assert 'query=abc' in url
    assert 'genre=' in url and 'tags%5B%5D=' in url

    assert browse.build_filtered_url('JableTV', hot_time='today') == (
        'https://jable.tv/hot/?t=today')
    assert browse.build_filtered_url('JableTV', query='hello world') == (
        'https://jable.tv/search/?q=hello%20world')
    assert browse.build_filtered_url('JableTV') == 'https://jable.tv/'

    missav = browse.build_filtered_url(
        'MissAV', query='abc', filters='individual', sort_by='released_at')
    assert '/search/abc?' in missav
    assert 'filters=individual' in missav and 'sort=released_at' in missav
    with pytest.raises(ValueError):
        browse.build_filtered_url('MissAV', filters='individual')
    with pytest.raises(ValueError):
        browse.build_filtered_url('MissAV', query='abc', filters='bogus')
    with pytest.raises(ValueError):
        browse.build_filtered_url('MissAV', query='abc', sort_by='bogus')
    with pytest.raises(ValueError):
        browse.build_filtered_url('JableTV', hot_time='year')
    with pytest.raises(ValueError):
        browse.build_filtered_url('Hanime1', query='bad\nvalue')
    with pytest.raises(ValueError):
        browse.build_filtered_url('Hanime1', query='x' * 201)
    with pytest.raises(ValueError):
        browse.build_filtered_url('Hanime1', tags=['x'] * 51)
    with pytest.raises(ValueError):
        browse.build_filtered_url('Hanime1', tags='not-a-list')
    assert browse.build_filtered_url('SupJav', query='abc').startswith(
        'https://supjav.com/')
    assert browse.build_filtered_url('Huangguo', query='abc') == (
        'https://huangguoai.com/search/video/abc/')
    with pytest.raises(ValueError):
        browse.build_filtered_url('Unknown')


# ── Homepage explore parsing ─────────────────────────────────────────────
HANIME_HOME = b'''
<div id="home-rows-wrapper">
  <a class="horizontal-row-title" href="https://hanime1.me/search?sort=new">
    <h3>\xe6\x9c\x80\xe6\x96\xb0 <div><span>\xe6\x9f\xa5\xe7\x9c\x8b</span> \xe6\x9b\xb4\xe5\xa4\x9a</div></h3>
  </a>
  <div>
    <div class="home-rows-videos-wrapper">
      <div class="video-item-container" title="t">
        <a class="video-link" href="https://hanime1.me/watch?v=123">
          <div class="thumb-container">
            <img class="main-thumb" src="https://vdownload.hembed.com/a.jpg">
            <div class="duration">01:23</div>
          </div>
          <div class="title">Demo title</div>
        </a>
        <div class="subtitle"><a href="https://hanime1.me/search?query=u">Uploader</a>
          <span class="subtitle-time">1 day ago</span></div>
      </div>
    </div>
  </div>
</div>'''

JABLE_HOME = b'''
<section>
  <div class="title-box"><h2 class="h3-md">Recent Update</h2></div>
  <a href="https://fs1.app/latest-updates/">More</a>
  <div class="video-img-box">
    <div class="detail"><h6 class="title"><a href="https://fs1.app/videos/abc-123/">Jable title</a></h6></div>
    <img data-src="https://assets.fs1.app/a.jpg"><span class="label">10:00</span>
  </div>
</section>
<section>
  <div class="title-box"><h2 class="h3-md">Promo</h2></div>
  <div class="video-img-box">
    <div class="detail"><h6 class="title"><a href="https://ads.example/click">Ad</a></h6></div>
  </div>
</section>'''

MISSAV_HOME = b'''
<div class="sm:container">
  <div><h2>New Release</h2><a href="https://missav123.com/cn/release">\xe6\x9b\xb4\xe5\xa4\x9a</a></div>
  <div>
    <div class="thumbnail">
      <a href="https://missav123.com/dm31/cn/onez-168">
        <img data-src="https://d.surrit.com/onez-168/cover-t.jpg" alt="ONEZ-168 Title">
        <span class="absolute bottom-1 right-1">1:58:57</span>
      </a>
      <div class="my-2 truncate"><a href="https://missav123.com/dm31/cn/onez-168">ONEZ-168 Title</a></div>
    </div>
  </div>
</div>'''


def test_parse_explore_hanime_jable_missav():
    sections = browse.parse_explore('Hanime1', HANIME_HOME)
    assert len(sections) == 1
    assert sections[0]['title'].startswith('最新')
    assert sections[0]['url'] == 'https://hanime1.me/search?sort=new'
    assert sections[0]['videos'][0]['url'] == 'https://hanime1.me/watch?v=123'
    assert sections[0]['videos'][0]['title'] == 'Demo title'
    assert sections[0]['videos'][0]['duration'] == '01:23'
    assert sections[0]['videos'][0]['author'] == 'Uploader'

    sections = browse.parse_explore('JableTV', JABLE_HOME)
    assert len(sections) == 1
    assert sections[0]['title'] == 'Recent Update'
    assert sections[0]['url'] == 'https://fs1.app/latest-updates/'
    assert sections[0]['videos'][0]['url'] == 'https://fs1.app/videos/abc-123/'
    assert sections[0]['videos'][0]['duration'] == '10:00'

    sections = browse.parse_explore('MissAV', MISSAV_HOME)
    assert len(sections) == 1
    assert sections[0]['title'] == 'New Release'
    assert sections[0]['videos'][0]['url'] == (
        'https://missav123.com/dm31/cn/onez-168')
    assert sections[0]['videos'][0]['duration'] == '1:58:57'

    # A row container that appears before its title link still gets a title.
    reversed_home = (
        b'<div id="home-rows-wrapper">'
        b'<div><div class="home-rows-videos-wrapper">'
        b'<div class="video-item-container" title="t">'
        b'<a class="video-link" href="https://hanime1.me/watch?v=321">'
        b'<div class="title">Reversed row</div></a></div></div></div>'
        b'<a class="horizontal-row-title" href="https://hanime1.me/search?sort=new">'
        b'<h3>After</h3></a></div>')
    sections = browse.parse_explore('Hanime1', reversed_home)
    assert len(sections) == 1
    assert sections[0]['title'] == 'After'
    assert sections[0]['videos'][0]['url'] == 'https://hanime1.me/watch?v=321'

    # A card without an href must be skipped instead of becoming the base URL.
    no_href = b'''
    <section>
      <div class="title-box"><h2 class="h3-md">Recent Update</h2></div>
      <div class="video-img-box">
        <div class="detail"><h6 class="title"><a>No href</a></h6></div>
      </div>
    </section>'''
    assert browse.parse_explore('JableTV', no_href) == []


# ── Server routes and service wiring ─────────────────────────────────────
class StubBrowseService:
    def __init__(self):
        self.calls = []

    def filters(self, site):
        self.calls.append(('filters', site))
        if site == 'Broken':
            raise ValueError('Unsupported site')
        return {'site': site, 'explore': True, 'facets': [], 'links': []}

    def browse(self, site, data):
        self.calls.append(('browse', site, dict(data)))
        if data.get('query') == 'bad':
            raise ValueError('Invalid filter')
        return {'site': site, 'base': 'https://example.test/', 'videos': []}

    def explore(self, site):
        self.calls.append(('explore', site))
        return {'site': site, 'sections': [], 'blocked': False, 'error': ''}

    # unused by the tested routes
    def watch_info(self, url):
        raise NotImplementedError

    def media_get(self, sid, token, range_header=''):
        raise NotImplementedError


@pytest.fixture
def browse_server():
    service = StubBrowseService()
    server = make_server(service, TOKEN, port=0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f'http://127.0.0.1:{server.server_port}', service
    server.shutdown()
    server.server_close()


def test_browse_routes_auth_validation_and_dispatch(browse_server):
    base, service = browse_server
    assert _http(base, '/api/filters', data={'site': 'Hanime1'})[0] == 401
    status, _h, body = _http(
        base, '/api/filters', data={'site': 'Hanime1'}, auth=True)
    assert status == 200
    assert json.loads(body)['site'] == 'Hanime1'
    assert _http(base, '/api/filters', data={}, auth=True)[0] == 400
    assert _http(base, '/api/filters', data={'site': 'Hanime1', 'x': 1},
                 auth=True)[0] == 400

    status, _h, body = _http(
        base, '/api/browse',
        data={'site': 'Hanime1', 'query': 'abc', 'genre': 'g',
              'tags': ['a']}, auth=True)
    assert status == 200
    assert json.loads(body)['base'] == 'https://example.test/'
    assert service.calls[-1][0] == 'browse'
    assert service.calls[-1][2]['tags'] == ['a']
    assert _http(base, '/api/browse', data={'site': 'Hanime1', 'query': 'bad'},
                 auth=True)[0] == 400
    assert _http(base, '/api/browse', data={'site': 'Hanime1', 'bogus': 1},
                 auth=True)[0] == 400
    assert _http(base, '/api/browse', data={'site': 'Hanime1'},
                 auth=True)[0] == 200

    status, _h, body = _http(
        base, '/api/explore', data={'site': 'MissAV'}, auth=True)
    assert status == 200
    assert json.loads(body)['site'] == 'MissAV'
    assert _http(base, '/api/explore', data={}, auth=True)[0] == 400


def test_desktop_service_browse_and_explore_contract(tmp_path, monkeypatch):
    service = DesktopService(
        dest=str(tmp_path / 'dl'), csv_path=str(tmp_path / 'q.csv'))
    try:
        page_calls = []

        def fake_fetch(browser, url, *, cancel_check=None):
            page_calls.append(url)
            return {'videos': [
                {'url': 'https://hanime1.me/watch?v=1', 'title': 'One',
                 'thumbnail': 'https://vdownload.hembed.com/t.jpg',
                 'duration': '01:00'},
            ]}

        monkeypatch.setattr(desktop_service, 'fetch_page_data', fake_fetch)
        result = service.browse('Hanime1', {
            'query': 'abc', 'genre': '裏番', 'tags': ['無碼']})
        assert result['page'] == 1
        assert result['base'].startswith('https://hanime1.me/search?')
        assert 'query=abc' in result['base']
        assert page_calls and 'query=abc' in page_calls[-1]
        assert result['videos'][0]['title'] == 'One'
        assert 'https://vdownload.hembed.com/t.jpg' in service._thumb_allow
        with pytest.raises(ValueError):
            service.browse('Hanime1', {'query': 'x' * 201})
        with pytest.raises(ValueError):
            service.browse('Unknown', {})

        monkeypatch.setattr(
            browse, 'fetch_explore',
            lambda site: {'site': site, 'sections': [{
                'title': 'Row',
                'url': 'https://hanime1.me/search?sort=new',
                'videos': [{
                    'url': 'https://hanime1.me/watch?v=2',
                    'title': 'Two',
                    'thumbnail': 'https://vdownload.hembed.com/t2.jpg',
                    'duration': '00:30',
                }],
            }]})
        data = service.explore('Hanime1')
        assert data['blocked'] is False and data['error'] == ''
        assert data['sections'][0]['title'] == 'Row'
        assert data['sections'][0]['videos'][0]['title'] == 'Two'
        assert 'https://vdownload.hembed.com/t2.jpg' in service._thumb_allow

        def blocked(_site):
            raise desktop_service.MirrorsBlockedError('blocked')

        monkeypatch.setattr(browse, 'fetch_explore', blocked)
        data = service.explore('Hanime1')
        assert data['blocked'] is True and data['sections'] == []

        monkeypatch.setattr(
            browse, 'filter_catalog',
            lambda site: {'site': site, 'explore': False, 'facets': [],
                          'links': []})
        assert service.filters('Hanime1')['site'] == 'Hanime1'
        monkeypatch.setattr(
            browse, 'filter_catalog',
            lambda site: (_ for _ in ()).throw(RuntimeError('x')))
        failed = service.filters('Hanime1')
        assert failed['error'] == 'x' and failed['facets'] == []
    finally:
        service.shutdown()
