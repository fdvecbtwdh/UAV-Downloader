"""Browse filters and homepage exploration for the desktop web UI.

The browse page mirrors what the source sites expose themselves:

* Hanime1 search filters (genre, tags, sort, date, duration) built from the
  site's live filter catalog with the offline snapshot as fallback.
* JableTV hot-time filters and the site's grouped tag links.
* MissAV search category filters and sort orders.
* A structured "home" feed (horizontal rows) for Hanime1, JableTV and MissAV.

Every URL returned here still passes the desktop service base-URL allowlist;
all values interpolated into a URL are validated and encoded.
"""
from __future__ import annotations

import re
from urllib.parse import quote, urlencode, urljoin

from bs4 import BeautifulSoup

from uav_downloader.i18n import sites as site_i18n
from uav_downloader.i18n.locales import T, get_lang
from uav_downloader.sites import hanime1 as hanime_mod
from uav_downloader.sites import jabletv as jable_mod
from uav_downloader.sites import missav as missav_mod
from uav_downloader.sites import supjav as supjav_mod
from uav_downloader.sites.base import MirrorsBlockedError, fetch_with_mirrors

MAX_EXPLORE_ITEMS = 24
_MAX_PARAM = 200
_MAX_SHORT_PARAM = 80
_MAX_TAGS = 50
_CONTROL_RE = re.compile(r'[\x00-\x1f\x7f]')


def _clean(value, limit=200):
    if not isinstance(value, str):
        return ''
    text = ' '.join(value.split())
    return text[:limit]


def _param(value, limit=_MAX_SHORT_PARAM):
    if value is None:
        return ''
    if not isinstance(value, str):
        raise ValueError('Filter value must be text')
    if _CONTROL_RE.search(value):
        raise ValueError('Filter value contains control characters')
    text = value.strip()
    if len(text) > limit:
        raise ValueError('Filter value is too long')
    return text


def _localized(labels):
    lang = get_lang() or 'en'
    return labels.get(lang) or labels.get('en') or next(iter(labels.values()), '')


def _video(url, title, thumbnail='', duration='', author=''):
    return {
        'url': str(url or '')[:2048],
        'title': _clean(title, 400),
        'thumbnail': str(thumbnail or '')[:2048],
        'duration': _clean(duration, 32),
        'author': _clean(author, 120),
    }


# ── Filter catalogs ──────────────────────────────────────────────────────
_HOT_TIME_LABELS = {
    'today': {'en': 'Today', 'zh': '今日熱門', 'zh-Hans': '今日热门', 'ja': '今日の人気'},
    'week': {'en': 'This week', 'zh': '本週熱門', 'zh-Hans': '本周热门', 'ja': '今週の人気'},
    'month': {'en': 'This month', 'zh': '本月熱門', 'zh-Hans': '本月热门', 'ja': '今月の人気'},
}

_MISSAV_FILTER_LABELS = {
    'individual': {'en': 'Solo works', 'zh': '單人作品', 'zh-Hans': '单人作品', 'ja': '単体作品'},
    'jav': {'en': 'Japanese AV', 'zh': '日本AV', 'zh-Hans': '日本AV', 'ja': '日本AV'},
    'asiaav': {'en': 'Asian AV', 'zh': '亞洲 AV', 'zh-Hans': '亚洲 AV', 'ja': 'アジアAV'},
    'uncensored-leak': {'en': 'Uncensored leaks', 'zh': '無碼流出', 'zh-Hans': '无码流出', 'ja': '無修正流出'},
    'uncensored': {'en': 'Uncensored', 'zh': '無碼影片', 'zh-Hans': '无码影片', 'ja': '無修正'},
    'chinese-subtitle': {'en': 'Chinese subtitles', 'zh': '中文字幕', 'zh-Hans': '中文字幕', 'ja': '中国語字幕'},
}

