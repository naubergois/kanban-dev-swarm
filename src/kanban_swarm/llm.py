from __future__ import annotations

from langchain_deepseek import ChatDeepSeek

from kanban_swarm.config import Settings


def make_llm(settings: Settings, temperature: float = 0.2) -> ChatDeepSeek:
    return ChatDeepSeek(
        model=settings.llm_model,
        api_key=settings.deepseek_api_key or "not-set",
        temperature=temperature,
    )
