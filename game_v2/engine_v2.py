"""
game_v2/engine_v2.py - Orquestrador Principal da Versão 2 (10 Mapas, Mapa-Múndi, Tela Cheia e Créditos).

Recursos completos integrados:
  - Modo Tela Cheia (F11, Alt+Enter ou botão no Menu) com pygame.SCALED (preserva 960x540 + mouse).
  - Troca de música instantânea (M) e mudo (N) em qualquer tela, com aviso flutuante (toast).
  - Campanha de 10 mapas gerados automaticamente (data/levels_v2/level_01..10.json) + tecla G no mapa
    para gerar 10 novos mapas procedurais inéditos na hora!
  - Tela de Mapa de Fases (MAPA_MUNDO) onde o protagonista animado caminha entre os níveis 1 e 10.
  - Tela de Conclusão do Jogo + Mini-Créditos da Equipe de Devs ao concluir a Fase 10 (ou tecla C no mapa).
"""

from __future__ import annotations
from enum import Enum, auto
import json
import math
import os
import random
import pygame

import config
from core.loop import GameLoop
from core.input import GerenciadorEntrada
from core.renderer import RenderizadorMatricial
from game.camera import Camera
from game.particles import SistemaParticulas
from game_v2.assets_loader import BancoAssetsV2
from game_v2.audio_v2 import GerenciadorAudioV2
from game_v2.player_v2 import HeroiV2
from game_v2.level_v2 import NivelV2
from game_v2.map_generator import gerar_campanha_10_mapas, gerar_mapa_automatico, salvar_mapa_json
from game_v2.ui_v2 import InterfaceUsuarioV2, POSICOES_NOS_MAPA


class EstadoJogoV2(Enum):
    MENU_PRINCIPAL = auto()
    MAPA_MUNDO = auto()
    CONTROLES = auto()
    JOGANDO = auto()
    PAUSADO = auto()
    VITORIA = auto()
    CONCLUSAO_JOGO = auto()
    GAME_OVER = auto()


