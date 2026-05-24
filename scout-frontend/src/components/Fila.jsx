import { useEffect, useState } from 'react'
import { Clock, Play, CheckCircle2, XCircle, Loader2, Trash2 } from 'lucide-react'

export default function Fila({ onAtualizar }) {
  const [jobs, setJobs]     = useState([])
  const [rodando, setRodando] = useState(false)

  const carregar = async () => {
    try {
      const res  = await fetch('/api/fila')
      const data = await res.json()
      setJobs(data.jobs || [])
      setRodando(data.rodando)
    } catch (e) { console.error(e) }
  }

  useEffect(() => {
    carregar()
    const interval = setInterval(carregar, 2500)
    return () => clearInterval(interval)
  }, [])

  const remover = async (jobId, adversario) => {
    if (!confirm(`Remover "${adversario}" da fila?`)) return
    await fetch('/api/fila/' + jobId, { method: 'DELETE' })
    carregar()
  }

  // Filtra apenas jobs ativos (aguardando ou processando) e os 3 últimos finalizados
  const ativos = jobs.filter(j => j.status === 'aguardando' || j.status === 'processando')
  const finalizados = jobs
    .filter(j => j.status === 'concluido' || j.status === 'erro')
    .slice(-3)
    .reverse()

  if (ativos.length === 0 && finalizados.length === 0) return null

  return (
    <section className="mb-8 animate-slide-up">
      <div className="flex items-center gap-2 mb-3">
        <Clock className="w-5 h-5 text-blue-neon" />
        <h2 className="text-sm font-bold uppercase tracking-wider text-gray-300">
          Fila de Processamento
        </h2>
        {ativos.length > 0 && (
          <span className="text-xs text-gray-500">
            ({ativos.length} {ativos.length === 1 ? 'job' : 'jobs'})
          </span>
        )}
      </div>

      <div className="space-y-2">
        {ativos.map((job, idx) => (
          <JobCard
            key={job.id}
            job={job}
            posicao={job.status === 'aguardando' ? idx + (rodando ? 1 : 0) : 0}
            onRemover={() => remover(job.id, job.adversario)}
          />
        ))}
        {finalizados.map(job => (
          <JobCard key={job.id} job={job} />
        ))}
      </div>
    </section>
  )
}

function JobCard({ job, posicao, onRemover }) {
  const stat = job.status

  let icone, corBorda, corBg, label
  if (stat === 'processando') {
    icone     = <Loader2 className="w-5 h-5 text-red-brand animate-spin" />
    corBorda  = '#FF6B6B'
    corBg     = 'rgba(255,107,107,0.06)'
    label     = `Processando — ${job.progresso}%`
  } else if (stat === 'aguardando') {
    icone     = <Clock className="w-5 h-5 text-gray-500" />
    corBorda  = '#37474F'
    corBg     = 'rgba(255,255,255,0.02)'
    label     = posicao > 0 ? `Aguardando — posição ${posicao} na fila` : 'Aguardando...'
  } else if (stat === 'concluido') {
    icone     = <CheckCircle2 className="w-5 h-5 text-green-brand" />
    corBorda  = '#00E676'
    corBg     = 'rgba(0,230,118,0.04)'
    label     = '✅ Concluído'
  } else if (stat === 'erro') {
    icone     = <XCircle className="w-5 h-5 text-red-brand" />
    corBorda  = '#FF6B6B'
    corBg     = 'rgba(255,107,107,0.04)'
    label     = '❌ Erro'
  } else {
    icone     = <Clock className="w-5 h-5 text-gray-500" />
    corBorda  = '#37474F'
    corBg     = 'transparent'
    label     = stat
  }

  return (
    <div
      className="card p-4 border-l-4 flex items-center gap-3"
      style={{ borderLeftColor: corBorda, background: corBg }}
    >
      <div className="shrink-0">{icone}</div>

      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2 mb-1">
          <h3 className="font-bold text-sm text-white truncate">{job.adversario}</h3>
          <span className="text-[10px] text-gray-500 uppercase tracking-widest">{label}</span>
        </div>

        {stat === 'processando' && (
          <>
            <div className="bg-bg-3 rounded-full h-1.5 overflow-hidden mb-1">
              <div
                className="bg-gradient-to-r from-red-brand to-red-glow h-full rounded-full transition-all duration-500"
                style={{ width: `${job.progresso || 0}%` }}
              />
            </div>
            <p className="text-[11px] text-gray-500 truncate">{job.mensagem}</p>
          </>
        )}
        {stat === 'erro' && (
          <p className="text-[11px] text-red-brand truncate">{job.erro || job.mensagem}</p>
        )}
      </div>

      {stat === 'aguardando' && onRemover && (
        <button
          onClick={onRemover}
          className="shrink-0 text-gray-500 hover:text-red-brand p-2 rounded-lg hover:bg-red-brand/10 transition-colors"
          title="Remover da fila"
        >
          <Trash2 className="w-4 h-4" />
        </button>
      )}
    </div>
  )
}
