import { useEffect, useState } from 'react'
import { Target, Camera, AlertCircle, Loader2 } from 'lucide-react'

// Mapeamento de formação → posições no campo (0-100 normalizado)
// Y: 0 = goleiro, 100 = ataque (vamos desenhar verticalmente)
const FORMACOES = {
  '4-3-3': {
    nome: 'Trio de meio + 3 atacantes',
    posicoes: [
      { x: 50, y: 8,  nome: 'GOL' },
      // defensores (4)
      { x: 15, y: 28, nome: 'LD' },
      { x: 38, y: 30, nome: 'ZAG' },
      { x: 62, y: 30, nome: 'ZAG' },
      { x: 85, y: 28, nome: 'LE' },
      // meio (3)
      { x: 25, y: 55, nome: 'MEI' },
      { x: 50, y: 58, nome: 'VOL' },
      { x: 75, y: 55, nome: 'MEI' },
      // ataque (3)
      { x: 22, y: 85, nome: 'PE' },
      { x: 50, y: 88, nome: 'CA' },
      { x: 78, y: 85, nome: 'PD' },
    ]
  },
  '4-4-2': {
    nome: 'Quadrado defensivo + dupla de ataque',
    posicoes: [
      { x: 50, y: 8,  nome: 'GOL' },
      { x: 15, y: 28, nome: 'LD' },
      { x: 38, y: 30, nome: 'ZAG' },
      { x: 62, y: 30, nome: 'ZAG' },
      { x: 85, y: 28, nome: 'LE' },
      { x: 20, y: 55, nome: 'VOL' },
      { x: 42, y: 58, nome: 'MEI' },
      { x: 58, y: 58, nome: 'MEI' },
      { x: 80, y: 55, nome: 'VOL' },
      { x: 38, y: 85, nome: 'CA' },
      { x: 62, y: 85, nome: 'CA' },
    ]
  },
  '4-2-3-1': {
    nome: 'Defesa sólida + meia atacante',
    posicoes: [
      { x: 50, y: 8,  nome: 'GOL' },
      { x: 15, y: 28, nome: 'LD' },
      { x: 38, y: 30, nome: 'ZAG' },
      { x: 62, y: 30, nome: 'ZAG' },
      { x: 85, y: 28, nome: 'LE' },
      { x: 38, y: 50, nome: 'VOL' },
      { x: 62, y: 50, nome: 'VOL' },
      { x: 20, y: 72, nome: 'MEI' },
      { x: 50, y: 75, nome: 'MAT' },
      { x: 80, y: 72, nome: 'MEI' },
      { x: 50, y: 92, nome: 'CA' },
    ]
  },
  '3-5-2': {
    nome: 'Três zagueiros + dupla de ataque',
    posicoes: [
      { x: 50, y: 8,  nome: 'GOL' },
      { x: 28, y: 28, nome: 'ZAG' },
      { x: 50, y: 25, nome: 'ZAG' },
      { x: 72, y: 28, nome: 'ZAG' },
      { x: 12, y: 55, nome: 'AL' },
      { x: 35, y: 58, nome: 'VOL' },
      { x: 50, y: 60, nome: 'MEI' },
      { x: 65, y: 58, nome: 'VOL' },
      { x: 88, y: 55, nome: 'AL' },
      { x: 38, y: 88, nome: 'CA' },
      { x: 62, y: 88, nome: 'CA' },
    ]
  },
  '3-4-3': {
    nome: 'Três zagueiros + trio de ataque',
    posicoes: [
      { x: 50, y: 8,  nome: 'GOL' },
      { x: 28, y: 28, nome: 'ZAG' },
      { x: 50, y: 25, nome: 'ZAG' },
      { x: 72, y: 28, nome: 'ZAG' },
      { x: 15, y: 55, nome: 'AL' },
      { x: 40, y: 58, nome: 'MEI' },
      { x: 60, y: 58, nome: 'MEI' },
      { x: 85, y: 55, nome: 'AL' },
      { x: 22, y: 85, nome: 'PE' },
      { x: 50, y: 88, nome: 'CA' },
      { x: 78, y: 85, nome: 'PD' },
    ]
  },
  '5-3-2': {
    nome: 'Linha defensiva de cinco',
    posicoes: [
      { x: 50, y: 8,  nome: 'GOL' },
      { x: 12, y: 28, nome: 'AL' },
      { x: 30, y: 30, nome: 'ZAG' },
      { x: 50, y: 28, nome: 'ZAG' },
      { x: 70, y: 30, nome: 'ZAG' },
      { x: 88, y: 28, nome: 'AL' },
      { x: 30, y: 58, nome: 'VOL' },
      { x: 50, y: 60, nome: 'MEI' },
      { x: 70, y: 58, nome: 'VOL' },
      { x: 38, y: 88, nome: 'CA' },
      { x: 62, y: 88, nome: 'CA' },
    ]
  },
  '5-4-1': {
    nome: 'Defensivo absoluto',
    posicoes: [
      { x: 50, y: 8,  nome: 'GOL' },
      { x: 12, y: 28, nome: 'AL' },
      { x: 30, y: 30, nome: 'ZAG' },
      { x: 50, y: 28, nome: 'ZAG' },
      { x: 70, y: 30, nome: 'ZAG' },
      { x: 88, y: 28, nome: 'AL' },
      { x: 20, y: 58, nome: 'MEI' },
      { x: 42, y: 60, nome: 'VOL' },
      { x: 58, y: 60, nome: 'VOL' },
      { x: 80, y: 58, nome: 'MEI' },
      { x: 50, y: 88, nome: 'CA' },
    ]
  },
}

