# Site do Curso — Orquestração de Agentes (GGTIC)

Site institucional + API de inscrições, gerado pelo time Kanban Dev Swarm.

## Estrutura

```
ggtic-site/
├── index.html      # Landing page
├── modulos.html    # Cronograma dos 8 módulos
├── styles.css
├── app.js
└── api/
    ├── main.py
    ├── requirements.txt
    └── test_api.py
```

## Rodar o site (estático)

```bash
cd workspace/ggtic-site
python3 -m http.server 5500
# Abra http://127.0.0.1:5500
```

## Rodar a API

```bash
cd workspace/ggtic-site/api
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

## Testes

```bash
cd workspace/ggtic-site/api
pytest -q
```

## Stack do curso

LangChain · LangGraph · Pydantic · ChromaDB · CrewAI · MCP · Ruflo · Kanban Scrum
