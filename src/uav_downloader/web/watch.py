"""In-app watch page: site metadata, playback sources and a local media relay.

The desktop SPA cannot rely on the remote sites' own players (CSP, cookies,
CORS and Cloudflare).  This module fetches a supported video page once, turns
its metadata into a small JSON document and exposes every playback URL through
an unguessable, server-side registry (``/media/<sid>/<token>``).  Manifests
are rewritten so HLS segment, key and init-section URIs stay on the local
origin; binary responses pass through (including Range/206) so seeking works.

Only URLs discovered from the five featured sites are ever registered, so the
relay is not an open proxy.
"""
from __future__ import annotations

import collections
import html
import os
import re
import secrets
import threading
import time
from http.cookiejar import DefaultCookiePolicy


class _NoCookiePolicy(DefaultCookiePolicy):
    def set_ok(self, cookie, request):
        return False

    def return_ok(self, cookie, request):
        return False
from datetime import date
from urllib.parse import parse_qsl, urljoin, urlsplit, urlunsplit

import requests
from bs4 import BeautifulSoup

try:  # Optional browser-impersonating transport used by some site modules.
    from curl_cffi import requests as _cffi_requests  # noqa: F401
except Exception:  # pragma: no cover - optional dependency
    _cffi_requests = None

from uav_downloader.core import config
from uav_downloader.sites import FEATURED_SITE_CLASSES, create_site
from uav_downloader.sites import hanime1 as hanime_mod
from uav_downloader.sites import huangguo as huangguo_mod
from uav_downloader.sites import jabletv as jable_mod
from uav_downloader.sites import missav as missav_mod
from uav_downloader.sites import supjav as supjav_mod
from uav_downloader.sites.base import MirrorsBlockedError, fetch_with_mirrors
from uav_downloader.sites.missav import _unpack_js_eval, enrich_missav_title
from uav_downloader.sites.supjav import _public_https_url, _strip_fake_header

SITE_NAMES = {
    'jable': 'JableTV',
    'missav': 'MissAV',
    'supjav': 'SupJav',
    'hanime1': 'Hanime1',
    'huangguo': 'Huangguo',
}

_BLOCKED_MESSAGE = 'Access blocked — try another mirror or later.'
_EMPTY_MESSAGE = (
    'Could not load the video page (blocked or the site layout changed).')
_NO_SOURCE_MESSAGE = 'No playable source was found for this video.'

_MAX_SESSIONS = 8
_MAX_TOKENS_PER_SESSION = 30000
_MAX_SOURCES = 8
_MAX_RELATED = 12
_MAX_TAGS = 30
_MAX_UPLOADER_VIDEOS = 120
_MAX_UPLOADER_PAGES = 2
_UPLOADER_CACHE_TTL = 300
_UPLOADER_CACHE_MAX = 32
_uploader_cache = collections.OrderedDict()
_uploader_cache_lock = threading.Lock()
_MAX_MANIFEST = 4 * 1024 * 1024
_MAX_SEGMENT = 64 * 1024 * 1024
_MEDIA_CACHE_BYTES = 96 * 1024 * 1024
_MEDIA_CACHE_ENTRY_MAX = 8 * 1024 * 1024
_MEDIA_CACHE_MAX_ENTRIES = 512
_MEDIA_POOL_CONNECTIONS = 8
_MEDIA_POOL_MAXSIZE = 24
_LOCAL_MAX_SUBTITLE = 16 * 1024 * 1024
_LOCAL_MIME_BY_EXT = {
    '.mp4': 'video/mp4',
    '.m4v': 'video/mp4',
    '.mov': 'video/quicktime',
    '.webm': 'video/webm',
    '.mkv': 'video/x-matroska',
    '.ts': 'video/mp2t',
    '.avi': 'video/x-msvideo',
    '.srt': 'application/x-subrip; charset=utf-8',
}

# Matches URI="..." / URI='...' attributes in HLS tags (EXT-X-KEY, EXT-X-MAP,
# EXT-X-MEDIA, EXT-X-I-FRAME-STREAM-INF, ...).
_URI_ATTR_RE = re.compile(r'''URI=(["'])([^"']*)\1''')
_DATE_RE = re.compile(r'(?<!\d)(20\d{2})[-/](\d{1,2})[-/](\d{1,2})(?!\d)')
_VIEWS_RE = re.compile(r'(?:觀看次數|观看次数)\s*[：:]?\s*([0-9][0-9,\.]*)')
_BAD_HEADER_RE = re.compile(r'[\r\n\x00-\x1f\x7f]')
_CONTROL_RE = re.compile(r'[\x00-\x1f\x7f]')
_RANGE_RE = re.compile(r'bytes=(?:[0-9]{1,20}-[0-9]{0,20}|-[0-9]{1,20})')


class WatchError(Exception):
    """User-facing watch failure (blocked, unavailable or no playable source)."""


class MediaNotFound(LookupError):
    """Unknown watch session / media token."""


class MediaUpstreamError(Exception):
    """The registered upstream media request failed."""


class MediaResponse:
    """A relayed upstream response ready to be streamed by the HTTP server."""

    __slots__ = ('status', 'headers', 'chunks', '_close')

    def __init__(self, status, headers, chunks, close=None):
        self.status = int(status)
        self.headers = dict(headers or {})
        self.chunks = chunks
        self._close = close

    def close(self):
        closer = self._close
        self._close = None
        if closer is not None:
            try:
                closer()
            except Exception:
                pass


