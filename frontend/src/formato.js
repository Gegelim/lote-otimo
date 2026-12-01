const nf = (casas) => new Intl.NumberFormat('pt-BR', { minimumFractionDigits: casas, maximumFractionDigits: casas })
export const num = (x, casas = 2) => (x == null || Number.isNaN(x) ? '—' : nf(casas).format(x))
export const brl = (x, casas = 2) => (x == null ? '—' : 'R$ ' + num(x, casas))
export const pct = (x, casas = 1) => (x == null ? '—' : num(x, casas) + '%')
