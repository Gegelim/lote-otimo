"""Modelo matemático simbólico (SymPy) do Lote Econômico de Compra (LEC/EOQ).

Função objetivo (custo anual total, em R$/ano), para uma faixa de preço c:

    C(Q) = c·D + S·D/Q + i·c·Q/2

    Q : tamanho do lote (variável de decisão)        [unidade]
    D : demanda anual                                [unidade/ano]
    S : custo fixo por pedido (frete + administrativo) [R$/pedido]
    i : taxa anual de manutenção do estoque          [1/ano]
    c : preço unitário de compra                     [R$/unidade]

Toda a análise de cálculo (derivadas, ponto crítico, teste da 2ª derivada e
elasticidades) é feita aqui com SymPy, uma única vez, e reutilizada pelo
otimizador por meio de funções numéricas geradas com ``lambdify``.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

import sympy as sp

Q, D, S, i, c = sp.symbols("Q D S i c", positive=True)


@dataclass(frozen=True)
class ModeloSimbolico:
    custo: sp.Expr            # C(Q)
    derivada1: sp.Expr        # C'(Q)
    derivada2: sp.Expr        # C''(Q)
    ponto_critico: sp.Expr    # Q* tal que C'(Q*) = 0
    custo_no_otimo: sp.Expr   # C(Q*)
    custo_variavel: sp.Expr   # parte de C que depende de Q
    elasticidades: dict       # {"D": ..., "S": ..., "i": ..., "c": ...}
    derivadas_parciais: dict  # dQ*/dp


@lru_cache(maxsize=1)
def construir_modelo() -> ModeloSimbolico:
    custo = c * D + S * D / Q + i * c * Q / 2
    d1 = sp.diff(custo, Q)
    d2 = sp.diff(custo, Q, 2)

    solucoes = sp.solve(sp.Eq(d1, 0), Q)
    # Com Q > 0 declarado, o SymPy devolve só a raiz positiva.
    positivas = [s for s in solucoes if s.is_positive is not False]
    if len(positivas) != 1:  # salvaguarda: o modelo deve ter exatamente 1 ponto crítico
        raise RuntimeError(f"Esperava 1 ponto crítico positivo, obtive {solucoes}")
    q_estrela = sp.simplify(positivas[0])

    custo_otimo = sp.simplify(custo.subs(Q, q_estrela))
    custo_var = S * D / Q + i * c * Q / 2

    parciais = {str(p): sp.simplify(sp.diff(q_estrela, p)) for p in (D, S, i, c)}
    elasticidades = {
        str(p): sp.nsimplify(sp.simplify(sp.diff(q_estrela, p) * p / q_estrela))
        for p in (D, S, i, c)
    }
    return ModeloSimbolico(custo, d1, d2, q_estrela, custo_otimo, custo_var,
                           elasticidades, parciais)


@lru_cache(maxsize=1)
def funcoes_numericas():
    """Versões numéricas (float) das expressões simbólicas."""
    m = construir_modelo()
    args = (Q, D, S, i, c)
    return {
        "C": sp.lambdify(args, m.custo, "math"),
        "dC": sp.lambdify(args, m.derivada1, "math"),
        "d2C": sp.lambdify(args, m.derivada2, "math"),
        "Cvar": sp.lambdify(args, m.custo_variavel, "math"),
        "Qstar": sp.lambdify((D, S, i, c), m.ponto_critico, "math"),
        "parciais": {k: sp.lambdify((D, S, i, c), v, "math")
                     for k, v in m.derivadas_parciais.items()},
    }


def derivacao_latex() -> dict:
    """Passo a passo em LaTeX, exibido na seção 'Como a solução foi escolhida'."""
    m = construir_modelo()
    return {
        "funcao_objetivo": r"C(Q) = " + sp.latex(m.custo),
        "derivada1": r"C'(Q) = " + sp.latex(m.derivada1),
        "derivada2": r"C''(Q) = " + sp.latex(m.derivada2),
        "condicao_primeira_ordem": sp.latex(sp.Eq(m.derivada1, 0)),
        "ponto_critico": r"Q^{*} = " + sp.latex(m.ponto_critico),
        "custo_no_otimo": r"C(Q^{*}) = " + sp.latex(m.custo_no_otimo),
        "convexidade": r"C''(Q) = \frac{2DS}{Q^{3}} > 0 \;\; \forall\, Q > 0",
        "elasticidades": {k: sp.latex(v) for k, v in m.elasticidades.items()},
    }
