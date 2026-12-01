import { useEffect, useRef, useState } from 'react'
import { api } from '../api'
import { brl, num } from '../formato'

export default function Historico({ onAbrir, versao }) {
  const [lista, setLista] = useState([])
  const [msg, setMsg] = useState(null)
  const arquivo = useRef(null)

  const carregar = () => api.listar().then(setLista).catch((e) => setMsg({ tipo: 'erro', texto: e.erro }))
  useEffect(() => { carregar() }, [versao])

  const excluir = async (id) => {
    if (!confirm(`Excluir o cenário #${id}?`)) return
    try { await api.excluir(id); carregar() } catch (e) { setMsg({ tipo: 'erro', texto: e.erro }) }
  }

  const importar = async (ev) => {
    const f = ev.target.files?.[0]
    ev.target.value = ''
    if (!f) return
    try {
      const pacote = JSON.parse(await f.text())
      const r = await api.importar(Array.isArray(pacote) ? { cenarios: pacote } : pacote)
      setMsg({ tipo: r.falhas.length ? 'aviso' : 'ok',
        texto: `${r.importados} cenário(s) importado(s)` + (r.falhas.length ? `; ${r.falhas.length} com erro: ${r.falhas.map((x) => `#${x.posicao} ${x.erro}`).join('; ')}` : '.') })
      carregar()
    } catch (e) {
      setMsg({ tipo: 'erro', texto: e instanceof SyntaxError ? 'Arquivo não é um JSON válido.' : (e.erro || 'Falha ao importar.') })
    }
  }

  return (
    <section className="cartao">
      <div className="cartao-topo">
        <h2>Cenários salvos</h2>
        <div className="acoes-topo">
          <a className="btn-sec" href={api.urlExportar('json')} download>Exportar JSON</a>
          <a className="btn-sec" href={api.urlExportar('csv')} download>Exportar CSV</a>
          <button className="btn-sec" onClick={() => arquivo.current.click()}>Importar JSON</button>
          <input ref={arquivo} type="file" accept="application/json,.json" hidden onChange={importar} />
        </div>
      </div>
      {msg && <p className={'alerta ' + msg.tipo}>{msg.texto}</p>}
      {lista.length === 0 ? (
        <p className="vazio">Nenhum cenário salvo ainda. Cada cálculo é gravado automaticamente no banco SQLite.</p>
      ) : (
        <div className="tabela-rolagem">
          <table className="tabela">
            <thead><tr><th>#</th><th>Data</th><th>Persona</th><th>Item</th><th>Lote ótimo</th><th>Custo anual</th><th>Economia</th><th /></tr></thead>
            <tbody>
              {lista.map((c) => (
                <tr key={c.id}>
                  <td>{c.id}</td>
                  <td>{new Date(c.criado_em).toLocaleString('pt-BR')}</td>
                  <td>{c.nome_persona}</td>
                  <td>{c.item}</td>
                  <td>{num(c.lote_otimo, 2)}</td>
                  <td>{brl(c.custo_otimo)}</td>
                  <td>{c.economia_anual == null ? '—' : brl(c.economia_anual)}</td>
                  <td className="acoes-linha">
                    <button className="btn-link" onClick={() => onAbrir(c.id)}>abrir</button>
                    <button className="btn-link perigo" onClick={() => excluir(c.id)}>excluir</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  )
}
