import { Trophy } from 'lucide-react'

export default function Header({ totalJogos, mediaPosse, formMaisUsada, zonaFracaTop }) {
  return (
    <header className="border-b border-border bg-bg-2/40 backdrop-blur-lg sticky top-0 z-50">
      <div className="max-w-7xl mx-auto px-6 py-5 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-11 h-11 bg-gradient-to-br from-red-brand to-red-glow rounded-xl flex items-center justify-center text-2xl shadow-lg shadow-red-brand/30">
            ⚽
          </div>
          <div>
            <h1 className="text-xl font-bold tracking-tight">Scout Tático</h1>
            <p className="text-xs text-gray-500">Análise por Inteligência Artificial</p>
          </div>
        </div>

        <div className="hidden md:flex items-center gap-3">
          <Stat label="Jogos" value={totalJogos} color="red-brand" />
          <Stat label="Posse média" value={mediaPosse ? `${mediaPosse}%` : '—'} color="blue-neon" />
          <Stat label="Formação top" value={formMaisUsada || '—'} color="green-brand" />
          <Stat label="Zona fraca" value={zonaFracaTop || '—'} color="gold" small />
        </div>
      </div>
    </header>
  )
}

function Stat({ label, value, color, small }) {
  return (
    <div className="bg-bg-3 border border-border rounded-lg px-4 py-2">
      <div className="text-[10px] uppercase tracking-widest text-gray-500">{label}</div>
      <div className={`font-bold text-${color} ${small ? 'text-sm' : 'text-lg'}`}>{value}</div>
    </div>
  )
}
