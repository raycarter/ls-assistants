import asyncio
from urllib.parse import parse_qs

import httpx
import pytest

from app.tools.web_search import MAX_RESPONSE_BYTES, SearXNGSearch, WebSearchError


async def test_request_normalization_truncation_and_incomplete():
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(
            200,
            json={
                "query": "hello & world",
                "results": [
                    {"title": "First", "url": "https://example.com", "content": "Text"},
                    {
                        "title": "Second",
                        "url": "https://example.org",
                        "publishedDate": "2024-01-01",
                    },
                    {"title": "Third", "url": "https://example.net", "content": "More"},
                ],
                "unresponsive_engines": [["engine", "private error"]],
            },
        )

    async with httpx.AsyncClient(
        transport=httpx.MockTransport(handler), follow_redirects=True, auth=("user", "password")
    ) as client:
        searcher = SearXNGSearch("HTTP://LOCALHOST:80/proxy/", client)
        assert searcher.base_url == "http://localhost/proxy"
        assert searcher.policy_identity == "searxng-v1:http://localhost/proxy"
        results, truncated, incomplete = await searcher.search("hello & world", 2)
    assert len(requests) == 1
    request = requests[0]
    assert request.method == "POST"
    assert str(request.url) == "http://localhost/proxy/search"
    assert request.headers["accept-encoding"] == "identity"
    assert "authorization" not in request.headers
    assert parse_qs(request.content.decode()) == {
        "q": ["hello & world"],
        "format": ["json"],
        "pageno": ["1"],
    }
    assert request.extensions["timeout"]["read"] == 10.0
    assert results == [
        {"title": "First", "url": "https://example.com", "snippet": "Text", "published_date": None},
        {
            "title": "Second",
            "url": "https://example.org",
            "snippet": "",
            "published_date": "2024-01-01",
        },
    ]
    assert truncated is True
    assert incomplete is True


@pytest.mark.parametrize(
    "url,normalized",
    [
        ("https://example.com/", "https://example.com"),
        ("http://127.0.0.1:8080/a-b/v1/", "http://127.0.0.1:8080/a-b/v1"),
        ("http://[::1]:80", "http://[::1]"),
    ],
)
async def test_base_url_normalization(url, normalized):
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(lambda request: pytest.fail())
    ) as client:
        assert SearXNGSearch(url, client).base_url == normalized


@pytest.mark.parametrize(
    "url",
    [
        None,
        "",
        "localhost",
        "ftp://example.com",
        "http://",
        "http://user@example.com",
        "http://user:secret@example.com",
        "http://example.com?",
        "http://example.com#",
        "http://example.com/?q=x",
        "http://example.com/#x",
        "http://example.com:0",
        "http://example.com:99999",
        "http://example.com:",
        "http://example.com/a//b",
        "http://example.com/a/../b",
        "http://example.com/./x",
        "http://example.com/%2e%2e/x",
        "http://example.com/%252e%252e/x",
        "http://example.com/a\\b",
        "http://example.com/a b",
        "http://[fe80::1%25en0]/",
        "http://example.com\n.evil/",
    ],
)
async def test_invalid_base_url(url):
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(lambda request: pytest.fail())
    ) as client:
        with pytest.raises(ValueError, match="^invalid base_url$"):
            SearXNGSearch(url, client)


@pytest.mark.parametrize("value", [0, 21, True, 1.0, "1", None])
async def test_invalid_max_results(value):
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(lambda request: pytest.fail())
    ) as client:
        with pytest.raises(ValueError, match="max_results"):
            await SearXNGSearch("http://localhost", client).search("query", value)


@pytest.mark.parametrize("query", ["", "  ", None, 123])
async def test_invalid_query(query):
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(lambda request: pytest.fail())
    ) as client:
        with pytest.raises(ValueError, match="query"):
            await SearXNGSearch("http://localhost", client).search(query, 1)


@pytest.mark.parametrize("value", [1, 20])
async def test_optional_fields_and_boundaries(value):
    data = {"results": [{"title": "t", "url": "u", "publishedDate": None}]}
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(lambda request: httpx.Response(200, json=data))
    ) as client:
        assert await SearXNGSearch("http://localhost", client).search("q", value) == (
            [{"title": "t", "url": "u", "snippet": "", "published_date": None}],
            False,
            True,
        )


@pytest.mark.parametrize("echo", ["normalized query", "q", None])
@pytest.mark.parametrize("engines,incomplete", [([], False), ([["engine", "private"]], True)])
async def test_echo_is_not_provenance_and_engine_health_is_reported(echo, engines, incomplete):
    seen = []

    def handler(request):
        seen.append(parse_qs(request.content.decode())["q"][0])
        return httpx.Response(
            200, json={"query": echo, "results": [], "unresponsive_engines": engines}
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        assert await SearXNGSearch("http://localhost", client).search(
            "  !directive query  ", 1
        ) == ([], False, incomplete)
    assert seen == ["  !directive query  "]


@pytest.mark.parametrize(
    "data",
    [
        None,
        [],
        {},
        {"results": {}},
        {"results": [], "unresponsive_engines": None},
        {"results": [None]},
        {"results": [{"url": "u"}]},
        {"results": [{"title": "t"}]},
        {"results": [{"title": 1, "url": "u"}]},
        {"results": [{"title": "t", "url": "u", "content": None}]},
        {"results": [{"title": "t", "url": "u", "publishedDate": 1}]},
    ],
)
async def test_malformed_response(data):
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(lambda request: httpx.Response(200, json=data))
    ) as client:
        with pytest.raises(WebSearchError, match="^Web search failed$") as exc:
            await SearXNGSearch("http://localhost", client).search("q", 1)
        assert exc.value.__context__ is None
        assert exc.value.__cause__ is None


