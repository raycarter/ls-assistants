# Agent mode implementation TODO

Design and research: [AGENT_MODE_TODO.md](AGENT_MODE_TODO.md).

This is the only implementation progress/evidence ledger; use the plan for architecture, contracts, rationale, and references. Phases group capabilities, not a mandatory backend-first waterfall: follow task prerequisites and bring forward the minimum pieces for the early vertical slice below. Mark a task complete only after its implementation and associated verification pass. The mocked tool slice, incremental storage, quota-free/paged-view increments, recorded LLM foundation, production planning, final synthesis, approved filesystem wiring, adaptive file reads, and literal folder grep are implemented and mock-verified with passing full regression checks. The full Agent release and phase gates remain incomplete. Checked tasks have scoped evidence in the verification records, not an implied full release.

**Current search contract:** Optional `SEARXNG_URL` replaces Tavily and identifies the SearXNG base URL; private HTTP is allowed and the instance must enable JSON format. Review shows the search destination. After approval, form POST `/search` with the exact query, `format=json` and `pageno=1`, with a 10-second per-request deadline; keep the first requested `max_results` (`1..20`), with truncation/incomplete flags. The response query may be normalized. Page 1 is always non-exhaustive; missing `unresponsive_engines` leaves upstream coverage unknown/incomplete. No cumulative search quota or arbitrary pagination is implied. The instance may share queries with upstream engines, whose failures can yield partial or empty results. Snippets are not fetched pages; a separate approved `web_fetch` step is required. Old history remains readable; changing the endpoint requires a new plan and approval.

The search URL is trusted operator configuration: private HTTP is allowed, but credentials, query and fragment are rejected. `truncated` indicates page hits limited by the requested maximum; `incomplete` indicates unknown or incomplete upstream coverage. Omitted optional flags mean false for compatibility, not exhaustive search. A plan with missing or unknown search-provider policy remains viewable but cannot be approved; obtain a new plan with known policy.

Search requests identity encoding and fails non-identity or over-1-MiB responses rather than truncating them; the size limit is per response, not a cumulative quota. Completed answers with a search result, including an empty one, receive a deterministic first-page and snippet-provenance note. Old versioned v3 registry plans need a fresh plan and approval. The SearXNG scope is complete with supplied mocked verification and independent reviews below; no live verification has been performed. Dated records are historical evidence for their stated increments.

**Firm constraint:** Borrow OpenCode's architectural/behavioral ideas only. Write the implementation independently; do not copy, translate, vendor, or adapt OpenCode implementation code or embed its runtime.

**Confirmed product rules (2026-10-19):** approve each plan once and obtain approval for each new/revised executable plan; no separate step/tool/query approval; no product-level step/call/run-duration or retained-history quotas; web search only when the task needs it. Record every LLM interaction in its session folder with plan, step/stage, timestamp, model, actual prompt/input, and observable response/output. Runtime quota removal is implemented. Step 3 established the recorded request/transport/attempt boundary; the subsequent direct HTTPX production planning/revision adapter is wired in `main.py` with mocked retry/configuration evidence, independent review, and passing full regression checks. The old injected fixture path is `logical_only` evidence.

## Phase 0 — Confirm decisions and establish the baseline

- [x] **P0-01** Research the current application and OpenCode; save the design plan.
- [ ] **P0-02 — Search service decision and setup:**
  - [x] Historical decision: user selected **Tavily** as the first provider on 2026-10-19; SearXNG has since replaced it.
  - [ ] Configure an optional SearXNG instance with JSON enabled for live use; live verification requires separate authorization. Scoped mocked verification is recorded below.
- [x] **P0-03 — User decision:** Approved `/tmp/ls-assistants` as the sole filesystem-tool root for this implementation phase; retain mandatory exclusions. Default read wiring is recorded under P2-02.
- [ ] **P0-04** Finalize schemas/transitions for one approval per plan, clarification replies/rejection, nonterminal cancelling, and renewed approval only when a new/revised executable plan is created.
- [x] **P0-05 — User decision:** Approve each plan once; approve any new/revised plan again; impose no product-level quotas; use web search only if needed; record every LLM interaction with plan/step/timestamp/model/prompt/response in its session folder.
- [x] **P0-06** Run the existing frontend/backend checks and record a clean Chat regression baseline.
- [ ] **P0-07** Specify commit/creation-idempotency recovery, complete interaction-record fields, per-request failure handling, and provider/model constraints without cumulative run allowances; usage/cost reporting is informational.
- [x] **P0-08** Migrate prototype plan/call/attempt/session/event/payload caps, fixed storage reservations, and overall planning/execution expiry out of the runtime; preserve existing journals and approval/idempotency guarantees during the change.

**Gate:** Required decisions and contracts are explicit; the existing application passes its baseline checks. A live search instance is not needed for mocked development.

## Early milestone — Validate a thin mocked vertical slice

After contracts and minimum Phase 1 primitives, bring forward a subset of P2-03, Phases 3–5, and the Phase 6–7 shell/review components. Do not wait for every tool or history presentation feature. Use the planned architecture with injected test doubles, not a second implementation. Keep broad tasks unchecked until their full requirements pass.

- [x] **M1-01** Demonstrate Chat/Agent switch → request → mocked tool-free plan → displayed approval scope → one fixture-backed approved `read_file` step → persisted result → reload/history.
- [x] **M1-02** Verify the slice rejects pre-approval work, rejection/duplicate approval execution, stale Stop, and Chat regressions; enforce durable approval, access bounds, and idempotency from the start.
- [ ] **M1-03 — User review:** Walk through the plan/review/Stop interaction before expanding all tools and audit presentation; record usability issues and contract changes.

## Phase 1 — Build durable Agent session storage

Depends on Phase 0 contracts.

- [ ] **P1-01** Add strict Agent schemas and injectable clock, ID generator, storage root, and complete LLM interaction identities without product-quota fields.
- [x] **P1-02** Ignore `/sessions/` in `bff/.gitignore` and verify it before writing real session records.
- [x] **P1-03** Create server-owned `<UTC-timestamp>-<4-random-chars>` folders exclusively, with collision retries and safe permissions/path handling.
- [x] **P1-04** Implement serialized append-only `events.jsonl` with schema version, sequence, server timestamps, and correlation IDs.
- [ ] **P1-05** Implement immutable plans, complete session-local prompt/response artifacts, incremental journals, and atomic rebuildable projections; flush/fsync before acknowledgement/publication and do not silently truncate retained LLM interactions.
  - [x] Storage Step 1: private incremental v2 entries and immutable request/plan/result/answer/logical-audit JSON payloads; one latest baseline/reference projection, compact indexes, and lazy historical reconstruction. Read legacy/mixed journals without rewriting approvals or public events.
  - [x] Step 3 scoped storage: typed private `llm.*` lifecycle, immutable canonical request/independent observation payloads, committed-reference readers, and unmatched-intent recovery with known metadata. Final checks and independent reviews support this scope; broader P1-05 remains open.
- [x] **P1-06** Persist command claims and creation keys/digests; rebuild the creation lookup from committed `session.created` records, serialize creation, and coordinate active session ownership without imposing cumulative work quotas.
- [x] **P1-07** Implement replay, incomplete-final-record/orphan recovery, and interrupted/unknown outcomes before admitting new commands, without automatic execution replay.
- [x] **P1-08** Implement archive/list filtering, paged history, and incremental storage without artificial session/event/payload quotas; stop new dispatch on actual recording failure, not an application-defined history allowance.
- [ ] **P1-09** Test collisions, unsafe paths, concurrent writes, partial/orphan records, commit ordering, disk failures, creation retry after a lost acknowledgement, restart idempotency, and pending/archive preservation.

**Gate:** Session history can be rebuilt from its journal; failures never silently restart work or publish uncommitted success.

## Phase 2 — Implement the four tools and shared policy

Depends on Phase 1 schemas and recording primitives.

- [ ] **P2-01** Add a fixed registry for `web_search`, `web_fetch`, `read_file`, and `grep_in_folder`, with strict argument/result validation.
  - [x] Scoped grep increment: recognize all four names; enable and strictly validate `read_file`/`web_fetch`/`grep_in_folder`, expose descriptions to the planner, and bind availability/policy to approval. Search was disabled at that checkpoint. Scoped grep and subsequent search evidence are recorded below; the all-four-tool parent remains open for broader requirements.
- [x] **P2-02** Enforce `/tmp/ls-assistants` as the sole configured filesystem-tool root, with shared exclusions, containment, and no-follow checks for read and grep; handle the trusted platform `/tmp` alias without permitting workspace symlink escapes or widening access.
  - [x] Scoped default root/read wiring: pure `agent_workspace.build_file_policy()` mapping for fixed `workspace`, Darwin physical `/private/tmp/ls-assistants` and non-Darwin logical `/tmp/ls-assistants`; unchanged descriptor no-follow and exclusion policy. Shared grep enforcement and focused tests now cover this scope; see the grep record below. Broader all-tool/release gates remain open.