def _clean(value, limit=4000):
    text = html.unescape(str(value or '')).replace('\xa0', ' ')
    text = _CONTROL_RE.sub(' ', text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text[:limit]


def _format_duration(seconds):
    try:
        if isinstance(seconds, bool):
            return ''
        total = int(float(seconds))
    except (TypeError, ValueError, OverflowError):
        return ''
    if total < 0 or total > 864000:
        return ''
    hours, remainder = divmod(total, 3600)
    minutes, secs = divmod(remainder, 60)
    if hours:
        return f'{hours}:{minutes:02d}:{secs:02d}'
    return f'{minutes:02d}:{secs:02d}'


def _normalize_date(value):
    match = _DATE_RE.search(str(value or ''))
    if not match:
        return ''
    year, month, day = (int(part) for part in match.groups())
    try:
        date(year, month, day)
    except ValueError:
        return ''
    return f'{year:04d}-{month:02d}-{day:02d}'


def _abs_url(base, raw):
    raw = html.unescape(str(raw or '')).strip()
    if not raw:
        return ''
    try:
        joined = urljoin(str(base or ''), raw)
        parsed = urlsplit(joined)
        if parsed.scheme.lower() not in ('http', 'https') or not parsed.hostname:
            return ''
        if parsed.username is not None or parsed.password is not None:
            return ''
        return urlunsplit((parsed.scheme, parsed.netloc, parsed.path,
                           parsed.query, ''))
    except ValueError:
        return ''


def _class_site_key(cls):
    name = getattr(cls, '__name__', '')
    if name.startswith('SiteJableTV'):
        return 'jable'
    return {
        'SiteMissAV': 'missav',
        'SiteSupJav': 'supjav',
        'SiteHanime1': 'hanime1',
        'SiteHuangguo': 'huangguo',
    }.get(name)


def site_key_for_url(url):
    """Return the lowercase watch site key for a supported URL, else None."""
    if not isinstance(url, str) or not url or len(url) > 2048:
        return None
    for cls in FEATURED_SITE_CLASSES:
        try:
            matched = cls.validate_url(url)
        except Exception:
            matched = None
        if matched:
            return _class_site_key(cls)
    return None


def validate_watch_url(url):
    """Validate an https watch page URL from one of the five featured sites."""
    if not isinstance(url, str):
        raise ValueError('Unsupported watch URL')
    value = url.strip()
    if not 1 <= len(value) <= 2048:
        raise ValueError('Unsupported watch URL')
    if _CONTROL_RE.search(value) or any(ch.isspace() for ch in value):
        raise ValueError('Unsupported watch URL')
    try:
        parsed = urlsplit(value)
        port = parsed.port
    except ValueError:
        raise ValueError('Unsupported watch URL') from None
    if (parsed.scheme.lower() != 'https' or not parsed.hostname
            or parsed.username is not None or parsed.password is not None
            or '@' in parsed.netloc or port is not None or parsed.fragment
            or parsed.netloc.lower() != parsed.hostname.lower()):
        raise ValueError('Unsupported watch URL')
    key = site_key_for_url(value)
    if not key:
        raise ValueError('Unsupported watch URL')
    return key


def _string_list(values, *, limit=_MAX_TAGS, item_limit=120):
    result = []
    if not isinstance(values, (list, tuple)):
        return result
    for value in values:
        if not isinstance(value, str):
            continue
        text = _clean(value, item_limit)
        if text and text not in result:
            result.append(text)
            if len(result) >= limit:
                break
    return result


def _related_items(items, url):
    result = []
    seen = set()
    for item in items or ():
        if not isinstance(item, dict):
            continue
        item_url = _abs_url(url, item.get('url'))
        if not item_url or item_url in seen or item_url == url:
            continue
        if site_key_for_url(item_url) is None:
            continue
        seen.add(item_url)
        thumbnail = _abs_url(url, item.get('thumbnail'))
        if thumbnail and not _public_https_url(thumbnail):
            thumbnail = ''
        result.append({
            'url': item_url,
            'title': _clean(item.get('title'), 300) or item_url,
            'thumbnail': thumbnail,
            'duration': _clean(item.get('duration'), 24),
            'author': _clean(item.get('author'), 120),
        })
        if len(result) >= _MAX_RELATED:
            break
    return result


def _normalize_uploader_videos(value, base_url, fallback_name=''):
    empty = {'name': '', 'total': 0, 'items': []}
    if not isinstance(value, dict):
        return empty
    name = _clean(value.get('name'), 120) or _clean(fallback_name, 120)
    raw_total = value.get('total')
    total = raw_total if isinstance(raw_total, int) and not isinstance(raw_total, bool) and raw_total > 0 else 0
    items = []
    seen = set()
    raw_items = value.get('items')
    if isinstance(raw_items, (list, tuple)):
        for item in raw_items:
            if not isinstance(item, dict):
                continue
            item_url = _abs_url(base_url, item.get('url'))
            if not item_url or item_url in seen or site_key_for_url(item_url) is None:
                continue
            seen.add(item_url)
            thumbnail = _abs_url(base_url, item.get('thumbnail'))
            if thumbnail and not _public_https_url(thumbnail):
                thumbnail = ''
            items.append({
                'url': item_url,
                'title': _clean(item.get('title'), 300) or item_url,
                'thumbnail': thumbnail,
                'duration': _clean(item.get('duration'), 24),
            })
            if len(items) >= _MAX_UPLOADER_VIDEOS:
                break
    if not items or not name:
        return empty
    if total < len(items):
        total = len(items)
    return {'name': name, 'total': total, 'items': items}


def _meta(site_key, url):
    return {
        'url': url,
        'site': SITE_NAMES.get(site_key, ''),
        'title': '',
        'cover': '',
        'description': '',
        'duration': '',
        'date': '',
        'views': '',
        'likes': '',
        'uploader': '',
        'genres': [],
        'tags': [],
        'uploader_videos': {'name': '', 'total': 0, 'items': []},
        'sources': [],
        'related': [],
    }


# ── Hanime1 ──────────────────────────────────────────────────────────────
def _hanime1_tag_term(anchor):
    """Return the searchable Hanime1 tag name, not its rendered count text."""
    href = anchor.get('href') if anchor is not None else ''
    if href:
        try:
            query = urlsplit(str(href)).query
        except ValueError:
            query = ''
        for key, value in parse_qsl(query, keep_blank_values=False):
            if key in ('tags[]', 'query'):
                term = _clean(value, 120).lstrip('#').strip()
                if term:
                    return term
    text = _clean(anchor.get_text(' ', strip=True) if anchor is not None else '', 120)
    text = text.lstrip('#').strip()
    return re.sub(r'\s*[（(]\d+[)）]\s*$', '', text).strip()


def _hanime1_uploader_url(raw, base_url):
    value = _abs_url(base_url, raw)
    if not value:
        return ''
    try:
        parsed = urlsplit(value)
        port = parsed.port
        host = (parsed.hostname or '').lower()
    except ValueError:
        return ''
    if (parsed.scheme.lower() != 'https'
            or host not in {'hanime1.me', 'www.hanime1.me'}
            or port not in (None, 443)
            or parsed.username is not None or parsed.password is not None):
        return ''
    match = re.fullmatch(r'/user/(\d+)(?:/uploaded)?/?', parsed.path)
    if not match:
        return ''
    return f'{hanime_mod.HANIME1_ROOT}/user/{match.group(1)}/uploaded'


def _hanime1_uploader_videos(soup, page_url, fallback_name=''):
    info = {'name': '', 'total': 0, 'url': '', 'items': []}
    playlist = soup.select_one('.video-playlist-wrapper')
    if playlist is None:
        return info
    top = playlist.select_one('.video-playlist-top')
    if top is not None:
        user_link = top.select_one('a[href*="/user/"]')
        if user_link is not None:
            info['name'] = _clean(user_link.get_text(' ', strip=True), 120)
        total_match = re.search(r'([\d,]+)\s*部影片', top.get_text(' ', strip=True))
        if total_match:
            try:
                info['total'] = int(total_match.group(1).replace(',', ''))
            except ValueError:
                info['total'] = 0
    link = (playlist.select_one('#playlist-footer[href]')
            or playlist.select_one('a[href*="/user/"][href*="uploaded"]')
            or playlist.select_one('a[href*="/user/"]'))
    if link is not None:
        info['url'] = _hanime1_uploader_url(link.get('href'), page_url)
    items = []
    seen = set()
    for card in playlist.select('.playlist-video-card'):
        anchor = (card.select_one('h4.video-title a[href]')
                  or card.select_one('a[href*="/watch?v="]'))
        if anchor is None:
            continue
        item_url = _abs_url(page_url, anchor.get('href'))
        video_id = hanime_mod.SiteHanime1.validate_url(item_url)
        if not video_id:
            continue
        item_url = f'{hanime_mod.HANIME1_ROOT}/watch?v={video_id}'
        if item_url in seen:
            continue
        seen.add(item_url)
        title_el = card.select_one('h4.video-title') or card.select_one('.video-title')
        image = card.select_one('img.main-thumb, img[data-src], img[src]')
        thumb_raw = (image.get('data-src') or image.get('src') or '') if image else ''
        thumbnail = _abs_url(page_url, thumb_raw)
        if thumbnail and not _public_https_url(thumbnail):
            thumbnail = ''
        duration_el = card.select_one('.duration')
        items.append({
            'url': item_url,
            'title': _clean(title_el.get_text(' ', strip=True), 300) if title_el else '',
            'thumbnail': thumbnail,
            'duration': _clean(duration_el.get_text(' ', strip=True), 24) if duration_el else '',
        })
        if len(items) >= _MAX_UPLOADER_VIDEOS:
            break
    info['items'] = items
    if not info['name']:
        info['name'] = _clean(fallback_name, 120)
    if not info['total'] and items:
        info['total'] = len(items)
    if not items:
        info['name'] = ''
        info['total'] = 0
        info['url'] = ''
    return info


def _parse_hanime1_page(content, url):
    meta = _meta('hanime1', url)
    soup = BeautifulSoup(content, 'html.parser')
    meta['title'] = _clean(hanime_mod._extract_title(soup), 500)
    meta['cover'] = _abs_url(url, hanime_mod._extract_image(soup) or '')
    meta['date'] = hanime_mod._extract_published_date(soup)

    duration_meta = soup.select_one('meta[property="og:video:duration"][content]')
    if duration_meta:
        meta['duration'] = _format_duration(duration_meta.get('content'))

    text = soup.get_text(' ', strip=True)
    views_match = _VIEWS_RE.search(text)
    if views_match:
        meta['views'] = views_match.group(1).replace(',', '')

    like_btn = soup.select_one('button.video-like-btn')
    if like_btn is not None:
        like_text = _clean(like_btn.get_text(' ', strip=True), 80)
        like_text = re.sub(r'^\s*thumb_up\s*', '', like_text, flags=re.I)
        meta['likes'] = like_text

    artist = soup.select_one('#video-artist-name')
    if artist is not None:
        meta['uploader'] = _clean(artist.get_text(' ', strip=True), 120)
    if not meta['uploader']:
        for anchor in soup.select('a[href*="/user/"]'):
            value = _clean(anchor.get_text(' ', strip=True), 120)
            if value:
                meta['uploader'] = value
                break

    info_row = None
    if artist is not None:
        info_row = artist.find_parent('div', class_='video-details-wrapper')
    if info_row is None:
        for row in soup.select('.video-details-wrapper'):
            if row.select_one('a[href*="genre="]'):
                info_row = row
                break
    genres = []
    if info_row is not None:
        for anchor in info_row.select('a[href*="genre="]'):
            value = _clean(anchor.get_text(' ', strip=True), 80)
            if value and value not in genres:
                genres.append(value)
    meta['genres'] = genres[:_MAX_TAGS]

    tags = []
    wrapper = soup.select_one('.video-tags-wrapper')
    if wrapper is not None:
        for anchor in wrapper.select('.single-video-tag a[href], a[href]'):
            term = _hanime1_tag_term(anchor)
            if term and term.casefold() not in {'add', 'remove'} and term not in tags:
                tags.append(term)
    meta['tags'] = tags[:_MAX_TAGS]
    meta['uploader_videos'] = _hanime1_uploader_videos(soup, url, meta['uploader'])

    caption = soup.select_one('.video-caption-text')
    if caption is not None:
        meta['description'] = _clean(caption.get_text(' ', strip=True), 4000)
    if not meta['description']:
        description = soup.select_one('meta[name="description"][content]')
        if description is not None:
            meta['description'] = _clean(description.get('content'), 4000)

    raw_sources = []
    seen_heights = set()
    for item in hanime_mod._extract_sources(soup):
        if not isinstance(item, dict):
            continue
        height = item.get('height') if isinstance(item.get('height'), int) else None
        if height is not None:
            if height in seen_heights:
                continue
            seen_heights.add(height)
        raw_sources.append({
            'url': str(item.get('url') or '').strip(),
            'kind': 'mp4',
            'label': f'{height}p' if height else 'MP4',
            'height': height,
            'transform': '',
        })
    raw_sources.sort(key=lambda entry: entry.get('height') or -1, reverse=True)

    related = []
    seen = set()
    for card in soup.select('.video-item-container'):
        if 'playlist-video-card' in (card.get('class') or []):
            continue
        anchor = (card.select_one('h4.video-title a[href]')
                  or card.select_one('a.video-link[href]')
                  or card.select_one('a[href]'))
        if anchor is None:
            continue
        raw_url = _abs_url(url, anchor.get('href'))
        video_id = hanime_mod.SiteHanime1.validate_url(raw_url)
        if not video_id:
            continue
        video_url = f'{hanime_mod.HANIME1_ROOT}/watch?v={video_id}'
        if video_url in seen or video_url == url:
            continue
        seen.add(video_url)
        title_el = card.select_one('h4.video-title') or card.select_one('.title')
        image = card.select_one('img.main-thumb, img[data-src], img[src]')
        thumb_raw = (image.get('data-src') or image.get('src') or '') if image else ''
        thumb = _abs_url(url, thumb_raw)
        if thumb and not _public_https_url(thumb):
            thumb = ''
        duration_el = card.select_one('.duration')
        author_el = card.select_one('.meta-author a')
        related.append({
            'url': video_url,
            'title': _clean(title_el.get_text(' ', strip=True), 300) if title_el else '',
            'thumbnail': thumb,
            'duration': _clean(duration_el.get_text(' ', strip=True), 24) if duration_el else '',
            'author': _clean(author_el.get_text(' ', strip=True), 120) if author_el else '',
        })
        if len(related) >= _MAX_RELATED:
            break
    meta['related'] = _related_items(related, url)
    return meta, raw_sources


def _cached_uploader_videos(url):
    now = time.monotonic()
    with _uploader_cache_lock:
        entry = _uploader_cache.get(url)
        if entry is None:
            return None
        expires, items = entry
        if expires <= now:
            _uploader_cache.pop(url, None)
            return None
        _uploader_cache.move_to_end(url)
        return list(items)


def _store_uploader_videos(url, items):
    if not url or not items:
        return
    with _uploader_cache_lock:
        _uploader_cache[url] = (time.monotonic() + _UPLOADER_CACHE_TTL, list(items))
        _uploader_cache.move_to_end(url)
        while len(_uploader_cache) > _UPLOADER_CACHE_MAX:
            _uploader_cache.popitem(last=False)


def _fetch_hanime1_uploader_videos(scraper, info):
    """Best-effort full uploader list; keeps the in-page playlist as fallback."""
    if not isinstance(info, dict):
        return info
    url = info.get('url') or ''
    items = info.get('items') if isinstance(info.get('items'), list) else []
    total = info.get('total') if isinstance(info.get('total'), int) else 0
    target = min(total if total > 0 else _MAX_UPLOADER_VIDEOS, _MAX_UPLOADER_VIDEOS)
    if not url or len(items) >= target:
        return info
    cached = _cached_uploader_videos(url)
    if cached:
        if len(cached) > len(items):
            info['items'] = cached[:target]
        return info
    collected = []
    seen = set()
    for page in range(1, _MAX_UPLOADER_PAGES + 1):
        if len(collected) >= target:
            break
        page_url = url if page == 1 else f'{url}?page={page}'
        try:
            response = hanime_mod._request(scraper, page_url, timeout=20)
            if int(getattr(response, 'status_code', 0) or 0) != 200:
                break
            page_items = hanime_mod._parse_videos(
                BeautifulSoup(getattr(response, 'content', b'') or b'', 'html.parser'))
        except Exception:
            break
        if not page_items:
            break
        added = 0
        for entry in page_items:
            item_url = entry.get('url') if isinstance(entry, dict) else ''
            if not isinstance(item_url, str) or not item_url or item_url in seen:
                continue
            if hanime_mod.SiteHanime1.validate_url(item_url) is None:
                continue
            seen.add(item_url)
            thumbnail = entry.get('thumbnail') if isinstance(entry.get('thumbnail'), str) else ''
            if thumbnail and not _public_https_url(thumbnail):
                thumbnail = ''
            collected.append({
                'url': item_url,
                'title': _clean(entry.get('title'), 300),
                'thumbnail': thumbnail,
                'duration': _clean(entry.get('duration'), 24),
            })
            added += 1
            if len(collected) >= target:
                break
        if not added:
            break
    if collected and len(collected) >= len(items):
        info['items'] = collected
        if len(collected) >= target:
            _store_uploader_videos(url, collected)
    return info


# ── JableTV ──────────────────────────────────────────────────────────────
def parse_jable_page(text, url):
    meta = _meta('jable', url)
    soup = BeautifulSoup(text, 'html.parser')

    title_meta = soup.select_one('meta[property="og:title"][content]')
    if title_meta is not None:
        meta['title'] = _clean(title_meta.get('content'), 500)
    image_meta = soup.select_one('meta[property="og:image"][content]')
    if image_meta is not None:
        meta['cover'] = _abs_url(url, image_meta.get('content'))
    description_meta = soup.select_one('meta[property="og:description"][content]')
    if description_meta is not None:
        meta['description'] = _clean(description_meta.get('content'), 4000)
    duration_meta = soup.select_one('meta[property="og:video:duration"][content]')
    if duration_meta is not None:
        meta['duration'] = _format_duration(duration_meta.get('content'))

    info = soup.select_one('section.video-info')
    if info is not None:
        info_text = info.get_text(' ', strip=True)
        meta['date'] = _normalize_date(info_text)
        if not meta['title']:
            heading = info.select_one('h4')
            if heading is not None:
                meta['title'] = _clean(heading.get_text(' ', strip=True), 500)
        h6 = info.select_one('.header-left h6') or info.select_one('h6')
        if h6 is not None:
            spans = [_clean(span.get_text(' ', strip=True), 80)
                     for span in h6.select('span.mr-3')]
            spans = [value for value in spans if value]
            if len(spans) >= 2:
                meta['views'] = spans[1]
            else:
                for value in spans:
                    if any(ch.isdigit() for ch in value):
                        meta['views'] = value
                        break
        fav = info.select_one('button.fav .count') or info.select_one('button.fav')
        if fav is not None:
            meta['likes'] = _clean(fav.get_text(' ', strip=True), 40)
        models = []
        for anchor in info.select('.models a'):
            title_el = anchor.select_one('[title]')
            name = _clean(title_el.get('title'), 120) if title_el is not None else ''
            if not name:
                name = _clean(anchor.get_text(' ', strip=True), 120)
            if name and name not in models:
                models.append(name)
        meta['uploader'] = ', '.join(models)[:200]
        genres = []
        tags = []
        for anchor in info.select('h5.tags a'):
            value = _clean(anchor.get_text(' ', strip=True), 120)
            if not value:
                continue
            if 'cat' in (anchor.get('class') or []):
                if value not in genres:
                    genres.append(value)
            elif value not in tags:
                tags.append(value)
        meta['genres'] = genres[:_MAX_TAGS]
        meta['tags'] = [tag for tag in tags if tag not in genres][:_MAX_TAGS]

    parsed = jable_mod.SiteJableTV._parse_page(text)
    raw_sources = []
    if parsed:
        page_title, page_image, m3u8_url = parsed
        if not meta['title']:
            meta['title'] = _clean(page_title, 500)
        if not meta['cover']:
            meta['cover'] = _abs_url(url, page_image)
        raw_sources.append({
            'url': m3u8_url, 'kind': 'hls', 'label': 'HLS', 'transform': '',
        })

    related = []
    seen = set()
    for card in soup.select('div.video-img-box'):
        detail = card.select_one('div.detail')
        title_anchor = None
        if detail is not None:
            title_anchor = (detail.select_one('h6.title a[href]')
                            or detail.select_one('h6 a[href]'))
        cover_anchor = card.select_one('.img-box a[href]')
        href = ''
        for candidate in (cover_anchor, title_anchor):
            if candidate is not None and candidate.get('href'):
                href = candidate.get('href')
                break
        if not href:
            continue
        candidate_url = _abs_url(url, href)
        candidate_url = re.sub(
            r'^(https://[^/]+)/s\d+(?=/videos/)', r'\1', candidate_url)
        if not candidate_url or candidate_url in seen or candidate_url == url:
            continue
        if site_key_for_url(candidate_url) != 'jable':
            continue
        seen.add(candidate_url)
        image = card.select_one('img')
        thumb_raw = (image.get('data-src') or image.get('src') or '') if image else ''
        thumb = _abs_url(url, thumb_raw)
        if thumb and not _public_https_url(thumb):
            thumb = ''
        duration_el = card.select_one('span.label')
        title_el = title_anchor or card.select_one('h6.title a') or card.select_one('h6 a')
        related.append({
            'url': candidate_url,
            'title': _clean(title_el.get_text(' ', strip=True), 300) if title_el else '',
            'thumbnail': thumb,
            'duration': _clean(duration_el.get_text(' ', strip=True), 24) if duration_el else '',
            'author': '',
        })
        if len(related) >= _MAX_RELATED:
            break
    meta['related'] = _related_items(related, url)
    return meta, raw_sources


# ── MissAV ───────────────────────────────────────────────────────────────
def _missav_links(soup, path, prefixes):
    values = []
    for anchor in soup.select(f'a[href*="{path}"]'):
        href = str(anchor.get('href') or '')
        try:
            parsed = urlsplit(href)
        except ValueError:
            continue
        tail = parsed.path.rstrip('/').rsplit('/', 1)[-1]
        if not tail or tail.casefold() == 'ranking':
            continue
        text = _clean(anchor.get_text(' ', strip=True), 120)
        if not text:
            continue
        parent = anchor.parent
        parent_text = _clean(parent.get_text(' ', strip=True), 80) if parent else ''
        if not any(parent_text.startswith(prefix) for prefix in prefixes):
            continue
        if text not in values:
            values.append(text)
    return values


def parse_missav_page(text, url):
    meta = _meta('missav', url)
    soup = BeautifulSoup(text, 'html.parser')

    title_meta = soup.select_one('meta[property="og:title"][content]')
    raw_title = title_meta.get('content') if title_meta is not None else ''
    if not raw_title:
        heading = soup.select_one('h1')
        raw_title = heading.get_text(' ', strip=True) if heading else ''
    meta['title'] = _clean(enrich_missav_title(_clean(raw_title, 500), url), 500)
    image_meta = soup.select_one('meta[property="og:image"][content]')
    if image_meta is not None:
        meta['cover'] = _abs_url(url, image_meta.get('content'))
    description_meta = (soup.select_one('meta[property="og:description"][content]')
                        or soup.select_one('meta[name="description"][content]'))
    if description_meta is not None:
        meta['description'] = _clean(description_meta.get('content'), 4000)
    duration_meta = soup.select_one('meta[property="og:video:duration"][content]')
    if duration_meta is not None:
        meta['duration'] = _format_duration(duration_meta.get('content'))
    release_meta = soup.select_one('meta[property="og:video:release_date"][content]')
    if release_meta is not None:
        meta['date'] = _normalize_date(release_meta.get('content'))

    actors = [_clean(node.get('content'), 120)
              for node in soup.select('meta[property="og:video:actor"][content]')]
    actors = [actor for actor in actors if actor]
    if actors:
        meta['uploader'] = ', '.join(actors)[:200]

    genres = _missav_links(soup, '/genres/', ('類型', '类型'))
    if not genres:
        keywords = soup.select_one('meta[name="keywords"][content]')
        if keywords is not None:
            genres = [part.strip() for part in str(keywords.get('content') or '').split(',')
                      if part.strip() and part.strip() not in actors]
    meta['genres'] = genres[:_MAX_TAGS]

    actresses = _missav_links(soup, '/actresses/', ('女優', '女优'))
    makers = _missav_links(soup, '/makers/', ('發行商', '发行商'))
    labels = _missav_links(soup, '/labels/', ('標籤', '标签'))
    tags = []
    for value in actresses + makers + labels:
        if value not in tags and value not in genres:
            tags.append(value)
    meta['tags'] = tags[:_MAX_TAGS]

    raw_sources = []
    for script in re.findall(r'<script[^>]*>(.*?)</script>', text, re.DOTALL):
        if 'eval(function' not in script or 'm3u8' not in script:
            continue
        unpacked = _unpack_js_eval(script)
        if not unpacked:
            continue
        match = re.search(
            r"source\s*=\s*[\\']*(https?://[^'\\;\s]+\.m3u8)", unpacked)
        if not match:
            match = re.search(r'(https?://[^\'\\;\s]+\.m3u8)', unpacked)
        if match:
            raw_sources.append({
                'url': match.group(1), 'kind': 'hls', 'label': 'HLS',
                'transform': '',
            })
            break
    if not raw_sources:
        fallback = re.search(r'https?://[^\s"\'<>]+\.m3u8', text)
        if fallback:
            raw_sources.append({
                'url': fallback.group(0), 'kind': 'hls', 'label': 'HLS',
                'transform': '',
            })
    return meta, raw_sources


# ── SupJav ───────────────────────────────────────────────────────────────
def parse_supjav_page(text, url):
    meta = _meta('supjav', url)
    soup = BeautifulSoup(text, 'html.parser')

    title_meta = soup.select_one('meta[property="og:title"][content]')
    title = _clean(title_meta.get('content'), 500) if title_meta is not None else ''
    if not title:
        title = _clean(supjav_mod._extract_title(soup), 500)
    meta['title'] = title
    image_meta = soup.select_one('meta[property="og:image"][content]')
    if image_meta is not None:
        meta['cover'] = _abs_url(url, image_meta.get('content'))
    description_meta = (soup.select_one('meta[property="og:description"][content]')
                        or soup.select_one('meta[name="description"][content]'))
    if description_meta is not None:
        meta['description'] = _clean(description_meta.get('content'), 4000)
    duration_meta = soup.select_one('meta[property="og:video:duration"][content]')
    if duration_meta is not None:
        meta['duration'] = _format_duration(duration_meta.get('content'))
    release_meta = (soup.select_one('meta[property="og:video:release_date"][content]')
                    or soup.select_one('meta[property="article:published_time"][content]'))
    if release_meta is not None:
        meta['date'] = _normalize_date(release_meta.get('content'))
    if not meta['date']:
        container = soup.select_one('main, .video-info, .video-details, article')
        if container is not None:
            meta['date'] = _normalize_date(
                container.get_text(' ', strip=True)[:2000])

    tag_container = soup.select_one('.video-tags, .tags, .tag-list')
    tags = []
    if tag_container is not None:
        for anchor in tag_container.select('a[href]'):
            value = _clean(anchor.get_text(' ', strip=True), 120)
            if value and value not in tags:
                tags.append(value)
    meta['tags'] = tags[:_MAX_TAGS]

    related = []
    for item in supjav_mod._parse_videos(soup):
        if not isinstance(item, dict):
            continue
        item_url = _abs_url(url, item.get('url'))
        if not item_url or site_key_for_url(item_url) != 'supjav':
            continue
        thumbnail = _abs_url(url, item.get('thumbnail'))
        if thumbnail and not _public_https_url(thumbnail):
            thumbnail = ''
        related.append({
            'url': item_url,
            'title': _clean(item.get('title'), 300),
            'thumbnail': thumbnail,
            'duration': _clean(item.get('duration'), 24),
            'author': '',
        })
    meta['related'] = _related_items(related, url)
    return meta, []


# ── Huangguo ─────────────────────────────────────────────────────────────
def parse_huangguo_page(soup, url):
    meta = _meta('huangguo', url)
    try:
        data = huangguo_mod._initial_data(soup, url)
    except Exception:
        data = {}
    if not isinstance(data, dict):
        data = {}
    tracking = data.get('tracking') if isinstance(data.get('tracking'), dict) else {}
    tracking_video = (data.get('trackingVideo')
                      if isinstance(data.get('trackingVideo'), dict) else {})

    meta['title'] = _clean(data.get('title'), 500)
    if not meta['title']:
        heading = soup.select_one('h1')
        meta['title'] = _clean(heading.get_text(' ', strip=True), 500) if heading else ''
    cover_raw = data.get('coverSrc') or data.get('posterSrc') or ''
    if not cover_raw:
        image_meta = soup.select_one('meta[property="og:image"][content]')
        cover_raw = image_meta.get('content') if image_meta is not None else ''
    meta['cover'] = _abs_url(url, cover_raw)
    meta['description'] = _clean(data.get('description'), 4000)
    meta['duration'] = (_format_duration(tracking.get('drama_duration'))
                        or _format_duration(tracking_video.get('video_duration')))
    meta['date'] = (_normalize_date(data.get('time'))
                    or _normalize_date(huangguo_mod._detail_date(soup, data)))
    meta['views'] = _clean(data.get('views'), 40)
    meta['likes'] = _clean(data.get('videoLikes') or data.get('likes') or '', 40)
    meta['uploader'] = _clean(data.get('author'), 120)

    genres = []
    type_name = _clean(
        tracking.get('drama_type_name') or tracking_video.get('video_type_name'), 80)
    if type_name:
        genres.append(type_name)
    breadcrumb = data.get('breadcrumb')
    if isinstance(breadcrumb, list):
        for crumb in breadcrumb:
            if isinstance(crumb, dict):
                value = _clean(crumb.get('name'), 80)
                if value and value not in genres:
                    genres.append(value)
    meta['genres'] = genres[:_MAX_TAGS]
    tags = data.get('tags') if isinstance(data.get('tags'), list) else []
    meta['tags'] = _string_list(tags)

    related = []
    seen = set()
    for card in soup.select('div.hg-drama-card'):
        anchor = (card.select_one('a.hg-drama-card__cover-link[href]')
                  or card.select_one('.hg-drama-card__title a[href]')
                  or card.select_one('a[href]'))
        if anchor is None:
            continue
        try:
            candidate = huangguo_mod.canonical_url(urljoin(url, anchor.get('href', '')))
        except Exception:
            candidate = ''
        if not candidate or candidate == url or candidate in seen:
            continue
        seen.add(candidate)
        title_el = (card.select_one('.hg-drama-card__title a')
                    or card.select_one('.hg-drama-card__title'))
        image = card.select_one('img[data-src], img[src]')
        thumb_raw = ''
        if image is not None:
            thumb_raw = image.get('data-src') or image.get('src') or ''
            if '/static/web/images/' in str(thumb_raw):
                thumb_raw = image.get('data-src') or ''
        thumb = _abs_url(url, thumb_raw)
        if thumb and not _public_https_url(thumb):
            thumb = ''
        related.append({
            'url': candidate,
            'title': _clean(title_el.get_text(' ', strip=True), 300) if title_el else '',
            'thumbnail': thumb,
            'duration': '',
            'author': '',
        })
        if len(related) >= _MAX_RELATED:
            break
    meta['related'] = _related_items(related, url)
    return meta, []


# ── Media relay registry ─────────────────────────────────────────────────
class _MediaSession:
    """Per-watch-page token registry: opaque token -> upstream URL + headers."""

    def __init__(self, sid, site_key, page_url, header_fn=None):
        self.sid = sid
        self.site_key = site_key
        self.page_url = page_url
        self.header_fn = header_fn
        self.tokens = collections.OrderedDict()
        self.urls = {}
        self._lock = threading.Lock()

    @staticmethod
    def _sanitize_headers(headers):
        cleaned = {}
        if isinstance(headers, dict):
            for key, value in headers.items():
                name = str(key)
                text = str(value)
                if (_BAD_HEADER_RE.search(name) or _BAD_HEADER_RE.search(text)
                        or not name or len(name) > 128 or len(text) > 4096):
                    continue
                cleaned[name] = text
        return cleaned

    def headers_for(self, url, extra=None):
        merged = {}
        factory = self.header_fn
        if callable(factory):
            try:
                supplied = factory(url) or {}
            except Exception:
                supplied = {}
            merged.update(self._sanitize_headers(supplied))
        if extra:
            merged.update(self._sanitize_headers(extra))
        return merged

    def register(self, url, *, kind='binary', headers=None, transform=''):
        if kind not in ('hls', 'mp4', 'binary'):
            kind = 'binary'
        if transform not in ('', 'supjav'):
            transform = ''
        extra = self._sanitize_headers(headers)
        key = (url, kind, transform, tuple(sorted(extra.items())))
        with self._lock:
            token = self.urls.get(key)
            if token is not None:
                self.tokens.move_to_end(token)
                return token
            token = secrets.token_urlsafe(18)
            while token in self.tokens:
                token = secrets.token_urlsafe(18)
            self.urls[key] = token
            self.tokens[token] = {
                'url': url,
                'kind': kind,
                'transform': transform,
                'extra': extra,
            }
            while len(self.tokens) > _MAX_TOKENS_PER_SESSION:
                old_token, _ = self.tokens.popitem(last=False)
                self.urls = {k: v for k, v in self.urls.items()
                             if v != old_token}
            return token

    def resolve(self, token):
        with self._lock:
            record = self.tokens.get(token)
            if record is not None:
                self.tokens.move_to_end(token)
            return record

    def path_for(self, token):
        return f'/media/{self.sid}/{token}'


class _LocalMediaSession:
    """Per-library-item token registry for local video + subtitle files."""

    def __init__(self, sid):
        self.sid = sid
        self.tokens = collections.OrderedDict()
        self._lock = threading.Lock()

    def register(self, path, *, kind='mp4', content_type='', name=''):
        with self._lock:
            token = secrets.token_urlsafe(18)
            while token in self.tokens:
                token = secrets.token_urlsafe(18)
            self.tokens[token] = {
                'local': True,
                'path': path,
                'kind': kind,
                'content_type': content_type,
                'name': name,
            }
            while len(self.tokens) > _MAX_TOKENS_PER_SESSION:
                self.tokens.popitem(last=False)
            return token

    def resolve(self, token):
        with self._lock:
            return self.tokens.get(token)

    def path_for(self, token):
        return f'/media/{self.sid}/{token}'


def _local_content_type(path):
    ext = os.path.splitext(str(path or ''))[1].lower()
    return _LOCAL_MIME_BY_EXT.get(ext, 'application/octet-stream')


def _local_media_response(record, range_header):
    """Serve a registered local file with HTTP Range support (video seek)."""
    path = str(record.get('path') or '')
    if not path or os.path.islink(path) or not os.path.isfile(path):
        raise MediaNotFound('Local file is unavailable')
    try:
        size = os.path.getsize(path)
    except OSError:
        raise MediaNotFound('Local file is unavailable') from None
    content_type = record.get('content_type') or _local_content_type(path)
    headers = {
        'Content-Type': content_type,
        'Accept-Ranges': 'bytes',
    }
    start, end = 0, size - 1
    status = 200
    raw = range_header if isinstance(range_header, str) else ''
    if len(raw) > 64 or '\r' in raw or '\n' in raw:
        raw = ''
    if raw.startswith('bytes=') and ',' not in raw:
        match = re.fullmatch(r'bytes=(\d*)-(\d*)', raw.strip())
        if match and (match.group(1) or match.group(2)):
            if match.group(1) == '':
                suffix = int(match.group(2))
                if suffix > 0:
                    start = max(0, size - suffix)
                    end = size - 1
                else:
                    start = size
            else:
                start = int(match.group(1))
                end = int(match.group(2)) if match.group(2) else size - 1
                if end >= size:
                    end = size - 1
            if size == 0 or start >= size or end < start:
                headers['Content-Range'] = f'bytes */{size}'
                headers['Content-Length'] = '0'
                return MediaResponse(416, headers, iter(()))
            status = 206
            headers['Content-Range'] = f'bytes {start}-{end}/{size}'
    if size == 0:
        headers['Content-Length'] = '0'
        return MediaResponse(200, headers, iter(()))
    length = end - start + 1
    headers['Content-Length'] = str(length)
    try:
        handle = open(path, 'rb')
        handle.seek(start)
    except OSError:
        raise MediaNotFound('Local file is unavailable') from None

    def _chunks():
        remaining = length
        while remaining > 0:
            block = handle.read(min(256 * 1024, remaining))
            if not block:
                break
            remaining -= len(block)
            yield block

    return MediaResponse(status, headers, _chunks(), close=handle.close)


def rewrite_playlist(text, base_url, register):
    """Rewrite every segment/key/init/variant URI to a relayed token path."""
    is_master = '#EXT-X-STREAM-INF' in text
    output = []
    for line in str(text or '').splitlines():
        stripped = line.strip()
        if not stripped:
            output.append(line)
            continue
        if stripped.startswith('#'):
            if 'URI=' in line:
                tag = stripped.lstrip('#').upper()
                wants_hls = is_master and tag.startswith(
                    ('EXT-X-MEDIA:', 'EXT-X-I-FRAME-STREAM-INF:'))

                def _replace_attribute(match, wants_hls=wants_hls):
                    raw = html.unescape(match.group(2)).strip()
                    if not raw:
                        return match.group(0)
                    try:
                        absolute = urljoin(base_url, raw)
                        scheme = urlsplit(absolute).scheme.lower()
                    except ValueError:
                        return match.group(0)
                    if scheme not in ('http', 'https'):
                        return match.group(0)
                    path = urlsplit(absolute).path.lower()
                    kind = 'hls' if (wants_hls or path.endswith('.m3u8')) else 'binary'
                    return f'URI="{register(absolute, kind)}"'

                line = _URI_ATTR_RE.sub(_replace_attribute, line)
            output.append(line)
            continue
        try:
            absolute = urljoin(base_url, stripped)
            scheme = urlsplit(absolute).scheme.lower()
        except ValueError:
            output.append(line)
            continue
        if scheme not in ('http', 'https'):
            output.append(line)
            continue
        kind = 'hls' if is_master else 'binary'
        output.append(register(absolute, kind))
    return '\n'.join(output) + '\n'


def _new_http_session():
    session = requests.Session()
    try:
        session.trust_env = False
    except Exception:
        pass
    try:
        # Media relay requests are anonymous; never persist upstream cookies
        # across tokens, watch sessions or concurrent threads.
        jar = requests.cookies.RequestsCookieJar()
        jar.set_policy(_NoCookiePolicy())
        session.cookies = jar
    except Exception:
        pass
    try:
        from uav_downloader.core.ssl import SharedSSLAdapter
        session.mount(
            'https://',
            SharedSSLAdapter(
                pool_connections=_MEDIA_POOL_CONNECTIONS,
                pool_maxsize=_MEDIA_POOL_MAXSIZE,
                max_retries=0))
    except Exception:
        pass
    return session


class _MediaHttpPool:
    """Reuse requests Sessions so upstream TLS connections stay warm."""

    def __init__(self):
        self._lock = threading.Lock()
        self._sessions = {}
        self._retired = []

    @staticmethod
    def _key(proxy_kwargs):
        proxies = {}
        if isinstance(proxy_kwargs, dict):
            raw = proxy_kwargs.get('proxies')
            if isinstance(raw, dict):
                proxies = raw
        return tuple(sorted((str(k), str(v)) for k, v in proxies.items()))

    def get(self, proxy_kwargs):
        key = self._key(proxy_kwargs)
        with self._lock:
            session = self._sessions.get(key)
            if session is None:
                session = _new_http_session()
                self._sessions[key] = session
                while len(self._sessions) > 4:
                    old_key = next(iter(self._sessions))
                    if old_key == key:
                        break
                    old = self._sessions.pop(old_key, None)
                    if old is not None:
                        # Do not close a Session that another thread may still
                        # be streaming through; retire it for shutdown.
                        self._retired.append(old)
            return session

    def close(self):
        with self._lock:
            sessions = list(self._sessions.values()) + list(self._retired)
            self._sessions.clear()
            self._retired.clear()
        for session in sessions:
            try:
                session.close()
            except Exception:
                pass


class _MediaCache:
    """Bounded LRU cache of completed segment/range responses."""

    def __init__(self, limit=_MEDIA_CACHE_BYTES,
                 max_entries=_MEDIA_CACHE_MAX_ENTRIES):
        self._limit = int(limit)
        self._max_entries = int(max_entries)
        self._size = 0
        self._items = collections.OrderedDict()
        self._lock = threading.Lock()

    def get(self, key):
        with self._lock:
            item = self._items.get(key)
            if item is None:
                return None
            self._items.move_to_end(key)
            return item

    def put(self, key, status, headers, body):
        data = bytes(body)
        if not data or len(data) > _MEDIA_CACHE_ENTRY_MAX or len(data) > self._limit:
            return
        with self._lock:
            old = self._items.pop(key, None)
            if old is not None:
                self._size -= len(old[2])
            self._items[key] = (int(status), dict(headers or {}), data)
            self._size += len(data)
            while (self._size > self._limit
                   or len(self._items) > self._max_entries) and self._items:
                _old_key, old_item = self._items.popitem(last=False)
                self._size -= len(old_item[2])

    def clear(self):
        with self._lock:
            self._items.clear()
            self._size = 0


def _close_response(response):
    if response is None:
        return
    try:
        closer = getattr(response, 'close', None)
        if callable(closer):
            closer()
    except Exception:
        pass


def _open_upstream(session, url, headers, *, range_header=''):
    request_headers = {
        str(key): value for key, value in (headers or {}).items()
        if str(key).lower() != 'accept-encoding'
    }
    request_headers['Accept-Encoding'] = 'identity'
    if range_header:
        request_headers['Range'] = range_header
    current = str(url or '')
    max_redirects = 5
    for _ in range(max_redirects + 1):
        safe_url = _public_https_url(current)
        if not safe_url:
            raise ValueError('Unsafe media destination')
        response = session.get(
            safe_url, headers=request_headers, stream=True,
            allow_redirects=False, timeout=(10, 30),
            **config.proxy_request_kwargs())
        status = int(getattr(response, 'status_code', 0) or 0)
        if status not in (301, 302, 303, 307, 308):
            final_url = str(getattr(response, 'url', None) or safe_url)
            if not _public_https_url(final_url):
                _close_response(response)
                raise ValueError('Unsafe media destination')
            return response
        location = _response_header(response, 'Location')
        referer = str(getattr(response, 'url', None) or safe_url)
        _close_response(response)
        if not location:
            raise ValueError('Invalid media redirect')
        current = urljoin(referer, location)
    raise ValueError('Too many media redirects')


def _response_header(response, name):
    headers = getattr(response, 'headers', None) or {}
    try:
        value = headers.get(name)
        if value is None:
            lowered = name.lower()
            for key, candidate in getattr(headers, 'items', lambda: ())():
                if str(key).lower() == lowered:
                    value = candidate
                    break
        return str(value) if value else ''
    except Exception:
        return ''


def _safe_header_value(value):
    text = str(value or '')
    if _BAD_HEADER_RE.search(text):
        return ''
    return text[:512]


def _binary_headers(response, kind):
    content_type = _safe_header_value(_response_header(response, 'Content-Type'))
    if not content_type:
        content_type = ('video/mp4' if kind == 'mp4'
                        else 'application/octet-stream')
    headers = {'Content-Type': content_type}
    encoding = _safe_header_value(
        _response_header(response, 'Content-Encoding')).strip().lower()
    for name in ('Content-Length', 'Content-Range', 'Accept-Ranges'):
        if name == 'Content-Length':
            if encoding and encoding != 'identity':
                # requests decodes compressed bodies while Content-Length is
                # the wire length; forwarding it would corrupt keep-alive.
                continue
            value = _safe_header_value(_response_header(response, name)).strip()
            if not re.fullmatch(r'[0-9]{1,12}', value):
                continue
            headers[name] = value
            continue
        value = _safe_header_value(_response_header(response, name))
        if value:
            headers[name] = value
    return headers


class WatchService:
    """Resolve watch-page metadata and serve registered media tokens."""

    def __init__(self):
        self._lock = threading.Lock()
        self._sessions = collections.OrderedDict()
        self._http_pool = _MediaHttpPool()
        self._cache = _MediaCache()

    def close(self):
        try:
            self._cache.clear()
        except Exception:
            pass
        try:
            self._http_pool.close()
        except Exception:
            pass

    # ── registry ──────────────────────────────────────────────────────
    def _store_session(self, session):
        with self._lock:
            self._sessions[session.sid] = session
            self._sessions.move_to_end(session.sid)
            while len(self._sessions) > _MAX_SESSIONS:
                self._sessions.popitem(last=False)

    def _get_session(self, sid):
        with self._lock:
            session = self._sessions.get(sid)
            if session is not None:
                self._sessions.move_to_end(sid)
            return session

    # ── metadata ──────────────────────────────────────────────────────
    def watch_info(self, url):
        site_key = validate_watch_url(url)
        page_url = url.strip()
        try:
            meta, header_fn, raw_sources = _collect_watch(site_key, page_url)
        except WatchError:
            raise
        except MirrorsBlockedError as exc:
            message = _sanitize_error(exc)
            raise WatchError(message or _BLOCKED_MESSAGE) from None
        except Exception as exc:
            raise WatchError(_sanitize_error(exc)) from None

        meta = _normalize_meta(meta, site_key, page_url)
        sources_payload = []
        session = None
        if raw_sources:
            sid = secrets.token_urlsafe(12)
            session = _MediaSession(sid, site_key, page_url, header_fn)
            for spec in raw_sources[:_MAX_SOURCES]:
                if not isinstance(spec, dict):
                    continue
                source_url = _public_https_url(str(spec.get('url') or '').strip())
                if not source_url:
                    continue
                declared = spec.get('kind')
                kind = declared if declared in ('hls', 'mp4') else 'binary'
                transform = spec.get('transform') or ''
                if site_key == 'supjav' and kind == 'hls' and not transform:
                    transform = 'supjav'
                token = session.register(
                    source_url, kind=kind, headers=spec.get('headers'),
                    transform=transform)
                label = _clean(spec.get('label'), 40)
                if not label:
                    label = 'HLS' if kind == 'hls' else 'MP4'
                height = spec.get('height')
                if not isinstance(height, int) or isinstance(height, bool):
                    height = None
                sources_payload.append({
                    'label': label,
                    'url': session.path_for(token),
                    'kind': 'hls' if kind == 'hls' else 'mp4',
                    'height': height,
                })
        if not sources_payload:
            raise WatchError(_NO_SOURCE_MESSAGE)
        if session is not None:
            self._store_session(session)
        meta['sources'] = sources_payload
        return meta

    # ── local library playback ────────────────────────────────────────
    def local_watch(self, video_path, subtitles=None):
        """Register a local video and its sidecar subtitles for playback.

        Returns ``{'sources': [...], 'subtitles': [...]}`` in the same shape
        as the remote watch page, using tokenised ``/media/<sid>/<token>``
        URLs so the browser can stream with Range support.
        """
        if not isinstance(video_path, str) or not os.path.isfile(video_path):
            raise MediaNotFound('Local video is unavailable')
        sid = secrets.token_urlsafe(12)
        session = _LocalMediaSession(sid)
        token = session.register(
            video_path, kind='mp4',
            content_type=_local_content_type(video_path))
        sources = [{
            'label': 'Local',
            'url': session.path_for(token),
            'kind': 'mp4',
            'height': None,
        }]
        subtitle_payload = []
        for entry in subtitles or ():
            if not isinstance(entry, dict):
                continue
            lang = str(entry.get('lang') or '')
            path = entry.get('path')
            if lang not in ('ja', 'en', 'zh-TW'):
                continue
            if not isinstance(path, str) or os.path.islink(path):
                continue
            try:
                if not os.path.isfile(path):
                    continue
                if os.path.getsize(path) > _LOCAL_MAX_SUBTITLE:
                    continue
            except OSError:
                continue
            stoken = session.register(
                path, kind='subtitle',
                content_type='application/x-subrip; charset=utf-8',
                name=lang)
            subtitle_payload.append({
                'lang': lang,
                'label': lang,
                'url': session.path_for(stoken),
                'type': 'srt',
            })
        self._store_session(session)
        return {'sources': sources, 'subtitles': subtitle_payload}

    # ── media relay ───────────────────────────────────────────────────
    def media_get(self, sid, token, range_header=''):
        if (not isinstance(sid, str) or not isinstance(token, str)
                or not re.fullmatch(r'[A-Za-z0-9_-]{8,48}', sid)
                or not re.fullmatch(r'[A-Za-z0-9_-]{8,64}', token)):
            raise MediaNotFound('Unknown media token')
        session = self._get_session(sid)
        if session is None:
            raise MediaNotFound('Unknown media token')
        record = session.resolve(token)
        if record is None:
            raise MediaNotFound('Unknown media token')
        if record.get('local'):
            return _local_media_response(record, range_header)
        raw_range = range_header if isinstance(range_header, str) else ''
        effective_range = ''
        if (raw_range and record.get('kind') != 'hls'
                and len(raw_range) <= 64 and _RANGE_RE.fullmatch(raw_range)):
            effective_range = raw_range
        # HLS manifests are refreshed upstream (live playlists and token
        # re-registration); only binary segments/ranges are cached.
        cacheable = record.get('kind') != 'hls'
        cache_key = (sid, token, effective_range)
        if cacheable:
            cached = self._cache.get(cache_key)
            if cached is not None:
                status, headers, body = cached
                return MediaResponse(status, headers, iter([body]))
        result = _fetch_media(
            session, record, effective_range, self._http_pool)
        if not cacheable:
            return result
        return _cache_media_response(self._cache, cache_key, result)


def _sanitize_error(exc):
    if isinstance(exc, MirrorsBlockedError):
        raw = re.sub(r'https?://\S+', '', str(exc or '')).strip(' -:|')
        raw = _clean(raw, 300)
        return raw or _BLOCKED_MESSAGE
    text = str(exc or '')
    text = re.sub(r'https?://\S+', '[url]', text)
    text = _clean(text, 300)
    if not text:
        return 'Watch page request failed.'
    return text


def _collect_watch(site_key, url):
    if site_key == 'hanime1':
        with hanime_mod._make_scraper() as scraper:
            hanime_mod._prime_session(scraper)
            response = hanime_mod._request(scraper, url)
            status = int(getattr(response, 'status_code', 0) or 0)
            if status != 200:
                raise WatchError(f'Hanime1 page failed (HTTP {status})')
            content = getattr(response, 'content', b'') or ''
            meta, sources = _parse_hanime1_page(content, url)
            meta['uploader_videos'] = _fetch_hanime1_uploader_videos(
                scraper, meta.get('uploader_videos'))
        return meta, (lambda _target: {'Referer': url}), sources

    if site_key == 'jable':
        with jable_mod._make_scraper() as scraper:
            def _validate(resp):
                return ('og:title' in resp.text) and ('m3u8' in resp.text)
            jable_mod._apply_jable_lang(scraper)
            response, _host, reason = fetch_with_mirrors(
                scraper, url, 'jable', _validate, timeout=30)
        if reason != 'ok' or response is None:
            raise WatchError(_BLOCKED_MESSAGE if reason == 'blocked' else _EMPTY_MESSAGE)
        meta, sources = parse_jable_page(response.text or '', url)
        return meta, (lambda _target: {'Referer': url}), sources

    if site_key == 'missav':
        scraper = missav_mod.SiteMissAV._get_scraper()

        def _headers(host):
            return {'Referer': f'https://{host}/', 'Origin': f'https://{host}'}

        def _validate(resp):
            return ('og:title' in resp.text) and (
                ('m3u8' in resp.text) or ('eval(function(p,a,c,k,e,d)' in resp.text))
        response, host, reason = fetch_with_mirrors(
            scraper, url, 'missav', _validate, headers_factory=_headers)
        if reason != 'ok' or response is None:
            raise WatchError(_BLOCKED_MESSAGE if reason == 'blocked' else _EMPTY_MESSAGE)
        meta, sources = parse_missav_page(response.text or '', url)
        media_headers = {
            'Referer': f'https://{host}/', 'Origin': f'https://{host}'}
        return meta, (lambda _target: dict(media_headers)), sources

    if site_key == 'supjav':
        with supjav_mod._make_scraper() as scraper:
            def _validate(resp):
                return 'data-link' in resp.text
            response, _host, reason = fetch_with_mirrors(
                scraper, url, 'supjav', _validate, timeout=30)
        if reason == 'blocked':
            raise WatchError(_BLOCKED_MESSAGE)
        if reason != 'ok' or response is None:
            raise WatchError(_EMPTY_MESSAGE)
        meta, _ = parse_supjav_page(response.text or '', url)
        site_obj = create_site(url, savepath='', silence=True)
        if site_obj is None:
            raise WatchError(_NO_SOURCE_MESSAGE)
        sources = []
        for entry in getattr(site_obj, '_hls_sources', None) or []:
            if not isinstance(entry, (list, tuple)) or len(entry) < 2:
                continue
            name = str(entry[0] or 'HLS')
            media_url = str(entry[1] or '')
            headers = entry[2] if len(entry) > 2 and isinstance(entry[2], dict) else {}
            sources.append({
                'url': media_url, 'kind': 'hls', 'label': name or 'HLS',
                'headers': dict(headers), 'transform': 'supjav',
            })
        direct_url = getattr(site_obj, '_direct_url', None)
        if direct_url:
            direct_headers = {}
            referer = getattr(site_obj, '_direct_referer', None)
            if referer:
                direct_headers['Referer'] = referer
            sources.append({
                'url': str(direct_url), 'kind': 'mp4', 'label': 'ST',
                'headers': direct_headers, 'transform': '',
            })
        if not sources:
            error = str(getattr(site_obj, '_last_error', '') or '')
            suffix = f' ({_clean(error, 120)})' if error else ''
            raise WatchError(_NO_SOURCE_MESSAGE + suffix)
        return meta, (lambda _target: {}), sources

    if site_key == 'huangguo':
        site_obj = create_site(url, savepath='', silence=True)
        if site_obj is None:
            raise WatchError(_NO_SOURCE_MESSAGE)
        canonical = getattr(site_obj, '_url', url) or url
        manifest = getattr(site_obj, '_m3u8url', None)
        if not manifest:
            error = str(getattr(site_obj, '_last_error', '') or '')
            suffix = f' ({_clean(error, 120)})' if error else ''
            raise WatchError(_NO_SOURCE_MESSAGE + suffix)
        soup = huangguo_mod._page_soup(canonical)
        meta, sources = parse_huangguo_page(soup, canonical)
        if not sources:
            sources = [{
                'url': str(manifest), 'kind': 'hls', 'label': 'HLS',
                'transform': '',
            }]
        return meta, site_obj._media_headers, sources

    raise ValueError('Unsupported watch URL')


def _normalize_meta(meta, site_key, url):
    source = meta if isinstance(meta, dict) else {}
    result = _meta(site_key, url)
    result['url'] = _abs_url(url, source.get('url') or url) or url
    result['title'] = _clean(source.get('title'), 500)
    cover = _abs_url(url, source.get('cover'))
    result['cover'] = cover if cover and _public_https_url(cover) else ''
    for field, limit in (('description', 4000), ('duration', 24),
                         ('date', 24), ('views', 40), ('likes', 60),
                         ('uploader', 120)):
        result[field] = _clean(source.get(field), limit)
    result['genres'] = _string_list(source.get('genres'))
    result['tags'] = _string_list(source.get('tags'))
    result['uploader_videos'] = _normalize_uploader_videos(
        source.get('uploader_videos'), result['url'], result['uploader'])
    result['related'] = _related_items(source.get('related'), result['url'])
    return result


def _cache_media_response(cache, key, result):
    if cache is None or result.status not in (200, 206):
        return result
    try:
        declared = int(result.headers.get('Content-Length'))
    except (TypeError, ValueError):
        declared = None
    if declared is not None and (
            declared <= 0 or declared > _MEDIA_CACHE_ENTRY_MAX):
        return result

    def chunks():
        parts = []
        total = 0
        try:
            for chunk in result.chunks:
                if not chunk:
                    continue
                if parts is not None:
                    total += len(chunk)
                    if total <= _MEDIA_CACHE_ENTRY_MAX:
                        parts.append(chunk)
                    else:
                        parts = None
                yield chunk
            if (parts is not None and total > 0
                    and (declared is None or declared == total)):
                cache.put(key, result.status, result.headers, b''.join(parts))
        finally:
            result.close()

    return MediaResponse(result.status, result.headers, chunks(),
                         close=result.close)


def _fetch_media(session, record, range_header, http_pool):
    url = str(record.get('url') or '')
    kind = record.get('kind') or 'binary'
    transform = record.get('transform') or ''
    extra = record.get('extra')
    headers = dict(config.headers)
    headers.update(session.headers_for(url, extra))

    range_value = ''
    if (range_header and kind != 'hls' and isinstance(range_header, str)
            and len(range_header) <= 64 and _RANGE_RE.fullmatch(range_header)):
        range_value = range_header

    proxy_kwargs = config.proxy_request_kwargs()
    http_session = http_pool.get(proxy_kwargs)
    try:
        response = _open_upstream(
            http_session, url, headers, range_header=range_value)
    except Exception as exc:
        raise MediaUpstreamError(
            'Upstream media request failed: ' + type(exc).__name__) from None

    status = int(getattr(response, 'status_code', 0) or 0)
    if status not in (200, 206, 416):
        _close_response(response)
        raise MediaUpstreamError(f'Upstream media request failed (HTTP {status})')
    if status == 416:
        headers_out = _binary_headers(response, kind)
        headers_out['Content-Length'] = '0'
        _close_response(response)
        return MediaResponse(416, headers_out, iter(()))

    if kind == 'hls':
        base_url = str(getattr(response, 'url', None) or url)
        return _relay_hls(session, http_session, response, base_url,
                          transform, extra)

    if transform == 'supjav' and not range_value:
        payload = bytearray()
        try:
            for chunk in response.iter_content(65536):
                if not chunk:
                    continue
                payload.extend(chunk)
                if len(payload) > _MAX_SEGMENT:
                    raise MediaUpstreamError('Upstream segment is too large')
        except MediaUpstreamError:
            _close_response(response)
            raise
        except Exception:
            _close_response(response)
            raise MediaUpstreamError('Upstream media stream failed') from None
        raw = bytes(payload)
        stripped = _strip_fake_header(raw)
        upstream_type = _safe_header_value(
            _response_header(response, 'Content-Type'))
        _close_response(response)
        if stripped:
            body = stripped
            content_type = 'video/mp2t'
        elif raw.startswith(b'\x89PNG\r\n\x1a\n'):
            raise MediaUpstreamError('SupJav segment could not be decoded')
        else:
            body = raw
            content_type = upstream_type or 'application/octet-stream'
        return MediaResponse(200, {
            'Content-Type': content_type,
            'Content-Length': str(len(body)),
            'Accept-Ranges': 'bytes',
        }, iter([body]))

    return _stream_media_response(http_session, response, status, kind)


def _relay_hls(registry, http_session, response, base_url, transform, extra):
    iterator_ = response.iter_content(65536)
    pending = []
    prefix = bytearray()
    ended = False
    try:
        while len(prefix) < 64:
            try:
                chunk = next(iterator_)
            except StopIteration:
                ended = True
                break
            if not chunk:
                continue
            pending.append(chunk)
            prefix.extend(chunk)
        is_playlist = bytes(prefix).lstrip(
            b'\xef\xbb\xbf \t\r\n').startswith(b'#EXTM3U')
        if not is_playlist:
            headers_out = _binary_headers(response, 'binary')

            def passthrough():
                try:
                    for chunk in pending:
                        if chunk:
                            yield chunk
                    for chunk in iterator_:
                        if chunk:
                            yield chunk
                finally:
                    _close_response(response)

            status = response.status_code if response.status_code in (200, 206) else 200
            return MediaResponse(
                status, headers_out, passthrough(),
                close=lambda: _close_response(response))
        chunks = bytearray(prefix)
        if not ended:
            for chunk in iterator_:
                if not chunk:
                    continue
                chunks.extend(chunk)
                if len(chunks) > _MAX_MANIFEST:
                    raise MediaUpstreamError('HLS manifest is too large')
    except MediaUpstreamError:
        _close_response(response)
        raise
    except Exception:
        _close_response(response)
        raise MediaUpstreamError('Upstream media stream failed') from None
    _close_response(response)

    def register(absolute, child_kind):
        safe_url = _public_https_url(absolute)
        if not safe_url:
            # Never turn an untrusted playlist URI into a relay capability.
            # Leaving it unrewritten is safe: the page CSP blocks direct loads.
            return absolute
        token = registry.register(
            safe_url, kind=child_kind, headers=extra, transform=transform)
        return registry.path_for(token)

    try:
        text = bytes(chunks).decode('utf-8', 'replace')
        rewritten = rewrite_playlist(text, base_url, register)
    except Exception:
        raise MediaUpstreamError('HLS manifest could not be processed') from None
    data = rewritten.encode('utf-8')
    return MediaResponse(200, {
        'Content-Type': 'application/vnd.apple.mpegurl; charset=utf-8',
        'Content-Length': str(len(data)),
    }, iter([data]))


def _stream_media_response(http_session, response, status, kind):
    headers = _binary_headers(response, kind)

    def generator():
        try:
            for chunk in response.iter_content(65536):
                if chunk:
                    yield chunk
        finally:
            _close_response(response)

    return MediaResponse(
        status, headers, generator(),
        close=lambda: _close_response(response))


__all__ = [
    'WatchError', 'MediaNotFound', 'MediaUpstreamError', 'MediaResponse',
    'WatchService', 'SITE_NAMES', 'validate_watch_url', 'site_key_for_url',
    'rewrite_playlist', 'parse_jable_page', 'parse_missav_page',
    'parse_supjav_page', 'parse_huangguo_page',
]
