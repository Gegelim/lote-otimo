import { useState } from 'react'
import { brl, num } from '../formato'

const W = 720, H = 320, M = { t: 18, r: 20, b: 46, l: 78 }

// Curva do custo anual total C(Q), por partes (uma cor por faixa de preço).
export default function GraficoCusto({ resultado, unidade }) {
  const [hover, setHover] = useState(null)
  const pts = resultado.curva
  if (!pts?.length) return null
  const rec = resultado.recomendacao
  const atual = resultado.comparacao_lote_atual

  const xs = pts.map((p) => p.lote)
  const ys = pts.map((p) => p.custo_total).concat(atual ? [atual.custo_total] : [])
  const x0 = Math.min(...xs), x1 = Math.max(...xs)
  const yMin = Math.min(...ys), yMax = Math.max(...ys)
  const pad = (yMax - yMin) * 0.08 || 1
  const y0 = yMin - pad, y1 = yMax + pad
  const sx = (x) => M.l + ((x - x0) / (x1 - x0)) * (W - M.l - M.r)
  const sy = (y) => H - M.b - ((y - y0) / (y1 - y0)) * (H - M.t - M.b)

  // segmentos contínuos por faixa de preço
  const segmentos = []
  for (const p of pts) {
    const ult = segmentos[segmentos.length - 1]
    if (!ult || ult.preco !== p.preco_unitario) segmentos.push({ preco: p.preco_unitario, pts: [p] })
    else ult.pts.push(p)
  }
  const precos = [...new Set(segmentos.map((s) => s.preco))].sort((a, b) => b - a)
  const cor = (preco) => ['var(--faixa-1)', 'var(--faixa-2)', 'var(--faixa-3)', 'var(--faixa-4)'][precos.indexOf(preco) % 4]

  const ticks = (a, b, n) => Array.from({ length: n + 1 }, (_, k) => a + ((b - a) * k) / n)

  const aoMover = (ev) => {
    const r = ev.currentTarget.getBoundingClientRect()
    const x = ((ev.clientX - r.left) / r.width) * W
    if (x < M.l || x > W - M.r) return setHover(null)
    const q = x0 + ((x - M.l) / (W - M.l - M.r)) * (x1 - x0)
    let melhor = pts[0]
    for (const p of pts) if (Math.abs(p.lote - q) < Math.abs(melhor.lote - q)) melhor = p
    setHover(melhor)
  }

  return (
    <figure className="grafico">
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Custo anual total em função do tamanho do lote"
        onMouseMove={aoMover} onMouseLeave={() => setHover(null)}>
        {ticks(y0, y1, 4).map((t) => (
          <g key={'y' + t}>
            <line x1={M.l} x2={W - M.r} y1={sy(t)} y2={sy(t)} className="grade" />
            <text x={M.l - 8} y={sy(t) + 4} textAnchor="end" className="eixo">{brl(t / 1000, 0)} mil</text>
          </g>
        ))}
        {ticks(x0, x1, 6).map((t) => (
          <text key={'x' + t} x={sx(t)} y={H - M.b + 18} textAnchor="middle" className="eixo">{num(t, 0)}</text>
        ))}
        <text x={(M.l + W - M.r) / 2} y={H - 6} textAnchor="middle" className="eixo-titulo">Tamanho do lote Q ({unidade})</text>

        {segmentos.map((s, k) => (
          <polyline key={k} fill="none" stroke={cor(s.preco)} strokeWidth="2.5"
            points={s.pts.map((p) => `${sx(p.lote)},${sy(p.custo_total)}`).join(' ')} />
        ))}

        {atual && atual.lote >= x0 && atual.lote <= x1 && (
          <g>
            <circle cx={sx(atual.lote)} cy={sy(atual.custo_total)} r="6" className="ponto-atual" />
            <text x={sx(atual.lote) + 9} y={sy(atual.custo_total) - 8} className="rotulo-ponto">hoje</text>
          </g>
        )}
        <line x1={sx(rec.lote)} x2={sx(rec.lote)} y1={M.t} y2={H - M.b} className="linha-otimo" />
        <circle cx={sx(rec.lote)} cy={sy(rec.custo_total)} r="7" className="ponto-otimo" />
        {(() => {
          const perto = sx(rec.lote) > W - M.r - 120
          return (
            <text x={sx(rec.lote) + (perto ? -12 : 10)} y={sy(rec.custo_total) - 14} textAnchor={perto ? 'end' : 'start'}
              className="rotulo-ponto forte">Q* = {num(rec.lote, 0)}</text>
          )
        })()}

        {hover && (
          <g pointerEvents="none">
            <line x1={sx(hover.lote)} x2={sx(hover.lote)} y1={M.t} y2={H - M.b} className="linha-hover" />
            <circle cx={sx(hover.lote)} cy={sy(hover.custo_total)} r="4" fill={cor(hover.preco_unitario)} />
          </g>
        )}
      </svg>
      <figcaption>
        <div className="legenda">
          {precos.map((p, k) => (
            <span key={p}><i style={{ background: cor(p) }} /> faixa a {brl(p)}/{unidade}</span>
          ))}
        </div>
        <div className="leitura">
          {hover
            ? <>Q = <b>{num(hover.lote, 1)} {unidade}</b> → custo anual <b>{brl(hover.custo_total)}</b> (preço {brl(hover.preco_unitario)})</>
            : 'Passe o mouse sobre o gráfico para ler os valores. Os saltos são as quebras de desconto.'}
        </div>
      </figcaption>
    </figure>
  )
}
