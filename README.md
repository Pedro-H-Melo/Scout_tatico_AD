# ⚽ Scout Tático

> **Análise tática profissional de futebol por Inteligência Artificial** — detecta jogadores, identifica formações, gera relatórios automáticos e oferece um chatbot tático com IA para auxiliar treinadores.

![Tech](https://img.shields.io/badge/Python-3.11-blue?logo=python)
![Tech](https://img.shields.io/badge/React-18-61DAFB?logo=react)
![Tech](https://img.shields.io/badge/Tailwind-3.4-38B2AC?logo=tailwindcss)
![Tech](https://img.shields.io/badge/YOLOv8-Ultralytics-purple)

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

Diante disso, surge a seguinte questão:

> **É possível automatizar a análise tática de futebol com precisão suficiente para apoiar a tomada de decisão de treinadores?**

O **Scout Tático** foi desenvolvido para responder exatamente essa pergunta.

---

## ✨ Funcionalidades

### 🤖 Inteligência Artificial
- Detecção YOLOv8 treinada com **2.899 imagens** — **98,9% de precisão**
- Classificação automática de times por cor (K-Means)
- Detecção automática de formações (4-3-3, 4-4-2, 3-5-2...)
- Chatbot tático com IA (Llama 3.3 70B via Groq)

### 📊 Análise Tática
- 🔥 **Heatmap de movimentação** — onde cada time atuou
- ⏱️ **Timeline de formações** — como o adversário mudou durante o jogo
- ⚔️ **Comparação de jogos** lado a lado
- 🗺️ Mapa de pressão por 9 zonas do campo
- ⚠️ Pontos fracos automáticos e sugestões táticas
- 📸 Captura visual da formação com linhas conectando jogadores

### 🌐 Painel Web
- Interface moderna em React + Tailwind CSS
- Upload drag-and-drop de vídeo
- Histórico de jogos (SQLite)
- Exportação em PDF
- Acesso pelo celular via rede local
- Processamento em background

---

## 🛠️ Stack

**Backend:** Python · Flask · YOLOv8 · OpenCV · NumPy · scikit-learn · SQLite · ReportLab · Groq API

**Frontend:** React 18 · Vite · Tailwind CSS · Lucide Icons

---

## 📦 Como Rodar

### Pré-requisitos
- Python 3.11+ (Anaconda recomendado)
- Node.js 18+
- Chave gratuita do Groq

### Configuração
```bash
# 1. Clone
git clone https://github.com/WilliamRuan18/Scout_tatico.git
cd Scout_tatico

# 2. Crie .env com sua chave Groq
echo "GROQ_API_KEY=sua_chave_aqui" > .env

# 3. Instale dependências Python
pip install ultralytics opencv-python numpy flask python-dotenv reportlab

# 4. Inicie o backend
python painel_web.py
```

### Em outro terminal:
```bash
cd scout-frontend
npm install
npm run dev
```

Acesse **http://localhost:5173**

---

## 📊 Resultados do Modelo

| Métrica | Valor |
|---|---|
| Precisão — Jogadores | **98,9%** |
| Precisão — Goleiros | **98,1%** |
| Precisão — Árbitros | **96,1%** |
| mAP@50 Geral | **84,5%** |
| Dataset | **2.899 imagens** |

---

## 🎓 Sobre

Projeto acadêmico desenvolvido para **Computação Gráfica e Realidade Virtual** — orientação do **Prof. Petros Barreto Da Silva**.

**Integrantes:** Alyson Carvalho · William Ruan · Pedro Henrique · Mauricio Carlos

---

