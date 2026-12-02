"""
game_v2/enemies_v2.py - Inimigos Animados e Mini-Chefe Eggmobile da Versão 2.

Integra TODOS os sprites de inimigos da pasta assets/:
  1. InimigoEggmanPatrulha: patrulheiro terrestre animado com Sprite1 de EGGMAN SPRITES!!!.zip.
  2. InimigoBadnikVoador: drone voador Buzz Bomber (badnik1-0.png) em trajetória senoidal.
  3. InimigoEggmobileEscorte: nave cinza com jato de fogo (Sprite2 de EGGMAN SPRITES!!!.zip).
  4. ChefeEggmobile: mini-chefe final na nave vermelha clássica (Sprite4 de EGGMAN SPRITES!!!.zip),
     com 3 pontos de vida, barra de vida vetorial e animação de dano.

Todas as movimentações, inclinações, reflexões e pulsações passam por core/matrix.py (M = T · R · S).
"""

from __future__ import annotations
import math
import numpy as np

from core.matrix import matriz_modelo
from core.collision import AABB, criar_aabb_por_centro
from core.renderer import RenderizadorMatricial
from game_v2.assets_loader import BancoAssetsV2, desenhar_sprite_matricial


class InimigoEggmanPatrulha:
    """Inimigo terrestre patrulheiro animado (Eggman correndo)."""

    def __init__(self, x: float, y: float, limite_esq: float, limite_dir: float, velocidade: float = 55.0):
        self.x = float(x)
        self.y = float(y)
        self.x_anterior = float(x)
        self.y_anterior = float(y)
        self.limite_esq = float(limite_esq)
        self.limite_dir = float(limite_dir)
        self.vx = float(velocidade)

        self.vivo = True
        self.largura = 32.0
        self.altura = 42.0
        self.tempo_animacao = 0.0

    @property
    def aabb(self) -> AABB:
        return criar_aabb_por_centro(self.x, self.y - self.altura * 0.5, self.largura, self.altura)

    def atualizar(self, dt: float) -> None:
        if not self.vivo:
            return
        self.x_anterior = self.x
        self.y_anterior = self.y
        self.tempo_animacao += dt
        self.x += self.vx * dt

        if self.x <= self.limite_esq:
            self.x = self.limite_esq
            self.vx = abs(self.vx)
        elif self.x >= self.limite_dir:
            self.x = self.limite_dir
            self.vx = -abs(self.vx)

    def obter_matriz_modelo(self, alfa: float = 1.0) -> np.ndarray:
        px = self.x_anterior + (self.x - self.x_anterior) * alfa
        py = self.y_anterior + (self.y - self.y_anterior) * alfa
        sx = 1.0 if self.vx >= 0 else -1.0
        offset_passo = abs(math.sin(self.tempo_animacao * 10.0)) * -3.0
        return matriz_modelo(px, py - self.altura * 0.5 + offset_passo, angulo_rad=0.0, escala_x=sx, escala_y=1.0)

    def desenhar(
        self,
        renderizador: RenderizadorMatricial,
        m_visao: np.ndarray,
        assets: BancoAssetsV2,
        alfa: float = 1.0
    ) -> None:
        if not self.vivo:
            return
        m_modelo = self.obter_matriz_modelo(alfa)
        if assets.eggman_run:
            idx = int(self.tempo_animacao * 9.0) % len(assets.eggman_run)
            desenhar_sprite_matricial(renderizador.superficie, assets.eggman_run[idx], m_modelo, m_visao)


