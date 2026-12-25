"""Offline tests for the in-app watch page backend, relay and server routes."""
from __future__ import annotations

import json
import re
import threading
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest
from bs4 import BeautifulSoup

from uav_downloader.web import watch
from uav_downloader.web.desktop_server import make_server
from uav_downloader.web.artplayer_js import ARTPLAYER_CSS, ARTPLAYER_JS, ARTPLAYER_JS_VERSION
from uav_downloader.web.hls_js import HLS_JS

TOKEN = 'test-only-Z9k2W5m8P3r6D1v4J7x0N2c5'


# ── URL validation ────────────────────────────────────────────────────────
@pytest.mark.parametrize('url, key', [
    ('https://hanime1.me/watch?v=409901', 'hanime1'),
    ('https://jable.tv/videos/dsod-177/', 'jable'),
    ('https://fs1.app/videos/dsod-177/', 'jable'),
    ('https://missav.ai/snos-525', 'missav'),
    ('https://missav123.com/snos-525', 'missav'),
    ('https://supjav.com/12345.html', 'supjav'),
    ('https://supjav.com/zh/12345.html', 'supjav'),
    ('https://huangguoai.com/video/19453/', 'huangguo'),
    ('https://huangguoai.com/video/19453/ep-2/', 'huangguo'),
])
def test_validate_watch_url_accepts_featured_sites(url, key):
    assert watch.validate_watch_url(url) == key
    assert watch.site_key_for_url(url) == key


@pytest.mark.parametrize('url', [
    'http://hanime1.me/watch?v=409901',
    'https://hanime1.me/download?v=409901',
    'https://hanime1.me/watch?v=409901#frag',
    'https://hanime1.me:8443/watch?v=409901',
    'https://user@hanime1.me/watch?v=409901',
    'https://evil.example/watch?v=409901',
    'https://jable.tv/videos/dsod-177/?sort=1',
    'https://supjav.com/category/jav.html',
    'https://hanime1.me/watch?v=409901 extra',
    'ftp://hanime1.me/watch?v=1',
    '',
    'x' * 2049,
])
def test_validate_watch_url_rejects_bad_inputs(url):
    with pytest.raises(ValueError):
        watch.validate_watch_url(url)


@pytest.mark.parametrize('url', [None, 123, [], b'https://hanime1.me/watch?v=1'])
def test_validate_watch_url_rejects_non_strings(url):
    with pytest.raises(ValueError):
        watch.validate_watch_url(url)


def test_site_key_for_url_rejects_unknown():
    assert watch.site_key_for_url('https://example.com/x') is None
    assert watch.site_key_for_url(None) is None
    assert watch.site_key_for_url('x' * 3000) is None


# ── Site metadata parsers ────────────────────────────────────────────────
HANIME_HTML = '''<html><head>
<meta property="og:image" content="https://img.example/cover.jpg">
<meta property="og:video:duration" content="407">
<meta name="description" content="meta desc">
<title>Fixture - Hanime1.me</title>
</head><body>
<h3 class="video-details-wrapper">Fixture Title</h3>
<div class="video-details-wrapper">觀看次數：2,463次 2026-12-20</div>
<div class="video-details-wrapper"><div>
<a href="https://hanime1.me/user/1" id="video-artist-name">UploaderX</a>
<a href="https://hanime1.me/search?genre=2.5D">2.5D</a>
</div></div>
<button class="video-like-btn"><i>thumb_up</i>100% (33)</button>
<div class="video-details-wrapper video-tags-wrapper">
<div class="single-video-tag"><a href="https://hanime1.me/search?query=%E5%8E%9F%E7%A5%9E"><span>#</span> 原神</a></div>
<div class="single-video-tag"><a href="https://hanime1.me/search?tags%5B%5D=4K">4K <span>(1)</span></a></div>
<div class="single-video-tag"><a href="#">Fallback Tag (7)</a></div>
<div class="single-video-tag"><a>add</a></div>
</div>
<div class="video-details-wrapper"><div class="video-caption-text">Caption desc</div></div>
<div class="video-playlist-wrapper" id="video-playlist-wrapper">
<div class="single-icon-wrapper video-playlist-top" id="playlist-top-block">
<h4><span>社團</span><a href="https://hanime1.me/user/777/uploaded">UploaderX</a></h4>
<div><a href="https://hanime1.me/user/777">UploaderX</a><span>•</span><span>2 部影片</span></div>
</div>
<div class="playlist-scroll-node hover-video-playlist mobile-open" id="playlist-scroll">
<div class="playlist-video-card video-item-container">
<div><a href="https://hanime1.me/watch?v=409901"><img class="main-thumb" src="https://img.example/a.jpg"><div class="duration">08:07</div></a></div>
<div><h4 class="video-title"><a href="https://hanime1.me/watch?v=409901">First</a></h4></div>
</div>
<div class="playlist-video-card video-item-container">
<div><a href="https://hanime1.me/watch?v=2"><img class="main-thumb" src="https://img.example/2l.jpg"><div class="duration">06:47</div></a></div>
<div><h4 class="video-title"><a href="https://hanime1.me/watch?v=2">Rel Title</a></h4></div>
</div>
</div>
<a class="mobile-open" id="playlist-footer" href="https://hanime1.me/user/777/uploaded">更多 UploaderX 的影片</a>
</div>
<video><source size="720" src="https://cdn.example/1-720p.mp4?secure=a"></video>
<video><source size="1080" src="https://cdn.example/1-1080p.mp4?secure=b"></video>
<div class="video-item-container"><h4 class="video-title"><a href="https://hanime1.me/watch?v=2">Rel Title</a></h4><img class="main-thumb" src="https://img.example/2l.jpg"><div class="duration">06:47</div><div class="meta-author"><a href="#">Author2</a></div></div>
</body></html>'''


def test_parse_hanime1_page_fields_and_sources():
    meta, sources = watch._parse_hanime1_page(
        HANIME_HTML, 'https://hanime1.me/watch?v=409901')
    assert meta['site'] == 'Hanime1'
    assert meta['title'] == 'Fixture Title'
    assert meta['cover'] == 'https://img.example/cover.jpg'
    assert meta['duration'] == '06:47'
    assert meta['date'] == '2026-12-20'
    assert meta['views'] == '2463'
    assert meta['likes'] == '100% (33)'
    assert meta['uploader'] == 'UploaderX'
    assert meta['genres'] == ['2.5D']
    assert meta['tags'] == ['原神', '4K', 'Fallback Tag']
    assert meta['uploader_videos'] == {
        'name': 'UploaderX',
        'total': 2,
        'url': 'https://hanime1.me/user/777/uploaded',
        'items': [
            {'url': 'https://hanime1.me/watch?v=409901', 'title': 'First',
             'thumbnail': 'https://img.example/a.jpg', 'duration': '08:07'},
            {'url': 'https://hanime1.me/watch?v=2', 'title': 'Rel Title',
             'thumbnail': 'https://img.example/2l.jpg', 'duration': '06:47'},
        ],
    }
    assert meta['description'] == 'Caption desc'
    assert [source['label'] for source in sources] == ['1080p', '720p']
    assert [source['height'] for source in sources] == [1080, 720]
    assert all(source['kind'] == 'mp4' for source in sources)
    assert meta['related'] == [{
        'url': 'https://hanime1.me/watch?v=2',
        'title': 'Rel Title',
        'thumbnail': 'https://img.example/2l.jpg',
        'duration': '06:47',
        'author': 'Author2',
    }]


