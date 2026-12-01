"""Otimização do lote de compra com descontos por quantidade e restrições.

Com descontos "todas as unidades", o custo total é uma função definida por
partes: em cada faixa k (preço c_k, válida para a_k <= Q < a_{k+1}) vale

    C_k(Q) = c_k·D + S·D/Q + i·c_k·Q/2 .

Como C_k''(Q) = 2DS/Q^3 > 0, cada C_k é estritamente convexa em Q > 0. Logo,
dentro de um intervalo [L, U] o mínimo de C_k está:
  * no ponto crítico Q_k* (C_k' = 0), se ele pertencer ao intervalo;
  * na fronteira L, se Q_k* < L  (C_k' > 0 em todo o intervalo: C cresce);
  * na fronteira U, se Q_k* > U  (C_k' < 0 em todo o intervalo: C decresce).
O ótimo global é o candidato de menor custo entre as faixas.
"""
from __future__ import annotations

import math
from typing import Any

from .modelo import construir_modelo, funcoes_numericas

EPS = 1e-9


def br(x: float, casas: int = 2) -> str:
    """Formata número no padrão brasileiro (1.234,56)."""
    return f"{x:,.{casas}f}".translate(str.maketrans(",.", ".,"))


def g(x: float, sig: int = 4) -> str:
    return f"{x:.{sig}g}".replace(".", ",")


class ErroDominio(ValueError):
    """Entrada matematicamente válida, mas sem solução viável."""


# ----------------------------------------------------------------------------
# utilitários
# ----------------------------------------------------------------------------
def _parametros(e) -> dict:
    get = (lambda k, d=None: e.get(k, d)) if isinstance(e, dict) else (lambda k, d=None: getattr(e, k, d))
    faixas = get("faixas_preco")
    faixas = [
        (float(f["quantidade_minima"]), float(f["preco_unitario"])) if isinstance(f, dict)
        else (float(f.quantidade_minima), float(f.preco_unitario))
        for f in faixas
    ]
    faixas.sort()
    return {
        "D": float(get("demanda_anual")),
        "S": float(get("custo_pedido")),
        "i": float(get("taxa_manutencao")),
        "faixas": faixas,
        "lote_minimo": float(get("lote_minimo", 0) or 0),
        "capacidade": get("capacidade_maxima"),
        "validade": get("validade_dias"),
        "lead": float(get("prazo_entrega_dias", 0) or 0),
        "lote_atual": get("lote_atual"),
        "inteiro": bool(get("lote_inteiro", False)),
        "unidade": get("unidade", "un"),
    }


def _regiao_viavel(p: dict) -> tuple[float, float, list[str]]:
    """Intervalo [lo, hi] permitido pelas restrições físicas e comerciais."""
    motivos_hi = []
    lo = max(p["lote_minimo"], p["faixas"][0][0], EPS)
    if p["inteiro"]:
        lo = max(lo, 1.0)
    hi = math.inf
    if p["capacidade"]:
        hi = float(p["capacidade"])
        motivos_hi.append("capacidade de armazenagem")
    if p["validade"]:
        lim_val = p["D"] * float(p["validade"]) / 365.0
        if lim_val < hi:
            hi = lim_val
            motivos_hi = ["validade do produto (Q ≤ D·validade/365)"]
    if lo > hi + EPS:
        raise ErroDominio(
            f"Restrições incompatíveis: o lote mínimo ({lo:g}) é maior que o máximo "
            f"permitido ({hi:g}) por {', '.join(motivos_hi)}."
        )
    return lo, hi, motivos_hi


def preco_para(Q: float, faixas: list[tuple[float, float]]) -> float | None:
    preco = None
    for qmin, c in faixas:
        if Q + EPS >= qmin:
            preco = c
    return preco


def custo_total(Q: float, p: dict) -> float | None:
    c = preco_para(Q, p["faixas"])
    if c is None or Q <= 0:
        return None
    return funcoes_numericas()["C"](Q, p["D"], p["S"], p["i"], c)


