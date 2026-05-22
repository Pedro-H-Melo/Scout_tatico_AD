import { useState, useEffect } from 'react'
import { X, GitCompareArrows, ArrowRight, Minus } from 'lucide-react'
 
const ZONA_ORDEM = [
  ['Ataque Esquerdo',  'Ataque Centro',  'Ataque Direito'],
  ['Meio Esquerdo',    'Meio Centro',    'Meio Direito'],
  ['Defesa Esquerda',  'Defesa Centro',  'Defesa Direita'],
]
 
const COR_A = '#FF6B6B'
const COR_A_RGB = '255, 107, 107'
const COR_B = '#40C4FF'
const COR_B_RGB = '64, 196, 255'
 
export default function Comparacao({ jogos, onClose }) {
  const [jogoA, setJogoA] = useState(null)
  const [jogoB, setJogoB] = useState(null)
  const [idA, setIdA] = useState('')
  const [idB, setIdB] = useState('')
 
  useEffect(() => {
    if (idA) fetch('/api/jogo/' + idA).then(r => r.json()).then(setJogoA)
    else setJogoA(null)
  }, [idA])
 
  useEffect(() => {
    if (idB) fetch('/api/jogo/' + idB).then(r => r.json()).then(setJogoB)
    else setJogoB(null)
  }, [idB])
 
  return (
    <div className="fixed inset-0 bg-black/80 backdrop-blur-sm z-50 flex items-start justify-center p-4 overflow-y-auto animate-fade-in" onClick={onClose}>
      <div className="card max-w-6xl w-full my-8 animate-slide-up" onClick={(e) => e.stopPropagation()}>
        <div className="sticky top-0 bg-bg-2/95 backdrop-blur border-b border-border px-6 py-4 flex items-center justify-between rounded-t-xl z-10">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 bg-gradient-to-br from-purple-brand to-blue-neon rounded-xl flex items-center justify-center">
              <GitCompareArrows className="w-5 h-5 text-white" />
            </div>
            <div>
              <h2 className="text-xl font-bold">Comparar Jogos</h2>
              <p className="text-xs text-gray-500">Selecione dois jogos para análise lado a lado</p>
            </div>
          </div>
          <button onClick={onClose} className="w-9 h-9 rounded-lg border border-border hover:border-red-brand hover:text-red-brand text-gray-400 transition-colors flex items-center justify-center">
            <X className="w-4 h-4" />
          </button>
        </div>
 
        <div className="p-6">
          <div className="grid grid-cols-2 gap-4 mb-6">
            <SelectorJogo titulo="Jogo A" jogos={jogos} valor={idA} onChange={setIdA} cor={COR_A} />
            <SelectorJogo titulo="Jogo B" jogos={jogos} valor={idB} onChange={setIdB} cor={COR_B} />
          </div>
 
          {!jogoA || !jogoB ? (
            <div className="text-center py-20 text-gray-500 text-sm">
              <GitCompareArrows className="w-12 h-12 mx-auto mb-3 opacity-30" />
              Selecione dois jogos acima para começar a comparação
            </div>
          ) : (
            <div className="space-y-6 animate-fade-in">
              <ComparacaoStats jogoA={jogoA} jogoB={jogoB} />
              <ComparacaoZonas jogoA={jogoA} jogoB={jogoB} />
              <ComparacaoListas jogoA={jogoA} jogoB={jogoB} />
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
 
function SelectorJogo({ titulo, jogos, valor, onChange, cor }) {
  return (
    <div className="card p-4 border-l-4" style={{ borderLeftColor: cor }}>
      <div className="text-[10px] uppercase tracking-widest text-gray-500 mb-2">{titulo}</div>
      <select
        value={valor}
        onChange={(e) => onChange(e.target.value)}
        className="w-full bg-bg-3 border border-border rounded-lg px-3 py-2 text-sm outline-none focus:border-border-light"
      >
        <option value="">Selecione um jogo...</option>
        {jogos.map(j => (
          <option key={j.id} value={j.id}>{j.adversario} — {j.data}</option>
        ))}
      </select>
    </div>
  )
}
 
function ComparacaoStats({ jogoA, jogoB }) {
  const stats = [
    { label: 'Adversário',   a: jogoA.adversario,    b: jogoB.adversario   },
    { label: 'Data',         a: jogoA.data,           b: jogoB.data           },
    { label: 'Formação',     a: jogoA.formacao,       b: jogoB.formacao       },
    { label: 'Posse (%)',    a: jogoA.posse_adv,      b: jogoB.posse_adv,      numeric: true },
    { label: 'Zona Pressão', a: jogoA.zona_pressao,   b: jogoB.zona_pressao   },
    { label: 'Zona Fraca',   a: jogoA.zona_fraca,     b: jogoB.zona_fraca     },
    { label: 'Estilo',       a: jogoA.estilo,         b: jogoB.estilo         },
  ]
 
  return (
    <div>
      <h3 className="text-sm font-bold uppercase tracking-wider text-gray-300 mb-3">📊 Comparação Geral</h3>
      <div className="card overflow-hidden">
        <div className="grid grid-cols-[1fr_2fr_auto_2fr] gap-px bg-border">
          <div className="bg-bg-3 p-3 text-[10px] text-gray-500 uppercase tracking-widest">Métrica</div>
          <div className="p-3 text-xs font-bold text-center uppercase tracking-wider" style={{ background: 'rgba(' + COR_A_RGB + ', 0.1)', color: COR_A }}>Jogo A</div>
          <div className="bg-bg-3 p-3 w-10"></div>
          <div className="p-3 text-xs font-bold text-center uppercase tracking-wider" style={{ background: 'rgba(' + COR_B_RGB + ', 0.1)', color: COR_B }}>Jogo B</div>
 
          {stats.map((s, i) => {
            let icone = <Minus className="w-3 h-3 text-gray-600" />
            if (s.numeric && s.a !== s.b) {
              icone = s.a > s.b
                ? <ArrowRight className="w-3 h-3 text-green-brand rotate-180" />
                : <ArrowRight className="w-3 h-3 text-green-brand" />
            }
            return (
              <div key={i} className="contents">
                <div className="bg-bg-2 p-3 text-xs text-gray-400 font-medium">{s.label}</div>
                <div className="bg-bg-2 p-3 text-sm text-white text-center font-bold">{s.a ?? '—'}</div>
                <div className="bg-bg-2 p-3 flex items-center justify-center">{icone}</div>
                <div className="bg-bg-2 p-3 text-sm text-white text-center font-bold">{s.b ?? '—'}</div>
              </div>
            )
          })}
        </div>
      </div>
    </div>
  )
}
 
function ComparacaoZonas({ jogoA, jogoB }) {
  const presA = jogoA.relatorio?.pressao_por_zona || {}
  const presB = jogoB.relatorio?.pressao_por_zona || {}
  const maxA = Math.max(...Object.values(presA), 1)
  const maxB = Math.max(...Object.values(presB), 1)
 
  if (!Object.keys(presA).length || !Object.keys(presB).length) return null
 
  return (
    <div>
      <h3 className="text-sm font-bold uppercase tracking-wider text-gray-300 mb-3">🗺️ Mapas de Pressão</h3>
      <div className="grid grid-cols-2 gap-4">
        <MapaZonas titulo="Jogo A" pressao={presA} max={maxA} cor={COR_A} corRGB={COR_A_RGB} />
        <MapaZonas titulo="Jogo B" pressao={presB} max={maxB} cor={COR_B} corRGB={COR_B_RGB} />
      </div>
    </div>
  )
}
 
function MapaZonas({ titulo, pressao, max, cor, corRGB }) {
  return (
    <div className="card p-4 border-l-4" style={{ borderLeftColor: cor }}>
      <div className="text-xs font-bold uppercase tracking-wider mb-3 text-center" style={{ color: cor }}>{titulo}</div>
      <div className="grid grid-cols-3 gap-1.5 bg-bg-3 rounded-lg p-2 border border-border">
        {ZONA_ORDEM.flat().map(zona => {
          const val = pressao[zona] || 0
          const intensidade = val / max
          return (
            <div
              key={zona}
              className="aspect-square rounded-lg flex flex-col items-center justify-center p-2 border border-border"
              style={{
                background: 'rgba(' + corRGB + ', ' + (intensidade * 0.6 + 0.05) + ')',
              }}
            >
              <div className="text-[9px] text-gray-400 text-center leading-tight">
                {zona.replace('Ataque', 'Atq').replace('Defesa', 'Def').replace('Esquerd', 'E').replace('Direit', 'D').replace('Centro', 'C')}
              </div>
              <div className="text-base font-bold mt-1">{Math.round(val)}</div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
 
function ComparacaoListas({ jogoA, jogoB }) {
  const fA = jogoA.relatorio?.pontos_fracos    || []
  const fB = jogoB.relatorio?.pontos_fracos    || []
  const sA = jogoA.relatorio?.sugestoes_taticas || []
  const sB = jogoB.relatorio?.sugestoes_taticas || []
 
  return (
    <div className="grid md:grid-cols-2 gap-4">
      <ListaComparacao titulo="⚠️ Pontos Fracos — Jogo A" itens={fA} cor={COR_A} />
      <ListaComparacao titulo="⚠️ Pontos Fracos — Jogo B" itens={fB} cor={COR_B} />
      <ListaComparacao titulo="✅ Sugestões — Jogo A"      itens={sA} cor={COR_A} />
      <ListaComparacao titulo="✅ Sugestões — Jogo B"      itens={sB} cor={COR_B} />
    </div>
  )
}
 
function ListaComparacao({ titulo, itens, cor }) {
  return (
    <div className="card p-4 border-l-4" style={{ borderLeftColor: cor }}>
      <div className="text-xs font-bold text-gray-300 mb-3 uppercase tracking-wider">{titulo}</div>
      {itens.length === 0 ? (
        <p className="text-xs text-gray-600 italic">Nenhum item</p>
      ) : (
        <ul className="space-y-1.5">
          {itens.map((item, i) => (
            <li key={i} className="text-xs text-gray-400 leading-relaxed">• {item}</li>
          ))}
        </ul>
      )}
    </div>
  )
}