_MISSAV_SORT_LABELS = {
    'released_at': {'en': 'Release date', 'zh': '發行日期', 'zh-Hans': '发行日期', 'ja': '発売日'},
    'published_at': {'en': 'Recently updated', 'zh': '最近更新', 'zh-Hans': '最近更新', 'ja': '更新日'},
    'saved': {'en': 'Most saved', 'zh': '收藏數', 'zh-Hans': '收藏数', 'ja': 'お気に入り数'},
    'today_views': {'en': "Today's views", 'zh': '今日瀏覽數', 'zh-Hans': '今日浏览数', 'ja': '今日の再生数'},
    'weekly_views': {'en': 'Weekly views', 'zh': '本週瀏覽數', 'zh-Hans': '本周浏览数', 'ja': '週間再生数'},
    'monthly_views': {'en': 'Monthly views', 'zh': '本月瀏覽數', 'zh-Hans': '本月浏览数', 'ja': '月間再生数'},
    'views': {'en': 'Total views', 'zh': '總瀏覽數', 'zh-Hans': '总浏览数', 'ja': '総再生数'},
}


def _hanime_catalog():
    try:
        live = hanime_mod.Hanime1Browser.fetch_filter_catalog()
    except Exception:
        live = hanime_mod.Hanime1Browser.filter_catalog()
    fallback = hanime_mod.Hanime1Browser.filter_catalog()
    catalog = {}
    for key in ('genres', 'sorts', 'dates', 'durations', 'tags'):
        values = live.get(key) or fallback.get(key) or ()
        catalog[key] = [v for v in values if isinstance(v, str) and v]

    def labelled(key, values):
        result = []
        for value in values:
            url = site_i18n._hanime1_filter_url(key, value)
            label = site_i18n.loc(site_i18n.CATEGORY_I18N, url, value)
            result.append({'value': value, 'label': label})
        return result

    return {
        'site': 'Hanime1',
        'explore': True,
        'facets': [
            {'key': 'genre', 'kind': 'select', 'labelKey': 'filterGenre',
             'options': labelled('genre', catalog['genres'])},
            {'key': 'sort', 'kind': 'select', 'labelKey': 'filterSort',
             'options': labelled('sort', catalog['sorts'])},
            {'key': 'date', 'kind': 'select', 'labelKey': 'filterDate',
             'options': labelled('date', catalog['dates'])},
            {'key': 'duration', 'kind': 'select', 'labelKey': 'filterDuration',
             'options': labelled('duration', catalog['durations'])},
            {'key': 'tags', 'kind': 'tags', 'labelKey': 'filterTags',
             'options': labelled('tags[]', catalog['tags'])},
        ],
        'links': [],
    }


def _jable_catalog():
    facets = [{
        'key': 'hot_time',
        'kind': 'select',
        'labelKey': 'filterHotTime',
        'options': [{'value': value, 'label': _localized(_HOT_TIME_LABELS[value])}
                    for value in ('today', 'week', 'month')],
    }]
    links = []
    try:
        groups = jable_mod.JableTVBrowser.SIDEBAR_TAGS
    except Exception:
        groups = {}
    for group_name, entries in groups.items():
        options = []
        for name, slug in entries:
            label = site_i18n.loc(site_i18n.TAGS, slug, name)
            url = jable_mod.JableTVBrowser.tag_url(slug)
            options.append({'label': label, 'url': url})
        if options:
            links.append({
                'title': site_i18n.loc(site_i18n.TAG_GROUPS, group_name, group_name),
                'options': options,
            })
    return {'site': 'JableTV', 'explore': True, 'facets': facets, 'links': links}


def _missav_catalog():
    return {
        'site': 'MissAV',
        'explore': True,
        'facets': [
            {'key': 'filters', 'kind': 'select', 'labelKey': 'filterCategory',
             'options': [{'value': value, 'label': _localized(labels)}
                         for value, labels in _MISSAV_FILTER_LABELS.items()]},
            {'key': 'sort_by', 'kind': 'select', 'labelKey': 'filterSort',
             'options': [{'value': value, 'label': _localized(labels)}
                         for value, labels in _MISSAV_SORT_LABELS.items()]},
        ],
        'links': [],
    }