def test_parse_hanime1_page_without_playlist_has_empty_uploader_videos():
    meta, _sources = watch._parse_hanime1_page(
        '<html><body><h3 class="video-details-wrapper">Title</h3>'
        '<video><source src="https://cdn.example/a.mp4"></video></body></html>',
        'https://hanime1.me/watch?v=1')
    assert meta['uploader_videos'] == {'name': '', 'total': 0, 'url': '', 'items': []}


def test_hanime1_uploader_url_validation():
    base = 'https://hanime1.me/watch?v=1'
    assert watch._hanime1_uploader_url(
        'https://hanime1.me/user/123/uploaded', base
    ) == 'https://hanime1.me/user/123/uploaded'
    assert watch._hanime1_uploader_url('/user/123', base) == 'https://hanime1.me/user/123/uploaded'
    assert watch._hanime1_uploader_url('https://evil.example/user/123/uploaded', base) == ''
    assert watch._hanime1_uploader_url('http://hanime1.me/user/123/uploaded', base) == ''
    assert watch._hanime1_uploader_url('https://hanime1.me/user/abc/uploaded', base) == ''
    assert watch._hanime1_uploader_url('https://hanime1.me:abc/user/123/uploaded', base) == ''
    assert watch._hanime1_uploader_url('https://hanime1.me:8443/user/123/uploaded', base) == ''


def _uploader_page(items):
    cards = ''.join(
        '<div class="video-item-container">'
        f'<a class="video-link" href="https://hanime1.me/watch?v={vid}">'
        '<div class="thumb-container">'
        f'<img class="main-thumb" src="https://img.example/{vid}.jpg">'
        f'<div class="duration">{duration}</div></div>'
        f'<div class="title">{title}</div></a></div>'
        for vid, title, duration in items
    )
    return f'<html><body>{cards}</body></html>'.encode('utf-8')


def test_fetch_hanime1_uploader_videos_paginates_and_caches(monkeypatch):
    watch._uploader_cache.clear()
    requested = []
    pages = {
        'https://hanime1.me/user/555/uploaded': _uploader_page(
            [(101, 'One', '01:01'), (102, 'Two', '02:02')]),
        'https://hanime1.me/user/555/uploaded?page=2': _uploader_page(
            [(103, 'Three', '03:03')]),
    }

    class Response:
        status_code = 200
        content = b''

    def fake_request(scraper, page_url, timeout=30):
        requested.append(page_url)
        response = Response()
        response.content = pages.get(page_url, b'<html></html>')
        return response

    monkeypatch.setattr(watch.hanime_mod, '_request', fake_request)
    info = {'name': 'U', 'total': 3,
            'url': 'https://hanime1.me/user/555/uploaded', 'items': []}
    result = watch._fetch_hanime1_uploader_videos(object(), info)
    assert [item['title'] for item in result['items']] == ['One', 'Two', 'Three']
    assert [item['url'] for item in result['items']] == [
        f'https://hanime1.me/watch?v={vid}' for vid in (101, 102, 103)]
    assert requested == [
        'https://hanime1.me/user/555/uploaded',
        'https://hanime1.me/user/555/uploaded?page=2',
    ]
    again = watch._fetch_hanime1_uploader_videos(object(), {
        'name': 'U', 'total': 3,
        'url': 'https://hanime1.me/user/555/uploaded', 'items': []})
    assert [item['title'] for item in again['items']] == ['One', 'Two', 'Three']
    assert len(requested) == 2
    watch._uploader_cache.clear()


def test_fetch_hanime1_uploader_videos_keeps_in_page_fallback(monkeypatch):
    watch._uploader_cache.clear()

    def failing_request(*_args, **_kwargs):
        raise RuntimeError('blocked')

    monkeypatch.setattr(watch.hanime_mod, '_request', failing_request)
    initial = [{'url': 'https://hanime1.me/watch?v=9', 'title': 'In page',
                'thumbnail': '', 'duration': '00:10'}]
    info = {'name': 'U', 'total': 5,
            'url': 'https://hanime1.me/user/556/uploaded', 'items': initial}
    result = watch._fetch_hanime1_uploader_videos(object(), info)
    assert result['items'] == initial


def test_fetch_hanime1_uploader_videos_handles_bad_page_html(monkeypatch):
    watch._uploader_cache.clear()

    class Response:
        status_code = 200
        content = b'<html><body>broken</body></html>'

    monkeypatch.setattr(watch.hanime_mod, '_request', lambda *a, **k: Response())

    def broken_parse(_soup):
        raise ValueError('malformed href')

    monkeypatch.setattr(watch.hanime_mod, '_parse_videos', broken_parse)
    initial = [{'url': 'https://hanime1.me/watch?v=9', 'title': 'In page',
                'thumbnail': '', 'duration': '00:10'}]
    info = {'name': 'U', 'total': 5,
            'url': 'https://hanime1.me/user/557/uploaded', 'items': initial}
    result = watch._fetch_hanime1_uploader_videos(object(), info)
    assert result['items'] == initial


def test_fetch_hanime1_uploader_videos_does_not_shrink_in_page_items(monkeypatch):
    watch._uploader_cache.clear()

    class Response:
        status_code = 200
        content = b'<html></html>'

    def fake_request(*_args, **_kwargs):
        return Response()

    monkeypatch.setattr(watch.hanime_mod, '_request', fake_request)
    monkeypatch.setattr(watch.hanime_mod, '_parse_videos', lambda _soup: [{
        'url': 'https://hanime1.me/watch?v=1', 'title': 'Only fetched',
        'thumbnail': '', 'duration': '01:00'}])
    initial = [
        {'url': 'https://hanime1.me/watch?v=7', 'title': 'Keep A',
         'thumbnail': '', 'duration': '00:10'},
        {'url': 'https://hanime1.me/watch?v=8', 'title': 'Keep B',
         'thumbnail': '', 'duration': '00:20'},
    ]
    info = {'name': 'U', 'total': 5,
            'url': 'https://hanime1.me/user/558/uploaded', 'items': initial}
    result = watch._fetch_hanime1_uploader_videos(object(), info)
    assert result['items'] == initial


JABLE_HTML = '''<html><head>
<meta property="og:title" content="Jable Title">
<meta property="og:image" content="https://img.example/j.jpg">
</head><body>
<section class="video-info">
<div class="header-left">
<h4>Jable Title</h4>
<h6><span class="mr-3">43 minutes ago</span><span class="mr-3">3 244</span>
<div class="models"><a class="model" href="#"><span title="Model Name">M</span></a></div></h6>
</div>
<div class="header-right"><span class="inactive-color">Released at 2026-12-17</span></div>
<button class="fav"><span class="count">26</span></button>
<h5 class="tags"><a class="cat" href="#">Pantyhose</a><span class="separator">?</span><a href="#">Girl</a><a href="#">Pantyhose</a></h5>
</section>
<script>var url = "https://cdn.example/j/master.m3u8";</script>
<div class="video-img-box"><div class="img-box cover-md"><a href="https://fs1.app/videos/next-1/"><img data-src="https://img.example/n.jpg"/><span class="label">1:02:03</span></a></div><div class="detail"><h6 class="title"><a href="https://fs1.app/s0/videos/next-1/">Next Title</a></h6></div></div>
</body></html>'''


