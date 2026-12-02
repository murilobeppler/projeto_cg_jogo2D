"""
game_v2/items_v2.py - Itens Interativos da Versão 2 (Sprites Animados + Primitivas R7).

  - AnelV2: usa os 8 quadros animados de Sonic_ring_by_gamigeek (1)-0..7.png com
    pulsação de escala e translação via matriz 3x3 M = T · R · S (além de dispersão balística).
  - PortalV2: usa 120px-Rainbow_Ring.png com rotação e pulsação matriciais + halo vetorial.
  - MolaV2 e EspinhoV2: mantidos PERMANENTEMENTE em primitivas gráficas (R7), com
    escala elástica não-uniforme S(1.4, 0.35) nas molas e rotação T · R nos espinhos.
  - PlataformaMovelV2: combina bloco de plataforma do tileset com trilho vetorial em primitiva.
  - CheckpointV2: poste em primitiva com cristal giratório e sinalização luminosa.
"""

from __future__ import annotations
import math
import numpy as np

import config
from core.matrix import matriz_modelo
from core.collision import AABB, Circulo, criar_aabb_por_centro
from core.renderer import RenderizadorMatricial
from game_v2.assets_loader import BancoAssetsV2, desenhar_sprite_matricial


class AnelV2:
    """Anel dourado animado (8 frames) com dispersão parabólica ao tomar dano."""

    def __init__(self, x: float, y: float, disperso: bool = False, vx: float = 0.0, vy: float = 0.0):
        self.x = float(x)
        self.y = float(y)
        self.x_anterior = float(x)
        self.y_anterior = float(y)

        self.disperso = disperso
        self.vx = float(vx)
        self.vy = float(vy)
        self.tempo_vida = config.TEMPO_DISPERSAO_ANEIS if disperso else 999999.0
        self.tempo_bloqueio_coleta = 0.35 if disperso else 0.0
        self.coletado = False

        self.raio_colisao = 12.0
        self.tempo_animacao = (x * 0.015) % (2.0 * math.pi)  # Fase escalonada entre anéis vizinhos

        # Fallback vetorial caso não haja sprite
        angulos = np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False)
        self.vertices_fallback = np.column_stack([
            self.raio_colisao * np.cos(angulos),
            self.raio_colisao * np.sin(angulos)
        ])

    @property
    def circulo(self) -> Circulo:
        return Circulo(self.x, self.y, self.raio_colisao)

    @property
    def pode_coletar(self) -> bool:
        return not self.coletado and self.tempo_bloqueio_coleta <= 0.0

    def atualizar(self, dt: float, mapa) -> None:
        self.x_anterior = self.x
        self.y_anterior = self.y
        self.tempo_animacao += dt

        if self.tempo_bloqueio_coleta > 0.0:
            self.tempo_bloqueio_coleta = max(0.0, self.tempo_bloqueio_coleta - dt)

        if self.disperso:
            self.tempo_vida -= dt
            if self.tempo_vida <= 0.0:
                self.coletado = True
                return

            self.vy += config.GRAVIDADE * 0.9 * dt
            self.x += self.vx * dt
            self.y += self.vy * dt

            tam = config.TAMANHO_TILE
            col = int(math.floor(self.x / tam))
            lin = int(math.floor((self.y + self.raio_colisao) / tam))
            if 0 <= col < mapa.colunas and 0 <= lin < mapa.linhas:
                if mapa.obter_tile(col, lin) > 0:
                    self.y = lin * tam - self.raio_colisao
                    self.vy = -abs(self.vy) * 0.72
                    self.vx *= 0.88

    def obter_matriz_modelo(self, alfa: float = 1.0) -> np.ndarray:
        pos_x = self.x_anterior + (self.x - self.x_anterior) * alfa
        pos_y = self.y_anterior + (self.y - self.y_anterior) * alfa

        # Flutuação sutil (translação) e pulsação (escala) via matriz M
        bob_y = 0.0 if self.disperso else math.sin(self.tempo_animacao * 3.5) * 3.0
        escala_pulso = 1.0 + 0.08 * math.sin(self.tempo_animacao * 6.0)
        return matriz_modelo(
            pos_x=pos_x,
            pos_y=pos_y + bob_y,
            angulo_rad=0.0,
            escala_x=escala_pulso,
            escala_y=escala_pulso
        )

    def desenhar(
        self,
        renderizador: RenderizadorMatricial,
        m_visao: np.ndarray,
        assets: BancoAssetsV2,
        alfa: float = 1.0
    ) -> None:
        if self.disperso and self.tempo_vida < 1.5 and int(self.tempo_vida * 14.0) % 2 == 0:
            return

        m_modelo = self.obter_matriz_modelo(alfa)
        if assets.anel_frames:
            idx = int(self.tempo_animacao * 14.0) % len(assets.anel_frames)
            desenhar_sprite_matricial(renderizador.superficie, assets.anel_frames[idx], m_modelo, m_visao)
        else:
            renderizador.desenhar_poligono(
                self.vertices_fallback, m_modelo, m_visao,
                config.COR_ANEL, config.COR_ANEL_BORDA, 2
            )


