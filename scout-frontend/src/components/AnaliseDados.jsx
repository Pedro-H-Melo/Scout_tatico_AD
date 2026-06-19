import { useState, useEffect } from 'react'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, PieChart, Pie, Cell, LineChart, Line, Legend } from 'recharts'

const CORES = ['#e63946', '#457b9d', '#2a9d8f', '#e9c46a', '#f4a261', '#264653']

export default function AnaliseDados({ onFechar }) {
  const [dados, setDados] = useState(null)
  const [carregando, setCarregando] = useState(true)
  const [erro, setErro] = useState(null)

  useEffect(() => {
    const token = localStorage.getItem('scout_token')
    const headers = token ? { 'Authorization': 'Bearer ' + token } : {}
    
    fetch('/api/analise/geral', { headers })
      .then(r => r.json())
      .then(d => {
        if (d.erro) setErro(d.erro)
        else setDados(d)
        setCarregando(false)
      })
      .catch(() => {
        setErro('Erro ao carregar dados de analise')
        setCarregando(false)
      })
  }, [])

  if (carregando) return (
    <div className="fixed inset-0 bg-black/80 flex items-center justify-center z-50">
      <div className="text-white">Carregando analise...</div>
    </div>
  )

  if (erro) return (
    <div className="fixed inset-0 bg-black/80 flex items-center justify-center z-50">
      <div className="bg-bg-3 border border-border rounded-xl p-8 text-center">
        <p className="text-red-400 mb-4">{erro}</p>
        <button onClick={onFechar} className="text-gray-400 hover:text-white">Fechar</button>
      </div>
    </div>
  )

  const dadosFormacoes = Object.entries(dados.formacoes).map(([name, value]) => ({ name, value }))
  const dadosZonasPressao = Object.entries(dados.zonas_pressao).map(([name, value]) => ({ name, value }))
  const dadosZonasFracas = Object.entries(dados.zonas_fracas).map(([name, value]) => ({ name, value }))
  const dadosEstilos = Object.entries(dados.estilos).map(([name, value]) => ({ name, value }))
  const dadosPosse = dados.jogos.map((j, i) => ({
    name: `${j.adversario} #${i + 1}`,
    posse: j.posse_adv
  }))

  return (
    <div className="fixed inset-0 bg-black/80 z-50 overflow-y-auto">
      <div className="max-w-6xl mx-auto px-6 py-8">

        {/* Header */}
        <div className="flex items-center justify-between mb-8">
          <div>
            <h2 className="text-2xl font-bold text-white">Analise de Dados</h2>
            <p className="text-gray-400 text-sm mt-1">
              {dados.total_jogos} jogo(s) | {dados.adversarios_unicos} adversario(s)
            </p>
          </div>
          <button
            onClick={onFechar}
            className="text-gray-400 hover:text-white border border-border hover:border-white rounded-lg px-4 py-2 text-sm transition-colors"
          >
            Fechar
          </button>
        </div>

        {/* Cards resumo */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
          {[
            { label: 'Posse Media', valor: `${dados.posse_media}%` },
            { label: 'Posse Maxima', valor: `${dados.posse_maxima}%` },
            { label: 'Posse Minima', valor: `${dados.posse_minima}%` },
            { label: 'Formacao Dominante', valor: dados.formacao_dominante },
          ].map((card, i) => (
            <div key={i} className="bg-bg-3 border border-border rounded-xl p-4">
              <p className="text-gray-500 text-xs mb-1">{card.label}</p>
              <p className="text-white font-bold text-xl">{card.valor}</p>
            </div>
          ))}
        </div>

        {/* Grafico posse por jogo */}
        <div className="bg-bg-3 border border-border rounded-xl p-6 mb-6">
          <h3 className="text-white font-semibold mb-4">Posse de Bola por Jogo</h3>
          <ResponsiveContainer width="100%" height={250}>
            <LineChart data={dadosPosse}>
              <XAxis dataKey="name" tick={{ fill: '#888', fontSize: 11 }} />
              <YAxis domain={[0, 100]} tick={{ fill: '#888', fontSize: 11 }} />
              <Tooltip contentStyle={{ background: '#1a1a1a', border: '1px solid #333' }} />
              <Line type="monotone" dataKey="posse" stroke="#e63946" strokeWidth={2} dot={{ fill: '#e63946' }} name="Posse %" />
            </LineChart>
          </ResponsiveContainer>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-6">

          {/* Formacoes */}
          <div className="bg-bg-3 border border-border rounded-xl p-6">
            <h3 className="text-white font-semibold mb-4">Formacoes Mais Usadas</h3>
            <ResponsiveContainer width="100%" height={220}>
              <BarChart data={dadosFormacoes}>
                <XAxis dataKey="name" tick={{ fill: '#888', fontSize: 11 }} />
                <YAxis tick={{ fill: '#888', fontSize: 11 }} />
                <Tooltip contentStyle={{ background: '#1a1a1a', border: '1px solid #333' }} />
                <Bar dataKey="value" name="Jogos" fill="#e63946" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>

          {/* Estilos */}
          <div className="bg-bg-3 border border-border rounded-xl p-6">
            <h3 className="text-white font-semibold mb-4">Estilos de Jogo</h3>
            <ResponsiveContainer width="100%" height={220}>
              <PieChart>
                <Pie data={dadosEstilos} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={80} label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}>
                  {dadosEstilos.map((_, i) => <Cell key={i} fill={CORES[i % CORES.length]} />)}
                </Pie>
                <Tooltip contentStyle={{ background: '#1a1a1a', border: '1px solid #333' }} />
              </PieChart>
            </ResponsiveContainer>
          </div>

          {/* Zonas pressao */}
          <div className="bg-bg-3 border border-border rounded-xl p-6">
            <h3 className="text-white font-semibold mb-4">Zonas de Pressao</h3>
            <ResponsiveContainer width="100%" height={220}>
              <BarChart data={dadosZonasPressao} layout="vertical">
                <XAxis type="number" tick={{ fill: '#888', fontSize: 11 }} />
                <YAxis dataKey="name" type="category" tick={{ fill: '#888', fontSize: 10 }} width={120} />
                <Tooltip contentStyle={{ background: '#1a1a1a', border: '1px solid #333' }} />
                <Bar dataKey="value" name="Jogos" fill="#457b9d" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>

          {/* Zonas fracas */}
          <div className="bg-bg-3 border border-border rounded-xl p-6">
            <h3 className="text-white font-semibold mb-4">Zonas Fracas Recorrentes</h3>
            <ResponsiveContainer width="100%" height={220}>
              <BarChart data={dadosZonasFracas} layout="vertical">
                <XAxis type="number" tick={{ fill: '#888', fontSize: 11 }} />
                <YAxis dataKey="name" type="category" tick={{ fill: '#888', fontSize: 10 }} width={120} />
                <Tooltip contentStyle={{ background: '#1a1a1a', border: '1px solid #333' }} />
                <Bar dataKey="value" name="Jogos" fill="#2a9d8f" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>

        </div>

        {/* Tabela de jogos */}
        <div className="bg-bg-3 border border-border rounded-xl p-6">
          <h3 className="text-white font-semibold mb-4">Historico de Jogos</h3>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-gray-500 border-b border-border">
                  <th className="text-left py-2 pr-4">Data</th>
                  <th className="text-left py-2 pr-4">Adversario</th>
                  <th className="text-left py-2 pr-4">Formacao</th>
                  <th className="text-left py-2 pr-4">Posse</th>
                  <th className="text-left py-2 pr-4">Estilo</th>
                  <th className="text-left py-2">Zona Fraca</th>
                </tr>
              </thead>
              <tbody>
                {dados.jogos.map((j, i) => (
                  <tr key={i} className="border-b border-border/50 hover:bg-white/5">
                    <td className="py-2 pr-4 text-gray-400">{j.data}</td>
                    <td className="py-2 pr-4 text-white font-medium">{j.adversario}</td>
                    <td className="py-2 pr-4 text-red-400">{j.formacao}</td>
                    <td className="py-2 pr-4 text-white">{j.posse_adv}%</td>
                    <td className="py-2 pr-4 text-gray-400 text-xs">{j.estilo}</td>
                    <td className="py-2 text-gray-400 text-xs">{j.zona_fraca}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

      </div>
    </div>
  )
}