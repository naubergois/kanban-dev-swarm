# Kanban Dev Swarm

Time de desenvolvimento em **swarm** que processa demandas de software a partir de cards de um **Kanban Scrum**.

## Stack

| Componente | Uso |
|------------|-----|
| **LangChain** | LLM DeepSeek, structured output, mensagens |
| **LangGraph** | Grafo multi-agente com handoffs |
| **Pydantic** | Modelos de card, estado, artefatos |
| **ChromaDB** | Memória vetorial (contexto, decisões, código) |
| **Ruflo** | Memória hierárquica AgentDB (opcional via MCP) |

## Time de agentes

```
Scrum Master → Tech Lead → Arquiteto → Dev (backend/frontend) → QA → Done
```

Cada card passa pelas colunas do kanban: `todo` → `doing` → `done` (ou `review` se bloqueado).

## Setup

```bash
cd ~/Projects/kanban-dev-swarm
python3 -m venv .venv
source .venv/bin/activate
pip install -e .

cp .env.example .env
# Edite DEEPSEEK_API_KEY (obtenha em https://platform.deepseek.com)
```

## Uso

```bash
# Ver o board
kanban-swarm board

# Listar cards em todo
kanban-swarm cards --column todo

# Executar swarm no próximo card (todo/backlog por prioridade)
kanban-swarm run

# Processar até 3 cards
kanban-swarm run --limit 3
```

O código gerado vai para `./workspace/` (configurável via `WORKSPACE_DIR`).

## Kanban

Edite `kanban.yaml` com suas demandas:

```yaml
columns:
  - id: todo
    title: A fazer
  - id: doing
    title: Em progresso
  - id: done
    title: Concluído

cards:
  - id: TASK-001
    title: Criar endpoint GET /health
    column: todo
    assignee: backend-dev
    priority: high
    description: |
      Implementar health check retornando JSON com status e versão.
```

## Ruflo (opcional)

Para persistir decisões em memória hierárquica AgentDB:

```bash
# Inicie o MCP Ruflo localmente, depois no .env:
RUFLO_ENABLED=true
RUFLO_MCP_URL=http://127.0.0.1:PORT/mcp
```

Sem Ruflo, o swarm usa apenas ChromaDB local.

## Arquitetura

```
kanban.yaml
    │
    ▼
┌─────────────┐     ┌──────────┐     ┌─────────┐
│ KanbanRepo  │────▶│ LangGraph │────▶│ workspace│
└─────────────┘     │  swarm   │     └─────────┘
                    └────┬─────┘
                         │
              ┌──────────┼──────────┐
              ▼          ▼          ▼
          ChromaDB    Ruflo MCP    LLM
```

## Variáveis de ambiente

| Variável | Padrão | Descrição |
|----------|--------|-----------|
| `DEEPSEEK_API_KEY` | — | Chave da API DeepSeek |
| `LLM_MODEL` | `deepseek-chat` | Modelo (`deepseek-chat` ou `deepseek-reasoner`) |
| `KANBAN_FILE` | `./kanban.yaml` | Board Scrum |
| `WORKSPACE_DIR` | `./workspace` | Saída de código |
| `CHROMA_DIR` | `./data/chroma` | Persistência ChromaDB |
| `RUFLO_ENABLED` | `false` | Ativar ponte Ruflo |
| `RUFLO_MCP_URL` | — | URL do MCP Ruflo |