def filter_catalog(site):
    if site == 'Hanime1':
        return _hanime_catalog()
    if site == 'JableTV':
        return _jable_catalog()
    if site == 'MissAV':
        return _missav_catalog()
    if site == 'SupJav':
        return {'site': 'SupJav', 'explore': True, 'facets': [], 'links': []}
    if site == 'Huangguo':
        return {'site': 'Huangguo', 'explore': False, 'facets': [], 'links': []}
    raise ValueError('Unsupported site')


# ── Filtered listing URLs ────────────────────────────────────────────────
def build_filtered_url(site, *, query='', genre='', sort='', date='', duration='',
                       tags=None, filters='', sort_by='', hot_time=''):
    query = _param(query, _MAX_PARAM)
    genre = _param(genre)
    sort = _param(sort)
    date = _param(date)
    duration = _param(duration)
    filters = _param(filters)
    sort_by = _param(sort_by)
    hot_time = _param(hot_time)
    if tags is None:
        tag_list = []
    elif isinstance(tags, (list, tuple)):
        if len(tags) > _MAX_TAGS:
            raise ValueError('Too many tag filters')
        tag_list = [_param(tag) for tag in tags]
        tag_list = [tag for tag in tag_list if tag]
    else:
        raise ValueError('Tag filters must be a list')

    if site == 'Hanime1':
        return hanime_mod.Hanime1Browser.filter_url(
            query=query, genre=genre, sort=sort, date=date,
            duration=duration, tags=tag_list)
    if site == 'JableTV':
        if hot_time and hot_time not in _HOT_TIME_LABELS:
            raise ValueError('Unsupported hot time filter')
        if query:
            return f'https://jable.tv/search/?q={quote(query, safe="")}'
        if hot_time:
            return f'https://jable.tv/hot/?t={hot_time}'
        return 'https://jable.tv/'
    if site == 'MissAV':
        if filters and filters not in _MISSAV_FILTER_LABELS:
            raise ValueError('Unsupported MissAV filter')
        if sort_by and sort_by not in _MISSAV_SORT_LABELS:
            raise ValueError('Unsupported MissAV sort order')
        if not query:
            if filters or sort_by:
                raise ValueError('Enter a search term to use MissAV filters')
            lang = _param(T('missav_lang') or '', 8)
            return 'https://missav.ai/' + (f'{lang}/' if lang else '')
        lang = _param(T('missav_lang') or '', 8)
        path = f'/{lang}/search/{quote(query, safe="")}' if lang else f'/search/{quote(query, safe="")}'
        pairs = []
        if filters:
            pairs.append(('filters', filters))
        if sort_by:
            pairs.append(('sort', sort_by))
        url = 'https://missav.ai' + path
        if pairs:
            url += '?' + urlencode(pairs)
        return url
    if site == 'SupJav':
        lang = _param(T('supjav_lang') or '', 8)
        if query:
            return supjav_mod.SupJavBrowser.search_url(query, lang=lang)
        return supjav_mod.SupJavBrowser._with_lang(
            supjav_mod.SupJavBrowser._url_root + '/', lang)
    if site == 'Huangguo':
        if query:
            return 'https://huangguoai.com' + '/search/video/' + quote(query, safe='') + '/'
        return 'https://huangguoai.com/ai-duanju/'
    raise ValueError('Unsupported site')


