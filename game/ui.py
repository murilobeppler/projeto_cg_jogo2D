"""
game/ui.py - Interface do Usuário (HUD), Telas de Menu e Modo Debug F1.

Cumpre os requisitos R6 (interação em tempo real) e R7 (desenho permanente por primitivas):
  - HUD desenhado com formas vetoriais: mostrador de anéis, cronômetro (mm:ss:cc), vidas e tacômetro de velocidade.
  - Modo Debug (F1): renderiza caixas AABB, círculos de colisão e os eixos locais (X/Y) das matrizes de modelo.
  - Telas completas: Menu Principal, Menu de Pausa, Vitória (com ranking) e Game Over.
"""

from __future__ import annotations
import math
import pygame
import numpy as np

import config
from core.matrix import matriz_modelo
from core.collision import Circulo
from core.renderer import RenderizadorMatricial


class InterfaceUsuario:
    """Gerencia toda a interface gráfica, HUD e telas de transição."""

    def __init__(self, tela: pygame.Surface):
        self.tela = tela
        self.renderizador = RenderizadorMatricial(tela)
        self.fonte_grande = pygame.font.SysFont("Arial", 36, bold=True)
        self.fonte_media = pygame.font.SysFont("Arial", 22, bold=True)
        self.fonte_pequena = pygame.font.SysFont("Consolas", 15)

        self.modo_debug = False

        # Ícone de anel vetorial para o HUD
        angulos = np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False)
        self.vertices_anel_hud = np.column_stack([8.0 * np.cos(angulos), 8.0 * np.sin(angulos)])

    def alternar_debug(self) -> None:
        self.modo_debug = not self.modo_debug

    def desenhar_hud(self, aneis: int, vidas: int, tempo_fase: float, velocidade_x: float) -> None:
        """Desenha o HUD superior permanentemente por meio de primitivas gráficas e texto."""
        # 1. Painel de fundo semitransparente no canto superior esquerdo
        painel_fundo = pygame.Surface((240, 110), pygame.SRCALPHA)
        painel_fundo.fill((15, 20, 30, 210))
        self.tela.blit(painel_fundo, (16, 16))
        pygame.draw.rect(self.tela, (80, 120, 160), (16, 16, 240, 110), 2)

        # 2. Ícone do Anel vetorial no HUD
        m_identidade = np.eye(3)
        m_anel_hud = matriz_modelo(36.0, 40.0)
        self.renderizador.desenhar_poligono(
            self.vertices_anel_hud, m_anel_hud, m_identidade,
            config.COR_ANEL, config.COR_ANEL_BORDA, 2
        )
        texto_aneis = self.fonte_media.render(f"ANÉIS:  {aneis:02d}", True, config.COR_TEXTO)
        self.tela.blit(texto_aneis, (54, 28))

        # 3. Cronômetro de alta precisão (mm:ss:cc)
        minutos = int(tempo_fase // 60)
        segundos = int(tempo_fase % 60)
        centesimos = int((tempo_fase * 100) % 100)
        texto_tempo = self.fonte_media.render(f"TEMPO:  {minutos:02d}:{segundos:02d}:{centesimos:02d}", True, (240, 240, 180))
        self.tela.blit(texto_tempo, (30, 56))

        # 4. Contador de Vidas
        texto_vidas = self.fonte_media.render(f"VIDAS:  {vidas:02d}", True, (255, 120, 120))
        self.tela.blit(texto_vidas, (30, 84))

        # 5. Tacômetro / Barra de Velocidade (canto inferior esquerdo)
        self._desenhar_tacometro(velocidade_x)

    def _desenhar_tacometro(self, vx: float) -> None:
        """Barra dinâmica de medição de velocidade (momentum)."""
        x_bar = 20
        y_bar = config.ALTURA_TELA - 35
        largura_max = 200
        altura_bar = 14

        # Fundo da barra
        pygame.draw.rect(self.tela, (30, 35, 45), (x_bar, y_bar, largura_max, altura_bar))

        # Preenchimento proporcional
        frac = min(1.0, abs(vx) / config.VELOCIDADE_ABSOLUTA_MAX)
        largura_atual = int(largura_max * frac)

        # Cor muda de ciano para amarelo e vermelho conforme atinge supersônico
        if frac < 0.4:
            cor_bar = (0, 220, 255)
        elif frac < 0.75:
            cor_bar = (255, 220, 40)
        else:
            cor_bar = (255, 60, 60)

        if largura_atual > 0:
            pygame.draw.rect(self.tela, cor_bar, (x_bar, y_bar, largura_atual, altura_bar))

        pygame.draw.rect(self.tela, (200, 200, 210), (x_bar, y_bar, largura_max, altura_bar), 2)
        label_vel = self.fonte_pequena.render(f"VEL: {int(abs(vx))} px/s", True, (230, 230, 240))
        self.tela.blit(label_vel, (x_bar + largura_max + 10, y_bar - 2))

    def desenhar_debug(self, heroi, nivel, camera, fps: float) -> None:
        """
        Modo Debug (F1): Desenha caixas AABB, círculos e os EIXOS LOCAIS DAS MATRIZES
        de todas as entidades presentes na cena.
        """
        if not self.modo_debug:
            return

        m_visao = camera.obter_matriz_visao(1.0)

        # 1. Eixos locais e AABB do Herói
        m_heroi = heroi.obter_matriz_modelo(1.0)
        self.renderizador.desenhar_eixos_locais(m_heroi, m_visao, comprimento=32.0)
        self.renderizador.desenhar_aabb_debug(heroi.aabb, m_visao, cor=(255, 0, 80), largura=2)

        # Sensores de solo do herói (pontos em amarelo)
        tam = config.TAMANHO_TILE
        offset_s = config.LARGURA_HEROI * 0.38
        for sx in (heroi.x - offset_s, heroi.x + offset_s):
            col = int(math.floor(sx / tam))
            lin = int(math.floor((heroi.y + 2.0) / tam))
            self.renderizador.desenhar_circulo_debug(
                Circulo(sx, heroi.y, 3.0), m_visao, cor=(255, 255, 0), largura=2
            )

        # 2. Eixos e AABBs dos Inimigos
        for it in nivel.inimigos_terrestres:
            if it.vivo:
                self.renderizador.desenhar_aabb_debug(it.aabb, m_visao, cor=(255, 50, 50))
                self.renderizador.desenhar_eixos_locais(it.obter_matriz_modelo(), m_visao, comprimento=18.0)

        for iv in nivel.inimigos_voadores:
            if iv.vivo:
                self.renderizador.desenhar_aabb_debug(iv.aabb, m_visao, cor=(200, 50, 255))
                self.renderizador.desenhar_eixos_locais(iv.obter_matriz_modelo(), m_visao, comprimento=18.0)

        # 3. Anéis (círculos de colisão)
        for a in nivel.aneis:
            self.renderizador.desenhar_circulo_debug(a.circulo, m_visao, cor=(255, 215, 0))

        # 4. Molas e Espinhos
        for m in nivel.molas:
            self.renderizador.desenhar_aabb_debug(m.aabb, m_visao, cor=(0, 255, 200))

        for esp in nivel.espinhos:
            self.renderizador.desenhar_aabb_debug(esp.aabb, m_visao, cor=(255, 40, 40))

        # 5. Painel de Telemetria no canto superior direito
        linhas_debug = [
            f"[DEBUG F1 ATIVADO]",
            f"FPS: {fps:.1f}",
            f"Pos: ({heroi.x:.1f}, {heroi.y:.1f})",
            f"Vel: (vx={heroi.vx:.1f}, vy={heroi.vy:.1f})",
            f"Chão: {heroi.no_chao} | Rolando: {heroi.rolando}",
            f"Ângulo Chão: {math.degrees(heroi.angulo_rampa):.1f}°",
            f"Ângulo Corpo: {math.degrees(heroi.angulo_corpo):.1f}°",
            f"Escala M: ({heroi.escala_x:.2f}, {heroi.escala_y:.2f})",
            f"Câmera: ({camera.x:.1f}, {camera.y:.1f})",
        ]

        painel_debug = pygame.Surface((280, len(linhas_debug) * 20 + 16), pygame.SRCALPHA)
        painel_debug.fill((10, 10, 15, 220))
        x_deb = config.LARGURA_TELA - 296
        y_deb = 16
        self.tela.blit(painel_debug, (x_deb, y_deb))
        pygame.draw.rect(self.tela, (0, 255, 120), (x_deb, y_deb, 280, len(linhas_debug) * 20 + 16), 1)

        for i, texto in enumerate(linhas_debug):
            cor = (0, 255, 120) if i == 0 else (220, 220, 230)
            surf_t = self.fonte_pequena.render(texto, True, cor)
            self.tela.blit(surf_t, (x_deb + 10, y_deb + 8 + i * 20))

    def desenhar_menu_principal(self, opcao_selecionada: int) -> None:
        """Renderiza a tela de título com visual geométrico e opções interativas."""
        self.tela.fill((18, 22, 32))

        # Título principal
        surf_titulo = self.fonte_grande.render("AERO: KINETIC VECTOR", True, (0, 220, 255))
        rect_titulo = surf_titulo.get_rect(center=(config.LARGURA_TELA // 2, 140))
        self.tela.blit(surf_titulo, rect_titulo)

        surf_sub = self.fonte_media.render("Plataforma 2D de Alta Velocidade baseada em Momentum", True, (180, 200, 220))
        rect_sub = surf_sub.get_rect(center=(config.LARGURA_TELA // 2, 190))
        self.tela.blit(surf_sub, rect_sub)

        # Opções
        opcoes = ["INICIAR JOGO", "CONTROLES", "SAIR"]
        for i, op in enumerate(opcoes):
            selecionado = (i == opcao_selecionada)
            cor = (255, 230, 40) if selecionado else (180, 185, 200)
            prefixo = "> " if selecionado else "  "
            surf_op = self.fonte_media.render(f"{prefixo}{op}", True, cor)
            rect_op = surf_op.get_rect(center=(config.LARGURA_TELA // 2, 280 + i * 45))
            self.tela.blit(surf_op, rect_op)

        # Instrução
        instrucao = self.fonte_pequena.render("Use as Setas (CIMA/BAIXO) para selecionar e ENTER/ESPAÇO para confirmar", True, (120, 130, 150))
        rect_inst = instrucao.get_rect(center=(config.LARGURA_TELA // 2, config.ALTURA_TELA - 40))
        self.tela.blit(instrucao, rect_inst)

    def desenhar_tela_controles(self) -> None:
        """Exibe a tela explicativa dos controles do jogo."""
        self.tela.fill((16, 20, 30))

        surf_tit = self.fonte_grande.render("CONTROLES DE AERO", True, (0, 220, 255))
        self.tela.blit(surf_tit, surf_tit.get_rect(center=(config.LARGURA_TELA // 2, 80)))

        controles = [
            ("Setas Esquerda / Direita ou A / D", "Mover com momentum gradual e inércia"),
            ("Seta Baixo ou S", "Agachar ou Rolar em alta velocidade (reduz atrito)"),
            ("Espaço ou Z", "Pulo de altura variável (segure para pular mais alto)"),
            ("F1", "Alternar Modo Debug (visualiza matrizes e colisões)"),
            ("Esc ou P", "Pausar o jogo"),
            ("R", "Reiniciar a partir do último checkpoint"),
        ]

        for i, (tecla, desc) in enumerate(controles):
            y = 150 + i * 42
            surf_tec = self.fonte_media.render(tecla, True, (255, 220, 50))
            self.tela.blit(surf_tec, (140, y))
            surf_desc = self.fonte_pequena.render(desc, True, (210, 215, 225))
            self.tela.blit(surf_desc, (140, y + 22))

        inst = self.fonte_media.render("Pressione ENTER ou ESC para voltar", True, (140, 200, 255))
        self.tela.blit(inst, inst.get_rect(center=(config.LARGURA_TELA // 2, config.ALTURA_TELA - 50)))

    def desenhar_pausa(self) -> None:
        """Sobreposição de pausa com efeito escurecido."""
        overlay = pygame.Surface((config.LARGURA_TELA, config.ALTURA_TELA), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 160))
        self.tela.blit(overlay, (0, 0))

        surf_pausa = self.fonte_grande.render("JOGO PAUSADO", True, (255, 255, 255))
        rect_pausa = surf_pausa.get_rect(center=(config.LARGURA_TELA // 2, 220))
        self.tela.blit(surf_pausa, rect_pausa)

        inst = self.fonte_pequena.render("Pressione P ou ESC para continuar | R para reiniciar", True, (200, 210, 220))
        rect_inst = inst.get_rect(center=(config.LARGURA_TELA // 2, 270))
        self.tela.blit(inst, rect_inst)

    def desenhar_vitoria(self, tempo_final: float, aneis: int) -> None:
        """Tela de vitória ao cruzar o portal com cálculo de ranking."""
        overlay = pygame.Surface((config.LARGURA_TELA, config.ALTURA_TELA), pygame.SRCALPHA)
        overlay.fill((10, 25, 40, 220))
        self.tela.blit(overlay, (0, 0))

        surf_vit = self.fonte_grande.render("FASE CONCLUÍDA!", True, (0, 255, 180))
        self.tela.blit(surf_vit, surf_vit.get_rect(center=(config.LARGURA_TELA // 2, 120)))

        minutos = int(tempo_final // 60)
        segundos = int(tempo_final % 60)
        cents = int((tempo_final * 100) % 100)

        # Cálculo do Ranking
        if tempo_final < 45.0 and aneis >= 20:
            rank = "S (SUPERSÔNICO)"
            cor_rank = (255, 215, 0)
        elif tempo_final < 65.0:
            rank = "A (EXCELENTE)"
            cor_rank = (0, 220, 255)
        elif tempo_final < 90.0:
            rank = "B (BOM)"
            cor_rank = (120, 240, 120)
        else:
            rank = "C (COMPLETO)"
            cor_rank = (200, 200, 210)

        linhas_resultado = [
            f"Tempo Final: {minutos:02d}:{segundos:02d}:{cents:02d}",
            f"Anéis Coletados: {aneis}",
            f"Classificação: {rank}"
        ]

        for i, l in enumerate(linhas_resultado):
            cor = cor_rank if "Classificação" in l else (230, 235, 245)
            surf_l = self.fonte_media.render(l, True, cor)
            self.tela.blit(surf_l, surf_l.get_rect(center=(config.LARGURA_TELA // 2, 200 + i * 40)))

        inst = self.fonte_pequena.render("Pressione ENTER para jogar novamente | ESC para o menu", True, (160, 200, 230))
        self.tela.blit(inst, inst.get_rect(center=(config.LARGURA_TELA // 2, 380)))

    def desenhar_game_over(self) -> None:
        """Tela de derrota após esgotamento de vidas."""
        overlay = pygame.Surface((config.LARGURA_TELA, config.ALTURA_TELA), pygame.SRCALPHA)
        overlay.fill((40, 10, 15, 230))
        self.tela.blit(overlay, (0, 0))

        surf_go = self.fonte_grande.render("GAME OVER", True, (255, 50, 60))
        self.tela.blit(surf_go, surf_go.get_rect(center=(config.LARGURA_TELA // 2, 200)))

        inst = self.fonte_media.render("Pressione R para tentar novamente | ESC para o menu", True, (230, 200, 200))
        self.tela.blit(inst, inst.get_rect(center=(config.LARGURA_TELA // 2, 270)))