- [x] **P2-03** Implement bounded text `read_file`: relative paths, numbered lines, pagination, safe errors, and truncation metadata.
- [x] **P2-04** Implement incremental literal `grep_in_folder`: filtered traversal, optional file glob, relative path/line matches, and paged/continuable results rather than cumulative scan/match quotas. Final scoped reviews and full checks are recorded in the grep record.
- [ ] **P2-05** Move blocking filesystem work off the event loop; add cooperative cancellation and retain ownership until workers settle.
- [x] **P2-06 — Scoped SearXNG search:** Task-dependent search with the configured endpoint, a single bounded result set, citations and per-request timeouts; no mandatory search step, per-run call quota, extra query approval, silent fallback, or implicit page fetching. Scoped mocked verification and independent reviews are recorded below; live verification remains open.
  - Scope includes first-page non-exhaustiveness, the `1..20` result bound, normalized response queries, missing `unresponsive_engines`, empty-result notes, destination review and the 10-second request deadline. Arbitrary result pagination is not implemented.
- [ ] **P2-07** Add safe configuration examples in `bff/.env.example`; keep credentials out of UI, logs, and tool results.
- [ ] **P2-08** Test path escapes, symlink races, secret exclusions through both tools, binary/special files, oversized data, cancellation, search failures, and missing configuration.
- [x] **P2-09** Implement `web_fetch` using HTTPX public HTTP(S) GET and static HTML/main-text/plain-text extraction; return requested/final URL, title, status/content type, retrieval timestamp, and extracted content with continuation when needed. No browser/JavaScript execution or arbitrary file downloads.
- [x] **P2-10** Test fetch SSRF controls at URL parsing, DNS, actual connection, and every redirect: private/loopback/link-local/reserved targets, metadata services, rebinding, URL credentials, and non-HTTP(S)/file schemes. Verify no ambient credential/cookie forwarding, safe extraction/rendering, operational errors/timeouts, cancellation, and recorded provenance/results.

**Gate:** All four tools are independently testable, respect filesystem/network policy, and handle paged I/O without cumulative task quotas; valid plans may use zero searches/fetches or fetch a supplied URL without searching.

## Phase 3 — Generate plans and enforce explicit approval

Depends on Phase 1 primitives and Phase 2 registry/policy schemas; full implementations of all tools need not block the slice. No tool implementation is exposed during planning. P3-08 is a prerequisite to the first planner call, not executor-only hardening.

- [x] **P3-01** Add BFF-owned, versioned Agent instructions independent of the editable Chat prompt catalogue.
- [ ] **P3-02** Implement tool-free structured planning with objective, unverified assumptions, ordered steps, intended tools, and expected results; allow no-tool/no-search plans and omit task-budget fields.
  - [x] Wire pure request construction and strict closed manual schema for objective/assumptions and at least one `read_file`/`web_fetch`/`grep_in_folder` step, with expected outcomes in descriptions; validate proposals in the coordinator. Planning-v3 passed with adaptive reads; planning-v4 grep and planning-v5 configured-search evidence are recorded below. Revision supplies feedback without old-plan history. No-tool plans remain open; the broad parent is partial.
- [ ] **P3-03** Validate capabilities; persist clarification question IDs and accept answers through discriminated `/revise` requests, with new planning operation IDs and stale-answer rejection.
- [x] **P3-04** Persist immutable plan revisions, stable step IDs, canonical digests, and frozen model/thinking/policy settings.
- [ ] **P3-05** Implement serialized clarification/review transitions and one approval before each plan's execution; steps, queries, tool calls, and ordinary retries must not ask for additional approval.
- [x] **P3-06** Claim each approved plan execution once and reject duplicate/stale execution commands; do not silently replay completed or interrupted work.
- [ ] **P3-07** Test approval once per plan, fresh approval for a new/revised plan, no extra approval for calls/queries/URLs/retries, no fetch or other tools before approval, spoofed approval, clarification, stale/duplicate commands, and waiting-state recovery.
- [ ] **P3-08** Before dispatch, allocate plan and step/stage identities and record each LLM interaction's timestamps/model/actual prompt/observable response, including retries/invalid/partial/failed attempts; control hidden SDK retries and verify complete planning/revision audit data.
  - [x] Add the explicit `RecordedPlanner` → `CanonicalRequest` / `AttemptRunner` → `SingleDispatchTransport.send_once` boundary and coordinator-owned proposal validation. Allocate candidate plan ID/revision and stage before planning/revision calls; bind unique interaction/attempt/retry lineage and the actual request's model plus explicit reasoning effort to the frozen selection.
  - [x] Retain exact application JSON input and every supplied observable event/response/explicit error body, including per-observation model/status/usage/failure metadata and full opaque continuation with `store=False`. Structurally exclude credential/client/settings/transport fields; preserve permitted content without substring redaction or guaranteed secret scrubbing. Keep provider outcome separate from valid/invalid proposal validation.
  - [x] Fsync intent/authorization before dispatch and outputs/outcomes/applicable validation before advancement; recheck Stop/storage health at scheduled transport entry. Treat authorization revocation as normal cancellation. Actual recording failure poisons/revokes work while retaining recording/transport cleanup ownership; timeout/cancellation revoke the runner.
  - [x] Index committed attempts and independent immutable audit payloads; recover unmatched intent as `interrupted/outcome_unknown`, retaining count and known metadata from committed output references without replay. Preserve legacy opaque audit compatibility. Provide internal `llm_attempts(..., limit=25, before=...)` / `llm_records(..., after=0, limit=50)` readers, without HTTP exposure.
  - [x] Add public-v2 neutral `llm.*` controls and TypeScript decoder/reducer compatibility coverage: no raw audit bodies, approval, terminal settlement, or step advancement. Retain the frozen v1 fixture unchanged. Final combined checks and scoped independent review evidence are in the Step 3 record.
  - [x] Complete independent Step 3 runtime/storage/public-contract re-reviews and full backend/frontend checks, including cancellation of operation/shutdown waiters and contradictory failure/success rejection.
  - [x] Integrate the direct HTTPX provider adapter and prove one send/no retry with mocked HTTP plus the actual `AsyncHTTPTransport(retries=0, trust_env=False)` configuration. This is not an Agent SDK retry claim; no Agent SDK is used. Chat SDK `max_retries=0` remains unchanged. No automatic retry policy was added; explicit attempts require durable failed/invalid predecessors and a revoked runner cannot retry.
  - [x] Wire the production planning/revision path in default `main.py` composition, sharing Chat's bearer provider and retaining ordered lifespan cleanup. Focused adapter/integration evidence, full checks, and independent review are recorded below.
  - [x] Integrate one recorded tool-free final synthesis over the original request, approved plan and all committed ordered results, using frozen approved model/effort and execution-bound synthesis identity; see the MVP synthesis record below.
  - [ ] Complete actual model-driven step execution, continuation replay, and full audit-history UI. MVP final synthesis does not complete these capabilities or the broad P3-08 parent.

**Gate:** Only an explicit valid user command can authorize the reviewed revision; no model message, tool output, or reused approval can do so.

## Phase 4 — Execute approved steps sequentially

Depends on storage/approval primitives and the tool(s) used by the slice; complete the full Phase 2–3 gates before release.

- [ ] **P4-01** Implement coordinator-owned step selection and a Responses/function-call loop without cumulative step/round/call/run-duration quotas.
- [ ] **P4-02** Collect complete arguments and validate the terminal provider response before dispatch; accept tool-only intermediate responses.
- [ ] **P4-03** Preserve canonical response items, matching `call_id` outputs, and required opaque reasoning continuation; retain `store=False`.
- [ ] **P4-04** Reuse complete per-interaction recording for execution/synthesis/retries; enforce sequential tool execution regardless of provider parallel-call settings.
- [ ] **P4-05** Check available tools, filesystem/network policy, and state on every call; persist intent/results without asking the user to approve individual calls or URLs within the approved plan.
- [x] **P4-06** Remove prototype run/call/attempt quotas and overall expiry; continue the approved plan as needed, use search only when useful, and await approval if a genuinely new executable plan is created.
- [ ] **P4-07** Implement targeted nonterminal cancelling, per-request timeout/failure handling, and cleanup; retain settlement ownership and stop dispatch if recording actually fails.
- [ ] **P4-08** Produce step results and a final evidence-based synthesis without extra unapproved tool work.
  - [x] MVP final synthesis after exact approved tool calls: reload complete ordered committed results and approved-plan snapshot, make one audited tool-free request, validate before atomic answer/completion, retain results on failure, and enforce Stop/publication barriers. Model-driven step results remain open, so the broad parent stays partial.
- [ ] **P4-09** Test partial/invalid calls, filesystem/network escapes, prompt injection from fetched pages, refusals, retries, zero-search and fetch-only plans, work beyond former quotas, unknown outcomes, full prompt/response retention, and recording failures.

**Gate:** Execution follows the approved plan and access policy, with every LLM interaction durably recorded, no cumulative product quotas, and no extra step/tool/query approval.

## Phase 5 — Expose Agent APIs and progress events

