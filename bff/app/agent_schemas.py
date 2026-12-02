"""Agent commands and durable models, including legacy approval material."""

from datetime import datetime, timedelta
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

Text = Annotated[str, Field(min_length=1)]
Key = Annotated[str, Field(min_length=1, max_length=128, pattern=r"^[A-Za-z0-9_-]+$")]
Effort = Literal["low", "medium", "high", "xhigh"]
Status = Literal[
    "planning",
    "awaiting_clarification",
    "awaiting_approval",
    "approved",
    "executing",
    "cancelling",
    "completed",
    "rejected",
    "failed",
    "cancelled",
    "interrupted",
]
TERMINAL = {"completed", "rejected", "failed", "cancelled", "interrupted"}


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, hide_input_in_errors=True)


class Command(Strict):
    request_id: Key


class CreateSession(Command):
    model: Annotated[str, Field(min_length=1, max_length=128)]
    reasoning_effort: Effort


class PatchSession(Command):
    model: Annotated[str, Field(min_length=1, max_length=128)] | None = None
    reasoning_effort: Effort | None = None
    title: Annotated[str, Field(min_length=1, max_length=200)] | None = None


class StartRun(Command):
    content: Text


class PlanIdentity(Command):
    plan_id: Key
    revision: Annotated[int, Field(ge=1)]
    digest: Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]


class RejectPlan(PlanIdentity):
    kind: Literal["plan"]


class RejectClarification(Command):
    kind: Literal["clarification"]
    clarification_id: Key


class Feedback(PlanIdentity):
    kind: Literal["feedback"]
    content: Text


class ClarificationReply(RejectClarification):
    content: Text


Reject = Annotated[RejectPlan | RejectClarification, Field(discriminator="kind")]
Revise = Annotated[Feedback | ClarificationReply, Field(discriminator="kind")]


class Cancel(Command):
    operation_id: Key


class ReadArguments(Strict):
    workspace_id: Key
    path: Annotated[str, Field(min_length=1, max_length=500)]
    offset: Annotated[int, Field(ge=1)] = 1
    limit: Annotated[int, Field(ge=1, le=200)] = 200


class FetchArguments(Strict):
    url: str
    offset: Annotated[int, Field(ge=0)] = 0
    limit: Annotated[int, Field(ge=1, le=16000)] = 12000


class SearchArguments(Strict):
    query: Text
    max_results: Annotated[int, Field(ge=1, le=20)]

    @field_validator("query")
    @classmethod
    def nonblank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Query must not be blank")
        return value


class GrepArguments(Strict):
    workspace_id: Key
    path: Annotated[str, Field(min_length=1, max_length=500)] = "."
    pattern: Text
    file_glob: str | None = None
    offset: Annotated[int, Field(ge=0)] = 0
    limit: Annotated[int, Field(ge=1, le=16000)] = 12000


class LegacyPlanLimits(Strict):
    """Historical signed material only; these values no longer govern execution."""

    max_steps: Annotated[int, Field(ge=1)] = 3
    max_tool_calls: Annotated[int, Field(ge=1)] = 3
    timeout_seconds: Annotated[int, Field(ge=1)] = 30


PlanLimits = LegacyPlanLimits


class ProposedStep(Strict):
    title: Annotated[str, Field(min_length=1, max_length=200)]
    description: Text
    tool: Literal["read_file", "web_fetch", "web_search", "grep_in_folder"]
    arguments: ReadArguments | FetchArguments | SearchArguments | GrepArguments

    @model_validator(mode="after")
    def matching_arguments(self) -> Self:
        expected = {
            "read_file": ReadArguments,
            "web_fetch": FetchArguments,
            "web_search": SearchArguments,
            "grep_in_folder": GrepArguments,
        }[self.tool]
        if not isinstance(self.arguments, expected):
            raise ValueError("Tool and arguments do not match")
        return self


class Proposal(Strict):
    objective: Text
    assumptions: list[Text]
    limits: LegacyPlanLimits | None = Field(default=None, exclude_if=lambda value: value is None)
    steps: Annotated[list[ProposedStep], Field(min_length=1)]


class PlanStep(ProposedStep):
    id: Key


class AgentPlan(Strict):
    id: Key
    revision: Annotated[int, Field(ge=1)]
    digest: Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]
    objective: Text
    assumptions: list[Text]
    model: str
    reasoning_effort: Effort
    limits: LegacyPlanLimits | None = Field(default=None, exclude_if=lambda value: value is None)
    steps: Annotated[list[PlanStep], Field(min_length=1)]
    access_policy: dict[str, str]


class AgentError(Strict):
    code: str
    message: str


ArtifactId = Annotated[str, Field(pattern=r"^[a-f0-9]{32}$")]
Nonnegative = Annotated[int, Field(ge=0)]


class ArtifactPage(Strict):
    artifact_id: ArtifactId
    content: str
    offset: Nonnegative
    returned_chars: Nonnegative
    total_chars: Nonnegative
    next_offset: Nonnegative | None


class FetchMetadata(Strict):
    artifact_id: ArtifactId
    requested_url: str
    final_url: str
    title: str | None
    status_code: int
    content_type: str
    fetched_at: str
    redirects: list[str]
    total_chars: Nonnegative
    offset: Nonnegative
    returned_chars: Nonnegative
    next_offset: Nonnegative | None

    @model_validator(mode="after")
    def utc_timestamp(self) -> Self:
        try:
            stamp = datetime.fromisoformat(self.fetched_at)
        except ValueError:
            raise ValueError("Expected a UTC timestamp") from None
        if stamp.utcoffset() != timedelta(0):
            raise ValueError("Expected a UTC timestamp")
        return self


