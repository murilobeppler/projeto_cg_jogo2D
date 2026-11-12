"""
game/enemies.py - Inimigos Animados por Matrizes 3x3 e Derrotáveis por Momentum.

Implementa dois inimigos originais:
  1. Patrulheiro Terrestre: anda no solo entre limites e inverte o sentido ao atingir as bordas.
  2. Drone Aéreo: flutua em trajetória senoidal harmônica.

Mecânica de Combate:
  - Se o herói atingir o inimigo caindo (pulo) ou rolando no estado ofensivo de orbe:
    o inimigo é destruído, impulsiona o herói para cima e gera partículas.
  - Se atingir o herói em corrida normal desprotegida: causa dano ao herói.
"""

from __future__ import annotations
import math
import numpy as np

import config
from core.matrix import matriz_modelo
from core.collision import AABB, criar_aabb_por_centro
from core.renderer import RenderizadorMatricial


class InimigoTerrestre:
    """Robô patrulheiro terrestre com animação de caminhada via matrizes."""

    def __init__(self, x: float, y: float, limite_esq: float, limite_dir: float, velocidade: float = 50.0):
        self.x = float(x)
        self.y = float(y)
        self.limite_esq = float(limite_esq)
        self.limite_dir = float(limite_dir)
        self.vx = float(velocidade)

        self.vivo = True
        self.largura = 28.0
        self.altura = 24.0
        self.tempo_animacao = 0.0

        # Geometria local do robô
        self.vertices_carcaca = np.array([
            [-12.0, -18.0],
            [ 12.0, -18.0],
            [ 14.0,  -4.0],
            [  8.0,   4.0],
            [ -8.0,   4.0],
            [-14.0,  -4.0]
        ], dtype=np.float64)

        # Olho de visor
        self.vertices_olho = np.array([
            [ 2.0, -14.0],
            [10.0, -14.0],
            [ 8.0, -10.0],
            [ 2.0, -10.0]
        ], dtype=np.float64)

    @property
    def aabb(self) -> AABB:
        return criar_aabb_por_centro(self.x, self.y - self.altura * 0.5, self.largura, self.altura)

    def atualizar(self, dt: float) -> None:
        if not self.vivo:
            return

        self.tempo_animacao += dt
        self.x += self.vx * dt

        if self.x <= self.limite_esq:
            self.x = self.limite_esq
            self.vx = abs(self.vx)
        elif self.x >= self.limite_dir:
            self.x = self.limite_dir
            self.vx = -abs(self.vx)

    def obter_matriz_modelo(self) -> np.ndarray:
        olhando_dir = self.vx > 0
        sx = 1.0 if olhando_dir else -1.0

        # Leve balanço vertical de marcha: T(0, sin(8t)*2)
        offset_marcha_y = math.sin(self.tempo_animacao * 8.0) * 2.0

        return matriz_modelo(
            pos_x=self.x,
            pos_y=self.y - self.altura * 0.5 + offset_marcha_y,
            angulo_rad=0.0,
            escala_x=sx,
            escala_y=1.0
        )

    def desenhar(self, renderizador: RenderizadorMatricial, m_visao: np.ndarray) -> None:
        if not self.vivo:
            return

        m_modelo = self.obter_matriz_modelo()

        renderizador.desenhar_poligono(
            vertices_locais=self.vertices_carcaca,
            m_modelo=m_modelo,
            m_visao=m_visao,
            cor_preenchimento=config.COR_INIMIGO,
            cor_borda=(255, 180, 200),
            largura_borda=2
        )
        # Visor
        renderizador.desenhar_poligono(
            vertices_locais=self.vertices_olho,
            m_modelo=m_modelo,
            m_visao=m_visao,
            cor_preenchimento=(255, 240, 50),
            cor_borda=None
        )


class InimigoVoador:
    """Drone voador com oscilação harmônica e rotação de hélices por matriz."""

    def __init__(self, x: float, y: float, limite_esq: float, limite_dir: float, velocidade: float = 65.0):
        self.x = float(x)
        self.y_base = float(y)
        self.y = float(y)
        self.limite_esq = float(limite_esq)
        self.limite_dir = float(limite_dir)
        self.vx = float(velocidade)

        self.vivo = True
        self.largura = 26.0
        self.altura = 20.0
        self.tempo_animacao = 0.0

        # Corpo em forma de diamante / hexágono
        angulos = np.linspace(0.0, 2.0 * math.pi, 6, endpoint=False)
        self.vertices_corpo = np.column_stack([12.0 * np.cos(angulos), 10.0 * np.sin(angulos)])

        # Asas / Propulsores laterais
        self.vertices_asa = np.array([
            [-16.0, -3.0],
            [ 16.0, -3.0],
            [ 12.0,  0.0],
            [-12.0,  0.0]
        ], dtype=np.float64)

    @property
    def aabb(self) -> AABB:
        return criar_aabb_por_centro(self.x, self.y, self.largura, self.altura)

    def atualizar(self, dt: float) -> None:
        if not self.vivo:
            return

        self.tempo_animacao += dt
        self.x += self.vx * dt

        # Oscilação senoidal em Y: y(t) = y0 + 18 * sin(3t)
        self.y = self.y_base + 18.0 * math.sin(self.tempo_animacao * 3.5)

        if self.x <= self.limite_esq:
            self.x = self.limite_esq
            self.vx = abs(self.vx)
        elif self.x >= self.limite_dir:
            self.x = self.limite_dir
            self.vx = -abs(self.vx)

    def obter_matriz_modelo(self) -> np.ndarray:
        # Pulsação harmônica de propulsão
        escala_pulso = 1.0 + 0.08 * math.sin(self.tempo_animacao * 10.0)
        return matriz_modelo(
            pos_x=self.x,
            pos_y=self.y,
            angulo_rad=math.sin(self.tempo_animacao * 2.0) * 0.1,  # Inclinação suave
            escala_x=escala_pulso,
            escala_y=escala_pulso
        )

    def desenhar(self, renderizador: RenderizadorMatricial, m_visao: np.ndarray) -> None:
        if not self.vivo:
            return

        m_modelo = self.obter_matriz_modelo()

        # Asas de sustentação
        renderizador.desenhar_poligono(
            vertices_locais=self.vertices_asa,
            m_modelo=m_modelo,
            m_visao=m_visao,
            cor_preenchimento=(120, 80, 200),
            cor_borda=None
        )
        # Núcleo do drone
        renderizador.desenhar_poligono(
            vertices_locais=self.vertices_corpo,
            m_modelo=m_modelo,
            m_visao=m_visao,
            cor_preenchimento=config.COR_INIMIGO_VOADOR,
            cor_borda=(230, 200, 255),
            largura_borda=2
        )

