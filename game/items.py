"""
game/items.py - Elementos Interativos do Cenário Animados por Matrizes 3x3.

Todos os elementos deste módulo são desenhados PERMANENTEMENTE com PRIMITIVAS GRÁFICAS (R7)
e animados utilizando matrizes homogêneas 3x3 (R2 e R3):
  - Anéis Cinéticos: rotação contínua R e pulsação de escala S. Suportam dispersão balística ao sofrer dano.
  - Molas: escala elástica não-uniforme S(sx, sy) na compressão e descompressão.
  - Espinhos: triângulos afiados transformados por T e R.
  - Plataformas Móveis: translação T ao longo de trajetória interpolada.
  - Checkpoint e Portal de Vitória: polígonos rotacionados em contra-fase.
"""

from __future__ import annotations
import math
import numpy as np

import config
from core.matrix import matriz_modelo
from core.collision import AABB, Circulo, criar_aabb_por_centro, colisao_circulo_aabb, obter_tiles_vizinhos
from core.renderer import RenderizadorMatricial


class Anel:
    """Anel de Energia Cinética: coletável protetor com rotação e escala contínuas."""

    def __init__(self, x: float, y: float, disperso: bool = False, vx: float = 0.0, vy: float = 0.0):
        self.x = float(x)
        self.y = float(y)
        self.x_anterior = float(x)
        self.y_anterior = float(y)

        self.disperso = disperso
        self.vx = float(vx)
        self.vy = float(vy)
        self.tempo_vida = config.TEMPO_DISPERSAO_ANEIS if disperso else 999999.0
        self.coletado = False

        self.raio_colisao = 10.0
        self.angulo_rotacao = 0.0
        self.tempo_animacao = 0.0

        # Constrói os polígonos regulares do anel (externo e interno)
        angulos = np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False)
        self.vertices_externos = np.column_stack([
            self.raio_colisao * np.cos(angulos),
            self.raio_colisao * np.sin(angulos)
        ])
        raio_interno = self.raio_colisao * 0.55
        self.vertices_internos = np.column_stack([
            raio_interno * np.cos(angulos),
            raio_interno * np.sin(angulos)
        ])

    @property
    def circulo(self) -> Circulo:
        return Circulo(self.x, self.y, self.raio_colisao)

    def atualizar(self, dt: float, mapa) -> None:
        """Atualiza a física (se disperso) e a rotação/pulsação matemática."""
        self.x_anterior = self.x
        self.y_anterior = self.y
        self.tempo_animacao += dt

        # Animação matemática contínua (R2 e R3)
        self.angulo_rotacao += 3.5 * dt

        if self.disperso:
            self.tempo_vida -= dt
            if self.tempo_vida <= 0.0:
                self.coletado = True  # Desaparece após o tempo limite

            # Gravidade balística
            self.vy += config.GRAVIDADE * 0.9 * dt
            self.x += self.vx * dt
            self.y += self.vy * dt

            # Colisão simples com o solo para quicar
            tam = config.TAMANHO_TILE
            col = int(math.floor(self.x / tam))
            lin = int(math.floor((self.y + self.raio_colisao) / tam))
            if 0 <= col < mapa.colunas and 0 <= lin < mapa.linhas:
                if mapa.obter_tile(col, lin) == 1:
                    self.y = lin * tam - self.raio_colisao
                    self.vy = -abs(self.vy) * 0.65  # Coeficiente de restituição (quique)
                    self.vx *= 0.85

    def obter_matriz_modelo(self, alfa: float = 1.0) -> np.ndarray:
        pos_x = self.x_anterior + (self.x - self.x_anterior) * alfa
        pos_y = self.y_anterior + (self.y - self.y_anterior) * alfa

        # Pulsação harmônica de escala: S(1 + 0.12*sin(t))
        fator_pulso = 1.0 + 0.12 * math.sin(self.tempo_animacao * 5.0)

        return matriz_modelo(
            pos_x=pos_x,
            pos_y=pos_y,
            angulo_rad=self.angulo_rotacao,
            escala_x=fator_pulso,
            escala_y=fator_pulso
        )

    def desenhar(self, renderizador: RenderizadorMatricial, m_visao: np.ndarray, alfa: float = 1.0) -> None:
        # Se disperso e quase sumindo, pisca
        if self.disperso and self.tempo_vida < 1.5 and int(self.tempo_vida * 12.0) % 2 == 0:
            return

        m_modelo = self.obter_matriz_modelo(alfa)

        # Desenha polígono dourado externo
        renderizador.desenhar_poligono(
            vertices_locais=self.vertices_externos,
            m_modelo=m_modelo,
            m_visao=m_visao,
            cor_preenchimento=config.COR_ANEL,
            cor_borda=config.COR_ANEL_BORDA,
            largura_borda=2
        )
        # Núcleo vazado escuro para dar aspecto de anel
        renderizador.desenhar_poligono(
            vertices_locais=self.vertices_internos,
            m_modelo=m_modelo,
            m_visao=m_visao,
            cor_preenchimento=config.COR_FUNDO,
            cor_borda=config.COR_ANEL_BORDA,
            largura_borda=1
        )