class MotorJogoV2:
    """Motor principal da Versão 2 com campanha de 10 fases, mapa interativo e tela cheia."""

    TOTAL_FASES = 10

    def __init__(self, tela: pygame.Surface, tela_cheia_inicial: bool = False):
        self.tela = tela
        self.tela_cheia = bool(tela_cheia_inicial)
        self.renderizador = RenderizadorMatricial(tela)
        self.entrada = GerenciadorEntrada()
        self.loop = GameLoop(passo_fixo=config.PASSO_FIXO, max_subpassos=config.MAX_SUBPASSOS_FRAME)

        self.assets = BancoAssetsV2()
        self.audio = GerenciadorAudioV2()
        self.ui = InterfaceUsuarioV2(tela, self.assets)

        self.estado = EstadoJogoV2.MENU_PRINCIPAL
        self.opcao_menu = 0

        # Campanha de 10 fases
        self.dir_mapas = os.path.join("data", "levels_v2")
        self.caminhos_fases: list[str] = []
        self.fases_info: list[dict] = []
        self._garantir_e_carregar_10_mapas()

        self.fase_atual = 1
        self.fases_concluidas: set[int] = set()
        self.melhores_tempos: dict[int, float] = {}
        self.pontos_campanha = 0
        self.aneis_campanha = 0
        self.tempo_campanha = 0.0

        # Avatar do Sonic passeando no Mapa de Fases
        self.avatar_x, self.avatar_y = POSICOES_NOS_MAPA[0]
        self.avatar_correndo = False
        self.avatar_dir = True

        # Gameplay
        self.camera = Camera(config.LARGURA_TELA, config.ALTURA_TELA)
        self.sistema_particulas = SistemaParticulas()
        self.nivel: NivelV2 | None = None
        self.heroi: HeroiV2 | None = None

        self.tempo_fase = 0.0
        self.tempo_final = 0.0
        self.aneis_finais = 0
        self.pontuacao_final = 0
        self.chefe_derrotado = False
        self.tempo_tela_conclusao = 0.0

        # Música inicial do menu (Overworld.wav)
        self.audio.tocar_faixa_por_nome("Overworld", loop=True)

    def _garantir_e_carregar_10_mapas(self) -> None:
        """Garante que os 10 mapas existam em data/levels_v2/ e lê seus metadados para o Mapa de Fases."""
        esperados = [os.path.join(self.dir_mapas, f"level_{i:02d}.json") for i in range(1, self.TOTAL_FASES + 1)]
        if not all(os.path.exists(p) for p in esperados):
            gerar_campanha_10_mapas(self.dir_mapas)

        self.caminhos_fases = esperados
        self.fases_info = []
        for caminho in self.caminhos_fases:
            with open(caminho, "r", encoding="utf-8") as f:
                self.fases_info.append(json.load(f))

    def regenerar_10_mapas_aleatorios(self) -> None:
        """Gera 10 novos mapas procedurais inéditos com sementes aleatórias e recarrega o mapa-múndi."""
        os.makedirs(self.dir_mapas, exist_ok=True)
        seed_base = random.randint(10000, 999999)
        for num in range(1, self.TOTAL_FASES + 1):
            dados = gerar_mapa_automatico(num, seed=seed_base + num * 73)
            salvar_mapa_json(dados, os.path.join(self.dir_mapas, f"level_{num:02d}.json"))
        self._garantir_e_carregar_10_mapas()
        self.ui.mostrar_toast("10 novos mapas gerados automaticamente!")

    def alternar_tela_cheia(self) -> bool:
        """Alterna entre janela 960x540 escalável e Tela Cheia (F11 / Alt+Enter)."""
        self.tela_cheia = not self.tela_cheia
        if pygame.display.get_surface() is not None:
            flags = pygame.SCALED | (pygame.FULLSCREEN if self.tela_cheia else 0)
            try:
                nova_tela = pygame.display.set_mode((config.LARGURA_TELA, config.ALTURA_TELA), flags)
            except pygame.error:
                # Fallback sem SCALED caso o driver de vídeo não suporte
                fallback_flags = pygame.FULLSCREEN if self.tela_cheia else 0
                nova_tela = pygame.display.set_mode((config.LARGURA_TELA, config.ALTURA_TELA), fallback_flags)
            self.tela = nova_tela
            self.renderizador = RenderizadorMatricial(nova_tela)
            self.ui.atualizar_superficie(nova_tela)

        self.ui.mostrar_toast("Tela Cheia ATIVADA [F11]" if self.tela_cheia else "Modo Janela [F11]")
        return self.tela_cheia

    def fase_esta_desbloqueada(self, numero_fase: int) -> bool:
        """Regra de progressão: Fase 1 começa livre; Fase N exige concluir a Fase N-1."""
        if numero_fase <= 1:
            return True
        if numero_fase > self.TOTAL_FASES:
            return False
        return (numero_fase - 1) in self.fases_concluidas

    @property
    def fase_max_desbloqueada(self) -> int:
        max_desb = 1
        for num in range(2, self.TOTAL_FASES + 1):
            if self.fase_esta_desbloqueada(num):
                max_desb = num
        return max_desb

    def abrir_mapa_mundo(self, fase_alvo: int | None = None) -> None:
        if fase_alvo is not None:
            alvo = max(1, min(self.TOTAL_FASES, fase_alvo))
            if self.fase_esta_desbloqueada(alvo):
                self.fase_atual = alvo
            else:
                self.fase_atual = self.fase_max_desbloqueada
        self.estado = EstadoJogoV2.MAPA_MUNDO
        self.audio.tocar_faixa_por_nome("Overworld", loop=True)

    def iniciar_fase(self, numero_fase: int | None = None) -> bool:
        """Carrega a fase escolhida (1 a 10) se desbloqueada e inicia o gameplay."""
        alvo = self.fase_atual if numero_fase is None else max(1, min(self.TOTAL_FASES, numero_fase))
        if not self.fase_esta_desbloqueada(alvo):
            self.audio.tocar_efeito("dano")
            self.ui.mostrar_toast(f"Fase {alvo:02d} bloqueada! Conclua a Fase {alvo - 1:02d} primeiro.")
            return False

        self.fase_atual = alvo
        caminho_nivel = self.caminhos_fases[self.fase_atual - 1]
        self.nivel = NivelV2(caminho_nivel, self.assets)
        self.camera.definir_limites(
            0.0,
            0.0,
            self.nivel.colunas * self.nivel.tamanho_tile,
            self.nivel.linhas * self.nivel.tamanho_tile,
        )

        self.heroi = HeroiV2(self.nivel.posicao_inicial[0], self.nivel.posicao_inicial[1])
        self.camera.reposicionar_imediatamente(self.heroi.x, self.heroi.y)

        self.sistema_particulas = SistemaParticulas()
        self.tempo_fase = 0.0
        self.estado = EstadoJogoV2.JOGANDO

        self.audio.tocar_faixa_por_nome(self.nivel.musica_padrao, loop=True)
        self.ui.mostrar_toast(f"Fase {self.fase_atual:02d}/10 — {self.nivel.nome}")
        return True

    # Compatibilidade direta com chamadas antigas
    def iniciar_novo_jogo(self) -> None:
        self.iniciar_fase(self.fase_atual)

    def executar(self) -> None:
        self.loop.iniciar()
        while self.loop.rodando:
            self.loop.processar_passo(
                funcao_eventos=self._processar_eventos,
                funcao_fisica=self._atualizar_fisica,
                funcao_render=self._renderizar,
                fps_limite=config.FPS_ALVO,
            )

    def _processar_eventos(self) -> bool:
        if not self.entrada.processar_eventos():
            return False

        # Atalhos globais (funcionam em TODAS as telas!)
        alt_segurado = (
            self.entrada.tecla_pressionada(pygame.K_LALT) or self.entrada.tecla_pressionada(pygame.K_RALT)
        )
        if self.entrada.tecla_apenas_pressionada(pygame.K_F11) or (
            alt_segurado and self.entrada.tecla_apenas_pressionada(pygame.K_RETURN)
        ):
            self.alternar_tela_cheia()
            return True

        if self.entrada.tecla_apenas_pressionada(pygame.K_m):
            nova = self.audio.proxima_faixa()
            self.audio.tocar_efeito("selecao")
            self.ui.mostrar_toast(f"Música: {nova}")
        elif self.entrada.tecla_apenas_pressionada(pygame.K_n):
            mudo = self.audio.alternar_mudo()
            self.ui.mostrar_toast("Áudio: MUDO [N]" if mudo else f"Áudio: ATIVADO ({self.audio.musica_atual_nome})")

        # ------------------------------------------------------------------
        # Menu Principal
        # ------------------------------------------------------------------
        if self.estado == EstadoJogoV2.MENU_PRINCIPAL:
            hover = self.ui.detectar_botao_menu_mouse(self.entrada.posicao_mouse)
            if hover is not None:
                self.opcao_menu = hover

            ativou = False
            if self.entrada.tecla_apenas_pressionada(pygame.K_UP) or self.entrada.tecla_apenas_pressionada(pygame.K_w):
                self.opcao_menu = (self.opcao_menu - 1) % 5
                self.audio.tocar_efeito("selecao")
            elif self.entrada.tecla_apenas_pressionada(pygame.K_DOWN) or self.entrada.tecla_apenas_pressionada(pygame.K_s):
                self.opcao_menu = (self.opcao_menu + 1) % 5
                self.audio.tocar_efeito("selecao")
            elif (
                self.entrada.tecla_apenas_pressionada(pygame.K_RETURN)
                or self.entrada.tecla_apenas_pressionada(pygame.K_SPACE)
            ):
                ativou = True
            elif self.entrada.mouse_apenas_clicado(1) and hover is not None:
                ativou = True

            if ativou:
                self.audio.tocar_efeito("selecao")
                if self.opcao_menu == 0:
                    self.abrir_mapa_mundo()
                elif self.opcao_menu == 1:
                    self.estado = EstadoJogoV2.CONTROLES
                elif self.opcao_menu == 2:
                    self.alternar_tela_cheia()
                elif self.opcao_menu == 3:
                    nova = self.audio.proxima_faixa()
                    self.ui.mostrar_toast(f"Música: {nova}")
                elif self.opcao_menu == 4:
                    return False

        # ------------------------------------------------------------------
        # Mapa de Fases (Bloqueio sequencial: cumpre Fase N-1 para ir à Fase N)
        # ------------------------------------------------------------------
        elif self.estado == EstadoJogoV2.MAPA_MUNDO:
            no_hover = self.ui.detectar_no_mapa_mouse(self.entrada.posicao_mouse)
            if no_hover is not None and self.entrada.mouse_apenas_clicado(1):
                fase_clicada = no_hover + 1
                if not self.fase_esta_desbloqueada(fase_clicada):
                    self.audio.tocar_efeito("dano")
                    self.ui.mostrar_toast(
                        f"Fase {fase_clicada:02d} bloqueada! Conclua a Fase {fase_clicada - 1:02d} primeiro."
                    )
                elif fase_clicada != self.fase_atual:
                    self.fase_atual = fase_clicada
                    self.audio.tocar_efeito("selecao")
                else:
                    self.audio.tocar_efeito("selecao")
                    self.iniciar_fase(self.fase_atual)

            if self.entrada.tecla_apenas_pressionada(pygame.K_RIGHT) or self.entrada.tecla_apenas_pressionada(pygame.K_d):
                if self.fase_atual < self.TOTAL_FASES:
                    proxima = self.fase_atual + 1
                    if self.fase_esta_desbloqueada(proxima):
                        self.fase_atual = proxima
                        self.avatar_dir = True
                        self.audio.tocar_efeito("selecao")
                    else:
                        self.audio.tocar_efeito("dano")
                        self.ui.mostrar_toast(
                            f"Conclua a Fase {self.fase_atual:02d} para desbloquear a Fase {proxima:02d}!"
                        )
            elif self.entrada.tecla_apenas_pressionada(pygame.K_LEFT) or self.entrada.tecla_apenas_pressionada(pygame.K_a):
                if self.fase_atual > 1:
                    self.fase_atual -= 1
                    self.avatar_dir = False
                    self.audio.tocar_efeito("selecao")
            elif (
                self.entrada.tecla_apenas_pressionada(pygame.K_RETURN)
                or self.entrada.tecla_apenas_pressionada(pygame.K_SPACE)
            ):
                self.audio.tocar_efeito("selecao")
                self.iniciar_fase(self.fase_atual)
            elif self.entrada.tecla_apenas_pressionada(pygame.K_g):
                self.audio.tocar_efeito("selecao")
                self.regenerar_10_mapas_aleatorios()
            elif self.entrada.tecla_apenas_pressionada(pygame.K_c):
                self.tempo_tela_conclusao = 0.0
                self.estado = EstadoJogoV2.CONCLUSAO_JOGO
                self.audio.tocar_faixa_por_nome("Overworld", loop=True)
            elif self.entrada.tecla_apenas_pressionada(pygame.K_ESCAPE):
                self.audio.tocar_efeito("selecao")
                self.estado = EstadoJogoV2.MENU_PRINCIPAL

        # ------------------------------------------------------------------
        # Controles
        # ------------------------------------------------------------------
        elif self.estado == EstadoJogoV2.CONTROLES:
            if (
                self.entrada.tecla_apenas_pressionada(pygame.K_RETURN)
                or self.entrada.tecla_apenas_pressionada(pygame.K_ESCAPE)
                or self.entrada.tecla_apenas_pressionada(pygame.K_SPACE)
                or self.entrada.mouse_apenas_clicado(1)
            ):
                self.audio.tocar_efeito("selecao")
                self.estado = EstadoJogoV2.MENU_PRINCIPAL

        # ------------------------------------------------------------------
        # Gameplay
        # ------------------------------------------------------------------
        elif self.estado == EstadoJogoV2.JOGANDO:
            if self.entrada.toggle_debug:
                self.ui.alternar_debug()
            if self.entrada.toggle_pausa:
                self.estado = EstadoJogoV2.PAUSADO
            if self.entrada.reiniciar:
                self.iniciar_fase(self.fase_atual)

        elif self.estado == EstadoJogoV2.PAUSADO:
            if self.entrada.toggle_pausa:
                self.estado = EstadoJogoV2.JOGANDO
            elif self.entrada.reiniciar:
                self.iniciar_fase(self.fase_atual)
            elif self.entrada.tecla_apenas_pressionada(pygame.K_TAB):
                self.abrir_mapa_mundo()

        # ------------------------------------------------------------------
        # Vitória da Fase (1..9 -> avança no Mapa até o Nível 10)
        # ------------------------------------------------------------------
        elif self.estado == EstadoJogoV2.VITORIA:
            if (
                self.entrada.tecla_apenas_pressionada(pygame.K_RETURN)
                or self.entrada.tecla_apenas_pressionada(pygame.K_SPACE)
            ):
                self.audio.tocar_efeito("selecao")
                if self.fase_atual < self.TOTAL_FASES:
                    self.abrir_mapa_mundo(self.fase_atual + 1)
                else:
                    self.tempo_tela_conclusao = 0.0
                    self.estado = EstadoJogoV2.CONCLUSAO_JOGO
            elif self.entrada.tecla_apenas_pressionada(pygame.K_r):
                self.iniciar_fase(self.fase_atual)
            elif self.entrada.tecla_apenas_pressionada(pygame.K_TAB):
                self.abrir_mapa_mundo(self.fase_atual)
            elif self.entrada.tecla_apenas_pressionada(pygame.K_ESCAPE):
                self.estado = EstadoJogoV2.MENU_PRINCIPAL
                self.audio.tocar_faixa_por_nome("Overworld", loop=True)

        # ------------------------------------------------------------------
        # Tela de Conclusão do Jogo + Mini-Créditos da Equipe
        # ------------------------------------------------------------------
        elif self.estado == EstadoJogoV2.CONCLUSAO_JOGO:
            if (
                self.entrada.tecla_apenas_pressionada(pygame.K_RETURN)
                or self.entrada.tecla_apenas_pressionada(pygame.K_SPACE)
            ):
                self.audio.tocar_efeito("selecao")
                self.abrir_mapa_mundo()
            elif self.entrada.tecla_apenas_pressionada(pygame.K_ESCAPE):
                self.audio.tocar_efeito("selecao")
                self.estado = EstadoJogoV2.MENU_PRINCIPAL
                self.audio.tocar_faixa_por_nome("Overworld", loop=True)

        # ------------------------------------------------------------------
        # Game Over
        # ------------------------------------------------------------------
        elif self.estado == EstadoJogoV2.GAME_OVER:
            if (
                self.entrada.tecla_apenas_pressionada(pygame.K_RETURN)
                or self.entrada.tecla_apenas_pressionada(pygame.K_r)
            ):
                self.iniciar_fase(self.fase_atual)
            elif self.entrada.tecla_apenas_pressionada(pygame.K_TAB):
                self.abrir_mapa_mundo()
            elif self.entrada.tecla_apenas_pressionada(pygame.K_ESCAPE):
                self.estado = EstadoJogoV2.MENU_PRINCIPAL
                self.audio.tocar_faixa_por_nome("Overworld", loop=True)

        return True

    def _atualizar_fisica(self, dt: float) -> None:
        self.ui.atualizar(dt)

        # Animação de caminhada do avatar do Sonic entre os nós do Mapa de Fases
        if self.estado == EstadoJogoV2.MAPA_MUNDO:
            alvo_x, alvo_y = POSICOES_NOS_MAPA[self.fase_atual - 1]
            dx = alvo_x - self.avatar_x
            dy = alvo_y - self.avatar_y
            dist = math.hypot(dx, dy)
            if dist > 3.0:
                self.avatar_correndo = True
                if abs(dx) > 1.0:
                    self.avatar_dir = dx > 0
                passo = min(dist, 340.0 * dt)
                self.avatar_x += (dx / dist) * passo
                self.avatar_y += (dy / dist) * passo
            else:
                self.avatar_x, self.avatar_y = alvo_x, alvo_y
                self.avatar_correndo = False
            return

        if self.estado == EstadoJogoV2.CONCLUSAO_JOGO:
            self.tempo_tela_conclusao += dt
            return

        if self.estado != EstadoJogoV2.JOGANDO:
            return
        if self.heroi is None or self.nivel is None:
            return

        self.tempo_fase += dt

        if self.heroi.no_chao and self.entrada.pulo_apenas_pressionado:
            self.audio.tocar_efeito("pulo")

        novas_particulas = self.heroi.atualizar_fisica(
            dt, self.entrada, self.nivel.mapa, self.nivel.plataformas_moveis
        )
        for px, py, pvx, pvy in novas_particulas:
            self.sistema_particulas.emitir_poeira(px, py, pvx, pvy, 2)

        venceu, eventos = self.nivel.atualizar(dt, self.heroi, self.sistema_particulas)
        self.sistema_particulas.atualizar(dt)

        for ev in eventos:
            if ev == "musica_chefe":
                self.audio.tocar_faixa_por_nome("Escape", loop=True)
                self.ui.mostrar_toast("Chefe Eggmobile! Derrote-o para liberar o portal!")
            elif ev == "chefe_derrotado":
                self.audio.tocar_efeito("checkpoint")
                self.ui.mostrar_toast("Chefe derrotado! Portal Arco-Íris LIBERADO!")
            elif ev == "portal_bloqueado":
                self.audio.tocar_efeito("dano")
                self.ui.mostrar_toast("Portal selado! Derrote o Chefe Eggmobile primeiro!")
            else:
                self.audio.tocar_efeito(ev)

        self.camera.atualizar(self.heroi.x, self.heroi.y, self.heroi.vx, dt)

        if venceu:
            self.tempo_final = self.tempo_fase
            self.aneis_finais = self.heroi.aneis
            self.pontuacao_final = self.heroi.pontuacao
            self.chefe_derrotado = bool(self.nivel.chefe and not self.nivel.chefe.vivo)

            # Registra progresso na campanha de 10 fases
            self.fases_concluidas.add(self.fase_atual)
            melhor_ant = self.melhores_tempos.get(self.fase_atual)
            if melhor_ant is None or self.tempo_final < melhor_ant:
                self.melhores_tempos[self.fase_atual] = self.tempo_final
            self.pontos_campanha += self.pontuacao_final + max(0, int((120.0 - self.tempo_final) * 15))
            self.aneis_campanha += self.aneis_finais
            self.tempo_campanha += self.tempo_final

            self.audio.tocar_efeito("selecao")

            # Ao concluir o Nível 10, exibe a Tela de Conclusão do Jogo + Mini-Créditos!
            if self.fase_atual >= self.TOTAL_FASES:
                self.tempo_tela_conclusao = 0.0
                self.estado = EstadoJogoV2.CONCLUSAO_JOGO
                self.audio.tocar_faixa_por_nome("Overworld", loop=True)
            else:
                self.estado = EstadoJogoV2.VITORIA

        elif not self.heroi.esta_vivo:
            self.audio.parar_musica()
            self.audio.tocar_efeito("game_over_8bit")
            self.estado = EstadoJogoV2.GAME_OVER

    def _renderizar(self, alfa: float) -> None:
        if self.estado == EstadoJogoV2.MENU_PRINCIPAL:
            self.ui.desenhar_menu_principal(self.opcao_menu, self.audio.musica_atual_nome, self.tela_cheia)
            if pygame.display.get_surface() is not None:
                pygame.display.flip()
            return

        if self.estado == EstadoJogoV2.MAPA_MUNDO:
            self.ui.desenhar_mapa_mundo(
                fases_info=self.fases_info,
                fase_selecionada=self.fase_atual,
                fases_concluidas=self.fases_concluidas,
                melhores_tempos=self.melhores_tempos,
                avatar_x=self.avatar_x,
                avatar_y=self.avatar_y,
                avatar_correndo=self.avatar_correndo,
                avatar_dir=self.avatar_dir,
                nome_musica=self.audio.musica_atual_nome,
            )
            if pygame.display.get_surface() is not None:
                pygame.display.flip()
            return

        if self.estado == EstadoJogoV2.CONTROLES:
            self.ui.desenhar_tela_controles()
            if pygame.display.get_surface() is not None:
                pygame.display.flip()
            return

        if self.estado == EstadoJogoV2.CONCLUSAO_JOGO:
            self.ui.desenhar_conclusao_jogo(
                fases_concluidas=len(self.fases_concluidas),
                pontos_totais=self.pontos_campanha,
                aneis_totais=self.aneis_campanha,
                tempo_total=self.tempo_campanha,
                tempo_na_tela=self.tempo_tela_conclusao,
            )
            if pygame.display.get_surface() is not None:
                pygame.display.flip()
            return

        if self.nivel is None or self.heroi is None:
            return

        self.nivel.desenhar_parallax(self.renderizador, self.camera.x, self.camera.y)
        m_visao = self.camera.obter_matriz_visao(alfa)
        self.nivel.desenhar_terreno_e_decoracoes(self.renderizador, m_visao, self.camera.x)
        self.nivel.desenhar_entidades(self.renderizador, m_visao, alfa)
        self.sistema_particulas.desenhar(self.renderizador, m_visao)
        self.heroi.desenhar(self.renderizador, m_visao, self.assets, alfa)

        chefe_status = None
        if self.nivel.chefe is not None:
            chefe_status = (self.nivel.chefe.vida, self.nivel.chefe.vida_max, self.nivel.chefe.vivo)

        self.ui.desenhar_hud(
            numero_fase=self.nivel.numero,
            nome_fase=self.nivel.nome,
            aneis=self.heroi.aneis,
            pontuacao=self.heroi.pontuacao,
            vidas=self.heroi.vidas,
            tempo_fase=self.tempo_fase,
            velocidade_x=self.heroi.vx,
            nome_musica=self.audio.musica_atual_nome,
            mudo=self.audio.mudo,
            chefe_status=chefe_status,
        )
        self.ui.desenhar_debug(self.heroi, self.nivel, self.camera, self.loop.fps_real)

        if self.estado == EstadoJogoV2.PAUSADO:
            self.ui.desenhar_pausa()
        elif self.estado == EstadoJogoV2.VITORIA:
            self.ui.desenhar_vitoria(
                self.nivel.numero,
                self.nivel.nome,
                self.tempo_final,
                self.aneis_finais,
                self.pontuacao_final,
                self.chefe_derrotado,
            )
        elif self.estado == EstadoJogoV2.GAME_OVER:
            self.ui.desenhar_game_over()

        if pygame.display.get_surface() is not None:
            pygame.display.flip()
