// Cliente HTTP do back end. Em dev o Vite faz proxy de /api para :8000.
const BASE = import.meta.env.VITE_API_URL || ''

async function chamar(caminho, opcoes = {}) {
  let resp
  try {
    resp = await fetch(BASE + caminho, {
      headers: { 'Content-Type': 'application/json' },
      ...opcoes,
    })
  } catch {
    throw { erro: 'Não foi possível conectar ao servidor. O back end está rodando na porta 8000?' }
  }
  const tipo = resp.headers.get('content-type') || ''
  const corpo = tipo.includes('application/json') ? await resp.json() : await resp.text()
  if (!resp.ok) throw typeof corpo === 'object' ? corpo : { erro: corpo }
  return corpo
}

export const api = {
  otimizar: (entrada) => chamar('/api/otimizar', { method: 'POST', body: JSON.stringify(entrada) }),
  modelo: () => chamar('/api/modelo'),
  validacao: () => chamar('/api/validacao'),
  listar: () => chamar('/api/cenarios'),
  obter: (id) => chamar(`/api/cenarios/${id}`),
  excluir: (id) => chamar(`/api/cenarios/${id}`, { method: 'DELETE' }),
  importar: (pacote) => chamar('/api/importar', { method: 'POST', body: JSON.stringify(pacote) }),
  urlExportar: (formato) => `${BASE}/api/exportar?formato=${formato}`,
}
