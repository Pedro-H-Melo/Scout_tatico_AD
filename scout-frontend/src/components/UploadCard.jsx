import { useState, useRef } from 'react'
import { Upload, Play, CheckCircle2, XCircle, Palette } from 'lucide-react'

// Cores comuns de camisas de futebol
const CORES_CAMISA = [
  { hex: '#E53935', nome: 'Vermelho' },
  { hex: '#FFFFFF', nome: 'Branco' },
  { hex: '#1976D2', nome: 'Azul' },
  { hex: '#FBC02D', nome: 'Amarelo' },
  { hex: '#000000', nome: 'Preto' },
  { hex: '#388E3C', nome: 'Verde' },
  { hex: '#7B1FA2', nome: 'Roxo' },
  { hex: '#FF6F00', nome: 'Laranja' },
  { hex: '#01579B', nome: 'Azul Marinho' },
  { hex: '#6D4C41', nome: 'Marrom' },
]

export default function UploadCard({ onJogoProcessado }) {
  const [arquivo, setArquivo]       = useState(null)
  const [adversario, setAdversario] = useState('')
  const [corAdv, setCorAdv]         = useState('')
  const [dragOver, setDragOver]     = useState(false)
  const [enviando, setEnviando]     = useState(false)
  const [mensagem, setMensagem]     = useState('')
  const [sucesso, setSucesso]       = useState(false)
  const inputRef = useRef(null)

  const handleDrop = (e) => {
    e.preventDefault()
    setDragOver(false)
    const f = e.dataTransfer.files[0]
    if (f && f.type.startsWith('video/')) setArquivo(f)
  }

  const handleSelect = (e) => {
    const f = e.target.files[0]
    if (f) setArquivo(f)
  }

  const enviar = async () => {
    if (!arquivo) return
    setEnviando(true)
    setMensagem('Enviando vídeo para a fila...')
    setSucesso(false)

    const fd = new FormData()
    fd.append('video', arquivo)
    fd.append('adversario', adversario.trim() || 'Adversário')
    if (corAdv) fd.append('cor_adv', corAdv)

    try {
      const res  = await fetch('/api/upload_video', { method: 'POST', body: fd })
      const data = await res.json()
      if (data.erro) {
        setMensagem('❌ ' + data.erro)
        setSucesso(false)
      } else {
        setMensagem(data.mensagem + (data.posicao > 0 ? ` Você é o #${data.posicao} na fila.` : ''))
        setSucesso(true)
        setTimeout(() => {
          reset()
          if (onJogoProcessado) onJogoProcessado()
        }, 3000)
      }
    } catch (e) {
      setMensagem('❌ Erro ao enviar: ' + e.message)
      setSucesso(false)
    } finally {
      setEnviando(false)
    }
  }

  const reset = () => {
    setArquivo(null)
    setAdversario('')
    setCorAdv('')
    setMensagem('')
    setSucesso(false)
    if (inputRef.current) inputRef.current.value = ''
  }

  return (
    <section className="mb-10 animate-slide-up">
      <div
        className={`card card-hover p-8 border-dashed transition-all ${
          dragOver ? 'border-red-brand bg-red-brand/5' : ''
        }`}
        onDragOver={(e) => { e.preventDefault(); setDragOver(true) }}
        onDragLeave={() => setDragOver(false)}
        onDrop={handleDrop}
      >
        <div className="text-center mb-6">
          <div className="inline-flex items-center justify-center w-14 h-14 bg-red-brand/10 border border-red-brand/30 rounded-2xl mb-3">
            <Upload className="w-7 h-7 text-red-brand" />
          </div>
          <h2 className="text-2xl font-bold mb-1">Analisar Novo Vídeo</h2>
          <p className="text-gray-500 text-sm">
            Arraste o vídeo ou clique para selecionar — vai entrar na fila de processamento
          </p>
        </div>

        {/* Linha 1: vídeo + adversário */}
        <div className="flex flex-col md:flex-row gap-3 max-w-3xl mx-auto mb-3">
          <label className="flex items-center gap-2 bg-bg-3 border border-border hover:border-border-light rounded-lg px-4 py-3 cursor-pointer transition-colors flex-1 min-w-0">
            <Upload className="w-4 h-4 text-gray-400 shrink-0" />
            <span className="text-sm text-gray-300 truncate">
              {arquivo ? arquivo.name : 'Selecionar vídeo...'}
            </span>
            <input ref={inputRef} type="file" accept="video/*" className="hidden" onChange={handleSelect} />
          </label>
          <input
            type="text"
            value={adversario}
            onChange={(e) => setAdversario(e.target.value)}
            placeholder="Nome do adversário"
            className="bg-bg-3 border border-border focus:border-red-brand/50 rounded-lg px-4 py-3 text-sm outline-none transition-colors min-w-[200px]"
          />
        </div>

        {/* Linha 2: cor da camisa */}
        <div className="max-w-3xl mx-auto mb-3">
          <div className="flex items-center gap-2 mb-2">
            <Palette className="w-4 h-4 text-gray-500" />
            <label className="text-xs text-gray-400">
              Cor da camisa do adversário (opcional, mas recomendado):
            </label>
          </div>
          <div className="flex flex-wrap gap-2">
            {CORES_CAMISA.map((c) => (
              <button
                key={c.hex}
                type="button"
                onClick={() => setCorAdv(corAdv === c.hex ? '' : c.hex)}
                className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg border text-xs transition-all ${
                  corAdv === c.hex
                    ? 'border-red-brand bg-red-brand/10 scale-105'
                    : 'border-border hover:border-border-light'
                }`}
                title={c.nome}
              >
                <span
                  className="w-4 h-4 rounded-full border border-white/30"
                  style={{ background: c.hex }}
                />
                <span className={corAdv === c.hex ? 'text-white font-semibold' : 'text-gray-400'}>
                  {c.nome}
                </span>
              </button>
            ))}
            {corAdv && (
              <button
                type="button"
                onClick={() => setCorAdv('')}
                className="text-xs text-gray-500 hover:text-red-brand px-2 py-1.5"
              >
                Limpar
              </button>
            )}
          </div>
        </div>

        {/* Botão */}
        <div className="flex justify-center max-w-3xl mx-auto">
          <button
            onClick={enviar}
            disabled={!arquivo || enviando}
            className="bg-red-brand hover:bg-red-glow disabled:bg-bg-3 disabled:text-gray-600 text-white px-8 py-3 rounded-lg font-semibold text-sm flex items-center justify-center gap-2 transition-colors"
          >
            <Play className="w-4 h-4" />
            {enviando ? 'Enviando...' : 'Adicionar à Fila'}
          </button>
        </div>

        {mensagem && (
          <div className={`mt-4 max-w-3xl mx-auto p-3 rounded-lg border flex items-center gap-2 text-sm ${
            sucesso
              ? 'bg-green-brand/10 border-green-brand/30 text-green-brand'
              : 'bg-red-brand/10 border-red-brand/30 text-red-brand'
          }`}>
            {sucesso ? <CheckCircle2 className="w-4 h-4 shrink-0" /> : <XCircle className="w-4 h-4 shrink-0" />}
            <span>{mensagem}</span>
          </div>
        )}
      </div>
    </section>
  )
}