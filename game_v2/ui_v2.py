"""
game_v2/ui_v2.py - Telas Animadas, Mapa de Fases (1-10), Conclusão/Créditos, HUD (R7) e Debug (F1).

Destaques visuais e conformidade com R2, R3, R4, R6 e R7:
  - Menu Principal com fundo Green Hill, title.png/title2.png, botão Tela Cheia e Música (Mouse + Teclado).
  - Tela de Mapa de Fases (Overworld 1 a 10): trilha cênica ligando os 10 níveis com Sonic animado
    caminhando de fase em fase via matriz 3x3 M = T · R · S, card de informações e clique com mouse.
  - HUD permanente em primitivas (R7) com indicador de Fase X/10, anel giratório, pontos, tempo,
    vidas, música atual, tacômetro e notificações flutuantes (toast) para F11 / M / G.
  - Tela de Conclusão do Jogo (após Fase 10) com resumo da campanha + Mini-Créditos da Equipe de Devs.
  - Modo Debug (F1) exibindo caixas AABB, círculos, sensores de solo e eixos locais X/Y.
"""

from __future__ import annotations
import math
import numpy as np
import pygame

import config
from core.matrix import matriz_modelo, matriz_visao, aplicar
from core.collision import AABB, Circulo
from core.renderer import RenderizadorMatricial
from game_v2.assets_loader import BancoAssetsV2, desenhar_sprite_matricial


def ponto_em_aabb(px: float, py: float, caixa: AABB) -> bool:
    """Teste próprio ponto-em-AABB para botões de mouse nos menus (sem Rect.collidepoint - R4)."""
    return caixa.x_min <= px <= caixa.x_max and caixa.y_min <= py <= caixa.y_max


# Coordenadas dos 10 nós de fase na tela do Mapa de Fases (960x540), formando uma trilha serpenteante
POSICOES_NOS_MAPA: list[tuple[float, float]] = [
    ( 92.0, 290.0),  # Fase 1
    (176.0, 215.0),  # Fase 2
    (270.0, 275.0),  # Fase 3 (Chefe)
    (360.0, 188.0),  # Fase 4
    (452.0, 255.0),  # Fase 5
    (544.0, 175.0),  # Fase 6 (Chefe)
    (636.0, 258.0),  # Fase 7
    (724.0, 182.0),  # Fase 8 (Chefe)
    (808.0, 262.0),  # Fase 9 (Chefe)
    (882.0, 185.0),  # Fase 10 (Final)
]

# Mini-Créditos da Equipe de Devs (exibidos na Tela de Conclusão do Jogo)
MINI_CREDITOS_DEVS: list[tuple[str, str]] = [
    ("DIREÇÃO & MOTOR", "Murilo Beppler & Equipe CG"),
    ("MATRIZES 3x3 (R2/R3)", "Equipe de Computação Gráfica"),
    ("FÍSICA & COLISÕES (R4/R5)", "Equipe de Computação Gráfica"),
    ("GERADOR DE 10 MAPAS", "Sistema Procedural V2"),
    ("SPRITES, TILES & ÁUDIO", "Freesound (CC0) & Assets"),
    ("DISCIPLINA", "Computação Gráfica (2026)"),
]


