"""Offline tests for the Clash / mihomo controller integration."""
from __future__ import annotations

from urllib.parse import unquote

import pytest

from uav_downloader.web import clash


PROXIES = {
    'GLOBAL': {'type': 'Selector', 'now': 'DIRECT', 'all': ['DIRECT']},
    '♻️ 自动选择': {'type': 'URLTest', 'now': 'Node A', 'all': ['Node A', 'Node B']},
    '🚀 节点选择': {
        'type': 'Selector', 'now': 'Node A',
        'all': ['♻️ 自动选择', 'Node A', 'Node B', 'DIRECT', 'REJECT'],
    },
    'Node A': {'type': 'Vless'},
    'Node B': {'type': 'Tuic'},
    'DIRECT': {'type': 'Direct'},
    'REJECT': {'type': 'Reject'},
}
RULES = [
    {'proxy': '🚀 节点选择'},
    {'proxy': '🚀 节点选择'},
    {'proxy': 'DIRECT'},
]


def pipe_response(payload: bytes, status: int = 200, chunked: bool = False):
    head = (
        f'HTTP/1.1 {status} OK\r\n'
        'Content-Type: application/json\r\n'
        'Connection: close\r\n'
    )
    if chunked:
        head += 'Transfer-Encoding: chunked\r\n\r\n'
        middle = len(payload) // 2
        body = b''
        for part in (payload[:middle], payload[middle:]):
            if part:
                body += f'{len(part):x}\r\n'.encode() + part + b'\r\n'
        body += b'0\r\n\r\n'
        return head.encode() + body
    head += f'Content-Length: {len(payload)}\r\n\r\n'
    return head.encode() + payload


class FakeOS:
    def __init__(self, name, entries):
        self.name = name
        self._entries = entries

    def listdir(self, _path):
        return list(self._entries)


def test_normalize_and_discover_pipe(monkeypatch):
    assert clash.normalize_pipe_name('') == ''
    assert clash.normalize_pipe_name('MihomoParty\\mihomo-admin-x') == (
        '\\\\.\\pipe\\MihomoParty\\mihomo-admin-x')
    assert clash.normalize_pipe_name('\\\\.\\pipe\\MihomoParty\\x') == (
        '\\\\.\\pipe\\MihomoParty\\x')
    assert clash.normalize_pipe_name('\\\\.\\pipe') == ''

    monkeypatch.setattr(clash, 'os', FakeOS(
        'nt', ['Other', 'MihomoParty\\mihomo-admin-gusiy-1']))
    assert clash.discover_pipe() == (
        '\\\\.\\pipe\\MihomoParty\\mihomo-admin-gusiy-1')
    monkeypatch.setattr(clash, 'os', FakeOS('nt', ['Other']))
    assert clash.discover_pipe() == ''
    monkeypatch.setattr(clash, 'os', FakeOS('posix', ['mihomo']))
    assert clash.discover_pipe() == ''


def test_parse_http_response_and_chunked():
    payload = b'{"delay": 123}'
    status, _headers, body = clash._parse_http_response(pipe_response(payload))
    assert status == 200 and body == payload
    status, _headers, body = clash._parse_http_response(
        pipe_response(payload, chunked=True))
    assert status == 200 and body == payload
    status, _headers, body = clash._parse_http_response(
        pipe_response(b'{"message": "Timeout"}', status=504))
    assert status == 504
    assert clash._json_payload(body) == {'message': 'Timeout'}
    with pytest.raises(clash.ClashError):
        clash._parse_http_response(b'garbage without header terminator')
    assert clash._json_payload(b'not json') == {'message': 'not json'}
    assert clash._json_payload(b'') == {}


class FakePipeHandle:
    def __init__(self, response):
        self.response = response
        self.written = b''
        self.closed = False

    def write(self, data):
        self.written = data

    def read(self, _size):
        chunk, self.response = self.response, b''
        return chunk

    def close(self):
        self.closed = True


