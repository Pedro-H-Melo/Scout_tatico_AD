import { FileText, Trash2, Calendar, Target, MapPin, Zap } from 'lucide-react'

export default function JogosList({ jogos, onAbrir, onDeletar, onDeletarTudo }) {
  return (
    <section className="mb-10 animate-slide-up">
      <div className="flex items-center justify-between mb-5">
        <h2 className="text-xl font-bold flex items-center gap-2">
          <span className="text-red-brand">📋</span> Histórico de Jogos
        </h2>
        {jogos.length > 0 && (
          <button
            onClick={onDeletarTudo}
            className="text-xs text-gray-500 hover:text-red-brand border border-border hover:border-red-brand rounded-lg px-3 py-2 transition-colors flex items-center gap-1.5"
          >
            <Trash2 className="w-3.5 h-3.5" />
            Apagar histórico
          </button>
        )}
      </div>

      {jogos.length === 0 ? (
        <div className="card p-12 text-center">
          <p className="text-gray-500 text-sm">
            Nenhum jogo analisado ainda.<br />
            <span className="text-gray-600">Envie um vídeo acima para começar.</span>
          </p>
        </div>
      ) : (
        <div className="grid gap-3">
          {jogos.map(j => <JogoCard key={j.id} jogo={j} onAbrir={onAbrir} onDeletar={onDeletar} />)}
        </div>
      )}
    </section>
  )
}

function JogoCard({ jogo, onAbrir, onDeletar }) {
  return (
    <div
      onClick={() => onAbrir(jogo.id)}
      className="card card-hover p-5 cursor-pointer flex items-center justify-between group"
    >
      <div className="flex-1 min-w-0">
        <h3 className="text-lg font-bold mb-2 group-hover:text-red-brand transition-colors">
          {jogo.adversario}
        </h3>
        <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-gray-500">
          <Info icon={Calendar} value={jogo.data} />
          <Info icon={Target}   value={jogo.formacao} />
          <Info icon={MapPin}   label="Zona fraca:" value={jogo.zona_fraca} />
          <Info icon={Zap}      value={jogo.estilo} />
        </div>
      </div>

      <div className="flex items-center gap-3 ml-4">
        <div className="bg-red-brand/10 border border-red-brand/30 rounded-lg px-3 py-1.5">
          <div className="text-[10px] text-gray-500 uppercase">Posse</div>
          <div className="text-sm font-bold text-red-brand">{jogo.posse_adv}%</div>
        </div>
        <a
          href={`/api/exportar_pdf/${jogo.id}`}
          target="_blank"
          rel="noreferrer"
          onClick={(e) => e.stopPropagation()}
          className="bg-gold/10 hover:bg-gold/20 border border-gold/30 text-gold rounded-lg px-3 py-2 text-xs font-semibold transition-colors flex items-center gap-1.5"
        >
          <FileText className="w-3.5 h-3.5" />
          PDF
        </a>
        <button
          onClick={(e) => { e.stopPropagation(); onDeletar(jogo.id, jogo.adversario) }}
          className="bg-bg-3 hover:bg-red-brand/10 border border-border hover:border-red-brand text-gray-500 hover:text-red-brand rounded-lg p-2 transition-colors"
        >
          <Trash2 className="w-4 h-4" />
        </button>
      </div>
    </div>
  )
}

function Info({ icon: Icon, label, value }) {
  return (
    <div className="flex items-center gap-1.5">
      <Icon className="w-3.5 h-3.5 text-gray-600" />
      {label && <span className="text-gray-600">{label}</span>}
      <span className="text-gray-400">{value}</span>
    </div>
  )
}
