import math

import pytest

from app.modelo import construir_modelo, funcoes_numericas
from app.otimizador import ErroDominio, otimizar, otimizar_basico
from app.validacao import validar

ROSA = {
    "nome_persona": "Rosa", "item": "Polpa de açaí", "unidade": "kg",
    "demanda_anual": 9600, "custo_pedido": 220, "taxa_manutencao": 0.30,
    "faixas_preco": [
        {"quantidade_minima": 0, "preco_unitario": 12.8},
        {"quantidade_minima": 500, "preco_unitario": 11.5},
        {"quantidade_minima": 1000, "preco_unitario": 10.5},
    ],
    "capacidade_maxima": 1200, "validade_dias": 180, "prazo_entrega_dias": 3,
    "lote_atual": 185,
}


def eoq(D, S, i, c):
    return math.sqrt(2 * D * S / (i * c))


# ------------------------------------------------------------ modelo simbólico
def test_derivadas_simbolicas():
    import sympy as sp
    from app.modelo import Q, D, S, i, c
    m = construir_modelo()
    assert sp.simplify(m.derivada1 - (-S * D / Q**2 + i * c / 2)) == 0
    assert sp.simplify(m.derivada2 - 2 * S * D / Q**3) == 0
    assert sp.simplify(m.ponto_critico - sp.sqrt(2 * D * S / (i * c))) == 0
    assert m.elasticidades == {"D": sp.Rational(1, 2), "S": sp.Rational(1, 2),
                               "i": sp.Rational(-1, 2), "c": sp.Rational(-1, 2)}


def test_custo_otimo_formula_classica():
    f = funcoes_numericas()
    q = f["Qstar"](1000, 50, 0.2, 10)
    assert q == pytest.approx(eoq(1000, 50, 0.2, 10))
    # no ótimo, custo de pedir = custo de estocar
    assert 50 * 1000 / q == pytest.approx(0.2 * 10 * q / 2)


# ------------------------------------------------------------ persona
def test_persona_rosa_ponto_critico_na_faixa_de_desconto():
    r = otimizar(ROSA)
    rec = r["recomendacao"]
    assert rec["lote"] == pytest.approx(eoq(9600, 220, 0.30, 10.5))  # ~1.158 kg
    assert rec["preco_unitario"] == 10.5
    assert rec["custo_total"] == pytest.approx(104447.68, abs=0.01)
    assert r["status_escolhido"] == "interior"
    status = [a["status"] for a in r["analise_faixas"]]
    assert status == ["dominada", "dominada", "interior"]
    assert r["comparacao_lote_atual"]["economia_anual"] == pytest.approx(30203.73, abs=0.01)
    assert r["verificacao_numerica"]["confere"]
    assert rec["ponto_de_pedido"] == pytest.approx(9600 / 365 * 3)


def test_persona_freezer_menor_fronteira_superior():
    r = otimizar(dict(ROSA, capacidade_maxima=800))
    assert r["recomendacao"]["lote"] == pytest.approx(800)
    assert r["recomendacao"]["preco_unitario"] == 11.5
    assert [a["status"] for a in r["analise_faixas"]] == ["dominada", "fronteira_superior", "inviavel"]
    assert r["analise_faixas"][1]["derivada1_no_candidato"] < 0
    assert r["verificacao_numerica"]["confere"]


def test_sem_desconto_igual_eoq():
    e = dict(ROSA, faixas_preco=[{"quantidade_minima": 0, "preco_unitario": 17.0}],
             capacidade_maxima=None, validade_dias=None)
    r = otimizar(e)
    assert r["recomendacao"]["lote"] == pytest.approx(eoq(9600, 220, 0.3, 17.0))
    assert r["status_escolhido"] == "interior"


def test_capacidade_ativa():
    e = dict(ROSA, faixas_preco=[{"quantidade_minima": 0, "preco_unitario": 17.0}], capacidade_maxima=400)
    r = otimizar(e)
    assert r["recomendacao"]["lote"] == pytest.approx(400)
    assert r["status_escolhido"] == "fronteira_superior"
    assert r["analise_faixas"][0]["derivada1_no_candidato"] < 0


def test_validade_ativa():
    e = dict(ROSA, faixas_preco=[{"quantidade_minima": 0, "preco_unitario": 17.0}],
             capacidade_maxima=None, validade_dias=10)
    r = otimizar(e)
    assert r["recomendacao"]["lote"] == pytest.approx(9600 * 10 / 365)


def test_lote_inteiro():
    e = dict(ROSA, faixas_preco=[{"quantidade_minima": 0, "preco_unitario": 17.0}],
             capacidade_maxima=None, lote_inteiro=True)
    r = otimizar(e)
    assert float(r["recomendacao"]["lote"]).is_integer()
    assert r["verificacao_numerica"]["confere"]


def test_restricoes_incompativeis():
    with pytest.raises(ErroDominio):
        otimizar_basico(dict(ROSA, lote_minimo=2000, capacidade_maxima=1200))


@pytest.mark.parametrize("D,S,i,c", [(100, 10, 0.1, 5), (5e5, 900, 0.35, 2.3), (12, 300, 0.5, 1000)])
def test_confere_com_forca_bruta(D, S, i, c):
    e = {"demanda_anual": D, "custo_pedido": S, "taxa_manutencao": i,
         "faixas_preco": [{"quantidade_minima": 0, "preco_unitario": c},
                          {"quantidade_minima": eoq(D, S, i, c) * 1.3, "preco_unitario": c * 0.97}]}
    r = otimizar(e)
    v = r["verificacao_numerica"]
    assert v["confere"]
    assert v["custo_forca_bruta"] == pytest.approx(r["recomendacao"]["custo_total"], rel=1e-5)


# ------------------------------------------------------------ dados reais
def test_validacao_casos_reais():
    v = validar()
    assert v["erro_maximo_percentual"] < 1.5
    solados = next(c for c in v["casos"] if c["id"] == "solados-es-2018")
    assert solados["lote_modelo"] == pytest.approx(7712.55, abs=0.01)
    assert solados["custo_variavel_praticado"] == pytest.approx(23642.76, abs=0.01)
