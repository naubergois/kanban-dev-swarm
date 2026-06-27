from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from rich.console import Console
from rich.table import Table

from kanban_swarm.config import get_settings
from kanban_swarm.graph import build_swarm_graph
from kanban_swarm.kanban import KanbanRepository

console = Console()


def cmd_board(args: argparse.Namespace) -> int:
    settings = get_settings()
    path = Path(args.kanban or settings.kanban_file)
    repo = KanbanRepository(path)
    board = repo.load()

    table = Table(title=f"Kanban — {path}")
    for col in board.columns:
        cards = board.cards_in(col.id)
        table.add_column(f"{col.title} ({len(cards)})", style="cyan")
    max_rows = max((len(board.cards_in(c.id)) for c in board.columns), default=0)
    for row in range(max_rows):
        cells = []
        for col in board.columns:
            cards = board.cards_in(col.id)
            if row < len(cards):
                c = cards[row]
                cells.append(f"{c.id}\n{c.title[:40]}")
            else:
                cells.append("")
        table.add_row(*cells)
    console.print(table)
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    settings = get_settings()
    if not settings.deepseek_api_key:
        console.print("[red]Defina DEEPSEEK_API_KEY no .env[/red]")
        return 1

    settings.kanban_file = Path(args.kanban or settings.kanban_file)
    settings.workspace_dir = Path(args.workspace or settings.workspace_dir)
    settings.workspace_dir.mkdir(parents=True, exist_ok=True)

    console.print(f"[bold]Swarm[/bold] → kanban={settings.kanban_file} workspace={settings.workspace_dir}")
    graph = build_swarm_graph(settings)
    initial = {
        "messages": [],
        "board_path": str(settings.kanban_file),
        "workspace_dir": str(settings.workspace_dir),
        "current_card": None,
        "analysis": None,
        "plan": None,
        "artifacts": [],
        "review": None,
        "qa": None,
        "active_agent": None,
        "context_snippets": [],
        "result": None,
        "error": None,
        "retry_count": 0,
    }

    limit = args.limit or 1
    for i in range(limit):
        console.print(f"\n[bold cyan]── Sprint card {i + 1}/{limit} ──[/bold cyan]")
        final = graph.invoke(initial)
        if final.get("error"):
            console.print(f"[yellow]{final['error']}[/yellow]")
            break
        if final.get("result"):
            r = final["result"]
            console.print(f"[green]✓ {r['card_id']}[/green] — {r['summary']}")
            if r.get("artifacts"):
                for art in r["artifacts"]:
                    console.print(f"  • {art['action']}: {art['path']}")
        initial["retry_count"] = 0

    return 0


def cmd_cards(args: argparse.Namespace) -> int:
    settings = get_settings()
    path = Path(args.kanban or settings.kanban_file)
    repo = KanbanRepository(path)
    cards = repo.list_cards(args.column)
    for c in cards:
        console.print(f"[bold]{c.id}[/bold] [{c.column}] {c.title} — {c.assignee or 'sem assignee'}")
    return 0


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

    parser = argparse.ArgumentParser(description="Kanban Dev Swarm — time multi-agente")
    parser.add_argument("--kanban", help="Caminho do kanban.yaml")
    parser.add_argument("--workspace", help="Diretório de saída do código gerado")
    sub = parser.add_subparsers(dest="command", required=True)

    p_board = sub.add_parser("board", help="Visualizar o board")
    p_board.set_defaults(func=cmd_board)

    p_cards = sub.add_parser("cards", help="Listar cards")
    p_cards.add_argument("--column", "-c", help="Filtrar coluna (todo, doing, ...)")
    p_cards.set_defaults(func=cmd_cards)

    p_run = sub.add_parser("run", help="Executar swarm no próximo card")
    p_run.add_argument("--limit", "-n", type=int, default=1, help="Quantos cards processar")
    p_run.set_defaults(func=cmd_run)

    args = parser.parse_args()
    sys.exit(args.func(args))


if __name__ == "__main__":
    main()
