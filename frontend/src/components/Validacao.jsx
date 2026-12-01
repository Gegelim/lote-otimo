import { useEffect, useState } from 'react'
import { api } from '../api'
import { brl, num, pct } from '../formato'

export default function Validacao() {
  const [dados, setDados] = useState(null)
  const [erro, setErro] = useState(null)
  useEffect(() => { api.validacao().then(setDados).catch((e) => setErro(e.erro)) }, [])

  if (erro) return <p className="alerta">{erro}</p>
  if (!dados) return <p className="carregando">Carregando casos reais…</p>

  return (
    <section className="cartao">
      <h2>Validação com dados reais publicados</h2>
      <p>
        O mesmo motor de cálculo foi aplicado aos parâmetros medidos em dois estudos de caso publicados.
        O lote calculado pelo sistema difere do publicado em no máximo <b>{pct(dados.erro_maximo_percentual, 2)}</b>{' '}
        (média {pct(dados.erro_medio_percentual, 2)}) — diferenças explicadas por arredondamentos dos autores.
      </p>
      <div className="tabela-rolagem">
        <table className="tabela">
          <thead>
            <tr><th>Item</th><th>Lote (sistema)</th><th>Lote (artigo)</th><th>Erro</th><th>Lote praticado</th><th>Custo var. praticado</th><th>Custo var. ótimo</th><th>Economia</th></tr>
          </thead>
          <tbody>
            {dados.casos.map((c) => (
              <tr key={c.id}>
                <td><a href={c.url} target="_blank" rel="noreferrer">{c.item}</a></td>
                <td>{num(c.lote_modelo, 2)} {c.unidade}</td>
                <td>{num(c.lote_artigo, 2)}</td>
                <td>{pct(c.erro_relativo_percentual, 2)}</td>
                <td>{num(c.lote_praticado, 0)}</td>
                <td>{brl(c.custo_variavel_praticado)}</td>
                <td>{brl(c.custo_variavel_otimo)}</td>
                <td>{pct(c.economia_percentual, 1)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <h3>Fontes</h3>
      <ul className="fontes">
        {dados.casos.filter((c, k, todos) => todos.findIndex((o) => o.url === c.url) === k).map((c) => (
          <li key={c.url}>{c.fonte} <a href={c.url} target="_blank" rel="noreferrer">PDF</a></li>
        ))}
      </ul>
    </section>
  )
}
