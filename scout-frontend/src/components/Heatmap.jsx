import { useEffect, useRef, useState } from 'react'
import { Flame, Loader2, AlertCircle } from 'lucide-react'

export default function Heatmap({ jogoId }) {
  const canvasRef = useRef(null)
  const [dados, setDados] = useState(null)
  const [erro, setErro] = useState('')
  const [time, setTime] = useState('adversario') // 'adversario', 'nosso_time', 'bola'
  const [carregando, setCarregando] = useState(true)

  useEffect(() => {
    setCarregando(true)
    setErro('')
    fetch(`/api/heatmap/${jogoId}`)
      .then(r => {
        if (!r.ok) throw new Error('Sem dados de heatmap')
        return r.json()
      })
      .then(d => { setDados(d); setCarregando(false) })
      .catch(e => { setErro(e.message); setCarregando(false) })
  }, [jogoId])

  useEffect(() => {
    if (!dados || !canvasRef.current) return
    desenharHeatmap(canvasRef.current, dados[time] || [], time)
  }, [dados, time])

  if (carregando) {
    return (
      <div className="card p-12 text-center">
        <Loader2 className="w-8 h-8 text-red-brand animate-spin mx-auto mb-3" />
        <p className="text-sm text-gray-500">Carregando heatmap...</p>
      </div>
    )
  }

  if (erro) {
    return (
      <div className="card p-8 text-center border-yellow-500/30">
        <AlertCircle className="w-8 h-8 text-yellow-500 mx-auto mb-3" />
        <p className="text-sm text-gray-400 mb-1">Heatmap não disponível</p>
        <p className="text-xs text-gray-600">{erro}</p>
        <p className="text-xs text-gray-600 mt-3">Processe um vídeo novo para gerar o heatmap.</p>
      </div>
    )
  }

  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between flex-wrap gap-2">
        <div className="flex items-center gap-2">
          <Flame className="w-5 h-5 text-red-brand" />
          <h3 className="text-sm font-bold uppercase tracking-wider text-gray-300">Mapa de Calor</h3>
        </div>
        <div className="flex gap-1.5">
          <BtnFiltro ativo={time === 'adversario'} onClick={() => setTime('adversario')}
            cor="red" label={`Adversário (${dados?.adversario?.length || 0})`} />
          <BtnFiltro ativo={time === 'nosso_time'} onClick={() => setTime('nosso_time')}
            cor="blue" label={`Nosso time (${dados?.nosso_time?.length || 0})`} />
          <BtnFiltro ativo={time === 'bola'} onClick={() => setTime('bola')}
            cor="gold" label={`Bola (${dados?.bola?.length || 0})`} />
        </div>
      </div>

      <div className="card p-4 bg-bg-3">
        <canvas
          ref={canvasRef}
          width={800}
          height={500}
          className="w-full rounded-lg"
          style={{ background: '#0a3015' }}
        />
        <p className="text-[10px] text-gray-600 mt-2 text-center">
          Áreas mais quentes = onde os jogadores mais atuaram durante a partida
        </p>
      </div>
    </div>
  )
}

function BtnFiltro({ ativo, onClick, cor, label }) {
  const cores = {
    red:  ativo ? 'bg-red-brand/20 border-red-brand text-red-brand'  : 'border-border text-gray-500',
    blue: ativo ? 'bg-blue-neon/20 border-blue-neon text-blue-neon' : 'border-border text-gray-500',
    gold: ativo ? 'bg-gold/20 border-gold text-gold'                  : 'border-border text-gray-500',
  }
  return (
    <button
      onClick={onClick}
      className={`px-3 py-1 text-xs rounded-md border transition-colors hover:border-border-light ${cores[cor]}`}
    >
      {label}
    </button>
  )
}

