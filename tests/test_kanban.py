from pathlib import Path

import pytest

from kanban_swarm.kanban import KanbanRepository
from kanban_swarm.models import KanbanBoard, KanbanCard, KanbanColumn, Priority


@pytest.fixture
def board_file(tmp_path: Path) -> Path:
    path = tmp_path / "kanban.yaml"
    board = KanbanBoard(
        columns=[
            KanbanColumn(id="todo", title="A fazer"),
            KanbanColumn(id="doing", title="Em progresso"),
            KanbanColumn(id="done", title="Concluído"),
        ],
        cards=[
            KanbanCard(id="T-1", title="Low", column="todo", priority=Priority.LOW),
            KanbanCard(id="T-2", title="High", column="todo", priority=Priority.HIGH),
            KanbanCard(id="T-3", title="Backlog", column="backlog", priority=Priority.MEDIUM),
        ],
    )
    path.write_text(
        "columns:\n  - id: todo\n    title: A fazer\n"
        "  - id: doing\n    title: Em progresso\n"
        "  - id: done\n    title: Concluído\n"
        "  - id: backlog\n    title: Backlog\n"
        "cards:\n"
        "  - id: T-1\n    title: Low\n    column: todo\n    priority: low\n"
        "  - id: T-2\n    title: High\n    column: todo\n    priority: high\n"
        "  - id: T-3\n    title: Backlog\n    column: backlog\n    priority: medium\n",
        encoding="utf-8",
    )
    return path


def test_next_actionable_picks_highest_priority(board_file: Path) -> None:
    repo = KanbanRepository(board_file)
    card = repo.next_actionable()
    assert card is not None
    assert card.id == "T-2"


def test_move_card(board_file: Path) -> None:
    repo = KanbanRepository(board_file)
    moved = repo.move_card("T-2", "doing")
    assert moved.column == "doing"
    board = repo.load()
    assert board.get_card("T-2") is not None
    assert board.get_card("T-2").column == "doing"