def test_parse_jable_page_fields_and_sources():
    meta, sources = watch.parse_jable_page(
        JABLE_HTML, 'https://jable.tv/videos/dsod-177/')
    assert meta['site'] == 'JableTV'
    assert meta['title'] == 'Jable Title'
    assert meta['cover'] == 'https://img.example/j.jpg'
    assert meta['date'] == '2026-12-17'
    assert meta['views'] == '3 244'
    assert meta['likes'] == '26'
    assert meta['uploader'] == 'Model Name'
    assert meta['genres'] == ['Pantyhose']
    assert meta['tags'] == ['Girl']
    assert sources == [{
        'url': 'https://cdn.example/j/master.m3u8',
        'kind': 'hls', 'label': 'HLS', 'transform': '',
    }]
    assert [item['url'] for item in meta['related']] == [
        'https://fs1.app/videos/next-1/']
    assert meta['related'][0]['duration'] == '1:02:03'
    assert meta['related'][0]['title'] == 'Next Title'


MISSAV_HTML = '''<html><head>
<meta property="og:title" content="SNOS-525 Title - Actress">
<meta property="og:image" content="https://img.example/m.jpg">
<meta property="og:video:duration" content="13556">
<meta property="og:video:release_date" content="2026-12-18">
<meta property="og:video:actor" content="Actor One">
<meta property="og:video:actor" content="Actor Two">
<meta name="keywords" content="Genre A, Genre B">
</head><body>
<h1>SNOS-525 Title - Actress</h1>
<div>女優: <a href="https://missav.ai/dm24/actresses/One">Actor One</a></div>
<div>類型: <a href="https://missav.ai/dm349/genres/A">Genre A</a><a href="https://missav.ai/genres/B">Genre B</a></div>
<div>發行商: <a href="https://missav.ai/dm191/makers/S1">S1</a></div>
<div>標籤: <a href="https://missav.ai/dm39/labels/L">Label L</a></div>
<div>最近更新 <a href="https://missav.ai/actresses/ranking">ranking</a></div>
<script>eval(function(p,a,c,k,e,d){return p}('0',62,1,'https://cdn.example/m/play.m3u8'.split('|')))</script>
</body></html>'''


def test_parse_missav_page_fields_and_sources():
    meta, sources = watch.parse_missav_page(
        MISSAV_HTML, 'https://missav.ai/snos-525')
    assert meta['site'] == 'MissAV'
    assert meta['title'].startswith('SNOS-525 Title')
    assert meta['cover'] == 'https://img.example/m.jpg'
    assert meta['duration'] == '3:45:56'
    assert meta['date'] == '2026-12-18'
    assert meta['uploader'] == 'Actor One, Actor Two'
    assert meta['genres'] == ['Genre A', 'Genre B']
    assert meta['tags'] == ['Actor One', 'S1', 'Label L']
    assert [source['url'] for source in sources] == [
        'https://cdn.example/m/play.m3u8']
    assert meta['related'] == []


SUPJAV_HTML = '''<html><head>
<meta property="og:title" content="SupJav Title">
<meta property="og:image" content="https://img.example/s.jpg">
<meta name="description" content="SupJav desc">
<meta property="og:video:duration" content="125">
</head><body>
<main><h1>SupJav Title</h1>
<p>2026/12/11</p>
<div class="tags"><a href="/tag/a">TagA</a><a href="/tag/b">TagB</a></div>
<div class="post"><a href="https://supjav.com/22222.html" title="Next One"><img data-original="https://img.example/n.jpg"/></a><div class="meta">2026/12/10</div></div>
</main></body></html>'''


def test_parse_supjav_page_fields_are_tolerant():
    meta, sources = watch.parse_supjav_page(
        SUPJAV_HTML, 'https://supjav.com/11111.html')
    assert meta['site'] == 'SupJav'
    assert meta['title'] == 'SupJav Title'
    assert meta['cover'] == 'https://img.example/s.jpg'
    assert meta['description'] == 'SupJav desc'
    assert meta['duration'] == '02:05'
    assert meta['date'] == '2026-12-11'
    assert meta['tags'] == ['TagA', 'TagB']
    assert sources == []
    assert [item['url'] for item in meta['related']] == [
        'https://supjav.com/22222.html']
    assert meta['related'][0]['thumbnail'] == 'https://img.example/n.jpg'


HUANGGUO_DATA = {
    'id': '19453', 'ep': 1, 'title': 'Huangguo Title',
    'coverSrc': 'https://img.example/h.jpg',
    'description': 'Huangguo description',
    'time': '2026-12-15 19:23:05',
    'views': '68.6w', 'videoLikes': '2.6k', 'likes': '1.5k',
    'author': 'Official',
    'tags': ['都市', '乱伦'],
    'breadcrumb': [{'name': 'AI短剧', 'url': '/ai-duanju/'}],
    'tracking': {'drama_duration': 327, 'drama_type_name': 'AI短剧'},
}
HUANGGUO_HTML = (
    '<html><head><meta property="og:image" content="https://img.example/og.jpg"></head>'
    '<body><h1>Huangguo Title</h1>'
    '<script id="videoInitialData" type="application/json">'
    + json.dumps(HUANGGUO_DATA, ensure_ascii=False)
    + '</script>'
    '<div class="hg-drama-card">'
    '<a class="hg-drama-card__cover-link" href="/video/20161/">'
    '<img data-src="https://img.example/r.jpg"/></a>'
    '<div class="hg-drama-card__title"><a href="/video/20161/">Related HG</a></div>'
    '</div></body></html>'
)


def test_parse_huangguo_page_fields():
    soup = BeautifulSoup(HUANGGUO_HTML, 'html.parser')
    meta, sources = watch.parse_huangguo_page(
        soup, 'https://huangguoai.com/video/19453/')
    assert meta['site'] == 'Huangguo'
    assert meta['title'] == 'Huangguo Title'
    assert meta['cover'] == 'https://img.example/h.jpg'
    assert meta['description'] == 'Huangguo description'
    assert meta['duration'] == '05:27'
    assert meta['date'] == '2026-12-15'
    assert meta['views'] == '68.6w'
    assert meta['likes'] == '2.6k'
    assert meta['uploader'] == 'Official'
    assert meta['genres'] == ['AI短剧']
    assert meta['tags'] == ['都市', '乱伦']
    assert sources == []
    assert meta['related'] == [{
        'url': 'https://huangguoai.com/video/20161/',
        'title': 'Related HG',
        'thumbnail': 'https://img.example/r.jpg',
        'duration': '',
        'author': '',
    }]


