"""Esquemas de entrada/saída da API (Pydantic v2)."""
from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field, model_validator


class FaixaPreco(BaseModel):
    quantidade_minima: float = Field(..., ge=0, description="A partir de quantas unidades vale este preço")
    preco_unitario: float = Field(..., gt=0, description="Preço por unidade (R$)")


class EntradaCenario(BaseModel):
    nome_persona: str = Field("Cliente", max_length=120)
    descricao: str = Field("", max_length=500)
    item: str = Field("Item", max_length=120)
    unidade: str = Field("un", max_length=20)

    demanda_anual: float = Field(..., gt=0, description="D: demanda anual (unidades/ano)")
    custo_pedido: float = Field(..., gt=0, description="S: custo fixo por pedido (R$)")
    taxa_manutencao: float = Field(..., gt=0, le=5, description="i: taxa anual de manutenção (0,30 = 30% a.a.)")
    faixas_preco: list[FaixaPreco] = Field(..., min_length=1, max_length=10)

    lote_minimo: float = Field(0, ge=0, description="Pedido mínimo do fornecedor")
    capacidade_maxima: Optional[float] = Field(None, gt=0, description="Capacidade de armazenagem")
    validade_dias: Optional[float] = Field(None, gt=0, description="Validade/vida útil do produto em estoque")
    prazo_entrega_dias: float = Field(0, ge=0, description="Lead time do fornecedor (dias)")
    lote_atual: Optional[float] = Field(None, gt=0, description="Lote praticado hoje, para comparar")
    lote_inteiro: bool = Field(False, description="Exigir lote em número inteiro de unidades")
    salvar: bool = True

    @model_validator(mode="after")
    def _validar_faixas(self):
        faixas = sorted(self.faixas_preco, key=lambda f: f.quantidade_minima)
        mins = [f.quantidade_minima for f in faixas]
        if len(set(mins)) != len(mins):
            raise ValueError("Duas faixas de preço têm a mesma quantidade mínima.")
        precos = [f.preco_unitario for f in faixas]
        if any(p2 > p1 for p1, p2 in zip(precos, precos[1:])):
            raise ValueError("Faixas de desconto devem ter preço não crescente "
                             "à medida que a quantidade mínima aumenta.")
        self.faixas_preco = faixas
        return self


class ImportacaoCenarios(BaseModel):
    cenarios: list[EntradaCenario] = Field(..., min_length=1, max_length=500)
