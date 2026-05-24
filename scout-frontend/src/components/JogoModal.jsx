import { X, FileText } from 'lucide-react'
import Heatmap   from './Heatmap'
import Timeline  from './Timeline'
import Formacao  from './Formacao'

const ZONA_ORDEM = [
  ['Ataque Esquerdo',  'Ataque Centro',  'Ataque Direito'],
  ['Meio Esquerdo',    'Meio Centro',    'Meio Direito'],
  ['Defesa Esquerda',  'Defesa Centro',  'Defesa Direita'],
]

export default function JogoModal({ jogo, onClose }) {
  if (!jogo) return null
  const rel  = jogo.relatorio || {}
  const adv  = rel.adversario  || {}
  const pres = rel.pressao_por_zona || {}
  const maxVal = Math.max(...Object.values(pres), 1)

  return (
    <div className="fixed inset-0 bg-black/80 backdrop-blur-sm z-50 flex items-center justify-center p-4 animate-fade-in" onClick={onClose}>
      <div className="card max-w-4xl w-full max-h-[90vh] overflow-y-auto animate-slide-up" onClick={(e) => e.stopPropagation()}>
        <div className="sticky top-0 bg-bg-2/95 backdrop-blur border-b border-border px-6 py-4 flex items-center justify-between">
          <div>
            <h2 className="text-2xl font-bold">{jogo.adversario}</h2>
            <p className="text-xs text-gray-500 mt-0.5">{jogo.data}</p>
          </div>
          <div className="flex items-center gap-2">
            <a
              href={`/api/exportar_pdf/${jogo.id}`}
              target="_blank"
              rel="noreferrer"
              className="bg-gold/10 hover:bg-gold/20 border border-gold/30 text-gold rounded-lg px-3 py-2 text-sm font-semibold transition-colors flex items-center gap-2"
            >
              <FileText className="w-4 h-4" />
              Baixar PDF
            </a>
            <button onClick={onClose} className="w-9 h-9 rounded-lg border border-border hover:border-red-brand hover:text-red-brand text-gray-400 transition-colors flex items-center justify-center">
              <X className="w-4 h-4" />
            </button>
          </div>
        </div>

        <div className="p-6 space-y-6">
          {/* Stats principais */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            <StatBox label="Formação"     value={jogo.formacao}     color="red-brand" />
            <StatBox label="Posse"        value={`${jogo.posse_adv}%`} color="blue-neon" />
            <StatBox label="Zona Pressão" value={jogo.zona_pressao}  color="green-brand" />
            <StatBox label="Estilo"       value={jogo.estilo}        color="gold" small />
          </div>

          {/* Formação detalhada (foto + SVG) */}
          <Formacao jogoId={jogo.id} formacaoPrincipal={jogo.formacao} />

          {/* Pressão por zona */}
          {Object.keys(pres).length > 0 && (
            <div>
              <h3 className="text-sm font-bold text-gray-300 uppercase tracking-wider mb-3">Mapa de Pressão</h3>
              <div className="grid grid-cols-3 gap-1.5 bg-bg-3 rounded-xl p-3 border border-border">
                {ZONA_ORDEM.flat().map(zona => {
                  const val = pres[zona] || 0
                  const intensidade = val / maxVal
                  return (
                    <div
                      key={zona}
                      className="aspect-square rounded-lg flex flex-col items-center justify-center p-2 border border-border"
                      style={{
                        background: `rgba(255, 107, 107, ${intensidade * 0.5 + 0.05})`,
                      }}
                    >
                      <div className="text-[10px] text-gray-400 text-center leading-tight">{zona}</div>
                      <div className="text-xl font-bold mt-1">{Math.round(val)}</div>
                    </div>
                  )
                })}
              </div>
            </div>
          )}

          {/* Heatmap */}
          <Heatmap jogoId={jogo.id} />

          {/* Timeline */}
          <Timeline jogo={jogo} />

          {/* Pontos fracos */}
          {rel.pontos_fracos?.length > 0 && (
            <div>
              <h3 className="text-sm font-bold text-red-brand uppercase tracking-wider mb-3">⚠️ Pontos Fracos</h3>
              <ul className="space-y-2">
                {rel.pontos_fracos.map((p, i) => (
                  <li key={i} className="card p-3 text-sm text-gray-300 border-l-4 border-l-red-brand">{p}</li>
                ))}
              </ul>
            </div>
          )}

          {/* Sugestões */}
          {rel.sugestoes_taticas?.length > 0 && (
            <div>
              <h3 className="text-sm font-bold text-green-brand uppercase tracking-wider mb-3">✅ Sugestões Táticas</h3>
              <ul className="space-y-2">
                {rel.sugestoes_taticas.map((s, i) => (
                  <li key={i} className="card p-3 text-sm text-gray-300 border-l-4 border-l-green-brand">{s}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

function StatBox({ label, value, color, small }) {
  return (
    <div className="card p-4">
      <div className="text-[10px] uppercase tracking-widest text-gray-500 mb-1">{label}</div>
      <div className={`font-bold text-${color} ${small ? 'text-base' : 'text-2xl'}`}>{value}</div>
    </div>
  )
}