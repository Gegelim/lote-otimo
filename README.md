# Lote Ótimo — quanto comprar de cada vez

Sistema full stack que recomenda o **tamanho ótimo do lote de compra** de um insumo, minimizando o custo anual
total (compra + pedidos + estocagem). O modelo é o Lote Econômico de Compra (LEC/EOQ, Harris, 1913), estendido
com **descontos por quantidade**, **capacidade de armazenagem**, **validade do produto**, **pedido mínimo** e
**lote inteiro**. Toda a análise de cálculo (derivadas, ponto crítico, teste da 2ª derivada, elasticidades) é
feita com **SymPy**.

> Projeto do 2º bimestre — Resolução Diferencial de Problemas — CESUPA (Prof. Pedro Girotto).
> Autores: Arthur Angelim Menezes Cardoso e Felipe Menezes Alho (CC4MA).

![Tela principal](docs/tela-calcular.png)

## Sumário
1. [Problema e persona](#problema-e-persona)
2. [Modelo matemático](#modelo-matemático)
3. [Requisitos](#requisitos)
4. [Instalação e execução](#instalação-e-execução)
5. [Exemplos de uso](#exemplos-de-uso)
6. [Reproduzindo os experimentos com SymPy](#reproduzindo-os-experimentos-com-sympy)
7. [Importar e exportar dados](#importar-e-exportar-dados)
8. [Estrutura do projeto, banco e arquivos](#estrutura-do-projeto-banco-e-arquivos)
9. [API](#api)
10. [Testes, erros e logs](#testes-erros-e-logs)
11. [Referências](#referências) · [Licença](#licença)

## Problema e persona

**Rosa Tavares**, 41 anos, é dona de uma sorveteria de bairro em Belém (persona fictícia). Consome cerca de
**9.600 kg/ano** de polpa de açaí congelada, comprada de uma fábrica que dá desconto por volume
(R$ 12,80/kg; R$ 11,50/kg a partir de 500 kg; R$ 10,50/kg a partir de 1.000 kg — preços calibrados em anúncios
de fábricas de Belém, nov/2026). Cada entrega custa R$ 220 (frete refrigerado + tempo administrativo, estimativa) e
ela compra **185 kg por semana** para "não lotar o freezer" (capacidade de 1.200 kg).

* **Dor:** paga 52 fretes por ano e nunca aproveita o desconto, mas tem medo de faltar espaço ou estragar produto.
* **Métrica de sucesso:** custo anual total da polpa, respeitando freezer e validade.
* **Resultado do sistema:** comprar **cerca de 1.158 kg a cada 44 dias** → custo anual de **R$ 104.447,68** contra
  R$ 134.651,42 hoje: **economia de R$ 30.203,73 por ano (22,4%)**. Com um freezer de 800 kg, o ótimo passa
  para a fronteira (800 kg, R$ 114.420/ano).

## Modelo matemático

Variável de decisão: `Q` (tamanho do lote). Para a faixa de preço `c`:

```
C(Q)   = c·D + S·D/Q + i·c·Q/2          (custo anual total)
C'(Q)  = −S·D/Q² + i·c/2
C''(Q) = 2·S·D/Q³ > 0  para todo Q > 0  (convexa ⇒ ponto crítico é mínimo global)
Q*     = √(2·D·S / (i·c))
```

Domínio: `max(lote mínimo, 1ª faixa) ≤ Q ≤ min(capacidade, D·validade/365)`.
Com descontos, `C` é definida por partes; em cada faixa o mínimo é o ponto crítico (se estiver dentro) ou a
fronteira mais próxima (sinal de `C'` decide). O ótimo global é o candidato de menor custo. Uma **busca por
força bruta** independente confere o resultado a cada cálculo. Detalhes no relatório (`docs/relatorio.pdf`).

## Requisitos

| Componente | Versão |
|---|---|
| Python | 3.10 ou superior |
| Node.js | 18 ou superior (com npm) |
| Pacotes Python | `fastapi`, `uvicorn`, `sympy`, `pydantic` (ver `backend/requirements.txt`) |
| Pacotes JS | `react`, `react-dom`, `katex`, `vite` (ver `frontend/package.json`) |

O banco é **SQLite** (biblioteca padrão do Python) — não precisa instalar nada.

## Instalação e execução

```bash
git clone https://github.com/<seu-usuario>/lote-otimo.git
cd lote-otimo
```

**Back end** (terminal 1):

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate    |   Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

A documentação interativa da API fica em <http://localhost:8000/docs>.

**Front end** (terminal 2):

```bash
cd frontend
npm install
npm run dev
```

Abra <http://localhost:5173>. O Vite redireciona `/api` para o back end na porta 8000.

## Exemplos de uso

1. Na aba **Calcular**, clique em **Carregar exemplo da Rosa** e depois em **Calcular lote ótimo**.
2. Leia a recomendação, o gráfico de custo e a seção **"Como a solução foi escolhida"** (derivadas, ponto
   crítico, análise de cada faixa e conferência numérica).
3. Na seção **Sensibilidade**, veja o efeito de errar o lote e de variar D, S e i em ±20%.
4. Experimente: mude a capacidade para `800` → o ótimo passa a ser a **fronteira superior** da faixa de R$ 11,50 (C' < 0 em Q = 800).
5. Aba **Validação com dados reais**: o mesmo motor aplicado a dois estudos de caso publicados.
6. Aba **Histórico e dados**: reabrir, excluir, exportar e importar cenários.

Pela linha de comando:

```bash
curl -X POST http://localhost:8000/api/otimizar -H "Content-Type: application/json" \
  -d '{"demanda_anual":9600,"custo_pedido":220,"taxa_manutencao":0.3,
       "faixas_preco":[{"quantidade_minima":0,"preco_unitario":12.8},
                       {"quantidade_minima":500,"preco_unitario":11.5},
                       {"quantidade_minima":1000,"preco_unitario":10.5}],
       "capacidade_maxima":1200,"lote_atual":185}'
```

## Reproduzindo os experimentos com SymPy

```bash
cd backend
python -m scripts.reproduzir_experimentos
```

O script:
* imprime a derivação simbólica feita pelo SymPy (`C`, `C'`, `C''`, `Q*`, `C(Q*)`, elasticidades) e confirma
  com `sympy.ask` que `C'' > 0`;
* recalcula os 6 itens reais de `data/casos_reais.json` e grava `data/resultados_validacao.csv`;
* resolve o cenário da persona e grava `data/resultado_persona.json` (todas as tabelas do relatório saem daí).

Para explorar no console:

```python
from app.modelo import construir_modelo
m = construir_modelo()
m.derivada1, m.derivada2, m.ponto_critico, m.elasticidades
```

## Importar e exportar dados

* **Exportar:** botões *Exportar JSON* / *Exportar CSV* na aba Histórico, ou
  `GET /api/exportar?formato=json` e `GET /api/exportar?formato=csv`.
  O JSON contém as **entradas** de todos os cenários (`{"versao": 1, "cenarios": [...]}`); o CSV (separador `;`)
  traz um resumo para abrir no Excel.
* **Importar:** botão *Importar JSON* (aceita o arquivo exportado) ou `POST /api/importar` com o mesmo formato.
  Cada cenário é **recalculado** no servidor antes de ser gravado; cenários inválidos são relatados sem
  interromper os demais. Exemplo pronto: `backend/data/exemplo_importacao.json`.

## Estrutura do projeto, banco e arquivos

```
lote-otimo/
├── backend/
│   ├── app/
│   │   ├── main.py          # API FastAPI, CORS, tratamento de erros, logs
│   │   ├── modelo.py        # modelo simbólico (SymPy): derivadas, ponto crítico, elasticidades
│   │   ├── otimizador.py    # descontos por faixa, restrições, fronteiras, sensibilidade, força bruta
│   │   ├── validacao.py     # aplica o modelo aos casos reais
│   │   ├── banco.py         # SQLite + exportação JSON/CSV
│   │   └── schemas.py       # validação das entradas (Pydantic)
│   ├── data/
│   │   ├── casos_reais.json        # dados publicados usados na validação
│   │   ├── exemplo_importacao.json # exemplo para importar
│   │   └── lote_otimo.db           # banco SQLite (criado automaticamente)
│   ├── scripts/reproduzir_experimentos.py
│   ├── tests/               # pytest (modelo, otimizador, API)
│   └── requirements.txt
├── frontend/                # React + Vite + KaTeX
│   └── src/ (App.jsx, components/, api.js, styles.css)
├── docs/relatorio.pdf
├── LICENSE
└── README.md
```

**Tabela `cenarios` (SQLite):**

| Coluna | Tipo | Descrição |
|---|---|---|
| `id` | INTEGER PK | identificador |
| `criado_em` | TEXT | data/hora ISO-8601 (UTC) |
| `nome_persona`, `item`, `descricao` | TEXT | identificação do cenário |
| `entrada_json` | TEXT | entrada completa enviada pelo usuário |
| `resultado_json` | TEXT | resultado completo (recomendação, faixas, sensibilidade…) |
| `lote_otimo`, `custo_otimo`, `economia_anual` | REAL | colunas de resumo para listagem |

O caminho do banco pode ser trocado pela variável de ambiente `LOTE_OTIMO_DB`.

## API

| Método | Rota | Descrição |
|---|---|---|
| GET | `/api/saude` | verificação |
| GET | `/api/modelo` | derivação simbólica em LaTeX |
| POST | `/api/otimizar` | calcula e salva um cenário |
| GET | `/api/cenarios` | lista cenários |
| GET/DELETE | `/api/cenarios/{id}` | abre / exclui |
| GET | `/api/exportar?formato=json\|csv` | exporta |
| POST | `/api/importar` | importa (recalcula) |
| GET | `/api/validacao` | tabela de validação com dados reais |

## Testes, erros e logs

```bash
cd backend
pytest -q
```

Os testes cobrem: derivadas simbólicas, fórmula clássica, cenário da persona, ótimo interior e nas fronteiras
(capacidade, validade, quebra de desconto), lote inteiro, restrições incompatíveis, comparação com força bruta,
validação com dados reais e o fluxo completo da API (salvar, listar, exportar, importar, excluir, erros).

* **Erros:** entradas inválidas → HTTP 422 com mensagem por campo (destacada no formulário); problema sem solução
  viável (ex.: pedido mínimo maior que a capacidade) → HTTP 400 com explicação; erro inesperado → HTTP 500 e
  registro completo no log.
* **Logs:** `backend/logs/app.log` (rotativo, 1 MB × 3), com cada requisição, tempo de resposta e resultado das
  otimizações.

## Referências

* HARRIS, F. W. How many parts to make at once. *Factory, The Magazine of Management*, v. 10, n. 2, p. 135-136, 1913.
  Reimpresso em *Operations Research*, v. 38, n. 6, p. 947-950, 1990.
* ERLENKOTTER, D. Ford Whitman Harris and the Economic Order Quantity Model. *Operations Research*, v. 38, n. 6,
  p. 937-946, 1990.
* BENTON, W. C.; PARK, S. A classification of literature on determining the lot size under quantity discounts.
  *European Journal of Operational Research*, v. 92, n. 2, p. 219-238, 1996.
* GOMES, R. J. et al. Aplicação do Lote Econômico de Compra em uma empresa de injeção de solados para calçados em
  Cachoeiro de Itapemirim – ES. *Revista Dimensão Acadêmica*, v. 3, n. 2, 2018.
* SILVA, T. O. et al. Análise da gestão de estoques através da curva ABC e lote econômico de compra: estudo de caso
  em uma empresa gráfica digital. *Revista Produção Industrial & Serviços*, v. 5, n. 2, p. 42-52, 2018.

## Licença

[MIT](LICENSE).
