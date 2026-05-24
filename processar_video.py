"""
PROCESSADOR DE VÍDEO — Scout Tático (Modo Background)
======================================================
Processa o vídeo completo em alta qualidade sem interface gráfica.
Ao terminar, salva o relatório completo no banco de dados e
disponibiliza no painel web para o treinador consultar.

Uso:
  python processar_video.py --video jogo.mp4
  python processar_video.py --video jogo.mp4 --adversario "Real Madrid"

Depois acesse o painel web:
  python painel_web.py
  http://localhost:5000
"""

import os, cv2, json, argparse, time, sqlite3, requests
import numpy as np
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from ultralytics import YOLO

os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"

# ── CONFIG — Máxima qualidade sem se preocupar com FPS ────────────────────────
MODEL_PATH  = "runs/detect/runs/detect/futebol_v22/weights/best.pt"
CONF        = 0.20
CONF_BOLA   = 0.15
BOLA_MAX_AREA = 0.002
IMGSZ       = 1280   # máxima qualidade
SKIP_FRAMES = 1      # processa TODOS os frames

CLASSES_JOGADOR = ("player", "goalkeeper")
CLASSE_BOLA     = "ball"
CLASSE_ARBITRO  = "referee"

FORMACOES = {
    (4,3,3):   "4-3-3", (4,4,2):   "4-4-2",
    (4,2,3,1): "4-2-3-1", (3,5,2): "3-5-2",
    (3,4,3):   "3-4-3", (5,3,2):   "5-3-2",
    (5,4,1):   "5-4-1", (4,5,1):   "4-5-1",
    (4,1,4,1): "4-1-4-1",
}

ZONAS = {
    (0,0): "Defesa Esquerda",   (1,0): "Defesa Central",   (2,0): "Defesa Direita",
    (0,1): "Meio Esquerdo",     (1,1): "Centro",            (2,1): "Meio Direito",
    (0,2): "Ataque Esquerdo",   (1,2): "Ataque Central",    (2,2): "Ataque Direito",
}

DB_PATH = "scout_historico.db"


# ── BANCO DE DADOS ─────────────────────────────────────────────────────────────
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c    = conn.cursor()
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
            relatorio    TEXT
        )
    """)
    conn.commit()
    conn.close()


def salvar_no_banco(relatorio, adversario, video):
    conn = sqlite3.connect(DB_PATH)
    c    = conn.cursor()
    adv  = relatorio.get("adversario", {})
    c.execute("""
        INSERT INTO jogos
        (data, adversario, video, formacao, posse_adv, zona_pressao,
         zona_fraca, estilo, compacidade, frames, relatorio)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        relatorio.get("data_analise", datetime.now().strftime("%d/%m/%Y %H:%M")),
        adversario,
        video,
        adv.get("formacao_principal", "?"),
        adv.get("posse_bola_pct", 0),
        adv.get("zona_pressao", "?"),
        adv.get("zona_fraca", "?"),
        adv.get("estilo_jogo", "?"),
        adv.get("compacidade", 0),
        relatorio.get("frames_analisados", 0),
        json.dumps(relatorio, ensure_ascii=False),
    ))
    conn.commit()
    conn.close()
    print(f"[DB] Relatório salvo no banco de dados!")


