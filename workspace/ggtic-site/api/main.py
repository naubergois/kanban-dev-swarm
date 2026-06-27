from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr, Field

DATA_FILE = Path(__file__).parent / "inscricoes.json"

app = FastAPI(title="GGTIC Inscrições API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class InscricaoIn(BaseModel):
    nome: str = Field(min_length=2, max_length=200)
    email: EmailStr
    instituicao: str = Field(min_length=2, max_length=200)
    mensagem: str = ""


class InscricaoOut(InscricaoIn):
    id: str
    criado_em: str


def _load() -> list[dict]:
    if not DATA_FILE.exists():
        return []
    return json.loads(DATA_FILE.read_text(encoding="utf-8"))


def _save(rows: list[dict]) -> None:
    DATA_FILE.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")


@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "ggtic-inscricoes",
        "version": "0.1.0",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.post("/api/inscricoes", response_model=InscricaoOut, status_code=201)
def criar_inscricao(payload: InscricaoIn):
    rows = _load()
    entry = {
        "id": str(uuid4()),
        "nome": payload.nome,
        "email": str(payload.email),
        "instituicao": payload.instituicao,
        "mensagem": payload.mensagem,
        "criado_em": datetime.now(timezone.utc).isoformat(),
    }
    rows.append(entry)
    _save(rows)
    return entry


@app.get("/api/inscricoes")
def listar_inscricoes():
    return _load()
