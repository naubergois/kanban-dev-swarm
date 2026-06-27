from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Annotated, Any, Literal

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages
from pydantic import BaseModel, Field


class Priority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class KanbanColumn(BaseModel):
    id: str
    title: str


class KanbanCard(BaseModel):
    id: str
    title: str
    column: str
    assignee: str | None = None
    priority: Priority = Priority.MEDIUM
    labels: list[str] = Field(default_factory=list)
    description: str = ""
    acceptance_criteria: list[str] = Field(default_factory=list)
    story_points: int | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class KanbanBoard(BaseModel):
    columns: list[KanbanColumn]
    cards: list[KanbanCard]

    def column_ids(self) -> list[str]:
        return [c.id for c in self.columns]

    def cards_in(self, column: str) -> list[KanbanCard]:
        return [c for c in self.cards if c.column == column]

    def get_card(self, card_id: str) -> KanbanCard | None:
        for card in self.cards:
            if card.id == card_id:
                return card
        return None


class AgentRole(str, Enum):
    SCRUM_MASTER = "scrum-master"
    TECH_LEAD = "tech-lead"
    ARCHITECT = "architect"
    BACKEND_DEV = "backend-dev"
    FRONTEND_DEV = "frontend-dev"
    QA_ENGINEER = "qa-engineer"
    TECH_WRITER = "tech-writer"


class AgentProfile(BaseModel):
    name: str
    role: AgentRole
    instructions: str
    handoff_to: list[AgentRole] = Field(default_factory=list)


class CardAnalysis(BaseModel):
    card_id: str
    summary: str
    technical_approach: str
    risks: list[str] = Field(default_factory=list)
    suggested_assignee: AgentRole
    files_to_touch: list[str] = Field(default_factory=list)


class ImplementationPlan(BaseModel):
    card_id: str
    steps: list[str]
    files: list[dict[str, str]] = Field(default_factory=list)
    test_strategy: str = ""


class CodeArtifact(BaseModel):
    path: str
    content: str
    action: Literal["create", "update", "delete"] = "create"


class ReviewResult(BaseModel):
    approved: bool
    feedback: str
    issues: list[str] = Field(default_factory=list)


class QAResult(BaseModel):
    passed: bool
    test_output: str
    coverage_notes: str = ""


class CardExecutionResult(BaseModel):
    card_id: str
    status: Literal["done", "blocked", "failed"]
    summary: str
    artifacts: list[CodeArtifact] = Field(default_factory=list)
    review: ReviewResult | None = None
    qa: QAResult | None = None
    finished_at: datetime = Field(default_factory=datetime.utcnow)


class SwarmState(BaseModel):
    """Estado compartilhado do grafo LangGraph."""

    model_config = {"arbitrary_types_allowed": True}

    messages: Annotated[list[BaseMessage], add_messages] = Field(default_factory=list)
    board_path: str = ""
    workspace_dir: str = ""
    current_card: KanbanCard | None = None
    analysis: CardAnalysis | None = None
    plan: ImplementationPlan | None = None
    artifacts: list[CodeArtifact] = Field(default_factory=list)
    review: ReviewResult | None = None
    qa: QAResult | None = None
    active_agent: AgentRole | None = None
    context_snippets: list[str] = Field(default_factory=list)
    result: CardExecutionResult | None = None
    error: str | None = None
