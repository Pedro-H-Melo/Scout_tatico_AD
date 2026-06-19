"""
PAINEL WEB — Scout Tático
==========================
Interface web para visualizar histórico de jogos analisados.

Uso:
  1. Rode o scout_tatico.py normalmente para analisar jogos
  2. Em outro terminal, rode: python painel_web.py
  3. Abra no navegador: http://localhost:5000

Instalar dependências:
  pip install flask
"""
import pandas as pd
import os
import io
import json
import sqlite3
import threading
import subprocess
import bcrypt
import jwt
from functools import wraps
from datetime import datetime, timedelta
from pathlib import Path
from flask import Flask, render_template_string, jsonify, request, send_file

# ── SEGREDO PARA JWT (gerado uma vez e salvo no .env) ──
JWT_SECRET = os.getenv("JWT_SECRET", "scout-tatico-secret-key-change-me-2026")
JWT_ALGO   = "HS256"
JWT_EXP_DAYS = 7

# Carrega variáveis de ambiente do arquivo .env
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    print("⚠️  python-dotenv não instalado. Instale com: pip install python-dotenv")


# ── CARREGA VARIÁVEIS DO ARQUIVO .env ──────────────────────────────────────────
def carregar_env():
    """Lê o arquivo .env e adiciona as variáveis ao os.environ."""
    env_path = Path(".env")
    if not env_path.exists():
        print("⚠ Arquivo .env não encontrado — usando variáveis de ambiente do sistema.")
        return
    with open(env_path, "r", encoding="utf-8") as f:
        for linha in f:
            linha = linha.strip()
            if not linha or linha.startswith("#"):
                continue
            if "=" in linha:
                chave, valor = linha.split("=", 1)
                # Remove aspas se houver
                valor = valor.strip().strip('"').strip("'")
                os.environ[chave.strip()] = valor
    print("✓ Variáveis carregadas do .env")

carregar_env()
GROQ_API_KEY     = os.getenv("GROQ_API_KEY", "")
NGROK_AUTHTOKEN  = os.getenv("NGROK_AUTHTOKEN", "")

app = Flask(__name__)
DB_PATH       = "scout_historico.db"
UPLOAD_FOLDER = "uploads_temp"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# ── FILA DE PROCESSAMENTO ──
import queue
import uuid as uuid_lib

# Fila de jobs aguardando processamento
fila_jobs = queue.Queue()

# Dicionário de status de cada job (chave: job_id)
jobs_status = {}  # { job_id: { adversario, progresso, mensagem, status, erro, ... } }

# Status do worker (qual job está sendo processado AGORA)
worker_status = {
    "rodando":  False,
    "job_id":   None,
}


# ── HELPERS DE AUTENTICAÇÃO ────────────────────────────────────────────────────
def gerar_token(usuario):
    """Cria um JWT com expiração de 7 dias."""
    payload = {
        "user_id": usuario["id"],
        "email":   usuario["email"],
        "nome":    usuario["nome"],
        "exp":     datetime.utcnow() + timedelta(days=JWT_EXP_DAYS),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGO)


def validar_token(token):
    """Valida JWT e retorna payload ou None."""
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGO])
    except (jwt.ExpiredSignatureError, jwt.InvalidTokenError):
        return None


def usuario_atual():
    """Retorna o usuário do header Authorization ou None se for guest."""
    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        return None
    payload = validar_token(auth.replace("Bearer ", ""))
    return payload


def login_obrigatorio(func):
    """Decorator: exige usuário logado."""
    @wraps(func)
    def wrapper(*args, **kwargs):
        user = usuario_atual()
        if not user:
            return jsonify({"erro": "Login obrigatório"}), 401
        return func(*args, **kwargs)
    return wrapper


# ── BANCO DE DADOS ─────────────────────────────────────────────────────────────
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c    = conn.cursor()

    # ── TABELA DE USUÁRIOS ──
    c.execute("""
        CREATE TABLE IF NOT EXISTS usuarios (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            email        TEXT UNIQUE NOT NULL,
            nome         TEXT NOT NULL,
            senha_hash   TEXT NOT NULL,
            criado_em    TEXT NOT NULL
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS jogos (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            data          TEXT,
            adversario    TEXT,
            video         TEXT,
            formacao      TEXT,
            posse_adv     INTEGER,
            zona_pressao  TEXT,
            zona_fraca    TEXT,
            estilo        TEXT,
            compacidade   REAL,
            frames        INTEGER,
            relatorio     TEXT,
            usuario_id    INTEGER DEFAULT 1
        )
    """)

    # Adiciona coluna usuario_id se ainda não existe (migração)
    try:
        c.execute("ALTER TABLE jogos ADD COLUMN usuario_id INTEGER DEFAULT 1")
    except sqlite3.OperationalError:
        pass  # coluna já existe

    # Cria usuário admin "William" com id=1 se não existir
    c.execute("SELECT COUNT(*) FROM usuarios WHERE id = 1")
    if c.fetchone()[0] == 0:
        senha_padrao = bcrypt.hashpw(b"admin123", bcrypt.gensalt()).decode("utf-8")
        c.execute("""
            INSERT INTO usuarios (id, email, nome, senha_hash, criado_em)
            VALUES (1, ?, ?, ?, ?)
        """, ("admin@scouttatico.com", "William (Admin)", senha_padrao, datetime.now().isoformat()))
        print("[AUTH] Usuário admin criado | email: admin@scouttatico.com | senha: admin123")

    c.execute("""
        CREATE TABLE IF NOT EXISTS jogadas (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            jogo_id    INTEGER,
            tipo       TEXT,
            minuto     INTEGER,
            descricao  TEXT,
            zona       TEXT,
            FOREIGN KEY (jogo_id) REFERENCES jogos(id)
        )
    """)

    conn.commit()
    conn.close()


