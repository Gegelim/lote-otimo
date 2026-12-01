import { useState } from 'react'

export const EXEMPLO_ROSA = {
  nome_persona: 'Rosa Tavares',
  item: 'Polpa de açaí congelada',
  unidade: 'kg',
  descricao: 'Sorveteria de bairro em Belém; compra polpa de cooperativa com desconto por volume.',
  demanda_anual: 9600,
  custo_pedido: 220,
  taxa_manutencao: 30,
  faixas_preco: [
    { quantidade_minima: 0, preco_unitario: 12.8 },
    { quantidade_minima: 500, preco_unitario: 11.5 },
    { quantidade_minima: 1000, preco_unitario: 10.5 },
  ],
  lote_minimo: 0,
  capacidade_maxima: 1200,
  validade_dias: 180,
  prazo_entrega_dias: 3,
  lote_atual: 185,
  lote_inteiro: false,
}

const VAZIO = {
  ...EXEMPLO_ROSA,
  nome_persona: '', item: '', descricao: '', demanda_anual: '', custo_pedido: '', taxa_manutencao: '',
  faixas_preco: [{ quantidade_minima: 0, preco_unitario: '' }],
  capacidade_maxima: '', validade_dias: '', prazo_entrega_dias: '', lote_atual: '',
}

const numOuNulo = (v) => (v === '' || v == null ? null : Number(String(v).replace(',', '.')))

// Converte o estado do formulário para o formato da API (taxa em fração).
export function paraApi(f) {
  return {
    nome_persona: f.nome_persona || 'Cliente',
    item: f.item || 'Item',
    unidade: f.unidade || 'un',
    descricao: f.descricao || '',
    demanda_anual: numOuNulo(f.demanda_anual),
    custo_pedido: numOuNulo(f.custo_pedido),
    taxa_manutencao: numOuNulo(f.taxa_manutencao) == null ? null : numOuNulo(f.taxa_manutencao) / 100,
    faixas_preco: f.faixas_preco.map((x) => ({
      quantidade_minima: numOuNulo(x.quantidade_minima) ?? 0,
      preco_unitario: numOuNulo(x.preco_unitario),
    })),
    lote_minimo: numOuNulo(f.lote_minimo) ?? 0,
    capacidade_maxima: numOuNulo(f.capacidade_maxima),
    validade_dias: numOuNulo(f.validade_dias),
    prazo_entrega_dias: numOuNulo(f.prazo_entrega_dias) ?? 0,
    lote_atual: numOuNulo(f.lote_atual),
    lote_inteiro: !!f.lote_inteiro,
    salvar: true,
  }
}

export function daApi(e) {
  return { ...e, taxa_manutencao: Math.round(e.taxa_manutencao * 100 * 1e6) / 1e6 }
}

function Campo({ rotulo, dica, erro, children }) {
  return (
    <label className={'campo' + (erro ? ' com-erro' : '')}>
      <span className="rotulo">{rotulo}</span>
      {children}
      {erro ? <span className="msg-erro">{erro}</span> : dica && <span className="dica">{dica}</span>}
    </label>
  )
}

