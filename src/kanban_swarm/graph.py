from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Annotated, Any, Literal, TypedDict

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from pydantic import BaseModel

from kanban_swarm.agents import apply_artifacts, profile_for_role, role_for_assignee
from kanban_swarm.config import Settings
from kanban_swarm.kanban import KanbanRepository
from kanban_swarm.llm import make_llm
from kanban_swarm.memory import ChromaMemory
from kanban_swarm.models import (
    AgentRole,
    CardAnalysis,
    CardExecutionResult,
    CodeArtifact,
    ImplementationPlan,
    KanbanCard,
    QAResult,
    ReviewResult,
)
from kanban_swarm.ruflo import RufloBridge

logger = logging.getLogger(__name__)


class GraphState(TypedDict):
    messages: Annotated[list, add_messages]
    board_path: str
    workspace_dir: str
    current_card: dict[str, Any] | None
    analysis: dict[str, Any] | None
    plan: dict[str, Any] | None
    artifacts: list[dict[str, Any]]
    review: dict[str, Any] | None
    qa: dict[str, Any] | None
    active_agent: str | None
    context_snippets: list[str]
    result: dict[str, Any] | None
    error: str | None
    retry_count: int


def _card_from_state(state: GraphState) -> KanbanCard | None:
    raw = state.get("current_card")
    return KanbanCard.model_validate(raw) if raw else None


def _structured(llm, schema: type[BaseModel], system: str, user: str) -> BaseModel:
    """Structured output com fallback JSON para DeepSeek."""
    prompt = (
        f"{system}\n\n"
        f"Responda APENAS com JSON válido compatível com o schema {schema.__name__}.\n"
        f"Schema fields: {list(schema.model_fields.keys())}"
    )
    for method in ("json_mode", "function_calling"):
        try:
            structured = llm.with_structured_output(schema, method=method)
            result = structured.invoke(
                [SystemMessage(content=prompt), HumanMessage(content=user)],
            )
            if result is not None:
                return result if isinstance(result, schema) else schema.model_validate(result)
        except Exception as exc:
            logger.warning("structured_output %s falhou: %s", method, exc)

    raw = llm.invoke([SystemMessage(content=prompt), HumanMessage(content=user)])
    text = raw.content if isinstance(raw.content, str) else str(raw.content)
    start, end = text.find("{"), text.rfind("}")
    if start >= 0 and end > start:
        payload = json.loads(text[start : end + 1])
        return schema.model_validate(payload)
    raise ValueError(f"LLM não retornou JSON válido para {schema.__name__}")