class GrepMetadata(Strict):
    artifact_id: ArtifactId
    workspace_id: Key
    path: Text
    pattern: Text
    file_glob: str | None
    offset: Nonnegative
    returned_chars: Nonnegative
    total_chars: Nonnegative
    next_offset: Nonnegative | None
    total_matches: Nonnegative
    files_searched: Nonnegative
    skipped_binary: Nonnegative
    skipped_unreadable: Nonnegative
    complete: bool

    @model_validator(mode="after")
    def consistent(self) -> Self:
        end = self.offset + self.returned_chars
        if (
            end > self.total_chars
            or self.returned_chars > 16000
            or self.next_offset != (end if end < self.total_chars else None)
            or self.complete != (self.skipped_binary == 0 and self.skipped_unreadable == 0)
        ):
            raise ValueError("Inconsistent grep metadata")
        return self


class ReadCoverage(Strict):
    chunks: Annotated[int, Field(ge=1)]
    bytes_read: Nonnegative
    total_bytes: Nonnegative
    eof: bool
    stop_reason: Literal["eof", "enough"]
    file_version: Text

    @model_validator(mode="after")
    def consistent(self) -> Self:
        if (
            self.bytes_read > self.total_bytes
            or self.eof != (self.bytes_read == self.total_bytes)
            or self.eof != (self.stop_reason == "eof")
        ):
            raise ValueError("Inconsistent file coverage")
        return self


class SearchHit(Strict):
    title: str
    url: str
    snippet: str
    published_date: str | None


class SearchMetadata(SearchArguments):
    results: list[SearchHit]
    truncated: bool = Field(default=False, exclude_if=lambda value: not value)
    incomplete: bool = Field(default=False, exclude_if=lambda value: not value)

    @model_validator(mode="after")
    def bounded(self) -> Self:
        if len(self.results) > self.max_results:
            raise ValueError("Too many search results")
        return self


class StepResult(Strict):
    step_id: Key
    status: Literal["running", "completed", "failed"]
    content: str
    time: str
    error: AgentError | None = None
    path: str | None = None
    offset: int | None = None
    returned_lines: int | None = None
    truncated: bool = False
    fetch: FetchMetadata | None = None
    read: ReadCoverage | None = Field(default=None, exclude_if=lambda value: value is None)
    grep: GrepMetadata | None = Field(default=None, exclude_if=lambda value: value is None)
    search: SearchMetadata | None = Field(default=None, exclude_if=lambda value: value is None)

    @model_validator(mode="after")
    def adaptive_metadata(self) -> Self:
        if self.search is not None and (
            self.status != "completed"
            or self.content != ""
            or self.error is not None
            or self.fetch is not None
            or self.read is not None
            or self.grep is not None
            or self.path is not None
            or self.offset is not None
            or self.returned_lines is not None
            or self.truncated
        ):
            raise ValueError("Inconsistent search result")
        if self.grep is not None and (
            self.fetch is not None
            or self.read is not None
            or self.path is not None
            or self.offset is not None
            or self.returned_lines is not None
            or self.grep.returned_chars != len(self.content)
            or self.truncated != (self.grep.next_offset is not None or not self.grep.complete)
        ):
            raise ValueError("Inconsistent grep result")
        if self.read is not None and (
            not self.path
            or self.path.startswith("/")
            or ".." in self.path.split("/")
            or self.fetch is not None
            or self.offset is not None
            or self.returned_lines is not None
            or self.truncated != (not self.read.eof)
        ):
            raise ValueError("Inconsistent adaptive read result")
        return self


class AgentRun(Strict):
    id: Key
    request: Text
    created_at: str
    updated_at: str
    status: Status
    operation_id: Key | None = None
    plan: AgentPlan | None = None
    results: list[StepResult] = Field(default_factory=list)
    answer: str | None = None
    error: AgentError | None = None
    clarification: None = None


class AgentSession(Strict):
    id: str
    title: str
    model: str
    reasoning_effort: Effort
    created_at: str
    updated_at: str
    archived: bool = False
    archive_pending: bool = False
    sequence: int = 0
    runs: list[AgentRun] = Field(default_factory=list)


class AgentEvent(Strict):
    schema_version: Literal[1] = 1
    sequence: int
    time: str
    session_id: str
    request_id: str
    run_id: str | None
    operation_id: str | None
    type: Literal[
        "session.created",
        "session.updated",
        "session.archive_pending",
        "session.archived",
        "run.planning",
        "planner.attempt",
        "planner.result",
        "llm.intent",
        "llm.dispatched",
        "llm.output",
        "llm.outcome",
        "llm.validation",
        "run.awaiting_approval",
        "run.approved",
        "run.executing",
        "tool.intent",
        "tool.chunk",
        "tool.result",
        "run.completed",
        "run.rejected",
        "run.cancelling",
        "run.cancelled",
        "run.interrupted",
        "run.failed",
    ]
    session: AgentSession


class Claim(Strict):
    request_id: str
    digest: str


class JournalRecord(Strict):
    event: AgentEvent
    claim: Claim | None = None
    audit: dict = Field(default_factory=dict)
