"""Multi-connection ranged transport for HLS segments (fast engine).

The built-in downloader historically fetched each media segment with a single
HTTP request (one connection per worker thread, see ``M3U8Crawler._scrape``).
That leaves bandwidth on the table whenever the CDN throttles per connection.

This module adds a high-throughput transport modelled on the open-source
engines studied for this project:

* Mister Download Manager (MDM, Rust) - piece downloading with a shared
  connection pool, dynamic re-splitting of slow/failed pieces;
* N_m3u8DL-RE - large segments of an HLS playlist are split into HTTP Range
  requests and downloaded with several threads;
* aria2 - bounded concurrent connections with work stealing across ranges.

The design keeps the scope tight: only the *transport* for one segment is
replaced.  ``M3U8Crawler._scrape`` still decrypts, validates, transforms,
publishes and accounts every segment exactly once, so site hooks, resume
caches, partial exports, denial heuristics and storage-safety checks continue
to work unchanged.

Flow for one segment:

1. Probe with ``Range: bytes=0-<probe>``.
   * ``200`` -> the server ignored Range; the probe response is handed back
     untouched so the caller uses the legacy single-connection path.
   * anything but ``206`` -> handed back untouched (normal HTTP error
     handling / Retry-After / denial classification applies).
   * ``206`` -> the probe body doubles as the first piece.
2. The remaining bytes are split into pieces and fetched by a small worker
   pool.  Every request takes one permit from a shared connection budget, so
   parallel segments and parallel pieces together stay under the user's
   connection limit.  Whichever worker finishes first takes the next piece
   (work stealing); a piece that keeps failing is split in half while it is
   larger than ``min_chunk``.
3. When the ranged path cannot complete, the caller falls back to one legacy
   full request - the download is never silently truncated.
"""
from __future__ import annotations

import threading
import time
from collections import deque
from dataclasses import dataclass


# --- tuning constants -------------------------------------------------------
PROBE_BYTES = 512 * 1024           # initial Range probe / first chunk size
MIN_CHUNK = 256 * 1024             # never split ranges below this size
MAX_CHUNK = 4 * 1024 * 1024        # largest range piece requested at once
MAX_CONNS_PER_SEGMENT = 8          # pieces fetched concurrently per segment
CHUNK_RETRIES = 2                  # attempts per piece before splitting it
RETRY_DELAY = 0.25                 # seconds (linear backoff per attempt)
BUDGET_POLL = 0.1                  # connection-budget wait slice (cancel check)


class RangeProtocolError(Exception):
    """A ranged response was malformed or stopped honouring Range requests."""


class RangeCancelled(Exception):
    """The job was cancelled while waiting for connections or chunks."""


class RangeTransferError(Exception):
    """All retries and splits for a piece were exhausted."""


@dataclass(frozen=True, slots=True)
class ContentRange:
    start: int
    end: int
    total: int


def parse_content_range(value) -> ContentRange | None:
    """Parse an HTTP ``Content-Range: bytes START-END/TOTAL`` header value."""
    if not isinstance(value, str):
        return None
    text = value.strip().lower()
    if not text.startswith('bytes '):
        return None
    span, sep, total_text = text[6:].strip().partition('/')
    if not sep or '-' not in span:
        return None
    start_text, _, end_text = span.partition('-')
    try:
        start = int(start_text.strip())
        end = int(end_text.strip())
        total = int(total_text.strip())
    except (TypeError, ValueError):
        return None
    if start < 0 or end < start or total <= 0 or end >= total:
        return None
    return ContentRange(start, end, total)


def header_value(headers, name: str) -> str:
    """Case-insensitive header lookup for dicts and requests-like headers."""
    if not headers:
        return ''
    try:
        value = headers.get(name)
    except Exception:
        value = None
    if value:
        return str(value)
    lowered = str(name).lower()
    try:
        items = headers.items()
    except Exception:
        return ''
    for key, candidate in items:
        if str(key).lower() == lowered and candidate:
            return str(candidate)
    return ''


