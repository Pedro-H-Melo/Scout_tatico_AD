# ⚽ Scout Tático

> **Análise tática profissional de futebol por Inteligência Artificial** — sistema multi-usuário que detecta jogadores, identifica formações, gera relatórios automáticos e oferece chatbot tático com IA para treinadores.

![Tech](https://img.shields.io/badge/Python-3.11-blue?logo=python)
![Tech](https://img.shields.io/badge/React-18-61DAFB?logo=react)
![Tech](https://img.shields.io/badge/Tailwind-3.4-38B2AC?logo=tailwindcss)
![Tech](https://img.shields.io/badge/YOLOv8-Ultralytics-purple)
![Tech](https://img.shields.io/badge/JWT-Auth-orange)

---

## 🎯 A Problemática

O futebol moderno passou por uma revolução nos últimos anos. A análise tática baseada em dados deixou de ser um diferencial e se tornou uma necessidade competitiva.

Segundo a CBF, existem mais de **29.000 clubes registrados no Brasil**. A grande maioria desses clubes não possui nenhuma ferramenta de análise tática automatizada — o processo ainda é feito manualmente, com treinadores assistindo horas de vídeo para tentar identificar padrões do adversário.

Esse processo manual apresenta **três problemas críticos**:

### ⏱️ Primeiro — Eficiência
Um analista humano leva em média **8 a 12 horas por semana** para analisar um adversário. Esse tempo poderia ser usado no treinamento.

### 🎯 Segundo — Precisão
A análise humana é subjetiva e sujeita a erros de percepção. Padrões táticos repetitivos podem passar despercebidos sem um sistema automatizado.

### 📊 Terceiro — Acessibilidade
O conhecimento tático fica centralizado em poucos profissionais especializados, sem uma forma padronizada de registrar e comparar análises ao longo do tempo.

### ❓ Pergunta de Pesquisa

> **É possível automatizar a análise tática de futebol com precisão suficiente para apoiar a tomada de decisão de treinadores?**

O **Scout Tático** foi desenvolvido para responder exatamente essa pergunta.

---

## ✨ Funcionalidades

### 🤖 Inteligência Artificial
- Detecção **YOLOv8** treinada com **2.899 imagens** — **98,9% de precisão**
- Classificação automática de times por cor (K-Means)
- **Seletor de cor da camisa** — usuário escolhe a cor do adversário
- Detecção automática de formações (4-3-3, 4-4-2, 3-5-2, 5-4-1, 3-4-3...)
- **Chatbot tático IA** com Llama 3.3 70B (gratuito via Groq)
- Histórico de conversa preservado

### 📊 Análise Tática Visual
- 🔥 **Heatmap de movimentação** — onde cada time atuou no campo
- ⏱️ **Timeline de formações** — como o adversário mudou durante o jogo
- 🎯 **Visualização da formação** — foto real + esquema tático em SVG
- ⚔️ **Comparação de jogos** lado a lado
- 🗺️ Mapa de pressão por 9 zonas do campo
- ⚠️ Pontos fracos automáticos + sugestões táticas
- 📸 Captura visual da formação com linhas conectando jogadores

### 🔐 Sistema Multi-usuário
- Login e cadastro com **bcrypt + JWT**
- Cada treinador tem **histórico próprio** (privado)
- Sessão persistente de 7 dias
- **Modo Demo** público para demonstração sem cadastro

### 🌐 Painel Web Profissional
- Interface moderna em **React + Tailwind CSS**
- Upload drag-and-drop de vídeo (sem terminal)
- **Sistema de fila** — múltiplos usuários ao mesmo tempo
- Acesso público via **ngrok** (qualquer rede do mundo)
- Histórico salvo em **SQLite**
- Exportação em **PDF profissional**
- Processamento em background

---

## 🛠️ Stack Tecnológica

### Backend
**Python · Flask · YOLOv8 · OpenCV · NumPy · scikit-learn · SQLite · bcrypt · PyJWT · ReportLab · pyngrok · Groq API**

### Frontend
**React 18 · Vite · Tailwind CSS · Lucide Icons**

---

## 📦 Como Rodar

### Pré-requisitos
- Python 3.11+ (Anaconda recomendado)
- Node.js 18+
- Chave gratuita do [Groq](https://console.groq.com/keys)
- Conta gratuita no [ngrok](https://dashboard.ngrok.com/) (para acesso público)

### Configuração

**1. Clone o repositório**
```bash
git clone https://github.com/WilliamRuan18/Scout_tatico.git
cd Scout_tatico
```

**2. Crie o arquivo `.env`** com:
```env
GROQ_API_KEY=gsk_sua_chave_groq_aqui
NGROK_AUTHTOKEN=seu_token_ngrok_aqui
JWT_SECRET=qualquer_segredo_aleatorio_seguro
```

**3. Instale dependências Python**
```bash
pip install ultralytics opencv-python numpy flask python-dotenv reportlab bcrypt PyJWT pyngrok
```

**4. Inicie o backend**
```bash
python painel_web.py
```

**5. Em outro terminal, inicie o frontend**
```bash
cd scout-frontend
npm install
npm run dev
```

**6. Acesse: http://localhost:5173**

### 🔐 Primeiro acesso

Crie sua conta clicando em **"Cadastrar"** na tela de login, ou use o **"Modo Demo"** para explorar sem cadastro.

---

## 📊 Resultados do Modelo

| Métrica | Valor |
|---|---|
| Precisão — Jogadores | **98,9%** |
| Precisão — Goleiros | **98,1%** |
| Precisão — Árbitros | **96,1%** |
| mAP@50 Geral | **84,5%** |
| Dataset | **2.899 imagens** |
| Modelo Base | YOLOv8s |
| Épocas de Treino | 50 |

---

## 🎓 Sobre o Projeto

Projeto acadêmico desenvolvido para **Computação Gráfica e Realidade Virtual** sob orientação do **Prof. Petros Barreto Da Silva**.

**Integrantes:**
- Alyson Carvalho
- William Ruan
- Pedro Henrique
- Mauricio Carlos

---

## 🚀 Roadmap

- [x] Sistema de detecção com YOLOv8
- [x] Painel web com Flask
- [x] Migração para React + Tailwind
- [x] Heatmap, Timeline e Comparação
- [x] Visualização tática (foto + SVG)
- [x] Sistema de fila de processamento
- [x] Chatbot IA com Groq
- [x] Login multi-usuário
- [x] Acesso público via ngrok
- [ ] Detecção de bola em alta velocidade
- [ ] Visualização 3D do campo
- [ ] Análise de transmissão ao vivo

---

> *"Times profissionais pagam R$150.000 por temporada para ter isso. O nosso roda de graça em qualquer computador com 95% de precisão."*