Use Phase 0 contracts to bring forward the slice's routes alongside their minimal storage/planning/execution dependencies; full completion requires Phases 1–4. Keep existing Chat endpoints/contracts unchanged.

- [x] **P5-01** Compose Agent services into BFF lifespan while preserving existing Azure credential/client ownership and cleanup.
- [x] **P5-02** Add session list/create/get/preferences/archive endpoints, lock preferences for all nonterminal run states, and return pending archive status until local work settles.
- [ ] **P5-03** Add planning, clarification-answer/plan-feedback revision, waiting-state rejection, approval-execution, and targeted cancellation endpoints with strict state validation.
- [x] **P5-04** Add a separate typed Agent SSE contract and paginated journal replay using committed event sequences.
- [ ] **P5-05** Apply durable idempotency and payload binding; reject stale/conflicting commands without duplicate execution.
- [x] **P5-06** Bind Stop/disconnect to the owning operation; distinguish `202` cancelling from known terminal outcomes and keep settlement ownership without continuing plan execution.
- [x] **P5-07** Handle per-request provider/transport timeouts, backpressure, bounded cleanup, safe errors, and controlled artifact access without an overall Agent-run deadline.
- [ ] **P5-08** Test direct ASGI disconnects, delayed Stop, blocked-worker/pending-archive status, duplicate commands, clarification/rejection paths, replay, shutdown, and unchanged Chat SSE behavior.
- [x] **P5-09 — Deletion contract:** `DELETE /api/agent/sessions/{sid}` removes the journal, payloads and artifacts after work settles, serializes against admission/reads, and fails closed on unsafe paths or incomplete cleanup. `409 session_in_use` covers active history readers or SSE streams; wait for closure and retry. No secure erase of backups, snapshots or provider copies is promised. Scoped verification is recorded below; final backend review remains pending.
- [x] **P5-10 — Deletion verification:** Confirmation/cancellation, settled and archived deletion, active and settling conflicts, reader/stream conflicts, cleanup and unsafe paths, concurrency, recovery and isolation are covered by the deletion checks; supplied full and focused results are recorded below. Final backend review remains pending.

**Gate:** The complete approval workflow works through mocked HTTP/SSE, including interruptions and duplicate commands.

## Phase 6 — Add mode navigation and independent histories

Depends on stable Agent contracts; build the slice's shell against an injected Agent API while BFF routes develop.

- [x] **P6-01** Add accessible Chat/Agent radio-style controls to the main header; exactly one mode is selected.
- [x] **P6-02** Add separate Agent API/state services and versioned `ls-assistants.agent-ui-state` metadata/draft storage; preserve Chat v1 storage.
- [x] **P6-03** Remember each mode's selected session; load the appropriate history/count without converting sessions between modes.
- [x] **P6-04** Make new/select/archive/draft actions mode-specific and use BFF-generated Agent identities.
- [x] **P6-05** Preserve legacy browser Agent records as read-only; exclude them from Chat status repairs, prompt propagation, and Chat mutation entry points.
- [x] **P6-06** Hide Agent session prompt controls and Chat-only empty-state text; keep Settings prompt CRUD unchanged without assigning an Agent prompt.
- [x] **P6-07** Bind model/thinking controls to the correct mode/session and freeze Agent choices through planning/clarification/review/execution/cancellation.
- [x] **P6-08** Keep coordinators alive across mode switches; switching views must not abort background Chat replies or an active Agent request.
- [ ] **P6-09** Test keyboard/mobile behavior, reload, unavailable BFF, last-session fallback, independent selections/drafts, legacy preservation, and Settings edits from Agent mode.
- [x] **P6-10 — Permanent deletion:** UI provides confirmation and handles `204`; legacy archived BFF sessions remain readable and deletable without unarchive, and legacy browser records remain separate. The UI distinguishes `operation_active` (Stop, wait for settlement and retry) from `session_in_use` (wait for reader/stream closure and retry). Scoped verification is recorded below.

**Gate:** Mode navigation is isolated and persistent; existing Chat workflows and prompt snapshots remain intact.

## Phase 7 — Build plan review, execution progress, and history UI

Bring the slice's review/result UI forward with the minimal API/navigation pieces; complete full Phases 5–6 integration before release.

- [ ] **P7-01** Build clarification answer/reject and plan-feedback flows bound to their current question/plan identities; rejection must release the waiting session.
- [ ] **P7-02** Show steps, intended tools, filesystem scope, and model/thinking for one plan-level approval; show objective/assumptions for fetch-only plans, but suppress them and generated read narratives/full-plan JSON for plans containing reads, whose read review shows file identity only. Submit its displayed revision/digest without per-query prompts, read paging details, or mandatory task-budget controls.
  - [x] Require the complete loaded plan to match authoritative identity/model/effort before approval and remove task-budget controls. The earlier every-description presentation is superseded by read file-identity-only review in the adaptive increment below, whose independent review and full checks passed. Default root/read wiring is tracked under P2-02; the broader review walkthrough remains open.
- [x] **P7-03** Decode Agent events independently of Chat; reconcile committed sequences and reject stale session/run/operation/revision callbacks.
- [ ] **P7-04** Render paged step/tool results, citations, and final output safely; distinguish search snippets, fetched page text with final URL/time, and filesystem evidence. Never claim page retrieval without a successful recorded `web_fetch` result.
- [ ] **P7-05** Add targeted Stop, visible Stopping/pending-archive status, partial results and typed scope/information errors; prevent double-click execution or automatic resume after reload.
- [ ] **P7-06** Add paged timeline/history and archived-session review with plan/step/timestamp/model/prompt/response details for every LLM interaction; shortened previews must link to complete retained data.
  - [x] Explicitly page session/run summaries and retained result windows; directly restore selected archived sessions outside page one. Complete per-interaction audit presentation remains open.
- [x] **P7-07** Preserve review focus and useful scrolling; show interruptions without silently resuming work.
- [ ] **P7-08** Test displayed-versus-approved scope, clarification/revision races, duplicate/gapped events, stopping status, mode switches, safe rendering/links, and accessibility.
- [x] **P7-09** Disclose retained user/source/tool/LLM content and external-query behavior before use; do not describe credential-field exclusion as complete secret-content scrubbing.

**Gate:** The user can review, approve, observe, stop, and later inspect a run without relying on model prose for control decisions.

## Phase 8 — Integration, regression checks, and documentation

Depends on Phases 0–7.

Checked P8-04/P8-05/P8-06/P8-10 have dated evidence for each increment. Step 3's completed full checks and scoped independent reviews are recorded in its verification record; they do not certify the unfinished broader release gates.

The production planning/revision adapter completed full checks at `fcf7308`; synthesis was committed as `024c5e5`, root/read wiring as `d9ae98f`, and the paging correction as `0126f50`. Adaptive reads passed independent re-review/full checks and were user-committed at `f9e4f2b`; the user subsequently confirmed a live full read. Current grep work remains uncommitted and passed final re-review and full regression checks. These checkpoints do not complete the broader release gates below.

- [ ] **P8-01** Run mocked end-to-end scenarios covering all four tools, a reasoning-only/no-search task, a filesystem-only task, and fetch of a directly supplied URL without search; four-tool coverage is a test case, not a requirement for every plan.
- [ ] **P8-02** Verify rejection, stale approval, duplicate commands, delayed Stop, disconnect, and restart never trigger unauthorized or repeated execution.
- [ ] **P8-03** Verify every planning/revision/execution/synthesis/retry interaction retains its plan/step/timestamps/model/actual prompt/response, including failed/partial outputs; test credential exclusion, lossless artifacts, disk failure, and history review.
- [x] **P8-04** Run frontend tests, TypeScript checks, production build, and formatting checks using the commands in plan §10 from `ui/` with the default Node activated.
- [x] **P8-05** Run backend pytest, Ruff lint/format checks, and lock validation using the commands in plan §10 from `bff/` with `uv`.
- [x] **P8-06** Verify session files are Git-ignored, inspect `git status`/diff, and run `git diff --check`; never stage session data or secrets.
- [ ] **P8-07** Update frontend/backend documentation with actual contracts, configuration, provider constraints, full interaction recording, recovery behavior, and verification results; remove obsolete quota/extra-approval descriptions as runtime migration lands.
- [ ] **P8-08** Reconcile implementation deviations with the design plan and record completed-task evidence here.
- [ ] **P8-09 — User walkthrough:** Evaluate a task that needs search and one that does not; verify one approval per plan, useful results, and complete plan/step-correlated LLM history. Passing scripted mocks alone is not proof of usefulness.
- [x] **P8-10** Review code provenance and the final diff against the independent-implementation constraint: no copied/translated/vendored OpenCode implementation source or embedded OpenCode runtime.

**Release gate:** Required tasks/walkthroughs/checks pass; modes are independent, each plan is approved once, new plans need approval, tools stay within configured access, no product quotas remain, search is optional, every LLM prompt/response has its plan/step/time/model recorded, and Chat remains regression-free. Live evidence is limited to the user-reported cases below; broader compatibility remains unverified.