def plan_chunks(first_end: int, total: int, connections: int,
                min_chunk: int = MIN_CHUNK,
                max_chunk: int = MAX_CHUNK) -> tuple[int, deque]:
    """Plan remaining byte ranges after the probe body ``[0..first_end]``.

    Returns ``(workers, deque[(start, end)])`` with inclusive byte indexes.
    About two pieces per worker are queued so fast connections can steal work
    from slow ones; very small remainders stay a single request.
    """
    remaining = total - (first_end + 1)
    if remaining <= 0:
        return 0, deque()
    try:
        wanted = int(connections)
    except (TypeError, ValueError):
        wanted = MAX_CONNS_PER_SEGMENT
    wanted = max(1, min(wanted, MAX_CONNS_PER_SEGMENT))
    workers = min(wanted, max(1, -(-remaining // min_chunk)))
    if workers <= 1:
        return 1, deque([(first_end + 1, total - 1)])
    size = -(-remaining // (workers * 2))
    size = max(min_chunk, min(max_chunk, size))
    chunks: deque = deque()
    position = first_end + 1
    while position < total:
        end = min(total - 1, position + size - 1)
        chunks.append((position, end))
        position = end + 1
    return workers, chunks


class RangeChunkPool:
    """Fetch the remainder of one segment with a shared connection budget.

    ``fetch(start, end)`` runs on worker threads and must return the exact
    bytes for the inclusive range (raising ``RangeProtocolError`` when the
    server refuses/mangles the range).  The caller-provided ``budget`` is a
    ``threading.BoundedSemaphore`` shared by every segment of a download.
    """

    def __init__(self, fetch, *, budget, cancel_check, connections,
                 min_chunk: int = MIN_CHUNK, max_chunk: int = MAX_CHUNK,
                 retries: int = CHUNK_RETRIES, retry_delay: float = RETRY_DELAY,
                 sleep=time.sleep):
        self._fetch = fetch
        self._budget = budget
        self._cancel_check = cancel_check
        self._connections = connections
        self._min_chunk = max(1, int(min_chunk))
        self._max_chunk = max(self._min_chunk, int(max_chunk))
        self._retries = max(0, int(retries))
        self._retry_delay = max(0.0, float(retry_delay))
        self._sleep = sleep
        self._lock = threading.Lock()
        self._pending: deque = deque()
        self._pieces: dict[int, bytes] = {}
        self._error: Exception | None = None
        self._cancelled = False

    # -- connection budget --------------------------------------------------
    def _acquire(self) -> bool:
        budget = self._budget
        if budget is None:
            return not self._cancel_check()
        while True:
            if self._cancel_check():
                return False
            try:
                if budget.acquire(timeout=BUDGET_POLL):
                    return True
            except ValueError:  # pragma: no cover - semaphore closed/overflow
                return False

    def _release(self) -> None:
        budget = self._budget
        if budget is not None:
            try:
                budget.release()
            except ValueError:  # pragma: no cover
                pass

    # -- worker -------------------------------------------------------------
    def _attempt(self, start: int, end: int):
        """Return piece bytes, ``None`` after retryable failures, or raise."""
        for attempt in range(self._retries + 1):
            if self._cancel_check():
                raise RangeCancelled()
            if not self._acquire():
                raise RangeCancelled()
            try:
                return self._fetch(start, end)
            except (RangeCancelled, RangeProtocolError):
                raise
            except Exception:
                pass
            finally:
                self._release()
            if attempt < self._retries and self._sleep is not None and self._retry_delay:
                self._sleep(self._retry_delay * (attempt + 1))
        return None

    def _worker(self) -> None:
        while True:
            if self._cancel_check():
                with self._lock:
                    self._cancelled = True
                return
            with self._lock:
                if self._error is not None or self._cancelled or not self._pending:
                    return
                start, end = self._pending.popleft()
            try:
                data = self._attempt(start, end)
            except RangeCancelled:
                with self._lock:
                    self._cancelled = True
                return
            except RangeProtocolError as exc:
                with self._lock:
                    if self._error is None:
                        self._error = exc
                return
            except Exception as exc:  # defensive: transport bugs surface loudly
                with self._lock:
                    if self._error is None:
                        self._error = RangeTransferError(str(exc) or type(exc).__name__)
                return
            if data is not None:
                with self._lock:
                    self._pieces[start] = data
                continue
            # Retries exhausted: split large pieces (MDM-style re-splitting).
            length = end - start + 1
            if length > self._min_chunk:
                mid = start + (length // 2)
                with self._lock:
                    self._pending.appendleft((mid, end))
                    self._pending.appendleft((start, mid - 1))
                continue
            with self._lock:
                if self._error is None:
                    self._error = RangeTransferError(
                        f'piece {start}-{end} failed after retries')
            return

    # -- entry point --------------------------------------------------------
    def run(self, first_end: int, total: int) -> dict[int, bytes]:
        """Fetch ``[first_end+1 .. total-1]`` and return {start: bytes}."""
        workers, chunks = plan_chunks(
            first_end, total, self._connections,
            min_chunk=self._min_chunk, max_chunk=self._max_chunk)
        if not chunks:
            return {}
        with self._lock:
            self._pending = chunks
            self._pieces = {}
            self._error = None
            self._cancelled = False
        if workers <= 1:
            # Single connection: run inline to avoid thread churn.
            self._worker()
        else:
            threads = [
                threading.Thread(target=self._worker, daemon=True,
                                 name=f'uav-range-{index}')
                for index in range(workers)
            ]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join()
        if self._cancelled:
            raise RangeCancelled()
        if self._error is not None:
            raise self._error
        return dict(self._pieces)


class FastResponse:
    """Minimal response object returned by the ranged transport on success."""

    __slots__ = ('status_code', 'content', 'headers', 'url',
                 '_uav_bandwidth_accounted')

    def __init__(self, status_code: int, content: bytes, headers=None, url: str = ''):
        self.status_code = status_code
        self.content = content
        self.headers = headers if headers is not None else {}
        self.url = url
        # Bytes were already throttled/accounted inside the transport.
        self._uav_bandwidth_accounted = True

    @property
    def text(self) -> str:
        return self.content.decode('utf-8', errors='replace')

    def close(self) -> None:
        return None


__all__ = [
    'PROBE_BYTES', 'MIN_CHUNK', 'MAX_CHUNK', 'MAX_CONNS_PER_SEGMENT',
    'CHUNK_RETRIES', 'RETRY_DELAY',
    'ContentRange', 'FastResponse', 'RangeCancelled', 'RangeChunkPool',
    'RangeProtocolError', 'RangeTransferError', 'header_value',
    'parse_content_range', 'plan_chunks',
]
