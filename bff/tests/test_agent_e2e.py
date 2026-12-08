"""Live end-to-end Agent-mode tests over the real BFF stack.

These tests call the real planner, synthesizer, SearXNG search and public-web
fetch through the same ``create_app`` wiring used in production. They require
real provider credentials and outbound network access, so they are excluded
from the default deterministic run and must be selected explicitly:

    cd bff
    uv run pytest -m e2e

The default ``uv run pytest`` deselects them through ``addopts`` in
``pyproject.toml``. Only the session store root, the approved workspace root
and the HTTP client target are local; every model, search and fetch dependency
is real.
"""

import json
from functools import partial
from types import SimpleNamespace
from uuid import uuid4

import httpx
import pytest
from pydantic import ValidationError

from app.agent_files import FilePolicy
from app.auth import TOKEN_SCOPE, create_credential
from app.main import create_app
from app.sessions import SessionStore
from app.settings import Settings, load_settings

pytestmark = pytest.mark.e2e

BASE = "/api/agent/sessions"
WORKSPACE_ID = "workspace"
REASONING = "low"


def events(response: httpx.Response) -> list[dict]:
    assert response.status_code == 200, response.text
    assert response.headers["content-type"].startswith("text/event-stream")
    body = response.text.strip()
    assert body, "Expected at least one SSE frame"
    parsed = []
    for frame in body.split("\n\n"):
        lines = frame.splitlines()
        assert lines[0].startswith("id: "), frame
        assert lines[1] == "event: agent", frame
        parsed.append(json.loads(lines[2].removeprefix("data: ")))
    return parsed


async def create_session(client: httpx.AsyncClient, settings: Settings) -> str:
    response = await client.post(
        BASE,
        json={
            "request_id": uuid4().hex,
            "model": settings.default_model,
            "reasoning_effort": REASONING,
        },
    )
    assert response.status_code == 200, response.text
    return response.json()["id"]


async def plan(client: httpx.AsyncClient, sid: str, content: str) -> dict:
    response = await client.post(
        f"{BASE}/{sid}/runs",
        json={"request_id": uuid4().hex, "content": content},
    )
    frames = events(response)
    rid = frames[-1]["run_id"]
    detail = await client.get(f"{BASE}/{sid}/runs/{rid}")
    assert detail.status_code == 200, detail.text
    run = detail.json()
    assert run["status"] == "awaiting_approval", run
    assert run["plan"], "Planner returned no plan"
    return run


async def approve(client: httpx.AsyncClient, sid: str, run: dict) -> dict:
    plan_info = run["plan"]
    response = await client.post(
        f"{BASE}/{sid}/runs/{run['id']}/execute",
        json={
            "request_id": uuid4().hex,
            "plan_id": plan_info["id"],
            "revision": plan_info["revision"],
            "digest": plan_info["digest"],
        },
    )
    events(response)
    detail = await client.get(f"{BASE}/{sid}/runs/{run['id']}")
    assert detail.status_code == 200, detail.text
    run = detail.json()
    assert run["status"] == "completed", run
    return run


def assert_plan_has(run: dict, tool: str) -> None:
    steps = run["plan"]["steps"]
    assert steps, "Approved plan must contain at least one step"
    assert any(str(step.get("tool")) == tool for step in steps), (
        f"Expected a {tool!r} step, got {[step.get('tool') for step in steps]}"
    )


def assert_answer(run: dict) -> None:
    answer = run.get("answer") or ""
    assert answer.strip(), "Synthesis returned an empty answer"


@pytest.fixture(scope="session")
def live_settings() -> Settings:
    try:
        return load_settings()
    except ValidationError as exc:
        pytest.skip(f"Live provider settings are unavailable: {exc}")


@pytest.fixture
async def live_credentials(live_settings: Settings):
    credential = create_credential(live_settings)
    try:
        await credential.get_token(TOKEN_SCOPE)
    except Exception as exc:
        pytest.skip(f"Live provider credentials are unavailable: {type(exc).__name__}: {exc}")
    finally:
        await credential.close()


