"""
game/particles.py - Sistema de Partículas Vetoriais Animadas por Matrizes 3x3.

Gera efeitos dinâmicos de poeira, faíscas de anéis e detritos de explosão.
Cada partícula é modelada geometricamente e animada através de:
    - Translação balística T(x(t), y(t))
    - Rotação contínua R(theta(t))
    - Escala decrescente S(s(t), s(t))
Cumpre os requisitos R2, R3 e R7.
"""

from __future__ import annotations
import math
import random
import numpy as np

from core.matrix import matriz_modelo
from core.renderer import RenderizadorMatricial


class Particula:
    """Partícula individual com vida útil, movimento balístico e transformações matriciais."""

    def __init__(
        self,
        x: float,
        y: float,
        vx: float,
        vy: float,
        tempo_vida: float,
        cor: tuple[int, int, int],
        tamanho: float = 4.0,
        gravidade: float = 200.0,
        velocidade_angular: float = 5.0
    ):
        self.x = float(x)
        self.y = float(y)
        self.vx = float(vx)
        self.vy = float(vy)
        self.vida_max = float(tempo_vida)
        self.vida = float(tempo_vida)
        self.cor = cor
        self.tamanho = float(tamanho)
        self.gravidade = float(gravidade)
        self.angulo = random.uniform(0.0, 2.0 * math.pi)
        self.velocidade_angular = float(velocidade_angular)

        # Forma geométrica local: losango regular
        self.vertices = np.array([
            [-self.tamanho,  0.0],
            [ 0.0, -self.tamanho],
            [ self.tamanho,  0.0],
            [ 0.0,  self.tamanho]
        ], dtype=np.float64)

    @property
    def viva(self) -> bool:
        return self.vida > 0.0

    def atualizar(self, dt: float) -> None:
        self.vida -= dt
        self.vy += self.gravidade * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.angulo += self.velocidade_angular * dt

    def obter_matriz_modelo(self) -> np.ndarray:
        # Escala diminui progressivamente até 0
        frac_vida = max(0.0, self.vida / self.vida_max)
        escala = frac_vida
        return matriz_modelo(self.x, self.y, angulo_rad=self.angulo, escala_x=escala, escala_y=escala)

    def desenhar(self, renderizador: RenderizadorMatricial, m_visao: np.ndarray) -> None:
        if not self.viva:
            return
        m_modelo = self.obter_matriz_modelo()
        renderizador.desenhar_poligono(self.vertices, m_modelo, m_visao, self.cor, None)


class SistemaParticulas:
    """Gerenciador de emissão e atualização de partículas do jogo."""

    def __init__(self):
        self.particulas: list[Particula] = []

    def emitir_poeira(self, x: float, y: float, vx: float, vy: float, quantidade: int = 4) -> None:
        """Gera nuvem de poeira geométrica em derrapagens e saltos."""
        for _ in range(quantidade):
            vel_x = vx + random.uniform(-30.0, 30.0)
            vel_y = vy + random.uniform(-20.0, 10.0)
            tempo = random.uniform(0.2, 0.45)
            self.particulas.append(
                Particula(x, y, vel_x, vel_y, tempo, cor=(200, 200, 210), tamanho=3.5, gravidade=-30.0)
            )

    def emitir_faiscas_anel(self, x: float, y: float, quantidade: int = 8) -> None:
        """Gera faíscas douradas radiantes na coleta de anéis."""
        for _ in range(quantidade):
            ang = random.uniform(0.0, 2.0 * math.pi)
            vel = random.uniform(60.0, 160.0)
            vel_x = math.cos(ang) * vel
            vel_y = math.sin(ang) * vel
            tempo = random.uniform(0.3, 0.6)
            self.particulas.append(
                Particula(x, y, vel_x, vel_y, tempo, cor=(255, 230, 80), tamanho=4.0, gravidade=150.0)
            )

    def emitir_explosao_inimigo(self, x: float, y: float, quantidade: int = 14) -> None:
        """Gera fragmentos de detritos de destruição de robô."""
        for _ in range(quantidade):
            ang = random.uniform(0.0, 2.0 * math.pi)
            vel = random.uniform(80.0, 240.0)
            vel_x = math.cos(ang) * vel
            vel_y = math.sin(ang) * vel - 60.0
            tempo = random.uniform(0.4, 0.8)
            cores = [(255, 80, 80), (255, 180, 50), (100, 100, 110), (255, 240, 240)]
            self.particulas.append(
                Particula(x, y, vel_x, vel_y, tempo, cor=random.choice(cores), tamanho=5.0, gravidade=400.0)
            )

    def atualizar(self, dt: float) -> None:
        for p in self.particulas:
            p.atualizar(dt)
        self.particulas = [p for p in self.particulas if p.viva]

    def desenhar(self, renderizador: RenderizadorMatricial, m_visao: np.ndarray) -> None:
        for p in self.particulas:
            p.desenhar(renderizador, m_visao)

