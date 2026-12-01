import { useEffect, useState } from 'react'
import { api } from '../api'
import { brl, num, pct } from '../formato'
import GraficoCusto from './GraficoCusto'
import Tex from './Tex'

const ROTULO_STATUS = {
  interior: 'Ponto crítico dentro da faixa',
  fronteira_inferior: 'Mínimo na fronteira inferior',
  fronteira_superior: 'Mínimo na fronteira superior',
  dominada: 'Dominada pela faixa seguinte',
  inviavel: 'Fora da região viável',
}

function Indicador({ titulo, valor, detalhe, destaque }) {
  return (
    <div className={'indicador' + (destaque ? ' destaque' : '')}>
      <span className="ind-titulo">{titulo}</span>
      <span className="ind-valor">{valor}</span>
      {detalhe && <span className="ind-detalhe">{detalhe}</span>}
    </div>
  )
}

function ComoFoiEscolhida({ r, u }) {
  const [deriv, setDeriv] = useState(null)
  useEffect(() => { api.modelo().then(setDeriv).catch(() => setDeriv(null)) }, [])
  const v = r.verificacao_numerica

  return (
    <section className="cartao">
      <h2>Como a solução foi escolhida</h2>
      <ol className="passos">
        <li>
          <b>Função objetivo.</b> O custo anual soma compra, pedidos e estocagem:
          {deriv && <Tex bloco>{deriv.funcao_objetivo}</Tex>}
        </li>
        <li>
          <b>Primeira derivada (SymPy) e ponto crítico.</b> Igualando a zero:
          {deriv && <><Tex bloco>{deriv.derivada1}</Tex><Tex bloco>{deriv.ponto_critico}</Tex></>}
        </li>
        <li>
          <b>Segunda derivada.</b> Como ela é sempre positiva, cada faixa é convexa e o ponto crítico é mínimo:
          {deriv && <Tex bloco>{deriv.convexidade}</Tex>}
        </li>
        <li>
          <b>Fronteiras.</b> Com desconto e restrições, o mínimo de cada faixa é o ponto crítico (se cair dentro)
          ou a fronteira mais próxima. Região viável: {num(r.regiao_viavel.minimo, 2)} ≤ Q ≤{' '}
          {r.regiao_viavel.maximo == null ? '∞' : num(r.regiao_viavel.maximo, 2)} {u}
          {r.regiao_viavel.limitado_por.length > 0 && <> (teto dado por {r.regiao_viavel.limitado_por.join(', ')})</>}.
        </li>
      </ol>

      <div className="tabela-rolagem">
        <table className="tabela">
          <thead>
            <tr><th>Faixa</th><th>Preço</th><th>Intervalo</th><th>Ponto crítico Q*</th><th>Situação</th><th>Lote candidato</th><th>Custo anual</th></tr>
          </thead>
          <tbody>
            {r.analise_faixas.map((a) => (
              <tr key={a.faixa} className={a.faixa === r.faixa_escolhida ? 'escolhida' : ''}>
                <td>{a.faixa}</td>
                <td>{brl(a.preco_unitario)}</td>
                <td>[{num(a.intervalo[0], 0)}; {a.intervalo[1] == null ? '∞' : num(a.intervalo[1], 0)}{a.intervalo_aberto_a_direita ? ')' : ']'}</td>
                <td>{num(a.ponto_critico, 2)}</td>
                <td><span className={'selo ' + a.status}>{ROTULO_STATUS[a.status]}</span></td>
                <td>{a.candidato ? num(a.candidato.lote, 2) : '—'}</td>
                <td>{a.candidato ? brl(a.candidato.custo_total) : '—'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <ul className="justificativas">
        {r.analise_faixas.map((a) => <li key={a.faixa}><b>Faixa {a.faixa}:</b> {a.justificativa}</li>)}
      </ul>
      <p className={'verificacao ' + (v.confere ? 'ok' : 'falha')}>
        {v.confere ? '✓' : '✗'} Conferência independente por força bruta (malha densa, sem derivadas):
        menor custo em Q = {num(v.lote_forca_bruta, 2)} {u}, {brl(v.custo_forca_bruta)} — diferença de{' '}
        {brl(v.diferenca_custo)} em relação à solução analítica.
      </p>
    </section>
  )
}

function Sensibilidade({ r, u }) {
  const s = r.sensibilidade
  const rotulo = { D: 'Demanda D', S: 'Custo do pedido S', i: 'Taxa de manutenção i', c: 'Preço c' }
  return (
    <section className="cartao">
      <h2>Sensibilidade</h2>
      <div className="grade-2">
        <div>
          <h3>Elasticidades de Q* (exatas, via SymPy)</h3>
          <p className="dica">Se o parâmetro sobe 1%, o lote ideal muda aproximadamente…</p>
          <table className="tabela compacta">
            <tbody>
              {Object.entries(s.elasticidades).map(([k, e]) => (
                <tr key={k}><td>{rotulo[k]}</td><td><Tex>{`\\varepsilon = ${e > 0 ? '' : '-'}\\tfrac{1}{2}`}</Tex></td><td>{e > 0 ? '+' : ''}{num(e, 1)}%</td></tr>
              ))}
            </tbody>
          </table>
          <p className="nota">
            Robustez: para custo variável no máximo 5% acima do mínimo, o lote pode ficar entre{' '}
            <b>{num(s.banda_5_por_cento[0], 0)}</b> e <b>{num(s.banda_5_por_cento[1], 0)} {u}</b>{' '}
            (curva achatada perto do ótimo: <Tex>{'\\tfrac{C_v(Q)}{C_v(Q^*)}=\\tfrac12\\left(\\tfrac{Q}{Q^*}+\\tfrac{Q^*}{Q}\\right)'}</Tex>).
          </p>
        </div>
        <div>
          <h3>E se eu errar o lote?</h3>
          <table className="tabela compacta">
            <thead><tr><th>Desvio</th><th>Lote</th><th>Custo anual</th><th>Aumento</th></tr></thead>
            <tbody>
              {s.desvios.map((d) => (
                <tr key={d.desvio}>
                  <td>{d.desvio > 0 ? '+' : ''}{num(d.desvio * 100, 0)}%</td>
                  <td>{num(d.lote, 0)}</td>
                  <td>{brl(d.custo_total)}</td>
                  <td>{d.aumento_percentual == null ? 'inviável' : pct(d.aumento_percentual, 2)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
      <h3>Cenários: parâmetro ±20% (re-otimizado)</h3>
      <div className="tabela-rolagem">
        <table className="tabela compacta">
          <thead><tr><th>Parâmetro</th><th>Variação</th><th>Novo lote</th><th>Preço</th><th>Custo anual</th></tr></thead>
          <tbody>
            {s.cenarios.map((c, k) => (
              <tr key={k}>
                <td>{c.parametro}</td>
                <td>{c.variacao > 0 ? '+' : ''}{num(c.variacao * 100, 0)}%</td>
                {c.erro ? <td colSpan="3">{c.erro}</td> : <>
                  <td>{num(c.lote, 1)} {u}</td><td>{brl(c.preco_unitario)}</td><td>{brl(c.custo_total)}</td>
                </>}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  )
}

export default function Resultado({ r, unidade }) {
  const rec = r.recomendacao
  const comp = r.comparacao_lote_atual
  const u = unidade || 'un'
  return (
    <div className="resultado">
      <section className="cartao recomendacao">
        <p className="sobretitulo">Recomendação</p>
        <h2 className="manchete">
          Peça <b>{num(rec.lote, rec.lote % 1 === 0 ? 0 : 1)} {u}</b> por vez, a cada{' '}
          <b>{num(rec.intervalo_entre_pedidos_dias, 0)} dias</b>
        </h2>
        <p className="sub">
          Faça o pedido quando o estoque chegar a {num(rec.ponto_de_pedido, 0)} {u} (ponto de pedido).
        </p>
        <div className="indicadores">
          <Indicador titulo="Custo anual total" valor={brl(rec.custo_total)}
            detalhe={`compra ${brl(rec.custo_aquisicao, 0)} · pedidos ${brl(rec.custo_pedidos, 0)} · estoque ${brl(rec.custo_estocagem, 0)}`} />
          <Indicador titulo="Preço pago" valor={`${brl(rec.preco_unitario)}/${u}`} detalhe={`faixa ${r.faixa_escolhida}`} />
          <Indicador titulo="Pedidos por ano" valor={num(rec.pedidos_por_ano, 1)} detalhe={`estoque médio ${num(rec.estoque_medio, 0)} ${u}`} />
          {comp && (
            <Indicador destaque titulo="Economia vs. hoje" valor={brl(comp.economia_anual)}
              detalhe={`${pct(comp.economia_percentual)} a menos que comprar ${num(comp.lote, 0)} ${u} (${num(comp.pedidos_por_ano, 0)} pedidos/ano)`} />
          )}
        </div>
        <GraficoCusto resultado={r} unidade={u} />
      </section>
      <ComoFoiEscolhida r={r} u={u} />
      <Sensibilidade r={r} u={u} />
    </div>
  )
}
