import { useState, useEffect, useRef } from 'react'
import { Send, Bot, User, RefreshCw } from 'lucide-react'

const SUGESTOES = [
  { icon: '📐', txt: 'Qual a formação principal do adversário e como ela se comporta?', label: 'Formação' },
  { icon: '⚠️', txt: 'Quais são os pontos fracos do adversário que posso explorar?', label: 'Pontos Fracos' },
  { icon: '🎯', txt: 'Qual formação devo usar para neutralizar o adversário?', label: 'Como Enfrentar' },
  { icon: '⚡', txt: 'Por onde devo atacar para criar mais oportunidades de gol?', label: 'Por Onde Atacar' },
  { icon: '📊', txt: 'Qual foi a posse de bola e o estilo de jogo do adversário?', label: 'Estatísticas' },
  { icon: '🗺️', txt: 'Quais zonas do campo o adversário menos cobre?', label: 'Zonas Fracas' },
]

export default function Chatbot({ jogos }) {
  const [mensagens, setMensagens] = useState([{
    role: 'assistant',
    content: 'Olá, treinador! Sou seu assistente tático com IA. Pergunte sobre formações, zonas de pressão, pontos fracos do adversário e sugestões de como vencer.\n\nO que você quer saber?',
    time: agora(),
  }])
  const [input, setInput] = useState('')
  const [jogoId, setJogoId] = useState('')
  const [digitando, setDigitando] = useState(false)
  const chatRef = useRef(null)
  const textRef = useRef(null)

  useEffect(() => {
    chatRef.current?.scrollTo({ top: chatRef.current.scrollHeight, behavior: 'smooth' })
  }, [mensagens, digitando])

  const ajustarAltura = () => {
    if (textRef.current) {
      textRef.current.style.height = 'auto'
      textRef.current.style.height = Math.min(textRef.current.scrollHeight, 120) + 'px'
    }
  }

  const enviar = async () => {
    const pergunta = input.trim()
    if (!pergunta || digitando) return

    const novasMsgs = [...mensagens, { role: 'user', content: pergunta, time: agora() }]
    setMensagens(novasMsgs)
    setInput('')
    if (textRef.current) textRef.current.style.height = 'auto'
    setDigitando(true)

    try {
      const res  = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          pergunta,
          jogo_id:   jogoId || null,
          historico: novasMsgs.slice(-10).map(m => ({ role: m.role, content: m.content })),
        })
      })
      const data = await res.json()
      setMensagens(prev => [...prev, { role: 'assistant', content: data.resposta, time: agora() }])
    } catch (e) {
      setMensagens(prev => [...prev, { role: 'assistant', content: 'Erro ao conectar. Tente novamente.', time: agora() }])
    } finally {
      setDigitando(false)
    }
  }

  const enviarSugestao = (txt) => {
    setInput(txt)
    setTimeout(() => {
      setInput('')
      const m = [...mensagens, { role: 'user', content: txt, time: agora() }]
      setMensagens(m)
      setDigitando(true)
      fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          pergunta: txt,
          jogo_id: jogoId || null,
          historico: m.slice(-10).map(x => ({ role: x.role, content: x.content })),
        })
      })
        .then(r => r.json())
        .then(d => setMensagens(prev => [...prev, { role: 'assistant', content: d.resposta, time: agora() }]))
        .catch(() => setMensagens(prev => [...prev, { role: 'assistant', content: 'Erro ao conectar.', time: agora() }]))
        .finally(() => setDigitando(false))
    }, 50)
  }

  const limpar = () => {
    setMensagens([{
      role: 'assistant',
      content: 'Conversa reiniciada. Como posso ajudar, treinador?',
      time: agora(),
    }])
  }

  return (
    <section className="mb-10 animate-slide-up">
      <div className="flex items-center gap-3 mb-4">
        <div className="w-11 h-11 bg-gradient-to-br from-red-brand to-red-glow rounded-xl flex items-center justify-center shadow-lg shadow-red-brand/30">
          <Bot className="w-6 h-6 text-white" />
        </div>
        <div>
          <h2 className="text-xl font-bold">Assistente Tático IA</h2>
          <p className="text-xs text-gray-500">Pergunte sobre os jogos e receba insights táticos em tempo real</p>
        </div>
      </div>

      <div className="card p-3 mb-3 flex items-center gap-3">
        <span className="text-xs text-gray-500 shrink-0">🎯 Jogo:</span>
        <select
          value={jogoId}
          onChange={(e) => setJogoId(e.target.value)}
          className="bg-bg-3 border border-border rounded-lg px-3 py-1.5 text-sm flex-1 outline-none focus:border-red-brand/50"
        >
          <option value="">Todos os jogos analisados</option>
          {jogos.map(j => (
            <option key={j.id} value={j.id}>{j.adversario} — {j.data}</option>
          ))}
        </select>
        <button onClick={limpar} className="text-xs text-gray-500 hover:text-red-brand border border-border hover:border-red-brand rounded-lg px-3 py-1.5 transition-colors flex items-center gap-1.5">
          <RefreshCw className="w-3.5 h-3.5" />
          Limpar
        </button>
      </div>

      <div ref={chatRef} className="card p-6 h-[480px] overflow-y-auto flex flex-col gap-5">
        {mensagens.map((m, i) => <Mensagem key={i} msg={m} />)}
        {digitando && <DigitandoIndicator />}
      </div>

      <div className="mt-3 card p-3 flex items-end gap-2 focus-within:border-red-brand/50 transition-colors">
        <textarea
          ref={textRef}
          rows={1}
          value={input}
          onChange={(e) => { setInput(e.target.value); ajustarAltura() }}
          onKeyDown={(e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); enviar() } }}
          placeholder="Pergunte sobre formações, pontos fracos, estatísticas..."
          className="flex-1 bg-transparent border-none outline-none text-sm resize-none placeholder-gray-600 max-h-[120px]"
        />
        <button
          onClick={enviar}
          disabled={!input.trim() || digitando}
          className="w-10 h-10 bg-red-brand hover:bg-red-glow disabled:bg-bg-3 disabled:text-gray-600 text-white rounded-lg flex items-center justify-center transition-colors shrink-0"
        >
          <Send className="w-4 h-4" />
        </button>
      </div>

      <div className="mt-3 flex flex-wrap gap-2">
        <span className="text-xs text-gray-500 self-center mr-1">Sugestões:</span>
        {SUGESTOES.map((s, i) => (
          <button
            key={i}
            onClick={() => enviarSugestao(s.txt)}
            className="bg-bg-2 hover:bg-red-brand/10 border border-border hover:border-red-brand text-xs text-gray-400 hover:text-red-brand rounded-full px-3 py-1.5 transition-colors"
          >
            {s.icon} {s.label}
          </button>
        ))}
      </div>
    </section>
  )
}

