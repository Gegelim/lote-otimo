import json

import pytest
from fastapi.testclient import TestClient

from tests.test_otimizador import ROSA


@pytest.fixture()
def cliente(tmp_path, monkeypatch):
    monkeypatch.setenv("LOTE_OTIMO_DB", str(tmp_path / "teste.db"))
    from app.main import app
    with TestClient(app) as c:
        yield c


def test_saude(cliente):
    assert cliente.get("/api/saude").json() == {"status": "ok"}


def test_fluxo_completo(cliente):
    r = cliente.post("/api/otimizar", json=ROSA)
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["recomendacao"]["lote"] == pytest.approx(1157.995, abs=0.01)
    id_ = corpo["id"]

    lista = cliente.get("/api/cenarios").json()
    assert lista[0]["id"] == id_
    assert cliente.get(f"/api/cenarios/{id_}").json()["entrada"]["item"] == "Polpa de açaí"

    exp = cliente.get("/api/exportar?formato=json").text
    pacote = json.loads(exp)
    assert len(pacote["cenarios"]) == 1
    assert "lote_otimo" in cliente.get("/api/exportar?formato=csv").text

    imp = cliente.post("/api/importar", json=pacote).json()
    assert imp["importados"] == 1
    assert len(cliente.get("/api/cenarios").json()) == 2

    assert cliente.delete(f"/api/cenarios/{id_}").status_code == 200
    assert cliente.get(f"/api/cenarios/{id_}").status_code == 404


def test_erros_tratados(cliente):
    r = cliente.post("/api/otimizar", json=dict(ROSA, demanda_anual=-5))
    assert r.status_code == 422 and "erro" in r.json()
    r = cliente.post("/api/otimizar", json=dict(ROSA, faixas_preco=[
        {"quantidade_minima": 0, "preco_unitario": 10}, {"quantidade_minima": 50, "preco_unitario": 12}]))
    assert r.status_code == 422
    r = cliente.post("/api/otimizar", json=dict(ROSA, lote_minimo=5000))
    assert r.status_code == 400 and "incompatíveis" in r.json()["erro"]
    assert cliente.get("/api/exportar?formato=xml").status_code == 400


def test_modelo_e_validacao(cliente):
    m = cliente.get("/api/modelo").json()
    assert "Q^{*}" in m["ponto_critico"]
    v = cliente.get("/api/validacao").json()
    assert len(v["casos"]) == 6