def test_pipe_transport_roundtrip_and_retry(monkeypatch):
    response = pipe_response(b'{"version": "v1.19.34"}')
    handles = []

    def fake_open(path, mode, buffering=0):
        assert path == '\\\\.\\pipe\\TestPipe'
        handle = FakePipeHandle(response)
        handles.append(handle)
        return handle

    monkeypatch.setattr(clash, 'open', fake_open, raising=False)
    monkeypatch.setattr(clash.time, 'sleep', lambda _s: None)
    transport = clash.PipeTransport('TestPipe')
    status, payload = transport.request('GET', '/version')
    assert status == 200 and payload == {'version': 'v1.19.34'}
    assert handles[0].written.startswith(b'GET /version HTTP/1.1\r\n')
    assert handles[0].closed

    attempts = []

    def busy_then_ok(path, mode, buffering=0):
        attempts.append(path)
        if len(attempts) < 3:
            raise OSError('All pipe instances are busy')
        return FakePipeHandle(response)

    monkeypatch.setattr(clash, 'open', busy_then_ok, raising=False)
    status, payload = transport.request('GET', '/version')
    assert status == 200 and len(attempts) == 3

    monkeypatch.setattr(
        clash, 'open',
        lambda path, mode, buffering=0: (_ for _ in ()).throw(OSError('busy')),
        raising=False)
    with pytest.raises(clash.ClashError) as info:
        transport.request('GET', '/version')
    assert 'pipe unavailable' in str(info.value)


def test_client_auto_falls_back_to_http(monkeypatch):
    created = []

    class FakeHttp:
        kind = 'http'

        def __init__(self, controller, secret=''):
            self.endpoint = 'http://' + controller
            self.secret = secret
            created.append(self)

        def request(self, method, path, body=None, timeout=15.0):
            if path == '/version':
                return 200, {'version': 'v1'}
            return 404, {'message': 'nope'}

    monkeypatch.setattr(clash, 'discover_pipe', lambda: '')
    monkeypatch.setattr(clash, 'HttpTransport', FakeHttp)
    client = clash.ClashClient(mode='auto', controller='127.0.0.1:9090')
    assert client.version() == {'version': 'v1'}
    assert client.transport.kind == 'http'
    assert client.transport.endpoint == 'http://127.0.0.1:9090'
    with pytest.raises(clash.ClashError) as info:
        client.get_json('/missing')
    assert info.value.status == 404 and 'nope' in str(info.value)


def test_invalid_http_controller_address_rejected():
    with pytest.raises(clash.ClashError):
        clash.HttpTransport('ftp://127.0.0.1:9090')
    with pytest.raises(clash.ClashError):
        clash.HttpTransport('http://user:pass@127.0.0.1:9090')
    transport = clash.HttpTransport('127.0.0.1:9090', 'secret')
    assert transport.base == 'http://127.0.0.1:9090'


def test_pick_group_and_nodes():
    assert clash.pick_group(PROXIES, RULES) == '🚀 节点选择'
    assert clash.pick_group(PROXIES, []) == '🚀 节点选择'
    assert clash.pick_group(PROXIES, [], 'GLOBAL') == 'GLOBAL'
    with pytest.raises(clash.ClashError):
        clash.pick_group(PROXIES, [], 'missing')
    assert clash.group_nodes(PROXIES, '🚀 节点选择') == ['Node A', 'Node B']
    assert clash.group_nodes(PROXIES, 'GLOBAL') == []
    assert clash.group_nodes(PROXIES, 'missing') == []
    summary, selected = clash.groups_summary(PROXIES, RULES)
    assert selected == '🚀 节点选择'
    counts = {group['name']: group['count'] for group in summary}
    assert counts['🚀 节点选择'] == 2
    summary, selected = clash.groups_summary(PROXIES, RULES, 'missing')
    assert selected == ''