@pytest.fixture
async def agent_app(live_settings: Settings, live_credentials, tmp_path, monkeypatch):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    sessions = tmp_path / "sessions"
    sessions.mkdir()

    # Keep the production composition; only relocate the approved workspace and
    # the durable session journal into the test's temporary directory.
    monkeypatch.setattr(
        "app.main.build_file_policy",
        lambda: FilePolicy({WORKSPACE_ID: workspace}),
    )
    monkeypatch.setattr("app.agent.SessionStore", partial(SessionStore, sessions))

    application = create_app(live_settings)
    async with application.router.lifespan_context(application):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=application),
            base_url="http://e2e",
            timeout=httpx.Timeout(240.0),
        ) as client:
            yield SimpleNamespace(client=client, workspace=workspace)


async def test_read_file_plan_approve_and_answer(agent_app, live_settings):
    (agent_app.workspace / "note.txt").write_text(
        "E2E-READ-ALPHA\nE2E-READ-BETA\n", encoding="utf-8"
    )
    sid = await create_session(agent_app.client, live_settings)
    run = await plan(
        agent_app.client,
        sid,
        f"Read the file note.txt in workspace {WORKSPACE_ID} and summarize what it says.",
    )
    assert_plan_has(run, "read_file")
    final = await approve(agent_app.client, sid, run)
    results = final["results"]
    assert any(
        result.get("path") == "note.txt" and "E2E-READ-ALPHA" in (result.get("content") or "")
        for result in results
    ), results
    assert_answer(final)


async def test_grep_in_folder_plan_approve_and_answer(agent_app, live_settings):
    (agent_app.workspace / "records.txt").write_text(
        "first line\nE2E-GREP-NEEDLE\nlast line\n", encoding="utf-8"
    )
    sid = await create_session(agent_app.client, live_settings)
    run = await plan(
        agent_app.client,
        sid,
        f"Which file in workspace {WORKSPACE_ID} mentions E2E-GREP-NEEDLE? Quote the line.",
    )
    assert_plan_has(run, "grep_in_folder")
    final = await approve(agent_app.client, sid, run)
    results = final["results"]
    assert any(
        result.get("grep") is not None and "E2E-GREP-NEEDLE" in (result.get("content") or "")
        for result in results
    ), results
    assert_answer(final)


async def test_web_search_through_searxng(agent_app, live_settings):
    if live_settings.searxng_url is None:
        pytest.skip("SEARXNG_URL is not configured")
    sid = await create_session(agent_app.client, live_settings)
    run = await plan(
        agent_app.client,
        sid,
        "Search the web for recent information about the Python programming language "
        "and summarize the top results.",
    )
    assert_plan_has(run, "web_search")
    final = await approve(agent_app.client, sid, run)
    searches = [result for result in final["results"] if result.get("search")]
    assert searches, final["results"]
    hits = searches[0]["search"].get("results") or []
    assert hits, "SearXNG returned no results for a mainstream query"
    assert all(hit.get("url") for hit in hits), hits
    assert_answer(final)


async def test_web_fetch_public_page(agent_app, live_settings):
    url = "https://example.com/"
    sid = await create_session(agent_app.client, live_settings)
    run = await plan(
        agent_app.client,
        sid,
        f"Read {url} and report its title and main text.",
    )
    assert_plan_has(run, "web_fetch")
    final = await approve(agent_app.client, sid, run)
    fetches = [result for result in final["results"] if result.get("fetch")]
    assert fetches, final["results"]
    metadata = fetches[0]["fetch"]
    assert metadata["requested_url"] == url, metadata
    assert metadata["status_code"] == 200, metadata
    assert metadata["content_type"].split(";", 1)[0].strip().lower() == "text/html", metadata
    assert metadata["returned_chars"] > 0, metadata
    # example.com is maintained externally: assert extractable content invariants,
    # never its exact wording.
    content = fetches[0].get("content") or ""
    assert len(content.strip()) >= 10, content
    assert fetches[0].get("error") is None, fetches[0]
    assert_answer(final)