# ── HLS playlist rewriting ───────────────────────────────────────────────
def test_rewrite_playlist_master_and_media_uris():
    seen = []

    def register(url, kind):
        seen.append((url, kind))
        return f'/tok{len(seen)}'

    master = (
        '#EXTM3U\n'
        '#EXT-X-STREAM-INF:BANDWIDTH=1000\n'
        'high/index.m3u8\n'
        '#EXT-X-MEDIA:TYPE=AUDIO,URI="audio/index.m3u8"\n'
        '#EXT-X-I-FRAME-STREAM-INF:URI="iframe.m3u8"\n'
    )
    out = watch.rewrite_playlist(
        master, 'https://cdn.example/v/master.m3u8?token=1', register)
    assert 'high/index.m3u8' not in out
    assert 'https://cdn.example' not in out
    assert ('https://cdn.example/v/high/index.m3u8', 'hls') in seen
    assert ('https://cdn.example/v/audio/index.m3u8', 'hls') in seen
    assert ('https://cdn.example/v/iframe.m3u8', 'hls') in seen
    assert '/tok1' in out and '/tok2' in out and '/tok3' in out

    seen.clear()
    media = (
        '#EXTM3U\n'
        '#EXT-X-KEY:METHOD=AES-128,URI="../keys/a.key"\n'
        '#EXT-X-MAP:URI="init.mp4"\n'
        '#EXTINF:2,\n'
        'seg-1.ts?x=1\n'
        '#EXTINF:2,\n'
        'https://other.example/seg-2.ts\n'
        '#EXTINF:2,\n'
        'skd://weird\n'
        '#EXT-X-KEY:METHOD=AES-128,URI="data:text/plain,abc"\n'
    )
    out2 = watch.rewrite_playlist(
        media, 'https://cdn.example/v/h/media.m3u8?token=1', register)
    assert ('https://cdn.example/v/keys/a.key', 'binary') in seen
    assert ('https://cdn.example/v/h/init.mp4', 'binary') in seen
    assert ('https://cdn.example/v/h/seg-1.ts?x=1', 'binary') in seen
    assert ('https://other.example/seg-2.ts', 'binary') in seen
    assert 'skd://weird' in out2
    assert 'data:text/plain,abc' in out2
    assert '#EXT-X-KEY:METHOD=AES-128,URI="/tok1"' in out2


def test_rewrite_playlist_handles_single_quoted_uri_attributes():
    seen = []

    def register(url, kind):
        seen.append((url, kind))
        return '/tok'

    out = watch.rewrite_playlist(
        "#EXTM3U\n#EXT-X-MAP:URI='init.mp4'\n#EXT-X-KEY:METHOD=AES-128,URI='k.key'\n",
        'https://cdn.example/h/media.m3u8', register)
    assert seen == [
        ('https://cdn.example/h/init.mp4', 'binary'),
        ('https://cdn.example/h/k.key', 'binary'),
    ]
    assert out.count('URI="/tok"') == 2


def test_rewrite_playlist_preserves_query_only_segments():
    seen = []

    def register(url, kind):
        seen.append((url, kind))
        return '/tok'

    out = watch.rewrite_playlist(
        '#EXTM3U\n#EXTINF:2,\n?segment=7\n',
        'https://cdn.example/nested/media.m3u8?parent=1', register)
    assert seen == [('https://cdn.example/nested/media.m3u8?segment=7', 'binary')]
    assert out.splitlines()[-1] == '/tok'


# ── Media relay ──────────────────────────────────────────────────────────
class FakeResponse:
    def __init__(self, status=200, headers=None, chunks=None, url='https://cdn.example/x'):
        self.status_code = status
        self.headers = dict(headers or {})
        self.url = url
        self._chunks = list(chunks if chunks is not None else [b''])
        self.closed = False

    def iter_content(self, size=65536):
        for chunk in self._chunks:
            yield chunk

    def close(self):
        self.closed = True


class FakeHttpSession:
    def __init__(self, responses, calls):
        self._responses = responses
        self._calls = calls
        self.closed = False

    def get(self, url, **kwargs):
        self._calls.append((url, kwargs))
        entry = self._responses[url]
        if callable(entry):
            entry = entry(kwargs)
        if isinstance(entry, Exception):
            raise entry
        return entry

    def close(self):
        self.closed = True


def install_transport(monkeypatch, responses):
    calls = []

    def factory():
        return FakeHttpSession(responses, calls)

    monkeypatch.setattr(watch, '_new_http_session', factory)
    return calls


def test_media_get_mp4_passthrough_with_range(monkeypatch):
    service = watch.WatchService()
    page = 'https://hanime1.me/watch?v=1'
    session = watch._MediaSession('S' * 16, 'hanime1', page,
                                  lambda _url: {'Referer': page})
    token = session.register('https://cdn.example/v.mp4?x=1', kind='mp4')
    service._store_session(session)
    response = FakeResponse(
        status=206,
        headers={'Content-Type': 'video/mp4', 'Content-Length': '4',
                 'Content-Range': 'bytes 0-3/100', 'Accept-Ranges': 'bytes'},
        chunks=[b'ab', b'cd'], url='https://cdn.example/v.mp4?x=1')
    calls = install_transport(
        monkeypatch, {'https://cdn.example/v.mp4?x=1': response})

    result = service.media_get(session.sid, token, 'bytes=0-3')
    assert result.status == 206
    assert result.headers['Content-Type'] == 'video/mp4'
    assert result.headers['Content-Range'] == 'bytes 0-3/100'
    assert result.headers['Accept-Ranges'] == 'bytes'
    assert b''.join(result.chunks) == b'abcd'
    result.close()
    result.close()
    assert response.closed is True
    sent_url, kwargs = calls[0]
    assert sent_url == 'https://cdn.example/v.mp4?x=1'
    assert kwargs['headers']['Range'] == 'bytes=0-3'
    assert kwargs['headers']['Referer'] == page
    assert kwargs['headers']['User-Agent']
    assert kwargs['stream'] is True


def test_media_get_ignores_malformed_range(monkeypatch):
    for bad_range in ('bytes=0-3\r\nX: y', 'bytes=-', 'bytes=', 'items=0-1'):
        service = watch.WatchService()
        session = watch._MediaSession('A' * 16, 'hanime1',
                                      'https://hanime1.me/watch?v=1', None)
        token = session.register('https://cdn.example/v.mp4', kind='mp4')
        service._store_session(session)
        response = FakeResponse(
            headers={'Content-Type': 'video/mp4'}, chunks=[b'data'])
        calls = install_transport(
            monkeypatch, {'https://cdn.example/v.mp4': response})
        result = service.media_get(session.sid, token, bad_range)
        assert b''.join(result.chunks) == b'data'
        result.close()
        assert 'Range' not in calls[0][1]['headers']


def test_media_get_accepts_suffix_and_open_ranges(monkeypatch):
    for good_range in ('bytes=0-', 'bytes=-16', 'bytes=0-1023'):
        service = watch.WatchService()
        session = watch._MediaSession('H' * 16, 'hanime1',
                                      'https://hanime1.me/watch?v=1', None)
        token = session.register('https://cdn.example/v.mp4', kind='mp4')
        service._store_session(session)
        response = FakeResponse(
            headers={'Content-Type': 'video/mp4'}, chunks=[b'x'])
        calls = install_transport(
            monkeypatch, {'https://cdn.example/v.mp4': response})
        result = service.media_get(session.sid, token, good_range)
        assert b''.join(result.chunks) == b'x'
        result.close()
        assert calls[0][1]['headers']['Range'] == good_range