# ── Homepage exploration ─────────────────────────────────────────────────
def _hanime_explore(soup, base_url):
    sections = []
    wrapper = soup.select_one('#home-rows-wrapper') or soup

    def _title_info(anchor):
        heading = anchor.find(['h3', 'h4']) or anchor
        text = ''.join(t for t in heading.find_all(string=True, recursive=False)).strip()
        if not text:
            text = heading.get_text(' ', strip=True)
        text = re.sub(r'\s*(?:查看|更多|more)\s*.*$', '', text, flags=re.I).strip()
        href = anchor.get('href') or ''
        return _clean(text, 120), (urljoin(base_url, href) if href else '')

    children = wrapper.find_all(recursive=False)
    title = ''
    section_url = ''
    for index, child in enumerate(children):
        classes = child.get('class') or []
        if child.name == 'a' and 'horizontal-row-title' in classes:
            title, section_url = _title_info(child)
            continue
        if child.name != 'div':
            continue
        row = child.select_one('.home-rows-videos-wrapper') or child
        heading = None
        if not title:
            # Some homepage layouts put the row container before its title link.
            for sibling in children[index + 1:]:
                sibling_classes = sibling.get('class') or []
                if (sibling.name == 'a'
                        and 'horizontal-row-title' in sibling_classes):
                    heading = sibling
                    break
                if sibling.name == 'div' and sibling.select_one(
                        '.home-rows-videos-wrapper'):
                    break
            if heading is None:
                for sibling in reversed(children[:index]):
                    sibling_classes = sibling.get('class') or []
                    if (sibling.name == 'a'
                            and 'horizontal-row-title' in sibling_classes):
                        heading = sibling
                        break
                    if sibling.name == 'div' and sibling.select_one(
                            '.home-rows-videos-wrapper'):
                        break
            if heading is not None:
                title, section_url = _title_info(heading)
        if not title:
            continue
        items = hanime_mod._parse_videos(row, base_url)
        videos = [_video(item.get('url'), item.get('title'), item.get('thumbnail'),
                         item.get('duration'), item.get('author'))
                  for item in items[:MAX_EXPLORE_ITEMS]]
        if videos and title:
            sections.append({
                'title': title,
                'url': section_url if section_url.startswith('https://') else '',
                'videos': videos,
            })
        title = ''
        section_url = ''
    return sections


def _jable_explore(soup, base_url):
    sections = []
    for section in soup.select('section'):
        cards = section.select('div.video-img-box')
        if not cards:
            continue
        heading = section.select_one('h2.h3-md')
        title = _clean(heading.get_text(' ', strip=True) if heading else '', 120)
        if not title:
            continue
        more_url = ''
        for anchor in section.select('a[href]'):
            text = anchor.get_text(' ', strip=True).lower()
            if text == 'more' or 'more' in (anchor.get('class') or []):
                more_url = urljoin(base_url, anchor.get('href') or '')
                break
        videos = []
        for card in cards:
            detail = card.select_one('div.detail')
            if not detail or not detail.h6 or not detail.h6.a:
                continue
            anchor = detail.h6.a
            raw_href = (anchor.get('href') or '').strip()
            if not raw_href:
                continue
            image = card.select_one('img')
            duration = card.select_one('span.label')
            url = urljoin(base_url, raw_href)
            if not (jable_mod.SiteJableTV.validate_url(url)
                    or jable_mod.SiteJableTV_Backup.validate_url(url)):
                continue
            videos.append(_video(
                url,
                anchor.get_text(' ', strip=True),
                (image.get('data-src') or image.get('src') or '') if image else '',
                duration.get_text(' ', strip=True) if duration else '',
            ))
            if len(videos) >= MAX_EXPLORE_ITEMS:
                break
        if videos:
            sections.append({'title': title, 'url': more_url, 'videos': videos})
    return sections


def _missav_explore(soup, base_url):
    sections = []
    for container in soup.select('div.sm\\:container'):
        heading = container.find('h2')
        if heading is None:
            continue
        title = _clean(heading.get_text(' ', strip=True), 120)
        if not title:
            continue
        grid = None
        for child in container.find_all('div', recursive=False):
            if child.select_one('div.thumbnail'):
                grid = child
                break
        if grid is None:
            continue
        parsed = missav_mod.MissAVBrowser._parse_videos(grid, base_url)
        videos = [_video(item.get('url'), item.get('title'), item.get('thumbnail'),
                         item.get('duration'))
                  for item in parsed[:MAX_EXPLORE_ITEMS]]
        if not videos:
            continue
        more_url = ''
        for anchor in container.select('a[href]'):
            text = anchor.get_text(' ', strip=True).lower()
            href = (anchor.get('href') or '').strip()
            if href and not href.startswith('#') and text in ('更多', 'more'):
                more_url = urljoin(base_url, href)
                break
        sections.append({'title': title, 'url': more_url, 'videos': videos})
    return sections


