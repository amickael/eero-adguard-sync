from __future__ import annotations

from urllib.parse import urljoin

import requests


class BaseURLSession(requests.Session):
    def __init__(self, base_url: str, timeout: float = 10.0):
        super().__init__()
        self.base_url = base_url
        self.timeout = timeout

    def request(
        self, method: str, url: str | bytes, *args, **kwargs
    ) -> requests.Response:
        # Apply a sane default timeout so a hung or unreachable AdGuard server
        # can never block the CLI indefinitely. Callers may still override the
        # timeout per request via the ``timeout`` keyword argument.
        kwargs.setdefault("timeout", self.timeout)
        return super().request(method, urljoin(self.base_url, url), *args, **kwargs)