def test_media_get_rewrites_hls_manifest_and_children(monkeypatch):
    service = watch.WatchService()
    page = 'https://jable.tv/videos/x/'
    session = watch._MediaSession('B' * 16, 'jable', page,
                                  lambda _url: {'Referer': page})
    manifest_url = 'https://cdn.example/path/index.m3u8'
    token = session.register(manifest_url, kind='hls')
    service._store_session(session)

    manifest = (
        '#EXTM3U\n'
        '#EXT-X-KEY:METHOD=AES-128,URI="key.bin"\n'
        '#EXTINF:2,\n'
        'seg1.ts\n'
        '#EXTINF:2,\n'
        '../v/seg2.ts\n'
    ).encode()
    responses = {
        manifest_url: FakeResponse(
            headers={'Content-Type': 'application/vnd.apple.mpegurl'},
            chunks=[manifest[:12], manifest[12:]], url=manifest_url),
        'https://cdn.example/path/key.bin': FakeResponse(
            headers={'Content-Type': 'application/octet-stream'},
            chunks=[b'0123456789abcdef'], url='https://cdn.example/path/key.bin'),
        'https://cdn.example/path/seg1.ts': FakeResponse(
            headers={'Content-Type': 'video/mp2t'}, chunks=[b'TS1'],
            url='https://cdn.example/path/seg1.ts'),
        'https://cdn.example/v/seg2.ts': FakeResponse(
            headers={'Content-Type': 'video/mp2t'}, chunks=[b'TS2'],
            url='https://cdn.example/v/seg2.ts'),
    }
    calls = install_transport(monkeypatch, responses)

    result = service.media_get(session.sid, token)
    assert result.status == 200
    assert result.headers['Content-Type'].startswith(
        'application/vnd.apple.mpegurl')
    text = b''.join(result.chunks).decode('utf-8')
    result.close()
    assert 'https://cdn.example' not in text
    assert 'key.bin' not in text
    key_match = re.search(r'#EXT-X-KEY:.*URI="(/media/[^"]+)"', text)
    assert key_match
    segment_paths = [line for line in text.splitlines()
                     if line.startswith('/media/')]
    assert len(segment_paths) == 2
    assert all(path.startswith(f'/media/{session.sid}/') for path in segment_paths)

    def _token(path):
        return path.rsplit('/', 1)[-1]

    key_result = service.media_get(session.sid, _token(key_match.group(1)))
    assert b''.join(key_result.chunks) == b'0123456789abcdef'
    key_result.close()
    seg1 = service.media_get(session.sid, _token(segment_paths[0]))
    assert b''.join(seg1.chunks) == b'TS1'
    seg1.close()
    seg2 = service.media_get(session.sid, _token(segment_paths[1]))
    assert b''.join(seg2.chunks) == b'TS2'
    seg2.close()
    # Child requests inherit the page Referer used by the manifest.
    for _url, kwargs in calls:
        assert kwargs['headers']['Referer'] == page


def test_media_relay_reuses_http_session_and_caches_completed_response(
        monkeypatch):
    service = watch.WatchService()
    page = 'https://hanime1.me/watch?v=1'
    session = watch._MediaSession('M' * 16, 'hanime1', page,
                                  lambda _url: {'Referer': page})
    token1 = session.register('https://cdn.example/one.mp4', kind='mp4')
    token2 = session.register('https://cdn.example/two.mp4', kind='mp4')
    service._store_session(session)
    responses = {
        'https://cdn.example/one.mp4': FakeResponse(
            status=206,
            headers={'Content-Type': 'video/mp4', 'Content-Length': '4'},
            chunks=[b'ab', b'cd'], url='https://cdn.example/one.mp4'),
        'https://cdn.example/two.mp4': FakeResponse(
            status=200,
            headers={'Content-Type': 'video/mp4', 'Content-Length': '2'},
            chunks=[b'ef'], url='https://cdn.example/two.mp4'),
    }
    created = []
    calls = []

    def factory():
        current = FakeHttpSession(responses, calls)
        created.append(current)
        return current

    monkeypatch.setattr(watch, '_new_http_session', factory)

    first = service.media_get(session.sid, token1, 'bytes=0-3')
    assert b''.join(first.chunks) == b'abcd'
    first.close()
    # Same token + Range is served from the bounded relay cache.
    cached = service.media_get(session.sid, token1, 'bytes=0-3')
    assert cached.status == 206 and b''.join(cached.chunks) == b'abcd'
    cached.close()
    assert len(calls) == 1
    # A different media request reuses the same upstream Session.
    second = service.media_get(session.sid, token2)
    assert b''.join(second.chunks) == b'ef'
    second.close()
    assert len(created) == 1 and created[0].closed is False
    assert len(calls) == 2
    service.close()
    assert created[0].closed is True


def test_media_cache_normalizes_invalid_ranges_and_evicts_by_count(monkeypatch):
    cache = watch._MediaCache(limit=100, max_entries=2)
    cache.put(('a',), 200, {}, b'1' * 20)
    cache.put(('b',), 200, {}, b'2' * 20)
    cache.put(('c',), 200, {}, b'3' * 20)
    assert len(cache._items) == 2 and cache.get(('a',)) is None
    cache.put(('d',), 200, {}, b'4' * 101)
    assert cache.get(('d',)) is None  # over the cache byte limit
    cache.clear()
    assert cache.get(('b',)) is None

    service = watch.WatchService()
    session = watch._MediaSession('N' * 16, 'hanime1',
                                  'https://hanime1.me/watch?v=1', None)
    token = session.register('https://cdn.example/v.mp4', kind='mp4')
    service._store_session(session)
    response = FakeResponse(
        headers={'Content-Type': 'video/mp4', 'Content-Length': '2'},
        chunks=[b'ok'])
    calls = install_transport(monkeypatch, {
        'https://cdn.example/v.mp4': response})
    first = service.media_get(session.sid, token, 'items=0-1')
    assert b''.join(first.chunks) == b'ok'
    first.close()
    second = service.media_get(session.sid, token, 'bytes=abc')
    assert b''.join(second.chunks) == b'ok'
    second.close()
    assert len(calls) == 1
    assert 'Range' not in calls[0][1]['headers']


def test_media_get_416_has_zero_content_length(monkeypatch):
    service = watch.WatchService()
    session = watch._MediaSession('X' * 16, 'hanime1',
                                  'https://hanime1.me/watch?v=1', None)
    token = session.register('https://cdn.example/v.mp4', kind='mp4')
    service._store_session(session)
    install_transport(monkeypatch, {
        'https://cdn.example/v.mp4': FakeResponse(
            status=416,
            headers={'Content-Type': 'text/html', 'Content-Length': '150'},
            chunks=[b'error page'], url='https://cdn.example/v.mp4'),
    })
    result = service.media_get(session.sid, token, 'bytes=99999-')
    assert result.status == 416
    assert result.headers['Content-Length'] == '0'
    assert b''.join(result.chunks) == b''
    result.close()


def test_media_binary_headers_drop_bad_or_encoded_content_length():
    response = FakeResponse(headers={
        'Content-Type': 'video/mp4', 'Content-Length': '150',
        'Content-Encoding': 'gzip'})
    headers = watch._binary_headers(response, 'mp4')
    assert 'Content-Length' not in headers
    response = FakeResponse(headers={
        'Content-Type': 'video/mp4', 'Content-Length': 'not-a-number'})
    assert 'Content-Length' not in watch._binary_headers(response, 'mp4')
    response = FakeResponse(headers={
        'Content-Type': 'video/mp4', 'Content-Length': '123'})
    assert watch._binary_headers(response, 'mp4')['Content-Length'] == '123'