class FakeDelayClient:
    def __init__(self, group_results=None, single=None):
        self.group_results = group_results or {}
        self.single = single or {}
        self.calls = []

    def get_json(self, path):
        self.calls.append(path)
        if '/group/' in path:
            url = unquote(path.split('&url=', 1)[1])
            result = self.group_results.get(url, {})
            if isinstance(result, Exception):
                raise result
            return result
        node = unquote(path.split('/proxies/', 1)[1].split('/delay', 1)[0])
        result = self.single.get(node, {'message': 'Timeout'})
        if isinstance(result, Exception):
            raise result
        return result


def test_delay_test_and_group_delay():
    client = FakeDelayClient(single={'Node A': {'delay': 88},
                                     'Node B': clash.ClashError('Timeout')})
    ok = clash.delay_test(client, 'Node A', 'https://jable.tv/', 3000)
    assert ok == {'ok': True, 'delay_ms': 88, 'error': ''}
    assert '/proxies/Node%20A/delay?' in client.calls[-1]
    assert 'timeout=3000' in client.calls[-1]
    assert 'url=https%3A%2F%2Fjable.tv%2F' in client.calls[-1]
    failed = clash.delay_test(client, 'Node B', 'https://jable.tv/', 3000)
    assert failed['ok'] is False and failed['error'] == 'Timeout'
    zero = clash.delay_test(client, 'Node C', 'https://jable.tv/', 3000)
    assert zero['ok'] is False

    group_client = FakeDelayClient(group_results={
        'https://jable.tv/': {'Node A': 120},
    })
    payload = clash.group_delay(group_client, '🚀 节点选择', 'https://jable.tv/', 2500)
    assert payload == {'Node A': 120}
    assert group_client.calls[-1].startswith('/group/%F0%9F%9A%80')


def test_run_matrix_reports_ok_failed_and_progress():
    client = FakeDelayClient(group_results={
        'https://jable.tv/': {'Node A': 120, 'Node C': 0},
        'https://hanime1.me/': clash.ClashError('Timeout', status=504),
    })
    seen = []
    results = clash.run_matrix(
        client, '🚀 节点选择', ['Node A', 'Node B', 'Node C'],
        [('JableTV', 'https://jable.tv/'), ('Hanime1', 'https://hanime1.me/')],
        timeout_ms=3000, concurrency=4,
        on_cell=lambda node, site, cell: seen.append((node, site, cell['ok'])),
    )
    assert len(client.calls) == 2
    assert all(call.startswith('/group/') for call in client.calls)
    assert set(results) == {'Node A', 'Node B', 'Node C'}
    assert results['Node A']['JableTV'] == {
        'ok': True, 'delay_ms': 120, 'error': '',
        'state': 'ok', 'status': None}
    assert results['Node B']['JableTV'] == {
        'ok': False, 'delay_ms': None, 'error': 'timeout',
        'state': 'unreachable', 'status': None}
    assert results['Node C']['JableTV']['ok'] is False
    assert results['Node C']['JableTV']['state'] == 'unreachable'
    for node in results:
        cell = results[node]['Hanime1']
        assert cell['ok'] is False and cell['error'] == 'Timeout'
        assert cell['state'] == 'unreachable' and cell['status'] is None
    assert len(seen) == 6
    assert sum(1 for n, _s, ok in seen if ok) == 1


def test_probe_reads_version_proxies_and_rules():
    class FakeClient:
        transport = None

        def version(self):
            return {'version': 'v1.19.34'}

        def proxies(self):
            return {'Node A': {'type': 'Vless'}}

        def rules(self):
            return [{'proxy': 'DIRECT'}]

    version, proxies, rules = clash.probe(FakeClient())
    assert version == 'v1.19.34'
    assert proxies == {'Node A': {'type': 'Vless'}}
    assert rules == [{'proxy': 'DIRECT'}]

