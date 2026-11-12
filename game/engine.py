"""
game/engine.py - Orquestrador Principal do Jogo (Motor, Estados e Ciclo de Vida).

Gerencia a máquina de estados (Menu, Gameplay, Pausa, Vitória, Game Over),
integra o loop determinístico a 60 Hz e coordena os sistemas de matrizes, física,
renderização por primitivas e áudio.
"""

from __future__ import annotations
from enum import Enum, auto
import os
import pygame

import config
from core.loop import GameLoop
from core.input import GerenciadorEntrada
from core.renderer import RenderizadorMatricial
from game.camera import Camera
from game.player import Heroi
from game.level import Nivel
from game.particles import SistemaParticulas
from game.ui import InterfaceUsuario
from game.audio import GerenciadorAudio


class EstadoJogo(Enum):
    MENU_PRINCIPAL = auto()
    CONTROLES = auto()
    JOGANDO = auto()
    PAUSADO = auto()
    VITORIA = auto()
    GAME_OVER = auto()


class MotorJogo:
    """Motor central do jogo AERO: Kinetic Vector."""

    def __init__(self, tela: pygame.Surface):
        self.tela = tela
        self.renderizador = RenderizadorMatricial(tela)
        self.entrada = GerenciadorEntrada()
        self.loop = GameLoop(passo_fixo=config.PASSO_FIXO, max_subpassos=config.MAX_SUBPASSOS_FRAME)
        self.ui = InterfaceUsuario(tela)
        self.audio = GerenciadorAudio()

        self.estado = EstadoJogo.MENU_PRINCIPAL
        self.opcao_menu = 0

        # Componentes de gameplay
        self.camera = Camera(config.LARGURA_TELA, config.ALTURA_TELA)
        self.sistema_particulas = SistemaParticulas()
        self.nivel: Nivel | None = None
        self.heroi: Heroi | None = None

        self.tempo_fase = 0.0
        self.tempo_final = 0.0
        self.aneis_finais = 0

        # Rastreamento para disparar sons de eventos
        self._qtd_aneis_anterior = 0
        self._no_chao_anterior = False

    def iniciar_novo_jogo(self) -> None:
        """Carrega a fase e posiciona o protagonista no início do nível."""
        caminho_nivel = os.path.join("data", "level1.json")
        self.nivel = Nivel(caminho_nivel)
        self.camera.definir_limites(0.0, 0.0, self.nivel.colunas * self.nivel.tamanho_tile, self.nivel.linhas * self.nivel.tamanho_tile)

        self.heroi = Heroi(self.nivel.posicao_inicial[0], self.nivel.posicao_inicial[1])
        self.camera.reposicionar_imediatamente(self.heroi.x, self.heroi.y)

        self.sistema_particulas = SistemaParticulas()
        self.tempo_fase = 0.0
        self._qtd_aneis_anterior = 0
        self._no_chao_anterior = True

        self.estado = EstadoJogo.JOGANDO
        self.audio.tocar_musica("Overworld.wav", loop=True)

    def executar(self) -> None:
        """Inicia e executa o Game Loop principal."""
        self.loop.iniciar()

        while self.loop.rodando:
            self.loop.processar_passo(
                funcao_eventos=self._processar_eventos,
                funcao_fisica=self._atualizar_fisica,
                funcao_render=self._renderizar,
                fps_limite=config.FPS_ALVO
            )

    def _processar_eventos(self) -> bool:
        """Lê eventos de baixo nível do Pygame via GerenciadorEntrada."""
        deve_continuar = self.entrada.processar_eventos()
        if not deve_continuar:
            return False

        # Navegação no Menu Principal
        if self.estado == EstadoJogo.MENU_PRINCIPAL:
            if self.entrada.tecla_apenas_pressionada(pygame.K_UP) or self.entrada.tecla_apenas_pressionada(pygame.K_w):
                self.opcao_menu = (self.opcao_menu - 1) % 3
                self.audio.tocar_efeito("selecao")
            elif self.entrada.tecla_apenas_pressionada(pygame.K_DOWN) or self.entrada.tecla_apenas_pressionada(pygame.K_s):
                self.opcao_menu = (self.opcao_menu + 1) % 3
                self.audio.tocar_efeito("selecao")
            elif (self.entrada.tecla_apenas_pressionada(pygame.K_RETURN)
                  or self.entrada.tecla_apenas_pressionada(pygame.K_SPACE)):
                self.audio.tocar_efeito("selecao")
                if self.opcao_menu == 0:
                    self.iniciar_novo_jogo()
                elif self.opcao_menu == 1:
                    self.estado = EstadoJogo.CONTROLES
                elif self.opcao_menu == 2:
                    return False

        # Tela de Controles
        elif self.estado == EstadoJogo.CONTROLES:
            if (self.entrada.tecla_apenas_pressionada(pygame.K_RETURN)
                    or self.entrada.tecla_apenas_pressionada(pygame.K_ESCAPE)
                    or self.entrada.tecla_apenas_pressionada(pygame.K_SPACE)):
                self.estado = EstadoJogo.MENU_PRINCIPAL

        # Durante o Jogo
        elif self.estado == EstadoJogo.JOGANDO:
            if self.entrada.toggle_debug:
                self.ui.alternar_debug()

            if self.entrada.toggle_pausa:
                self.estado = EstadoJogo.PAUSADO

            if self.entrada.reiniciar:
                self.iniciar_novo_jogo()

        # Pausa
        elif self.estado == EstadoJogo.PAUSADO:
            if self.entrada.toggle_pausa:
                self.estado = EstadoJogo.JOGANDO
            elif self.entrada.reiniciar:
                self.iniciar_novo_jogo()

        # Vitória ou Game Over
        elif self.estado in (EstadoJogo.VITORIA, EstadoJogo.GAME_OVER):
            if (self.entrada.tecla_apenas_pressionada(pygame.K_RETURN)
                    or self.entrada.tecla_apenas_pressionada(pygame.K_r)):
                self.iniciar_novo_jogo()
            elif self.entrada.tecla_apenas_pressionada(pygame.K_ESCAPE):
                self.estado = EstadoJogo.MENU_PRINCIPAL

        return True

    def _atualizar_fisica(self, dt: float) -> None:
        """Executa um sub-passo de física constante a 60 Hz."""
        if self.estado != EstadoJogo.JOGANDO:
            return

        if self.heroi is None or self.nivel is None:
            return

        self.tempo_fase += dt

        # Dispara som de pulo caso acabe de saltar
        if self.heroi.no_chao and self.entrada.pulo_apenas_pressionado:
            self.audio.tocar_efeito("pulo")

        # 1. Física e movimentação do protagonista
        novas_particulas = self.heroi.atualizar_fisica(dt, self.entrada, self.nivel.mapa)
        for px, py, pvx, pvy in novas_particulas:
            self.sistema_particulas.emitir_poeira(px, py, pvx, pvy, 2)

        # 2. Atualização das entidades e perigos do nível
        venceu = self.nivel.atualizar(dt, self.heroi, self.sistema_particulas)
        self.sistema_particulas.atualizar(dt)

        # Som de coleta de anel
        if self.heroi.aneis > self._qtd_aneis_anterior:
            self.audio.tocar_efeito("anel")
        self._qtd_aneis_anterior = self.heroi.aneis

        # 3. Atualização da Câmera dinâmica
        self.camera.atualizar(self.heroi.x, self.heroi.y, self.heroi.vx, dt)

        # 4. Condições de Fim de Jogo
        if venceu:
            self.tempo_final = self.tempo_fase
            self.aneis_finais = self.heroi.aneis
            self.estado = EstadoJogo.VITORIA
        elif not self.heroi.esta_vivo:
            self.audio.parar_musica()
            self.audio.tocar_efeito("game_over")
            self.estado = EstadoJogo.GAME_OVER

    def _renderizar(self, alfa: float) -> None:
        """Renderiza todo o universo do jogo na tela via matrizes e primitivas gráficas."""
        if self.estado == EstadoJogo.MENU_PRINCIPAL:
            self.ui.desenhar_menu_principal(self.opcao_menu)
            if pygame.display.get_surface() is not None:
                pygame.display.flip()
            return

        if self.estado == EstadoJogo.CONTROLES:
            self.ui.desenhar_tela_controles()
            if pygame.display.get_surface() is not None:
                pygame.display.flip()
            return

        if self.nivel is None or self.heroi is None:
            return

        # 1. Limpa tela com a cor atmosférica
        self.tela.fill(config.COR_FUNDO)

        # 2. Desenho do Parallax de Fundo Multicamadas (R2 e R3)
        self.nivel.desenhar_parallax(self.renderizador, self.camera.x, self.camera.y)

        # 3. Matriz de Visão V da Câmera interpolada para o frame atual
        m_visao = self.camera.obter_matriz_visao(alfa)

        # 4. Terreno e Rampas (polígonos e heightmaps transformados)
        self.nivel.desenhar_terreno(self.renderizador, m_visao)

        # 5. Itens e Inimigos
        self.nivel.desenhar_itens_e_inimigos(self.renderizador, m_visao, alfa)

        # 6. Partículas dinâmicas
        self.sistema_particulas.desenhar(self.renderizador, m_visao)

        # 7. Protagonista Aero
        self.heroi.desenhar(self.renderizador, m_visao, alfa)

        # 8. HUD Vetorial Permanente (R7)
        self.ui.desenhar_hud(
            aneis=self.heroi.aneis,
            vidas=self.heroi.vidas,
            tempo_fase=self.tempo_fase,
            velocidade_x=self.heroi.vx
        )

        # 9. Modo Debug F1 (caixas de colisão e eixos das matrizes)
        self.ui.desenhar_debug(self.heroi, self.nivel, self.camera, self.loop.fps_real)

        # 10. Telas de sobreposição (Pausa, Vitória, Game Over)
        if self.estado == EstadoJogo.PAUSADO:
            self.ui.desenhar_pausa()
        elif self.estado == EstadoJogo.VITORIA:
            self.ui.desenhar_vitoria(self.tempo_final, self.aneis_finais)
        elif self.estado == EstadoJogo.GAME_OVER:
            self.ui.desenhar_game_over()

        if pygame.display.get_surface() is not None:
            pygame.display.flip()