# ── CLASSIFICADOR DE TIMES ─────────────────────────────────────────────────────
class ClassificadorTimes:
    def __init__(self, cor_adv_ref=None):
        """
        cor_adv_ref: BGR da cor da camisa do adversário (lista [B, G, R]) ou None.
                     Se fornecida, força o classificador a alocar essa cor como adversário.
        """
        self.amostras    = []
        self.centro_a    = None  # adversário
        self.centro_b    = None  # nosso time
        self.calibrado   = False
        self.N_CAL       = 60
        self.cor_adv_ref = np.array(cor_adv_ref, dtype=np.float32) if cor_adv_ref else None

    def _roi(self, frame, x1, y1, x2, y2):
        h, w = y2-y1, x2-x1
        ry1 = y1+int(h*0.20); ry2 = y1+int(h*0.65)
        rx1 = x1+int(w*0.15); rx2 = x1+int(w*0.85)
        ry1,ry2 = max(ry1,0), min(ry2,frame.shape[0]-1)
        rx1,rx2 = max(rx1,0), min(rx2,frame.shape[1]-1)
        roi = frame[ry1:ry2, rx1:rx2]
        return roi if roi.size > 0 else None

    def _cor(self, frame, x1, y1, x2, y2):
        roi = self._roi(frame, x1, y1, x2, y2)
        if roi is None: return None
        hsv   = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
        grama = cv2.inRange(hsv, (35,40,40), (85,255,255))
        mask  = cv2.bitwise_not(grama)
        pix   = roi[mask > 0]
        return pix.mean(axis=0) if len(pix) >= 10 else roi.mean(axis=(0,1))

    def adicionar(self, frame, x1, y1, x2, y2):
        c = self._cor(frame, x1, y1, x2, y2)
        if c is not None:
            self.amostras.append(c.astype(np.float32))
        if len(self.amostras) >= self.N_CAL and not self.calibrado:
            self._calibrar()

    def _calibrar(self):
        dados = np.array(self.amostras, dtype=np.float32)
        crit  = (cv2.TERM_CRITERIA_EPS+cv2.TERM_CRITERIA_MAX_ITER, 50, 0.5)
        _, _, centros = cv2.kmeans(dados, 2, None, crit, 15, cv2.KMEANS_PP_CENTERS)

        # Se o usuário forneceu a cor do adversário, atribui automaticamente
        if self.cor_adv_ref is not None:
            d0 = np.linalg.norm(centros[0] - self.cor_adv_ref)
            d1 = np.linalg.norm(centros[1] - self.cor_adv_ref)
            if d0 <= d1:
                self.centro_a, self.centro_b = centros[0], centros[1]
            else:
                self.centro_a, self.centro_b = centros[1], centros[0]
            print(f"[Classificador] Times calibrados usando cor de referência!")
            print(f"  Cor de referência (adv) BGR: {self.cor_adv_ref.astype(int)}")
        else:
            # Fallback: pega o de maior saturação como adversário
            hsv_a = cv2.cvtColor(np.uint8([[centros[0].astype(np.uint8)]]), cv2.COLOR_BGR2HSV)[0][0]
            hsv_b = cv2.cvtColor(np.uint8([[centros[1].astype(np.uint8)]]), cv2.COLOR_BGR2HSV)[0][0]
            if hsv_a[1] >= hsv_b[1]:
                self.centro_a, self.centro_b = centros[0], centros[1]
            else:
                self.centro_a, self.centro_b = centros[1], centros[0]
            print(f"[Classificador] Times calibrados automaticamente (sem cor de referência)!")

        self.calibrado = True
        print(f"  Adv BGR: {self.centro_a.astype(int)}")
        print(f"  Nosso BGR: {self.centro_b.astype(int)}")

    def classificar(self, frame, x1, y1, x2, y2):
        c = self._cor(frame, x1, y1, x2, y2)
        if c is None: return 'A'
        if not self.calibrado: return 'A'
        da = np.linalg.norm(c - self.centro_a)
        db = np.linalg.norm(c - self.centro_b)
        return 'A' if da <= db else 'B'