## Optional live verification — Separate authorization required

- [ ] **LIVE-01 — User authorization:** Approve real Azure/search calls and their costs, and choose a small permitted fixture folder.
- [ ] **LIVE-02** Run a controlled smoke test and record provider/deployment compatibility and results without exposing credentials or private data.

Live verification is not required for mocked implementation completion. No real provider calls are authorized by this checklist.

## Verification record — 2026-10-16, first mocked slice

- Baseline: 141 backend tests and 398 frontend tests passed, plus backend lint/format/lock and frontend type/build/format checks.
- Final combined verification: **197 backend tests** (55 Agent regressions, one generated-contract test, and all 141 baseline cases) and **543 frontend tests** (including 20 backend-generated wire-contract cases and all 398 baseline cases) passed. Ruff lint/format, Python lock validation, TypeScript, production build, Prettier, and whitespace checks passed. The two existing nonfatal critical-CSS selector warnings remain.
- Historical frontend build detail (2026-10-16, relocated from `ui/README.md`): the initial bundle was approximately 442 kB; Agent workspace and Markdown loaded lazily. Two CSS critical-inlining selector warnings were reported; the full stylesheet remained available.
- Evidence: `bff/tests/test_agent.py`, `bff/tests/test_agent_contract.py`, `ui/src/app/{agent-api,agent-state,app-agent,agent-contract}.spec.ts`, and the updated Chat/Settings regressions. Backend-created static fixtures exercise actual public SSE serialization, interleaved Stop/archive records, admission sequence changes, backward UTC adjustments, and truncated UTF-8 excerpts through the UI transport/decoder.
- Separate backend/UI authors and independent reviewers iterated on quotas/recovery, admission/shutdown cancellation, filesystem/storage aliases, preference and navigation races, pending archive ownership, error routing, and cross-stack event contracts. Final targeted re-reviews reported no remaining P1/P2 findings in the reviewed corrections. This is scoped review evidence, not a guarantee that no defects exist.
- Broad unchecked tasks may have partial foundations: creation idempotency, recovery, storage limits, shared path policy, planner attempt recording, and review/results UI exist. They remain unchecked where all-tool, real-provider, clarification, artifact-layout, or broader release requirements are not met.
- As of the 2026-10-16 slice: journals contain bounded full snapshots/audit records rather than separate artifact/snapshot files. `read_file` is the only implemented tool at that point; the default planner returns `503 agent_not_configured`, clarification returns `501`, and final output is a completion receipt rather than LLM synthesis. No actual provider calls or automatic execution resume occur. Later increments supersede this historical snapshot; [bff/AGENT_API.md](bff/AGENT_API.md) describes the current runtime.
- Still needed: production Responses planning and tool loop, grep/search and provider selection, clarification, complete history/replay UI, confirmed filesystem/search/retention policies, and the user walkthrough. No native browser visual test, live Azure/search check, Git staging, or commit was performed.

## Decision record — 2026-10-19

- User approved `/tmp/ls-assistants` as the only filesystem-tool scope for this implementation phase. P0-03 records the decision; P2-02 remains open for configuration/enforcement and tests. No directory was inspected or created while recording it.
- Existing secret/private-archive/session-log exclusions remain. Application-owned journals stay in `bff/sessions`; that does not grant filesystem tools access to the journal store.
- OpenCode V2's provider selection was rechecked: Exa, Firecrawl, Parallel, Tavily, and TinyFish are supported, with configured/remembered or prompted selection rather than a single hardwired provider. Our provider is chosen independently of OpenCode.
- User subsequently selected **Tavily** as our first provider. The choice is complete; credential setup and live-use cost/data-handling confirmation remain open under P0-02. Recommended initial integration is direct HTTPX with Tavily Basic and bounded results, not MCP, provider failover, or automatic Advanced search.

### Subsequent user clarification — replaces earlier policy proposals

- One approval starts execution of a plan. Calls, queries, steps, and retries within it need no separate approval; each new/revised executable plan requires approval again.
- No product-imposed step, LLM/tool/search-call, total-run-duration, or retained-history quotas. Web search depends on the task, and plans may use none. Operational provider/model constraints, request failures, and file/result paging must not be relabeled task allowances.
- Every LLM interaction is recorded in its session folder with plan identity, step/stage identity, timestamps, requested/reported model names, actual prompt/input, and observable response/output. Include planning, revisions, synthesis, retries, invalid/refused/partial/failed/cancelled attempts; mark unavailable outputs honestly and never silently truncate the only retained record.
- P0-05 records the confirmed policy. P0-08, P1-05/P1-08, P3-08, and P4-06 remain open for migration: current BFF schemas/admission/storage/transport still enforce prototype caps and do not yet retain all required LLM data. The existing fixed event reservations/full-snapshot-per-event design must be changed coherently, not merely have numeric checks removed. No runtime code, provider calls, or filesystem-root access changed in this documentation update.

### MVP tool addition — web_fetch

- User identified page fetching as essential. The target MVP now has four tools: `web_search`, `web_fetch`, `read_file`, and `grep_in_folder`.
- `web_fetch` retrieves actual public page content, not search snippets; it can fetch a supplied URL without a preceding search. No browser/JavaScript automation or private/internal network access is included.
- P2-09/P2-10 track implementation and security/provenance tests. Existing once-per-plan approval, optional tool use, no cumulative quotas, full LLM audit, `/tmp/ls-assistants` filesystem scope, and no OpenCode source/runtime reuse remain unchanged. The runtime tool is not implemented by this documentation update.

## Verification record — 2026-10-20, approved web-fetch increment

- Completed P2-09/P2-10 through the existing injected-planner path: tool-free planning → exact-version approval → `web_fetch` → complete durable extracted-text evidence → paged UI inspection/reload. Search is not a prerequisite. The default planner is still unavailable; this is not an end-to-end production Agent release.
- Fixed registry recognizes all four names, enables `read_file` and `web_fetch`, rejects search/grep, and freezes availability/network policy in new approvals. Existing unchanged read-only approvals/journals remain compatible without digest rewriting. P2-01 remains open for all-four-tool contracts/implementations.
- HTTPX/HTTPcore fetch validates URL syntax without pre-approval DNS; at execution it validates all DNS answers, pins a numeric connection target, checks the actual peer, preserves verified TLS/SNI/Host, and rechecks every redirect. Each request has an isolated unauthenticated client with ambient proxies/cookies/credentials disabled. No JavaScript/browser, authenticated pages, binary downloads, or private/internal targets.
- Incremental raw identity-encoded reads, bounded parser workers and disk-spooled extraction avoid whole-document buffering. Unsupported compression and pathological markup/depth/title metadata fail explicitly; these operational parser/protocol guards are not document-size or cumulative work quotas. Full supported text is retained without silent truncation.
- Added session-local `artifacts/<server-uuid>.txt`, incremental SHA-256 receipts, fsync-before-reference, no-follow/regular-file checks, corruption/missing-evidence recovery checks, and committed/same-session-only GET paging. Safe uncommitted artifacts remain inaccessible. This advances P1-05/P5-07 without completing broader LLM artifacts, incremental journals, or quota migration.
- UI strictly decodes fetch arguments/provenance/pages, shows requested/final URL and retrieval time, renders fetched text literally, and reads continuation with GET only. Paging errors/loading are result-local; navigation/destroy cancels or ignores stale work. P7-04 remains open for search/grep and broader result presentation.
- Evidence: `bff/app/tools/{registry,network_policy,web_fetch}.py`, `bff/tests/{test_web_fetch,test_agent_fetch,test_agent_artifacts,test_agent_contract}.py`, and `ui/src/app/{agent-fetch,agent-workspace,agent-contract}.spec.ts`. The backend-generated fixture now includes successful fetch and durable continuation as well as all previous scenarios.
- Independent backend/network/UI review found and corrected queued-Stop/recording-failure dispatch, compressed-response memory growth, quadratic/optional-tag extraction, and nested-list/table scope issues. Targeted re-reviews reported no remaining material P1/P2 in scope; this is not a guarantee against all races or live-site incompatibility.
- Final verification: **493 backend tests** and **655 frontend tests** passed; Ruff lint/format, lock validation, app/spec TypeScript checks, production build, Prettier, fixture comparison, and whitespace checks passed. The two existing nonfatal critical-CSS selector warnings remain. `httpcore` is now an explicit dependency at its already-locked version 1.0.9; no package versions changed.
- Remaining priorities: coordinated prototype-cap/incremental-storage migration (P0-08/P1-05/P1-08), complete per-attempt LLM audit before a real planner call (P3-08), production planning/clarification/function-call loop/synthesis, approved filesystem-root wiring and grep, Tavily, and full interaction history. No actual Azure/Tavily/public-web calls, credentials/private/runtime-session reads, browser walkthrough, staging, or commits were performed.

## Verification record — 2026-10-20, incremental storage Step 1

Historical status note (2026-10-23): the uncommitted/second-commit statements below describe this record's original checkpoint. Storage Step 1 was subsequently committed as `2fb37a5`, followed by the Steps 1/2 baseline `1a33e31` and recorded-planning checkpoint `fcf7308`; these statements are not current working-tree status.