def test_client_put_json_and_controller_config(monkeypatch):
    calls = []

    class FakeHttp:
        kind = 'http'

        def __init__(self, controller, secret=''):
            self.endpoint = 'http://' + controller

        def request(self, method, path, body=None, timeout=15.0):
            calls.append((method, path, body))
            if method == 'PUT' and path == '/proxies/group':
                return 204, {}
            if method == 'GET' and path == '/configs':
                return 200, {'mixed-port': 7890, 'port': 7891}
            return 404, {'message': 'nope'}

    monkeypatch.setattr(clash, 'discover_pipe', lambda: '')
    monkeypatch.setattr(clash, 'HttpTransport', FakeHttp)
    client = clash.ClashClient(mode='auto', controller='127.0.0.1:9090')
    assert client.put_json('/proxies/group', {'name': 'Node A'}) == {}
    assert calls[-1] == ('PUT', '/proxies/group', {'name': 'Node A'})
    assert client.transport is not None
    assert clash.controller_config(client) == {'mixed-port': 7890, 'port': 7891}

    class Boom:
        def get_json(self, path):
            raise clash.ClashError('down')

    assert clash.controller_config(Boom()) == {}
    assert clash.controller_config(object()) == {}
    assert clash.proxy_port({'mixed-port': 7890, 'port': 7891}) == 7890
    assert clash.proxy_port({'mixed-port': 0, 'port': 7891}) == 7891
    assert clash.proxy_port({'mixed-port': 'bad', 'port': 70000}) == 0
    assert clash.proxy_port(None) == 0


def test_classify_response_states():
    ok = clash.classify_response(200, {'Server': 'nginx'})
    assert ok == {'state': 'ok', 'status': 200, 'error': ''}
    assert clash.classify_response(302, {})['state'] == 'ok'
    blocked = clash.classify_response(403, {'Server': 'cloudflare'})
    assert blocked['state'] == 'blocked' and blocked['status'] == 403
    assert 'Cloudflare' in blocked['error']
    assert clash.classify_response(429, {})['state'] == 'blocked'
    cf503 = clash.classify_response(503, {'server': 'cloudflare'})
    assert cf503['state'] == 'blocked'
    challenge = clash.classify_response(
        200, {'cf-mitigated': 'challenge'})
    assert challenge['state'] == 'blocked'
    plain503 = clash.classify_response(503, {'server': 'nginx'})
    assert plain503['state'] == 'error' and plain503['status'] == 503
    missing = clash.classify_response(0, {})
    assert missing['state'] == 'error' and missing['status'] is None


class FakeResponse:
    def __init__(self, status, headers=None):
        self.status_code = status
        self.headers = headers or {}
        self.closed = False

    def close(self):
        self.closed = True


class FakeSession:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []
        self.trust_env = True

    def request(self, method, url, **kwargs):
        self.calls.append((method, url, kwargs))
        outcome = self.responses.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    def close(self):
        pass


def test_probe_site_head_get_fallback_and_errors():
    session = FakeSession([FakeResponse(200, {'server': 'nginx'})])
    outcome = clash.probe_site('https://jable.tv/', 7890, 5.0, session=session)
    assert outcome == {'state': 'ok', 'status': 200, 'error': ''}
    method, url, kwargs = session.calls[0]
    assert method == 'HEAD' and url == 'https://jable.tv/'
    assert kwargs['proxies'] == {
        'http': 'http://127.0.0.1:7890', 'https': 'http://127.0.0.1:7890'}
    assert kwargs['headers']['User-Agent'] == clash.BROWSER_UA
    assert kwargs['timeout'] == 5.0 and kwargs['allow_redirects'] is True

    session = FakeSession([
        FakeResponse(405),
        FakeResponse(403, {'server': 'cloudflare'}),
    ])
    outcome = clash.probe_site('https://hanime1.me/', 7890, 5.0,
                               session=session)
    assert [call[0] for call in session.calls] == ['HEAD', 'GET']
    assert session.calls[1][2].get('stream') is True
    assert outcome['state'] == 'blocked' and outcome['status'] == 403

    class Timeout(Exception):
        pass

    session = FakeSession([Timeout('read timed out')])
    outcome = clash.probe_site('https://jable.tv/', 7890, 5.0, session=session)
    assert outcome['state'] == 'timeout' and outcome['status'] is None
    assert outcome['error'] == 'Timeout'

    session = FakeSession([ConnectionError('reset')])
    outcome = clash.probe_site('https://jable.tv/', 7890, 5.0, session=session)
    assert outcome['state'] == 'error' and outcome['error'] == 'ConnectionError'