# ── ANÁLISE TÁTICA ─────────────────────────────────────────────────────────────
class AnaliseTatica:
    def __init__(self):
        self.posicoes_adv   = []
        self.posicoes_nosso = []
        self.posse_adv      = 0
        self.posse_nosso    = 0
        self.hist_form_adv  = []
        self.hist_form_nosso = []
        self.pressao_adv    = np.zeros((3,3), dtype=np.float32)
        self.compacidade_frames = []
        self.transicoes     = 0
        self._tinha_posse   = False
        # ── HEATMAP ── posições normalizadas (0-1) de cada jogador em cada frame
        self.heatmap_adv    = []  # lista de (x, y) acumuladas
        self.heatmap_nosso  = []  # lista de (x, y) acumuladas
        self.heatmap_bola   = []  # lista de (x, y) da bola
        # ── TIMELINE ── formações detectadas com frame timestamp
        self.timeline_form_adv = []   # [{frame: N, formacao: '4-3-3'}, ...]
        self.fps_video         = 30   # será atualizado durante o processamento
        self.total_frames      = 0    # total de frames do vídeo

    def atualizar(self, h, w, jog_adv, jog_nosso, pos_bola):
        if not jog_adv and not jog_nosso: return
        norm_adv   = [(x/w, y/h) for x,y in jog_adv]
        norm_nosso = [(x/w, y/h) for x,y in jog_nosso]
        # Coleta posições para heatmap (limita a 30k pontos para não inchar JSON)
        if len(self.heatmap_adv) < 30000:
            self.heatmap_adv.extend([(round(x,3), round(y,3)) for x,y in norm_adv])
        if len(self.heatmap_nosso) < 30000:
            self.heatmap_nosso.extend([(round(x,3), round(y,3)) for x,y in norm_nosso])
        if pos_bola and len(self.heatmap_bola) < 10000:
            self.heatmap_bola.append((round(pos_bola[0]/w,3), round(pos_bola[1]/h,3)))
        for x,y in norm_adv:
            zx = min(int(x*3), 2)
            zy = min(int(y*3), 2)
            self.pressao_adv[zy,zx] += 1
        if pos_bola and (jog_adv or jog_nosso):
            bx,by = pos_bola[0]/w, pos_bola[1]/h
            da = min(((bx-x)**2+(by-y)**2)**.5 for x,y in norm_adv) if norm_adv else 9999
            db = min(((bx-x)**2+(by-y)**2)**.5 for x,y in norm_nosso) if norm_nosso else 9999
            tem = da < db
            if tem: self.posse_adv += 1
            else:   self.posse_nosso += 1
            if self._tinha_posse != tem: self.transicoes += 1
            self._tinha_posse = tem
        if len(jog_adv) >= 4:
            ys = sorted([y/h for _,y in jog_adv])
            self.compacidade_frames.append(ys[-1]-ys[0])

    def detectar_formacao(self, posicoes_y_norm):
        if len(posicoes_y_norm) < 5: return "?"
        yn = sorted(posicoes_y_norm)
        outfield = yn[1:] if len(yn) > 1 else yn
        z1 = sum(1 for y in outfield if y < 0.33)
        z2 = sum(1 for y in outfield if 0.33 <= y < 0.66)
        z3 = sum(1 for y in outfield if y >= 0.66)
        tupla  = tuple(z for z in [z1,z2,z3] if z > 0)
        melhor, menor = None, 999
        for ft,fn in FORMACOES.items():
            ft3 = ft[-3:]
            d   = sum(abs(a-b) for a,b in zip(ft3, tupla[:len(ft3)]))
            if d < menor: menor,melhor = d,fn
        return melhor or f"{z1}-{z2}-{z3}"

    def gerar_relatorio(self):
        total = max(self.posse_adv+self.posse_nosso, 1)
        form  = Counter(self.hist_form_adv).most_common(1)
        form  = form[0][0] if form else "?"
        zona_max = np.unravel_index(self.pressao_adv.argmax(), self.pressao_adv.shape)
        zona_nome = ZONAS.get((zona_max[1],zona_max[0]), "Centro")
        pt = self.pressao_adv.copy(); pt[pt==0] = 9999
        zona_min = np.unravel_index(pt.argmin(), pt.shape)
        zona_fraca = ZONAS.get((zona_min[1],zona_min[0]), "Defesa")
        compac = float(np.mean(self.compacidade_frames)) if self.compacidade_frames else 0
        estilo = "Defensivo (bloco baixo)" if compac < 0.4 else \
                 "Equilibrado"             if compac < 0.6 else \
                 "Ofensivo (linha alta)"
        posse_pct = round(self.posse_adv/total*100)

        fracos = []
        form_fracos = {
            "4-3-3":   "Espaço nas costas dos laterais quando atacam",
            "4-4-2":   "Meio-campo exposto em transições rápidas",
            "4-2-3-1": "Flancos abertos quando meia avançado sobe",
            "3-5-2":   "Pontas vulneráveis a bolas em profundidade",
            "3-4-3":   "Defesa de 3 explorada com 2 atacantes",
            "5-3-2":   "Bolas paradas e chutes de fora da área",
            "5-4-1":   "Time reativo — vulnerável quando pressão alta falha",
            "4-5-1":   "Ataque isolado, fácil neutralizar o centroavante",
        }
        if form in form_fracos:
            fracos.append(f"Formação {form}: {form_fracos[form]}")
        fracos.append(f"Zona menos coberta: {zona_fraca}")
        if compac < 0.35:
            fracos.append("Bloco compacto — use velocidade nas pontas")
        elif compac > 0.65:
            fracos.append("Linha alta — vulnerável a bolas em profundidade")
        if posse_pct > 60:
            fracos.append("Muita posse — pressão alta pode forçar erros")
        elif posse_pct < 40:
            fracos.append("Time reativo — surpreenda com posse organizada")

        sugestoes = []
        contra = {
            "4-3-3":   "Use 4-5-1 para fechar o meio e explorar contra-ataques",
            "4-4-2":   "Use 4-3-3 para superioridade no meio-campo",
            "4-2-3-1": "Use 4-4-2 para marcar o meia avançado",
            "3-5-2":   "Use 4-3-3 com pontas rápidos pelos flancos",
            "3-4-3":   "Use 4-4-2 para neutralizar as pontas",
            "5-3-2":   "Use 3-4-3 para pressionar alto",
            "5-4-1":   "Use 4-3-3 para amplitude e forçar erros",
            "4-5-1":   "Use 4-3-3 com superioridade no ataque",
        }
        if form in contra:
            sugestoes.append(f"Formação recomendada: {contra[form]}")
        sugestoes.append(f"Direcione jogadas para: {zona_fraca}")
        if compac > 0.55:
            sugestoes.append("Bolas longas nas costas da defesa")
            sugestoes.append("Pressione alto para forçar erros do goleiro")
        else:
            sugestoes.append("Paciência na construção — evite passes longos")
            sugestoes.append("Use laterais para abrir espaços e cruzamentos")
        sugestoes.append("Treine bolas paradas — podem ser decisivas")

        return {
            "data_analise":      datetime.now().strftime("%d/%m/%Y %H:%M"),
            "frames_analisados": len(self.hist_form_adv),
            "adversario": {
                "formacao_principal": form,
                "posse_bola_pct":     posse_pct,
                "zona_pressao":       zona_nome,
                "zona_fraca":         zona_fraca,
                "estilo_jogo":        estilo,
                "compacidade":        round(compac, 2),
                "transicoes_sofridas": self.transicoes // 2,
            },
            "pontos_fracos":     fracos,
            "sugestoes_taticas": sugestoes,
            "pressao_por_zona":  {
                ZONAS[(j,i)]: round(float(self.pressao_adv[i,j]))
                for i in range(3) for j in range(3)
            },
            "heatmap": {
                "adversario":  self.heatmap_adv,
                "nosso_time":  self.heatmap_nosso,
                "bola":        self.heatmap_bola,
            },
            "timeline": {
                "formacoes":     self.timeline_form_adv,
                "fps":           self.fps_video,
                "total_frames":  self.total_frames,
            }
        }