- At the user's request, committed the preceding fetch milestone as **`811032a` — `add approved web fetch and retained evidence`**, after clean scope review and 493 backend/655 UI passing tests plus lint/type/build/format/lock checks. No push was requested or performed. The following storage work is separate and remains uncommitted.
- New writes use private `storage_version: 2` event headers and fixed session/run/result deltas in `events.jsonl`. Immutable request, plan-revision, step-result, answer, and existing logical-audit bodies are retained in session-local `payloads/<id>.json` with ID/SHA-256/byte references. Unchanged large bodies are not serialized, hashed, or rewritten on title/control changes.
- Memory retains one hydrated latest-session baseline, its reference projection, and compact record/claim/attempt/operation/integrity indexes—not all historical full snapshots/audit bodies. Exact public historical events and the read-only `records` compatibility view are reconstructed on demand. Early Stop's claim check remains lock-free and I/O-free; paused iterators own descriptors without blocking get/append/close.
- Legacy v1 and mixed v1/v2 journals are streamed and recovered without rewriting existing bytes, identities, approval digests, command digests, or sequence numbers. No migration event or renewed approval is introduced. Unfinished/unknown operations and pending archive settle once without tool replay. The existing public schema-version-1 SSE/API fixture is unchanged and was not regenerated.
- Added exclusive/no-follow/single-link JSON payload writes, payload/directory fsync-before-reference, complete committed-reference integrity coverage (including superseded plans/audit-only data), pinned-root reads, journal record fingerprints, final prefix verification, and a short latched-failure/publication barrier. Failures cannot publish uncommitted success; physically durable lost acknowledgements are resolved by recovery. Safe orphan files remain inaccessible and retained.
- Existing quotas, reservations, deadlines, and public full-session projections remain. JSON payload bytes now participate in the existing physical storage guards; TXT fetch evidence keeps separate accounting. UTF-8 private JSON avoids introducing ASCII-escape inflation; public/command canonical hashing is unchanged. No full LLM instrumentation or real planner was added.
- Evidence: `bff/app/{session_journal,sessions,agent}.py`, `bff/tests/{test_session_journal,test_session_migration}.py`, and the minimally adjusted physical-format assertion in `test_agent_artifacts.py`. Independent test authors added literal-legacy/mixed restart, exact 153-event pagination, mutation isolation, corruption, commit ordering, shutdown/Stop, and near-boundary Unicode regressions. Independent reviewers' material findings were corrected and re-reviewed; no remaining P1/P2 was reported in the reviewed scope.
- Final verification: **608 backend tests** and **655 frontend tests** passed; Ruff lint/format (37 Python files), lock validation, app/spec TypeScript checks, production build, Prettier, unchanged public fixture comparison, Git-ignore and whitespace checks passed. The two existing nonfatal critical-CSS selector warnings remain. No dependencies or frontend source/fixtures changed. No actual provider/public-web calls, credential/private/runtime-session reads, real-session migration, push, or second commit were performed.
- Known costs: append-time full journal-prefix verification, O(committed-reference-count) live metadata checks, prefix replay for historical reads, and one latest full public baseline per session. Compaction, orphan garbage collection, paged public projections, quota removal (Step 2), and complete LLM recording (Step 3) remain open. P1-05/P0-08/P1-08/P3-08 are not marked complete by this increment.

## Verification record — 2026-10-20, quota-free Step 2 and public projection v2

Historical status note (2026-10-23): the uncommitted/no-Step-2-commit statements below describe this record's original checkpoint. The user subsequently committed Steps 1 and 2 at `1a33e31`, followed by recorded-planning checkpoint `fcf7308`. The original timestamps, counts, and verification statements are preserved as historical evidence.

- At the user's request, committed storage Step 1 as **`2fb37a5` — `migrate agent sessions to incremental journals`**, after 608 backend/655 frontend tests and lint/type/build/format/lock checks passed. Step 2 is separate, uncommitted work; nothing was pushed.
- Removed artificial plan-step/tool-call/attempt/revision/run/session/event/journal/payload allowances, prototype global admission/active-operation caps, fixed event/byte reservations, and overall planning/execution/transport expiry. New plans omit `limits`; legacy limit fields remain unchanged signed historical material but no longer govern work. One nonterminal run/session, exact-version approval, model/policy validation, and idempotency remain enforced.
- Replaced lifetime expiry with individual planner-call (120 s), file-call (30 s), and ASGI-send (30 s) defaults. Fetch keeps its own per-request timeout. Waiting for a frame has no lifetime timer; Stop/disconnect/shutdown retain ownership until actual workers settle. Actual recording failures still latch storage unavailable and prohibit uncommitted success or subsequent dispatch. Byte usage remains informational, not an allowance.
- Normal public reads/SSE now use explicit **projection/schema version 2**, separate from private storage version 2 and legacy durable/public-v1 records. Session headers and small historical event/control indexes select only the requested bodies; they do not reconstruct diagnostic full-history snapshots and then slice them. Mutations return bounded headers. Session, run-summary, result, and event pages have operational page sizes, totals, and validated cursor/sequence boundaries.
- The UI requests 25 session summaries, 10 run summaries, and 20 result cells per window by default. It keeps one current body plus one opened historical body, a bounded result frontier and 64 duplicate signatures; further reads require explicit paging. Saved/archived selections are recovered by direct GET even outside page one. Complete matching plan content is required and displayed before approval; off-window completed steps are not presented as pending.
- Actual restart recovery preserves its original null command correlation while projecting a primary changed run/error/failed cell where unambiguous. Required `invalidates_runs` flags session-wide or multi-run changes, including archive-only recovery without a primary run. The UI refreshes only its bounded loaded views and cannot clear invalidation on skipped, failed, cancelled, or superseded reads; closing optional history reevaluates the remaining required views.
- Removed the absolute file-size and 10,000-line-offset ceilings. Reads validate supported UTF-8 through EOF in 8 KiB chunks, buffering only the requested excerpt. Per-page/line rendering bounds and honest truncation remain. Scope exclusions and descriptor checks are unchanged. Only the exact known v3 filesystem predecessor with matching roots/workspaces/storage identity is grandfathered under v4; old read-only approvals never authorize fetch.
- Evidence: `bff/tests/{test_agent_no_quotas,test_session_no_quotas,test_agent_views,test_agent_file_pages,test_agent_contract}.py`, existing storage/Agent/Chat regressions, and `ui/src/app/{agent-contract,agent-contract-v1,agent-review,agent-causality,agent-api,agent-state,agent-workspace}.spec.ts`. The generated v2 fixture includes actual startup recovery; the frozen v1 fixture remains read-only compatibility evidence. Boundary tests exceed former step/run/revision/session/event/payload ceilings; diagnostic usage above 64 MB is simulated explicitly, not reported as a large real-data run.
- Independent runtime, storage/projection, filesystem/policy, and frontend reviews found and corrected recovery projection omissions, progress/terminal validation, stale summary/detail and overlapping-refresh races, loading cleanup, non-latest active-run handling, and archive-only/closed-history recovery. Final targeted re-reviews reported no remaining material P1/P2 in scope; this does not establish live deployment compatibility or cover every interleaving.
- Final verification: **786 backend tests** and **725 frontend tests** passed; Ruff lint/format (42 Python files), offline lock validation, app/spec TypeScript checks, production build, Prettier, generated v2 contract comparison, frozen-v1 blob equality, Git-ignore, and whitespace checks passed. The two existing nonfatal critical-CSS selector warnings remain. No dependencies, real runtime sessions, or credentials were changed; no real Azure/Tavily/public-web calls, browser walkthrough, push, or Step 2 commit were performed.
- Remaining: full LLM-attempt identities/input/output recording (P3-08), production planning/clarification/function loop/synthesis, Tavily/grep and approved filesystem-root wiring, complete interaction history, and user/live walkthroughs. Private latest baselines/indexes still grow with retained history; metadata checks, commit-prefix hashing and diagnostic prefix replay retain their documented scaling costs. No compaction/GC, constant-memory storage, or end-to-end Agent release is claimed.

## Verification record — 2026-10-23, Step 3 recorded LLM boundary

Subsequent commit checkpoint: Step 3 and production planning/revision were committed together as **`fcf7308` — `add recorded agent responses planning`**. Original uncommitted/baseline statements below are historical; the later MVP synthesis record supersedes default completion-receipt claims.

Historical scoped checkpoint: the adapter/default-planner/retry-proof statements below describe Step 3 before the subsequent production planning/revision milestone. They are preserved as dated evidence, not current runtime defaults; the next record supersedes those statements.

**Status: recording foundation implemented and mock-verified; Step 3 remains uncommitted.** Baseline is the user-committed Steps 1/2 HEAD `1a33e31` (earlier incremental storage commit `2fb37a5`). Production-provider integration and the broader Agent release remain incomplete.