def salvar_jogo(relatorio: dict, nome_adversario: str = "Adversário", video: str = "", usuario_id: int = 1):
    conn = sqlite3.connect(DB_PATH)
    c    = conn.cursor()
    adv  = relatorio.get("adversario", {})

    c.execute("""
        INSERT INTO jogos
        (data, adversario, video, formacao, posse_adv, zona_pressao,
         zona_fraca, estilo, compacidade, frames, relatorio, usuario_id)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        relatorio.get("data_analise", datetime.now().strftime("%d/%m/%Y %H:%M")),
        nome_adversario,
        video,
        adv.get("formacao_principal", "?"),
        adv.get("posse_bola_pct", 0),
        adv.get("zona_pressao", "?"),
        adv.get("zona_fraca", "?"),
        adv.get("estilo_jogo", "?"),
        adv.get("compacidade", 0),
        relatorio.get("frames_analisados", 0),
        json.dumps(relatorio, ensure_ascii=False),
        usuario_id,
    ))

    jogo_id = c.lastrowid
    conn.commit()
    conn.close()
    return jogo_id


def carregar_jogos(usuario_id=None):
    conn   = sqlite3.connect(DB_PATH)
    c      = conn.cursor()
    if usuario_id is not None:
        c.execute("SELECT * FROM jogos WHERE usuario_id = ? ORDER BY id DESC", (usuario_id,))
    else:
        c.execute("SELECT * FROM jogos ORDER BY id DESC")
    cols   = [d[0] for d in c.description]
    jogos  = [dict(zip(cols, row)) for row in c.fetchall()]
    conn.close()
    return jogos


def carregar_jogo(jogo_id):
    conn  = sqlite3.connect(DB_PATH)
    c     = conn.cursor()
    c.execute("SELECT * FROM jogos WHERE id = ?", (jogo_id,))
    cols  = [d[0] for d in c.description]
    row   = c.fetchone()
    conn.close()
    if row:
        jogo = dict(zip(cols, row))
        jogo["relatorio"] = json.loads(jogo["relatorio"])
        return jogo
    return None


def importar_jsons():
    """Importa automaticamente arquivos scout_relatorio*.json da pasta."""
    importados = 0
    conn = sqlite3.connect(DB_PATH)
    c    = conn.cursor()

    for f in Path(".").glob("scout_relatorio*.json"):
        # Verifica se já foi importado
        c.execute("SELECT id FROM jogos WHERE video = ?", (str(f),))
        if c.fetchone():
            continue
        try:
            with open(f, encoding="utf-8") as fp:
                rel = json.load(fp)
            conn.close()
            salvar_jogo(rel, video=str(f))
            conn = sqlite3.connect(DB_PATH)
            c    = conn.cursor()
            importados += 1
            print(f"[DB] Importado: {f}")
        except Exception as e:
            print(f"[AVISO] Erro ao importar {f}: {e}")

    conn.close()
    return importados


# ── HTML DO PAINEL ─────────────────────────────────────────────────────────────
HTML = """
<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Scout Tático — Painel Web</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { background: #0D1B2A; color: #ECEFF1; font-family: 'Segoe UI', sans-serif; }

  header {
    background: #0A1520;
    padding: 16px 32px;
    border-bottom: 1px solid #1E3040;
    display: flex;
    align-items: center;
    gap: 16px;
  }
  header h1 { color: #FF6B6B; font-size: 22px; }
  header span { color: #78909C; font-size: 14px; }

  .container { max-width: 1200px; margin: 0 auto; padding: 24px; }

  .stats-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
    gap: 16px;
    margin-bottom: 32px;
  }
  .stat-card {
    background: #0A1520;
    border: 1px solid #1E3040;
    border-radius: 12px;
    padding: 20px;
    text-align: center;
  }
  .stat-card .valor { font-size: 36px; font-weight: bold; color: #FF6B6B; }
  .stat-card .label { color: #78909C; font-size: 13px; margin-top: 4px; }

  h2 { color: #4FC3F7; font-size: 18px; margin-bottom: 16px; }

  .jogos-lista { display: flex; flex-direction: column; gap: 12px; margin-bottom: 32px; }

  .jogo-card {
    background: #0A1520;
    border: 1px solid #1E3040;
    border-radius: 12px;
    padding: 20px;
    cursor: pointer;
    transition: border-color 0.2s;
    display: grid;
    grid-template-columns: 1fr auto;
    gap: 12px;
    align-items: center;
  }
  .jogo-card:hover { border-color: #FF6B6B; }
  .jogo-card .adv { font-size: 18px; font-weight: bold; color: #FF6B6B; }
  .jogo-card .info { color: #78909C; font-size: 13px; margin-top: 4px; }
  .jogo-card .badge {
    background: rgba(255,107,107,0.15);
    color: #FF6B6B;
    border: 1px solid rgba(255,107,107,0.3);
    border-radius: 8px;
    padding: 6px 14px;
    font-size: 13px;
    text-align: center;
  }

  /* Modal */
  .modal-overlay {
    display: none;
    position: fixed; inset: 0;
    background: rgba(0,0,0,0.8);
    z-index: 100;
    justify-content: center;
    align-items: flex-start;
    padding: 40px 20px;
    overflow-y: auto;
  }
  .modal-overlay.open { display: flex; }
  .modal {
    background: #0D1B2A;
    border: 1px solid #1E3040;
    border-radius: 16px;
    padding: 32px;
    max-width: 800px;
    width: 100%;
    position: relative;
  }
  .modal h2 { color: #FF6B6B; font-size: 22px; margin-bottom: 24px; }
  .modal .fechar {
    position: absolute; top: 16px; right: 16px;
    background: none; border: none; color: #EF5350;
    font-size: 22px; cursor: pointer;
  }

  .detalhe-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 16px;
    margin-bottom: 24px;
  }
  .detalhe-item { background: #0A1520; border-radius: 10px; padding: 16px; }
  .detalhe-item .titulo { color: #78909C; font-size: 12px; margin-bottom: 6px; }
  .detalhe-item .valor  { color: #ECEFF1; font-size: 16px; font-weight: bold; }

  .lista-itens { list-style: none; }
  .lista-itens li {
    padding: 10px 0;
    border-bottom: 1px solid #1E3040;
    color: #ECEFF1;
    font-size: 14px;
  }
  .lista-itens li:last-child { border-bottom: none; }
  .lista-itens li::before { content: '• '; color: #FF6B6B; }

  .sug li::before { color: #66BB6A; }

  .pressao-grid {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 6px;
    margin-top: 12px;
  }
  .zona-cell {
    background: #1E3040;
    border-radius: 8px;
    padding: 12px;
    text-align: center;
    font-size: 12px;
  }
  .zona-cell .znome { color: #78909C; font-size: 11px; }
  .zona-cell .zval  { color: #FF6B6B; font-size: 18px; font-weight: bold; }

  .tag-form {
    display: inline-block;
    background: rgba(255,107,107,0.2);
    color: #FF6B6B;
    border: 1px solid rgba(255,107,107,0.4);
    border-radius: 20px;
    padding: 4px 14px;
    font-size: 14px;
    font-weight: bold;
    margin-right: 8px;
  }

  .vazio {
    text-align: center;
    color: #37474F;
    padding: 48px;
    font-size: 16px;
  }

  /* Upload de vídeo */
  .upload-section {
    max-width: 1200px; margin: 0 auto 32px;
    padding: 0 24px;
  }
  .upload-card {
    background: #0A1520;
    border: 2px dashed #1E3040;
    border-radius: 16px;
    padding: 32px 24px;
    text-align: center;
    transition: border-color 0.2s;
  }
  .upload-card.drag-over { border-color: #FF6B6B; background: rgba(255,107,107,0.04); }
  .upload-card h3 { color: #ECEFF1; font-size: 18px; margin-bottom: 8px; }
  .upload-card p  { color: #78909C; font-size: 13px; margin-bottom: 20px; }
  .upload-row { display: flex; gap: 12px; justify-content: center; flex-wrap: wrap; margin-bottom: 16px; }
  .upload-input-wrap {
    background: #071020; border: 1px solid #1E3040;
    border-radius: 8px; padding: 10px 16px;
    color: #ECEFF1; font-size: 14px; cursor: pointer;
    display: flex; align-items: center; gap: 8px;
  }
  .upload-input-wrap input[type=file] { display: none; }
  .upload-nome { color: #78909C; font-size: 13px; }
  .adversario-input {
    background: #071020; border: 1px solid #1E3040;
    border-radius: 8px; padding: 10px 16px;
    color: #ECEFF1; font-size: 14px; outline: none;
    min-width: 200px;
  }
  .adversario-input:focus { border-color: #FF6B6B55; }
  .adversario-input::placeholder { color: #37474F; }
  .btn-processar {
    background: #FF6B6B; color: white; border: none;
    border-radius: 8px; padding: 11px 28px;
    font-size: 14px; font-weight: bold; cursor: pointer;
  }
  .btn-processar:hover { background: #E53935; }
  .btn-processar:disabled { background: #1E3040; color: #37474F; cursor: not-allowed; }
  .progresso-wrap { display: none; margin-top: 16px; }
  .progresso-bar-bg {
    background: #1E3040; border-radius: 8px;
    height: 10px; overflow: hidden; margin-bottom: 8px;
  }
  .progresso-bar-fill {
    background: linear-gradient(90deg, #FF6B6B, #FF3B5C);
    height: 100%; border-radius: 8px;
    transition: width 0.5s ease;
  }
  .progresso-msg { color: #78909C; font-size: 12px; }

  /* Botão PDF */
  .btn-pdf {
    background: rgba(255,183,0,0.12); color: #FFB700;
    border: 1px solid rgba(255,183,0,0.35);
    border-radius: 6px; padding: 5px 12px;
    font-size: 12px; cursor: pointer; text-decoration: none;
    display: inline-block;
  }
  .btn-pdf:hover { background: rgba(255,183,0,0.25); }

  /* Chatbot */
  /* ── CHATBOT ESTILO CHATGPT ── */
  .chat-page {
    max-width: 900px;
    margin: 48px auto 0;
    padding: 0 24px 40px;
  }
  .chat-header {
    display: flex;
    align-items: center;
    gap: 14px;
    margin-bottom: 8px;
  }
  .chat-header-icon {
    width: 44px; height: 44px;
    background: linear-gradient(135deg, #FF6B6B, #FF3B5C);
    border-radius: 12px;
    display: flex; align-items: center;
    justify-content: center; font-size: 22px;
  }
  .chat-header h2 { color: #ECEFF1; font-size: 22px; margin: 0; }
  .chat-header p  { color: #78909C; font-size: 13px; margin: 0; }
  .chat-filter-bar {
    display: flex; align-items: center;
    gap: 12px; margin-bottom: 16px;
    background: #0A1520;
    border: 1px solid #1E3040;
    border-radius: 10px;
    padding: 10px 16px;
  }
  .chat-filter-bar label { color: #78909C; font-size: 12px; white-space: nowrap; }
  .chat-select {
    background: #071020; border: 1px solid #1E3040;
    color: #ECEFF1; padding: 6px 10px;
    border-radius: 6px; font-size: 13px; flex: 1;
  }
  .chat-clear-btn {
    background: none; border: 1px solid #1E3040;
    color: #78909C; border-radius: 6px;
    padding: 6px 12px; font-size: 12px; cursor: pointer;
    white-space: nowrap;
  }
  .chat-clear-btn:hover { border-color: #EF5350; color: #EF5350; }
  .chat-window {
    background: #071020;
    border: 1px solid #1E3040;
    border-radius: 16px;
    height: 420px;
    overflow-y: auto;
    padding: 24px 20px;
    display: flex;
    flex-direction: column;
    gap: 20px;
    scroll-behavior: smooth;
  }
  .chat-window::-webkit-scrollbar { width: 4px; }
  .chat-window::-webkit-scrollbar-thumb { background: #1E3040; border-radius: 2px; }
  .cmsg { display: flex; gap: 12px; align-items: flex-start; max-width: 85%; }
  .cmsg.user { flex-direction: row-reverse; align-self: flex-end; }
  .cmsg-avatar {
    width: 34px; height: 34px; border-radius: 10px;
    display: flex; align-items: center;
    justify-content: center; font-size: 17px;
    flex-shrink: 0;
  }
  .cmsg.bot  .cmsg-avatar { background: linear-gradient(135deg, #FF6B6B22, #FF6B6B44); border: 1px solid #FF6B6B44; }
  .cmsg.user .cmsg-avatar { background: #1E3040; }
  .cmsg-bubble {
    padding: 12px 16px;
    border-radius: 14px;
    font-size: 13.5px;
    line-height: 1.65;
    max-width: 100%;
  }
  .cmsg.bot  .cmsg-bubble { background: #0D1E30; border: 1px solid #1E3040; color: #ECEFF1; border-top-left-radius: 4px; }
  .cmsg.user .cmsg-bubble { background: rgba(255,107,107,0.12); border: 1px solid rgba(255,107,107,0.25); color: #ECEFF1; border-top-right-radius: 4px; }
  .cmsg-time { font-size: 10px; color: #37474F; margin-top: 4px; text-align: right; }
  .cmsg.bot .cmsg-time { text-align: left; }
  .typing-dots span {
    display: inline-block; width: 7px; height: 7px;
    background: #FF6B6B; border-radius: 50%; margin: 0 2px;
    animation: bounce 1.2s infinite;
  }
  .typing-dots span:nth-child(2) { animation-delay: 0.2s; }
  .typing-dots span:nth-child(3) { animation-delay: 0.4s; }
  @keyframes bounce {
    0%,80%,100% { transform: translateY(0); }
    40% { transform: translateY(-6px); }
  }
  .chat-input-area {
    margin-top: 12px;
    background: #0A1520;
    border: 1px solid #1E3040;
    border-radius: 14px;
    padding: 12px 12px 12px 16px;
    display: flex; align-items: flex-end; gap: 10px;
    transition: border-color 0.2s;
  }
  .chat-input-area:focus-within { border-color: #FF6B6B55; }
  .chat-textarea {
    flex: 1; background: none; border: none;
    color: #ECEFF1; font-size: 14px;
    resize: none; outline: none;
    line-height: 1.5; max-height: 120px;
    font-family: inherit;
  }
  .chat-textarea::placeholder { color: #37474F; }
  .chat-send-btn {
    background: #FF6B6B; border: none;
    border-radius: 9px; width: 38px; height: 38px;
    cursor: pointer; display: flex;
    align-items: center; justify-content: center;
    font-size: 18px; flex-shrink: 0;
    transition: background 0.2s;
  }
  .chat-send-btn:hover   { background: #E53935; }
  .chat-send-btn:disabled { background: #1E3040; cursor: not-allowed; }
  .quick-pills {
    display: flex; flex-wrap: wrap; gap: 7px; margin-top: 10px;
  }
  .pill {
    background: #0A1520; color: #B0BEC5;
    border: 1px solid #1E3040;
    border-radius: 20px; padding: 5px 13px;
    font-size: 11.5px; cursor: pointer;
    transition: all 0.15s;
  }
  .pill:hover { border-color: #FF6B6B; color: #FF6B6B; background: rgba(255,107,107,0.06); }

  .btn-importar {
    background: rgba(79,195,247,0.15);
    color: #4FC3F7;
    border: 1px solid rgba(79,195,247,0.4);
    border-radius: 8px;
    padding: 10px 20px;
    font-size: 14px;
    cursor: pointer;
    margin-bottom: 24px;
  }
  .btn-importar:hover { background: rgba(79,195,247,0.3); }

  .btn-deletar-tudo {
    background: rgba(239,83,80,0.1);
    color: #EF5350;
    border: 1px solid rgba(239,83,80,0.35);
    border-radius: 8px;
    padding: 10px 20px;
    font-size: 14px;
    cursor: pointer;
    margin-bottom: 24px;
    margin-left: 10px;
  }
  .btn-deletar-tudo:hover { background: rgba(239,83,80,0.25); }

  .btn-deletar-jogo {
    background: rgba(239,83,80,0.1);
    color: #EF5350;
    border: 1px solid rgba(239,83,80,0.3);
    border-radius: 6px;
    padding: 5px 12px;
    font-size: 12px;
    cursor: pointer;
  }
  .btn-deletar-jogo:hover { background: rgba(239,83,80,0.25); }
</style>
</head>
<body>

<header>
  <div>
    <h1>⚽ Scout Tático</h1>
    <span>Painel de Análise do Adversário</span>
  </div>
</header>

<div class="container">

  <div class="stats-grid" id="statsGrid">
    <div class="stat-card">
      <div class="valor" id="totalJogos">—</div>
      <div class="label">Jogos Analisados</div>
    </div>
    <div class="stat-card">
      <div class="valor" id="formMaisUsada">—</div>
      <div class="label">Formação Mais Usada</div>
    </div>
    <div class="stat-card">
      <div class="valor" id="mediaPosse">—%</div>
      <div class="label">Posse Média do Adv.</div>
    </div>
    <div class="stat-card">
      <div class="valor" id="zonaFraca">—</div>
      <div class="label">Zona Mais Fraca</div>
    </div>
  </div>

  <!-- UPLOAD DE VÍDEO -->
  <div class="upload-section" style="max-width:1200px;margin:0 auto 32px;padding:0 24px;">
    <div class="upload-card" id="uploadCard"
      ondragover="event.preventDefault();this.classList.add('drag-over')"
      ondragleave="this.classList.remove('drag-over')"
      ondrop="soltar(event)">
      <h3>📹 Analisar Novo Vídeo</h3>
      <p>Arraste o vídeo aqui ou clique para selecionar — sem precisar do terminal</p>
      <div class="upload-row">
        <label class="upload-input-wrap">
          📁 <span id="nomeArquivo">Selecionar vídeo...</span>
          <input type="file" id="inputVideo" accept="video/*" onchange="selecionarArquivo(this)">
        </label>
        <input class="adversario-input" id="nomeAdversario" type="text"
          placeholder="Nome do adversário (ex: Real Madrid)" />
        <button class="btn-processar" id="btnProcessar" onclick="iniciarProcessamento()">
          ▶ Processar
        </button>
      </div>
      <div class="progresso-wrap" id="progressoWrap">
        <div class="progresso-bar-bg">
          <div class="progresso-bar-fill" id="progressoFill" style="width:0%"></div>
        </div>
        <div class="progresso-msg" id="progressoMsg">Aguardando...</div>
      </div>
    </div>
  </div>

  <div class="container">
  <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:16px;">
    <h2>📋 Histórico de Jogos</h2>
    <div>
      <button class="btn-importar" onclick="importarJsons()">
        ⬆ Importar JSONs da Pasta
      </button>
      <button class="btn-deletar-tudo" onclick="deletarTudo()">
        🗑 Apagar Histórico
      </button>
    </div>
  </div>

  <div class="jogos-lista" id="jogosLista">
    <div class="vazio">Nenhum jogo analisado ainda.<br>Rode o scout_tatico.py e clique em "Importar JSONs".</div>
  </div>

</div>

<!-- Modal de detalhes -->
<div class="modal-overlay" id="modalOverlay">
  <div class="modal">
    <button class="fechar" onclick="fecharModal()">✕</button>
    <h2 id="modalTitulo">Detalhes do Jogo</h2>

    <div class="detalhe-grid" id="modalGrid"></div>

    <h2 style="color:#FFA726; margin-bottom:12px;">⚠ Pontos Fracos</h2>
    <ul class="lista-itens" id="modalFracos"></ul>

    <h2 style="color:#66BB6A; margin-top:24px; margin-bottom:12px;">✅ Sugestões Táticas</h2>
    <ul class="lista-itens sug" id="modalSugestoes"></ul>

    <h2 style="color:#FF6B6B; margin-top:24px; margin-bottom:12px;">📍 Pressão por Zona</h2>
    <div class="pressao-grid" id="modalPressao"></div>
  </div>
</div>

  </div><!-- fim .container historico -->
</div><!-- fim .container externo -->

<!-- CHATBOT TÁTICO -->
<div class="chat-page">
  <div class="chat-header">
    <div class="chat-header-icon">⚽</div>
    <div>
      <h2>Assistente Tático IA</h2>
      <p>Faça perguntas sobre os jogos analisados e receba insights táticos em tempo real</p>
    </div>
  </div>

  <div class="chat-filter-bar">
    <label>🎯 Jogo:</label>
    <select id="jogoSelect" class="chat-select">
      <option value="">Todos os jogos analisados</option>
    </select>
    <button class="chat-clear-btn" onclick="limparChat()">🗑 Limpar conversa</button>
  </div>

  <div class="chat-window" id="chatBox">
    <div class="cmsg bot">
      <div class="cmsg-avatar">⚽</div>
      <div>
        <div class="cmsg-bubble">
          Olá, treinador! Sou seu assistente tático com IA.<br><br>
          Posso te ajudar a analisar os dados dos jogos processados — formações, zonas de pressão, pontos fracos do adversário e sugestões de como vencer.<br><br>
          O que você quer saber?
        </div>
        <div class="cmsg-time">Scout Tático IA</div>
      </div>
    </div>
  </div>

  <div class="chat-input-area">
    <textarea class="chat-textarea" id="chatInput" rows="1"
      placeholder="Pergunte sobre formações, pontos fracos, estatísticas..."
      oninput="this.style.height='auto';this.style.height=this.scrollHeight+'px'"
      onkeydown="if(event.key==='Enter'&&!event.shiftKey){event.preventDefault();enviarMensagem()}"></textarea>
    <button class="chat-send-btn" id="btnEnviar" onclick="enviarMensagem()">➤</button>
  </div>

  <div class="quick-pills">
    <span style="color:#78909C;font-size:11.5px;align-self:center;">Sugestões:</span>
    <button class="pill" onclick="perguntaRapida('Qual a formação principal do adversário e como ela se comporta?')">📐 Formação</button>
    <button class="pill" onclick="perguntaRapida('Quais são os pontos fracos do adversário que posso explorar?')">⚠️ Pontos Fracos</button>
    <button class="pill" onclick="perguntaRapida('Qual formação devo usar para neutralizar o adversário?')">🎯 Como Enfrentar</button>
    <button class="pill" onclick="perguntaRapida('Por onde devo atacar para criar mais oportunidades de gol?')">⚡ Por Onde Atacar</button>
    <button class="pill" onclick="perguntaRapida('Qual foi a posse de bola e o estilo de jogo do adversário?')">📊 Estatísticas</button>
    <button class="pill" onclick="perguntaRapida('Quais zonas do campo o adversário menos cobre?')">🗺️ Zonas Fracas</button>
  </div>
</div>

<script>
async function carregarDados() {
  const res   = await fetch('/api/jogos');
  const dados = await res.json();

  // Stats
  document.getElementById('totalJogos').textContent = dados.length;
  if (dados.length > 0) {
    const mediaPosse = Math.round(dados.reduce((s,j) => s + j.posse_adv, 0) / dados.length);
    document.getElementById('mediaPosse').textContent = mediaPosse + '%';

    const formas = dados.map(j => j.formacao).filter(f => f !== '?');
    if (formas.length > 0) {
      const contagem = {};
      formas.forEach(f => contagem[f] = (contagem[f] || 0) + 1);
      const maisUsada = Object.entries(contagem).sort((a,b) => b[1]-a[1])[0][0];
      document.getElementById('formMaisUsada').textContent = maisUsada;
    }

    const zonas = dados.map(j => j.zona_fraca).filter(z => z && z !== '?');
    if (zonas.length > 0) {
      const cont = {};
      zonas.forEach(z => cont[z] = (cont[z] || 0) + 1);
      const maisFreq = Object.entries(cont).sort((a,b) => b[1]-a[1])[0][0];
      // Abreviação para o card
      const partes = maisFreq.split(' ');
      document.getElementById('zonaFraca').textContent =
        partes.length > 1 ? partes[0][0] + '.' + partes.slice(1).join(' ') : maisFreq;
    }
  }

  // Lista de jogos
  const lista = document.getElementById('jogosLista');
  if (dados.length === 0) {
    lista.innerHTML = '<div class="vazio">Nenhum jogo analisado ainda.<br>Rode o scout_tatico.py e clique em "Importar JSONs".</div>';
    return;
  }

  lista.innerHTML = dados.map(j => `
    <div class="jogo-card" onclick="abrirJogo(${j.id})">
      <div>
        <div class="adv">${j.adversario}</div>
        <div class="info">
          📅 ${j.data} &nbsp;|&nbsp;
          🎯 ${j.formacao} &nbsp;|&nbsp;
          📍 Zona Fraca: ${j.zona_fraca} &nbsp;|&nbsp;
          ⚡ ${j.estilo}
        </div>
      </div>
      <div>
        <div class="badge">Posse ${j.posse_adv}%</div>
        <a class="btn-pdf" href="/api/exportar_pdf/${j.id}" onclick="event.stopPropagation()" target="_blank">
          📄 PDF
        </a>
        <button class="btn-deletar-jogo" onclick="event.stopPropagation(); deletarJogo(${j.id}, '${j.adversario}')">
          🗑 Apagar
        </button>
      </div>
    </div>
  `).join('');
}

async function abrirJogo(id) {
  const res  = await fetch('/api/jogo/' + id);
  const jogo = await res.json();
  const rel  = jogo.relatorio;
  const adv  = rel.adversario || {};

  document.getElementById('modalTitulo').textContent =
    '⚽ ' + jogo.adversario + ' — ' + jogo.data;

  // Grid de detalhes
  document.getElementById('modalGrid').innerHTML = `
    <div class="detalhe-item">
      <div class="titulo">Formação Principal</div>
      <div class="valor"><span class="tag-form">${adv.formacao_principal || '?'}</span></div>
    </div>
    <div class="detalhe-item">
      <div class="titulo">Posse de Bola</div>
      <div class="valor">${adv.posse_bola_pct || 0}%</div>
    </div>
    <div class="detalhe-item">
      <div class="titulo">Zona de Maior Pressão</div>
      <div class="valor">${adv.zona_pressao || '—'}</div>
    </div>
    <div class="detalhe-item">
      <div class="titulo">Zona Mais Fraca</div>
      <div class="valor">${adv.zona_fraca || '—'}</div>
    </div>
    <div class="detalhe-item">
      <div class="titulo">Estilo de Jogo</div>
      <div class="valor">${adv.estilo_jogo || '—'}</div>
    </div>
    <div class="detalhe-item">
      <div class="titulo">Frames Analisados</div>
      <div class="valor">${rel.frames_analisados || 0}</div>
    </div>
  `;

  // Pontos fracos
  const fracos = rel.pontos_fracos || [];
  document.getElementById('modalFracos').innerHTML =
    fracos.length > 0
      ? fracos.map(f => `<li>${f}</li>`).join('')
      : '<li>Nenhum ponto fraco identificado</li>';

  // Sugestões
  const sugs = rel.sugestoes_taticas || [];
  document.getElementById('modalSugestoes').innerHTML =
    sugs.length > 0
      ? sugs.map(s => `<li>${s}</li>`).join('')
      : '<li>Sem sugestões</li>';

  // Pressão por zona
  const pressao = rel.pressao_por_zona || {};
  const ordem = [
    'Ataque Esquerdo','Ataque Central','Ataque Direito',
    'Meio Esquerdo','Centro','Meio Direito',
    'Defesa Esquerda','Defesa Central','Defesa Direita',
  ];
  const maxVal = Math.max(...Object.values(pressao), 1);
  document.getElementById('modalPressao').innerHTML = ordem.map(zona => {
    const val   = pressao[zona] || 0;
    const intens = Math.round((val / maxVal) * 255);
    const cor   = `rgb(${intens}, ${Math.round(intens*0.2)}, ${Math.round(intens*0.2)})`;
    return `
      <div class="zona-cell" style="background:${cor}20; border:1px solid ${cor}40;">
        <div class="znome">${zona}</div>
        <div class="zval">${val}</div>
      </div>`;
  }).join('');

  document.getElementById('modalOverlay').classList.add('open');
}

function fecharModal() {
  document.getElementById('modalOverlay').classList.remove('open');
}

async function importarJsons() {
  const res  = await fetch('/api/importar', { method: 'POST' });
  const data = await res.json();
  alert(data.mensagem);
  carregarDados();
}

async function deletarJogo(id, nome) {
  if (!confirm('Apagar o jogo "' + nome + '" do historico?')) return;
  await fetch('/api/deletar/' + id, { method: 'DELETE' });
  carregarDados();
}

async function deletarTudo() {
  if (!confirm('Apagar TODO o historico de jogos? Esta acao nao pode ser desfeita.')) return;
  const res  = await fetch('/api/deletar_tudo', { method: 'DELETE' });
  const data = await res.json();
  alert(data.mensagem);
  carregarDados();
}

// Fecha modal clicando fora
document.getElementById('modalOverlay').addEventListener('click', function(e) {
  if (e.target === this) fecharModal();
});

carregarDados();
setInterval(carregarDados, 10000);

// ── UPLOAD DE VÍDEO ─────────────────────────────
let arquivoSelecionado = null;
let pollingProcessamento = null;

function selecionarArquivo(input) {
  if (input.files && input.files[0]) {
    arquivoSelecionado = input.files[0];
    document.getElementById('nomeArquivo').textContent = arquivoSelecionado.name;
  }
}

function soltar(e) {
  e.preventDefault();
  document.getElementById('uploadCard').classList.remove('drag-over');
  const f = e.dataTransfer.files[0];
  if (f && f.type.startsWith('video/')) {
    arquivoSelecionado = f;
    document.getElementById('nomeArquivo').textContent = f.name;
  }
}

async function iniciarProcessamento() {
  if (!arquivoSelecionado) { alert('Selecione um vídeo primeiro!'); return; }
  const adversario = document.getElementById('nomeAdversario').value.trim() || 'Adversário';
  const btn = document.getElementById('btnProcessar');
  btn.disabled = true;
  btn.textContent = '⏳ Processando...';
  document.getElementById('progressoWrap').style.display = 'block';
  document.getElementById('progressoMsg').textContent = 'Enviando vídeo...';

  const fd = new FormData();
  fd.append('video', arquivoSelecionado);
  fd.append('adversario', adversario);

  try {
    const res  = await fetch('/api/upload_video', { method: 'POST', body: fd });
    const data = await res.json();
    if (data.erro) { alert(data.erro); resetUpload(); return; }
    // Polling do status
    pollingProcessamento = setInterval(verificarStatus, 2000);
  } catch(e) {
    alert('Erro ao enviar vídeo: ' + e);
    resetUpload();
  }
}

async function verificarStatus() {
  try {
    const res  = await fetch('/api/status_processamento');
    const data = await res.json();
    document.getElementById('progressoFill').style.width = data.progresso + '%';
    document.getElementById('progressoMsg').textContent  = data.mensagem || 'Processando...';
    if (!data.rodando) {
      clearInterval(pollingProcessamento);
      if (data.progresso >= 100 && !data.erro) {
        document.getElementById('progressoMsg').textContent = '✅ Concluído! Atualizando histórico...';
        setTimeout(() => { carregarDados(); resetUpload(); }, 2000);
      } else if (data.erro) {
        document.getElementById('progressoMsg').textContent = '❌ ' + data.erro;
        setTimeout(resetUpload, 3000);
      }
    }
  } catch(e) { console.error(e); }
}

function resetUpload() {
  arquivoSelecionado = null;
  document.getElementById('nomeArquivo').textContent = 'Selecionar vídeo...';
  document.getElementById('nomeAdversario').value = '';
  document.getElementById('btnProcessar').disabled = false;
  document.getElementById('btnProcessar').textContent = '▶ Processar';
  document.getElementById('progressoWrap').style.display = 'none';
  document.getElementById('progressoFill').style.width = '0%';
  document.getElementById('inputVideo').value = '';
}

// ── CHATBOT ────────────────────────────────────
let historicoChat = []; // histórico completo da conversa

async function carregarSelectJogos() {
  const res   = await fetch('/api/jogos');
  const jogos = await res.json();
  const sel   = document.getElementById('jogoSelect');
  // Limpa opções antigas (exceto a primeira)
  while (sel.options.length > 1) sel.remove(1);
  jogos.forEach(j => {
    const opt = document.createElement('option');
    opt.value = j.id;
    opt.textContent = j.adversario + ' — ' + j.data;
    sel.appendChild(opt);
  });
}
carregarSelectJogos();

function horaAtual() {
  return new Date().toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' });
}

function adicionarMsg(texto, tipo) {
  const box = document.getElementById('chatBox');
  const div = document.createElement('div');
  div.className = 'cmsg ' + tipo;
  const avatar  = tipo === 'user' ? '👤' : '⚽';
  const bubbleHTML = texto.replace(/\n/g, '<br>');
  const label   = tipo === 'user' ? 'Você' : 'Scout Tático IA';
  div.innerHTML = `
    <div class="cmsg-avatar">${avatar}</div>
    <div>
      <div class="cmsg-bubble">${bubbleHTML}</div>
      <div class="cmsg-time">${label} · ${horaAtual()}</div>
    </div>
  `;
  box.appendChild(div);
  box.scrollTop = box.scrollHeight;
}

function adicionarTyping() {
  const box = document.getElementById('chatBox');
  const div = document.createElement('div');
  div.className = 'cmsg bot';
  div.id = 'typing';
  div.innerHTML = `
    <div class="cmsg-avatar">⚽</div>
    <div>
      <div class="cmsg-bubble">
        <div class="typing-dots"><span></span><span></span><span></span></div>
      </div>
    </div>
  `;
  box.appendChild(div);
  box.scrollTop = box.scrollHeight;
}

function removerTyping() {
  const t = document.getElementById('typing');
  if (t) t.remove();
}

function limparChat() {
  historicoChat = [];
  const box = document.getElementById('chatBox');
  box.innerHTML = `
    <div class="cmsg bot">
      <div class="cmsg-avatar">⚽</div>
      <div>
        <div class="cmsg-bubble">
          Conversa reiniciada. Como posso ajudar, treinador?
        </div>
        <div class="cmsg-time">Scout Tático IA · ${horaAtual()}</div>
      </div>
    </div>`;
}

async function enviarMensagem() {
  const input    = document.getElementById('chatInput');
  const btn      = document.getElementById('btnEnviar');
  const pergunta = input.value.trim();
  if (!pergunta) return;

  const jogoId = document.getElementById('jogoSelect').value;

  // Adiciona ao histórico
  historicoChat.push({ role: 'user', content: pergunta });

  adicionarMsg(pergunta, 'user');
  input.value = '';
  input.style.height = 'auto';
  btn.disabled = true;
  adicionarTyping();

  try {
    const res  = await fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        pergunta,
        jogo_id:   jogoId || null,
        historico: historicoChat.slice(-10) // envia últimas 10 msgs
      })
    });
    const data = await res.json();
    removerTyping();
    adicionarMsg(data.resposta, 'bot');
    // Adiciona resposta ao histórico
    historicoChat.push({ role: 'assistant', content: data.resposta });
  } catch (e) {
    removerTyping();
    adicionarMsg('Erro ao conectar com o assistente. Verifique sua conexão e tente novamente.', 'bot');
  }

  btn.disabled = false;
  input.focus();
}

function perguntaRapida(texto) {
  const input = document.getElementById('chatInput');
  input.value = texto;
  input.style.height = 'auto';
  input.style.height = input.scrollHeight + 'px';
  enviarMensagem();
}
</script>
</body>
</html>
"""


# ── ROTAS ──────────────────────────────────────────────────────────────────────
@app.route("/")
def index():
    return render_template_string(HTML)


@app.route("/api/deletar/<int:jogo_id>", methods=["DELETE"])
def api_deletar(jogo_id):
    conn = sqlite3.connect(DB_PATH)
    c    = conn.cursor()
    c.execute("DELETE FROM jogos WHERE id = ?", (jogo_id,))
    conn.commit()
    conn.close()
    return jsonify({"mensagem": f"Jogo {jogo_id} apagado com sucesso!"})


@app.route("/api/deletar_tudo", methods=["DELETE"])
def api_deletar_tudo():
    conn = sqlite3.connect(DB_PATH)
    c    = conn.cursor()
    c.execute("DELETE FROM jogos")
    conn.commit()
    conn.close()
    return jsonify({"mensagem": "Histórico apagado com sucesso!"})


# ── ROTAS DE AUTENTICAÇÃO ──────────────────────────────────────────────────────
@app.route("/api/auth/cadastrar", methods=["POST"])
def api_cadastrar():
    dados = request.json or {}
    email = (dados.get("email") or "").strip().lower()
    nome  = (dados.get("nome")  or "").strip()
    senha = dados.get("senha") or ""

    if not email or "@" not in email:
        return jsonify({"erro": "Email inválido"}), 400
    if len(nome) < 2:
        return jsonify({"erro": "Nome muito curto"}), 400
    if len(senha) < 6:
        return jsonify({"erro": "Senha deve ter pelo menos 6 caracteres"}), 400

    conn = sqlite3.connect(DB_PATH)
    c    = conn.cursor()

    # Verifica se email já existe
    c.execute("SELECT id FROM usuarios WHERE email = ?", (email,))
    if c.fetchone():
        conn.close()
        return jsonify({"erro": "Email já cadastrado"}), 400

    # Cria usuário
    senha_hash = bcrypt.hashpw(senha.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
    c.execute("""
        INSERT INTO usuarios (email, nome, senha_hash, criado_em)
        VALUES (?, ?, ?, ?)
    """, (email, nome, senha_hash, datetime.now().isoformat()))
    user_id = c.lastrowid
    conn.commit()
    conn.close()

    # Gera token
    usuario = {"id": user_id, "email": email, "nome": nome}
    token = gerar_token(usuario)
    return jsonify({"token": token, "usuario": usuario, "mensagem": "Cadastro realizado com sucesso!"})


@app.route("/api/auth/login", methods=["POST"])
def api_login():
    dados = request.json or {}
    email = (dados.get("email") or "").strip().lower()
    senha = dados.get("senha") or ""

    if not email or not senha:
        return jsonify({"erro": "Email e senha são obrigatórios"}), 400

    conn = sqlite3.connect(DB_PATH)
    c    = conn.cursor()
    c.execute("SELECT id, email, nome, senha_hash FROM usuarios WHERE email = ?", (email,))
    row = c.fetchone()
    conn.close()

    if not row:
        return jsonify({"erro": "Email ou senha incorretos"}), 401

    user_id, em, nome, senha_hash = row
    if not bcrypt.checkpw(senha.encode("utf-8"), senha_hash.encode("utf-8")):
        return jsonify({"erro": "Email ou senha incorretos"}), 401

    usuario = {"id": user_id, "email": em, "nome": nome}
    token = gerar_token(usuario)
    return jsonify({"token": token, "usuario": usuario, "mensagem": "Login realizado com sucesso!"})


@app.route("/api/auth/me")
def api_me():
    user = usuario_atual()
    if not user:
        return jsonify({"usuario": None, "modo_demo": True})
    return jsonify({"usuario": {"id": user["user_id"], "email": user["email"], "nome": user["nome"]}, "modo_demo": False})


@app.route("/api/jogos")
def api_jogos():
    user = usuario_atual()
    if user:
        return jsonify(carregar_jogos(usuario_id=user["user_id"]))
    # Guest: vê só os jogos do admin (id=1) — modo demo público
    return jsonify(carregar_jogos(usuario_id=1))


@app.route("/api/jogo/<int:jogo_id>")
def api_jogo(jogo_id):
    jogo = carregar_jogo(jogo_id)
    if jogo:
        return jsonify(jogo)
    return jsonify({"erro": "Jogo não encontrado"}), 404


@app.route("/api/capturas/<int:jogo_id>")
def api_capturas(jogo_id):
    """Lista as imagens de formação capturadas durante o processamento."""
    jogo = carregar_jogo(jogo_id)
    if not jogo:
        return jsonify({"erro": "Jogo não encontrado"}), 404
    rel = jogo.get("relatorio", {})
    pasta = rel.get("pasta_capturas")
    if not pasta or not os.path.exists(pasta):
        return jsonify({"capturas": []})

    # Lista todos os arquivos JPG da pasta e identifica a formação no nome
    imagens = []
    for arq in sorted(os.listdir(pasta)):
        if not arq.lower().endswith((".jpg", ".jpeg", ".png")):
            continue
        # Extrai formação do nome: formacao_4_3_3_min0023.jpg -> 4-3-3
        partes = arq.replace(".jpg", "").replace(".jpeg", "").split("_")
        formacao = "?"
        if len(partes) >= 4 and partes[0] == "formacao":
            # pega os números até encontrar "min"
            nums = []
            for p in partes[1:]:
                if p.startswith("min"):
                    break
                if p.isdigit():
                    nums.append(p)
            if nums:
                formacao = "-".join(nums)
        imagens.append({
            "arquivo":   arq,
            "formacao":  formacao,
            "url":       f"/api/captura/{jogo_id}/{arq}"
        })
    return jsonify({"capturas": imagens, "pasta": pasta})


@app.route("/api/captura/<int:jogo_id>/<path:filename>")
def api_captura_imagem(jogo_id, filename):
    """Serve uma imagem específica de captura."""
    jogo = carregar_jogo(jogo_id)
    if not jogo:
        return "", 404
    rel = jogo.get("relatorio", {})
    pasta = rel.get("pasta_capturas")
    if not pasta or not os.path.exists(pasta):
        return "", 404
    # Segurança: evita path traversal
    filename_seguro = os.path.basename(filename)
    caminho_completo = os.path.join(pasta, filename_seguro)
    if not os.path.exists(caminho_completo):
        return "", 404
    return send_file(caminho_completo, mimetype="image/jpeg")


@app.route("/api/heatmap/<int:jogo_id>")
def api_heatmap(jogo_id):
    """Retorna as posições normalizadas dos jogadores e da bola para o heatmap."""
    jogo = carregar_jogo(jogo_id)
    if not jogo:
        return jsonify({"erro": "Jogo não encontrado"}), 404
    rel = jogo.get("relatorio", {})
    heatmap = rel.get("heatmap", {})
    if not heatmap or (not heatmap.get("adversario") and not heatmap.get("nosso_time")):
        return jsonify({"erro": "Este jogo não tem dados de heatmap (processado antes da atualização)"}), 404
    return jsonify(heatmap)


@app.route("/api/importar", methods=["POST"])
def api_importar():
    n = importar_jsons()
    return jsonify({"mensagem": f"{n} jogo(s) importado(s) com sucesso!"})


@app.route("/api/salvar", methods=["POST"])
def api_salvar():
    """Recebe relatório do scout_tatico.py e salva no banco."""
    dados = request.json
    rel   = dados.get("relatorio", {})
    nome  = dados.get("adversario", "Adversário")
    video = dados.get("video", "")
    jogo_id = salvar_jogo(rel, nome, video)
    return jsonify({"id": jogo_id, "mensagem": "Jogo salvo com sucesso!"})




@app.route("/api/chat", methods=["POST"])
def api_chat():
    """Chatbot tático com histórico de conversa."""
    import urllib.request, json as json_lib
    dados     = request.json
    pergunta  = dados.get("pergunta", "").strip()
    jogo_id   = dados.get("jogo_id", None)
    historico = dados.get("historico", [])   # histórico da conversa

    if not pergunta:
        return jsonify({"resposta": "Por favor, faça uma pergunta."})

    # Carrega dados dos jogos
    jogos = carregar_jogos()
    if not jogos:
        return jsonify({"resposta": "Nenhum jogo analisado ainda. Processe um vídeo primeiro com o processar_video.py."})

    # Filtra por jogo específico se selecionado
    if jogo_id:
        jogo = carregar_jogo(int(jogo_id))
        contexto_jogos = [jogo] if jogo else jogos
    else:
        contexto_jogos = jogos

    # Monta contexto rico com todas as estatísticas
    ctx = ""
    for j in contexto_jogos[:5]:
        if not j:
            continue
        rel = j.get("relatorio", {}) if isinstance(j.get("relatorio"), dict) else {}
        adv = rel.get("adversario", {})
        pressao = rel.get("pressao_por_zona", {})
        fracos  = rel.get("pontos_fracos", [])
        sugest  = rel.get("sugestoes_taticas", [])

        ctx += f"""
=== JOGO: {j.get('adversario', '?')} ({j.get('data', '?')}) ===
Formação principal: {j.get('formacao', '?')}
Posse de bola: {j.get('posse_adv', '?')}%
Zona de maior pressão: {j.get('zona_pressao', '?')}
Zona mais fraca / descoberta: {j.get('zona_fraca', '?')}
Estilo de jogo: {j.get('estilo', '?')}
Compacidade: {adv.get('compacidade', '?')} (0=muito fechado, 1=muito aberto)
Transições sofridas: {adv.get('transicoes_sofridas', '?')}
Frames analisados: {rel.get('frames_analisados', '?')}

Pressão por zona do campo:
{chr(10).join(f'  {zona}: {val} ocorrências' for zona, val in pressao.items()) if pressao else '  Dados não disponíveis'}

Pontos fracos identificados:
{chr(10).join(f'  - {f}' for f in fracos) if fracos else '  Nenhum identificado'}

Sugestões táticas para vencer:
{chr(10).join(f'  - {s}' for s in sugest) if sugest else '  Nenhuma gerada'}
---"""

    # System prompt detalhado
    system_prompt = f"""Você é o Assistente Tático do Scout Tático — um sistema de análise de futebol por IA.
Você fala diretamente com o treinador do time e responde perguntas sobre o adversário de forma prática e objetiva.

REGRAS:
- Use SEMPRE os dados reais da análise abaixo para embasar as respostas
- Seja direto e prático — o treinador precisa de informações acionáveis
- Use formatação simples: listas quando necessário, sem markdown excessivo
- Responda em português brasileiro
- Máximo 4 parágrafos ou 6 itens de lista
- Se não houver dados suficientes, diga claramente

DADOS REAIS DA ANÁLISE:
{ctx}"""

    # Monta mensagens com histórico completo
    messages = []
    for h in historico[:-1]:  # histórico exceto a última (que é a pergunta atual)
        if h.get("role") in ("user", "assistant") and h.get("content"):
            messages.append({"role": h["role"], "content": h["content"]})
    messages.append({"role": "user", "content": pergunta})

    if not GROQ_API_KEY:
        return jsonify({"resposta": "❌ API key do Groq não configurada. Adicione GROQ_API_KEY no arquivo .env"})

    # Groq usa formato OpenAI-compatível: system vai dentro de messages
    groq_messages = [{"role": "system", "content": system_prompt}] + messages

    payload = {
        "model": "llama-3.3-70b-versatile",
        "max_tokens": 1024,
        "temperature": 0.7,
        "messages": groq_messages
    }

    req = urllib.request.Request(
        "https://api.groq.com/openai/v1/chat/completions",
        data=json_lib.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {GROQ_API_KEY}",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) ScoutTatico/1.0",
            "Accept": "application/json"
        }
    )

    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json_lib.loads(resp.read().decode("utf-8"))
            resposta = data["choices"][0]["message"]["content"]
            return jsonify({"resposta": resposta})
    except urllib.error.HTTPError as e:
        erro_body = e.read().decode("utf-8", errors="replace")
        print(f"[ERRO API] {e.code}: {erro_body}")  # log no terminal
        try:
            erro_json = json_lib.loads(erro_body)
            mensagem  = erro_json.get("error", {}).get("message", erro_body)
        except:
            mensagem = erro_body
        return jsonify({"resposta": f"Erro {e.code}: {mensagem}"})
    except Exception as e:
        print(f"[ERRO] {e}")
        return jsonify({"resposta": f"Erro ao conectar com a IA: {str(e)}"})



# ── UPLOAD E PROCESSAMENTO DE VÍDEO (com fila) ───────────────────────────────
def worker_processamento():
    """Worker que processa jobs da fila um por vez, em background."""
    global worker_status
    while True:
        job_id = fila_jobs.get()  # bloqueia até ter algo na fila
        job = jobs_status.get(job_id)
        if not job:
            fila_jobs.task_done()
            continue

        # Marca este como o job sendo processado agora
        worker_status["rodando"] = True
        worker_status["job_id"]  = job_id
        job["status"]      = "processando"
        job["iniciado_em"] = datetime.now().isoformat()
        job["mensagem"]    = "Iniciando processamento..."
        job["progresso"]   = 0

        try:
            import sys
            caminho     = job["caminho"]
            adversario  = job["adversario"]
            caminho_abs = os.path.abspath(caminho)
            script_path = os.path.abspath("processar_video.py")

            print(f"[WORKER] Job {job_id[:8]} | Adversário: {adversario}")

            if not os.path.exists(script_path):
                job["status"]   = "erro"
                job["erro"]     = "processar_video.py não encontrado!"
                job["mensagem"] = "❌ Arquivo processar_video.py não existe."
                continue

            cmd = [sys.executable, script_path,
                   "--video", caminho_abs,
                   "--adversario", adversario]
            cor_adv = job.get("cor_adv", "")
            if cor_adv:
                cmd.extend(["--cor-adv", cor_adv])
            uid = job.get("usuario_id", 1)
            cmd.extend(["--usuario-id", str(uid)])

            proc = subprocess.Popen(
                cmd, stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace",
                cwd=os.path.dirname(script_path) or None
            )

            for line in proc.stdout:
                line = line.strip()
                if line:
                    print(f"[VIDEO][{job_id[:8]}] {line}")
                    job["mensagem"] = line
                    if "%" in line and "Frame" in line:
                        try:
                            pct = float(line.split("[")[1].split("%")[0].strip())
                            job["progresso"] = int(pct)
                        except:
                            pass

            proc.wait()
            if proc.returncode == 0:
                job["progresso"]    = 100
                job["mensagem"]     = "✅ Processamento concluído!"
                job["status"]       = "concluido"
                job["finalizado_em"] = datetime.now().isoformat()
            else:
                job["status"]   = "erro"
                job["erro"]     = "Erro durante o processamento."
                job["mensagem"] = "❌ Falha no processamento."
        except Exception as e:
            job["status"]   = "erro"
            job["erro"]     = str(e)
            job["mensagem"] = f"Erro: {e}"
        finally:
            worker_status["rodando"] = False
            worker_status["job_id"]  = None
            # Remove vídeo temporário
            try:
                os.remove(job["caminho"])
            except:
                pass
            fila_jobs.task_done()


# Inicia o worker em uma thread daemon (roda sempre em background)
worker_thread = threading.Thread(target=worker_processamento, daemon=True)
worker_thread.start()


@app.route("/api/upload_video", methods=["POST"])
def api_upload_video():
    """Recebe o vídeo e adiciona à fila de processamento."""
    if "video" not in request.files:
        return jsonify({"erro": "Nenhum vídeo enviado."}), 400

    # Identifica o usuário (ou usa admin se for guest)
    user = usuario_atual()
    user_id = user["user_id"] if user else 1

    arquivo    = request.files["video"]
    adversario = request.form.get("adversario", "Adversário").strip() or "Adversário"
    cor_adv    = request.form.get("cor_adv", "").strip()  # ex: "#FF0000"

    if arquivo.filename == "":
        return jsonify({"erro": "Nome de arquivo inválido."}), 400

    # Salva o vídeo
    nome_arquivo = f"video_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{arquivo.filename}"
    caminho      = os.path.join(UPLOAD_FOLDER, nome_arquivo)
    arquivo.save(caminho)

    # Cria o job e adiciona à fila
    job_id = str(uuid_lib.uuid4())
    jobs_status[job_id] = {
        "id":          job_id,
        "usuario_id":  user_id,
        "adversario":  adversario,
        "cor_adv":     cor_adv,
        "caminho":     caminho,
        "status":      "aguardando",  # aguardando | processando | concluido | erro
        "progresso":   0,
        "mensagem":    "Na fila aguardando processamento...",
        "erro":        "",
        "criado_em":   datetime.now().isoformat(),
    }
    fila_jobs.put(job_id)

    # Calcula posição na fila
    posicao = sum(1 for jid, j in jobs_status.items() if j["status"] == "aguardando")

    return jsonify({
        "mensagem": f"✅ Vídeo '{adversario}' adicionado à fila!",
        "job_id":   job_id,
        "posicao":  posicao,
    })


@app.route("/api/status_processamento")
def api_status_processamento():
    """Retorna o status do job atual (compatibilidade com frontend antigo)."""
    # Pega o job sendo processado agora
    if worker_status["rodando"] and worker_status["job_id"]:
        job = jobs_status.get(worker_status["job_id"], {})
        return jsonify({
            "rodando":    True,
            "progresso":  job.get("progresso", 0),
            "mensagem":   job.get("mensagem", ""),
            "adversario": job.get("adversario", ""),
            "erro":       job.get("erro", ""),
        })
    # Pega o último job concluído ou com erro
    jobs_finalizados = [j for j in jobs_status.values() if j["status"] in ("concluido", "erro")]
    if jobs_finalizados:
        j = sorted(jobs_finalizados, key=lambda x: x.get("finalizado_em", ""), reverse=True)[0]
        return jsonify({
            "rodando":    False,
            "progresso":  j.get("progresso", 0),
            "mensagem":   j.get("mensagem", ""),
            "adversario": j.get("adversario", ""),
            "erro":       j.get("erro", ""),
        })
    return jsonify({"rodando": False, "progresso": 0, "mensagem": "", "adversario": "", "erro": ""})


@app.route("/api/fila")
def api_fila():
    """Retorna todos os jobs e a fila atual."""
    # Lista jobs ordenados por data de criação
    jobs = sorted(jobs_status.values(), key=lambda x: x.get("criado_em", ""))
    # Remove o caminho do arquivo da resposta (segurança)
    jobs_limpos = [{k: v for k, v in j.items() if k != "caminho"} for j in jobs]
    return jsonify({
        "jobs":      jobs_limpos,
        "rodando":   worker_status["rodando"],
        "tamanho":   fila_jobs.qsize(),
    })


@app.route("/api/fila/<job_id>", methods=["DELETE"])
def api_fila_remover(job_id):
    """Remove um job da fila (apenas se estiver aguardando)."""
    job = jobs_status.get(job_id)
    if not job:
        return jsonify({"erro": "Job não encontrado."}), 404
    if job["status"] != "aguardando":
        return jsonify({"erro": "Job já em processamento — não pode ser removido."}), 400
    # Marca como cancelado
    job["status"]   = "cancelado"
    job["mensagem"] = "Removido da fila pelo usuário"
    try:
        os.remove(job["caminho"])
    except:
        pass
    return jsonify({"mensagem": "Job removido da fila."})


# ── EXPORTAR PDF ───────────────────────────────────────────────────────────────
@app.route("/api/exportar_pdf/<int:jogo_id>")
def api_exportar_pdf(jogo_id):
    """Gera e retorna um PDF com o relatório tático do jogo."""
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.lib.colors import HexColor, white, black
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
    from reportlab.lib.enums import TA_LEFT, TA_CENTER

    jogo = carregar_jogo(jogo_id)
    if not jogo:
        return jsonify({"erro": "Jogo não encontrado."}), 404

    rel  = jogo.get("relatorio", {})
    adv  = rel.get("adversario", {})
    buf  = io.BytesIO()

    # Cores
    VERDE    = HexColor("#00C853")
    VERMELHO = HexColor("#FF5252")
    ESCURO   = HexColor("#0D1B2A")
    CINZA    = HexColor("#546E7A")
    BRANCO   = white

    doc = SimpleDocTemplate(buf, pagesize=A4,
        leftMargin=2*cm, rightMargin=2*cm,
        topMargin=2*cm, bottomMargin=2*cm)

    styles = getSampleStyleSheet()
    elementos = []

    # ── Cabeçalho ──
    titulo_style = ParagraphStyle("titulo",
        fontSize=28, fontName="Helvetica-Bold",
        textColor=ESCURO, spaceAfter=4)
    sub_style = ParagraphStyle("sub",
        fontSize=13, fontName="Helvetica",
        textColor=CINZA, spaceAfter=16)
    sec_style = ParagraphStyle("sec",
        fontSize=14, fontName="Helvetica-Bold",
        textColor=ESCURO, spaceBefore=16, spaceAfter=6)
    body_style = ParagraphStyle("body",
        fontSize=11, fontName="Helvetica",
        textColor=ESCURO, spaceAfter=5, leading=16)
    item_style = ParagraphStyle("item",
        fontSize=11, fontName="Helvetica",
        textColor=ESCURO, spaceAfter=4,
        leftIndent=12, leading=16)

    elementos.append(Paragraph("⚽ Scout Tático", titulo_style))
    elementos.append(Paragraph(f"Relatório Tático — {jogo.get('adversario', '?')}", sub_style))
    elementos.append(Paragraph(f"Data da análise: {jogo.get('data', '?')}  |  Frames analisados: {rel.get('frames_analisados', '?')}", body_style))
    elementos.append(HRFlowable(width="100%", thickness=2, color=VERDE, spaceAfter=14))

    # ── Dados do adversário ──
    elementos.append(Paragraph("📊 Dados do Adversário", sec_style))
    dados_tabela = [
        ["Formação Principal", adv.get("formacao_principal", "?")],
        ["Posse de Bola",      f"{adv.get('posse_bola_pct', '?')}%"],
        ["Zona de Pressão",    adv.get("zona_pressao", "?")],
        ["Zona Mais Fraca",    adv.get("zona_fraca", "?")],
        ["Estilo de Jogo",     adv.get("estilo_jogo", "?")],
        ["Compacidade",        str(adv.get("compacidade", "?"))],
        ["Transições Sofridas", str(adv.get("transicoes_sofridas", "?"))],
    ]
    t = Table(dados_tabela, colWidths=[6*cm, 10*cm])
    t.setStyle(TableStyle([
        ("BACKGROUND",  (0,0), (0,-1), HexColor("#F5F5F5")),
        ("FONTNAME",    (0,0), (0,-1), "Helvetica-Bold"),
        ("FONTSIZE",    (0,0), (-1,-1), 10),
        ("TEXTCOLOR",   (0,0), (-1,-1), ESCURO),
        ("ROWBACKGROUNDS", (0,0), (-1,-1), [HexColor("#FAFAFA"), BRANCO]),
        ("GRID",        (0,0), (-1,-1), 0.5, HexColor("#DDDDDD")),
        ("TOPPADDING",  (0,0), (-1,-1), 6),
        ("BOTTOMPADDING",(0,0),(-1,-1), 6),
        ("LEFTPADDING", (0,0), (-1,-1), 8),
    ]))
    elementos.append(t)
    elementos.append(Spacer(1, 12))

    # ── Pressão por zona ──
    pressao = rel.get("pressao_por_zona", {})
    if pressao:
        elementos.append(Paragraph("🗺️ Pressão por Zona do Campo", sec_style))
        zonas_ord = sorted(pressao.items(), key=lambda x: x[1], reverse=True)
        zona_data = [["Zona", "Ocorrências", "Intensidade"]]
        max_val = max(pressao.values()) if pressao.values() else 1
        for zona, val in zonas_ord:
            barras = int((val / max_val) * 10)
            barra  = "█" * barras + "░" * (10 - barras)
            zona_data.append([zona, str(int(val)), barra])
        zt = Table(zona_data, colWidths=[6*cm, 3*cm, 7*cm])
        zt.setStyle(TableStyle([
            ("BACKGROUND",  (0,0), (-1,0), ESCURO),
            ("TEXTCOLOR",   (0,0), (-1,0), BRANCO),
            ("FONTNAME",    (0,0), (-1,0), "Helvetica-Bold"),
            ("FONTSIZE",    (0,0), (-1,-1), 9),
            ("ROWBACKGROUNDS", (0,1), (-1,-1), [HexColor("#FAFAFA"), BRANCO]),
            ("GRID",        (0,0), (-1,-1), 0.5, HexColor("#DDDDDD")),
            ("TOPPADDING",  (0,0), (-1,-1), 5),
            ("BOTTOMPADDING",(0,0),(-1,-1), 5),
            ("LEFTPADDING", (0,0), (-1,-1), 8),
        ]))
        elementos.append(zt)
        elementos.append(Spacer(1, 12))

    # ── Pontos fracos ──
    fracos = rel.get("pontos_fracos", [])
    if fracos:
        elementos.append(Paragraph("⚠️ Pontos Fracos do Adversário", sec_style))
        for f in fracos:
            elementos.append(Paragraph(f"• {f}", item_style))
        elementos.append(Spacer(1, 8))

    # ── Sugestões táticas ──
    sugest = rel.get("sugestoes_taticas", [])
    if sugest:
        elementos.append(Paragraph("✅ Sugestões Táticas para Vencer", sec_style))
        for s in sugest:
            elementos.append(Paragraph(f"• {s}", item_style))

    # ── Rodapé ──
    elementos.append(Spacer(1, 20))
    elementos.append(HRFlowable(width="100%", thickness=1, color=CINZA))
    elementos.append(Paragraph(
        f"Gerado pelo Scout Tático — {datetime.now().strftime('%d/%m/%Y %H:%M')}",
        ParagraphStyle("footer", fontSize=9, fontName="Helvetica",
                       textColor=CINZA, alignment=TA_CENTER, spaceBefore=6)))

    doc.build(elementos)
    buf.seek(0)

    nome_arquivo = f"scout_{jogo.get('adversario','relatorio').replace(' ','_')}.pdf"
    return send_file(buf, mimetype="application/pdf",
                     as_attachment=True, download_name=nome_arquivo)
# -- ANALISE DE DADOS ---------------------------------------------------------
@app.route('/api/analise/geral', methods=['GET'])
@login_obrigatorio
def api_analise_geral():
    try:
        conn = sqlite3.connect(DB_PATH)
        df = pd.read_sql_query("SELECT * FROM jogos", conn)
        conn.close()

        if df.empty:
            return jsonify({"erro": "Nenhum jogo encontrado"}), 404

        resultado = {
    "total_jogos": int(len(df)),
    "adversarios_unicos": int(df['adversario'].nunique()),
    "posse_media": float(round(df['posse_adv'].mean(), 1)),
    "posse_maxima": float(round(df['posse_adv'].max(), 1)),
    "posse_minima": float(round(df['posse_adv'].min(), 1)),
    "formacoes": {k: int(v) for k, v in df['formacao'].value_counts().to_dict().items()},
    "zonas_pressao": {k: int(v) for k, v in df['zona_pressao'].value_counts().to_dict().items()},
    "zonas_fracas": {k: int(v) for k, v in df['zona_fraca'].value_counts().to_dict().items()},
    "estilos": {k: int(v) for k, v in df['estilo'].value_counts().to_dict().items()},
    "compacidade_media": float(round(df['compacidade'].mean(), 2)),
    "formacao_dominante": str(df['formacao'].mode()[0]),
    "jogos": [
        {
            "id": int(r['id']),
            "data": str(r['data']),
            "adversario": str(r['adversario']),
            "formacao": str(r['formacao']),
            "posse_adv": int(r['posse_adv']),
            "zona_pressao": str(r['zona_pressao']),
            "zona_fraca": str(r['zona_fraca']),
            "estilo": str(r['estilo']),
            "compacidade": float(r['compacidade']),
        }
        for _, r in df.iterrows()
    ],
}
        return jsonify(resultado)
    except Exception as e:
        return jsonify({"erro": str(e)}), 500


@app.route('/api/analise/adversario/<nome>', methods=['GET'])
@login_obrigatorio
def api_analise_adversario(nome):
    try:
        conn = sqlite3.connect(DB_PATH)
        df = pd.read_sql_query("SELECT * FROM jogos WHERE adversario LIKE ?",
                               conn, params=[f"%{nome}%"])
        conn.close()

        if df.empty:
            return jsonify({"erro": f"Nenhum jogo encontrado para: {nome}"}), 404

        resultado = {
            "adversario": nome,
            "total_jogos": len(df),
            "posse_media": round(df['posse_adv'].mean(), 1),
            "formacao_mais_usada": df['formacao'].mode()[0],
            "zona_pressao_favorita": df['zona_pressao'].mode()[0],
            "zona_fraca_recorrente": df['zona_fraca'].mode()[0],
            "compacidade_media": round(df['compacidade'].mean(), 2),
            "jogos": df[['id','data','formacao','posse_adv',
                         'estilo','compacidade']].to_dict(orient='records'),
        }
        return jsonify(resultado)
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"erro": str(e)}), 500

        # -- EXPORTAR PDF COM GRAFICOS ------------------------------------------------
@app.route('/api/analise/exportar-pdf', methods=['GET'])
@login_obrigatorio
def api_exportar_analise_pdf():
    try:
        conn = sqlite3.connect(DB_PATH)
        df = pd.read_sql_query("SELECT * FROM jogos", conn)
        conn.close()

        if df.empty:
            return jsonify({"erro": "Nenhum jogo encontrado"}), 404

        import plotly.graph_objects as go
        from reportlab.lib.pagesizes import A4
        from reportlab.lib import colors
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import cm
        import tempfile, io

        # Gera graficos como imagem
        def grafico_para_bytes(fig):
            return fig.to_image(format="png", width=700, height=350)

        # Grafico posse
        fig1 = go.Figure(go.Bar(
            x=[f"{r['adversario']}" for _, r in df.iterrows()],
            y=df['posse_adv'].tolist(),
            marker_color='#e63946'
        ))
        fig1.update_layout(title='Posse de Bola por Jogo', paper_bgcolor='white', plot_bgcolor='white')
        img1 = grafico_para_bytes(fig1)

        # Grafico formacoes
        form_counts = df['formacao'].value_counts()
        fig2 = go.Figure(go.Bar(x=form_counts.index.tolist(), y=form_counts.values.tolist(), marker_color='#457b9d'))
        fig2.update_layout(title='Formacoes Mais Usadas', paper_bgcolor='white', plot_bgcolor='white')
        img2 = grafico_para_bytes(fig2)

        # Grafico estilos
        estilo_counts = df['estilo'].value_counts()
        fig3 = go.Figure(go.Pie(labels=estilo_counts.index.tolist(), values=estilo_counts.values.tolist()))
        fig3.update_layout(title='Estilos de Jogo', paper_bgcolor='white')
        img3 = grafico_para_bytes(fig3)

        # Monta PDF
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4,
                                rightMargin=2*cm, leftMargin=2*cm,
                                topMargin=2*cm, bottomMargin=2*cm)
        styles = getSampleStyleSheet()
        titulo_style = ParagraphStyle('titulo', parent=styles['Title'], fontSize=18, textColor=colors.HexColor('#e63946'))
        subtitulo_style = ParagraphStyle('sub', parent=styles['Heading2'], fontSize=13, textColor=colors.HexColor('#333333'))

        elementos = []
        elementos.append(Paragraph("Scout Tatico — Analise de Dados", titulo_style))
        elementos.append(Spacer(1, 0.5*cm))
        elementos.append(Paragraph(f"Total de jogos: {len(df)} | Adversarios: {df['adversario'].nunique()}", styles['Normal']))
        elementos.append(Paragraph(f"Posse media: {df['posse_adv'].mean():.1f}% | Formacao dominante: {df['formacao'].mode()[0]}", styles['Normal']))
        elementos.append(Spacer(1, 0.5*cm))

        # Tabela de jogos
        elementos.append(Paragraph("Historico de Jogos", subtitulo_style))
        tabela_dados = [['Data', 'Adversario', 'Formacao', 'Posse', 'Estilo']]
        for _, r in df.iterrows():
            tabela_dados.append([r['data'], r['adversario'], r['formacao'], f"{r['posse_adv']}%", r['estilo']])
        tabela = Table(tabela_dados, colWidths=[3.5*cm, 3.5*cm, 2.5*cm, 2*cm, 5*cm])
        tabela.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#e63946')),
            ('TEXTCOLOR', (0,0), (-1,0), colors.white),
            ('FONTSIZE', (0,0), (-1,-1), 9),
            ('GRID', (0,0), (-1,-1), 0.5, colors.grey),
            ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#f5f5f5')]),
        ]))
        elementos.append(tabela)
        elementos.append(Spacer(1, 0.5*cm))

        # Graficos
        for img_bytes, titulo in [(img1, 'Posse de Bola'), (img2, 'Formacoes'), (img3, 'Estilos')]:
            elementos.append(Paragraph(titulo, subtitulo_style))
            img_buf = io.BytesIO(img_bytes)
            elementos.append(Image(img_buf, width=15*cm, height=7.5*cm))
            elementos.append(Spacer(1, 0.3*cm))

        doc.build(elementos)
        buffer.seek(0)

        return send_file(buffer, mimetype='application/pdf',
                        as_attachment=True, download_name='analise_scout_tatico.pdf')
    except Exception as e:
        return jsonify({"erro": str(e)}), 500


# -- EXPORTAR WORD COM GRAFICOS -----------------------------------------------
@app.route('/api/analise/exportar-docx', methods=['GET'])
@login_obrigatorio
def api_exportar_analise_docx():
    try:
        conn = sqlite3.connect(DB_PATH)
        df = pd.read_sql_query("SELECT * FROM jogos", conn)
        conn.close()

        if df.empty:
            return jsonify({"erro": "Nenhum jogo encontrado"}), 404

        import plotly.graph_objects as go
        from docx import Document
        from docx.shared import Inches, Pt, RGBColor
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        import io

        def grafico_para_bytes(fig):
            return fig.to_image(format="png", width=700, height=350)

        # Graficos
        fig1 = go.Figure(go.Bar(
            x=[r['adversario'] for _, r in df.iterrows()],
            y=df['posse_adv'].tolist(),
            marker_color='#e63946'
        ))
        fig1.update_layout(title='Posse de Bola por Jogo', paper_bgcolor='white', plot_bgcolor='white')
        img1 = grafico_para_bytes(fig1)

        form_counts = df['formacao'].value_counts()
        fig2 = go.Figure(go.Bar(x=form_counts.index.tolist(), y=form_counts.values.tolist(), marker_color='#457b9d'))
        fig2.update_layout(title='Formacoes Mais Usadas', paper_bgcolor='white', plot_bgcolor='white')
        img2 = grafico_para_bytes(fig2)

        estilo_counts = df['estilo'].value_counts()
        fig3 = go.Figure(go.Pie(labels=estilo_counts.index.tolist(), values=estilo_counts.values.tolist()))
        fig3.update_layout(title='Estilos de Jogo', paper_bgcolor='white')
        img3 = grafico_para_bytes(fig3)

        # Monta Word
        doc = Document()

        # Titulo
        titulo = doc.add_heading('Scout Tatico — Analise de Dados', 0)
        titulo.alignment = WD_ALIGN_PARAGRAPH.CENTER

        # Resumo
        doc.add_heading('Resumo Executivo', level=1)
        doc.add_paragraph(f"Total de jogos analisados: {len(df)}")
        doc.add_paragraph(f"Adversarios unicos: {df['adversario'].nunique()}")
        doc.add_paragraph(f"Posse media adversaria: {df['posse_adv'].mean():.1f}%")
        doc.add_paragraph(f"Formacao mais usada: {df['formacao'].mode()[0]}")
        doc.add_paragraph(f"Zona de pressao mais comum: {df['zona_pressao'].mode()[0]}")
        doc.add_paragraph(f"Zona fraca mais recorrente: {df['zona_fraca'].mode()[0]}")

        # Tabela
        doc.add_heading('Historico de Jogos', level=1)
        tabela = doc.add_table(rows=1, cols=5)
        tabela.style = 'Table Grid'
        cabecalho = tabela.rows[0].cells
        for i, col in enumerate(['Data', 'Adversario', 'Formacao', 'Posse', 'Estilo']):
            cabecalho[i].text = col

        for _, r in df.iterrows():
            linha = tabela.add_row().cells
            linha[0].text = str(r['data'])
            linha[1].text = str(r['adversario'])
            linha[2].text = str(r['formacao'])
            linha[3].text = f"{r['posse_adv']}%"
            linha[4].text = str(r['estilo'])

        # Graficos
        doc.add_heading('Graficos', level=1)
        for img_bytes, titulo_img in [(img1, 'Posse de Bola'), (img2, 'Formacoes'), (img3, 'Estilos de Jogo')]:
            doc.add_heading(titulo_img, level=2)
            img_buf = io.BytesIO(img_bytes)
            doc.add_picture(img_buf, width=Inches(6))

        buffer = io.BytesIO()
        doc.save(buffer)
        buffer.seek(0)

        return send_file(buffer, mimetype='application/vnd.openxmlformats-officedocument.wordprocessingml.document',
                        as_attachment=True, download_name='analise_scout_tatico.docx')
    except Exception as e:
        return jsonify({"erro": str(e)}), 500
# ── MAIN ───────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    init_db()
    n = importar_jsons()
    if n > 0:
        print(f"[DB] {n} jogo(s) importado(s) automaticamente!")

    print("\n" + "="*50)
    print("  PAINEL WEB — Scout Tático")
    print("="*50)
    print("\n  Acesso local:")
    print("  http://localhost:5000")

    # ── Túnel ngrok do React (porta 5173) — único túnel da conta gratuita ──
    if NGROK_AUTHTOKEN:
        try:
            from pyngrok import ngrok, conf
            conf.get_default().auth_token = NGROK_AUTHTOKEN

            # Túnel ÚNICO apontando para o React (5173)
            # O React tem proxy interno que redireciona /api/* para o Python (5000)
            tunnel = ngrok.connect(5173, "http")
            print("\n  🌍 Acesso PÚBLICO (qualquer rede do mundo):")
            print(f"  ⚛  Painel React: {tunnel.public_url}")
            print("\n  ⚠ Compartilhe esta URL com quem quiser acessar.")
            print("  💡 O React redireciona automaticamente as chamadas para a API.")
        except Exception as e:
            print(f"\n  [Aviso] Nao foi possivel iniciar ngrok: {e}")
            print("  Continuando apenas no acesso local...")
    else:
        print("\n  💡 Para acesso PUBLICO, configure NGROK_AUTHTOKEN no .env")

    print("\n  Pressione Ctrl+C para parar\n")
    app.run(debug=False, port=5000, host="0.0.0.0")


# ── CHATBOT TÁTICO ─────────────────────────────────────────────────────────────