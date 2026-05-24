import { useState, useEffect } from 'react'
import { GitCompareArrows } from 'lucide-react'
import Header     from './components/Header'
import UploadCard from './components/UploadCard'
import JogosList  from './components/JogosList'
import JogoModal  from './components/JogoModal'
import Chatbot    from './components/Chatbot'
import Comparacao from './components/Comparacao'
import Fila       from './components/Fila'

export default function App() {
  const [jogos, setJogos]           = useState([])
  const [jogoAberto, setJogoAberto] = useState(null)
  const [comparando, setComparando] = useState(false)

  const carregarJogos = async () => {
    try {
      const res = await fetch('/api/jogos')
      const dados = await res.json()
      setJogos(dados)
    } catch (e) {
      console.error('Erro ao carregar jogos:', e)
    }
  }

  useEffect(() => {
    carregarJogos()
    const interval = setInterval(carregarJogos, 10000)
    return () => clearInterval(interval)
  }, [])

  const abrirJogo = async (id) => {
    try {
      const res  = await fetch(`/api/jogo/${id}`)
      const data = await res.json()
      setJogoAberto(data)
    } catch (e) { console.error(e) }
  }

  const deletarJogo = async (id, nome) => {
    if (!confirm(`Apagar "${nome}" do histórico?`)) return
    await fetch(`/api/deletar/${id}`, { method: 'DELETE' })
    carregarJogos()
  }

  const deletarTudo = async () => {
    if (!confirm('Apagar TODO o histórico? Esta ação não pode ser desfeita.')) return
    await fetch('/api/deletar_tudo', { method: 'DELETE' })
    carregarJogos()
  }

  const mediaPosse = jogos.length
    ? Math.round(jogos.reduce((s, j) => s + (j.posse_adv || 0), 0) / jogos.length)
    : 0

  const formacoes = jogos.map(j => j.formacao).filter(f => f && f !== '?')
  const formMaisUsada = formacoes.length
    ? Object.entries(formacoes.reduce((a, f) => ({ ...a, [f]: (a[f]||0)+1 }), {}))
        .sort((a, b) => b[1] - a[1])[0][0]
    : ''

  const zonas = jogos.map(j => j.zona_fraca).filter(z => z && z !== '?')
  const zonaFracaTop = zonas.length
    ? Object.entries(zonas.reduce((a, z) => ({ ...a, [z]: (a[z]||0)+1 }), {}))
        .sort((a, b) => b[1] - a[1])[0][0]
    : ''

  return (
    <div className="min-h-screen">
      <Header
        totalJogos={jogos.length}
        mediaPosse={mediaPosse}
        formMaisUsada={formMaisUsada}
        zonaFracaTop={zonaFracaTop}
      />

      <main className="max-w-7xl mx-auto px-6 py-10">
        <UploadCard onJogoProcessado={carregarJogos} />

        <Fila onAtualizar={carregarJogos} />

        {jogos.length >= 2 && (
          <div className="mb-6">
            <button
              onClick={() => setComparando(true)}
              className="bg-gradient-to-r from-purple-brand to-blue-neon hover:opacity-90 text-white px-5 py-2.5 rounded-lg font-semibold text-sm flex items-center gap-2 transition-opacity shadow-lg shadow-purple-brand/20"
            >
              <GitCompareArrows className="w-4 h-4" />
              Comparar Jogos
            </button>
          </div>
        )}

        <JogosList
          jogos={jogos}
          onAbrir={abrirJogo}
          onDeletar={deletarJogo}
          onDeletarTudo={deletarTudo}
        />
        <Chatbot jogos={jogos} />
      </main>

      <footer className="border-t border-border py-6 text-center text-xs text-gray-600">
        ⚽ Scout Tático — Análise de Futebol por Inteligência Artificial
      </footer>

      {jogoAberto && <JogoModal jogo={jogoAberto} onClose={() => setJogoAberto(null)} />}
      {comparando && <Comparacao jogos={jogos} onClose={() => setComparando(false)} />}
    </div>
  )
}