- Independent runtime, storage, and public/UI reviews found and corrected transport self-cancellation/timeout classification, frozen request selection, Stop-versus-authorization races, per-observation metadata loss, prewrite schema validation, nested configuration exclusion, contradictory failure/success records, and native operation/shutdown cancellation ownership. Final targeted re-reviews reported no remaining material P1/P2 findings in scope; this is not a guarantee against every interleaving or real-provider incompatibility.
- Core evidence: `bff/tests/test_agent_llm.py` covers immutable exact request bytes, structural field exclusion with unredacted permitted content, frozen model/explicit effort, candidate/revision/stage binding, independent observations and their metadata, separate provider outcome/proposal validation, explicit retry lineage/backoff, one mocked send per attempt, invalid/partial/error/empty output, Stop/timeout/native cancellation, retained late observations, recording failure, service revision/approval ordering, and shutdown ownership. No SDK/provider adapter is called by this boundary.
- Storage evidence: `bff/tests/test_llm_journal.py` and `test_session_migration.py` cover typed lifecycle opt-in, append/replay validation, no coordinator-state changes from audit records, separate immutable payloads, detached bounded readers selecting committed references, integrity/failure publication ordering, legacy/mixed compatibility, and restart settlement exactly once. Structural and lifecycle checks precede payload writes; rejected credential configuration leaves no new sensitive orphan payload. A latched explicit failure cannot be relabeled completed/valid by later observations or outcomes. Recovery retains the output count and latest known model/status/usage through committed output locators; it neither infers metadata from opaque bodies nor invents response/validation records or replays work.
- Public/UI evidence: `bff/tests/test_agent_contract.py` supplies recorded-planning and actual temporary-store unmatched-LLM-intent recovery cases. `ui/src/app/{agent-llm,agent-contract,agent-contract-v1}.spec.ts` covers v2 decode/reduction, neutral controls through validation, locked approval until review, unchanged result/step frontiers, private-field/body rejection, and GET-only recovery. The generated v2 fixture comparison passes; the frozen v1 fixture remains unchanged read-only compatibility evidence.
- Actual scope: `RecordedPlanner` composes canonical request construction, a one-send transport, decoding, and coordinator validation; the legacy injected `Planner.plan` path stays `logical_only`. The default production planner is still `None` and returns `503 agent_not_configured`. Provider outcome and proposal validation commit separately. Stop/revocation is normal cancellation; true recording failure poisons/revokes and retains cleanup ownership. No automatic retry policy was added; explicit attempts require durable failed/invalid predecessors, while cancellation/timeout revoke the runner. Actual SDK `max_retries=0` remains unproved for a future adapter.
- Private retrieval is limited by record count: `llm_attempts(sid, rid, limit=25, before=None)` and `llm_records(sid, attempt_id, after=0, limit=50)`, with `1..100` page sizes. They are internal store methods, not HTTP endpoints; raw canonical and opaque bodies are private. The full audit-history UI is pending. Full actual content, including opaque continuation, is retained under `store=False`; structural credential exclusion is not substring redaction, guaranteed content scrubbing, or hidden-reasoning capture.
- Known costs remain: the runner keeps one active call's observations; the JSON codec serializes each complete record in memory; per-session hydrated latest baselines, growing indexes, linear committed-reference checks, full-prefix append verification, and diagnostic/recovery replay remain. Separate stream payloads do not establish constant-memory behavior, compaction, or garbage collection.
- Shared execution/synthesis identities and audit primitives are usable placeholders; execution still dispatches deterministic approved tools and produces a completion receipt. Production Responses planning, actual SDK retry proof, clarification, function-loop/continuation replay/synthesis, Tavily, grep, approved-root wiring, full audit UI, and broad P1/P4/P8 gates remain open. Step 3 adds no product quotas, tools, dependencies, or root wiring.
- Final combined verification: **1,445 backend tests** and **749 frontend tests across 22 files** passed. Ruff lint/format (47 Python files), offline/frozen lock validation, app/spec TypeScript checks, production build, Prettier, generated v2 contract comparison, frozen-v1 baseline equality, Git-ignore and whitespace checks passed. The two existing nonfatal critical-CSS selector warnings remain.
- No dependencies changed. No actual Azure/Tavily/public-web calls, credential/private/runtime-session reads or migration, browser walkthrough, staging, commit, or push were performed for Step 3. Steps 1/2 history remains untouched at `1a33e31`.

## Verification record — 2026-10-23, production planning/revision adapter

Subsequent commit checkpoint: this milestone and Step 3 were committed as **`fcf7308` — `add recorded agent responses planning`**. Preserve the original evidence below as historical. Its uncommitted/baseline and default completion-receipt statements are superseded by this checkpoint and the MVP synthesis record that follows.

**Status: default production planning/revision wired and mock-verified; independent review and full regression checks passed. Changes remain unstaged and uncommitted at baseline `1a33e31`.** This follows the historical Step 3 checkpoint above and does not complete the broader Agent release.

- `bff/app/agent_responses.py` composes pure `agent-responses-planning-v1` request construction, `ResponsesTransport`, strict response decoding, and coordinator proposal validation. Exact canonical bytes reach a dedicated direct HTTPX transport, with frozen model/effort, `store=False`, `stream=False`, and configured maximum output tokens. The manually reviewed closed schema requires objective, assumptions, and at least one `read_file`/`web_fetch` step. Revision includes feedback but no old-plan history in the current interface.
- Retry/isolation evidence: `bff/tests/test_agent_responses.py` covers one send on provider/transport failures, actual lower `AsyncHTTPTransport(retries=0, trust_env=False)` configuration, fresh requests with `auth=None`, no client-default headers/auth/cookies or environment transport configuration, redirects disabled, and shared bearer injection. No Agent SDK is used; this is not SDK retry evidence. Chat SDK `max_retries=0` remains unchanged. There is no automatic retry.
- Body/ownership evidence covers identity-only encoding requests, rejection of other encodings with raw bytes preserved, owned HTTP stream reads, reversible partial failed UTF-8/base64 observations, complete response observation before proposal decoding, strict unsafe/deep-JSON fallback to raw evidence, and owned response close through repeated cancellation. Full observations precede outcome/validation and plan publication.
- `bff/tests/test_agent_responses_api.py` exercises default `main.py` composition through mocked HTTP: planning and feedback revision call the provider, exact wire/private retention and fresh revision identities, approval before tools, stale/duplicate commands, provider failures, targeted Stop with partial evidence, custom service injection, construction-failure cleanup, and shutdown through repeated native cancellation. The shared bearer provider is the same one supplied to Chat. The retained exit-stack cleanup task closes Agent → Agent HTTP → Chat SDK → credential after owners settle.
- Startup, `/health`, and `/api/models` make zero provider/token calls and do not open/read session storage. Default planning is no longer `None`/`503`; `503 agent_not_configured` remains for explicitly injected services with no planner. File roots still default to none.
- Independent review found and corrected partial-body loss, ambient response-cookie reuse, unsafe JSON poisoning recording, incomplete/multi-member content-decoding loss, and native cancellation abandoning HTTP-client shutdown. Final read-only re-review passed with **76 adapter tests + 13 integration tests = 89 tests**, reporting no remaining material P1/P2 findings in the reviewed scope. A separate documentation consistency review passed. These results do not establish live deployment compatibility or cover every possible interleaving.
- Final full regression verification: **1,534 backend tests** and **749 frontend tests across 22 files** passed. Ruff lint/format (50 Python files), offline/frozen lock validation, app/spec TypeScript checks, production build, full frontend Prettier and the five milestone documents, generated v2 contract comparison, frozen-v1 baseline equality, Git-ignore and whitespace checks passed. A final focused backend run after import sorting passed **159 tests**. The initial full run exposed one outdated instruction-string assertion, corrected to distinguish provider HTTP from forbidden pre-approval source/tool work. The two existing nonfatal critical-CSS selector warnings remain.
- No dependencies changed. No actual Azure/Tavily/public-web calls, credential/private/runtime-session reads or migration, browser walkthrough, staging, commit, or push were performed. Steps 1/2 history remains untouched at `1a33e31`. Starting the app remains lazy; a user-issued default Agent run/revision now contacts the configured provider, unlike the historical disabled-planner default.
- Open scope: no-tool plans, clarification, autonomous model/tool loop, continuation replay, synthesis, Tavily, grep, approved-root wiring, full audit UI, and broad release gates. Execution still runs deterministic approved tools and returns a completion receipt. Provider/deployment compatibility has not been live-validated.

## Verification record — 2026-10-23, MVP tool-free final synthesis

Subsequent commit checkpoint: MVP synthesis was committed as **`024c5e5` — `add agent final answer synthesis`**. The uncommitted statements and pending-root scope below describe the original checkpoint; the following root-wiring record supersedes them.

**Status: MVP synthesis implemented; mocked end-to-end verification, scoped independent review, and full regression checks passed. New work remains unstaged and uncommitted on `fcf7308`.** This completes the synthesis subitem, not the full MVP or broad Agent release gates. Priority is the useful MVP path; revision edge cases remain follow-up work.

