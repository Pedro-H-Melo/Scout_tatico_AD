# ⚽ Scout Tático — Frontend React

Interface moderna do Scout Tático construída com **React + Vite + Tailwind CSS**.

---

## 🚀 Como rodar

### 1. Instalar Node.js

Se você ainda não tem o Node.js instalado, baixe em: **https://nodejs.org**
Escolha a versão **LTS** (recomendada).

### 2. Abrir o terminal nesta pasta

```bash
cd scout-frontend
```

### 3. Instalar dependências (só na primeira vez)

```bash
npm install
```

### 4. Rodar o frontend

```bash
npm run dev
```

Vai abrir em: **http://localhost:5173**

### 5. Rodar o backend Python EM PARALELO

Em **OUTRO terminal**, rode o painel Python:

```bash
& "C:\Users\William Ruan\anaconda3\python.exe" painel_web.py
```

Pronto! O React (porta 5173) conversa automaticamente com o Python (porta 5000).

---

## 📁 Estrutura

```
scout-frontend/
├── src/
│   ├── App.jsx              # Componente principal
│   ├── main.jsx             # Entry point
│   ├── index.css            # Estilos globais + Tailwind
│   ├── components/
│   │   ├── Header.jsx       # Cabeçalho com stats
│   │   ├── UploadCard.jsx   # Upload de vídeo drag-and-drop
│   │   ├── JogosList.jsx    # Lista de jogos analisados
│   │   ├── JogoModal.jsx    # Detalhes do jogo (modal)
│   │   └── Chatbot.jsx      # Chatbot tático IA
│   └── lib/
│       └── utils.js         # Funções utilitárias
├── index.html
├── package.json
├── vite.config.js           # Configura proxy para o Python
├── tailwind.config.js       # Tema custom (cores Scout Tático)
└── postcss.config.js
```

---

## 🎨 Tecnologias

- **React 18** — biblioteca UI
- **Vite** — build tool ultrarrápido
- **Tailwind CSS** — utility-first CSS
- **Lucide React** — ícones modernos
- **Recharts** — gráficos (caso queira adicionar)

---

## 💡 Como funciona

O React não substitui o Python — eles trabalham juntos:

```
[ Usuário ] → React (porta 5173)
                ↓ chamadas API
            Python Flask (porta 5000) → SQLite, IA, vídeos
```

O `vite.config.js` tem um proxy que faz `/api/*` ir direto para o Python automaticamente.

---

## 🎯 Próximas melhorias possíveis

- Adicionar gráfico de evolução temporal das formações
- Comparar dois jogos lado a lado
- Modo claro / escuro
- Login para multi-usuários

---

Desenvolvido para o projeto A3 — Computação Gráfica e Realidade Virtual
