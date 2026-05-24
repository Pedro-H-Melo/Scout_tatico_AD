import { useState } from 'react'
import { Lock, Mail, User, Eye, EyeOff, ArrowRight, AlertCircle, Loader2 } from 'lucide-react'

export default function AuthScreen({ onLogin, onModoDemo }) {
  const [aba, setAba]           = useState('login') // login | cadastro
  const [email, setEmail]       = useState('')
  const [senha, setSenha]       = useState('')
  const [nome, setNome]         = useState('')
  const [mostrar, setMostrar]   = useState(false)
  const [erro, setErro]         = useState('')
  const [enviando, setEnviando] = useState(false)

  const submit = async (e) => {
    e?.preventDefault?.()
    setErro('')
    setEnviando(true)

    const url    = aba === 'login' ? '/api/auth/login' : '/api/auth/cadastrar'
    const body   = aba === 'login'
      ? { email, senha }
      : { email, senha, nome }

    try {
      const res  = await fetch(url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      })
      const data = await res.json()
      if (!res.ok) {
        setErro(data.erro || 'Erro desconhecido')
      } else {
        // Salva o token e usuário no localStorage
        localStorage.setItem('scout_token',   data.token)
        localStorage.setItem('scout_usuario', JSON.stringify(data.usuario))
        onLogin(data.usuario, data.token)
      }
    } catch (e) {
      setErro('Erro de conexão: ' + e.message)
    } finally {
      setEnviando(false)
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center p-4">
      <div className="w-full max-w-md">
        {/* Logo */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-16 h-16 bg-gradient-to-br from-red-brand to-red-glow rounded-2xl mb-4 shadow-lg shadow-red-brand/30">
            <span className="text-3xl">⚽</span>
          </div>
          <h1 className="text-3xl font-bold mb-1">Scout Tático</h1>
          <p className="text-gray-500 text-sm">Análise de Futebol por IA</p>
        </div>

        {/* Card */}
        <div className="card p-6 space-y-5">
          {/* Tabs */}
          <div className="flex bg-bg-3 rounded-lg p-1">
            <button
              onClick={() => { setAba('login'); setErro('') }}
              className={`flex-1 py-2 rounded-md text-sm font-semibold transition-colors ${
                aba === 'login' ? 'bg-red-brand text-white' : 'text-gray-400 hover:text-white'
              }`}
            >
              Entrar
            </button>
            <button
              onClick={() => { setAba('cadastro'); setErro('') }}
              className={`flex-1 py-2 rounded-md text-sm font-semibold transition-colors ${
                aba === 'cadastro' ? 'bg-red-brand text-white' : 'text-gray-400 hover:text-white'
              }`}
            >
              Cadastrar
            </button>
          </div>

          {/* Form */}
          <form onSubmit={submit} className="space-y-3">
            {aba === 'cadastro' && (
              <Campo icon={User} label="Nome completo" type="text" value={nome} onChange={setNome} placeholder="Seu nome" />
            )}
            <Campo icon={Mail} label="Email" type="email" value={email} onChange={setEmail} placeholder="treinador@email.com" />

            <div className="space-y-1">
              <label className="text-xs text-gray-500 uppercase tracking-wider">Senha</label>
              <div className="flex items-center bg-bg-3 border border-border focus-within:border-red-brand/50 rounded-lg px-3 transition-colors">
                <Lock className="w-4 h-4 text-gray-500" />
                <input
                  type={mostrar ? 'text' : 'password'}
                  value={senha}
                  onChange={(e) => setSenha(e.target.value)}
                  placeholder="Mínimo 6 caracteres"
                  className="flex-1 bg-transparent border-none outline-none text-sm py-2.5 px-2 placeholder-gray-600"
                  required
                />
                <button
                  type="button"
                  onClick={() => setMostrar(!mostrar)}
                  className="text-gray-500 hover:text-white p-1"
                >
                  {mostrar ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
            </div>

            {erro && (
              <div className="bg-red-brand/10 border border-red-brand/30 rounded-lg p-3 flex items-center gap-2 text-sm text-red-brand">
                <AlertCircle className="w-4 h-4 shrink-0" />
                <span>{erro}</span>
              </div>
            )}

            <button
              type="submit"
              disabled={enviando}
              className="w-full bg-red-brand hover:bg-red-glow disabled:bg-bg-3 disabled:text-gray-600 text-white py-3 rounded-lg font-semibold text-sm flex items-center justify-center gap-2 transition-colors"
            >
              {enviando ? (
                <Loader2 className="w-4 h-4 animate-spin" />
              ) : (
                <>
                  {aba === 'login' ? 'Entrar' : 'Criar Conta'}
                  <ArrowRight className="w-4 h-4" />
                </>
              )}
            </button>
          </form>

          {/* Divider */}
          <div className="flex items-center gap-3">
            <div className="flex-1 h-px bg-border" />
            <span className="text-[10px] text-gray-600 uppercase tracking-widest">ou</span>
            <div className="flex-1 h-px bg-border" />
          </div>

          <button
            onClick={onModoDemo}
            className="w-full bg-bg-3 hover:bg-border text-gray-300 py-2.5 rounded-lg font-semibold text-sm transition-colors"
          >
            🎭 Continuar como Convidado (Modo Demo)
          </button>
        </div>

        <p className="text-center text-xs text-gray-600 mt-6">
          ⚽ Scout Tático — Análise de Futebol por Inteligência Artificial
        </p>
      </div>
    </div>
  )
}

function Campo({ icon: Icon, label, type, value, onChange, placeholder }) {
  return (
    <div className="space-y-1">
      <label className="text-xs text-gray-500 uppercase tracking-wider">{label}</label>
      <div className="flex items-center bg-bg-3 border border-border focus-within:border-red-brand/50 rounded-lg px-3 transition-colors">
        <Icon className="w-4 h-4 text-gray-500" />
        <input
          type={type}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          placeholder={placeholder}
          className="flex-1 bg-transparent border-none outline-none text-sm py-2.5 px-2 placeholder-gray-600"
          required
        />
      </div>
    </div>
  )
}
