"""PChome HTTP client with rate-limiting and browser UA defaults."""

import time
from typing import Any

import httpx
from httpx._client import UseClientDefault
from httpx._types import AuthTypes

_BROWSER_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
)

_USE_CLIENT_DEFAULT: UseClientDefault = UseClientDefault()


class PChomeClient(httpx.Client):
    """httpx.Client with PChome-specific defaults.

    Enforces a 1-second minimum interval between requests to be polite.
    """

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
        auth: AuthTypes | UseClientDefault | None = _USE_CLIENT_DEFAULT,
        follow_redirects: bool | UseClientDefault = _USE_CLIENT_DEFAULT,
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
