"""Validação do modelo com dados reais publicados (data/casos_reais.json)."""
from __future__ import annotations

import json
from pathlib import Path

from .modelo import funcoes_numericas

ARQUIVO = Path(__file__).resolve().parent.parent / "data" / "casos_reais.json"


def carregar_casos() -> list[dict]:
    return json.loads(ARQUIVO.read_text(encoding="utf-8"))["casos"]


def validar() -> dict:
    f = funcoes_numericas()
    linhas = []
    for caso in carregar_casos():
        D, S, i, c = (caso["demanda_anual"], caso["custo_pedido"],
                      caso["taxa_manutencao"], caso["preco_unitario"])
        q = f["Qstar"](D, S, i, c)
        cvar_otimo = f["Cvar"](q, D, S, i, c)
        cvar_praticado = f["Cvar"](caso["lote_praticado"], D, S, i, c)
        linhas.append({
            "id": caso["id"], "item": caso["item"], "unidade": caso["unidade"], "fonte": caso["fonte"],
            "url": caso.get("url"),
            "lote_modelo": q,
            "lote_artigo": caso["lote_artigo"],
            "erro_relativo_percentual": (q - caso["lote_artigo"]) / caso["lote_artigo"] * 100,
            "lote_praticado": caso["lote_praticado"],
            "custo_variavel_praticado": cvar_praticado,
            "custo_variavel_otimo": cvar_otimo,
            "economia_anual": cvar_praticado - cvar_otimo,
            "economia_percentual": (cvar_praticado - cvar_otimo) / cvar_praticado * 100,
            "custo_variavel_praticado_artigo": caso.get("custo_variavel_praticado_artigo"),
            "custo_variavel_lec_artigo": caso.get("custo_variavel_lec_artigo"),
        })
    erros = [abs(l["erro_relativo_percentual"]) for l in linhas]
    return {"casos": linhas,
            "erro_maximo_percentual": max(erros),
            "erro_medio_percentual": sum(erros) / len(erros)}
