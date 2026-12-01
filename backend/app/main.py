"""API FastAPI do sistema Lote Ótimo."""
from __future__ import annotations

import logging
import os
import time
from logging.handlers import RotatingFileHandler
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, PlainTextResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from contextlib import asynccontextmanager

from . import banco
from .modelo import derivacao_latex
from .otimizador import ErroDominio, otimizar
from .schemas import EntradaCenario, ImportacaoCenarios
from .validacao import validar

# ---------------------------------------------------------------- logs
PASTA_LOGS = Path(os.environ.get("LOTE_OTIMO_LOGS", Path(__file__).resolve().parent.parent / "logs"))
PASTA_LOGS.mkdir(parents=True, exist_ok=True)
log = logging.getLogger("lote_otimo")
if not log.handlers:
    log.setLevel(logging.INFO)
    fmt = logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
    arq = RotatingFileHandler(PASTA_LOGS / "app.log", maxBytes=1_000_000, backupCount=3, encoding="utf-8")
    arq.setFormatter(fmt)
    tela = logging.StreamHandler()
    tela.setFormatter(fmt)
    log.addHandler(arq)
    log.addHandler(tela)

# ---------------------------------------------------------------- app
@asynccontextmanager
async def _ciclo_de_vida(_app):
    banco.inicializar()
    log.info("Banco inicializado em %s", banco.caminho_db())
    yield


app = FastAPI(lifespan=_ciclo_de_vida, title="Lote Ótimo API", version="1.0.0",
              description="Otimização do lote de compra (LEC) com SymPy — Projeto RDP / CESUPA")
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.environ.get("LOTE_OTIMO_CORS", "http://localhost:5173,http://127.0.0.1:5173").split(","),
    allow_methods=["*"], allow_headers=["*"],
)


@app.middleware("http")
async def _registrar(request: Request, call_next):
    t0 = time.perf_counter()
    resp = await call_next(request)
    log.info("%s %s -> %s (%.1f ms)", request.method, request.url.path, resp.status_code,
             (time.perf_counter() - t0) * 1000)
    return resp


# ---------------------------------------------------------------- erros
def _erro(status: int, mensagem: str, detalhes=None):
    return JSONResponse(status_code=status, content={"erro": mensagem, "detalhes": detalhes})


@app.exception_handler(RequestValidationError)
async def _validacao(_: Request, exc: RequestValidationError):
    det = []
    for e in exc.errors():
        campo = ".".join(str(x) for x in e.get("loc", []) if x != "body")
        det.append({"campo": campo, "mensagem": e.get("msg", "")})
    log.warning("Entrada inválida: %s", det)
    return _erro(422, "Dados de entrada inválidos. Confira os campos destacados.", det)


@app.exception_handler(ErroDominio)
async def _dominio(_: Request, exc: ErroDominio):
    log.warning("Sem solução viável: %s", exc)
    return _erro(400, str(exc))


@app.exception_handler(StarletteHTTPException)
async def _http(_: Request, exc: StarletteHTTPException):
    return _erro(exc.status_code, str(exc.detail))


@app.exception_handler(Exception)
async def _inesperado(_: Request, exc: Exception):
    log.exception("Erro inesperado")
    return _erro(500, "Erro interno ao processar a solicitação. Veja logs/app.log.")


# ---------------------------------------------------------------- rotas
@app.get("/api/saude")
def saude():
    return {"status": "ok"}


@app.get("/api/modelo")
def modelo():
    """Derivação simbólica (SymPy) em LaTeX."""
    return derivacao_latex()


@app.post("/api/otimizar")
def rota_otimizar(entrada: EntradaCenario):
    resultado = otimizar(entrada)
    dados = entrada.model_dump()
    resultado["id"] = banco.salvar(dados, resultado) if entrada.salvar else None
    log.info("Otimização: persona=%s item=%s lote=%.4f custo=%.2f",
             entrada.nome_persona, entrada.item,
             resultado["recomendacao"]["lote"], resultado["recomendacao"]["custo_total"])
    return resultado


@app.get("/api/cenarios")
def rota_listar():
    return banco.listar()


@app.get("/api/cenarios/{id_}")
def rota_obter(id_: int):
    c = banco.obter(id_)
    if not c:
        raise HTTPException(404, f"Cenário {id_} não encontrado.")
    return c


@app.delete("/api/cenarios/{id_}")
def rota_excluir(id_: int):
    if not banco.excluir(id_):
        raise HTTPException(404, f"Cenário {id_} não encontrado.")
    return {"excluido": id_}


@app.get("/api/exportar")
def rota_exportar(formato: str = "json"):
    if formato == "json":
        return PlainTextResponse(banco.exportar_json(), media_type="application/json",
                                 headers={"Content-Disposition": "attachment; filename=cenarios.json"})
    if formato == "csv":
        return PlainTextResponse(banco.exportar_csv(), media_type="text/csv",
                                 headers={"Content-Disposition": "attachment; filename=cenarios.csv"})
    raise HTTPException(400, "Formato deve ser 'json' ou 'csv'.")


@app.post("/api/importar")
def rota_importar(pacote: ImportacaoCenarios):
    """Recebe o JSON exportado, recalcula cada cenário e grava no banco."""
    ids, falhas = [], []
    for n, entrada in enumerate(pacote.cenarios, start=1):
        try:
            res = otimizar(entrada)
            ids.append(banco.salvar(entrada.model_dump(), res))
        except ErroDominio as exc:
            falhas.append({"posicao": n, "erro": str(exc)})
    log.info("Importação: %d gravados, %d com erro", len(ids), len(falhas))
    return {"importados": len(ids), "ids": ids, "falhas": falhas}


@app.get("/api/validacao")
def rota_validacao():
    return validar()