class InterfaceUsuarioV2:
    """Gerencia todas as telas, mapa de fases, créditos, HUD e overlay de telemetria F1."""

    def __init__(self, tela: pygame.Surface, assets: BancoAssetsV2):
        self.tela = tela
        self.assets = assets
        self.renderizador = RenderizadorMatricial(tela)

        self.fonte_titulo = pygame.font.SysFont("Arial", 36, bold=True)
        self.fonte_grande = pygame.font.SysFont("Arial", 26, bold=True)
        self.fonte_media = pygame.font.SysFont("Arial", 19, bold=True)
        self.fonte_pequena = pygame.font.SysFont("Consolas", 15, bold=True)
        self.fonte_mini = pygame.font.SysFont("Consolas", 13)

        self.modo_debug = False
        self.tempo_ui = 0.0

        # Toast flutuante para feedback imediato (ex: troca de música M, tela cheia F11)
        self.toast_texto = ""
        self.toast_tempo = 0.0

        # Caixas AABB dos 5 botões do menu principal para clique de mouse (R6 + R4)
        self.botoes_menu_aabb: list[AABB] = []
        larg_btn = 350.0
        alt_btn = 34.0
        cx = config.LARGURA_TELA * 0.5
        for i in range(5):
            cy = 296.0 + i * 42.0
            self.botoes_menu_aabb.append(
                AABB(cx - larg_btn * 0.5, cy - alt_btn * 0.5, cx + larg_btn * 0.5, cy + alt_btn * 0.5)
            )

        # Geometrias vetoriais pré-calculadas para nós do mapa
        ang8 = np.linspace(0.0, 2.0 * math.pi, 12, endpoint=False)
        self.verts_no = np.column_stack([22.0 * np.cos(ang8), 22.0 * np.sin(ang8)])
        self.verts_halo_no = np.column_stack([29.0 * np.cos(ang8), 29.0 * np.sin(ang8)])

    def atualizar_superficie(self, nova_tela: pygame.Surface) -> None:
        """Atualiza a referência de superfície após alternar para tela cheia/janela."""
        self.tela = nova_tela
        self.renderizador = RenderizadorMatricial(nova_tela)

    def mostrar_toast(self, texto: str, duracao: float = 2.4) -> None:
        self.toast_texto = texto
        self.toast_tempo = float(duracao)

    def atualizar(self, dt: float) -> None:
        self.tempo_ui += dt
        if self.toast_tempo > 0.0:
            self.toast_tempo = max(0.0, self.toast_tempo - dt)

    def alternar_debug(self) -> None:
        self.modo_debug = not self.modo_debug

    def detectar_botao_menu_mouse(self, pos_mouse: tuple[int, int]) -> int | None:
        mx, my = float(pos_mouse[0]), float(pos_mouse[1])
        for idx, caixa in enumerate(self.botoes_menu_aabb):
            if ponto_em_aabb(mx, my, caixa):
                return idx
        return None

    def detectar_no_mapa_mouse(self, pos_mouse: tuple[int, int]) -> int | None:
        """Detecta se o cursor está sobre um dos 10 nós de fase (teste de distância circular - R4)."""
        mx, my = float(pos_mouse[0]), float(pos_mouse[1])
        for idx, (nx, ny) in enumerate(POSICOES_NOS_MAPA):
            if math.hypot(mx - nx, my - ny) <= 30.0:
                return idx
        return None

    def _desenhar_fundo_rolando(self, velocidade: float = 65.0) -> None:
        larg = config.LARGURA_TELA
        alt = config.ALTURA_TELA
        self.tela.fill((36, 132, 240))
        bg = self.assets.fundo_green_hill
        if bg is not None:
            bw, _ = bg.get_size()
            desloc = (self.tempo_ui * velocidade) % bw
            v_bg = matriz_visao(desloc, alt * 0.5, larg, alt)
            for idx in range(-1, 3):
                m_bg = matriz_modelo(idx * bw + bw * 0.5, alt * 0.5)
                pos = aplicar(v_bg @ m_bg, [0.0, 0.0])
                self.tela.blit(bg, bg.get_rect(center=(int(round(pos[0])), int(round(pos[1])))))

    def desenhar_toast(self, y_pos: int = 14) -> None:
        """Exibe aviso flutuante temporário (ex: troca de música ou tela cheia)."""
        if self.toast_tempo <= 0.0 or not self.toast_texto:
            return
        surf = self.fonte_pequena.render(self.toast_texto, True, (255, 240, 100))
        w = surf.get_width() + 28
        h = 30
        x = (config.LARGURA_TELA - w) // 2
        y = y_pos
        caixa = pygame.Surface((w, h), pygame.SRCALPHA)
        caixa.fill((12, 20, 42, 232))
        self.tela.blit(caixa, (x, y))
        pygame.draw.rect(self.tela, (255, 220, 50), (x, y, w, h), 2)
        self.tela.blit(surf, (x + 14, y + 6))

    # ------------------------------------------------------------------
    # Menu Principal com Fundo Green Hill + title.png / title2.png
    # ------------------------------------------------------------------
    def desenhar_menu_principal(self, opcao_selecionada: int, nome_musica: str, tela_cheia: bool) -> None:
        larg = config.LARGURA_TELA
        alt = config.ALTURA_TELA
        self._desenhar_fundo_rolando(70.0)

        nuvem = self.assets.props.get("nuvem")
        if nuvem is not None:
            nx = ((self.tempo_ui * 25.0) % (larg + 240)) - 120
            desenhar_sprite_matricial(self.tela, nuvem, matriz_modelo(nx, 74.0), np.eye(3))

        grad = pygame.Surface((larg, 272), pygame.SRCALPHA)
        grad.fill((10, 18, 36, 178))
        self.tela.blit(grad, (0, alt - 272))

        # Logotipo animado (title.png / title2.png pulsando via matriz M)
        if self.assets.title_frames:
            idx_title = int(self.tempo_ui * 2.5) % len(self.assets.title_frames)
            escala_logo = 0.90 + 0.03 * math.sin(self.tempo_ui * 3.2)
            bob_y = math.sin(self.tempo_ui * 2.4) * 5.0
            m_logo = matriz_modelo(larg * 0.5, 132.0 + bob_y, escala_x=escala_logo, escala_y=escala_logo)
            desenhar_sprite_matricial(self.tela, self.assets.title_frames[idx_title], m_logo, np.eye(3))

        opcoes = [
            "JOGAR — MAPA DE FASES (1 A 10)",
            "CONTROLES",
            f"TELA CHEIA: {'ATIVADA' if tela_cheia else 'JANELA'}  [F11]",
            f"MÚSICA: {nome_musica.upper()}  [M]",
            "SAIR",
        ]
        m_ident = np.eye(3)
        for i, texto in enumerate(opcoes):
            caixa = self.botoes_menu_aabb[i]
            sel = (i == opcao_selecionada)
            escala_btn = 1.04 if sel else 1.0
            m_btn = matriz_modelo(caixa.centro_x, caixa.centro_y, escala_x=escala_btn, escala_y=escala_btn)
            mw, mh = caixa.largura * 0.5, caixa.altura * 0.5
            verts = np.array([[-mw, -mh], [mw, -mh], [mw, mh], [-mw, mh]])
            cor_bg = (24, 90, 210) if sel else (18, 28, 52)
            cor_borda = (255, 225, 45) if sel else (90, 140, 210)
            self.renderizador.desenhar_poligono(verts, m_btn, m_ident, cor_bg, cor_borda, 2)

            cor_txt = (255, 240, 80) if sel else (230, 238, 250)
            surf_op = self.fonte_media.render(texto, True, cor_txt)
            self.tela.blit(surf_op, surf_op.get_rect(center=(int(caixa.centro_x), int(caixa.centro_y))))

            if sel and self.assets.anel_frames:
                idx_a = int(self.tempo_ui * 12.0) % len(self.assets.anel_frames)
                desenhar_sprite_matricial(
                    self.tela, self.assets.anel_frames[idx_a], matriz_modelo(caixa.x_min - 24.0, caixa.centro_y), m_ident
                )

        rodape = self.fonte_mini.render(
            "Setas/Mouse: Selecionar  |  Enter/Clique: Confirmar  |  M: Música  |  F11: Tela Cheia",
            True, (220, 232, 250)
        )
        self.tela.blit(rodape, rodape.get_rect(center=(larg // 2, alt - 16)))
        self.desenhar_toast()

    # ------------------------------------------------------------------
    # Tela de Mapa de Fases (Passeando da Fase 1 até a Fase 10!)
    # ------------------------------------------------------------------
    def desenhar_mapa_mundo(
        self,
        fases_info: list[dict],
        fase_selecionada: int,
        fases_concluidas: set[int],
        melhores_tempos: dict[int, float],
        avatar_x: float,
        avatar_y: float,
        avatar_correndo: bool,
        avatar_dir: bool,
        nome_musica: str,
    ) -> None:
        larg = config.LARGURA_TELA
        alt = config.ALTURA_TELA
        self._desenhar_fundo_rolando(28.0)

        # Sobreposição estilizada de mapa tático
        veu = pygame.Surface((larg, alt), pygame.SRCALPHA)
        veu.fill((10, 20, 42, 138))
        self.tela.blit(veu, (0, 0))

        # Cabeçalho
        titulo = self.fonte_titulo.render("MAPA DA CAMPANHA — FASES 1 A 10", True, (255, 230, 60))
        self.tela.blit(titulo, titulo.get_rect(center=(larg // 2, 42)))

        progresso_txt = f"Progresso: {len(fases_concluidas)}/10 fases concluídas   |   BGM: {nome_musica} [M]"
        surf_prog = self.fonte_pequena.render(progresso_txt, True, (170, 230, 255))
        self.tela.blit(surf_prog, surf_prog.get_rect(center=(larg // 2, 74)))

        m_ident = np.eye(3)

        # 1. Trilha conectando os 10 nós (escura para trechos bloqueados, azul desbloqueados, dourada concluídos)
        self.renderizador.desenhar_polilinha(POSICOES_NOS_MAPA, m_ident, m_ident, (24, 32, 52), 10)
        self.renderizador.desenhar_polilinha(POSICOES_NOS_MAPA, m_ident, m_ident, (65, 76, 102), 4)

        for i in range(len(POSICOES_NOS_MAPA) - 1):
            prox_num = i + 2
            desbloqueada = (prox_num - 1) in fases_concluidas
            if (i + 1) in fases_concluidas:
                self.renderizador.desenhar_polilinha(
                    [POSICOES_NOS_MAPA[i], POSICOES_NOS_MAPA[i + 1]], m_ident, m_ident, (255, 220, 55), 5
                )
            elif desbloqueada:
                self.renderizador.desenhar_polilinha(
                    [POSICOES_NOS_MAPA[i], POSICOES_NOS_MAPA[i + 1]], m_ident, m_ident, (110, 185, 250), 4
                )

        # Geometria de mini-cadeado vetorial para nós bloqueados (R7)
        cad_corpo = np.array([[-6.0, 2.0], [6.0, 2.0], [6.0, 12.0], [-6.0, 12.0]])
        cad_alca = np.array([[-4.0, 2.0], [-4.0, -4.0], [4.0, -4.0], [4.0, 2.0]])

        # 2. Nós das 10 fases
        for idx, (nx, ny) in enumerate(POSICOES_NOS_MAPA):
            num = idx + 1
            info = fases_info[idx] if idx < len(fases_info) else {}
            selecionada = (num == fase_selecionada)
            concluida = (num in fases_concluidas)
            desbloqueada = (num == 1) or ((num - 1) in fases_concluidas)
            tem_chefe = bool(info.get("chefe"))

            # Halo pulsante na fase atual selecionada (escala via matriz M)
            if selecionada:
                pulso = 1.0 + 0.14 * math.sin(self.tempo_ui * 6.0)
                m_halo = matriz_modelo(nx, ny, angulo_rad=self.tempo_ui * 1.5, escala_x=pulso, escala_y=pulso)
                self.renderizador.desenhar_polilinha(self.verts_halo_no, m_halo, m_ident, (255, 235, 65), 3, fechada=True)

            escala_no = 1.15 if selecionada else 1.0
            m_no = matriz_modelo(nx, ny, escala_x=escala_no, escala_y=escala_no)

            if not desbloqueada:
                cor_no = (42, 48, 66)
                cor_borda = (95, 105, 130)
            elif concluida:
                cor_no = (40, 185, 95)
                cor_borda = (255, 235, 80)
            elif num == 10:
                cor_no = (175, 45, 195)
                cor_borda = (255, 225, 60)
            elif tem_chefe:
                cor_no = (205, 50, 65)
                cor_borda = (255, 190, 90)
            else:
                cor_no = (36, 108, 225)
                cor_borda = (210, 235, 255)

            self.renderizador.desenhar_poligono(self.verts_no, m_no, m_ident, cor_no, cor_borda, 2)

            # Número da fase dentro do nó
            cor_num = (135, 145, 168) if not desbloqueada else (255, 255, 255)
            s_num = self.fonte_media.render(f"{num}", True, cor_num)
            self.tela.blit(s_num, s_num.get_rect(center=(int(nx), int(ny))))

            # Mini-cadeado no canto superior do nó quando bloqueado
            if not desbloqueada:
                m_cad = matriz_modelo(nx + 16.0, ny - 16.0)
                self.renderizador.desenhar_polilinha(cad_alca, m_cad, m_ident, (190, 200, 220), 2)
                self.renderizador.desenhar_poligono(cad_corpo, m_cad, m_ident, (140, 150, 175), (220, 230, 245), 1)
                tag = self.fonte_mini.render("BLOQ.", True, (145, 155, 180))
                self.tela.blit(tag, tag.get_rect(center=(int(nx), int(ny) + 32)))
            elif concluida:
                tag = self.fonte_mini.render("OK", True, (110, 255, 145))
                self.tela.blit(tag, tag.get_rect(center=(int(nx), int(ny) + 32)))
            elif num == 10:
                tag = self.fonte_mini.render("FINAL", True, (255, 220, 80))
                self.tela.blit(tag, tag.get_rect(center=(int(nx), int(ny) + 32)))
            elif tem_chefe:
                tag = self.fonte_mini.render("CHEFE", True, (255, 130, 130))
                self.tela.blit(tag, tag.get_rect(center=(int(nx), int(ny) + 32)))

        # Portal Arco-Íris miniaturizado brilhando sobre o Nó 10
        if self.assets.portal_rainbow is not None:
            nx10, ny10 = POSICOES_NOS_MAPA[9]
            m_p10 = matriz_modelo(nx10, ny10 - 44.0, angulo_rad=self.tempo_ui * 1.8, escala_x=0.38, escala_y=0.38)
            desenhar_sprite_matricial(self.tela, self.assets.portal_rainbow, m_p10, m_ident)

        # 3. Avatar animado do protagonista passeando pela trilha (M = T · R · S)!
        anim_key = "run" if avatar_correndo else "idle"
        frames_av = self.assets.heroi_animacoes.get(anim_key) or self.assets.heroi_animacoes.get("idle")
        if frames_av:
            vel_anim = 12.0 if avatar_correndo else 3.5
            idx_av = int(self.tempo_ui * vel_anim) % len(frames_av)
            sx_av = 1.0 if avatar_dir else -1.0
            bob = abs(math.sin(self.tempo_ui * 10.0)) * -4.0 if avatar_correndo else math.sin(self.tempo_ui * 3.0) * 2.0
            m_av = matriz_modelo(avatar_x, avatar_y - 38.0 + bob, escala_x=sx_av, escala_y=1.0)
            desenhar_sprite_matricial(self.tela, frames_av[idx_av], m_av, m_ident)

        # 4. Card inferior com os detalhes da fase selecionada
        info_sel = fases_info[fase_selecionada - 1] if 1 <= fase_selecionada <= len(fases_info) else {}
        card_x, card_y, card_w, card_h = 56, 344, larg - 112, 146
        card_surf = pygame.Surface((card_w, card_h), pygame.SRCALPHA)
        card_surf.fill((12, 22, 44, 228))
        self.tela.blit(card_surf, (card_x, card_y))
        pygame.draw.rect(self.tela, (255, 220, 50), (card_x, card_y, card_w, card_h), 2)

        nome_fase = info_sel.get("nome", f"Fase {fase_selecionada}")
        subtitulo = info_sel.get("subtitulo", "")
        dif = int(info_sel.get("dificuldade", 1))
        musica_fase = info_sel.get("musica_padrao", "Green Hill")
        tem_chefe = bool(info_sel.get("chefe"))
        qtd_aneis = len(info_sel.get("aneis", []))

        self.tela.blit(
            self.fonte_grande.render(f"FASE {fase_selecionada:02d} / 10 — {nome_fase}", True, (255, 235, 70)),
            (card_x + 22, card_y + 14),
        )
        s_sub = self.fonte_media.render(f"{subtitulo}   |   Dificuldade:", True, (180, 228, 255))
        self.tela.blit(s_sub, (card_x + 22, card_y + 48))

        # Desenha 5 estrelas vetoriais de dificuldade via matriz M (sem depender de glifo Unicode!)
        verts_estrela = []
        for k in range(10):
            ang = -math.pi * 0.5 + k * (math.pi / 5.0)
            raio = 8.0 if k % 2 == 0 else 3.5
            verts_estrela.append([raio * math.cos(ang), raio * math.sin(ang)])
        verts_estrela_np = np.array(verts_estrela, dtype=np.float64)
        base_x_est = card_x + 22 + s_sub.get_width() + 16
        for s_idx in range(5):
            m_est = matriz_modelo(base_x_est + s_idx * 20.0, card_y + 59.0)
            cor_e = (255, 225, 45) if s_idx < dif else (55, 75, 110)
            self.renderizador.desenhar_poligono(verts_estrela_np, m_est, m_ident, cor_e, (255, 245, 170), 1)

        status = "CONCLUÍDA" if fase_selecionada in fases_concluidas else "PRONTA PARA JOGAR"
        melhor_t = melhores_tempos.get(fase_selecionada)
        txt_tempo = f"Melhor tempo: {melhor_t:.2f}s" if melhor_t is not None else "Sem recorde ainda"
        detalhes = (
            f"Anéis no mapa: {qtd_aneis}   |   Chefe Eggmobile: {'SIM' if tem_chefe else 'NÃO'}   |   "
            f"Trilha: {musica_fase}   |   {txt_tempo}"
        )
        self.tela.blit(self.fonte_mini.render(detalhes, True, (225, 232, 245)), (card_x + 22, card_y + 82))

        cor_st = (95, 245, 135) if fase_selecionada in fases_concluidas else (255, 215, 90)
        self.tela.blit(self.fonte_pequena.render(f"Status: {status}", True, cor_st), (card_x + 22, card_y + 110))

        dica_enter = self.fonte_pequena.render("[ENTER / CLIQUE NO NÓ] JOGAR ESTA FASE", True, (255, 240, 90))
        self.tela.blit(dica_enter, (card_x + card_w - dica_enter.get_width() - 22, card_y + 110))

        # Rodapé de comandos do Mapa
        rodape = self.fonte_mini.render(
            "Setas / A-D: Passear (1 a 10)  |  Enter/Clique: Entrar  |  G: Gerar Novos Mapas  |  C: Créditos  |  F11: Tela Cheia  |  ESC: Menu",
            True, (215, 228, 248)
        )
        self.tela.blit(rodape, rodape.get_rect(center=(larg // 2, alt - 18)))
        self.desenhar_toast()

    # ------------------------------------------------------------------
    # Tela de Controles
    # ------------------------------------------------------------------
    def desenhar_tela_controles(self) -> None:
        larg = config.LARGURA_TELA
        alt = config.ALTURA_TELA
        self.tela.fill((16, 24, 44))

        titulo = self.fonte_titulo.render("CONTROLES — VERSÃO 2", True, (255, 225, 45))
        self.tela.blit(titulo, titulo.get_rect(center=(larg // 2, 54)))

        controles = [
            ("Setas Esq/Dir ou A / D", "Correr com momentum | Passear no Mapa de Fases (1 a 10)"),
            ("Seta Baixo ou S", "Rolar em alta velocidade (super aceleração em descidas)"),
            ("Espaço / Z / Cima / W", "Pulo de altura variável (segure para salto alto)"),
            ("F11 ou Alt+Enter", "Alternar Modo Tela Cheia / Janela"),
            ("M / N", "Trocar música (Green Hill / Overworld / Escape) | N: Mudo"),
            ("F1", "Alternar Modo Debug (caixas de colisão e eixos locais M)"),
            ("P / ESC / R", "Pausar | Voltar ao Mapa | R: Reiniciar fase"),
        ]

        for i, (tec, desc) in enumerate(controles):
            y = 112 + i * 50
            pygame.draw.rect(self.tela, (24, 38, 68), (85, y - 4, larg - 170, 42))
            pygame.draw.rect(self.tela, (70, 125, 210), (85, y - 4, larg - 170, 42), 1)
            self.tela.blit(self.fonte_media.render(tec, True, (255, 225, 60)), (102, y + 2))
            self.tela.blit(self.fonte_pequena.render(desc, True, (220, 230, 245)), (370, y + 6))

        voltar = self.fonte_media.render("Pressione ENTER, ESC ou clique para voltar", True, (120, 220, 255))
        self.tela.blit(voltar, voltar.get_rect(center=(larg // 2, alt - 34)))

    # ------------------------------------------------------------------
    # HUD Vetorial Permanente (R7) + Indicador de Fase + Tacômetro
    # ------------------------------------------------------------------
    def desenhar_hud(
        self,
        numero_fase: int,
        nome_fase: str,
        aneis: int,
        pontuacao: int,
        vidas: int,
        tempo_fase: float,
        velocidade_x: float,
        nome_musica: str,
        mudo: bool,
        chefe_status: tuple[int, int, bool] | None = None,
    ) -> None:
        # Painel principal (canto superior esquerdo)
        painel = pygame.Surface((274, 144), pygame.SRCALPHA)
        painel.fill((12, 20, 38, 208))
        self.tela.blit(painel, (14, 14))
        pygame.draw.rect(self.tela, (255, 215, 45), (14, 14, 274, 144), 2)

        # Identificação da fase atual
        self.tela.blit(
            self.fonte_pequena.render(f"FASE {numero_fase:02d}/10 — {nome_fase[:16]}", True, (130, 225, 255)),
            (24, 20),
        )

        # Ícone de anel animado
        if self.assets.anel_frames:
            idx = int(self.tempo_ui * 12.0) % len(self.assets.anel_frames)
            desenhar_sprite_matricial(
                self.tela,
                self.assets.anel_frames[idx],
                matriz_modelo(34.0, 56.0, escala_x=0.82, escala_y=0.82),
                np.eye(3),
            )

        cor_aneis = (255, 70, 70) if (aneis == 0 and int(self.tempo_ui * 4) % 2 == 0) else (255, 235, 70)
        self.tela.blit(self.fonte_media.render(f"ANÉIS:  {aneis:02d}", True, cor_aneis), (54, 45))
        self.tela.blit(self.fonte_media.render(f"PONTOS: {pontuacao:05d}", True, (240, 246, 255)), (26, 72))

        minutos = int(tempo_fase // 60)
        segundos = int(tempo_fase % 60)
        centesimos = int((tempo_fase * 100) % 100)
        self.tela.blit(
            self.fonte_media.render(f"TEMPO:  {minutos:02d}:{segundos:02d}:{centesimos:02d}", True, (140, 235, 255)),
            (26, 99),
        )
        self.tela.blit(self.fonte_media.render(f"VIDAS:  {vidas:02d}", True, (255, 130, 140)), (26, 126))

        # Indicador de música e Tela Cheia (topo direito ou base direita se debug estiver ligado)
        y_mus = 14 if not self.modo_debug else config.ALTURA_TELA - 38
        tag_mudo = " [MUDO]" if mudo else ""
        txt_mus = f"BGM: {nome_musica}{tag_mudo} [M] | F11: Tela Cheia"
        surf_mus = self.fonte_mini.render(txt_mus, True, (230, 240, 255))
        w_mus = surf_mus.get_width() + 20
        x_mus = config.LARGURA_TELA - w_mus - 14
        pill = pygame.Surface((w_mus, 26), pygame.SRCALPHA)
        pill.fill((12, 20, 38, 195))
        self.tela.blit(pill, (x_mus, y_mus))
        pygame.draw.rect(self.tela, (90, 180, 255), (x_mus, y_mus, w_mus, 26), 1)
        self.tela.blit(surf_mus, (x_mus + 10, y_mus + 5))

        # Status do Chefe Eggmobile (em fases de boss: indica HP e selo do portal)
        if chefe_status is not None and not self.modo_debug:
            vida_c, vida_max_c, vivo_c = chefe_status
            if vivo_c:
                txt_ch = f"CHEFE: {vida_c}/{vida_max_c} HP  (DERROTE P/ LIBERAR PORTAL)"
                cor_borda_c = (255, 70, 80)
                cor_txt_c = (255, 195, 195)
            else:
                txt_ch = "CHEFE DERROTADO! PORTAL ARCO-ÍRIS LIBERADO!"
                cor_borda_c = (70, 235, 130)
                cor_txt_c = (130, 255, 170)
            s_ch = self.fonte_mini.render(txt_ch, True, cor_txt_c)
            w_ch = s_ch.get_width() + 20
            x_ch = config.LARGURA_TELA - w_ch - 14
            y_ch = 46
            pill_ch = pygame.Surface((w_ch, 24), pygame.SRCALPHA)
            pill_ch.fill((20, 12, 24, 210))
            self.tela.blit(pill_ch, (x_ch, y_ch))
            pygame.draw.rect(self.tela, cor_borda_c, (x_ch, y_ch, w_ch, 24), 1)
            self.tela.blit(s_ch, (x_ch + 10, y_ch + 4))

        self._desenhar_tacometro(velocidade_x)
        self.desenhar_toast()

    def _desenhar_tacometro(self, vx: float) -> None:
        x_bar = 18
        y_bar = config.ALTURA_TELA - 34
        larg_max = 210
        alt_bar = 16

        pygame.draw.rect(self.tela, (14, 22, 38), (x_bar - 4, y_bar - 4, larg_max + 150, alt_bar + 8))
        pygame.draw.rect(self.tela, (80, 130, 190), (x_bar - 4, y_bar - 4, larg_max + 150, alt_bar + 8), 1)
        pygame.draw.rect(self.tela, (30, 40, 58), (x_bar, y_bar, larg_max, alt_bar))

        vel_abs = abs(vx)
        frac = min(1.0, vel_abs / config.VELOCIDADE_ABSOLUTA_MAX)
        larg_atual = int(larg_max * frac)

        if vel_abs < 240.0:
            cor = (0, 210, 255)
        elif vel_abs < 360.0:
            cor = (255, 220, 45)
        else:
            cor = (255, 65, 65)

        if larg_atual > 0:
            pygame.draw.rect(self.tela, cor, (x_bar, y_bar, larg_atual, alt_bar))
        pygame.draw.rect(self.tela, (230, 235, 245), (x_bar, y_bar, larg_max, alt_bar), 1)

        sufixo = " MAX!" if vel_abs >= 340.0 else ""
        lbl = self.fonte_mini.render(f"{int(vel_abs):3d} px/s{sufixo}", True, cor)
        self.tela.blit(lbl, (x_bar + larg_max + 10, y_bar + 1))

    # ------------------------------------------------------------------
    # Modo Debug (F1) — Hitboxes + Eixos Locais das Matrizes 3x3
    # ------------------------------------------------------------------
    def desenhar_debug(self, heroi, nivel, camera, fps: float) -> None:
        if not self.modo_debug:
            return

        m_visao = camera.obter_matriz_visao(1.0)

        self.renderizador.desenhar_eixos_locais(heroi.obter_matriz_modelo(1.0), m_visao, comprimento=34.0)
        self.renderizador.desenhar_aabb_debug(heroi.aabb, m_visao, cor=(255, 0, 80), largura=2)

        offset_s = config.LARGURA_HEROI * 0.38
        for sx in (heroi.x - offset_s, heroi.x + offset_s):
            self.renderizador.desenhar_circulo_debug(Circulo(sx, heroi.y, 3.0), m_visao, cor=(255, 255, 0), largura=2)

        for inim in (*nivel.inimigos_terrestres, *nivel.inimigos_voadores, *nivel.escortes_eggmobile):
            if inim.vivo:
                self.renderizador.desenhar_aabb_debug(inim.aabb, m_visao, cor=(255, 60, 80))
                self.renderizador.desenhar_eixos_locais(inim.obter_matriz_modelo(1.0), m_visao, comprimento=20.0)

        if nivel.chefe and nivel.chefe.vivo:
            self.renderizador.desenhar_aabb_debug(nivel.chefe.aabb, m_visao, cor=(255, 40, 200), largura=2)
            self.renderizador.desenhar_eixos_locais(nivel.chefe.obter_matriz_modelo(1.0), m_visao, comprimento=28.0)

        for a in nivel.aneis:
            self.renderizador.desenhar_circulo_debug(a.circulo, m_visao, cor=(255, 215, 0))
        for m in nivel.molas:
            self.renderizador.desenhar_aabb_debug(m.aabb, m_visao, cor=(0, 255, 200))
            self.renderizador.desenhar_eixos_locais(m.obter_matriz_modelo(), m_visao, comprimento=16.0)
        for esp in nivel.espinhos:
            self.renderizador.desenhar_aabb_debug(esp.aabb, m_visao, cor=(255, 40, 40))
        for plat in nivel.plataformas_moveis:
            self.renderizador.desenhar_aabb_debug(plat.aabb, m_visao, cor=(100, 220, 255))

        linhas = [
            f"[DEBUG F1 — FASE {nivel.numero:02d}/10]",
            f"FPS: {fps:.1f}  |  Anim: {heroi.estado_animacao}",
            f"Pos: ({heroi.x:.1f}, {heroi.y:.1f})",
            f"Vel: (vx={heroi.vx:.1f}, vy={heroi.vy:.1f})",
            f"Chão: {heroi.no_chao} | Rolando: {heroi.rolando}",
            f"Ângulo Rampa: {math.degrees(heroi.angulo_rampa):.1f}°",
            f"Escala M: ({heroi.escala_x:.2f}, {heroi.escala_y:.2f})",
            f"Câmera: ({camera.x:.1f}, {camera.y:.1f})",
        ]
        x_deb = config.LARGURA_TELA - 300
        y_deb = 14
        alt_painel = len(linhas) * 19 + 14
        painel = pygame.Surface((286, alt_painel), pygame.SRCALPHA)
        painel.fill((10, 14, 24, 220))
        self.tela.blit(painel, (x_deb, y_deb))
        pygame.draw.rect(self.tela, (0, 255, 130), (x_deb, y_deb, 286, alt_painel), 1)
        for i, txt in enumerate(linhas):
            cor = (0, 255, 130) if i == 0 else (225, 232, 245)
            self.tela.blit(self.fonte_mini.render(txt, True, cor), (x_deb + 10, y_deb + 7 + i * 19))

    # ------------------------------------------------------------------
    # Pausa, Vitória de Fase (1-9), Game Over e Conclusão do Jogo (Fase 10 + Créditos)
    # ------------------------------------------------------------------
    def desenhar_pausa(self) -> None:
        overlay = pygame.Surface((config.LARGURA_TELA, config.ALTURA_TELA), pygame.SRCALPHA)
        overlay.fill((8, 12, 24, 180))
        self.tela.blit(overlay, (0, 0))

        t1 = self.fonte_titulo.render("JOGO PAUSADO", True, (255, 230, 60))
        self.tela.blit(t1, t1.get_rect(center=(config.LARGURA_TELA // 2, 200)))
        t2 = self.fonte_pequena.render(
            "P / ESC: Continuar   |   R: Reiniciar   |   TAB: Mapa de Fases", True, (220, 232, 250)
        )
        self.tela.blit(t2, t2.get_rect(center=(config.LARGURA_TELA // 2, 255)))
        t3 = self.fonte_mini.render(
            "M: Trocar Música   |   N: Mudo   |   F11: Tela Cheia", True, (150, 215, 255)
        )
        self.tela.blit(t3, t3.get_rect(center=(config.LARGURA_TELA // 2, 290)))
        self.desenhar_toast()

    def desenhar_vitoria(
        self,
        numero_fase: int,
        nome_fase: str,
        tempo_final: float,
        aneis: int,
        pontuacao: int,
        chefe_derrotado: bool,
    ) -> None:
        larg = config.LARGURA_TELA
        alt = config.ALTURA_TELA
        overlay = pygame.Surface((larg, alt), pygame.SRCALPHA)
        overlay.fill((10, 26, 56, 222))
        self.tela.blit(overlay, (0, 0))

        t1 = self.fonte_titulo.render(f"FASE {numero_fase:02d} CONCLUÍDA!", True, (255, 230, 50))
        self.tela.blit(t1, t1.get_rect(center=(larg // 2, 62)))
        t_sub = self.fonte_media.render(nome_fase, True, (150, 225, 255))
        self.tela.blit(t_sub, t_sub.get_rect(center=(larg // 2, 98)))

        vic_frames = self.assets.heroi_animacoes.get("victory")
        if vic_frames:
            idx = int(self.tempo_ui * 6.0) % len(vic_frames)
            pulso = 1.0 + 0.04 * math.sin(self.tempo_ui * 5.0)
            desenhar_sprite_matricial(
                self.tela, vic_frames[idx], matriz_modelo(larg * 0.24, 270.0, escala_x=pulso, escala_y=pulso), np.eye(3)
            )

        minutos = int(tempo_final // 60)
        segundos = int(tempo_final % 60)
        cents = int((tempo_final * 100) % 100)
        bonus_tempo = max(0, int((120.0 - tempo_final) * 15))
        total = pontuacao + bonus_tempo

        if total >= 1600 and tempo_final < 75.0:
            rank, cor_rank = "S — SUPERSÔNICO!", (255, 225, 45)
        elif total >= 1000:
            rank, cor_rank = "A — VELOCIDADE MÁXIMA", (0, 225, 255)
        elif total >= 500:
            rank, cor_rank = "B — MUITO BOM", (110, 245, 130)
        else:
            rank, cor_rank = "C — COMPLETO", (215, 220, 235)

        linhas = [
            f"Tempo Final:       {minutos:02d}:{segundos:02d}:{cents:02d}",
            f"Anéis Coletados:   {aneis}",
            f"Chefe Eggmobile:   {'DERROTADO (+500)' if chefe_derrotado else '—'}",
            f"Bônus de Tempo:    +{bonus_tempo}",
            f"Pontuação Total:   {total}",
            f"Rank: {rank}",
        ]
        for i, txt in enumerate(linhas):
            cor = cor_rank if txt.startswith("Rank:") else (235, 242, 255)
            self.tela.blit(self.fonte_media.render(txt, True, cor), (larg * 0.40, 152 + i * 36))

        prox_txt = f"ENTER: Avançar para Fase {numero_fase + 1:02d} no Mapa   |   R: Repetir   |   ESC: Menu"
        inst = self.fonte_pequena.render(prox_txt, True, (150, 230, 255))
        self.tela.blit(inst, inst.get_rect(center=(larg // 2, alt - 46)))
        self.desenhar_toast()

    def desenhar_conclusao_jogo(
        self,
        fases_concluidas: int,
        pontos_totais: int,
        aneis_totais: int,
        tempo_total: float,
        tempo_na_tela: float,
    ) -> None:
        """
        Tela final de Conclusão da Campanha (ao terminar o Nível 10) + Mini-Créditos da Equipe de Devs!
        """
        larg = config.LARGURA_TELA
        alt = config.ALTURA_TELA
        self._desenhar_fundo_rolando(40.0)

        overlay = pygame.Surface((larg, alt), pygame.SRCALPHA)
        overlay.fill((8, 16, 40, 205))
        self.tela.blit(overlay, (0, 0))

        m_ident = np.eye(3)

        # Anéis dourados orbitando em celebração (Matrizes T · R · S!)
        if self.assets.anel_frames:
            for k in range(6):
                ang = self.tempo_ui * 1.4 + k * (2.0 * math.pi / 6.0)
                ox = larg * 0.22 + math.cos(ang) * 95.0
                oy = 275.0 + math.sin(ang) * 70.0
                idx_a = int(self.tempo_ui * 12.0 + k) % len(self.assets.anel_frames)
                desenhar_sprite_matricial(
                    self.tela, self.assets.anel_frames[idx_a], matriz_modelo(ox, oy, escala_x=0.85, escala_y=0.85), m_ident
                )

        # Rainbow Ring girando ao fundo do Sonic
        if self.assets.portal_rainbow is not None:
            m_rr = matriz_modelo(larg * 0.22, 275.0, angulo_rad=self.tempo_ui * 1.6, escala_x=1.45, escala_y=1.45)
            desenhar_sprite_matricial(self.tela, self.assets.portal_rainbow, m_rr, m_ident)

        # Sonic em pose de vitória (joinha Sprite2)
        vic_frames = self.assets.heroi_animacoes.get("victory")
        if vic_frames:
            idx_v = int(self.tempo_ui * 6.0) % len(vic_frames)
            pulso = 1.05 + 0.05 * math.sin(self.tempo_ui * 4.5)
            desenhar_sprite_matricial(
                self.tela, vic_frames[idx_v], matriz_modelo(larg * 0.22, 275.0, escala_x=pulso, escala_y=pulso), m_ident
            )

        # Título de conclusão
        t1 = self.fonte_titulo.render("PARABÉNS! JOGO CONCLUÍDO!", True, (255, 230, 55))
        self.tela.blit(t1, t1.get_rect(center=(larg // 2, 46)))
        t2 = self.fonte_media.render("Você completou todas as fases até o Velocity Peak!", True, (140, 235, 255))
        self.tela.blit(t2, t2.get_rect(center=(larg // 2, 82)))

        # Painel direito superior: Estatísticas da Campanha
        px, py, pw, ph = 376, 114, 548, 132
        p_stats = pygame.Surface((pw, ph), pygame.SRCALPHA)
        p_stats.fill((16, 28, 58, 220))
        self.tela.blit(p_stats, (px, py))
        pygame.draw.rect(self.tela, (255, 220, 50), (px, py, pw, ph), 2)

        mins = int(tempo_total // 60)
        segs = int(tempo_total % 60)
        self.tela.blit(self.fonte_media.render("RESUMO DA CAMPANHA", True, (255, 225, 65)), (px + 18, py + 10))
        self.tela.blit(
            self.fonte_pequena.render(f"Fases Concluídas: {fases_concluidas}/10   |   Anéis: {aneis_totais}", True, (235, 242, 255)),
            (px + 18, py + 42),
        )
        self.tela.blit(
            self.fonte_pequena.render(f"Pontuação Acumulada: {pontos_totais:06d}   |   Tempo: {mins:02d}:{segs:02d}", True, (150, 235, 255)),
            (px + 18, py + 70),
        )
        self.tela.blit(
            self.fonte_pequena.render("TÍTULO FINAL: MESTRE DO MOMENTUM (RANK S)", True, (110, 255, 155)),
            (px + 18, py + 98),
        )

        # Painel direito inferior: Mini-Créditos da Equipe de Devs (com destaque suave)
        cx, cy, cw, ch = 376, 260, 548, 222
        p_cred = pygame.Surface((cw, ch), pygame.SRCALPHA)
        p_cred.fill((12, 20, 44, 230))
        self.tela.blit(p_cred, (cx, cy))
        pygame.draw.rect(self.tela, (100, 190, 255), (cx, cy, cw, ch), 2)

        self.tela.blit(
            self.fonte_media.render("MINI-CRÉDITOS — EQUIPE DE DEVS", True, (120, 225, 255)),
            (cx + 18, cy + 10),
        )

        destaque_idx = int(tempo_na_tela * 1.1) % len(MINI_CREDITOS_DEVS)
        for i, (papel, nome) in enumerate(MINI_CREDITOS_DEVS):
            y_item = cy + 40 + i * 29
            ativo = (i == destaque_idx)
            cor_papel = (255, 230, 75) if ativo else (165, 195, 230)
            cor_nome = (255, 255, 255) if ativo else (215, 225, 240)
            self.tela.blit(self.fonte_mini.render(f"{papel}:", True, cor_papel), (cx + 18, y_item))
            self.tela.blit(self.fonte_mini.render(nome, True, cor_nome), (cx + 244, y_item))

        inst = self.fonte_pequena.render(
            "ENTER: Voltar ao Mapa de Fases   |   ESC: Menu Principal   |   F11: Tela Cheia",
            True, (200, 235, 255)
        )
        self.tela.blit(inst, inst.get_rect(center=(larg // 2, alt - 24)))
        self.desenhar_toast(y_pos=alt - 74)

    def desenhar_game_over(self) -> None:
        larg = config.LARGURA_TELA
        alt = config.ALTURA_TELA
        overlay = pygame.Surface((larg, alt), pygame.SRCALPHA)
        overlay.fill((45, 10, 18, 225))
        self.tela.blit(overlay, (0, 0))

        dead_frames = self.assets.heroi_animacoes.get("dead")
        if dead_frames:
            m_dead = matriz_modelo(larg * 0.5, 180.0, escala_x=1.8, escala_y=1.8)
            desenhar_sprite_matricial(self.tela, dead_frames[0], m_dead, np.eye(3))

        t1 = self.fonte_titulo.render("GAME OVER", True, (255, 65, 75))
        self.tela.blit(t1, t1.get_rect(center=(larg // 2, 275)))
        t2 = self.fonte_media.render("R / ENTER: Tentar Novamente   |   TAB: Mapa de Fases   |   ESC: Menu", True, (240, 210, 215))
        self.tela.blit(t2, t2.get_rect(center=(larg // 2, 335)))
        self.desenhar_toast()
