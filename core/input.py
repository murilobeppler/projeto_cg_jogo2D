"""
core/input.py - Gerenciamento de Entradas de Teclado e Mouse em Tempo Real.

Rastreia continuamente os estados de entrada:
  - Teclas mantidas pressionadas (held)
  - Teclas que acabaram de ser pressionadas neste quadro (just_pressed)
  - Teclas que acabaram de ser soltas neste quadro (just_released)
  - Posição e cliques de mouse para interface de menus

Cumpre integralmente o requisito inegociável R6.
"""

from __future__ import annotations
import pygame


class GerenciadorEntrada:
    """Gerencia e abstrai eventos de entrada do Pygame em tempo real."""

    def __init__(self):
        self._teclas_pressionadas: set[int] = set()
        self._teclas_apenas_pressionadas: set[int] = set()
        self._teclas_apenas_soltas: set[int] = set()

        self._mouse_botoes_pressionados: set[int] = set()
        self._mouse_botoes_apenas_pressionados: set[int] = set()
        self._mouse_botoes_apenas_soltos: set[int] = set()
        self._posicao_mouse: tuple[int, int] = (0, 0)

        self.solicitou_sair = False

    def processar_eventos(self) -> bool:
        """
        Consome os eventos da fila do Pygame e atualiza todos os conjuntos de estado.
        Retorna False se um evento de fechamento de janela (QUIT) for disparado.
        """
        self._teclas_apenas_pressionadas.clear()
        self._teclas_apenas_soltas.clear()
        self._mouse_botoes_apenas_pressionados.clear()
        self._mouse_botoes_apenas_soltos.clear()

        self._posicao_mouse = pygame.mouse.get_pos()

        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                self.solicitou_sair = True
                return False

            elif evento.type == pygame.KEYDOWN:
                if evento.key not in self._teclas_pressionadas:
                    self._teclas_apenas_pressionadas.add(evento.key)
                self._teclas_pressionadas.add(evento.key)

            elif evento.type == pygame.KEYUP:
                self._teclas_pressionadas.discard(evento.key)
                self._teclas_apenas_soltas.add(evento.key)

            elif evento.type == pygame.MOUSEBUTTONDOWN:
                if evento.button not in self._mouse_botoes_pressionados:
                    self._mouse_botoes_apenas_pressionados.add(evento.button)
                self._mouse_botoes_pressionados.add(evento.button)

            elif evento.type == pygame.MOUSEBUTTONUP:
                self._mouse_botoes_pressionados.discard(evento.button)
                self._mouse_botoes_apenas_soltos.add(evento.button)

            elif evento.type == pygame.MOUSEMOTION:
                self._posicao_mouse = evento.pos

        return True

    # Métodos de consulta de teclado
    def tecla_pressionada(self, tecla: int) -> bool:
        """Retorna True se a tecla estiver sendo mantida pressionada."""
        return tecla in self._teclas_pressionadas

    def tecla_apenas_pressionada(self, tecla: int) -> bool:
        """Retorna True apenas no exato quadro em que a tecla foi pressionada."""
        return tecla in self._teclas_apenas_pressionadas

    def tecla_apenas_solta(self, tecla: int) -> bool:
        """Retorna True apenas no exato quadro em que a tecla foi liberada."""
        return tecla in self._teclas_apenas_soltas

    # Métodos de consulta de mouse
    @property
    def posicao_mouse(self) -> tuple[int, int]:
        """Retorna as coordenadas (x, y) do cursor na janela."""
        return self._posicao_mouse

    def mouse_pressionado(self, botao: int = 1) -> bool:
        """Retorna True se o botão do mouse estiver pressionado (1 = esquerdo, 3 = direito)."""
        return botao in self._mouse_botoes_pressionados

    def mouse_apenas_clicado(self, botao: int = 1) -> bool:
        """Retorna True no momento do clique do mouse."""
        return botao in self._mouse_botoes_apenas_pressionados

    # Atalhos semânticos de jogabilidade
    @property
    def eixo_horizontal(self) -> float:
        """Retorna -1.0 (esquerda), 1.0 (direita) ou 0.0 (parado)."""
        esquerda = self.tecla_pressionada(pygame.K_LEFT) or self.tecla_pressionada(pygame.K_a)
        direita = self.tecla_pressionada(pygame.K_RIGHT) or self.tecla_pressionada(pygame.K_d)
        if esquerda and not direita:
            return -1.0
        elif direita and not esquerda:
            return 1.0
        return 0.0

    @property
    def quer_rolar(self) -> bool:
        """Retorna True se o jogador estiver pressionando baixo para rolar."""
        return self.tecla_pressionada(pygame.K_DOWN) or self.tecla_pressionada(pygame.K_s)

    @property
    def pulo_apenas_pressionado(self) -> bool:
        """Retorna True no início do pulo."""
        return (
            self.tecla_apenas_pressionada(pygame.K_SPACE)
            or self.tecla_apenas_pressionada(pygame.K_z)
            or self.tecla_apenas_pressionada(pygame.K_UP)
            or self.tecla_apenas_pressionada(pygame.K_w)
        )

    @property
    def pulo_mantido(self) -> bool:
        """Retorna True enquanto a tecla de pulo estiver sendo segurada (pulo variável)."""
        return (
            self.tecla_pressionada(pygame.K_SPACE)
            or self.tecla_pressionada(pygame.K_z)
            or self.tecla_pressionada(pygame.K_UP)
            or self.tecla_pressionada(pygame.K_w)
        )

    @property
    def toggle_debug(self) -> bool:
        """Alterna o Modo Debug (F1)."""
        return self.tecla_apenas_pressionada(pygame.K_F1)

    @property
    def toggle_pausa(self) -> bool:
        """Alterna a pausa (Esc ou P)."""
        return self.tecla_apenas_pressionada(pygame.K_ESCAPE) or self.tecla_apenas_pressionada(pygame.K_p)

    @property
    def reiniciar(self) -> bool:
        """Reinicia o nível (tecla R)."""
        return self.tecla_apenas_pressionada(pygame.K_r)