class Mola:
    """Mola Impulsionadora: animação por deformação elástica (escala não-uniforme)."""

    def __init__(self, x: float, y: float, forca: float = config.FORCA_MOLA_VERTICAL):
        self.x = float(x)
        self.y = float(y)
        self.forca = float(forca)
        self.largura = 30.0
        self.altura_base = 16.0

        # Fatores de escala elástica para compressão/extensão
        self.escala_x = 1.0
        self.escala_y = 1.0
        self.tempo_recuperacao = 0.0

        # Geometria local da placa superior vermelha e haste
        self.vertices_placa = np.array([
            [-14.0, -14.0],
            [ 14.0, -14.0],
            [ 14.0, -8.0],
            [-14.0, -8.0]
        ], dtype=np.float64)

        self.vertices_base = np.array([
            [-15.0, -6.0],
            [ 15.0, -6.0],
            [ 15.0,  0.0],
            [-15.0,  0.0]
        ], dtype=np.float64)

        # Linhas em ziguezague da bobina interna
        self.vertices_bobina = np.array([
            [-10.0, -8.0],
            [ 10.0, -7.0],
            [-10.0, -5.0],
            [ 10.0, -3.0],
            [-10.0, -1.0]
        ], dtype=np.float64)

    @property
    def aabb(self) -> AABB:
        return AABB(
            self.x - self.largura * 0.5,
            self.y - self.altura_base,
            self.x + self.largura * 0.5,
            self.y
        )

    def acionar(self) -> float:
        """Dispara a mola, comprimindo-a visualmente e retornando o impulso vertical."""
        # Deformação plástica instantânea: achata verticalmente e alarga horizontalmente
        self.escala_x = 1.4
        self.escala_y = 0.35
        self.tempo_recuperacao = 0.4
        return self.forca

    def atualizar(self, dt: float) -> None:
        """Oscilação amortecida de volta ao estado de repouso (1.0, 1.0)."""
        if self.tempo_recuperacao > 0.0:
            self.tempo_recuperacao -= dt
            if self.tempo_recuperacao <= 0.2 and self.escala_y < 1.0:
                # Estica além do normal (overshoot)
                self.escala_y = 1.35
                self.escala_x = 0.8

        self.escala_x += (1.0 - self.escala_x) * 12.0 * dt
        self.escala_y += (1.0 - self.escala_y) * 12.0 * dt

    def obter_matriz_modelo(self) -> np.ndarray:
        # O pivô é a base da mola (onde encosta no chão: y=0)
        return matriz_modelo(
            pos_x=self.x,
            pos_y=self.y,
            angulo_rad=0.0,
            escala_x=self.escala_x,
            escala_y=self.escala_y,
            pivo_x=0.0,
            pivo_y=0.0
        )

    def desenhar(self, renderizador: RenderizadorMatricial, m_visao: np.ndarray) -> None:
        m_modelo = self.obter_matriz_modelo()

        # Placa superior impulsionadora
        renderizador.desenhar_poligono(
            vertices_locais=self.vertices_placa,
            m_modelo=m_modelo,
            m_visao=m_visao,
            cor_preenchimento=config.COR_MOLA,
            cor_borda=(255, 255, 255),
            largura_borda=1
        )
        # Ziguezague da mola
        renderizador.desenhar_polilinha(
            vertices_locais=self.vertices_bobina,
            m_modelo=m_modelo,
            m_visao=m_visao,
            cor=(210, 210, 220),
            largura=2
        )
        # Base metálica fixa
        renderizador.desenhar_poligono(
            vertices_locais=self.vertices_base,
            m_modelo=m_modelo,
            m_visao=m_visao,
            cor_preenchimento=config.COR_MOLA_BASE,
            cor_borda=(120, 120, 130),
            largura_borda=1
        )