class InimigoBadnikVoador:
    """Badnik Buzz Bomber (badnik1-0.png) em voo senoidal com inclinação matricial."""

    def __init__(self, x: float, y: float, limite_esq: float, limite_dir: float, velocidade: float = 70.0):
        self.x = float(x)
        self.y_base = float(y)
        self.y = float(y)
        self.x_anterior = float(x)
        self.y_anterior = float(y)
        self.limite_esq = float(limite_esq)
        self.limite_dir = float(limite_dir)
        self.vx = float(velocidade)

        self.vivo = True
        self.largura = 32.0
        self.altura = 34.0
        self.tempo_animacao = 0.0

    @property
    def aabb(self) -> AABB:
        return criar_aabb_por_centro(self.x, self.y, self.largura, self.altura)

    def atualizar(self, dt: float) -> None:
        if not self.vivo:
            return
        self.x_anterior = self.x
        self.y_anterior = self.y
        self.tempo_animacao += dt
        self.x += self.vx * dt
        self.y = self.y_base + 20.0 * math.sin(self.tempo_animacao * 3.8)

        if self.x <= self.limite_esq:
            self.x = self.limite_esq
            self.vx = abs(self.vx)
        elif self.x >= self.limite_dir:
            self.x = self.limite_dir
            self.vx = -abs(self.vx)

    def obter_matriz_modelo(self, alfa: float = 1.0) -> np.ndarray:
        px = self.x_anterior + (self.x - self.x_anterior) * alfa
        py = self.y_anterior + (self.y - self.y_anterior) * alfa
        sx = 1.0 if self.vx >= 0 else -1.0
        inclinacao = math.cos(self.tempo_animacao * 3.8) * 0.14
        pulso = 1.0 + 0.05 * math.sin(self.tempo_animacao * 14.0)
        return matriz_modelo(px, py, angulo_rad=inclinacao, escala_x=sx * pulso, escala_y=pulso)

    def desenhar(
        self,
        renderizador: RenderizadorMatricial,
        m_visao: np.ndarray,
        assets: BancoAssetsV2,
        alfa: float = 1.0
    ) -> None:
        if not self.vivo:
            return
        m_modelo = self.obter_matriz_modelo(alfa)
        if assets.badnik_voador is not None:
            desenhar_sprite_matricial(renderizador.superficie, assets.badnik_voador, m_modelo, m_visao)


class InimigoEggmobileEscorte:
    """Eggmobile cinza com propulsor a fogo animado (Sprite2 de EGGMAN SPRITES!!!.zip)."""

    def __init__(self, x: float, y: float, limite_esq: float, limite_dir: float, velocidade: float = 85.0):
        self.x = float(x)
        self.y_base = float(y)
        self.y = float(y)
        self.x_anterior = float(x)
        self.y_anterior = float(y)
        self.limite_esq = float(limite_esq)
        self.limite_dir = float(limite_dir)
        self.vx = float(velocidade)

        self.vivo = True
        self.largura = 54.0
        self.altura = 42.0
        self.tempo_animacao = 0.0

    @property
    def aabb(self) -> AABB:
        return criar_aabb_por_centro(self.x, self.y, self.largura, self.altura)

    def atualizar(self, dt: float) -> None:
        if not self.vivo:
            return
        self.x_anterior = self.x
        self.y_anterior = self.y
        self.tempo_animacao += dt
        self.x += self.vx * dt
        self.y = self.y_base + 14.0 * math.sin(self.tempo_animacao * 2.8)

        if self.x <= self.limite_esq:
            self.x = self.limite_esq
            self.vx = abs(self.vx)
        elif self.x >= self.limite_dir:
            self.x = self.limite_dir
            self.vx = -abs(self.vx)

    def obter_matriz_modelo(self, alfa: float = 1.0) -> np.ndarray:
        px = self.x_anterior + (self.x - self.x_anterior) * alfa
        py = self.y_anterior + (self.y - self.y_anterior) * alfa
        sx = 1.0 if self.vx >= 0 else -1.0
        return matriz_modelo(px, py, angulo_rad=math.sin(self.tempo_animacao * 2.5) * 0.08, escala_x=sx, escala_y=1.0)

    def desenhar(
        self,
        renderizador: RenderizadorMatricial,
        m_visao: np.ndarray,
        assets: BancoAssetsV2,
        alfa: float = 1.0
    ) -> None:
        if not self.vivo:
            return
        m_modelo = self.obter_matriz_modelo(alfa)
        if assets.eggmobile_cinza:
            idx = int(self.tempo_animacao * 12.0) % len(assets.eggmobile_cinza)
            desenhar_sprite_matricial(renderizador.superficie, assets.eggmobile_cinza[idx], m_modelo, m_visao)


