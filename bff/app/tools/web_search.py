"""A bounded adapter for a configured SearXNG JSON search endpoint."""

import asyncio
import ipaddress
import json
import re
from urllib.parse import urlsplit

import httpx

MAX_RESPONSE_BYTES = 1024 * 1024
SEARCH_TIMEOUT_SECONDS = 10.0
SEARCH_TIMEOUT = httpx.Timeout(SEARCH_TIMEOUT_SECONDS)


class WebSearchError(Exception):
    """The search provider failed or returned an invalid response."""


def _normalize_base_url(base_url: str) -> str:
    # Restrict path segments to unreserved ASCII. In particular, encoded paths,
    # backslashes and dot segments can be interpreted differently by proxies.
    if (
        not isinstance(base_url, str)
        or not base_url
        or any(ord(char) <= 32 or ord(char) == 127 for char in base_url)
    ):
        raise ValueError("invalid base_url")
    try:
        parts = urlsplit(base_url)
        if (
            parts.scheme.lower() not in ("http", "https")
            or not parts.netloc
            or parts.username is not None
            or parts.password is not None
            or "?" in base_url
            or "#" in base_url
            or not parts.hostname
            or parts.netloc.endswith(":")
        ):
            raise ValueError
        port = parts.port
        if port is not None and not 1 <= port <= 65535:
            raise ValueError
        host = parts.hostname
        if ":" in host:
            if "%" in host:
                raise ValueError
            ipaddress.IPv6Address(host)
        elif not all(
            re.fullmatch(r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?", label)
            for label in host.rstrip(".").split(".")
        ):
            raise ValueError
        path = parts.path.rstrip("/")
        if parts.path and (not parts.path.startswith("/") or "//" in parts.path):
            raise ValueError
        if path and any(
            segment in (".", "..") or not re.fullmatch(r"[A-Za-z0-9._~-]+", segment)
            for segment in path[1:].split("/")
        ):
            raise ValueError
        origin = str(httpx.URL(f"{parts.scheme}://{parts.netloc}").copy_with(path=""))
        return origin + path
    except ValueError, httpx.InvalidURL:
        raise ValueError("invalid base_url") from None


class SearXNGSearch:
    def __init__(self, base_url: str, client: httpx.AsyncClient):
        self.base_url = _normalize_base_url(base_url)
        self.policy_identity = "searxng-v1:" + self.base_url
        self._client = client

    async def search(self, query: str, max_results: int) -> tuple[list[dict], bool, bool]:
        """Return ranked results, local truncation, and incomplete/unknown engine health."""
        if not isinstance(query, str) or not query.strip():
            raise ValueError("query must be a non-empty string")
        if type(max_results) is not int or not 1 <= max_results <= 20:
            raise ValueError("max_results must be an integer between 1 and 20")

        # Raise outside the handler to avoid attaching sensitive provider errors.
        error = None
        try:
            async with asyncio.timeout(SEARCH_TIMEOUT_SECONDS):
                result = await self._request(query, max_results)
        except _ResponseTooLarge:
            error = "Web search response exceeds size limit"
        except Exception:
            error = "Web search failed"
        if error:
            raise WebSearchError(error)
        return result

    async def _request(self, query: str, max_results: int) -> tuple[list[dict], bool, bool]:
        if self._client.is_closed:
            raise RuntimeError("search client is closed")
        url = self.base_url + "/search"
        # HTTPX has no public API to borrow a client's configured transport. A
        # non-owning wrapper preserves its connection pool and proxy routing,
        # while a per-request client isolates cookies, auth, headers and hooks.
        transport = self._client._transport_for_url(httpx.URL(url))
        async with httpx.AsyncClient(
            transport=_BorrowedTransport(transport), trust_env=False
        ) as client:
            async with client.stream(
                "POST",
                url,
                headers={"Accept-Encoding": "identity"},
                data={"q": query, "format": "json", "pageno": "1"},
                auth=None,
                follow_redirects=False,
                timeout=SEARCH_TIMEOUT,
            ) as response:
                if not 200 <= response.status_code < 300:
                    raise ValueError
                encoding = response.headers.get("content-encoding", "identity").strip().lower()
                if encoding != "identity":
                    raise ValueError
                length = response.headers.get("content-length")
                if length is not None:
                    if not length.isascii() or not length.isdecimal():
                        raise ValueError
                    declared_length = int(length)
                    if declared_length > MAX_RESPONSE_BYTES:
                        raise _ResponseTooLarge
                else:
                    declared_length = None
                body = bytearray()
                async for chunk in response.aiter_bytes():
                    if len(chunk) > MAX_RESPONSE_BYTES - len(body):
                        raise _ResponseTooLarge
                    body.extend(chunk)
                if declared_length is not None and len(body) != declared_length:
                    raise ValueError
                return self._parse(json.loads(body.decode("utf-8")), max_results)

    @staticmethod
    def _parse(data: object, max_results: int) -> tuple[list[dict], bool, bool]:
        if not isinstance(data, dict):
            raise ValueError
        results = data.get("results")
        engines = data.get("unresponsive_engines")
        if not isinstance(results, list) or (
            "unresponsive_engines" in data and not isinstance(engines, list)
        ):
            raise ValueError
        parsed = []
        for item in results[:max_results]:
            if not isinstance(item, dict):
                raise ValueError
            title, url, content = item.get("title"), item.get("url"), item.get("content", "")
            published_date = item.get("publishedDate")
            if (
                not isinstance(title, str)
                or not isinstance(url, str)
                or not isinstance(content, str)
                or (published_date is not None and not isinstance(published_date, str))
            ):
                raise ValueError
            parsed.append(
                {"title": title, "url": url, "snippet": content, "published_date": published_date}
            )
        return parsed, len(results) > max_results, engines is None or bool(engines)


class _BorrowedTransport(httpx.AsyncBaseTransport):
    """Delegate requests without taking ownership of the shared transport."""

    def __init__(self, transport: httpx.AsyncBaseTransport):
        self._transport = transport

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        return await self._transport.handle_async_request(request)


class _ResponseTooLarge(Exception):
    pass