class Espinho:
    """Espinho pontiagudo com orientação dada por T · R."""

    def __init__(self, x: float, y: float, angulo_graus: float = 0.0):
        self.x = float(x)
        self.y = float(y)
        self.angulo_rad = math.radians(angulo_graus)
        self.raio = 12.0

        # Três triângulos afiados
        self.triangulos = [
            np.array([[-12.0, 0.0], [ -6.0, -18.0], [  0.0, 0.0]]),
            np.array([[ -6.0, 0.0], [  0.0, -22.0], [  6.0, 0.0]]),
            np.array([[  0.0, 0.0], [  6.0, -18.0], [ 12.0, 0.0]])
        ]

    @property
    def aabb(self) -> AABB:
        return AABB(self.x - 14.0, self.y - 20.0, self.x + 14.0, self.y)

    def obter_matriz_modelo(self) -> np.ndarray:
        return matriz_modelo(self.x, self.y, angulo_rad=self.angulo_rad)

    def desenhar(self, renderizador: RenderizadorMatricial, m_visao: np.ndarray) -> None:
        m_modelo = self.obter_matriz_modelo()
        for tri in self.triangulos:
            renderizador.desenhar_poligono(
                vertices_locais=tri,
                m_modelo=m_modelo,
                m_visao=m_visao,
                cor_preenchimento=config.COR_ESPINHO,
                cor_borda=(255, 200, 200),
                largura_borda=1
            )


class PlataformaMovel:
    """Plataforma com translação contínua T via matriz de modelo."""

    def __init__(self, x1: float, y1: float, x2: float, y2: float, velocidade: float = 60.0):
        self.x1 = float(x1)
        self.y1 = float(y1)
        self.x2 = float(x2)
        self.y2 = float(y2)
        self.velocidade = float(velocidade)

        self.x = float(x1)
        self.y = float(y1)
        self.x_anterior = float(x1)
        self.y_anterior = float(y1)

        self.largura = 64.0
        self.altura = 16.0
        self.t = 0.0

        # Distância total
        self.distancia = math.hypot(x2 - x1, y2 - y1)
        self.periodo = (2.0 * self.distancia) / max(1.0, velocidade)

        # Geometria local
        meia_w = self.largura * 0.5
        meia_h = self.altura * 0.5
        self.vertices = np.array([
            [-meia_w, -meia_h],
            [ meia_w, -meia_h],
            [ meia_w,  meia_h],
            [-meia_w,  meia_h]
        ], dtype=np.float64)

    @property
    def aabb(self) -> AABB:
        return criar_aabb_por_centro(self.x, self.y, self.largura, self.altura)

    def atualizar(self, dt: float) -> None:
        self.x_anterior = self.x
        self.y_anterior = self.y
        self.t += dt

        # Movimento senoidal suave de vai-e-vem
        fator = (math.sin((2.0 * math.pi / max(0.1, self.periodo)) * self.t) + 1.0) * 0.5
        self.x = self.x1 + (self.x2 - self.x1) * fator
        self.y = self.y1 + (self.y2 - self.y1) * fator

    def obter_matriz_modelo(self, alfa: float = 1.0) -> np.ndarray:
        pos_x = self.x_anterior + (self.x - self.x_anterior) * alfa
        pos_y = self.y_anterior + (self.y - self.y_anterior) * alfa
        return matriz_modelo(pos_x, pos_y)

    def desenhar(self, renderizador: RenderizadorMatricial, m_visao: np.ndarray, alfa: float = 1.0) -> None:
        m_modelo = self.obter_matriz_modelo(alfa)
        renderizador.desenhar_poligono(
            vertices_locais=self.vertices,
            m_modelo=m_modelo,
            m_visao=m_visao,
            cor_preenchimento=config.COR_PLATAFORMA,
            cor_borda=(200, 150, 100),
            largura_borda=2
        )