class ChefeEggmobile:
    """Mini-chefe final na nave vermelha clássica (Sprite4) com 3 HP e barra vetorial."""

    def __init__(
        self,
        x: float,
        y: float,
        limite_esq: float,
        limite_dir: float,
        velocidade: float = 115.0,
        vida: int = 3
    ):
        self.x = float(x)
        self.y_base = float(y)
        self.y = float(y)
        self.x_anterior = float(x)
        self.y_anterior = float(y)
        self.limite_esq = float(limite_esq)
        self.limite_dir = float(limite_dir)
        self.vx = float(velocidade)

        self.vida_max = int(vida)
        self.vida = int(vida)
        self.vivo = True
        self.tempo_invulneravel = 0.0
        self.escala_x = 1.0
        self.escala_y = 1.0

        self.largura = 64.0
        self.altura = 56.0
        self.tempo_animacao = 0.0

    @property
    def aabb(self) -> AABB:
        return criar_aabb_por_centro(self.x, self.y, self.largura, self.altura)

    def receber_golpe(self) -> bool:
        """Retorna True se o golpe foi registrado (não estava invulnerável)."""
        if not self.vivo or self.tempo_invulneravel > 0.0:
            return False
        self.vida -= 1
        self.tempo_invulneravel = 0.9
        self.escala_x = 1.35
        self.escala_y = 0.72
        if self.vida <= 0:
            self.vivo = False
        return True

    def atualizar(self, dt: float) -> None:
        if not self.vivo:
            return
        self.x_anterior = self.x
        self.y_anterior = self.y
        self.tempo_animacao += dt

        if self.tempo_invulneravel > 0.0:
            self.tempo_invulneravel = max(0.0, self.tempo_invulneravel - dt)

        # Fica mais rápido a cada golpe sofrido
        fator_raiva = 1.0 + (self.vida_max - self.vida) * 0.28
        self.x += self.vx * fator_raiva * dt
        self.y = self.y_base + 32.0 * math.sin(self.tempo_animacao * 2.4 * fator_raiva)

        if self.x <= self.limite_esq:
            self.x = self.limite_esq
            self.vx = abs(self.vx)
        elif self.x >= self.limite_dir:
            self.x = self.limite_dir
            self.vx = -abs(self.vx)

        self.escala_x += (1.0 - self.escala_x) * 10.0 * dt
        self.escala_y += (1.0 - self.escala_y) * 10.0 * dt

    def obter_matriz_modelo(self, alfa: float = 1.0) -> np.ndarray:
        px = self.x_anterior + (self.x - self.x_anterior) * alfa
        py = self.y_anterior + (self.y - self.y_anterior) * alfa
        sx = (1.0 if self.vx >= 0 else -1.0) * self.escala_x
        ang = math.sin(self.tempo_animacao * 3.0) * 0.1
        return matriz_modelo(px, py, angulo_rad=ang, escala_x=sx, escala_y=self.escala_y)

    def desenhar(
        self,
        renderizador: RenderizadorMatricial,
        m_visao: np.ndarray,
        assets: BancoAssetsV2,
        alfa: float = 1.0
    ) -> None:
        if not self.vivo:
            return
        if self.tempo_invulneravel > 0.0 and int(self.tempo_invulneravel * 18.0) % 2 == 0:
            return

        m_modelo = self.obter_matriz_modelo(alfa)
        if assets.eggmobile_vermelho:
            idx = int(self.tempo_animacao * 8.0) % len(assets.eggmobile_vermelho)
            desenhar_sprite_matricial(renderizador.superficie, assets.eggmobile_vermelho[idx], m_modelo, m_visao)

        # Barra de vida vetorial acima do mini-chefe (R7)
        px = self.x_anterior + (self.x - self.x_anterior) * alfa
        py = self.y_anterior + (self.y - self.y_anterior) * alfa
        m_barra = matriz_modelo(px, py - 46.0)
        fundo = np.array([[-26.0, -5.0], [26.0, -5.0], [26.0, 5.0], [-26.0, 5.0]])
        renderizador.desenhar_poligono(fundo, m_barra, m_visao, (30, 20, 30), (255, 255, 255), 1)
        frac = max(0.0, self.vida / float(max(1, self.vida_max)))
        if frac > 0.0:
            larg = 48.0 * frac
            cheio = np.array([[-24.0, -3.0], [-24.0 + larg, -3.0], [-24.0 + larg, 3.0], [-24.0, 3.0]])
            renderizador.desenhar_poligono(cheio, m_barra, m_visao, (255, 50, 60), None)
