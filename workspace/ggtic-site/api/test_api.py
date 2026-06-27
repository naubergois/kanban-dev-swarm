import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api"))

from main import DATA_FILE, app  # noqa: E402

client = TestClient(app)


@pytest.fixture(autouse=True)
def clean_data(tmp_path, monkeypatch):
    test_file = tmp_path / "inscricoes.json"
    monkeypatch.setattr("main.DATA_FILE", test_file)
    yield


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["service"] == "ggtic-inscricoes"


def test_criar_inscricao():
    r = client.post(
        "/api/inscricoes",
        json={
            "nome": "Maria Silva",
            "email": "maria@example.com",
            "instituicao": "GGTIC",
            "mensagem": "Tenho interesse na turma de junho",
        },
    )
    assert r.status_code == 201
    data = r.json()
    assert data["nome"] == "Maria Silva"
    assert "id" in data


def test_email_invalido():
    r = client.post(
        "/api/inscricoes",
        json={"nome": "João", "email": "invalido", "instituicao": "X"},
    )
    assert r.status_code == 422
