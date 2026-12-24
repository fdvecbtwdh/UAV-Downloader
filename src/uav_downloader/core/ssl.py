# coding: utf-8
"""One shared ssl.SSLContext for all requests-based HTTP, built once on the main
thread. Constructing SSLContexts concurrently across threads crashes OpenSSL on
some Windows builds (access violation); reusing ONE prebuilt context is safe."""
import os
import ssl
import threading

import requests
from urllib3.poolmanager import PoolManager

_SHARED_SSL_CTX = None
_lock = threading.Lock()


def get_shared_ssl_context():
    global _SHARED_SSL_CTX
    if _SHARED_SSL_CTX is None:
        with _lock:
            if _SHARED_SSL_CTX is None:
                try:
                    import certifi
                    ca_path = certifi.where()
                    # Loading certifi through OpenSSL's cafile path can be very
                    # slow on Windows; passing the same PEM via cadata is fast.
                    with open(ca_path, 'r', encoding='ascii') as handle:
                        ca_data = handle.read()
                    _SHARED_SSL_CTX = ssl.create_default_context(cadata=ca_data)
                except Exception:
                    try:
                        import certifi as _certifi
                        _SHARED_SSL_CTX = ssl.create_default_context(
                            cafile=_certifi.where())
                    except Exception:
                        _SHARED_SSL_CTX = ssl.create_default_context()
    return _SHARED_SSL_CTX


class SharedSSLAdapter(requests.adapters.HTTPAdapter):
    def __init__(self, *args, **kwargs):
        self._proxy_lock = threading.RLock()
        super().__init__(*args, **kwargs)

    def init_poolmanager(self, connections, maxsize, block=False, **kw):
        kw['ssl_context'] = get_shared_ssl_context()
        self.poolmanager = PoolManager(num_pools=connections, maxsize=maxsize, block=block, **kw)

    def proxy_manager_for(self, proxy, **kw):
        context = get_shared_ssl_context()
        kw['ssl_context'] = context
        kw['proxy_ssl_context'] = context
        with self._proxy_lock:
            return super().proxy_manager_for(proxy, **kw)

    def cert_verify(self, conn, url, verify, cert):
        # requests normally writes certifi's cafile path onto every connection;
        # urllib3 then reloads that file into the context before each TLS
        # handshake (seconds of CPU on some Windows Python builds).  The shared
        # context already trusts certifi's roots, so nothing needs reloading
        # for the default verify=True case.
        if verify is True and str(url).lower().startswith('https'):
            conn.cert_reqs = 'CERT_REQUIRED'
            conn.ca_certs = None
            conn.ca_cert_dir = None
            if cert:
                if isinstance(cert, tuple):
                    cert_file, key_file = cert[0], cert[1]
                else:
                    cert_file, key_file = cert, None
                conn.cert_file = cert_file
                conn.key_file = key_file
                if cert_file and not os.path.exists(cert_file):
                    raise OSError(
                        'Could not find the TLS certificate file, '
                        f'invalid path: {cert_file}')
                if key_file and not os.path.exists(key_file):
                    raise OSError(
                        'Could not find the TLS key file, '
                        f'invalid path: {key_file}')
            return
        super().cert_verify(conn, url, verify, cert)
