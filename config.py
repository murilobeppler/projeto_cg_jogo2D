"""
config.py - Constantes globais e de física do jogo AERO: Kinetic Vector.
Todas as constantes de física são fundamentadas no Sonic Physics Guide (Sonic Retro)
e calibradas para um Game Loop de passo fixo a 60 Hz.
"""

# Configurações de Janela e Vídeo
LARGURA_TELA = 960
ALTURA_TELA = 540
TITULO_JOGO = "AERO: Kinetic Vector"
FPS_ALVO = 60
PASSO_FIXO = 1.0 / 60.0  # ~0.016667 s (60 Hz)
MAX_SUBPASSOS_FRAME = 5   # Evita 'espiral da morte' se houver lag severo

# Dimensões da Grade de Tiles do Cenário
TAMANHO_TILE = 32

# Cores em RGB
COR_FUNDO = (24, 28, 40)
COR_CHAO = (45, 120, 60)
COR_RAMPA = (60, 160, 80)
COR_PLATAFORMA = (140, 90, 50)
COR_HEROI = (0, 210, 255)
COR_HEROI_ROLAMENTO = (255, 220, 50)
COR_ANEL = (255, 215, 0)
COR_ANEL_BORDA = (220, 140, 0)
COR_MOLA = (255, 70, 70)
COR_MOLA_BASE = (180, 180, 190)
COR_ESPINHO = (220, 40, 40)
COR_INIMIGO = (240, 80, 120)
COR_INIMIGO_VOADOR = (180, 90, 240)
COR_CHECKPOINT = (80, 220, 120)
COR_PORTAL = (120, 240, 255)
COR_TEXTO = (245, 245, 250)
COR_DEBUG_HITBOX = (255, 0, 80)
COR_DEBUG_EIXOS = (0, 255, 120)

# Constantes de Física do Protagonista (unidades por segundo)
# Convertidas a partir dos valores do Sonic Physics Guide para 60 ticks/s:
# Velocidade em px/s = px/frame * 60
# Aceleração em px/s² = px/frame² * 3600

ACELERACAO_CHAO = 168.75          # 0.046875 px/f² * 3600
DESACELERACAO_CHAO = 1800.0       # 0.5 px/f² * 3600
ATRITO_CHAO = 168.75              # 0.046875 px/f² * 3600
VELOCIDADE_MAXIMA_BASE = 360.0    # 6.0 px/frame * 60 (limite de aceleração em piso reto)
VELOCIDADE_ABSOLUTA_MAX = 960.0   # Limite terminal físico (16.0 px/frame * 60)

# Física Aérea
FORCA_PULO = -390.0               # -6.5 px/frame * 60
CORTE_PULO = -240.0               # -4.0 px/frame * 60 (pulo de altura variável ao soltar)
GRAVIDADE = 787.5                 # 0.21875 px/f² * 3600
VELOCIDADE_QUEDA_TERMINAL = 960.0 # 16.0 px/frame * 60
ACELERACAO_AEREA = 337.5          # 0.09375 px/f² * 3600 (dobro da aceleração do solo)

# Mecânica de Rolamento (Rolling)
VELOCIDADE_MIN_ROLAMENTO = 61.875 # 1.03125 px/frame * 60
ATRITO_ROLAMENTO = 84.375         # 0.0234375 px/f² * 3600 (metade do atrito comum)
DESACELERACAO_ROLAMENTO = 450.0   # 0.125 px/f² * 3600

# Física de Rampas e Declives (Slope Physics)
FATOR_RAMPA_CORRIDA = 450.0             # 0.125 px/f² * 3600
FATOR_RAMPA_ROLAMENTO_DESCIDA = 1125.0  # 0.3125 px/f² * 3600 (super aceleração ladeira abaixo)
FATOR_RAMPA_ROLAMENTO_SUBIDA = 281.25   # 0.078125 px/f² * 3600 (perda de velocidade na subida)
VELOCIDADE_DESCOLAMENTO_RAMPA = 150.0   # 2.5 px/frame * 60 (escorrega se velocidade baixa)

# Mecânica de Molas e Elementos
FORCA_MOLA_VERTICAL = -720.0      # Impulso de alta velocidade para cima
FORCA_MOLA_HORIZONTAL = 600.0     # Impulso horizontal
FORCA_RECUO_DANO = 300.0          # Knockback horizontal ao ser ferido
PULO_RECUO_DANO = -270.0          # Knockback vertical ao ser ferido
TEMPO_INVULNERABILIDADE = 2.0     # Segundos piscando após tomar dano
TEMPO_DISPERSAO_ANEIS = 4.0       # Tempo que anéis caídos permanecem no cenário

# Dimensões de Bounding Box do Protagonista
LARGURA_HEROI = 24.0
ALTURA_HEROI_PE = 38.0
ALTURA_HEROI_ROLANDO = 26.0
RAIO_HEROI_ROLANDO = 13.0

# Câmera com Antecipação (Lead Ahead)
ANTECIPACAO_CAMERA_X = 0.35       # Fator de antecipação visual baseado na velocidade horizontal
AMORTECIMENTO_CAMERA = 8.0        # Fator de suavização (lerp exponencial)

# Parallax de Fundo
FATORES_PARALLAX = [0.1, 0.25, 0.5] # Velocidades relativas das 3 camadas de fundo