# ── PROCESSADOR PRINCIPAL ──────────────────────────────────────────────────────
def processar(video_path, adversario, cor_adv=None):
    print("\n" + "="*55)
    print(f"  PROCESSANDO: {Path(video_path).name}")
    print(f"  Adversário:  {adversario}")
    print("="*55)
    print(f"\n[Config] IMGSZ={IMGSZ} | SKIP={SKIP_FRAMES} | CONF={CONF}")
    print("[Info] Processamento em background — máxima qualidade\n")

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print(f"[ERRO] Não foi possível abrir: {video_path}")
        return

    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps_video    = cap.get(cv2.CAP_PROP_FPS) or 30
    duracao_min  = total_frames / fps_video / 60
    h_frame      = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    w_frame      = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))

    print(f"[Vídeo] {total_frames} frames | {fps_video:.1f} FPS | {duracao_min:.1f} min")
    print(f"[Vídeo] Resolução: {w_frame}x{h_frame}")

    model   = YOLO(MODEL_PATH)
    clf     = ClassificadorTimes(cor_adv_ref=cor_adv)
    analise = AnaliseTatica()
    analise.fps_video    = fps_video
    analise.total_frames = total_frames

    frame_count       = 0
    t_inicio          = time.time()
    t_ultimo          = t_inicio
    # Controle de capturas de formação
    form_confirmada   = None   # formação confirmada com confiança
    form_contagem     = {}     # quantas vezes cada formação apareceu
    capturas_salvas   = set()  # formações já fotografadas
    CONF_FORM         = 15     # mínimo de frames com mesma formação para fotografar
    pasta_capturas    = Path(f"capturas_{Path(video_path).stem}")
    pasta_capturas.mkdir(exist_ok=True)

    while True:
        ret, frame = cap.read()
        if not ret: break

        frame_count += 1
        h, w = frame.shape[:2]

        # Progress a cada 5 segundos
        agora = time.time()
        if agora - t_ultimo >= 5:
            pct      = frame_count / max(total_frames, 1) * 100
            elapsed  = agora - t_inicio
            restante = (elapsed / max(frame_count,1)) * (total_frames - frame_count)
            print(f"  [{pct:5.1f}%] Frame {frame_count}/{total_frames} | "
                  f"Decorrido: {elapsed/60:.1f}min | "
                  f"Restante: {restante/60:.1f}min")
            t_ultimo = agora

        # Pula frames
        if SKIP_FRAMES > 1 and frame_count % SKIP_FRAMES != 0:
            continue

        # Detecção
        try:
            results = model.track(
                frame, persist=True, conf=CONF,
                iou=0.35, verbose=False, imgsz=IMGSZ)
        except:
            continue

        jog_adv, jog_nosso = [], []
        pos_bola = None

        if results and results[0].boxes is not None and len(results[0].boxes) > 0:
            boxes   = results[0].boxes.xyxy.cpu().numpy()
            classes = results[0].boxes.cls.cpu().numpy().astype(int)
            confs   = results[0].boxes.conf.cpu().numpy()
            ids_t   = results[0].boxes.id
            ids     = ids_t.cpu().numpy().astype(int) if ids_t is not None else np.arange(len(boxes))

            for box, tid, cls, conf in zip(boxes, ids, classes, confs):
                x1,y1,x2,y2 = map(int, box)
                x1,y1 = max(x1,0), max(y1,0)
                x2,y2 = min(x2,w-1), min(y2,h-1)
                cx,cy  = (x1+x2)//2, (y1+y2)//2
                nome   = model.names[cls].lower()

                if nome == CLASSE_BOLA:
                    area = (x2-x1)*(y2-y1)
                    if conf >= CONF_BOLA and area <= BOLA_MAX_AREA*h*w:
                        if pos_bola is None or conf > pos_bola[2]:
                            pos_bola = (cx, cy, float(conf))

                elif nome == CLASSE_ARBITRO:
                    pass  # ignora árbitro completamente

                elif nome in CLASSES_JOGADOR:
                    # Filtro de área do campo — ignora bordas da tela
                    # (torcida, bancos de reservas, pessoas fora do campo)
                    margem_x = w * 0.04   # 4% das bordas laterais
                    margem_y = h * 0.08   # 8% das bordas superior/inferior
                    if cx < margem_x or cx > w - margem_x:
                        continue
                    if cy < margem_y or cy > h - margem_y:
                        continue

                    # Filtro de tamanho — jogador tem tamanho mínimo e máximo
                    altura_jogador = y2 - y1
                    largura_jogador = x2 - x1
                    if altura_jogador < h * 0.03:  # muito pequeno — não é jogador
                        continue
                    if altura_jogador > h * 0.50:  # muito grande — não é jogador
                        continue

                    clf.adicionar(frame, x1, y1, x2, y2)
                    time_clf = clf.classificar(frame, x1, y1, x2, y2)
                    if time_clf == 'A': jog_adv.append((cx, cy))
                    else:               jog_nosso.append((cx, cy))

        if pos_bola: pos_bola = (pos_bola[0], pos_bola[1])

        # Atualiza análise
        analise.atualizar(h, w, jog_adv, jog_nosso, pos_bola)

        # Formação a cada 10 frames
        if frame_count % 10 == 0:
            if jog_adv:
                fa = analise.detectar_formacao([y/h for _,y in jog_adv])
                analise.hist_form_adv.append(fa)
                # Timeline: guarda formação por frame para visualização temporal
                if fa != "?":
                    analise.timeline_form_adv.append({"frame": frame_count, "formacao": fa})

                # Conta quantas vezes essa formação apareceu
                if fa != "?":
                    form_contagem[fa] = form_contagem.get(fa, 0) + 1

                    # Se a formação apareceu vezes suficientes e ainda não foi fotografada
                    if form_contagem[fa] >= CONF_FORM and fa not in capturas_salvas:
                        # Cria frame de confirmação com todos os jogadores marcados
                        frame_conf = frame.copy()

                        # Fundo escuro no topo para o texto
                        cv2.rectangle(frame_conf, (0,0), (w, 110), (0,0,0), -1)

                        # Título grande com a formação
                        cv2.putText(frame_conf,
                            f"FORMACAO CONFIRMADA: {fa}",
                            (20, 55), cv2.FONT_HERSHEY_SIMPLEX,
                            1.6, (0, 255, 100), 3)

                        # Subtítulo
                        minuto = int(frame_count / fps_video / 60)
                        segundo = int(frame_count / fps_video % 60)
                        cv2.putText(frame_conf,
                            f"Adversario: {adversario}  |  Minuto: {minuto:02d}:{segundo:02d}  |  Jogadores detectados: {len(jog_adv)}",
                            (20, 90), cv2.FONT_HERSHEY_SIMPLEX,
                            0.7, (200, 200, 200), 1)

                        # Desenha todos os jogadores do time adversário em vermelho
                        if results and results[0].boxes is not None:
                            boxes_c   = results[0].boxes.xyxy.cpu().numpy()
                            classes_c = results[0].boxes.cls.cpu().numpy().astype(int)
                            confs_c   = results[0].boxes.conf.cpu().numpy()
                            ids_c     = results[0].boxes.id
                            ids_arr   = ids_c.cpu().numpy().astype(int) if ids_c is not None else np.arange(len(boxes_c))

                            for box_c, tid_c, cls_c, conf_c in zip(boxes_c, ids_arr, classes_c, confs_c):
                                nome_c = model.names[cls_c].lower()
                                if nome_c not in CLASSES_JOGADOR:
                                    continue
                                x1c,y1c,x2c,y2c = map(int, box_c)
                                x1c,y1c = max(x1c,0), max(y1c,0)
                                x2c,y2c = min(x2c,w-1), min(y2c,h-1)
                                tc = clf.classificar(frame, x1c, y1c, x2c, y2c)
                                cor_c = (50,50,220) if tc == 'A' else (220,100,40)
                                cv2.rectangle(frame_conf, (x1c,y1c),(x2c,y2c), cor_c, 3)
                                lbl_c = f"{'G' if nome_c=='goalkeeper' else 'J'}{tid_c} {conf_c:.0%}"
                                (tw,th),_ = cv2.getTextSize(lbl_c, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
                                cv2.rectangle(frame_conf,(x1c,y1c-th-8),(x1c+tw+6,y1c),cor_c,-1)
                                cv2.putText(frame_conf, lbl_c, (x1c+3,y1c-5),
                                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255,255,255), 1)

                        # ── Contorno da formação — linhas conectando jogadores ──
                        if len(jog_adv) >= 4:
                            # Ordena jogadores por posição Y (defesa → ataque)
                            jogs_ord = sorted(jog_adv, key=lambda p: p[1], reverse=True)

                            # Divide em linhas baseado na formação
                            linhas_form = [int(x) for x in fa.split("-") if x.isdigit()]
                            linhas_jogs = []
                            idx = 0
                            # Goleiro separado (jogador mais recuado)
                            goleiro = jogs_ord[0] if jogs_ord else None
                            restantes = jogs_ord[1:]
                            for n in linhas_form:
                                linha = restantes[idx:idx+n]
                                if linha:
                                    linhas_jogs.append(sorted(linha, key=lambda p: p[0]))
                                idx += n

                            # Desenha overlay semitransparente para as linhas
                            overlay = frame_conf.copy()

                            # Conecta jogadores dentro de cada linha (horizontal)
                            for linha in linhas_jogs:
                                for i in range(len(linha)-1):
                                    p1 = linha[i]
                                    p2 = linha[i+1]
                                    cv2.line(overlay, p1, p2, (0,255,100), 3)

                            # Conecta linhas entre si (vertical — jogador central de cada linha)
                            centros_linhas = []
                            if goleiro:
                                centros_linhas.append(goleiro)
                            for linha in linhas_jogs:
                                if linha:
                                    meio = linha[len(linha)//2]
                                    centros_linhas.append(meio)
                            for i in range(len(centros_linhas)-1):
                                cv2.line(overlay, centros_linhas[i], centros_linhas[i+1],
                                         (0,200,80), 2)

                            # Círculo destacado em cada jogador
                            for jx, jy in jog_adv:
                                cv2.circle(overlay, (jx,jy), 18, (0,255,100), 2)
                                cv2.circle(overlay, (jx,jy), 6,  (0,255,100), -1)

                            # Aplica overlay com transparência
                            cv2.addWeighted(overlay, 0.75, frame_conf, 0.25, 0, frame_conf)

                        # Salva a captura
                        nome_captura = pasta_capturas / f"formacao_{fa.replace('-','_')}_min{minuto:02d}{segundo:02d}.jpg"
                        cv2.imwrite(str(nome_captura), frame_conf)
                        capturas_salvas.add(fa)
                        print(f"  [📸] Captura salva: {nome_captura}")

            if jog_nosso:
                fn = analise.detectar_formacao([y/h for _,y in jog_nosso])
                analise.hist_form_nosso.append(fn)

    cap.release()

    tempo_total = time.time() - t_inicio
    print(f"\n[✓] Processamento concluído em {tempo_total/60:.1f} minutos!")
    print(f"[✓] {frame_count} frames analisados")

    # Gera relatório
    relatorio = analise.gerar_relatorio()

    # Salva JSON
    nome_json = f"scout_{Path(video_path).stem}.json"
    with open(nome_json, "w", encoding="utf-8") as f:
        json.dump(relatorio, f, indent=4, ensure_ascii=False)
    print(f"[✓] Relatório salvo: {nome_json}")

    # Salva no banco de dados
    init_db()
    salvar_no_banco(relatorio, adversario, video_path)

    # Exibe resumo
    adv = relatorio["adversario"]
    print(f"\n{'='*55}")
    print(f"  RESULTADO FINAL — {adversario}")
    print(f"{'='*55}")
    print(f"  Formação:     {adv['formacao_principal']}")
    print(f"  Posse:        {adv['posse_bola_pct']}%")
    print(f"  Zona Pressão: {adv['zona_pressao']}")
    print(f"  Zona Fraca:   {adv['zona_fraca']}")
    print(f"  Estilo:       {adv['estilo_jogo']}")
    print(f"\n  Pontos Fracos:")
    for f in relatorio["pontos_fracos"]:
        print(f"    ⚠ {f}")
    print(f"\n  Sugestões:")
    for s in relatorio["sugestoes_taticas"]:
        print(f"    ✅ {s}")
    print(f"\n  Acesse o painel web para ver os detalhes:")
    print(f"  python painel_web.py → http://localhost:5000")
    print(f"{'='*55}\n")

    return relatorio


# ── MAIN ───────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--video",      required=True, help="Caminho do vídeo")
    parser.add_argument("--adversario", default="Adversário",
                        help="Nome do time adversário (ex: 'Real Madrid')")
    parser.add_argument("--cor-adv",    default=None,
                        help="Cor da camisa do adversário em hex (ex: '#FF0000' para vermelho)")
    args = parser.parse_args()

    if not Path(args.video).exists():
        print(f"[ERRO] Vídeo não encontrado: {args.video}")
        exit(1)

    # Converte hex em BGR
    cor_bgr = None
    if args.cor_adv:
        try:
            hex_str = args.cor_adv.lstrip("#")
            r = int(hex_str[0:2], 16)
            g = int(hex_str[2:4], 16)
            b = int(hex_str[4:6], 16)
            cor_bgr = [b, g, r]  # OpenCV usa BGR
            print(f"[INFO] Cor do adversário definida: #{hex_str} (BGR: {cor_bgr})")
        except Exception as e:
            print(f"[AVISO] Cor inválida '{args.cor_adv}': {e}. Usando classificação automática.")

    init_db()
    processar(args.video, args.adversario, cor_adv=cor_bgr)