def test_select_group_and_deep_check_matrix():
    calls = []

    class FakeClient:
        def put_json(self, path, body):
            calls.append((path, body))
            return {}

    client = FakeClient()
    clash.select_group(client, '🚀 节点选择', 'Node A')
    assert calls[-1] == (
        '/proxies/%F0%9F%9A%80%20%E8%8A%82%E7%82%B9%E9%80%89%E6%8B%A9',
        {'name': 'Node A'})

    results = {
        'Node A': {
            'JableTV': {'ok': True, 'delay_ms': 120, 'error': ''},
            'Hanime1': {'ok': True, 'delay_ms': 130, 'error': ''},
        },
        'Node B': {
            'JableTV': {'ok': False, 'delay_ms': None, 'error': 'timeout',
                        'state': 'unreachable', 'status': None},
            'Hanime1': {'ok': False, 'delay_ms': None, 'error': 'timeout',
                        'state': 'unreachable', 'status': None},
        },
        'Node C': {
            'JableTV': {'ok': True, 'delay_ms': 200, 'error': ''},
            'Hanime1': {'ok': False, 'delay_ms': None, 'error': 'timeout',
                        'state': 'unreachable', 'status': None},
        },
    }
    probes = []

    def fake_probe(url, port, timeout_s):
        probes.append((url, port, timeout_s))
        if url == 'https://jable.tv/':
            return {'state': 'ok', 'status': 200, 'error': ''}
        return {'state': 'blocked', 'status': 403, 'error': 'Cloudflare'}

    calls.clear()
    seen = []
    out = clash.deep_check_matrix(
        client, '🚀 节点选择', ['Node A', 'Node B', 'Node C'],
        [('JableTV', 'https://jable.tv/'), ('Hanime1', 'https://hanime1.me/')],
        results, port=7890, timeout_ms=5000,
        on_cell=lambda node, site, cell: seen.append((node, site, cell['state'])),
        probe=fake_probe, original_now='Node X')
    assert out is results
    assert [body['name'] for _path, body in calls] == [
        'Node A', 'Node C', 'Node X']
    assert len(probes) == 4
    assert probes[0] == ('https://jable.tv/', 7890, 5.0)
    assert results['Node A']['JableTV'] == {
        'ok': True, 'delay_ms': 120, 'error': '', 'state': 'ok',
        'status': 200}
    assert results['Node A']['Hanime1'] == {
        'ok': False, 'delay_ms': 130, 'error': 'Cloudflare',
        'state': 'blocked', 'status': 403}
    assert results['Node B']['JableTV']['state'] == 'unreachable'
    assert results['Node B']['JableTV']['ok'] is False
    assert results['Node C']['Hanime1']['state'] == 'blocked'
    assert results['Node C']['JableTV']['state'] == 'ok'
    assert sum(1 for _n, _s, state in seen if state == 'blocked') == 2


def test_deep_check_matrix_restores_even_on_probe_failure():
    calls = []

    class FakeClient:
        def put_json(self, path, body):
            calls.append(body['name'])
            return {}

    def broken_probe(url, port, timeout_s):
        return 'not a dict'

    results = {'Node A': {'JableTV': {'ok': True, 'delay_ms': 90, 'error': ''}}}
    out = clash.deep_check_matrix(
        FakeClient(), 'group', ['Node A'], [('JableTV', 'https://jable.tv/')],
        results, port=7890, timeout_ms=1000, probe=broken_probe,
        original_now='Node A')
    assert calls == ['Node A', 'Node A']
    assert out['Node A']['JableTV']['state'] == 'error'
    assert out['Node A']['JableTV']['ok'] is False
    assert out['Node A']['JableTV']['delay_ms'] == 90