class MolaV2:
    """Mola impulsionadora em PRIMITIVAS GRÁFICAS (R7) com escala elástica não-uniforme (R2/R3)."""

    def __init__(self, x: float, y: float, forca: float = config.FORCA_MOLA_VERTICAL):
        self.x = float(x)
        self.y = float(y)
        self.forca = float(forca)
        self.largura = 34.0
        self.altura_base = 18.0

        self.escala_x = 1.0
        self.escala_y = 1.0
        self.tempo_recuperacao = 0.0

        self.vertices_placa = np.array([
            [-16.0, -16.0],
            [ 16.0, -16.0],
            [ 16.0,  -9.0],
            [-16.0,  -9.0]
        ], dtype=np.float64)

        self.vertices_estrela = np.array([
            [-5.0, -15.0],
            [ 5.0, -15.0],
            [ 0.0, -10.0]
        ], dtype=np.float64)

        self.vertices_base = np.array([
            [-17.0, -5.0],
            [ 17.0, -5.0],
            [ 17.0,  0.0],
            [-17.0,  0.0]
        ], dtype=np.float64)

        self.vertices_bobina = np.array([
            [-11.0, -9.0],
            [ 11.0, -8.0],
            [-11.0, -6.0],
            [ 11.0, -4.0],
            [-11.0, -2.0]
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
        self.escala_x = 1.45
        self.escala_y = 0.35
        self.tempo_recuperacao = 0.42
        return self.forca

    def atualizar(self, dt: float) -> None:
        if self.tempo_recuperacao > 0.0:
            self.tempo_recuperacao -= dt
            if self.tempo_recuperacao <= 0.24 and self.escala_y < 1.0:
                self.escala_y = 1.45
                self.escala_x = 0.78

        self.escala_x += (1.0 - self.escala_x) * 12.0 * dt
        self.escala_y += (1.0 - self.escala_y) * 12.0 * dt

    def obter_matriz_modelo(self) -> np.ndarray:
        return matriz_modelo(
            pos_x=self.x,
            pos_y=self.y,
            angulo_rad=0.0,
            escala_x=self.escala_x,
            escala_y=self.escala_y
        )

    def desenhar(self, renderizador: RenderizadorMatricial, m_visao: np.ndarray) -> None:
        m_modelo = self.obter_matriz_modelo()
        renderizador.desenhar_polilinha(self.vertices_bobina, m_modelo, m_visao, (235, 235, 245), 3)
        renderizador.desenhar_poligono(self.vertices_base, m_modelo, m_visao, (140, 145, 160), (60, 65, 80), 2)
        renderizador.desenhar_poligono(self.vertices_placa, m_modelo, m_visao, (240, 45, 45), (255, 230, 60), 2)
        renderizador.desenhar_poligono(self.vertices_estrela, m_modelo, m_visao, (255, 230, 50), None)


class EspinhoV2:
    """Espinhos metálicos em PRIMITIVAS GRÁFICAS (R7) orientados por T · R."""

    def __init__(self, x: float, y: float, angulo_graus: float = 0.0):
        self.x = float(x)
        self.y = float(y)
        self.angulo_rad = math.radians(angulo_graus)

        self.triangulos = [
            np.array([[-14.0, 0.0], [ -8.0, -22.0], [ -2.0, 0.0]]),
            np.array([[ -4.0, 0.0], [  0.0, -25.0], [  4.0, 0.0]]),
            np.array([[  2.0, 0.0], [  8.0, -22.0], [ 14.0, 0.0]])
        ]
        self.brilhos = [
            np.array([[-11.0, -2.0], [ -8.0, -20.0], [ -7.0, -2.0]]),
            np.array([[ -2.0, -2.0], [  0.0, -23.0], [  1.0, -2.0]]),
            np.array([[  5.0, -2.0], [  8.0, -20.0], [  9.0, -2.0]])
        ]

    @property
    def aabb(self) -> AABB:
        return AABB(self.x - 14.0, self.y - 22.0, self.x + 14.0, self.y)

    def obter_matriz_modelo(self) -> np.ndarray:
        return matriz_modelo(self.x, self.y, angulo_rad=self.angulo_rad)

    def desenhar(self, renderizador: RenderizadorMatricial, m_visao: np.ndarray) -> None:
        m_modelo = self.obter_matriz_modelo()
        for tri in self.triangulos:
            renderizador.desenhar_poligono(tri, m_modelo, m_visao, (185, 195, 210), (70, 75, 90), 2)
        for br in self.brilhos:
            renderizador.desenhar_poligono(br, m_modelo, m_visao, (245, 250, 255), None)


class PlataformaMovelV2:
    """Plataforma móvel sólida no topo com trilho vetorial e blocos do tileset."""

    def __init__(self, x1: float, y1: float, x2: float, y2: float, velocidade: float = 70.0):
        self.x1 = float(x1)
        self.y1 = float(y1)
        self.x2 = float(x2)
        self.y2 = float(y2)
        self.velocidade = float(velocidade)

        self.x = float(x1)
        self.y = float(y1)
        self.x_anterior = float(x1)
        self.y_anterior = float(y1)
        self.dx = 0.0
        self.dy = 0.0

        self.largura = 96.0
        self.altura = 24.0
        self.t = 0.0
        self.distancia = math.hypot(x2 - x1, y2 - y1)
        self.periodo = (2.0 * self.distancia) / max(1.0, velocidade)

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

        fator = (math.sin((2.0 * math.pi / max(0.1, self.periodo)) * self.t) + 1.0) * 0.5
        self.x = self.x1 + (self.x2 - self.x1) * fator
        self.y = self.y1 + (self.y2 - self.y1) * fator
        self.dx = self.x - self.x_anterior
        self.dy = self.y - self.y_anterior

    def obter_matriz_modelo(self, alfa: float = 1.0) -> np.ndarray:
        pos_x = self.x_anterior + (self.x - self.x_anterior) * alfa
        pos_y = self.y_anterior + (self.y - self.y_anterior) * alfa
        return matriz_modelo(pos_x, pos_y)

    def desenhar(
        self,
        renderizador: RenderizadorMatricial,
        m_visao: np.ndarray,
        assets: BancoAssetsV2,
        alfa: float = 1.0
    ) -> None:
        # Trilho guia em primitiva gráfica (mostra o caminho da translação!)
        m_ident = np.eye(3)
        renderizador.desenhar_polilinha(
            [(self.x1, self.y1), (self.x2, self.y2)],
            m_ident, m_visao, (180, 220, 255), 2
        )

        m_modelo = self.obter_matriz_modelo(alfa)
        tile_plat = assets.tiles.get("plataforma")
        if tile_plat is not None:
            for offset_x in (-32.0, 0.0, 32.0):
                m_sub = m_modelo @ matriz_modelo(offset_x, 0.0)
                desenhar_sprite_matricial(renderizador.superficie, tile_plat, m_sub, m_visao)
        else:
            renderizador.desenhar_poligono(
                self.vertices, m_modelo, m_visao, config.COR_PLATAFORMA, (220, 170, 110), 2
            )


class CheckpointV2:
    """Poste de salvamento em primitiva vetorial com orbe giratório e estrela luminosa."""

    def __init__(self, x: float, y: float):
        self.x = float(x)
        self.y = float(y)
        self.ativado = False
        self.angulo_orbe = 0.0
        self.tempo_anim = 0.0

        self.vertices_haste = np.array([
            [-3.5, -42.0],
            [ 3.5, -42.0],
            [ 3.5,   0.0],
            [-3.5,   0.0]
        ], dtype=np.float64)

        self.vertices_base = np.array([
            [-10.0, -6.0],
            [ 10.0, -6.0],
            [ 12.0,  0.0],
            [-12.0,  0.0]
        ], dtype=np.float64)

        angulos = np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False)
        self.vertices_orbe = np.column_stack([10.0 * np.cos(angulos), 10.0 * np.sin(angulos)])

    @property
    def aabb(self) -> AABB:
        return AABB(self.x - 14.0, self.y - 52.0, self.x + 14.0, self.y)

    def ativar(self) -> None:
        self.ativado = True

    def atualizar(self, dt: float) -> None:
        self.tempo_anim += dt
        self.angulo_orbe += (9.0 if self.ativado else 1.8) * dt

    def desenhar(self, renderizador: RenderizadorMatricial, m_visao: np.ndarray) -> None:
        m_poste = matriz_modelo(self.x, self.y)
        renderizador.desenhar_poligono(self.vertices_haste, m_poste, m_visao, (190, 195, 210), (70, 75, 90), 2)
        renderizador.desenhar_poligono(self.vertices_base, m_poste, m_visao, (120, 125, 145), (50, 55, 70), 2)

        escala = 1.0 + (0.15 * math.sin(self.tempo_anim * 8.0) if self.ativado else 0.0)
        m_orbe = matriz_modelo(self.x, self.y - 44.0, angulo_rad=self.angulo_orbe, escala_x=escala, escala_y=escala)
        cor = (40, 235, 130) if self.ativado else (230, 55, 75)
        renderizador.desenhar_poligono(self.vertices_orbe, m_orbe, m_visao, cor, (255, 255, 255), 2)


class PortalV2:
    """Portal de Vitória utilizando o sprite 120px-Rainbow_Ring.png animado por M = T · R · S."""

    def __init__(self, x: float, y: float):
        self.x = float(x)
        self.y = float(y)
        self.angulo = 0.0
        self.tempo = 0.0

        angulos = np.linspace(0.0, 2.0 * math.pi, 12, endpoint=False)
        self.vertices_halo = np.column_stack([48.0 * np.cos(angulos), 48.0 * np.sin(angulos)])

    @property
    def aabb(self) -> AABB:
        return AABB(self.x - 36.0, self.y - 46.0, self.x + 36.0, self.y + 46.0)

    def atualizar(self, dt: float) -> None:
        self.tempo += dt
        self.angulo += 1.6 * dt

    def obter_matriz_modelo(self) -> np.ndarray:
        escala = 1.0 + 0.1 * math.sin(self.tempo * 4.5)
        bob_y = math.sin(self.tempo * 2.5) * 6.0
        return matriz_modelo(self.x, self.y + bob_y, angulo_rad=self.angulo, escala_x=escala, escala_y=escala)

    def desenhar(
        self,
        renderizador: RenderizadorMatricial,
        m_visao: np.ndarray,
        assets: BancoAssetsV2,
        bloqueado: bool = False
    ) -> None:
        m_halo = matriz_modelo(self.x, self.y, angulo_rad=-self.angulo * 1.3)
        cor_halo = (255, 65, 75) if bloqueado else (160, 240, 255)
        renderizador.desenhar_polilinha(self.vertices_halo, m_halo, m_visao, cor_halo, 3 if bloqueado else 2, fechada=True)

        m_modelo = self.obter_matriz_modelo()
        if assets.portal_rainbow is not None:
            desenhar_sprite_matricial(renderizador.superficie, assets.portal_rainbow, m_modelo, m_visao)
        else:
            renderizador.desenhar_poligono(self.vertices_halo, m_modelo, m_visao, (80, 220, 255), (255, 255, 255), 2)

        # Barreira vetorial vermelha em X + cadeado geométrico enquanto o Chefe estiver vivo!
        if bloqueado:
            pulso = 1.0 + 0.08 * math.sin(self.tempo * 7.0)
            m_bar = matriz_modelo(self.x, self.y, escala_x=pulso, escala_y=pulso)
            renderizador.desenhar_polilinha([(-34.0, -34.0), (34.0, 34.0)], m_bar, m_visao, (255, 50, 60), 4)
            renderizador.desenhar_polilinha([(34.0, -34.0), (-34.0, 34.0)], m_bar, m_visao, (255, 50, 60), 4)
            # Corpo do cadeado vetorial no centro
            corpo_cad = np.array([[-11.0, -4.0], [11.0, -4.0], [11.0, 14.0], [-11.0, 14.0]])
            alca_cad = np.array([[-7.0, -4.0], [-7.0, -14.0], [7.0, -14.0], [7.0, -4.0]])
            renderizador.desenhar_polilinha(alca_cad, m_bar, m_visao, (255, 225, 70), 3)
            renderizador.desenhar_poligono(corpo_cad, m_bar, m_visao, (220, 45, 55), (255, 230, 80), 2)
