"""
core/renderer.py - Motor de Renderização Baseado em Matrizes de Transformação.

Responsável por rasterizar primitivas geométricas (polígonos, círculos e linhas)
através de um pipeline matemático estrito em coordenadas homogêneas 3x3:
    p_tela = V_visao @ M_modelo @ p_local

Cumpre os requisitos R2, R3 e R7:
  - Todo elemento gráfico é transformado via multiplicação de matrizes 3x3.
  - Desenho permanente de anéis, molas, espinhos, partículas, HUD e debug via primitivas.
  - Quando sprites são renderizados, ângulo e escala são extraídos diretamente da matriz de modelo.
"""

from __future__ import annotations
import math
from typing import Sequence
import pygame
import numpy as np

from core.matrix import aplicar, extrair_angulo_e_escala
from core.collision import AABB, Circulo


class RenderizadorMatricial:
    """Encapsula operações de desenho geométrico através de matrizes 3x3."""

    def __init__(self, superficie: pygame.Surface):
        self.superficie = superficie

    def desenhar_poligono(
        self,
        vertices_locais: Sequence[tuple[float, float]] | np.ndarray,
        m_modelo: np.ndarray,
        m_visao: np.ndarray,
        cor_preenchimento: tuple[int, int, int] | tuple[int, int, int, int],
        cor_borda: tuple[int, int, int] | None = None,
        largura_borda: int = 1
    ) -> None:
        """
        Transforma os vértices locais pela matriz de modelo e visão, e renderiza o polígono.
        p_tela = (V @ M) @ p_local
        """
        m_completa = m_visao @ m_modelo
        pts_tela = aplicar(m_completa, vertices_locais)

        if pts_tela.shape[0] < 3:
            return

        # Converte para lista de inteiros/floats para o rasterizador do pygame
        pontos_int = [(float(pt[0]), float(pt[1])) for pt in pts_tela]

        # Preenchimento
        pygame.draw.polygon(self.superficie, cor_preenchimento, pontos_int)

        # Contorno opcional
        if cor_borda is not None and largura_borda > 0:
            pygame.draw.polygon(self.superficie, cor_borda, pontos_int, largura_borda)

    def desenhar_polilinha(
        self,
        vertices_locais: Sequence[tuple[float, float]] | np.ndarray,
        m_modelo: np.ndarray,
        m_visao: np.ndarray,
        cor: tuple[int, int, int],
        largura: int = 2,
        fechada: bool = False
    ) -> None:
        """Desenha uma sequência de segmentos de retas conectadas transformadas por matrizes."""
        m_completa = m_visao @ m_modelo
        pts_tela = aplicar(m_completa, vertices_locais)

        if pts_tela.shape[0] < 2:
            return

        pontos_formatados = [(float(pt[0]), float(pt[1])) for pt in pts_tela]
        pygame.draw.lines(self.superficie, cor, fechada, pontos_formatados, largura)

    def desenhar_circulo_primitiva(
        self,
        raio: float,
        m_modelo: np.ndarray,
        m_visao: np.ndarray,
        cor_preenchimento: tuple[int, int, int],
        cor_borda: tuple[int, int, int] | None = None,
        largura_borda: int = 1,
        num_segmentos: int = 20
    ) -> None:
        """
        Desenha um círculo gerando seus vértices como um polígono regular aproximado
        no espaço local e aplicando as transformações matriciais completas (suporta elipses sob escala não uniforme).
        """
        angulos = np.linspace(0.0, 2.0 * math.pi, num_segmentos, endpoint=False)
        vertices_locais = np.column_stack([raio * np.cos(angulos), raio * np.sin(angulos)])
        self.desenhar_poligono(vertices_locais, m_modelo, m_visao, cor_preenchimento, cor_borda, largura_borda)

    def desenhar_eixos_locais(
        self,
        m_modelo: np.ndarray,
        m_visao: np.ndarray,
        comprimento: float = 24.0
    ) -> None:
        """
        Desenha os eixos cartesianos locais de uma entidade (para o Modo Debug F1):
          - Origem local (0, 0)
          - Eixo X local: Vermelho (aponta na direção "frente" da entidade)
          - Eixo Y local: Verde (aponta na direção "baixo" da entidade)
        """
        m_completa = m_visao @ m_modelo
        pontos_eixos = np.array([
            [0.0, 0.0],              # 0: Origem
            [float(comprimento), 0.0],  # 1: Ponta do Eixo X
            [0.0, float(comprimento)]   # 2: Ponta do Eixo Y
        ])
        pts_tela = aplicar(m_completa, pontos_eixos)

        p_origem = (int(pts_tela[0, 0]), int(pts_tela[0, 1]))
        p_x = (int(pts_tela[1, 0]), int(pts_tela[1, 1]))
        p_y = (int(pts_tela[2, 0]), int(pts_tela[2, 1]))

        # Eixo X em Vermelho
        pygame.draw.line(self.superficie, (255, 60, 60), p_origem, p_x, 2)
        # Eixo Y em Verde
        pygame.draw.line(self.superficie, (60, 255, 60), p_origem, p_y, 2)
        # Ponto central na origem
        pygame.draw.circle(self.superficie, (255, 255, 255), p_origem, 2)

    def desenhar_aabb_debug(
        self,
        aabb: AABB,
        m_visao: np.ndarray,
        cor: tuple[int, int, int] = (255, 0, 80),
        largura: int = 1
    ) -> None:
        """Desenha os limites da caixa AABB do mundo na tela (usado no Debug F1)."""
        vertices_mundo = np.array([
            [aabb.x_min, aabb.y_min],
            [aabb.x_max, aabb.y_min],
            [aabb.x_max, aabb.y_max],
            [aabb.x_min, aabb.y_max]
        ])
        pts_tela = aplicar(m_visao, vertices_mundo)
        pontos_int = [(float(pt[0]), float(pt[1])) for pt in pts_tela]
        pygame.draw.polygon(self.superficie, cor, pontos_int, largura)

    def desenhar_circulo_debug(
        self,
        circulo: Circulo,
        m_visao: np.ndarray,
        cor: tuple[int, int, int] = (255, 120, 0),
        largura: int = 1,
        num_segmentos: int = 16
    ) -> None:
        """Desenha a circunferência de colisão no mundo transformada para a tela."""
        angulos = np.linspace(0.0, 2.0 * math.pi, num_segmentos, endpoint=False)
        pts_mundo = np.column_stack([
            circulo.centro_x + circulo.raio * np.cos(angulos),
            circulo.centro_y + circulo.raio * np.sin(angulos)
        ])
        pts_tela = aplicar(m_visao, pts_mundo)
        pontos_int = [(float(pt[0]), float(pt[1])) for pt in pts_tela]
        pygame.draw.polygon(self.superficie, cor, pontos_int, largura)

    def desenhar_sprite(
        self,
        imagem_original: pygame.Surface,
        m_modelo: np.ndarray,
        m_visao: np.ndarray
    ) -> None:
        """
        Rasteriza um sprite na tela respeitando estritamente o pipeline de matrizes:
        O ângulo e os fatores de escala são extraídos diretamente da matriz de modelo M.
        A posição final é calculada por V @ M.
        """
        angulo_rad, sx, sy = extrair_angulo_e_escala(m_modelo)
        angulo_graus = -math.degrees(angulo_rad)
        fator_escala = (abs(sx) + abs(sy)) * 0.5

        # Rotozoom usado estritamente para rasterização do sprite
        imagem_transformada = pygame.transform.rotozoom(imagem_original, angulo_graus, fator_escala)

        # Se houver espelhamento horizontal (sx < 0)
        if sx < 0:
            imagem_transformada = pygame.transform.flip(imagem_transformada, True, False)

        # A posição do centro do sprite no mundo é o pivô transformado por V @ M
        m_completa = m_visao @ m_modelo
        pos_tela = aplicar(m_completa, [0.0, 0.0])

        rect = imagem_transformada.get_rect(center=(int(pos_tela[0]), int(pos_tela[1])))
        self.superficie.blit(imagem_transformada, rect)

