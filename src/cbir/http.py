"""HTTP sopan: jeda minimum antar-request, retry dengan backoff, tulis atomik."""
import os
import threading
import time
from pathlib import Path

import requests

from .config import USER_AGENT


class PoliteClient:
    def __init__(self, min_interval: float, timeout: float = 60.0):
        self.min_interval = min_interval
        self.timeout = timeout
        self._lock = threading.Lock()
        self._last = 0.0
        self.session = requests.Session()
        self.session.headers["User-Agent"] = USER_AGENT

    def _wait(self) -> None:
        with self._lock:
            now = time.monotonic()
            delay = self._last + self.min_interval - now
            if delay > 0:
                time.sleep(delay)
            self._last = time.monotonic()

    def get(self, url: str, params=None, retries: int = 4) -> requests.Response | None:
        """Kembalikan Response 200; None bila 404. Lempar error untuk kegagalan lain."""
        for attempt in range(retries):
            self._wait()
            try:
                r = self.session.get(url, params=params, timeout=self.timeout)
            except requests.RequestException:
                time.sleep(2 ** attempt)
                continue
            if r.status_code == 200:
                return r
            if r.status_code == 404:
                return None
            if r.status_code in (429, 500, 502, 503, 504):
                time.sleep(5 * (attempt + 1))
                continue
            r.raise_for_status()
        raise RuntimeError(f"gagal mengunduh setelah {retries} percobaan: {url}")


def atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".part")
    tmp.write_bytes(data)
    os.replace(tmp, path)
