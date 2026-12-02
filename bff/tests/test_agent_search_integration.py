"""Offline search approval, evidence validation and cancellation integration."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from urllib.parse import parse_qs

import httpx
import pytest
from pydantic import ValidationError

from app.agent import (
    SEARCH_FIRST_PAGE_NOTE,
    SEARCH_INCOMPLETE_NOTE,
    SEARCH_PROVENANCE_NOTE,
    SEARCH_TRUNCATED_NOTE,
    search_coverage_note,
)
from app.agent_responses import _check_shape, proposal_schema
from app.agent_schemas import Cancel, PlanIdentity, Proposal, SearchArguments, StepResult
from app.main import create_app
from tests.test_agent import BASE, CREATE, approval, consume, decode, run_detail
from tests.test_agent_fetch import fetch_setup as fetch_setup

HIT = {
    "title": "Example",
    "url": "https://example.org/",
    "snippet": "Evidence",
    "published_date": None,
}


async def test_main_injects_isolated_search_client_without_startup_request(
    monkeypatch, settings_factory, mock_client
):
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(
            200,
            json={
                "results": [{"title": HIT["title"], "url": HIT["url"], "content": HIT["snippet"]}],
                "unresponsive_engines": [["engine", "unavailable"]],
            },
        )

    search_client = httpx.AsyncClient(transport=httpx.MockTransport(handler), trust_env=False)
    llm_client = httpx.AsyncClient(transport=httpx.MockTransport(handler), trust_env=False)
    monkeypatch.setattr("app.main.create_http_client", lambda **kwargs: search_client)
    settings = settings_factory(searxng_url="https://search.example/")
    app = create_app(
        settings,
        credential_factory=Mock(return_value=SimpleNamespace(close=AsyncMock())),
        client_factory=Mock(return_value=mock_client),
        agent_http_client_factory=lambda **kwargs: llm_client,
    )
    async with app.router.lifespan_context(app):
        assert requests == []
        assert app.state.agent_service.searcher.base_url == "https://search.example"
        assert await app.state.agent_service.searcher.search("exact query", 2) == (
            [HIT],
            False,
            True,
        )
        assert str(requests[0].url) == "https://search.example/search"
        assert parse_qs(requests[0].content.decode()) == {
            "q": ["exact query"],
            "format": ["json"],
            "pageno": ["1"],
        }
    assert search_client.is_closed and llm_client.is_closed


def search_proposal():
    return {
        "objective": "Search",
        "assumptions": [],
        "steps": [
            {
                "title": "Search",
                "description": "Find sources",
                "tool": "web_search",
                "arguments": {"query": "exact query", "max_results": 2},
            }
        ],
    }


async def plan(client):
    sid = (await client.post(BASE, json=CREATE)).json()["id"]
    frames = decode(
        await client.post(f"{BASE}/{sid}/runs", json={"request_id": "plan", "content": "Search"})
    )
    return sid, await run_detail(client, sid, frames[-1]["run_id"])


def test_search_schema_and_result_exclusivity():
    _check_shape(search_proposal(), proposal_schema())
    Proposal.model_validate(search_proposal())
    for bad in (
        {"query": " ", "max_results": 1},
        {"query": "x", "max_results": True},
        {"query": "x", "max_results": 21},
        {"query": "x", "max_results": 0},
    ):
        with pytest.raises(ValidationError):
            SearchArguments.model_validate(bad)
    base = {
        "step_id": "a",
        "status": "completed",
        "time": "now",
        "content": "",
        "search": {"query": "x", "max_results": 1, "results": [HIT]},
    }
    assert StepResult.model_validate(base).search.results[0].url == HIT["url"]
    legacy = StepResult.model_validate(base)
    assert not legacy.search.truncated and not legacy.search.incomplete
    assert legacy.model_dump()["search"] == base["search"]
    for extra in ({"content": "text"}, {"path": "a"}, {"truncated": True}, {"status": "running"}):
        with pytest.raises(ValidationError):
            StepResult.model_validate(base | extra)


async def test_approval_records_exact_search_and_never_fetches(fetch_setup):
    fetch_setup.planner.plan.return_value = Proposal.model_validate(search_proposal())
    searcher = SimpleNamespace(
        base_url="https://search.example",
        policy_identity="searxng-v1:https://search.example",
        search=AsyncMock(return_value=([HIT], False, False)),
    )
    async with fetch_setup.opened() as (client, owner, _):
        owner.searcher = searcher
        sid, run = await plan(client)
        assert run["status"] == "awaiting_approval"
        searcher.search.assert_not_awaited()
        path = f"{BASE}/{sid}/runs/{run['id']}/execute"
        assert (
            await client.post(path, json={**approval(run), "digest": "0" * 64})
        ).status_code == 409
        searcher.search.assert_not_awaited()
        response = await client.post(path, json=approval(run))
        assert decode(response)[-1]["type"] == "run.completed"
        completed = await run_detail(client, sid, run["id"])
        assert completed["answer"].startswith(
            SEARCH_FIRST_PAGE_NOTE + "\n\n" + SEARCH_PROVENANCE_NOTE + "\n\n"
        )
        result = completed["results"][0]
        assert result["content"] == "" and result["search"] == {
            "query": "exact query",
            "max_results": 2,
            "results": [HIT],
        }
        searcher.search.assert_awaited_once_with("exact query", 2)
        fetch_setup.fetcher.fetch.assert_not_awaited()
        assert (await client.post(path, json=approval(run, "again"))).status_code == 409


async def test_unconfigured_preflight_and_revoked_policy(fetch_setup):
    fetch_setup.planner.plan.return_value = Proposal.model_validate(search_proposal())
    async with fetch_setup.opened() as (client, owner, _):
        sid, run = await plan(client)
        assert run["status"] == "failed" and run["error"]["code"] == "unsupported_capability"
        assert run["plan"] is None

        owner.searcher = SimpleNamespace(
            base_url="https://search.example",
            policy_identity="searxng-v1:https://search.example",
            search=AsyncMock(return_value=([HIT], False, False)),
        )
        sid = (await client.post(BASE, json={**CREATE, "request_id": "create-2"})).json()["id"]
        frames = decode(
            await client.post(
                f"{BASE}/{sid}/runs", json={"request_id": "plan", "content": "Search"}
            )
        )
        run = await run_detail(client, sid, frames[-1]["run_id"])
        searcher = owner.searcher
        owner.searcher = None
        response = await client.post(f"{BASE}/{sid}/runs/{run['id']}/execute", json=approval(run))
        assert response.status_code == 409 and response.json()["error"]["code"] == "policy_changed"
        searcher.search.assert_not_awaited()


@pytest.mark.parametrize(
    "truncated,incomplete", [(False, False), (True, False), (False, True), (True, True)]
)
async def test_search_coverage_warning_and_metadata(fetch_setup, truncated, incomplete):
    fetch_setup.planner.plan.return_value = Proposal.model_validate(search_proposal())
    async with fetch_setup.opened() as (client, owner, _):
        owner.searcher = SimpleNamespace(
            base_url="https://search.example",
            policy_identity="searxng-v1:https://search.example",
            search=AsyncMock(return_value=([HIT], truncated, incomplete)),
        )
        sid, run = await plan(client)
        response = await client.post(f"{BASE}/{sid}/runs/{run['id']}/execute", json=approval(run))
        assert decode(response)[-1]["type"] == "run.completed"
        completed = await run_detail(client, sid, run["id"])
        assert SEARCH_FIRST_PAGE_NOTE in completed["answer"]
        assert (SEARCH_TRUNCATED_NOTE in completed["answer"]) is truncated
        assert (SEARCH_INCOMPLETE_NOTE in completed["answer"]) is incomplete
        assert SEARCH_PROVENANCE_NOTE in completed["answer"]
        metadata = completed["results"][0]["search"]
        assert metadata.get("truncated", False) is truncated
        assert metadata.get("incomplete", False) is incomplete


def test_coverage_note_requires_bound_searxng_policy_and_completed_search():
    result = StepResult.model_validate(
        {
            "step_id": "legacy",
            "status": "completed",
            "time": "now",
            "content": "",
            "search": {"query": "old", "max_results": 2, "results": []},
        }
    )
    searxng = {"search_provider": "searxng-v1:https://search.example"}
    assert search_coverage_note({}, [result]) is None
    assert search_coverage_note({"search_provider": "tavily-v1"}, [result]) is None
    assert search_coverage_note(searxng, []) is None
    assert search_coverage_note(searxng, [result]) == SEARCH_FIRST_PAGE_NOTE
    running = StepResult(step_id="other", status="running", time="now", content="")
    assert search_coverage_note(searxng, [running]) is None


async def test_search_policy_binds_endpoint_and_rejects_old_approvals(fetch_setup):
    fetch_setup.planner.plan.return_value = Proposal.model_validate(search_proposal())
    async with fetch_setup.opened() as (client, owner, _):
        owner.searcher = SimpleNamespace(
            base_url="https://first.example",
            policy_identity="searxng-v1:https://first.example",
            search=AsyncMock(return_value=([HIT], False, False)),
        )
        sid, run = await plan(client)
        policy = run["plan"]["access_policy"]
        assert policy["search_provider"] == "searxng-v1:https://first.example"
        assert policy["search_endpoint"] == "https://first.example"
        from app.agent_schemas import AgentPlan

        plan_model = AgentPlan.model_validate(run["plan"])
        old_policy = {
            k: v for k, v in policy.items() if k not in {"search_provider", "search_endpoint"}
        }
        assert not owner.registry.matches(old_policy, plan_model.steps)
        owner.searcher.policy_identity = "other-v1:https://first.example"
        assert not owner.registry.matches(policy, plan_model.steps)
        owner.searcher.policy_identity = "searxng-v1:https://first.example"
        owner.searcher.base_url = "https://second.example"
        response = await client.post(f"{BASE}/{sid}/runs/{run['id']}/execute", json=approval(run))
        assert response.status_code == 409 and response.json()["error"]["code"] == "policy_changed"
        owner.searcher.search.assert_not_awaited()


async def test_search_policy_rechecked_after_intent(fetch_setup):
    fetch_setup.planner.plan.return_value = Proposal.model_validate(search_proposal())
    async with fetch_setup.opened() as (client, owner, _):
        owner.searcher = SimpleNamespace(
            base_url="https://first.example",
            policy_identity="searxng-v1:https://first.example",
            search=AsyncMock(return_value=([HIT], False, False)),
        )
        sid, run = await plan(client)
        transition = owner.transition

        async def change_endpoint_after_intent(op, kind, *args, **kwargs):
            result = await transition(op, kind, *args, **kwargs)
            if kind == "tool.intent":
                owner.searcher.base_url = "https://second.example"
            return result

        owner.transition = change_endpoint_after_intent
        response = await client.post(f"{BASE}/{sid}/runs/{run['id']}/execute", json=approval(run))
        assert decode(response)[-1]["error"]["code"] == "policy_changed"
        owner.searcher.search.assert_not_awaited()


@pytest.mark.parametrize(
    "response",
    [
        ([HIT, HIT, HIT], False, False),
        ([{**HIT, "snippet": 7}], False, False),
        ([HIT], 1, False),
        RuntimeError("secret-canary"),
    ],
)
async def test_invalid_or_failed_search_does_not_publish_or_leak(fetch_setup, response):
    fetch_setup.planner.plan.return_value = Proposal.model_validate(search_proposal())
    search = (
        AsyncMock(side_effect=response)
        if isinstance(response, Exception)
        else AsyncMock(return_value=response)
    )
    async with fetch_setup.opened() as (client, owner, _):
        owner.searcher = SimpleNamespace(
            base_url="https://search.example",
            policy_identity="searxng-v1:https://search.example",
            search=search,
        )
        sid, run = await plan(client)
        result = await client.post(f"{BASE}/{sid}/runs/{run['id']}/execute", json=approval(run))
        assert decode(result)[-1]["error"]["code"] == "web_search_failed"
        assert "secret-canary" not in result.text
        assert not any(r.event.type == "tool.result" for r in owner.store.records[sid])


async def test_cancel_drains_search_without_publishing(fetch_setup):
    fetch_setup.planner.plan.return_value = Proposal.model_validate(search_proposal())
    entered, cleaning, release = asyncio.Event(), asyncio.Event(), asyncio.Event()

    async def search(*args):
        entered.set()
        try:
            await asyncio.Event().wait()
        finally:
            cleaning.set()
            await release.wait()

    async with fetch_setup.opened() as (client, owner, _):
        owner.searcher = SimpleNamespace(
            base_url="https://search.example",
            policy_identity="searxng-v1:https://search.example",
            search=AsyncMock(side_effect=search),
        )
        sid, run = await plan(client)
        op = await owner.prepare(
            sid, PlanIdentity(**approval(run)), rid=run["id"], action="execute"
        )
        task = asyncio.create_task(consume(owner, op))
        try:
            await asyncio.wait_for(entered.wait(), 3)
            await owner.cancel(sid, run["id"], Cancel(request_id="stop", operation_id=op.id))
            await asyncio.wait_for(cleaning.wait(), 3)
            assert op.id in owner.active
        finally:
            release.set()
            await task
        assert not any(r.event.type == "tool.result" for r in owner.store.records[sid])