def _hanime_get(url):
    for attempt in range(2):
        try:
            scraper = hanime_mod.Hanime1Browser._get_scraper()
            return hanime_mod._request(scraper, url)
        except hanime_mod.MirrorsBlockedError:
            hanime_mod.Hanime1Browser._reset_scraper()
            if attempt:
                raise
    raise MirrorsBlockedError(url)


def _jable_get(url):
    scraper = jable_mod.JableTVBrowser._get_scraper()
    jable_mod._apply_jable_lang(scraper)

    def validate(response):
        if int(getattr(response, 'status_code', 0) or 0) != 200:
            return False
        soup = BeautifulSoup(response.content or b'', 'html.parser')
        return bool(soup.select('div.video-img-box'))

    response, _host, reason = fetch_with_mirrors(
        scraper, url, 'jable', validate, timeout=30)
    if reason == 'blocked':
        raise MirrorsBlockedError(url)
    if reason != 'ok' or response is None:
        raise RuntimeError('JableTV homepage could not be loaded')
    return response


def _missav_get(url):
    scraper = missav_mod.MissAVBrowser._get_scraper()

    def validate(response):
        if int(getattr(response, 'status_code', 0) or 0) != 200:
            return False
        soup = BeautifulSoup(response.content or b'', 'html.parser')
        return bool(soup.select('div.thumbnail') or
                    soup.select('div.sm\\:container h2'))

    response, _host, reason = fetch_with_mirrors(
        scraper, url, 'missav', validate)
    if reason == 'blocked':
        raise MirrorsBlockedError(url)
    if reason != 'ok' or response is None:
        raise RuntimeError('MissAV homepage could not be loaded')
    return response


def parse_explore(site, content, base_url=''):
    """Parse a saved/fetched homepage. Exposed for offline tests."""
    soup = BeautifulSoup(content or b'', 'html.parser')
    if site == 'Hanime1':
        return _hanime_explore(soup, base_url or 'https://hanime1.me/')
    if site == 'JableTV':
        return _jable_explore(soup, base_url or 'https://jable.tv/')
    if site == 'MissAV':
        return _missav_explore(soup, base_url or 'https://missav.ai/')
    if site == 'SupJav':
        videos = supjav_mod._parse_videos(soup)
        items = [_video(v.get('url'), v.get('title'), v.get('thumbnail'),
                        v.get('duration'))
                 for v in videos[:MAX_EXPLORE_ITEMS]]
        return [{'title': 'Latest', 'url': 'https://supjav.com/', 'videos': items}] if items else []
    return []


def fetch_explore(site):
    if site == 'Hanime1':
        response = _hanime_get('https://hanime1.me/')
        if int(getattr(response, 'status_code', 0) or 0) != 200:
            raise RuntimeError('Hanime1 homepage could not be loaded')
        base = str(getattr(response, 'url', None) or 'https://hanime1.me/')
        return {'site': site, 'sections': parse_explore(site, response.content, base)}
    if site == 'JableTV':
        response = _jable_get('https://jable.tv/')
        base = str(getattr(response, 'url', None) or 'https://jable.tv/')
        return {'site': site, 'sections': parse_explore(site, response.content, base)}
    if site == 'MissAV':
        response = _missav_get('https://missav.ai/')
        base = str(getattr(response, 'url', None) or 'https://missav.ai/')
        return {'site': site, 'sections': parse_explore(site, response.content, base)}
    if site == 'SupJav':
        videos = supjav_mod.SupJavBrowser.fetch_page('https://supjav.com/')
        items = [_video(v.get('url'), v.get('title'), v.get('thumbnail'),
                        v.get('duration'))
                 for v in (videos or [])[:MAX_EXPLORE_ITEMS]]
        sections = [{'title': 'Latest', 'url': 'https://supjav.com/', 'videos': items}] if items else []
        return {'site': site, 'sections': sections}
    if site == 'Huangguo':
        return {'site': site, 'sections': []}
    raise ValueError('Unsupported site')


__all__ = [
    'MAX_EXPLORE_ITEMS', 'build_filtered_url', 'fetch_explore',
    'filter_catalog', 'parse_explore',
]
