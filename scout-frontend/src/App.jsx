import { useState, useEffect } from 'react'
import { GitCompareArrows, LogOut, User } from 'lucide-react'
import Header     from './components/Header'
import UploadCard from './components/UploadCard'
import JogosList  from './components/JogosList'
import JogoModal  from './components/JogoModal'
import Chatbot    from './components/Chatbot'
import Comparacao from './components/Comparacao'
import Fila       from './components/Fila'
import AuthScreen from './components/AuthScreen'

// Helper: adiciona Authorization em todas as requisições
const apiFetch = (url, opts = {}) => {
  const token = localStorage.getItem('scout_token')
  const headers = { ...(opts.headers || {}) }
  if (token) headers['Authorization'] = 'Bearer ' + token
  return fetch(url, { ...opts, headers })
}

// Expor globalmente para outros componentes usarem
window.apiFetch = apiFetch

export default function App() {
  const [usuario, setUsuario]       = useState(null)
  const [modoDemo, setModoDemo]     = useState(false)
  const [verificando, setVerificando] = useState(true)
  const [jogos, setJogos]           = useState([])
  const [jogoAberto, setJogoAberto] = useState(null)
  const [comparando, setComparando] = useState(false)
  const [verAnalise, setVerAnalise] = useState(false)

  // Verifica se há sessão salva ao iniciar
  useEffect(() => {
    const token = localStorage.getItem('scout_token')
    if (!token) { setVerificando(false); return }
    fetch('/api/auth/me', { headers: { Authorization: 'Bearer ' + token } })
      .then(r => r.json())
      .then(d => {
        if (d.usuario) setUsuario(d.usuario)
        else logout(false)
        setVerificando(false)
      })
      .catch(() => { logout(false); setVerificando(false) })
  }, [])

  const handleLogin = (user) => {
    setUsuario(user)
    setModoDemo(false)
  }

  const logout = (reload = true) => {
    localStorage.removeItem('scout_token')
    localStorage.removeItem('scout_usuario')
    setUsuario(null)
    setModoDemo(false)
    if (reload) setJogos([])
  }

  const entrarModoDemo = () => {
    setModoDemo(true)
  }

  const carregarJogos = async () => {
    try {
      const res = await apiFetch('/api/jogos')
      const dados = await res.json()
      setJogos(dados)
    } catch (e) { console.error('Erro ao carregar jogos:', e) }
  }

  useEffect(() => {
    if (usuario || modoDemo) {
      carregarJogos()
      const interval = setInterval(carregarJogos, 10000)
      return () => clearInterval(interval)
    }
  }, [usuario, modoDemo])

  const abrirJogo = async (id) => {
    try {
      const res  = await apiFetch(`/api/jogo/${id}`)
      const data = await res.json()
      setJogoAberto(data)
    } catch (e) { console.error(e) }
  }

  const deletarJogo = async (id, nome) => {
    if (!confirm(`Apagar "${nome}" do histórico?`)) return
    await apiFetch(`/api/deletar/${id}`, { method: 'DELETE' })
    carregarJogos()
  }

  const deletarTudo = async () => {
    if (!confirm('Apagar TODO o histórico? Esta ação não pode ser desfeita.')) return
    await apiFetch('/api/deletar_tudo', { method: 'DELETE' })
    carregarJogos()
  }

  // ── TELA DE CARREGAMENTO ──
  if (verificando) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="text-gray-500 text-sm">Carregando...</div>
      </div>
    )
  }

  // ── TELA DE LOGIN ──
  if (!usuario && !modoDemo) {
    return <AuthScreen onLogin={handleLogin} onModoDemo={entrarModoDemo} />
  }

  // Stats agregadas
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
      {/* Banner Modo Demo */}
      {modoDemo && (
        <div className="bg-gold/10 border-b border-gold/30 text-gold text-xs py-2 text-center">
          🎭 <span className="font-semibold">Modo Demo</span> — você está vendo dados públicos.
          <button onClick={() => setModoDemo(false)} className="ml-2 underline hover:text-yellow-200">
            Fazer login
          </button>
        </div>
      )}

      <Header
        totalJogos={jogos.length}
        mediaPosse={mediaPosse}
        formMaisUsada={formMaisUsada}
        zonaFracaTop={zonaFracaTop}
      />

      {/* Avatar do usuário */}
      <div className="max-w-7xl mx-auto px-6 mt-4 flex items-center justify-end gap-3">
        {usuario && (
          <>
            <div className="flex items-center gap-2 bg-bg-3 border border-border rounded-lg px-3 py-1.5">
              <div className="w-7 h-7 bg-gradient-to-br from-red-brand to-red-glow rounded-full flex items-center justify-center text-xs font-bold">
                {usuario.nome[0]?.toUpperCase()}
              </div>
              <div className="text-xs">
                <div className="text-white font-semibold">{usuario.nome}</div>
                <div className="text-gray-500 text-[10px]">{usuario.email}</div>
              </div>
            </div>
            <button
              onClick={() => logout()}
              className="text-xs text-gray-500 hover:text-red-brand border border-border hover:border-red-brand rounded-lg px-3 py-2 transition-colors flex items-center gap-1.5"
            >
              <LogOut className="w-3.5 h-3.5" />
              Sair
            </button>
          </>
        )}
      </div>

      <main className="max-w-7xl mx-auto px-6 py-6">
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

        {usuario && (
          <button
            onClick={() => setVerAnalise(true)}
            className="bg-gradient-to-r from-green-600 to-teal-500 hover:opacity-90 text-white px-5 py-2.5 rounded-lg font-semibold text-sm flex items-center gap-2 transition-opacity shadow-lg mb-4"
          >
            Analise de Dados
          </button>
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
      {verAnalise && <AnaliseDados onFechar={() => setVerAnalise(false)} />}
    </div>
  )
}