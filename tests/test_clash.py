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
        'ok': True, 'delay_ms': 120, 'error': ''}
    assert results['Node B']['JableTV'] == {
        'ok': False, 'delay_ms': None, 'error': 'timeout'}
    assert results['Node C']['JableTV']['ok'] is False
    for node in results:
        cell = results[node]['Hanime1']
        assert cell['ok'] is False and cell['error'] == 'Timeout'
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