function Mensagem({ msg }) {
  const isUser = msg.role === 'user'
  return (
    <div className={`flex gap-3 max-w-[85%] ${isUser ? 'self-end flex-row-reverse' : ''} animate-fade-in`}>
      <div className={`w-9 h-9 rounded-xl shrink-0 flex items-center justify-center ${
        isUser ? 'bg-bg-3' : 'bg-gradient-to-br from-red-brand/30 to-red-brand/10 border border-red-brand/40'
      }`}>
        {isUser ? <User className="w-4 h-4 text-gray-400" /> : <Bot className="w-4 h-4 text-red-brand" />}
      </div>
      <div className="min-w-0">
        <div className={`px-4 py-3 rounded-2xl text-sm leading-relaxed whitespace-pre-wrap ${
          isUser
            ? 'bg-red-brand/10 border border-red-brand/25 rounded-tr-sm'
            : 'bg-bg-3 border border-border rounded-tl-sm'
        }`}>
          {msg.content}
        </div>
        <div className={`text-[10px] text-gray-600 mt-1 ${isUser ? 'text-right' : ''}`}>
          {isUser ? 'Você' : 'Scout Tático IA'} · {msg.time}
        </div>
      </div>
    </div>
  )
}

function DigitandoIndicator() {
  return (
    <div className="flex gap-3 max-w-[85%] animate-fade-in">
      <div className="w-9 h-9 rounded-xl shrink-0 bg-gradient-to-br from-red-brand/30 to-red-brand/10 border border-red-brand/40 flex items-center justify-center">
        <Bot className="w-4 h-4 text-red-brand" />
      </div>
      <div className="bg-bg-3 border border-border rounded-2xl rounded-tl-sm px-4 py-3 flex items-center">
        <span className="typing-dot" />
        <span className="typing-dot" />
        <span className="typing-dot" />
      </div>
    </div>
  )
}

function agora() {
  return new Date().toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' })
}
