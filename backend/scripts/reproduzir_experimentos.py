"""Reproduz todos os experimentos do relatório.

Uso (a partir da pasta backend/):
    python -m scripts.reproduzir_experimentos

Saídas:
  * derivação simbólica (SymPy) impressa no terminal;
  * tabela de validação com os casos reais -> data/resultados_validacao.csv;
  * resultado do cenário da persona     -> data/resultado_persona.json.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

import sympy as sp

from app.modelo import construir_modelo
from app.otimizador import otimizar
from app.validacao import validar

PASTA = Path(__file__).resolve().parent.parent / "data"

PERSONA_ROSA = {
    "nome_persona": "Rosa Tavares", "item": "Polpa de açaí congelada", "unidade": "kg",
    "descricao": "Sorveteria de bairro em Belém; compra polpa de cooperativa com desconto por volume.",
    "demanda_anual": 9600, "custo_pedido": 220, "taxa_manutencao": 0.30,
    "faixas_preco": [
        {"quantidade_minima": 0, "preco_unitario": 12.8},
        {"quantidade_minima": 500, "preco_unitario": 11.5},
        {"quantidade_minima": 1000, "preco_unitario": 10.5},
    ],
    "capacidade_maxima": 1200, "validade_dias": 180, "prazo_entrega_dias": 3, "lote_atual": 185,
}


def main() -> None:
    m = construir_modelo()
    print("=== Modelo simbólico (SymPy) ===")
    print("C(Q)   =", m.custo)
    print("C'(Q)  =", m.derivada1)
    print("C''(Q) =", m.derivada2)
    print("Q*     =", m.ponto_critico)
    print("C(Q*)  =", m.custo_no_otimo)
    print("Elasticidades de Q*:", {k: str(v) for k, v in m.elasticidades.items()})
    print("Sinal de C'' para Q>0:", sp.ask(sp.Q.positive(m.derivada2)))

    print("\n=== Validação com dados reais ===")
    v = validar()
    with open(PASTA / "resultados_validacao.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, delimiter=";")
        w.writerow(["item", "lote_modelo", "lote_artigo", "erro_%", "lote_praticado",
                    "custo_var_praticado", "custo_var_otimo", "economia_%"])
        for c in v["casos"]:
            linha = [c["item"], f"{c['lote_modelo']:.2f}", c["lote_artigo"],
                     f"{c['erro_relativo_percentual']:.2f}", c["lote_praticado"],
                     f"{c['custo_variavel_praticado']:.2f}", f"{c['custo_variavel_otimo']:.2f}",
                     f"{c['economia_percentual']:.2f}"]
            w.writerow(linha)
            print(" | ".join(str(x) for x in linha))
    print(f"Erro máximo: {v['erro_maximo_percentual']:.2f}%  | erro médio: {v['erro_medio_percentual']:.2f}%")

    print("\n=== Persona (Rosa) ===")
    r = otimizar(PERSONA_ROSA)
    print(r["resumo"])
    for a in r["analise_faixas"]:
        print(f"  faixa {a['faixa']}: {a['status']:<20} {a['justificativa']}")
    print("  verificação força bruta:", r["verificacao_numerica"])
    (PASTA / "resultado_persona.json").write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\nArquivos gravados em", PASTA)


if __name__ == "__main__":
    main()