@pytest.mark.parametrize("kind", ["redirect", "http", "json", "transport", "timeout"])
async def test_failures_are_sanitized_and_redirects_not_followed(kind):
    seen = []

    def handler(request):
        seen.append(request)
        if kind == "timeout":
            raise httpx.ReadTimeout("private error", request=request)
        if kind == "transport":
            raise httpx.ConnectError("private error", request=request)
        if kind == "redirect":
            return httpx.Response(307, headers={"Location": "http://evil.example/"})
        if kind == "json":
            return httpx.Response(200, text="private error")
        return httpx.Response(400, text="private error")

    async with httpx.AsyncClient(
        transport=httpx.MockTransport(handler), follow_redirects=True
    ) as client:
        with pytest.raises(WebSearchError, match="^Web search failed$") as exc:
            await SearXNGSearch("http://localhost", client).search("q", 1)
    assert len(seen) == 1
    assert exc.value.__context__ is None
    assert exc.value.__cause__ is None


class ChunkStream(httpx.AsyncByteStream):
    def __init__(self, chunks):
        self.chunks = chunks
        self.closed = False
        self.read_count = 0

    async def __aiter__(self):
        for chunk in self.chunks:
            self.read_count += 1
            yield chunk

    async def aclose(self):
        self.closed = True


async def test_oversized_stream_closes_without_reading_further():
    stream = ChunkStream([b"x" * MAX_RESPONSE_BYTES, b"x", b"never read"])
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(lambda request: httpx.Response(200, stream=stream))
    ) as client:
        with pytest.raises(WebSearchError, match="^Web search response exceeds size limit$") as exc:
            await SearXNGSearch("http://localhost", client).search("q", 1)
    assert stream.closed and stream.read_count == 2
    assert exc.value.__context__ is None


@pytest.mark.parametrize(
    "headers",
    [
        {"content-encoding": "gzip"},
        {"content-length": "invalid"},
        {"content-length": "1"},
        {"content-length": "999999999"},
    ],
)
async def test_encoding_and_content_length_are_enforced(headers):
    stream = ChunkStream([b"{}"])
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(
            lambda request: httpx.Response(200, headers=headers, stream=stream)
        )
    ) as client:
        with pytest.raises(WebSearchError):
            await SearXNGSearch("http://localhost", client).search("q", 1)
    assert stream.closed
    if headers.get("content-length") != "1":
        assert stream.read_count == 0


async def test_cancellation_closes_response_stream():
    started = asyncio.Event()

    class BlockingStream(httpx.AsyncByteStream):
        closed = False

        async def __aiter__(self):
            started.set()
            await asyncio.Event().wait()
            yield b""

        async def aclose(self):
            self.closed = True

    stream = BlockingStream()
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(lambda request: httpx.Response(200, stream=stream))
    ) as client:
        task = asyncio.create_task(SearXNGSearch("http://localhost", client).search("q", 1))
        await started.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert stream.closed


async def test_wall_clock_timeout_stops_slow_drip_and_closes(monkeypatch):
    monkeypatch.setattr("app.tools.web_search.SEARCH_TIMEOUT_SECONDS", 0.05)

    class SlowStream(httpx.AsyncByteStream):
        closed = False
        chunks = 0

        async def __aiter__(self):
            while True:
                await asyncio.sleep(0.01)
                self.chunks += 1
                yield b" "

        async def aclose(self):
            self.closed = True

    streams = []

    def handler(request):
        stream = SlowStream()
        streams.append(stream)
        return httpx.Response(200, stream=stream)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        searcher = SearXNGSearch("http://localhost", client)
        for _ in range(2):
            with pytest.raises(WebSearchError, match="^Web search failed$") as exc:
                await searcher.search("q", 1)
            assert exc.value.__context__ is None
    assert all(stream.closed and stream.chunks >= 1 for stream in streams)


async def test_cookies_are_isolated_across_concurrent_and_sequential_searches():
    requests = []
    both_started = asyncio.Event()
    release = asyncio.Event()

    async def handler(request):
        requests.append(request)
        if len(requests) <= 2:
            if len(requests) == 2:
                both_started.set()
            await release.wait()
        return httpx.Response(
            200,
            headers={"set-cookie": "provider_session=secret; Path=/"},
            json={"results": [], "unresponsive_engines": []},
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        client.cookies.set("existing", "shared", domain="localhost", path="/")
        searcher = SearXNGSearch("http://localhost", client)
        first = asyncio.create_task(searcher.search("first", 1))
        second = asyncio.create_task(searcher.search("second", 1))
        await asyncio.wait_for(both_started.wait(), 1)
        release.set()
        assert await asyncio.gather(first, second) == [([], False, False)] * 2
        assert await searcher.search("third", 1) == ([], False, False)
        assert list(client.cookies.jar) and len(client.cookies.jar) == 1
        assert client.cookies.get("existing") == "shared"
        assert client.cookies.get("provider_session") is None
    assert len(requests) == 3
    assert all("cookie" not in request.headers for request in requests)


async def test_borrowed_transport_lifetime_belongs_to_shared_client():
    class Transport(httpx.MockTransport):
        closed = False

        async def aclose(self):
            self.closed = True

    transport = Transport(lambda request: httpx.Response(200, json={"results": []}))
    async with httpx.AsyncClient(transport=transport) as client:
        searcher = SearXNGSearch("http://localhost", client)
        assert await searcher.search("q", 1) == ([], False, True)
        assert await searcher.search("q", 1) == ([], False, True)
        assert not transport.closed
    assert transport.closed
