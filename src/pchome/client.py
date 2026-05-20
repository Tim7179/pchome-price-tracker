"""PChome HTTP client with rate-limiting and browser UA defaults."""

import time
from typing import Any

import httpx

_BROWSER_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
)


class PChomeClient(httpx.Client):
    """httpx.Client subclass with browser UA and 1-second rate-limit."""

    def __init__(self, **kwargs: Any) -> None:
        headers: dict[str, str] = {"User-Agent": _BROWSER_UA}
        extra = kwargs.pop("headers", {})
        if isinstance(extra, dict):
            headers.update(extra)
        super().__init__(headers=headers, **kwargs)
        self._last_request: float = 0.0

    def send(
        self,
        request: httpx.Request,
        *,
        stream: bool = False,
        auth: Any = httpx.USE_CLIENT_DEFAULT,
        follow_redirects: Any = httpx.USE_CLIENT_DEFAULT,
    ) -> httpx.Response:
        elapsed = time.monotonic() - self._last_request
        time.sleep(max(0.0, 1.0 - elapsed))
        self._last_request = time.monotonic()
        return super().send(
            request,
            stream=stream,
            auth=auth,
            follow_redirects=follow_redirects,
        )