export default function Formacao({ jogoId, formacaoPrincipal }) {
  const [capturas, setCapturas] = useState([])
  const [carregando, setCarregando] = useState(true)

  useEffect(() => {
    setCarregando(true)
    fetch(`/api/capturas/${jogoId}`)
      .then(r => r.json())
      .then(d => { setCapturas(d.capturas || []); setCarregando(false) })
      .catch(() => { setCapturas([]); setCarregando(false) })
  }, [jogoId])

  // Filtra capturas da formação principal
  const fotosFormacao = capturas.filter(c => c.formacao === formacaoPrincipal)
  const fotoPrincipal = fotosFormacao[0] || capturas[0]

  return (
    <div className="space-y-3">
      <div className="flex items-center gap-2">
        <Target className="w-5 h-5 text-green-brand" />
        <h3 className="text-sm font-bold uppercase tracking-wider text-gray-300">
          Formação Principal
        </h3>
        {formacaoPrincipal && formacaoPrincipal !== '?' && (
          <span className="text-xs text-green-brand font-bold bg-green-brand/10 border border-green-brand/30 rounded-md px-2 py-0.5">
            {formacaoPrincipal}
          </span>
        )}
      </div>

      <div className="grid md:grid-cols-2 gap-4">
        {/* Foto real */}
        <div className="card p-4 bg-bg-3">
          <div className="flex items-center gap-2 mb-3">
            <Camera className="w-4 h-4 text-gray-500" />
            <span className="text-xs text-gray-400 uppercase tracking-widest">Evidência Visual</span>
          </div>
          {carregando ? (
            <div className="flex items-center justify-center h-64 text-gray-600">
              <Loader2 className="w-6 h-6 animate-spin" />
            </div>
          ) : fotoPrincipal ? (
            <div>
              <img
                src={fotoPrincipal.url}
                alt={`Formação ${fotoPrincipal.formacao}`}
                className="w-full rounded-lg border border-border"
              />
              <p className="text-[10px] text-gray-600 mt-2 text-center">
                Foto do jogo com linhas conectando os jogadores detectados pela IA
              </p>
            </div>
          ) : (
            <div className="flex flex-col items-center justify-center h-64 text-gray-600 text-sm">
              <AlertCircle className="w-8 h-8 mb-2" />
              Nenhuma captura disponível
            </div>
          )}
        </div>

        {/* SVG tático */}
        <div className="card p-4 bg-bg-3">
          <div className="flex items-center gap-2 mb-3">
            <Target className="w-4 h-4 text-gray-500" />
            <span className="text-xs text-gray-400 uppercase tracking-widest">Esquema Tático</span>
          </div>
          <CampoTatico formacao={formacaoPrincipal} />
          {FORMACOES[formacaoPrincipal] && (
            <p className="text-[10px] text-gray-600 mt-2 text-center">
              {FORMACOES[formacaoPrincipal].nome}
            </p>
          )}
        </div>
      </div>

      {/* Outras formações capturadas */}
      {capturas.length > 1 && (
        <div className="card p-4">
          <div className="text-[10px] uppercase tracking-widest text-gray-500 mb-3">
            Outras Capturas ({capturas.length})
          </div>
          <div className="flex gap-2 overflow-x-auto pb-2">
            {capturas.map((c, i) => (
              <a
                key={i}
                href={c.url}
                target="_blank"
                rel="noreferrer"
                className="shrink-0 w-32 group"
              >
                <img
                  src={c.url}
                  alt={c.formacao}
                  className="w-full h-20 object-cover rounded border border-border group-hover:border-green-brand transition-colors"
                />
                <p className="text-[10px] text-gray-500 group-hover:text-green-brand mt-1 text-center transition-colors">
                  {c.formacao}
                </p>
              </a>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

function CampoTatico({ formacao }) {
  const config = FORMACOES[formacao]
  if (!config) {
    return (
      <div className="flex flex-col items-center justify-center h-64 text-gray-600 text-sm">
        <AlertCircle className="w-8 h-8 mb-2" />
        Formação "{formacao}" não mapeada
      </div>
    )
  }

  // Agrupa jogadores por linha Y (para desenhar conexões entre eles)
  const posicoes = config.posicoes
  const linhas = {}
  posicoes.forEach((p) => {
    // Agrupa em "linhas" táticas por intervalos de Y
    let linha = 'gol'
    if (p.y > 18 && p.y < 40)      linha = 'def'
    else if (p.y >= 40 && p.y < 65) linha = 'meio'
    else if (p.y >= 65 && p.y < 80) linha = 'meiao'
    else if (p.y >= 80)            linha = 'ata'
    if (!linhas[linha]) linhas[linha] = []
    linhas[linha].push(p)
  })

  return (
    <svg viewBox="0 0 200 240" className="w-full" style={{ maxHeight: '320px' }}>
      {/* Campo de futebol */}
      <defs>
        <linearGradient id="grama" x1="0" x2="0" y1="0" y2="1">
          <stop offset="0%"  stopColor="#0a4a25" />
          <stop offset="100%" stopColor="#063018" />
        </linearGradient>
      </defs>

      <rect x="0" y="0" width="200" height="240" fill="url(#grama)" />

      {/* Listras */}
      {[0, 1, 2, 3, 4, 5, 6, 7].map(i => (
        <rect key={i} x="0" y={i * 30} width="200" height="30"
          fill="rgba(255,255,255,0.02)" style={{ display: i % 2 ? 'block' : 'none' }} />
      ))}

      {/* Linhas do campo */}
      <g stroke="rgba(255,255,255,0.4)" strokeWidth="0.8" fill="none">
        <rect x="6" y="6" width="188" height="228" />
        <line x1="6" y1="120" x2="194" y2="120" />
        <circle cx="100" cy="120" r="20" />
        <circle cx="100" cy="120" r="1.5" fill="rgba(255,255,255,0.4)" />

        {/* Grande área (cima/baixo) */}
        <rect x="50" y="6"   width="100" height="35" />
        <rect x="50" y="199" width="100" height="35" />
        {/* Pequena área */}
        <rect x="75" y="6"   width="50" height="14" />
        <rect x="75" y="220" width="50" height="14" />
      </g>

      {/* Linhas conectando jogadores da mesma linha tática */}
      {Object.values(linhas).map((jogs, idx) => {
        if (jogs.length < 2) return null
        const sorted = [...jogs].sort((a, b) => a.x - b.x)
        return sorted.slice(0, -1).map((p, i) => {
          const next = sorted[i + 1]
          return (
            <line
              key={`${idx}-${i}`}
              x1={p.x * 2}
              y1={p.y * 2.4}
              x2={next.x * 2}
              y2={next.y * 2.4}
              stroke="#00E676"
              strokeWidth="0.8"
              strokeDasharray="3 2"
              opacity="0.5"
            />
          )
        })
      })}

      {/* Jogadores */}
      {posicoes.map((p, i) => (
        <g key={i}>
          <circle
            cx={p.x * 2}
            cy={p.y * 2.4}
            r="6"
            fill="#FF6B6B"
            stroke="#FFFFFF"
            strokeWidth="1.5"
          />
          <text
            x={p.x * 2}
            y={p.y * 2.4 + 1.5}
            textAnchor="middle"
            fontSize="3.5"
            fontWeight="bold"
            fill="#FFFFFF"
            style={{ pointerEvents: 'none' }}
          >
            {p.nome}
          </text>
        </g>
      ))}
    </svg>
  )
}
