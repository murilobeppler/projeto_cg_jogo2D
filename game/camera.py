"""
game/camera.py - Câmera Dinâmica 2D com Antecipação (Lead Ahead) e Matriz de Visão.

Centraliza a visão no jogador com rolagem suave (interpolação exponencial)
e antecipação visual no eixo horizontal dependente da velocidade (lead ahead),
permitindo reação a perigos em alta velocidade.
"""

from __future__ import annotations
import numpy as np

import config
from core.matrix import matriz_visao


class Camera:
    """Controla o ponto de vista da cena e gera a matriz de visão homogênea V."""

    def __init__(self, largura_tela: int = config.LARGURA_TELA, altura_tela: int = config.ALTURA_TELA):
        self.largura_tela = float(largura_tela)
        self.altura_tela = float(altura_tela)

        self.x = 0.0
        self.y = 0.0
        self.x_anterior = 0.0
        self.y_anterior = 0.0

        # Limites mundiais da fase
        self.limite_min_x = 0.0
        self.limite_max_x = 5000.0
        self.limite_min_y = 0.0
        self.limite_max_y = 1000.0

        self.zoom = 1.0

    def definir_limites(self, min_x: float, min_y: float, max_x: float, max_y: float) -> None:
        """Configura os limites da fase em coordenadas mundiais."""
        self.limite_min_x = float(min_x)
        self.limite_min_y = float(min_y)
        self.limite_max_x = float(max_x)
        self.limite_max_y = float(max_y)

    def reposicionar_imediatamente(self, alvo_x: float, alvo_y: float) -> None:
        """Teleporta a câmera para a posição alvo sem transição suave (ex: início do jogo)."""
        self.x = self._clamp_x(alvo_x)
        self.y = self._clamp_y(alvo_y)
        self.x_anterior = self.x
        self.y_anterior = self.y

    def atualizar(self, alvo_x: float, alvo_y: float, velocidade_x: float, dt: float) -> None:
        """
        Atualiza a posição da câmera com amortecimento suave e antecipação no sentido do movimento.
        """
        self.x_anterior = self.x
        self.y_anterior = self.y

        # Antecipação horizontal (Lead Ahead): olha mais à frente quando em alta velocidade
        offset_antecipacao = velocidade_x * config.ANTECIPACAO_CAMERA_X
        x_desejado = alvo_x + offset_antecipacao
        y_desejado = alvo_y - 20.0  # Leve compensação para enquadrar melhor o solo

        # Aplica os limites do mapa
        x_alvo = self._clamp_x(x_desejado)
        y_alvo = self._clamp_y(y_desejado)

        # Suavização por interpolação exponencial (lerp contínuo com dt)
        fator = 1.0 - np.exp(-config.AMORTECIMENTO_CAMERA * dt)
        self.x += (x_alvo - self.x) * fator
        self.y += (y_alvo - self.y) * fator

    def _clamp_x(self, x: float) -> float:
        meia_largura = (self.largura_tela * 0.5) / self.zoom
        return max(self.limite_min_x + meia_largura, min(x, self.limite_max_x - meia_largura))

    def _clamp_y(self, y: float) -> float:
        meia_altura = (self.altura_tela * 0.5) / self.zoom
        return max(self.limite_min_y + meia_altura, min(y, self.limite_max_y - meia_altura))

    def obter_matriz_visao(self, alfa: float = 1.0) -> np.ndarray:
        """
        Gera a Matriz de Visão V interpolada entre o estado anterior e atual:
        V = T(L/2, A/2) · S(zoom, zoom) · T(-cam_x, -cam_y)
        """
        cam_x_interp = self.x_anterior + (self.x - self.x_anterior) * alfa
        cam_y_interp = self.y_anterior + (self.y - self.y_anterior) * alfa

        return matriz_visao(
            cam_x=cam_x_interp,
            cam_y=cam_y_interp,
            largura_tela=self.largura_tela,
            altura_tela=self.altura_tela,
            zoom=self.zoom
        )

