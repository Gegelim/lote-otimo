"""Persistência em SQLite (biblioteca padrão) + exportação JSON/CSV."""
from __future__ import annotations

import csv
import io
import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

CAMINHO_PADRAO = Path(__file__).resolve().parent.parent / "data" / "lote_otimo.db"

ESQUEMA = """
CREATE TABLE IF NOT EXISTS cenarios (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    criado_em       TEXT    NOT NULL,
    nome_persona    TEXT    NOT NULL,
    item            TEXT    NOT NULL,
    descricao       TEXT    NOT NULL DEFAULT '',
    entrada_json    TEXT    NOT NULL,
    resultado_json  TEXT    NOT NULL,
    lote_otimo      REAL    NOT NULL,
    custo_otimo     REAL    NOT NULL,
    economia_anual  REAL
);
CREATE INDEX IF NOT EXISTS idx_cenarios_criado ON cenarios(criado_em);
"""


def caminho_db() -> Path:
    return Path(os.environ.get("LOTE_OTIMO_DB", CAMINHO_PADRAO))


@contextmanager
def conexao():
    caminho = caminho_db()
    caminho.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(caminho)
    con.row_factory = sqlite3.Row
    con.executescript(ESQUEMA)  # idempotente (IF NOT EXISTS)
    try:
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


def inicializar() -> None:
    with conexao() as con:
        con.executescript(ESQUEMA)


def salvar(entrada: dict, resultado: dict) -> int:
    rec = resultado["recomendacao"]
    comp = resultado.get("comparacao_lote_atual") or {}
    with conexao() as con:
        cur = con.execute(
            """INSERT INTO cenarios (criado_em, nome_persona, item, descricao, entrada_json,
                                     resultado_json, lote_otimo, custo_otimo, economia_anual)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (datetime.now(timezone.utc).isoformat(timespec="seconds"),
             entrada.get("nome_persona", ""), entrada.get("item", ""), entrada.get("descricao", ""),
             json.dumps(entrada, ensure_ascii=False), json.dumps(resultado, ensure_ascii=False),
             rec["lote"], rec["custo_total"], comp.get("economia_anual")),
        )
        return cur.lastrowid


def listar() -> list[dict]:
    with conexao() as con:
        linhas = con.execute(
            """SELECT id, criado_em, nome_persona, item, descricao, lote_otimo, custo_otimo, economia_anual
               FROM cenarios ORDER BY id DESC"""
        ).fetchall()
    return [dict(l) for l in linhas]


def obter(id_: int) -> dict | None:
    with conexao() as con:
        l = con.execute("SELECT * FROM cenarios WHERE id = ?", (id_,)).fetchone()
    if not l:
        return None
    d = dict(l)
    d["entrada"] = json.loads(d.pop("entrada_json"))
    d["resultado"] = json.loads(d.pop("resultado_json"))
    return d


def excluir(id_: int) -> bool:
    with conexao() as con:
        return con.execute("DELETE FROM cenarios WHERE id = ?", (id_,)).rowcount > 0


def exportar_json() -> str:
    with conexao() as con:
        linhas = con.execute("SELECT entrada_json FROM cenarios ORDER BY id").fetchall()
    cenarios = [json.loads(l["entrada_json"]) for l in linhas]
    return json.dumps({"versao": 1, "cenarios": cenarios}, ensure_ascii=False, indent=2)


def exportar_csv() -> str:
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    w.writerow(["id", "criado_em", "persona", "item", "lote_otimo", "custo_total_anual", "economia_anual"])
    for c in reversed(listar()):
        w.writerow([c["id"], c["criado_em"], c["nome_persona"], c["item"],
                    f"{c['lote_otimo']:.4f}", f"{c['custo_otimo']:.2f}",
                    "" if c["economia_anual"] is None else f"{c['economia_anual']:.2f}"])
    return buf.getvalue()