def _decompor(Q: float, c: float, p: dict) -> dict:
    D, S, i = p["D"], p["S"], p["i"]
    f = funcoes_numericas()
    N = D / Q
    return {
        "lote": Q,
        "preco_unitario": c,
        "custo_total": f["C"](Q, D, S, i, c),
        "custo_aquisicao": c * D,
        "custo_pedidos": S * D / Q,
        "custo_estocagem": i * c * Q / 2,
        "pedidos_por_ano": N,
        "intervalo_entre_pedidos_dias": 365.0 / N,
        "estoque_medio": Q / 2,
        "ponto_de_pedido": D / 365.0 * p["lead"],
    }


# ----------------------------------------------------------------------------
# núcleo: análise faixa a faixa
# ----------------------------------------------------------------------------
def _analisar_faixas(p: dict) -> tuple[list[dict], tuple[float, float, list[str]]]:
    f = funcoes_numericas()
    D, S, i = p["D"], p["S"], p["i"]
    lo, hi, motivos = _regiao_viavel(p)
    faixas = p["faixas"]
    analises = []

    for k, (a, c) in enumerate(faixas):
        b = faixas[k + 1][0] if k + 1 < len(faixas) else math.inf
        L = max(a, lo)
        # limite superior: quebra de faixa (aberto) ou restrição física (fechado)
        U_aberto = b <= hi
        U = b if U_aberto else hi
        q0 = f["Qstar"](D, S, i, c)
        info = {
            "faixa": k + 1,
            "preco_unitario": c,
            "intervalo": [L, None if math.isinf(U) else U],
            "intervalo_aberto_a_direita": U_aberto and not math.isinf(U),
            "ponto_critico": q0,
            "segunda_derivada_no_critico": f["d2C"](q0, D, S, i, c),
        }
        vazio = L > U + EPS or (U_aberto and L >= U - EPS)
        if vazio:
            info.update(status="inviavel", candidato=None,
                        justificativa="O intervalo desta faixa não intersecta a região viável.")
            analises.append(info)
            continue

        if L - EPS <= q0 and (q0 < U - EPS or (not U_aberto and q0 <= U + EPS)):
            q, status = q0, "interior"
            just = (f"Q* = {br(q0)} está dentro da faixa: C'(Q*) = 0 e "
                    f"C''(Q*) = {g(info['segunda_derivada_no_critico'], 3)} > 0 ⇒ mínimo local "
                    f"(e global da faixa, pois C é convexa).")
        elif q0 < L:
            q, status = L, "fronteira_inferior"
            just = (f"Q* = {br(q0)} fica abaixo da faixa; C'(Q) = {g(f['dC'](L, D, S, i, c), 4)} > 0 "
                    f"em Q = {br(L)}, logo C é crescente no intervalo e o mínimo é a fronteira inferior.")
        elif U_aberto:
            info.update(status="dominada", candidato=None,
                        justificativa=(f"Q* = {br(q0)} passa do limite da faixa ({br(U)}); C decresce até a "
                                       f"quebra, mas na quebra já vale o preço menor da faixa seguinte, "
                                       f"que domina esta faixa."))
            analises.append(info)
            continue
        else:
            q, status = U, "fronteira_superior"
            just = (f"Q* = {br(q0)} excede o máximo permitido por {', '.join(motivos)}; "
                    f"C'(Q) = {g(f['dC'](U, D, S, i, c), 4)} < 0 em Q = {br(U)}, logo C é decrescente "
                    f"e o mínimo viável é a fronteira superior.")

        if p["inteiro"]:
            opcoes = {math.floor(q), math.ceil(q)}
            opcoes = [x for x in opcoes if x >= L - EPS and (x < U - EPS or (not U_aberto and x <= U + EPS))]
            if opcoes:
                q = min(opcoes, key=lambda x: f["C"](x, D, S, i, c))
                just += f" Arredondado para o inteiro de menor custo: {q:g}."

        info.update(status=status, justificativa=just,
                    derivada1_no_candidato=f["dC"](q, D, S, i, c),
                    candidato=_decompor(q, c, p))
        analises.append(info)

    return analises, (lo, hi, motivos)