- `bff/app/agent_synthesis.py` supplies `RecordedSynthesizer` and `agent-responses-synthesis-v1`. Default `main.py` composes planner and synthesizer with the same controlled dedicated HTTPX client, bearer provider, no lower transport retries, and retained cleanup ownership.
- `AgentService` executes exact approved tool calls sequentially, then reloads the committed run, approved plan and all ordered results. It requires matching plan/revision and a complete completed result sequence. Frozen synthesis input includes the full original request, approved-plan snapshot and full recorded result bodies with provenance/truncation metadata; it does not silently expand result excerpts into unseen artifact pages.
- One tool-free synthesis request uses the approved model/effort, `store=False`, `stream=False` and configured output tokens. Its `phase:synthesis` identity binds the existing execution operation and approved plan/revision. Full observable output, provider outcome and valid answer validation commit before the atomic `run.completed` answer. No additional tools, approval, statuses, API shapes or full function loop are introduced.
- Failure/refusal/incomplete/empty/invalid output, Stop/cancellation, recording failures and publication races fail closed without a fabricated answer; committed results remain inspectable. Explicitly injected `AgentService(synthesizer=None)` preserves the deterministic receipt for fixture compatibility, not the production default.
- Evidence: `bff/tests/test_agent_synthesis.py`, `test_agent_synthesis_api.py`, and updated `test_agent_responses_api.py` cover request/identity/audit binding, full original input and ordered evidence, validation/publication ordering, failures, Stop/races, and default composition. A useful supplied-URL-only plan → approval → fetch → synthesis → retained answer path is mock-covered; production compatibility is **not live-verified**.
- Independent scoped review **PASS**, no remaining material P1/P2 findings reported in scope; **317 scoped tests passed**. This is not proof of model factual accuracy, every possible interleaving, or live provider compatibility.
- Full regression verification: **1,585 backend tests** and **749 frontend tests across 22 files** passed. Ruff lint/format (53 Python files), offline/frozen lock validation, app/spec TypeScript checks, production build, Prettier, generated v2 contract comparison, frozen-v1 baseline equality, Git-ignore and whitespace checks passed. The two existing nonfatal critical-CSS selector warnings remain.
- The first frontend regression run exposed an existing order-dependent Markdown fallback test failure (748 passed/1 failed). A separate investigation reproduced module-level highlighter reuse with the runner's default shared-module setting. `ui/angular.json` now explicitly enables per-file `isolate:true`; security assertions and application rendering code are unchanged. The full suite then passed with isolation configured. No dependencies changed.
- The user-requested commit of previous work is `fcf7308`; this subsequent MVP increment remains uncommitted. No actual Azure/Tavily/public-web calls, credential/private/runtime-session reads or migration, browser walkthrough, or push were performed.
- Open scope: model-driven step results/function loop and continuation replay, search/Tavily, grep, approved filesystem-root wiring, no-tool plans, revision prior context, clarification and full audit UI. Broad P4-08 remains partial; no full MVP completion is claimed.

## Verification record — 2026-10-23, MVP approved filesystem root/read wiring

Subsequent commit checkpoint: this root/read milestone was committed as **`d9ae98f` — `wire approved agent filesystem workspace`**. The uncommitted statements below describe the original verification checkpoint, not the current implementation's commit status.

**Status: scoped root/read wiring implemented and mock-verified; independent review and full regression checks passed. Changes remain unstaged and uncommitted on synthesis checkpoint `024c5e5`.** P2-02's read subitem is complete; its shared-grep parent remains partial.

- Default `main.py` passes `files=agent_workspace.build_file_policy()`: fixed ID `workspace`, logical `/tmp/ls-assistants`, Darwin physical `/private/tmp/ls-assistants`, and logical physical path elsewhere. Pure mapping performs no `resolve`, probe, mkdir, discovery or configuration override. Bare `FilePolicy()` still has no roots; custom `agent_service_factory` remains injectable and unchanged.
- Strict descriptor no-follow checks remain unchanged for every physical ancestor, root and descendant, with no fallback or repository/home/root widening. Existing case-folded environment/secret/private/archive/dependency/session exclusions and actual-storage inode exclusion remain enforced; these are not secret-content detection or hardlink isolation.
- Missing workspace leaves startup and plan preflight usable; approved read fails with generic `file_unavailable` and no synthesis. Approval binds path mapping/policy, not workspace root inode or file contents. Changed scope rejects old approval and needs a fresh plan and approval, without rewriting journals.
- User setup is explicit: create/populate `/tmp/ls-assistants` themselves with nonsecret UTF-8 files, then request “Read note.txt in workspace and summarize” using a relative path. No root selection is introduced. Chat and UI/API contracts are unchanged.
- Independent read-only root/composition review **PASS**, with no material P1/P2 findings in scope. Its **47 focused tests** and an additional pure-policy probe verify that current and legacy empty-scope approvals cannot authorize the newly configured root. Root coverage includes **20 unit cases + 14 API cases** in `bff/tests/test_agent_workspace.py` and `bff/tests/test_agent_workspace_api.py`, plus the shared composition regressions. Actual host root/alias availability and all possible races remain unverified.
- Final main regression verification: **1,619 backend tests** and **749 frontend tests across 22 files** passed. Ruff lint/format (56 Python files), offline/frozen lock validation, app/spec TypeScript checks, production build, Prettier, generated v2 contract comparison, frozen-v1 baseline equality, Git-ignore and whitespace checks passed. The two existing nonfatal critical-CSS selector warnings remain. No dependencies changed.
- The previous synthesis work was committed at the user's request as `024c5e5`; this following root-wiring increment remains uncommitted. No actual approved-workspace creation or content inspection, Azure/Tavily/public-web calls, credential/private/runtime-session reads or migration, browser walkthrough, or push were performed. All read fixtures and journals used synthetic temporary paths.
- Remaining scope: grep/shared search traversal, Tavily/search, no-tool plans, model-driven step results/full function loop and continuation replay, revision prior context, clarification, full audit UI and broader release gates.

## Verification record — 2026-10-26, planner paging contract correction

Subsequent commit checkpoint: the paging correction was committed as `0126f50`. The uncommitted statement below is historical to that checkpoint. Its exact-page planning-v2 contract is superseded for fresh production adaptive plans by the following increment; historical plans/digests remain unchanged.

- User-reported remote walkthrough on `347ddc6` reached `invalid_plan`. The shared proposal used correct `workspace` / `note.txt` targeting but mixed web paging into `read_file`: `offset:0, limit:12000`, violating one-based offsets and the 200-line excerpt bound. This establishes the argument rejection, not the status of later file reading or synthesis on that machine.
- Planning instructions/schema are now version 2. Provider-facing numeric bounds and tool descriptions explicitly distinguish file lines (`offset>=1`, `limit:1..200`, normal first page `1,200`) from web characters (`offset>=0`, `limit:1..16000`, normal first page `0,12000`). Workspace-relative path guidance is explicit. Local wire-shape checks enforce the same ranges before domain/policy validation. Invalid output is retained unchanged and rejected, never repaired, retried, or executed automatically.
- Added 21 regression cases covering the reported arguments, corrected arguments reaching review, schema/domain agreement, range boundaries, uncapped offsets, instructions/version recording, and tool-specific paging. Independent read-only review passed with no material P1/P2 findings; 111 focused offline tests passed.
- Full backend verification: **1,640 tests passed**. Ruff lint/format (56 Python files), offline/frozen lock validation, documentation formatting, generated contract comparison, unchanged dependency/contract fixtures, and whitespace checks passed. No frontend code changed; frontend suites were not rerun for this backend-only correction.
- Changes remain uncommitted on `347ddc6`. No actual provider calls or real session/workspace reads were performed by the assistant; tests used synthetic fixtures. A live retry of ordinary plan generation on the user's machine remains pending.

## Verification record — 2026-10-26, file-scoped adaptive read

Subsequent checkpoint: the user committed adaptive reads at **`f9e4f2b`** and confirmed a
live full read. The uncommitted/live-retry-pending statements below describe the original
checkpoint, not current status. This user-reported evidence does not establish live grep
compatibility or a full release.

**Status: file-scoped adaptive read implemented; full regression checks and independent re-reviews passed. Changes remain unstaged and uncommitted on `0126f50`.** This record does not certify the full Agent release or replace earlier passing checkpoint results.