class Checkpoint:
    """Poste de salvamento com orbe giratório."""

    def __init__(self, x: float, y: float):
        self.x = float(x)
        self.y = float(y)
        self.ativado = False
        self.angulo_orbe = 0.0

        # Vértices da haste vertical
        self.vertices_haste = np.array([
            [-3.0, -32.0],
            [ 3.0, -32.0],
            [ 3.0,   0.0],
            [-3.0,   0.0]
        ], dtype=np.float64)

        # Orbe superior
        angulos = np.linspace(0.0, 2.0 * math.pi, 6, endpoint=False)
        self.vertices_orbe = np.column_stack([7.0 * np.cos(angulos), 7.0 * np.sin(angulos)])

    @property
    def aabb(self) -> AABB:
        return AABB(self.x - 10.0, self.y - 36.0, self.x + 10.0, self.y)

    def ativar(self) -> None:
        self.ativado = True

    def atualizar(self, dt: float) -> None:
        if self.ativado:
            self.angulo_orbe += 8.0 * dt
        else:
            self.angulo_orbe += 1.5 * dt

    def desenhar(self, renderizador: RenderizadorMatricial, m_visao: np.ndarray) -> None:
        m_haste = matriz_modelo(self.x, self.y)
        renderizador.desenhar_poligono(self.vertices_haste, m_haste, m_visao, (160, 160, 170), (100, 100, 110), 1)

        m_orbe = matriz_modelo(self.x, self.y - 32.0, angulo_rad=self.angulo_orbe)
        cor = config.COR_CHECKPOINT if self.ativado else (150, 150, 160)
        renderizador.desenhar_poligono(self.vertices_orbe, m_orbe, m_visao, cor, (255, 255, 255), 1)


class PortalVitoria:
    """Portal final com anéis concêntricos em rotação oposta para concluir a fase."""

    def __init__(self, x: float, y: float):
        self.x = float(x)
        self.y = float(y)
        self.angulo1 = 0.0
        self.angulo2 = 0.0
        self.tempo = 0.0

        # Dois losangos concêntricos
        self.losango1 = np.array([[-22.0, 0.0], [0.0, -36.0], [22.0, 0.0], [0.0, 36.0]])
        self.losango2 = np.array([[-14.0, 0.0], [0.0, -24.0], [14.0, 0.0], [0.0, 24.0]])

    @property
    def aabb(self) -> AABB:
        return AABB(self.x - 24.0, self.y - 40.0, self.x + 24.0, self.y + 40.0)

    def atualizar(self, dt: float) -> None:
        self.tempo += dt
        self.angulo1 += 2.0 * dt
        self.angulo2 -= 3.0 * dt

    def desenhar(self, renderizador: RenderizadorMatricial, m_visao: np.ndarray) -> None:
        escala_pulso = 1.0 + 0.1 * math.sin(self.tempo * 4.0)

        m1 = matriz_modelo(self.x, self.y, self.angulo1, escala_pulso, escala_pulso)
        renderizador.desenhar_poligono(self.losango1, m1, m_visao, (40, 120, 240), config.COR_PORTAL, 2)

        m2 = matriz_modelo(self.x, self.y, self.angulo2, escala_pulso * 0.9, escala_pulso * 0.9)
        renderizador.desenhar_poligono(self.losango2, m2, m_visao, (100, 220, 255), (255, 255, 255), 2)