// Desenha o heatmap com gradiente de cores
function desenharHeatmap(canvas, posicoes, tipo) {
  const ctx = canvas.getContext('2d')
  const w = canvas.width
  const h = canvas.height

  // Limpa
  ctx.clearRect(0, 0, w, h)

  // ── Desenha o campo de futebol ──
  desenharCampo(ctx, w, h)

  if (!posicoes || posicoes.length === 0) {
    ctx.fillStyle = 'rgba(255,255,255,0.6)'
    ctx.font = '14px Inter'
    ctx.textAlign = 'center'
    ctx.fillText('Sem dados para esse filtro', w/2, h/2)
    return
  }

  // ── Acumula intensidade em uma grade ──
  const grid = []
  const COLS = 80, ROWS = 50
  for (let i = 0; i < ROWS; i++) {
    grid[i] = new Array(COLS).fill(0)
  }
  posicoes.forEach(([x, y]) => {
    const cx = Math.min(Math.floor(x * COLS), COLS-1)
    const cy = Math.min(Math.floor(y * ROWS), ROWS-1)
    // espalha um pouco a intensidade ao redor
    for (let dy = -2; dy <= 2; dy++) {
      for (let dx = -2; dx <= 2; dx++) {
        const ix = cx + dx, iy = cy + dy
        if (ix >= 0 && ix < COLS && iy >= 0 && iy < ROWS) {
          const dist = Math.sqrt(dx*dx + dy*dy)
          grid[iy][ix] += Math.max(0, 3 - dist)
        }
      }
    }
  })

  // Normaliza
  let max = 0
  for (let i = 0; i < ROWS; i++)
    for (let j = 0; j < COLS; j++)
      if (grid[i][j] > max) max = grid[i][j]

  // ── Desenha gradiente ──
  const cellW = w / COLS
  const cellH = h / ROWS

  // Cores conforme o filtro
  const palette = {
    adversario: gradient => gradient,  // gradiente padrão (vermelho)
    nosso_time: (intensity) => `rgba(64, 196, 255, ${intensity * 0.7})`,
    bola:       (intensity) => `rgba(255, 184, 0, ${intensity * 0.85})`,
  }

  for (let i = 0; i < ROWS; i++) {
    for (let j = 0; j < COLS; j++) {
      const val = grid[i][j] / max
      if (val < 0.05) continue

      let cor
      if (tipo === 'adversario') {
        cor = corHeatmap(val)
      } else {
        cor = palette[tipo](val)
      }
      ctx.fillStyle = cor
      ctx.fillRect(j * cellW - 2, i * cellH - 2, cellW + 4, cellH + 4)
    }
  }

  // Redesenha linhas do campo por cima
  desenharLinhasCampo(ctx, w, h)
}

function corHeatmap(t) {
  // Gradiente: azul → verde → amarelo → vermelho
  if (t < 0.25) {
    const a = t / 0.25
    return `rgba(0, ${100 + a*100}, ${255 - a*100}, ${0.3 + a*0.3})`
  } else if (t < 0.5) {
    const a = (t - 0.25) / 0.25
    return `rgba(${a*255}, 255, ${155 - a*155}, 0.6)`
  } else if (t < 0.75) {
    const a = (t - 0.5) / 0.25
    return `rgba(255, ${255 - a*100}, 0, ${0.7 + a*0.1})`
  } else {
    const a = (t - 0.75) / 0.25
    return `rgba(255, ${155 - a*155}, 0, ${0.85 + a*0.15})`
  }
}

function desenharCampo(ctx, w, h) {
  // Grama
  const grad = ctx.createLinearGradient(0, 0, 0, h)
  grad.addColorStop(0, '#0a4a25')
  grad.addColorStop(1, '#063018')
  ctx.fillStyle = grad
  ctx.fillRect(0, 0, w, h)

  // Listras
  for (let i = 0; i < 10; i++) {
    if (i % 2 === 0) {
      ctx.fillStyle = 'rgba(255,255,255,0.02)'
      ctx.fillRect(0, i * h/10, w, h/10)
    }
  }
}

function desenharLinhasCampo(ctx, w, h) {
  ctx.strokeStyle = 'rgba(255,255,255,0.35)'
  ctx.lineWidth = 1.5

  // Borda
  ctx.strokeRect(8, 8, w - 16, h - 16)

  // Linha do meio (horizontal — campo deitado: cima→baixo é o eixo Y do ataque)
  ctx.beginPath()
  ctx.moveTo(8, h/2)
  ctx.lineTo(w - 8, h/2)
  ctx.stroke()

  // Círculo central
  ctx.beginPath()
  ctx.arc(w/2, h/2, h*0.13, 0, Math.PI * 2)
  ctx.stroke()

  // Áreas (topo e fundo)
  const areaW = w * 0.5, areaH = h * 0.18
  ctx.strokeRect(w/2 - areaW/2, 8, areaW, areaH)
  ctx.strokeRect(w/2 - areaW/2, h - 8 - areaH, areaW, areaH)

  // Pequenas áreas
  const aW = w * 0.25, aH = h * 0.08
  ctx.strokeRect(w/2 - aW/2, 8, aW, aH)
  ctx.strokeRect(w/2 - aW/2, h - 8 - aH, aW, aH)
}
