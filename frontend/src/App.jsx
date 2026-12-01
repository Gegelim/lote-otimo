import { useState } from 'react'
import { api } from './api'
import Formulario, { EXEMPLO_ROSA, daApi, paraApi } from './components/Formulario'
import Historico from './components/Historico'
import Resultado from './components/Resultado'
import Validacao from './components/Validacao'

const ABAS = [
  { id: 'calcular', rotulo: 'Calcular' },
  { id: 'validacao', rotulo: 'Validação com dados reais' },
  { id: 'historico', rotulo: 'Histórico e dados' },
]

function CartaoPersona() {
  return (
    <aside className="persona">
      <div className="avatar" aria-hidden="true">RT</div>
      <div>
        <p className="sobretitulo">Persona</p>
        <h3>Rosa Tavares, 41 — dona de uma sorveteria de bairro em Belém</h3>
        <p>
          Compra polpa de açaí congelada de uma cooperativa toda semana, “para não lotar o freezer”.
          Paga frete refrigerado a cada entrega e nunca aproveita o desconto por volume. <b>Dor:</b> não sabe
          se compensa comprar mais de uma vez. <b>Sucesso:</b> reduzir o custo anual da polpa sem estourar
          o freezer (1.200 kg) nem a validade.
        </p>
      </div>
    </aside>
  )
}

export default function App() {
  const [aba, setAba] = useState('calcular')
  const [valores, setValores] = useState(EXEMPLO_ROSA)
  const [resultado, setResultado] = useState(null)
  const [unidade, setUnidade] = useState('kg')
  const [carregando, setCarregando] = useState(false)
  const [erro, setErro] = useState(null)
  const [errosCampo, setErrosCampo] = useState({})
  const [versao, setVersao] = useState(0)

  const calcular = async () => {
    setCarregando(true); setErro(null); setErrosCampo({})
    try {
      const r = await api.otimizar(paraApi(valores))
      setResultado(r); setUnidade(valores.unidade || 'un'); setVersao((v) => v + 1)
      setTimeout(() => document.getElementById('resultado')?.scrollIntoView({ behavior: 'smooth' }), 50)
    } catch (e) {
      setErro(e.erro || 'Erro desconhecido.')
      const porCampo = {}
      for (const d of e.detalhes || []) {
        const raiz = d.campo.split('.')[0] || 'faixas_preco'
        porCampo[raiz] = d.mensagem
      }
      setErrosCampo(porCampo)
    } finally {
      setCarregando(false)
    }
  }

  const abrir = async (id) => {
    try {
      const c = await api.obter(id)
      setValores(daApi(c.entrada)); setResultado(c.resultado); setUnidade(c.entrada.unidade); setAba('calcular')
      window.scrollTo({ top: 0, behavior: 'smooth' })
    } catch (e) { setErro(e.erro) }
  }

  return (
    <div className="app">
      <header className="cabecalho">
        <div>
          <h1>Lote Ótimo</h1>
          <p>Quanto comprar de cada vez para gastar menos no ano — com a matemática à mostra.</p>
        </div>
        <nav className="abas" role="tablist">
          {ABAS.map((a) => (
            <button key={a.id} role="tab" aria-selected={aba === a.id}
              className={aba === a.id ? 'ativa' : ''} onClick={() => setAba(a.id)}>{a.rotulo}</button>
          ))}
        </nav>
      </header>

      <main>
        {aba === 'calcular' && (
          <>
            <CartaoPersona />
            <Formulario valores={valores} setValores={setValores} onCalcular={calcular}
              carregando={carregando} errosCampo={errosCampo} />
            {erro && <p className="alerta erro" role="alert">{erro}</p>}
            <div id="resultado">{resultado && <Resultado r={resultado} unidade={unidade} />}</div>
          </>
        )}
        {aba === 'validacao' && <Validacao />}
        {aba === 'historico' && <Historico onAbrir={abrir} versao={versao} />}
      </main>

      <footer className="rodape">
        Projeto 2º bimestre · Resolução Diferencial de Problemas · CESUPA · Arthur Angelim Menezes Cardoso e Felipe Menezes Alho
      </footer>
    </div>
  )
}