def test_media_get_does_not_cache_hls_manifest_and_reregisters(monkeypatch):
    service = watch.WatchService()
    page = 'https://jable.tv/videos/x/'
    session = watch._MediaSession('H' * 16, 'jable', page,
                                  lambda _url: {'Referer': page})
    manifest_url = 'https://cdn.example/path/index.m3u8'
    token = session.register(manifest_url, kind='hls')
    service._store_session(session)
    calls = []
    state = {'n': 0}

    def manifest(_kwargs):
        state['n'] += 1
        if state['n'] == 1:
            text = '#EXTM3U\n#EXTINF:2,\nseg1.ts\n'
        else:
            text = '#EXTM3U\n#EXTINF:2,\nseg1.ts\n#EXTINF:2,\nseg2.ts\n'
        return FakeResponse(
            headers={'Content-Type': 'application/vnd.apple.mpegurl'},
            chunks=[text.encode()], url=manifest_url)

    monkeypatch.setattr(watch, '_new_http_session', lambda: FakeHttpSession(
        {manifest_url: manifest}, calls))
    first = service.media_get(session.sid, token)
    body1 = b''.join(first.chunks).decode()
    first.close()
    second = service.media_get(session.sid, token)
    body2 = b''.join(second.chunks).decode()
    second.close()
    assert len(calls) == 2
    assert body1.count('#EXTINF') == 1
    assert body2.count('#EXTINF') == 2
    assert all(line.startswith('/media/') or line.startswith('#')
               for line in body2.splitlines() if line)


def test_media_http_session_rejects_cookies():
    session = watch._new_http_session()
    try:
        assert session.trust_env is False
        policy = session.cookies.get_policy()
        assert policy.set_ok(None, None) is False
        assert policy.return_ok(None, None) is False
    finally:
        session.close()


def test_shared_ssl_adapter_does_not_reload_cafile_for_default_verify():
    from types import SimpleNamespace
    from uav_downloader.core.ssl import SharedSSLAdapter

    adapter = object.__new__(SharedSSLAdapter)
    conn = SimpleNamespace(cert_reqs=None, ca_certs='old', ca_cert_dir='old')
    SharedSSLAdapter.cert_verify(
        adapter, conn, 'https://cdn.example/video.mp4', True, None)
    assert conn.cert_reqs == 'CERT_REQUIRED'
    assert conn.ca_certs is None
    assert conn.ca_cert_dir is None


def test_media_get_follows_only_public_redirects(monkeypatch):
    service = watch.WatchService()
    session = watch._MediaSession('R' * 16, 'hanime1', 'https://hanime1.me/watch?v=1', None)
    token = session.register('https://cdn.example/start', kind='mp4')
    service._store_session(session)
    responses = {
        'https://cdn.example/start': FakeResponse(
            status=302, headers={'Location': '/final.mp4'}, chunks=[],
            url='https://cdn.example/start'),
        'https://cdn.example/final.mp4': FakeResponse(
            status=200, headers={'Content-Type': 'video/mp4'},
            chunks=[b'ok'], url='https://cdn.example/final.mp4'),
    }
    calls = install_transport(monkeypatch, responses)
    result = service.media_get(session.sid, token)
    assert b''.join(result.chunks) == b'ok'
    result.close()
    assert [call[0] for call in calls] == [
        'https://cdn.example/start', 'https://cdn.example/final.mp4']
    assert calls[0][1]['allow_redirects'] is False


def test_media_get_rejects_redirects_to_private_destinations(monkeypatch):
    for target in ('http://127.0.0.1/secret', 'https://127.0.0.1/secret',
                   'https://localhost/secret', 'https://10.0.0.5/secret'):
        service = watch.WatchService()
        session = watch._MediaSession(
            'Q' * 16, 'hanime1', 'https://hanime1.me/watch?v=1', None)
        token = session.register('https://cdn.example/start', kind='mp4')
        service._store_session(session)
        responses = {
            'https://cdn.example/start': FakeResponse(
                status=302, headers={'Location': target}, chunks=[],
                url='https://cdn.example/start'),
        }
        calls = install_transport(monkeypatch, responses)
        with pytest.raises(watch.MediaUpstreamError):
            service.media_get(session.sid, token)
        assert [call[0] for call in calls] == ['https://cdn.example/start']


def test_media_get_rejects_redirect_loop(monkeypatch):
    service = watch.WatchService()
    session = watch._MediaSession('L' * 16, 'hanime1', 'https://hanime1.me/watch?v=1', None)
    token = session.register('https://cdn.example/loop', kind='mp4')
    service._store_session(session)
    responses = {
        'https://cdn.example/loop': FakeResponse(
            status=302, headers={'Location': '/loop'}, chunks=[],
            url='https://cdn.example/loop'),
    }
    calls = install_transport(monkeypatch, responses)
    with pytest.raises(watch.MediaUpstreamError):
        service.media_get(session.sid, token)
    assert len(calls) == 6


def test_media_get_hls_does_not_register_private_child_urls(monkeypatch):
    service = watch.WatchService()
    session = watch._MediaSession('G' * 16, 'jable', 'https://jable.tv/videos/x/', None)
    manifest_url = 'https://cdn.example/index.m3u8'
    token = session.register(manifest_url, kind='hls')
    service._store_session(session)
    manifest = (
        '#EXTM3U\n#EXTINF:2,\nseg1.ts\n'
        '#EXTINF:2,\nhttps://127.0.0.1/private.ts\n'
        '#EXTINF:2,\nhttp://localhost/plain.ts\n'
    ).encode()
    responses = {
        manifest_url: FakeResponse(
            headers={'Content-Type': 'application/vnd.apple.mpegurl'},
            chunks=[manifest], url=manifest_url),
    }
    install_transport(monkeypatch, responses)
    result = service.media_get(session.sid, token)
    text = b''.join(result.chunks).decode('utf-8')
    result.close()
    assert 'https://127.0.0.1/private.ts' in text
    assert 'http://localhost/plain.ts' in text
    registered_urls = {key[0] for key in session.urls}
    assert 'https://127.0.0.1/private.ts' not in registered_urls
    assert 'http://localhost/plain.ts' not in registered_urls
    assert 'https://cdn.example/seg1.ts' in registered_urls


def test_media_get_hls_mislabeled_binary_streams_through(monkeypatch):
    service = watch.WatchService()
    session = watch._MediaSession('C' * 16, 'supjav', 'https://supjav.com/1.html', None)
    token = session.register('https://cdn.example/stream.txt', kind='hls', transform='supjav')
    service._store_session(session)
    response = FakeResponse(
        headers={'Content-Type': 'application/octet-stream'},
        chunks=[b'not a manifest'], url='https://cdn.example/stream.txt')
    install_transport(monkeypatch, {'https://cdn.example/stream.txt': response})
    result = service.media_get(session.sid, token)
    assert result.status == 200
    assert b''.join(result.chunks) == b'not a manifest'
    result.close()


