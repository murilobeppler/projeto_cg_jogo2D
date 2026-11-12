"""
core/loop.py - Game Loop de Passo Fixo Determinístico (Fixed Timestep com Acumulador).

Garante que a simulação física execute a uma taxa rigorosamente constante de 60 Hz
(1/60 s = ~0.016667 s), independentemente de a máquina rodar a 30, 60, 144 ou 240 FPS.
Fornece um fator de interpolação alfa no intervalo [0.0, 1.0) para que a renderização
possa interpolar suavemente o estado anterior e o estado atual das entidades.

Cumpre integralmente o requisito inegociável R5.
"""

from __future__ import annotations
import time
from typing import Callable
import pygame


class GameLoop:
    """
    Controlador de Game Loop com passo fixo e acumulador de tempo:
      - passo_fixo: Duração de cada sub-passo de física (padrão 1/60s).
      - max_subpassos: Teto de iterações por quadro para evitar espiral da morte em picos de lag.
    """

    def __init__(self, passo_fixo: float = 1.0 / 60.0, max_subpassos: int = 5):
        self.passo_fixo = float(passo_fixo)
        self.max_subpassos = int(max_subpassos)
        self.acumulador = 0.0
        self.relogio = pygame.time.Clock()
        self.tempo_anterior = time.perf_counter()
        self.rodando = False

        # Métricas de desempenho
        self.fps_real = 0.0
        self.total_ticks_fisica = 0
        self.total_frames_render = 0
        self.tempo_acumulado_fps = 0.0
        self.contador_frames_fps = 0

    def iniciar(self) -> None:
        """Reinicia o relógio e prepara o loop."""
        self.acumulador = 0.0
        self.tempo_anterior = time.perf_counter()
        self.rodando = True
        self.total_ticks_fisica = 0
        self.total_frames_render = 0

    def parar(self) -> None:
        """Sinaliza parada do game loop."""
        self.rodando = False

    def processar_passo(
        self,
        funcao_eventos: Callable[[], bool],
        funcao_fisica: Callable[[float], None],
        funcao_render: Callable[[float], None],
        fps_limite: int = 0
    ) -> bool:
        """
        Executa uma única iteração do loop principal:
          1. Processa eventos (retorna False se o jogo deve fechar).
          2. Mede delta time real desde o último quadro.
          3. Consome o acumulador em blocos exatos de passo_fixo chamando funcao_fisica.
          4. Calcula o fator de interpolação alfa = acumulador / passo_fixo.
          5. Chama funcao_render(alfa).
          6. Limita taxa de quadros se fps_limite > 0.
        """
        # 1. Eventos
        deve_continuar = funcao_eventos()
        if not deve_continuar:
            self.rodando = False
            return False

        # 2. Medição do tempo real transcorrido
        tempo_atual = time.perf_counter()
        dt_real = tempo_atual - self.tempo_anterior
        self.tempo_anterior = tempo_atual

        # Evita picos absurdos (ex: ao arrastar a janela ou pausar no debug)
        if dt_real > 0.25:
            dt_real = 0.25

        self.acumulador += dt_real

        # Atualização das métricas de FPS
        self.tempo_acumulado_fps += dt_real
        self.contador_frames_fps += 1
        if self.tempo_acumulado_fps >= 1.0:
            self.fps_real = self.contador_frames_fps / self.tempo_acumulado_fps
            self.tempo_acumulado_fps = 0.0
            self.contador_frames_fps = 0

        # 3. Sub-passos de física de tamanho fixo
        subpassos = 0
        while self.acumulador >= self.passo_fixo and subpassos < self.max_subpassos:
            funcao_fisica(self.passo_fixo)
            self.acumulador -= self.passo_fixo
            self.total_ticks_fisica += 1
            subpassos += 1

        # Se houver sobrecarga grave, descarta acumulador excedente para manter a estabilidade
        if self.acumulador >= self.passo_fixo:
            self.acumulador = 0.0

        # 4. Fator de interpolação para o desenho suave
        alfa = max(0.0, min(1.0, self.acumulador / self.passo_fixo))

        # 5. Renderização gráfica com interpolação
        funcao_render(alfa)
        self.total_frames_render += 1

        # 6. Sincronização de taxa de quadros
        if fps_limite > 0:
            self.relogio.tick(fps_limite)
        else:
            self.relogio.tick()

        return True

