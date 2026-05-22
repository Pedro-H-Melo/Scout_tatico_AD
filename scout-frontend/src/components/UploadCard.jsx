import { useState, useRef, useEffect } from 'react'
import { Upload, Play, Loader2, CheckCircle2, XCircle } from 'lucide-react'

export default function UploadCard({ onJogoProcessado }) {
  const [arquivo, setArquivo] = useState(null)
  const [adversario, setAdversario] = useState('')
  const [dragOver, setDragOver] = useState(false)
  const [processando, setProcessando] = useState(false)
  const [progresso, setProgresso] = useState(0)
  const [mensagem, setMensagem] = useState('')
  const [erro, setErro] = useState('')
  const inputRef = useRef(null)
  const pollingRef = useRef(null)

  useEffect(() => () => clearInterval(pollingRef.current), [])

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

  const iniciar = async () => {
    if (!arquivo) return
    setProcessando(true)
    setProgresso(0)
    setErro('')
    setMensagem('Enviando vídeo...')

    const fd = new FormData()
    fd.append('video', arquivo)
    fd.append('adversario', adversario.trim() || 'Adversário')

    try {
      const res  = await fetch('/api/upload_video', { method: 'POST', body: fd })
      const data = await res.json()
      if (data.erro) { setErro(data.erro); setProcessando(false); return }
      pollingRef.current = setInterval(verificarStatus, 2000)
    } catch (e) {
      setErro('Erro ao enviar vídeo: ' + e.message)
      setProcessando(false)
    }
  }

  const verificarStatus = async () => {
    try {
      const res  = await fetch('/api/status_processamento')
      const data = await res.json()
      setProgresso(data.progresso || 0)
      setMensagem(data.mensagem || '')
      if (!data.rodando) {
        clearInterval(pollingRef.current)
        if (data.progresso >= 100 && !data.erro) {
          setMensagem('✅ Concluído!')
          setTimeout(() => { reset(); onJogoProcessado?.() }, 1500)
        } else if (data.erro) {
          setErro(data.erro)
          setProcessando(false)
        }
      }
    } catch (e) { console.error(e) }
  }

  const reset = () => {
    setArquivo(null)
    setAdversario('')
    setProcessando(false)
    setProgresso(0)
    setMensagem('')
    setErro('')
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
            Arraste o vídeo ou clique para selecionar — análise rodando em background
          </p>
        </div>

        {!processando ? (
          <div className="flex flex-col md:flex-row gap-3 max-w-3xl mx-auto">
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
            <button
              onClick={iniciar}
              disabled={!arquivo}
              className="bg-red-brand hover:bg-red-glow disabled:bg-bg-3 disabled:text-gray-600 text-white px-6 py-3 rounded-lg font-semibold text-sm flex items-center justify-center gap-2 transition-colors"
            >
              <Play className="w-4 h-4" />
              Processar
            </button>
          </div>
        ) : (
          <div className="max-w-3xl mx-auto">
            <div className="flex items-center gap-3 mb-3">
              {erro ? (
                <XCircle className="w-5 h-5 text-red-brand" />
              ) : progresso >= 100 ? (
                <CheckCircle2 className="w-5 h-5 text-green-brand" />
              ) : (
                <Loader2 className="w-5 h-5 text-red-brand animate-spin" />
              )}
              <span className="text-sm text-gray-300 flex-1 truncate">{erro || mensagem}</span>
              <span className="text-sm font-bold text-red-brand">{progresso}%</span>
            </div>
            <div className="bg-bg-3 rounded-full h-2 overflow-hidden">
              <div
                className="bg-gradient-to-r from-red-brand to-red-glow h-full rounded-full transition-all duration-500"
                style={{ width: `${progresso}%` }}
              />
            </div>
          </div>
        )}
      </div>
    </section>
  )
}