def test_media_get_supjav_strips_fake_png_header(monkeypatch):
    service = watch.WatchService()
    session = watch._MediaSession('D' * 16, 'supjav', 'https://supjav.com/1.html', None)
    token = session.register(
        'https://cdn.example/seg.ts', kind='binary',
        headers={'Referer': 'https://embed.example/e/1',
                 'Origin': 'https://embed.example'},
        transform='supjav')
    service._store_session(session)
    packets = (b'\x47' + b'\x00' * 187) * 5
    payload = b'\x89PNG\r\n\x1a\n' + b'\x00' * 200 + packets
    response = FakeResponse(
        headers={'Content-Type': 'image/png'}, chunks=[payload],
        url='https://cdn.example/seg.ts')
    calls = install_transport(monkeypatch, {'https://cdn.example/seg.ts': response})
    result = service.media_get(session.sid, token)
    assert result.status == 200
    assert result.headers['Content-Type'] == 'video/mp2t'
    body = b''.join(result.chunks)
    assert body == packets
    assert result.headers['Content-Length'] == str(len(packets))
    result.close()
    sent_headers = calls[0][1]['headers']
    assert sent_headers['Referer'] == 'https://embed.example/e/1'
    assert sent_headers['Origin'] == 'https://embed.example'


def test_media_get_supjav_fake_header_without_ts_payload_fails(monkeypatch):
    service = watch.WatchService()
    session = watch._MediaSession('P' * 16, 'supjav', 'https://supjav.com/1.html', None)
    token = session.register('https://cdn.example/bad.ts', kind='binary',
                             transform='supjav')
    service._store_session(session)
    response = FakeResponse(
        headers={'Content-Type': 'image/png'},
        chunks=[b'\x89PNG\r\n\x1a\n' + b'garbage' * 40],
        url='https://cdn.example/bad.ts')
    install_transport(monkeypatch, {'https://cdn.example/bad.ts': response})
    with pytest.raises(watch.MediaUpstreamError):
        service.media_get(session.sid, token)


def test_media_get_supjav_short_key_is_not_treated_as_png(monkeypatch):
    service = watch.WatchService()
    session = watch._MediaSession('K' * 16, 'supjav', 'https://supjav.com/1.html', None)
    token = session.register('https://cdn.example/k.key', kind='binary',
                             transform='supjav')
    service._store_session(session)
    response = FakeResponse(
        headers={'Content-Type': 'application/octet-stream'},
        chunks=[b'0123456789abcdef'], url='https://cdn.example/k.key')
    install_transport(monkeypatch, {'https://cdn.example/k.key': response})
    result = service.media_get(session.sid, token)
    assert b''.join(result.chunks) == b'0123456789abcdef'
    result.close()


def test_media_get_unknown_tokens_raise_not_found():
    service = watch.WatchService()
    with pytest.raises(watch.MediaNotFound):
        service.media_get('missing-session', 'x' * 24)
    with pytest.raises(watch.MediaNotFound):
        service.media_get('..', '../etc/passwd')
    session = watch._MediaSession('E' * 16, 'hanime1', 'https://hanime1.me/watch?v=1', None)
    service._store_session(session)
    with pytest.raises(watch.MediaNotFound):
        service.media_get(session.sid, 'unknown-token-value')


def test_media_get_upstream_error_status(monkeypatch):
    service = watch.WatchService()
    session = watch._MediaSession('F' * 16, 'hanime1', 'https://hanime1.me/watch?v=1', None)
    token = session.register('https://cdn.example/v.mp4', kind='mp4')
    service._store_session(session)
    response = FakeResponse(status=403, chunks=[])
    install_transport(monkeypatch, {'https://cdn.example/v.mp4': response})
    with pytest.raises(watch.MediaUpstreamError):
        service.media_get(session.sid, token)
    assert response.closed is True


def test_session_registry_is_bounded(monkeypatch):
    service = watch.WatchService()
    monkeypatch.setattr(watch, '_MAX_SESSIONS', 2)
    for index in range(3):
        session = watch._MediaSession(
            f'{index:016d}', 'hanime1', 'https://hanime1.me/watch?v=1', None)
        service._store_session(session)
    assert list(service._sessions) == ['0000000000000001', '0000000000000002']


# ── WatchService.watch_info ──────────────────────────────────────────────
def test_watch_info_builds_relay_sources_and_normalizes(monkeypatch):
    raw_meta = {
        'title': '  Title  ',
        'cover': 'https://img.example/cover.jpg',
        'uploader': 'UploaderX',
        'genres': ['A', 'A', '', 5],
        'tags': ['T1'],
        'uploader_videos': {
            'name': ' UploaderX ',
            'total': 5,
            'items': [
                {'url': 'https://hanime1.me/watch?v=10', 'title': ' V1 ',
                 'thumbnail': 'https://img.example/v1.jpg', 'duration': '01:00'},
                {'url': 'https://hanime1.me/watch?v=10', 'title': 'duplicate'},
                {'url': 'https://evil.example/x', 'title': 'bad'},
                {'url': 'https://hanime1.me/watch?v=11', 'title': '',
                 'thumbnail': 'http://insecure.example/v2.jpg', 'duration': '02:00'},
            ],
        },
        'related': [
            {'url': 'https://hanime1.me/watch?v=2', 'title': 'R',
             'thumbnail': 'https://img.example/r.jpg', 'duration': '01:00'},
            {'url': 'https://evil.example/x', 'title': 'bad'},
        ],
    }
    specs = [
        {'url': 'https://cdn.example/v-1080.mp4', 'kind': 'mp4',
         'label': '1080p', 'height': 1080},
        {'url': 'javascript:alert(1)', 'kind': 'mp4'},
        {'url': 'https://cdn.example/v.m3u8', 'kind': 'hls', 'label': 'HLS'},
    ]
    monkeypatch.setattr(
        watch, '_collect_watch',
        lambda key, url: (raw_meta, lambda _u: {'Referer': url}, specs))
    service = watch.WatchService()
    result = service.watch_info('https://hanime1.me/watch?v=1')
    assert result['site'] == 'Hanime1'
    assert result['title'] == 'Title'
    assert result['cover'] == 'https://img.example/cover.jpg'
    assert result['genres'] == ['A']
    assert [source['label'] for source in result['sources']] == ['1080p', 'HLS']
    assert [source['kind'] for source in result['sources']] == ['mp4', 'hls']
    assert result['sources'][0]['height'] == 1080
    assert all(source['url'].startswith('/media/')
               for source in result['sources'])
    assert [item['url'] for item in result['related']] == [
        'https://hanime1.me/watch?v=2']
    assert result['uploader_videos'] == {
        'name': 'UploaderX',
        'total': 5,
        'items': [
            {'url': 'https://hanime1.me/watch?v=10', 'title': 'V1',
             'thumbnail': 'https://img.example/v1.jpg', 'duration': '01:00'},
            {'url': 'https://hanime1.me/watch?v=11',
             'title': 'https://hanime1.me/watch?v=11',
             'thumbnail': '', 'duration': '02:00'},
        ],
    }
    assert len(service._sessions) == 1


def test_watch_info_rejects_bad_urls_and_reports_errors(monkeypatch):
    service = watch.WatchService()
    with pytest.raises(ValueError):
        service.watch_info('http://hanime1.me/watch?v=1')
    with pytest.raises(ValueError):
        service.watch_info(123)

    monkeypatch.setattr(
        watch, '_collect_watch', lambda key, url: ({}, lambda _u: {}, []))
    with pytest.raises(watch.WatchError):
        service.watch_info('https://hanime1.me/watch?v=1')

    def blocked(key, url):
        raise watch.MirrorsBlockedError('https://secret.example/?token=x')

    monkeypatch.setattr(watch, '_collect_watch', blocked)
    with pytest.raises(watch.WatchError) as excinfo:
        service.watch_info('https://hanime1.me/watch?v=1')
    assert 'secret.example' not in str(excinfo.value)

    def raises(key, url):
        raise RuntimeError('Network/proxy connection failed: https://x.example/?k=v')

    monkeypatch.setattr(watch, '_collect_watch', raises)
    with pytest.raises(watch.WatchError) as excinfo:
        service.watch_info('https://hanime1.me/watch?v=1')
    assert 'x.example' not in str(excinfo.value)