def build_swarm_graph(settings: Settings):
    repo = KanbanRepository(Path(settings.kanban_file))
    memory = ChromaMemory(str(settings.chroma_dir))
    ruflo = RufloBridge(settings.ruflo_mcp_url, settings.ruflo_enabled)
    workspace = settings.workspace_dir
    workspace.mkdir(parents=True, exist_ok=True)
    llm = make_llm(settings)

    def pull_card(state: GraphState) -> dict:
        card = repo.next_actionable()
        if card is None:
            return {"error": "Nenhum card em todo/backlog", "current_card": None}
        repo.move_card(card.id, "doing")
        card.column = "doing"
        memory.remember_card(card)
        ruflo.store_working(f"card:{card.id}:active", card.model_dump_json())
        return {
            "current_card": card.model_dump(),
            "active_agent": AgentRole.SCRUM_MASTER.value,
            "messages": [AIMessage(content=f"Card selecionado: {card.id} — {card.title}")],
            "error": None,
            "retry_count": 0,
        }

    def gather_context(state: GraphState) -> dict:
        card = _card_from_state(state)
        if not card:
            return {}
        snippets = memory.recall(f"{card.title} {card.description}", n=5, card_id=card.id)
        ruflo_ctx = ruflo.recall(f"card:{card.id}:active") or ""
        if ruflo_ctx:
            snippets.append(ruflo_ctx)
        return {"context_snippets": snippets}

    def analyze(state: GraphState) -> dict:
        card = _card_from_state(state)
        if not card:
            return {}
        profile = profile_for_role(AgentRole.TECH_LEAD)
        ctx = "\n---\n".join(state.get("context_snippets") or [])
        user = (
            f"Card: {card.id}\nTítulo: {card.title}\n"
            f"Descrição:\n{card.description}\n"
            f"Labels: {', '.join(card.labels)}\n"
            f"Assignee sugerido no card: {card.assignee}\n\n"
            f"Contexto recuperado:\n{ctx}"
        )
        analysis: CardAnalysis = _structured(llm, CardAnalysis, profile.instructions, user)
        if card.assignee:
            analysis.suggested_assignee = role_for_assignee(card.assignee)
        memory.remember_decision(card.id, profile.name, analysis.technical_approach)
        ruflo.remember_card_context(card.id, profile.name, analysis.model_dump_json())
        return {
            "analysis": analysis.model_dump(),
            "active_agent": AgentRole.TECH_LEAD.value,
            "messages": [AIMessage(content=f"Análise concluída por {profile.name}")],
        }

    def plan(state: GraphState) -> dict:
        card = _card_from_state(state)
        analysis = state.get("analysis")
        if not card or not analysis:
            return {}
        profile = profile_for_role(AgentRole.ARCHITECT)
        user = (
            f"Card: {card.model_dump_json()}\n"
            f"Análise:\n{json.dumps(analysis, ensure_ascii=False)}"
        )
        plan_obj: ImplementationPlan = _structured(
            llm, ImplementationPlan, profile.instructions, user
        )
        ruflo.remember_card_context(card.id, profile.name, plan_obj.model_dump_json())
        return {
            "plan": plan_obj.model_dump(),
            "active_agent": AgentRole.ARCHITECT.value,
            "messages": [AIMessage(content="Plano de implementação definido")],
        }

    def implement(state: GraphState) -> dict:
        card = _card_from_state(state)
        analysis = state.get("analysis")
        plan_data = state.get("plan")
        if not card or not analysis:
            return {}
        role = AgentRole(analysis["suggested_assignee"])
        profile = profile_for_role(role)
        class ArtifactBatch(BaseModel):
            artifacts: list[CodeArtifact]

        user = (
            f"Workspace: {workspace}\n"
            f"Card:\n{card.model_dump_json()}\n"
            f"Plano:\n{json.dumps(plan_data, ensure_ascii=False)}\n\n"
            "Gere artefatos de código (path, content, action). "
            "Prefira Python/FastAPI quando aplicável. Código completo, sem placeholders."
        )

        batch: ArtifactBatch = _structured(llm, ArtifactBatch, profile.instructions, user)
        for art in batch.artifacts:
            memory.remember_code(art.path, art.content, card.id)
        ruflo.remember_card_context(card.id, profile.name, f"{len(batch.artifacts)} arquivos")
        return {
            "artifacts": [a.model_dump() for a in batch.artifacts],
            "active_agent": role.value,
            "messages": [AIMessage(content=f"Implementação por {profile.name}")],
        }

    def apply_code(state: GraphState) -> dict:
        artifacts = [CodeArtifact.model_validate(a) for a in state.get("artifacts") or []]
        written = apply_artifacts(workspace, artifacts)
        return {"messages": [AIMessage(content=f"Arquivos escritos: {', '.join(written)}")]}

    def review(state: GraphState) -> dict:
        card = _card_from_state(state)
        artifacts = state.get("artifacts") or []
        if not card:
            return {}
        profile = profile_for_role(AgentRole.TECH_LEAD)
        files_preview = json.dumps(artifacts, ensure_ascii=False)[:6000]
        user = f"Card {card.id}. Artefatos:\n{files_preview}"
        review_obj: ReviewResult = _structured(llm, ReviewResult, profile.instructions, user)
        return {
            "review": review_obj.model_dump(),
            "messages": [AIMessage(content=f"Review: {'aprovado' if review_obj.approved else 'pendências'}")],
        }

    def qa(state: GraphState) -> dict:
        card = _card_from_state(state)
        artifacts = state.get("artifacts") or []
        if not card:
            return {}
        profile = profile_for_role(AgentRole.QA_ENGINEER)
        user = (
            f"Card {card.id}. Critérios: {card.acceptance_criteria or ['código funcional']}\n"
            f"Artefatos:\n{json.dumps(artifacts, ensure_ascii=False)[:6000]}"
        )
        qa_obj: QAResult = _structured(llm, QAResult, profile.instructions, user)
        return {
            "qa": qa_obj.model_dump(),
            "active_agent": AgentRole.QA_ENGINEER.value,
            "messages": [AIMessage(content=f"QA: {'passou' if qa_obj.passed else 'falhou'}")],
        }

    def finalize(state: GraphState) -> dict:
        card = _card_from_state(state)
        if not card:
            return {}
        review = state.get("review") or {}
        qa = state.get("qa") or {}
        approved = review.get("approved", False)
        passed = qa.get("passed", False)
        artifacts = [CodeArtifact.model_validate(a) for a in state.get("artifacts") or []]

        if approved and passed:
            repo.move_card(card.id, "done")
            status: Literal["done", "blocked", "failed"] = "done"
            summary = f"Card {card.id} concluído com sucesso."
        elif not approved and state.get("retry_count", 0) < 1:
            repo.move_card(card.id, "doing")
            return {
                "retry_count": state.get("retry_count", 0) + 1,
                "messages": [AIMessage(content="Review reprovou — reimplementando")],
            }
        else:
            repo.move_card(card.id, "review")
            status = "blocked" if not approved else "failed"
            summary = f"Card {card.id} movido para review ({status})."

        result = CardExecutionResult(
            card_id=card.id,
            status=status,
            summary=summary,
            artifacts=artifacts,
            review=ReviewResult.model_validate(review) if review else None,
            qa=QAResult.model_validate(qa) if qa else None,
        )
        memory.remember_decision(card.id, "swarm", summary)
        ruflo.remember_completion(card.id, summary)
        return {
            "result": result.model_dump(mode="json"),
            "messages": [AIMessage(content=summary)],
        }

    def route_after_finalize(state: GraphState) -> str:
        if state.get("result"):
            return END
        if state.get("retry_count", 0) > 0 and not state.get("result"):
            return "implement"
        return END

    def route_entry(state: GraphState) -> str:
        if state.get("error"):
            return END
        return "gather_context"

    graph = StateGraph(GraphState)
    graph.add_node("pull_card", pull_card)
    graph.add_node("gather_context", gather_context)
    graph.add_node("analyze", analyze)
    graph.add_node("plan", plan)
    graph.add_node("implement", implement)
    graph.add_node("apply_code", apply_code)
    graph.add_node("review", review)
    graph.add_node("qa", qa)
    graph.add_node("finalize", finalize)

    graph.add_edge(START, "pull_card")
    graph.add_conditional_edges("pull_card", route_entry, {"gather_context": "gather_context", END: END})
    graph.add_edge("gather_context", "analyze")
    graph.add_edge("analyze", "plan")
    graph.add_edge("plan", "implement")
    graph.add_edge("implement", "apply_code")
    graph.add_edge("apply_code", "review")
    graph.add_edge("review", "qa")
    graph.add_edge("qa", "finalize")
    graph.add_conditional_edges("finalize", route_after_finalize, {"implement": "implement", END: END})

    return graph.compile()
