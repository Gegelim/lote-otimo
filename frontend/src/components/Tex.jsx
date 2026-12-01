import katex from 'katex'

export default function Tex({ children, bloco = false }) {
  const html = katex.renderToString(String(children), { displayMode: bloco, throwOnError: false })
  return <span className={bloco ? 'tex-bloco' : 'tex'} dangerouslySetInnerHTML={{ __html: html }} />
}