def otimizar_basico(entrada) -> dict:
    p = _parametros(entrada)
    analises, regiao = _analisar_faixas(p)
    cands = [a for a in analises if a.get("candidato")]
    if not cands:
        raise ErroDominio("Nenhuma faixa de preço possui lote viável com as restrições informadas.")
    melhor = min(cands, key=lambda a: a["candidato"]["custo_total"])
    return {"p": p, "analises": analises, "regiao": regiao, "melhor": melhor}


# ----------------------------------------------------------------------------
# validação numérica independente (força bruta)
# ----------------------------------------------------------------------------
def busca_forca_bruta(p: dict, lo: float, hi: float, n: int = 40000) -> tuple[float, float]:
    """Solução de referência: avalia C(Q) numa malha densa (sem usar derivadas)."""
    if math.isfinite(hi):
        hi_eff = hi
    else:  # sem teto físico: busca até 20× o maior ponto crítico das faixas
        qs = [funcoes_numericas()["Qstar"](p["D"], p["S"], p["i"], c) for _, c in p["faixas"]]
        hi_eff = max(20 * max(qs), 10 * lo, max(q for q, _ in p["faixas"]) * 2)
    pts = set()
    if p["inteiro"]:
        a, b = math.ceil(lo), math.floor(hi_eff)
        passo = max(1, (b - a) // n)
        pts.update(range(a, b + 1, passo))
    else:
        la, lb = math.log(lo), math.log(hi_eff)
        pts.update(math.exp(la + (lb - la) * k / n) for k in range(n + 1))
    for qmin, _ in p["faixas"]:
        if lo <= qmin <= hi_eff:
            pts.add(qmin)
    melhor_q, melhor_c = None, math.inf
    for q in pts:
        cst = custo_total(q, p)
        if cst is not None and cst < melhor_c:
            melhor_q, melhor_c = q, cst
    return melhor_q, melhor_c


# ----------------------------------------------------------------------------
# sensibilidade
# ----------------------------------------------------------------------------
def _sensibilidade(entrada, p: dict, melhor: dict) -> dict:
    m = construir_modelo()
    f = funcoes_numericas()
    c = melhor["preco_unitario"]
    q_cand = melhor["candidato"]["lote"]
    q0 = melhor["ponto_critico"]
    D, S, i = p["D"], p["S"], p["i"]

    # 1) elasticidades simbólicas de Q* (exatas)
    elast = {k: float(v) for k, v in m.elasticidades.items()}
    parciais = {k: fn(D, S, i, c) for k, fn in f["parciais"].items()}

    # 2) robustez: Cvar(Q)/Cvar(Q*) = (Q/Q* + Q*/Q)/2  → faixa com até +5 % de custo variável
    r = 1.05
    banda = [q0 * (r - math.sqrt(r * r - 1)), q0 * (r + math.sqrt(r * r - 1))]
    lo, hi, _ = _regiao_viavel(p)  # a faixa recomendada respeita as restrições físicas
    banda = [max(banda[0], lo), min(banda[1], hi)]

    # 3) penalidade por desviar do lote recomendado (com preços reais por faixa)
    base = melhor["candidato"]["custo_total"]
    desvios = []
    for d in (-0.5, -0.3, -0.2, -0.1, 0.1, 0.2, 0.3, 0.5):
        q = q_cand * (1 + d)
        cst = custo_total(q, p)
        desvios.append({"desvio": d, "lote": q,
                        "custo_total": cst,
                        "aumento_percentual": None if cst is None else (cst / base - 1) * 100})

    # 4) cenários: re-otimiza com cada parâmetro ±20 %
    cenarios = []
    base_dict = entrada.model_dump() if hasattr(entrada, "model_dump") else dict(entrada)
    for campo, nome in (("demanda_anual", "Demanda D"), ("custo_pedido", "Custo do pedido S"),
                        ("taxa_manutencao", "Taxa de manutenção i")):
        for fator in (0.8, 1.2):
            alt = dict(base_dict)
            alt[campo] = base_dict[campo] * fator
            try:
                res = otimizar_basico(alt)["melhor"]["candidato"]
                cenarios.append({"parametro": nome, "variacao": fator - 1,
                                 "lote": res["lote"], "custo_total": res["custo_total"],
                                 "preco_unitario": res["preco_unitario"]})
            except ErroDominio as exc:
                cenarios.append({"parametro": nome, "variacao": fator - 1, "erro": str(exc)})

    return {"elasticidades": elast, "derivadas_parciais": parciais,
            "banda_5_por_cento": banda, "desvios": desvios, "cenarios": cenarios}


def _curva(p: dict, lo: float, hi: float, q_ref: float, extra: list[float]) -> list[dict]:
    a = max(lo, q_ref * 0.15)
    b = min(hi, q_ref * 2.6) if math.isfinite(hi) else q_ref * 2.6
    b = max(b, max(extra + [a]) * 1.1)
    if math.isfinite(hi):
        b = min(b, hi)
    pts = sorted({a + (b - a) * k / 160 for k in range(161)} |
                 {q for q, _ in p["faixas"] if a <= q <= b} |
                 {q - 1e-6 * max(1, q) for q, _ in p["faixas"] if a < q <= b})
    out = []
    for q in pts:
        cst = custo_total(q, p)
        if cst is not None:
            out.append({"lote": q, "custo_total": cst, "preco_unitario": preco_para(q, p["faixas"])})
    return out


# ----------------------------------------------------------------------------
# API pública
# ----------------------------------------------------------------------------
def otimizar(entrada) -> dict:
    base = otimizar_basico(entrada)
    p, analises, (lo, hi, motivos), melhor = base["p"], base["analises"], base["regiao"], base["melhor"]
    rec = melhor["candidato"]

    comparacao = None
    if p["lote_atual"]:
        qa = float(p["lote_atual"])
        ca = custo_total(qa, p)
        if ca is not None:
            comparacao = {
                **_decompor(qa, preco_para(qa, p["faixas"]), p),
                "economia_anual": ca - rec["custo_total"],
                "economia_percentual": (ca - rec["custo_total"]) / ca * 100,
                "viavel": lo - EPS <= qa <= hi + EPS,
            }

    q_bf, c_bf = busca_forca_bruta(p, lo, hi)
    verificacao = {
        "lote_forca_bruta": q_bf, "custo_forca_bruta": c_bf,
        "diferenca_custo": c_bf - rec["custo_total"],
        "confere": c_bf >= rec["custo_total"] - 1e-6 * max(1.0, abs(rec["custo_total"])),
    }

    resumo = (f"Comprar lotes de {br(rec['lote'])} {p['unidade']} (faixa {melhor['faixa']}, "
              f"R$ {br(rec['preco_unitario'])}/{p['unidade']}), cerca de {br(rec['pedidos_por_ano'], 1)} "
              f"pedidos por ano (a cada {rec['intervalo_entre_pedidos_dias']:.0f} dias).")

    extras = [rec["lote"]] + ([float(p["lote_atual"])] if p["lote_atual"] else [])
    return {
        "recomendacao": rec,
        "faixa_escolhida": melhor["faixa"],
        "status_escolhido": melhor["status"],
        "resumo": resumo,
        "regiao_viavel": {"minimo": lo, "maximo": None if math.isinf(hi) else hi, "limitado_por": motivos},
        "analise_faixas": analises,
        "comparacao_lote_atual": comparacao,
        "sensibilidade": _sensibilidade(entrada, p, melhor),
        "verificacao_numerica": verificacao,
        "curva": _curva(p, lo, hi, rec["lote"], extras),
    }