export default function Formulario({ valores, setValores, onCalcular, carregando, errosCampo = {} }) {
  const [aberto, setAberto] = useState(true)
  const f = valores
  const set = (k) => (ev) => setValores({ ...f, [k]: ev.target.type === 'checkbox' ? ev.target.checked : ev.target.value })
  const setFaixa = (idx, k) => (ev) => {
    const faixas = f.faixas_preco.map((x, j) => (j === idx ? { ...x, [k]: ev.target.value } : x))
    setValores({ ...f, faixas_preco: faixas })
  }
  const erro = (campo) => errosCampo[campo]
  const u = f.unidade || 'un'

  return (
    <form className="cartao formulario" onSubmit={(e) => { e.preventDefault(); onCalcular() }}>
      <div className="cartao-topo">
        <h2>Dados do seu estoque</h2>
        <div className="acoes-topo">
          <button type="button" className="btn-sec" onClick={() => setValores(EXEMPLO_ROSA)}>Carregar exemplo da Rosa</button>
          <button type="button" className="btn-sec" onClick={() => setValores(VAZIO)}>Limpar</button>
          <button type="button" className="btn-link" onClick={() => setAberto(!aberto)}>{aberto ? 'Recolher' : 'Expandir'}</button>
        </div>
      </div>

      {aberto && (
        <>
          <div className="grade-3">
            <Campo rotulo="Quem está usando" erro={erro('nome_persona')}>
              <input value={f.nome_persona} onChange={set('nome_persona')} placeholder="Ex.: Rosa Tavares" />
            </Campo>
            <Campo rotulo="Item comprado" erro={erro('item')}>
              <input value={f.item} onChange={set('item')} placeholder="Ex.: polpa de açaí" />
            </Campo>
            <Campo rotulo="Unidade" erro={erro('unidade')}>
              <input value={f.unidade} onChange={set('unidade')} placeholder="kg, un, cx…" />
            </Campo>
          </div>

          <h3>Custos e demanda</h3>
          <div className="grade-3">
            <Campo rotulo={`Demanda anual D (${u}/ano)`} dica="Quanto você consome em um ano" erro={erro('demanda_anual')}>
              <input inputMode="decimal" value={f.demanda_anual} onChange={set('demanda_anual')} required />
            </Campo>
            <Campo rotulo="Custo por pedido S (R$)" dica="Frete + tempo para fazer o pedido" erro={erro('custo_pedido')}>
              <input inputMode="decimal" value={f.custo_pedido} onChange={set('custo_pedido')} required />
            </Campo>
            <Campo rotulo="Taxa de manutenção i (% ao ano)" dica="Capital parado + energia + perdas" erro={erro('taxa_manutencao')}>
              <input inputMode="decimal" value={f.taxa_manutencao} onChange={set('taxa_manutencao')} required />
            </Campo>
          </div>

          <h3>Tabela de preços do fornecedor</h3>
          <p className="dica">Desconto em todas as unidades: o preço da faixa vale para o lote inteiro.</p>
          {erro('faixas_preco') && <p className="msg-erro">{erro('faixas_preco')}</p>}
          <table className="faixas">
            <thead><tr><th>A partir de ({u})</th><th>Preço (R$/{u})</th><th /></tr></thead>
            <tbody>
              {f.faixas_preco.map((x, idx) => (
                <tr key={idx}>
                  <td><input inputMode="decimal" value={x.quantidade_minima} onChange={setFaixa(idx, 'quantidade_minima')} /></td>
                  <td><input inputMode="decimal" value={x.preco_unitario} onChange={setFaixa(idx, 'preco_unitario')} required /></td>
                  <td>
                    {f.faixas_preco.length > 1 && (
                      <button type="button" className="btn-link" aria-label="Remover faixa"
                        onClick={() => setValores({ ...f, faixas_preco: f.faixas_preco.filter((_, j) => j !== idx) })}>remover</button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <button type="button" className="btn-sec pequeno"
            onClick={() => setValores({ ...f, faixas_preco: [...f.faixas_preco, { quantidade_minima: '', preco_unitario: '' }] })}>
            + adicionar faixa
          </button>

          <h3>Restrições e situação atual (opcionais)</h3>
          <div className="grade-3">
            <Campo rotulo={`Pedido mínimo (${u})`} erro={erro('lote_minimo')}>
              <input inputMode="decimal" value={f.lote_minimo} onChange={set('lote_minimo')} />
            </Campo>
            <Campo rotulo={`Capacidade de armazenagem (${u})`} dica="Ex.: espaço no freezer" erro={erro('capacidade_maxima')}>
              <input inputMode="decimal" value={f.capacidade_maxima ?? ''} onChange={set('capacidade_maxima')} />
            </Campo>
            <Campo rotulo="Validade em estoque (dias)" dica="Limita Q ≤ D·validade/365" erro={erro('validade_dias')}>
              <input inputMode="decimal" value={f.validade_dias ?? ''} onChange={set('validade_dias')} />
            </Campo>
            <Campo rotulo="Prazo de entrega (dias)" dica="Para calcular o ponto de pedido" erro={erro('prazo_entrega_dias')}>
              <input inputMode="decimal" value={f.prazo_entrega_dias} onChange={set('prazo_entrega_dias')} />
            </Campo>
            <Campo rotulo={`Lote que você compra hoje (${u})`} dica="Para medir a economia" erro={erro('lote_atual')}>
              <input inputMode="decimal" value={f.lote_atual ?? ''} onChange={set('lote_atual')} />
            </Campo>
            <label className="campo check">
              <input type="checkbox" checked={!!f.lote_inteiro} onChange={set('lote_inteiro')} />
              <span>Lote em número inteiro de unidades</span>
            </label>
          </div>
        </>
      )}

      <div className="rodape-form">
        <button className="btn-principal" disabled={carregando}>
          {carregando ? 'Calculando…' : 'Calcular lote ótimo'}
        </button>
      </div>
    </form>
  )
}
