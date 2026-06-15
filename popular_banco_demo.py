import sqlite3
import json
from datetime import datetime

DB_PATH = "scout_historico.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS jogos (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            data         TEXT,
            adversario   TEXT,
            video        TEXT,
            formacao     TEXT,
            posse_adv    INTEGER,
            zona_pressao TEXT,
            zona_fraca   TEXT,
            estilo       TEXT,
            compacidade  REAL,
            frames       INTEGER,
            relatorio    TEXT,
            usuario_id   INTEGER DEFAULT 1
        )
    """)
    conn.commit()
    conn.close()

jogos_demo = [
    {
        "data": "10/05/2026 14:00",
        "adversario": "Paraguai",
        "video": "jogo1.mp4",
        "formacao": "4-3-3",
        "posse_adv": 58,
        "zona_pressao": "Ataque Central",
        "zona_fraca": "Defesa Esquerda",
        "estilo": "Ofensivo (linha alta)",
        "compacidade": 0.68,
        "frames": 9200,
        "relatorio": {
            "data_analise": "10/05/2026 14:00",
            "frames_analisados": 9200,
            "adversario": {
                "formacao_principal": "4-3-3",
                "posse_bola_pct": 58,
                "zona_pressao": "Ataque Central",
                "zona_fraca": "Defesa Esquerda",
                "estilo_jogo": "Ofensivo (linha alta)",
                "compacidade": 0.68,
                "transicoes_sofridas": 12
            },
            "pontos_fracos": [
                "Formacao 4-3-3: Espaco nas costas dos laterais quando atacam",
                "Zona menos coberta: Defesa Esquerda",
                "Linha alta — vulneravel a bolas em profundidade"
            ],
            "sugestoes_taticas": [
                "Formacao recomendada: Use 4-5-1 para fechar o meio e explorar contra-ataques",
                "Direcione jogadas para: Defesa Esquerda",
                "Bolas longas nas costas da defesa",
                "Pressione alto para forcar erros do goleiro"
            ],
            "pressao_por_zona": {
                "Defesa Esquerda": 120, "Defesa Central": 180, "Defesa Direita": 140,
                "Meio Esquerdo": 210, "Centro": 380, "Meio Direito": 190,
                "Ataque Esquerdo": 290, "Ataque Central": 420, "Ataque Direito": 310
            },
            "heatmap": {"adversario": [], "nosso_time": [], "bola": []},
            "timeline": {"formacoes": [], "fps": 30, "total_frames": 9200}
        }
    },
    {
        "data": "17/05/2026 16:00",
        "adversario": "Argentina",
        "video": "jogo2.mp4",
        "formacao": "4-4-2",
        "posse_adv": 65,
        "zona_pressao": "Meio Esquerdo",
        "zona_fraca": "Defesa Direita",
        "estilo": "Ofensivo (linha alta)",
        "compacidade": 0.72,
        "frames": 8800,
        "relatorio": {
            "data_analise": "17/05/2026 16:00",
            "frames_analisados": 8800,
            "adversario": {
                "formacao_principal": "4-4-2",
                "posse_bola_pct": 65,
                "zona_pressao": "Meio Esquerdo",
                "zona_fraca": "Defesa Direita",
                "estilo_jogo": "Ofensivo (linha alta)",
                "compacidade": 0.72,
                "transicoes_sofridas": 8
            },
            "pontos_fracos": [
                "Formacao 4-4-2: Meio-campo exposto em transicoes rapidas",
                "Zona menos coberta: Defesa Direita",
                "Muita posse — pressao alta pode forcar erros"
            ],
            "sugestoes_taticas": [
                "Formacao recomendada: Use 4-3-3 para superioridade no meio-campo",
                "Direcione jogadas para: Defesa Direita",
                "Bolas longas nas costas da defesa",
                "Treine bolas paradas — podem ser decisivas"
            ],
            "pressao_por_zona": {
                "Defesa Esquerda": 150, "Defesa Central": 200, "Defesa Direita": 130,
                "Meio Esquerdo": 420, "Centro": 350, "Meio Direito": 280,
                "Ataque Esquerdo": 310, "Ataque Central": 380, "Ataque Direito": 290
            },
            "heatmap": {"adversario": [], "nosso_time": [], "bola": []},
            "timeline": {"formacoes": [], "fps": 30, "total_frames": 8800}
        }
    },
    {
        "data": "24/05/2026 15:00",
        "adversario": "Uruguai",
        "video": "jogo3.mp4",
        "formacao": "4-2-3-1",
        "posse_adv": 45,
        "zona_pressao": "Defesa Central",
        "zona_fraca": "Ataque Direito",
        "estilo": "Defensivo (bloco baixo)",
        "compacidade": 0.31,
        "frames": 7900,
        "relatorio": {
            "data_analise": "24/05/2026 15:00",
            "frames_analisados": 7900,
            "adversario": {
                "formacao_principal": "4-2-3-1",
                "posse_bola_pct": 45,
                "zona_pressao": "Defesa Central",
                "zona_fraca": "Ataque Direito",
                "estilo_jogo": "Defensivo (bloco baixo)",
                "compacidade": 0.31,
                "transicoes_sofridas": 18
            },
            "pontos_fracos": [
                "Formacao 4-2-3-1: Flancos abertos quando meia avancado sobe",
                "Zona menos coberta: Ataque Direito",
                "Bloco compacto — use velocidade nas pontas"
            ],
            "sugestoes_taticas": [
                "Formacao recomendada: Use 4-4-2 para marcar o meia avancado",
                "Direcione jogadas para: Ataque Direito",
                "Paciencia na construcao — evite passes longos",
                "Use laterais para abrir espacos e cruzamentos"
            ],
            "pressao_por_zona": {
                "Defesa Esquerda": 280, "Defesa Central": 420, "Defesa Direita": 310,
                "Meio Esquerdo": 180, "Centro": 220, "Meio Direito": 160,
                "Ataque Esquerdo": 90, "Ataque Central": 110, "Ataque Direito": 80
            },
            "heatmap": {"adversario": [], "nosso_time": [], "bola": []},
            "timeline": {"formacoes": [], "fps": 30, "total_frames": 7900}
        }
    },
    {
        "data": "31/05/2026 19:00",
        "adversario": "Chile",
        "video": "jogo4.mp4",
        "formacao": "3-5-2",
        "posse_adv": 52,
        "zona_pressao": "Centro",
        "zona_fraca": "Defesa Esquerda",
        "estilo": "Equilibrado",
        "compacidade": 0.51,
        "frames": 8500,
        "relatorio": {
            "data_analise": "31/05/2026 19:00",
            "frames_analisados": 8500,
            "adversario": {
                "formacao_principal": "3-5-2",
                "posse_bola_pct": 52,
                "zona_pressao": "Centro",
                "zona_fraca": "Defesa Esquerda",
                "estilo_jogo": "Equilibrado",
                "compacidade": 0.51,
                "transicoes_sofridas": 15
            },
            "pontos_fracos": [
                "Formacao 3-5-2: Pontas vulneraveis a bolas em profundidade",
                "Zona menos coberta: Defesa Esquerda"
            ],
            "sugestoes_taticas": [
                "Formacao recomendada: Use 4-3-3 com pontas rapidos pelos flancos",
                "Direcione jogadas para: Defesa Esquerda",
                "Paciencia na construcao — evite passes longos",
                "Treine bolas paradas — podem ser decisivas"
            ],
            "pressao_por_zona": {
                "Defesa Esquerda": 160, "Defesa Central": 240, "Defesa Direita": 180,
                "Meio Esquerdo": 290, "Centro": 410, "Meio Direito": 270,
                "Ataque Esquerdo": 200, "Ataque Central": 310, "Ataque Direito": 220
            },
            "heatmap": {"adversario": [], "nosso_time": [], "bola": []},
            "timeline": {"formacoes": [], "fps": 30, "total_frames": 8500}
        }
    },
    {
        "data": "07/06/2026 15:00",
        "adversario": "Paraguai",
        "video": "jogo5.mp4",
        "formacao": "4-3-3",
        "posse_adv": 61,
        "zona_pressao": "Ataque Esquerdo",
        "zona_fraca": "Defesa Direita",
        "estilo": "Ofensivo (linha alta)",
        "compacidade": 0.66,
        "frames": 9100,
        "relatorio": {
            "data_analise": "07/06/2026 15:00",
            "frames_analisados": 9100,
            "adversario": {
                "formacao_principal": "4-3-3",
                "posse_bola_pct": 61,
                "zona_pressao": "Ataque Esquerdo",
                "zona_fraca": "Defesa Direita",
                "estilo_jogo": "Ofensivo (linha alta)",
                "compacidade": 0.66,
                "transicoes_sofridas": 10
            },
            "pontos_fracos": [
                "Formacao 4-3-3: Espaco nas costas dos laterais quando atacam",
                "Zona menos coberta: Defesa Direita",
                "Muita posse — pressao alta pode forcar erros"
            ],
            "sugestoes_taticas": [
                "Formacao recomendada: Use 4-5-1 para fechar o meio e explorar contra-ataques",
                "Direcione jogadas para: Defesa Direita",
                "Bolas longas nas costas da defesa",
                "Treine bolas paradas — podem ser decisivas"
            ],
            "pressao_por_zona": {
                "Defesa Esquerda": 140, "Defesa Central": 190, "Defesa Direita": 120,
                "Meio Esquerdo": 240, "Centro": 360, "Meio Direito": 200,
                "Ataque Esquerdo": 420, "Ataque Central": 380, "Ataque Direito": 290
            },
            "heatmap": {"adversario": [], "nosso_time": [], "bola": []},
            "timeline": {"formacoes": [], "fps": 30, "total_frames": 9100}
        }
    },
]

def popular():
    init_db()
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    # Limpa dados anteriores
    c.execute("DELETE FROM jogos")

    for j in jogos_demo:
        c.execute("""
            INSERT INTO jogos (data, adversario, video, formacao, posse_adv,
            zona_pressao, zona_fraca, estilo, compacidade, frames, relatorio, usuario_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
        """, (
            j["data"], j["adversario"], j["video"], j["formacao"],
            j["posse_adv"], j["zona_pressao"], j["zona_fraca"],
            j["estilo"], j["compacidade"], j["frames"],
            json.dumps(j["relatorio"], ensure_ascii=False)
        ))

    conn.commit()
    conn.close()
    print(f"{len(jogos_demo)} jogos inseridos com sucesso!")
    print("Adversarios: Paraguai (x2), Argentina, Uruguai, Chile")

if __name__ == "__main__":
    popular()