# ── Desktop server routes ────────────────────────────────────────────────
class StubWatchService:
    def __init__(self):
        self.watch_calls = []
        self.media_calls = []
        self.error = None
        self.media = None

    def watch_info(self, url):
        if not isinstance(url, str):
            raise ValueError('Unsupported watch URL')
        self.watch_calls.append(url)
        if self.error is not None:
            raise self.error
        return {'url': url, 'title': 'ok'}

    def media_get(self, sid, token, range_header=''):
        self.media_calls.append((sid, token, range_header))
        if self.media is None:
            raise watch.MediaNotFound('Unknown media token')
        return self.media


@pytest.fixture
def watch_server():
    service = StubWatchService()
    server = make_server(service, TOKEN, port=0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f'http://127.0.0.1:{server.server_port}', service
    server.shutdown()
    server.server_close()


def _http(base, path, *, method='GET', data=None, auth=False, headers=None):
    body = None
    merged = dict(headers or {})
    if data is not None:
        body = json.dumps(data).encode('utf-8')
        merged['Content-Type'] = 'application/json'
    if auth:
        merged['Authorization'] = 'Bearer ' + TOKEN
    request = Request(base + path, data=body, headers=merged, method=method)
    try:
        with urlopen(request, timeout=10) as response:
            return response.status, dict(response.headers), response.read()
    except HTTPError as exc:
        return exc.code, dict(exc.headers), exc.read()


def test_server_watch_info_route(watch_server):
    base, service = watch_server
    url = 'https://hanime1.me/watch?v=409901'
    status, _headers, body = _http(
        base, '/api/watch/info', method='POST', data={'url': url}, auth=True)
    assert status == 200
    assert json.loads(body) == {'url': url, 'title': 'ok'}
    assert service.watch_calls == [url]

    assert _http(base, '/api/watch/info', method='POST',
                 data={'url': url})[0] == 401
    assert _http(base, '/api/watch/info', method='POST',
                 data={}, auth=True)[0] == 400
    assert _http(base, '/api/watch/info', method='POST',
                 data={'url': 123}, auth=True)[0] == 400
    assert _http(base, '/api/watch/info', method='POST',
                 data={'url': url, 'extra': 1}, auth=True)[0] == 400

    service.error = watch.WatchError('Access blocked')
    status, _headers, body = _http(
        base, '/api/watch/info', method='POST', data={'url': url}, auth=True)
    assert status == 503
    assert json.loads(body) == {'error': 'Access blocked'}


def test_server_hls_js_asset(watch_server):
    base, _service = watch_server
    status, headers, body = _http(base, '/hls.js')
    assert status == 200
    assert headers['Content-Type'].startswith('text/javascript')
    assert headers['Content-Length'] == str(len(body))
    assert body == HLS_JS.encode('utf-8')
    assert body.startswith(b'!function')
    assert 'media-src \'self\' blob:' in headers['Content-Security-Policy']


def test_server_artplayer_js_asset_and_bundled_css(watch_server):
    base, _service = watch_server
    status, headers, body = _http(base, '/artplayer.js')
    assert status == 200
    assert headers['Content-Type'].startswith('text/javascript')
    assert headers['Content-Length'] == str(len(body))
    assert body == ARTPLAYER_JS.encode('utf-8')
    assert ARTPLAYER_JS_VERSION == '5.4.0'
    assert 'ArtPlayer' in ARTPLAYER_JS
    # The stylesheet is served from /app.css; the bundle must not inject <style>.
    assert 'M("artplayer-style",Wt)' not in ARTPLAYER_JS
    assert '.art-video-player{' in ARTPLAYER_CSS
    from uav_downloader.web.desktop_ui import CSS
    assert '.art-video-player{' in CSS
    assert "script-src 'self'" in headers['Content-Security-Policy']


def test_server_media_route_streams_and_handles_errors(watch_server):
    base, service = watch_server
    sid = 'S' * 16
    token = 'T' * 24
    result = watch.MediaResponse(
        206,
        {'Content-Type': 'video/mp4', 'Content-Length': '4',
         'Content-Range': 'bytes 0-3/10', 'Accept-Ranges': 'bytes'},
        iter([b'ab', b'cd']))
    service.media = result
    status, headers, body = _http(
        base, f'/media/{sid}/{token}', headers={'Range': 'bytes=0-3'})
    assert status == 206
    assert headers['Content-Type'] == 'video/mp4'
    assert headers['Content-Range'] == 'bytes 0-3/10'
    assert headers['Accept-Ranges'] == 'bytes'
    assert headers['Cache-Control'] == 'no-store'
    assert body == b'abcd'
    assert service.media_calls[-1] == (sid, token, 'bytes=0-3')

    service.media = None
    assert _http(base, f'/media/{sid}/{token}')[0] == 404
    assert _http(base, '/media/short/token')[0] == 404
    assert _http(base, f'/media/{sid}/{token}?query=1')[0] == 400


def test_server_uses_http11_keep_alive_and_closes_unknown_length_media(
        watch_server):
    from http.client import HTTPConnection
    from urllib.parse import urlsplit

    base, service = watch_server
    parsed = urlsplit(base)
    conn = HTTPConnection(parsed.hostname, parsed.port, timeout=5)
    try:
        conn.request('GET', '/hls.js')
        first = conn.getresponse()
        assert first.version == 11
        first.read()
        # Reuse the same socket for a second request.
        conn.request('GET', '/manifest.webmanifest')
        second = conn.getresponse()
        assert second.status == 200 and second.version == 11
        second.read()
    finally:
        conn.close()

    service.media = watch.MediaResponse(
        200, {'Content-Type': 'video/mp4'}, iter([b'body']))
    conn = HTTPConnection(parsed.hostname, parsed.port, timeout=5)
    try:
        conn.request('GET', f'/media/{"S" * 16}/{"T" * 24}')
        response = conn.getresponse()
        assert response.status == 200
        assert response.getheader('Connection') == 'close'
        assert response.read() == b'body'
    finally:
        conn.close()

    conn = HTTPConnection(parsed.hostname, parsed.port, timeout=5)
    try:
        conn.request('GET', '/hls.js', body=b'x')
        response = conn.getresponse()
        assert response.status == 400
        assert response.read()
    finally:
        conn.close()


def test_server_media_route_returns_502_on_upstream_error(watch_server):
    base, service = watch_server

    class Failing:
        def media_get(self, sid, token, range_header=''):
            raise watch.MediaUpstreamError('Upstream failed')

    failing = make_server(Failing(), TOKEN, port=0)
    thread = threading.Thread(target=failing.serve_forever, daemon=True)
    thread.start()
    try:
        failing_base = f'http://127.0.0.1:{failing.server_port}'
        status, _headers, body = _http(
            failing_base, f'/media/{"S" * 16}/{"T" * 24}')
        assert status == 502
        assert json.loads(body) == {'error': 'Media unavailable'}
    finally:
        failing.shutdown()
        failing.server_close()
    assert service.media is None
