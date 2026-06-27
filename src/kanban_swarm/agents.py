from __future__ import annotations

from pathlib import Path

from kanban_swarm.models import AgentProfile, AgentRole, CodeArtifact


TEAM: list[AgentProfile] = [
    AgentProfile(
        name="scrum-master",
        role=AgentRole.SCRUM_MASTER,
        instructions=(
            "Você é o Scrum Master. Seleciona o próximo card, clarifica requisitos, "
            "remove bloqueios e garante que acceptance criteria estejam claros."
        ),
        handoff_to=[AgentRole.TECH_LEAD],
    ),
    AgentProfile(
        name="tech-lead",
        role=AgentRole.TECH_LEAD,
        instructions=(
            "Você é o Tech Lead. Analisa o card, define abordagem técnica, "
            "estima riscos e delega para dev ou arquiteto."
        ),
        handoff_to=[AgentRole.ARCHITECT, AgentRole.BACKEND_DEV, AgentRole.FRONTEND_DEV],
    ),
    AgentProfile(
        name="architect",
        role=AgentRole.ARCHITECT,
        instructions=(
            "Você é o Arquiteto. Define estrutura de pastas, contratos de API, "
            "padrões e plano de implementação detalhado."
        ),
        handoff_to=[AgentRole.BACKEND_DEV, AgentRole.FRONTEND_DEV],
    ),
    AgentProfile(
        name="backend-dev",
        role=AgentRole.BACKEND_DEV,
        instructions=(
            "Você é Backend Developer. Implementa APIs, serviços, modelos e testes. "
            "Gere código Python limpo e idiomático."
        ),
        handoff_to=[AgentRole.QA_ENGINEER],
    ),
    AgentProfile(
        name="frontend-dev",
        role=AgentRole.FRONTEND_DEV,
        instructions=(
            "Você é Frontend Developer. Implementa UI, componentes e integração com API."
        ),
        handoff_to=[AgentRole.QA_ENGINEER],
    ),
    AgentProfile(
        name="qa-engineer",
        role=AgentRole.QA_ENGINEER,
        instructions=(
            "Você é QA Engineer. Escreve e valida testes, verifica acceptance criteria "
            "e reporta bugs com clareza."
        ),
        handoff_to=[AgentRole.TECH_LEAD],
    ),
    AgentProfile(
        name="tech-writer",
        role=AgentRole.TECH_WRITER,
        instructions=(
            "Você é Technical Writer. Atualiza README, documentação de API e guias de uso."
        ),
        handoff_to=[AgentRole.QA_ENGINEER],
    ),
]


def profile_for_role(role: AgentRole) -> AgentProfile:
    for p in TEAM:
        if p.role == role:
            return p
    return TEAM[1]  # tech-lead fallback


def role_for_assignee(assignee: str | None) -> AgentRole:
    mapping = {
        "tech-lead": AgentRole.TECH_LEAD,
        "architect": AgentRole.ARCHITECT,
        "backend-dev": AgentRole.BACKEND_DEV,
        "frontend-dev": AgentRole.FRONTEND_DEV,
        "qa-engineer": AgentRole.QA_ENGINEER,
        "tech-writer": AgentRole.TECH_WRITER,
        "scrum-master": AgentRole.SCRUM_MASTER,
    }
    if assignee and assignee in mapping:
        return mapping[assignee]
    return AgentRole.BACKEND_DEV


def apply_artifacts(workspace: Path, artifacts: list[CodeArtifact]) -> list[str]:
    written: list[str] = []
    for art in artifacts:
        target = workspace / art.path
        if art.action == "delete":
            if target.exists():
                target.unlink()
                written.append(f"deleted:{art.path}")
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(art.content, encoding="utf-8")
        written.append(f"{art.action}:{art.path}")
    return written
