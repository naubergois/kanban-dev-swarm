from __future__ import annotations

from pathlib import Path

import yaml

from kanban_swarm.models import KanbanBoard, KanbanCard, KanbanColumn


class KanbanRepository:
    """Leitura e escrita do board Scrum em YAML."""

    def __init__(self, path: Path) -> None:
        self.path = path

    def load(self) -> KanbanBoard:
        if not self.path.exists():
            raise FileNotFoundError(f"Kanban não encontrado: {self.path}")
        raw = yaml.safe_load(self.path.read_text(encoding="utf-8")) or {}
        return KanbanBoard.model_validate(raw)

    def save(self, board: KanbanBoard) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = board.model_dump(mode="json")
        self.path.write_text(
            yaml.dump(payload, allow_unicode=True, sort_keys=False, default_flow_style=False),
            encoding="utf-8",
        )

    def move_card(self, card_id: str, to_column: str) -> KanbanCard:
        board = self.load()
        card = board.get_card(card_id)
        if card is None:
            raise KeyError(f"Card não encontrado: {card_id}")
        if to_column not in board.column_ids():
            raise ValueError(f"Coluna inválida: {to_column}")
        card.column = to_column
        self.save(board)
        return card

    def next_actionable(self, columns: tuple[str, ...] = ("todo", "backlog")) -> KanbanCard | None:
        board = self.load()
        priority_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
        candidates: list[KanbanCard] = []
        for col in columns:
            candidates.extend(board.cards_in(col))
        if not candidates:
            return None
        return min(candidates, key=lambda c: priority_order.get(c.priority.value, 9))

    def list_cards(self, column: str | None = None) -> list[KanbanCard]:
        board = self.load()
        if column:
            return board.cards_in(column)
        return list(board.cards)
