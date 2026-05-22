import { useEffect, useState } from 'react'
import { Clock, AlertCircle, Loader2 } from 'lucide-react'

// Paleta de cores por formação
const CORES = {
  '4-3-3':   '#FF6B6B',
  '4-4-2':   '#40C4FF',
  '4-2-3-1': '#00E676',
  '3-5-2':   '#FFB800',
  '3-4-3':   '#7C4DFF',
  '5-3-2':   '#FF80AB',
  '5-4-1':   '#80DEEA',
  '4-5-1':   '#FFAB91',
  '?':       '#37474F',
}

export default function Timeline({ jogo }) {
  const rel       = jogo?.relatorio || {}
  const timeline  = rel.timeline   || {}
  const formacoes = timeline.formacoes || []
  const fps       = timeline.fps          || 30
  const totalFr   = timeline.total_frames || 1

  if (!formacoes.length) {
    return (
      <div className="card p-6 text-center border-yellow-500/30">
        <AlertCircle className="w-8 h-8 text-yellow-500 mx-auto mb-2" />
        <p className="text-sm text-gray-400 mb-1">Timeline não disponível</p>
        <p className="text-xs text-gray-600">Processe um vídeo novo para gerar a timeline de formações.</p>
      </div>
    )
  }

  // Agrupa formações em blocos temporais (segmentos contínuos da mesma formação)
  const blocos = []
  let blocoAtual = { formacao: formacoes[0].formacao, frameIni: formacoes[0].frame, frameFim: formacoes[0].frame, ocorrencias: 1 }
  for (let i = 1; i < formacoes.length; i++) {
    if (formacoes[i].formacao === blocoAtual.formacao) {
      blocoAtual.frameFim = formacoes[i].frame
      blocoAtual.ocorrencias++
    } else {
      blocos.push(blocoAtual)
      blocoAtual = { formacao: formacoes[i].formacao, frameIni: formacoes[i].frame, frameFim: formacoes[i].frame, ocorrencias: 1 }
    }
  }
  blocos.push(blocoAtual)

  // Filtra blocos muito curtos (menos de 3 ocorrências = ruído)
  const blocosFiltrados = blocos.filter(b => b.ocorrencias >= 3)

  // Calcula segundos
  const segTotal = totalFr / fps
  const fmtTempo = (frames) => {
    const seg = frames / fps
    const mm = Math.floor(seg / 60)
    const ss = Math.floor(seg % 60)
    return `${mm}:${ss.toString().padStart(2, '0')}`
  }

  // Contagem de cada formação
  const contagem = {}
  formacoes.forEach(f => contagem[f.formacao] = (contagem[f.formacao] || 0) + 1)
  const formacoesUnicas = Object.entries(contagem).sort((a, b) => b[1] - a[1])

  return (
    <div className="space-y-3">
      <div className="flex items-center gap-2">
        <Clock className="w-5 h-5 text-blue-neon" />
        <h3 className="text-sm font-bold uppercase tracking-wider text-gray-300">
          Timeline de Formações
        </h3>
        <span className="text-xs text-gray-500 ml-auto">Duração: {fmtTempo(totalFr)}</span>
      </div>

      <div className="card p-5 bg-bg-3">
        {/* Marcadores de tempo */}
        <div className="flex justify-between text-[10px] text-gray-600 mb-2 px-1">
          {[0, 0.25, 0.5, 0.75, 1].map(p => (
            <span key={p}>{fmtTempo(totalFr * p)}</span>
          ))}
        </div>

        {/* Barra de timeline */}
        <div className="relative h-12 bg-bg-2 rounded-lg overflow-hidden flex border border-border">
          {blocosFiltrados.map((b, i) => {
            const inicio = (b.frameIni / totalFr) * 100
            const fim    = (b.frameFim / totalFr) * 100
            const largura = Math.max(fim - inicio, 0.5)
            return (
              <div
                key={i}
                className="h-full flex items-center justify-center group relative transition-all hover:opacity-80"
                style={{
                  width: `${largura}%`,
                  background: CORES[b.formacao] || '#37474F',
                  marginLeft: i === 0 ? `${inicio}%` : '0',
                }}
              >
                {largura > 8 && (
                  <span className="text-[10px] font-bold text-white drop-shadow">{b.formacao}</span>
                )}
                {/* Tooltip */}
                <div className="absolute -top-12 left-1/2 -translate-x-1/2 bg-bg-3 border border-border rounded-lg px-3 py-1.5 text-xs whitespace-nowrap opacity-0 group-hover:opacity-100 transition-opacity pointer-events-none z-10">
                  <div className="font-bold text-white">{b.formacao}</div>
                  <div className="text-gray-500 text-[10px]">
                    {fmtTempo(b.frameIni)} → {fmtTempo(b.frameFim)}
                  </div>
                </div>
              </div>
            )
          })}
        </div>

        {/* Legenda das formações */}
        <div className="mt-4 flex flex-wrap gap-2">
          {formacoesUnicas.slice(0, 8).map(([form, count]) => {
            const pct = Math.round((count / formacoes.length) * 100)
            return (
              <div
                key={form}
                className="flex items-center gap-2 bg-bg-2 border border-border rounded-lg px-3 py-1.5"
              >
                <div className="w-3 h-3 rounded" style={{ background: CORES[form] || '#37474F' }} />
                <span className="text-xs font-bold text-gray-300">{form}</span>
                <span className="text-[10px] text-gray-500">{pct}%</span>
              </div>
            )
          })}
        </div>

        {/* Insights */}
        {blocosFiltrados.length > 1 && (
          <div className="mt-4 pt-4 border-t border-border">
            <div className="text-[10px] uppercase tracking-widest text-gray-600 mb-1">Análise</div>
            <div className="text-xs text-gray-400">
              O adversário mudou de formação <span className="font-bold text-blue-neon">{blocosFiltrados.length - 1}x</span> durante a partida.
              {' '}A formação mais usada foi <span className="font-bold text-white">{formacoesUnicas[0][0]}</span> ({Math.round((formacoesUnicas[0][1] / formacoes.length) * 100)}% do tempo).
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
