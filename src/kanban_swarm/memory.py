from __future__ import annotations

from typing import Any

import chromadb
from chromadb.config import Settings as ChromaSettings

from kanban_swarm.models import KanbanCard


class ChromaMemory:
    """Memória vetorial local — contexto de cards, decisões e código."""

    COLLECTION = "dev_swarm_memory"

    def __init__(self, persist_dir: str) -> None:
        self._client = chromadb.PersistentClient(
            path=persist_dir,
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        self._collection = self._client.get_or_create_collection(
            name=self.COLLECTION,
            metadata={"hnsw:space": "cosine"},
        )

    def remember_card(self, card: KanbanCard, note: str = "") -> None:
        text = (
            f"Card {card.id}: {card.title}\n"
            f"Coluna: {card.column} | Assignee: {card.assignee}\n"
            f"{card.description}\n{note}"
        )
        self._collection.upsert(
            ids=[f"card:{card.id}"],
            documents=[text],
            metadatas=[{"type": "card", "card_id": card.id, "column": card.column}],
        )

    def remember_decision(self, card_id: str, agent: str, decision: str) -> None:
        doc_id = f"decision:{card_id}:{self._collection.count()}"
        self._collection.add(
            ids=[doc_id],
            documents=[f"[{agent}] {decision}"],
            metadatas=[{"type": "decision", "card_id": card_id, "agent": agent}],
        )

    def remember_code(self, path: str, content: str, card_id: str) -> None:
        preview = content[:4000]
        self._collection.upsert(
            ids=[f"code:{path}"],
            documents=[f"Arquivo {path}:\n{preview}"],
            metadatas=[{"type": "code", "path": path, "card_id": card_id}],
        )

    def recall(self, query: str, n: int = 5, card_id: str | None = None) -> list[str]:
        where: dict[str, Any] | None = {"card_id": card_id} if card_id else None
        result = self._collection.query(
            query_texts=[query],
            n_results=n,
            where=where,
        )
        docs = result.get("documents") or [[]]
        return [d for d in docs[0] if d]