- Default `main.py` now supplies `RecordedReadAssessor` through the controlled HTTPX boundary. New plans bind `agent-tools-v2` / `read_semantics:file-scoped-v1`; historical exact-page plans cannot gain adaptive execution through legacy policy matching and need a fresh production plan/approval. No-assessor injected fixtures retain exact reads.
- `agent_read_chunks.py` pins the descriptor, reads sequentially from byte zero in lossless UTF-8 chunks of at most 16,000 raw bytes, preserves CRLF/long lines, and checks mutation after assessment and at close. Each chunk has a fresh file timeout, without a total quota or loop deadline; observed version checks are not snapshots and an unseen early-stop suffix is not validated.
- `agent_read_assessor.py` uses strict `agent-read-assessment-v1` decisions (`continue`/`enough` plus updated cumulative findings), a stable per-step execution stage and distinct chunk interaction/attempt identities. Full private `tool.chunk` text/ranges/version commits before assessment intent/send. Actual assessment I/O remains retained; neutral public v2 chunk events expose no body or progress authority. EOF wins over continue without another read. Stop/cancellation/recording failures retain cleanup and fail closed.
- Results contain cumulative lossy findings and optional legacy-compatible `read` coverage; offset/returned_lines are null and truncation is inverse EOF. `agent-responses-synthesis-v2` receives findings plus coverage, not all private raw chunks. The backend prepends a partial-coverage warning for any early stop. No factual-accuracy, snapshot or constant-memory guarantee is claimed.
- UI review shows read file identity only, suppressing read titles/descriptions, paging/chunk/whole-file notes and full-plan JSON; any plan containing a read also suppresses objective/assumptions. Original request, actual wire plan/digest and fetch details remain preserved. Planning-v3 instructions avoid read paging narratives. This adds no general autonomous loop, new tools, wider scope or extra approval.
- Supplied focused verification evidence: **39 reader unit tests**, **56 assessor unit tests**, and **57 adaptive API tests (including 33 schema cases)** passed; the older focused suite also passed **99 tests**. Relevant files: `bff/tests/test_agent_read_chunks.py`, `test_agent_read_assessor.py`, `test_agent_adaptive_read.py`, and existing Responses/workspace regressions. These are scoped counts, not a full backend total.
- Initial independent review identified P2 UI narrative leakage and backend metadata-parity issues; both were fixed. Final runtime re-review passed with **1,101 scoped backend tests**; contract/UI re-review passed with **166 backend tests and 72 UI tests**, reporting no remaining material P1/P2 findings in reviewed scope. A documentation consistency review corrected the remaining unconditional objective/assumption display requirements. This does not establish every possible interleaving, model factual accuracy, or live compatibility.
- Final full verification: **1,792 backend tests** and **784 frontend tests across 23 files** passed. Ruff lint/format (61 Python files), offline/frozen lock validation, app/spec TypeScript checks, production build, full frontend/documentation Prettier, generated v2 contract comparison, unchanged frozen-v1/current contract fixtures, Git-ignore and whitespace checks passed. No dependencies changed; the two existing nonfatal critical-CSS selector warnings remain.
- No environment, runtime/session/archive data or real workspace content was read; no live provider calls, migration, browser walkthrough, staging, commit or push were performed. All new read/assessment tests used synthetic temporary fixtures and mocked providers. New adaptive work remains uncommitted, and the user's larger-file live retry remains pending.

## Verification record — 2026-10-27, literal folder grep (uncommitted)

**Status at this checkpoint: scoped P2-04 and shared-root P2-02 implemented and mock-verified;
final independent re-reviews and full regression checks passed.** Baseline is user-committed
adaptive read `f9e4f2b`, with user-confirmed live full-read evidence above. Grep work
remains uncommitted; at that checkpoint no live grep or full-release verification was claimed. The subsequent user feedback below supersedes the live-grep status only.

- Implementation: `bff/app/agent_grep.py`, strict schemas/registry, Responses planning-v4,
  `AgentService.grep_result`, synthesis-v3 coverage warnings and session artifact bindings;
  UI `agent-tool.models.ts`, production decoder/workspace and literal JSONL inspector.
  Enabled tools are read/fetch/grep; search/Tavily stays disabled. Registry versions are
  `agent-tools-v3` (adaptive) and `agent-tools-v3-exact` (generic). Old versioned approvals
  require fresh review; legacy read-only fallback cannot authorize grep.
- Focused supplied evidence: **74 scanner tests** (`test_agent_grep.py`), **104 artifact
  plus fetch tests**, and **26 grep API integration cases plus 5 synthesis-warning cases
  = 31 cases** passed. Counts include parameterized cases and are not additive full-suite
  totals. Relevant coverage is in `test_grep_artifacts.py`, existing artifact/fetch tests,
  `test_agent_grep_api.py`, and adaptive/Responses/workspace regressions.
- Scope verified includes shared fixed workspace/no-follow/exclusions and protected storage
  identity, case-sensitive literal/glob selection, complete full-line JSONL scan with
  bounded spools/8 KiB blocks, UTF-8/CRLF boundaries, no cumulative scan quotas, per-unit
  timeout/Stop ownership, skipped-file staging discard, whole-operation traversal failures,
  character artifact paging, and exact run/step/argument ownership. No atomic folder
  snapshot or hardlink isolation for the other read tool is claimed.
- Initial independent reviews found **P1 hardlink exposure** and **P2 spool timeout**,
  artifact-reuse and partial-warning issues. Corrections reject multiply-linked files as
  unreadable/incomplete, cover spool operations with unit timeouts, bind artifacts to exact
  run/step/grep arguments without changing frozen proof/public shapes, and warn for
  incomplete scans or omitted prefix/suffix evidence. Final scanner re-review passed with
  **74 tests**; artifact/API re-review passed with **488 focused tests**; UI review passed
  with **826 tests across 24 files**. No remaining material P1/P2 findings were reported
  in these reviewed scopes. A separate documentation consistency review passed.
- Final full backend run: **1,957 tests passed**. Ruff lint/format (65 Python files),
  offline/frozen lock validation and generated v2 contract comparison passed. The current
  fixture now includes an actual synthetic `grep_execution` stream, metadata and retained
  artifact continuation GET decoded by production UI parsers. Frozen v1 is unchanged.
- Final full UI run: **828 tests passed across 24 files**. App/spec TypeScript checks,
  production build, frontend/documentation Prettier, Git-ignore and whitespace checks
  passed. The two existing nonfatal critical-CSS selector warnings remain. No dependencies
  changed. A final focused backend run passed **161 tests** after source-only string wrapping.
  Grep UI coverage includes exact
  approval arguments, metadata validation, literal `pre` JSONL, GET-only coalesced single
  evidence-window paging and read file-identity-only review preservation.
- All new scans and journals used synthetic temporary fixtures. No environment,
  runtime/session/archive data or real workspace was inspected or changed, and no live
  provider/grep calls were made. No general tool loop, dependent follow-up reads, no-tool
  tasks, Tavily, full audit UI or broader parent/release gate is completed by this slice.

## Subsequent user feedback — live deployment search

- The user reports a successful live deployment search using the Agent's folder grep. This is user-reported, scoped evidence; it does not establish Tavily/web-search availability, broader deployment compatibility, or full-release verification. No session, environment or live workspace was inspected to record it.
- Confirmed permanent Agent deletion is implemented in backend and UI as specified in P5-09/P5-10/P6-10. Its scoped evidence follows; previous grep test and review results above do not verify deletion.

## Verification record — permanent Agent deletion

- Full backend pytest: **1,976 tests passed**; focused reader and journal verification passed **185 tests**. Ruff lint and format, and offline lock validation passed.
- Supplied full UI result: **837 tests passed across 24 files**; TypeScript checks, production build and formatting passed.
- Independent backend and UI reviews passed after fixing history-reader, stream ownership, navigation, draft cleanup, and pagination races. This is scoped review evidence, not a full release guarantee.

## Next MVP priorities

1. Complete the grep → plan → approval → retained matches → synthesis → reload walkthrough. User-reported live deployment search and adaptive full-read evidence are recorded above. Dependent follow-up reads chosen from matches remain separate work.
2. Complete the user walkthrough for search and a task that does not need search; live provider verification remains separately authorized under LIVE-01/LIVE-02.
3. Support no-tool/reasoning-only tasks without unnecessary file or web access.

Targeted revision refinements and a larger autonomous execution loop are not the next MVP slice.

## Verification record — scoped Tavily search

- Supplied full regression results before the final message-only provenance-note edit: **2,035 backend tests** and **867 UI tests** passed. Full lint, formatting, type, build and other checks also passed.
- After that edit, supplied focused verification passed **95 backend tests** and **32 UI tests**. The full suites were not rerun after the message-only edit; do not interpret the earlier full-suite counts as later runs.
- Independent security and UI reviews passed following fixes. This evidence covers the scoped search increment, not the broader release gates or live provider compatibility.
- No live Tavily verification was performed. LIVE-01/LIVE-02 remain open; no live calls were made for this documentation update.

## Verification record — scoped SearXNG search

- Supplied final full regression results: **2,081 backend tests passed** and **894 UI tests passed across 25 files**. Ruff lint and format, lock validation, TypeScript checks and production build passed. The build retained the two existing nonfatal CSS warnings.
- The full UI Prettier check **failed** on the unchanged committed `ui/src/app/app-streaming.spec.ts`; this is not a passing full UI formatting check. Independent reviews passed after fixes.
- Search scope is complete under mocked verification. No live calls were made; live compatibility remains unverified and LIVE-01/LIVE-02 remain open. The work is uncommitted.
- Maintainability risk: search HTTP handling depends on HTTPX's private `_transport_for_url` method; HTTPX upgrades may require adaptation and re-verification.
