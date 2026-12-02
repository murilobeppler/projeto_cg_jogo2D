"""
game_v2/assets_loader.py - Carregador Central de Assets e Rasterizador Matricial (V2).

Carrega, recorta, normaliza e organiza em memória TODOS os assets visuais da pasta assets/:
  - Telas de título: assets/ui/title.png e title2.png
  - Tileset e cenários: assets/tiles/generic_platformer_tiles.png (blocos, rampas texturizadas,
    árvores, arbustos, flores, cogumelos, nuvens, água e ponte suspensa)
  - Fundo Green Hill: extraído diretamente de assets/reference_sega/sprite47.sprite3
  - Personagem animado: frames de idle, walk, run, super_run, roll, jump, land, hurt, victory
    de assets/reference_sega/FREE DOWNLOAD SONIC SPRITES!!!!!!!/
  - Inimigos animados: badnik1-0.png e sprites de EGGMAN SPRITES!!!.zip
  - Moedas/Anéis 8 frames: Sonic_ring_by_gamigeek (1)-0..7.png (com remoção do fundo preto)
  - Portal Arco-Íris: assets/sprites/120px-Rainbow_Ring.png

Rasterização de sprites em conformidade com R2 e R3:
  - Todo sprite recebe a matriz de modelo M = T · R · S e a matriz de visão V.
  - Posição final vem de aplicar(V @ M, [0, 0]).
  - Reflexão, ângulo de rotação e fatores de escala (sx, sy) são extraídos diretamente de M.
"""

from __future__ import annotations
import io
import json
import math
import os
import zipfile
import numpy as np
import pygame

import config
from core.matrix import aplicar


def _converter_superficie(surf: pygame.Surface) -> pygame.Surface:
    """Converte superfície para formato com canal alfa, com fallback seguro em modo headless."""
    if pygame.display.get_surface() is not None:
        return surf.convert_alpha()
    saida = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
    saida.blit(surf, (0, 0))
    return saida


def _recortar_alpha(surf: pygame.Surface) -> pygame.Surface:
    """Remove bordas totalmente transparentes ao redor do sprite."""
    bbox = surf.get_bounding_rect(min_alpha=10)
    if bbox.width <= 0 or bbox.height <= 0:
        return surf.copy()
    recorte = pygame.Surface((bbox.width, bbox.height), pygame.SRCALPHA)
    recorte.blit(surf, (0, 0), bbox)
    return recorte


def _escalar_por_altura(surf: pygame.Surface, altura_alvo: int) -> pygame.Surface:
    """Redimensiona preservando proporção para padronizar o tamanho dos sprites na tela."""
    w, h = surf.get_size()
    if h <= 0 or w <= 0:
        return surf
    fator = altura_alvo / float(h)
    nova_w = max(1, int(round(w * fator)))
    nova_h = max(1, int(round(altura_alvo)))
    return pygame.transform.scale(surf, (nova_w, nova_h))


def _remover_fundo_cor(
    surf: pygame.Surface,
    cor_alvo: tuple[int, int, int],
    tolerancia: int = 18
) -> pygame.Surface:
    """Converte pixels próximos à cor alvo (ex: fundo preto ou azul-céu) em alfa transparente."""
    saida = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
    saida.blit(surf, (0, 0))
    rgb = pygame.surfarray.pixels3d(saida)
    alfa = pygame.surfarray.pixels_alpha(saida)
    diff = (
        np.abs(rgb[:, :, 0].astype(np.int16) - cor_alvo[0])
        + np.abs(rgb[:, :, 1].astype(np.int16) - cor_alvo[1])
        + np.abs(rgb[:, :, 2].astype(np.int16) - cor_alvo[2])
    )
    alfa[diff <= tolerancia] = 0
    del rgb
    del alfa
    return saida


def _decompor_matriz_modelo(m: np.ndarray) -> tuple[float, float, float, bool]:
    """
    Extrai (angulo_rad, abs_sx, abs_sy, espelhado_x) diretamente dos coeficientes da matriz
    homogênea 3x3 M = T · R(θ) · S(sx, sy), tratando corretamente reflexões horizontais (sx < 0).

    Para M_2x2 = R(θ) @ diag(sx, sy):
      col0 = [sx * cos(θ), sx * sin(θ)]
      col1 = [-sy * sin(θ), sy * cos(θ)]
    Se det(M_2x2) < 0, assumimos reflexão horizontal (sx < 0, sy > 0):
      então col1 = [-sy * sin(θ), sy * cos(θ)] dá diretamente θ = atan2(-m01, m11)!
    """
    m00, m01 = float(m[0, 0]), float(m[0, 1])
    m10, m11 = float(m[1, 0]), float(m[1, 1])

    sx = math.hypot(m00, m10)
    sy = math.hypot(m01, m11)
    det = m00 * m11 - m01 * m10
    espelhado_x = det < 0.0

    if espelhado_x:
        # Recupera θ pela segunda coluna (não espelhada)
        angulo = math.atan2(-m01, m11)
    else:
        angulo = math.atan2(m10, m00)

    return angulo, sx, sy, espelhado_x


def desenhar_sprite_matricial(
    superficie: pygame.Surface,
    imagem: pygame.Surface,
    m_modelo: np.ndarray,
    m_visao: np.ndarray,
    ancora_y_relativa: float = 0.0
) -> None:
    """
    Rasteriza um sprite respeitando estritamente o pipeline de matrizes 3x3 (R2 e R3):
      1. Calcula a matriz composta V @ M.
      2. Extrai ângulo, escala (sx, sy) e reflexão horizontal diretamente da matriz M.
      3. Aplica escala não-uniforme (squash & stretch) e rotação extraídas de M.
      4. Projeta a origem local (0, ancora_y_relativa) para coordenadas de tela via V @ M.
    """
    if imagem is None:
        return

    angulo_rad, sx, sy, espelhado_x = _decompor_matriz_modelo(m_modelo)

    # Fator de zoom da matriz de visão (norma da primeira coluna de V)
    zoom_v = math.hypot(float(m_visao[0, 0]), float(m_visao[1, 0]))
    escala_x_total = max(0.05, sx * zoom_v)
    escala_y_total = max(0.05, sy * zoom_v)

    sprite_proc = imagem
    if espelhado_x:
        sprite_proc = pygame.transform.flip(sprite_proc, True, False)

    # Aplica escala não-uniforme (squash & stretch) quando sx != sy
    if abs(escala_x_total - escala_y_total) > 0.02:
        w, h = sprite_proc.get_size()
        nova_w = max(1, int(round(w * escala_x_total)))
        nova_h = max(1, int(round(h * escala_y_total)))
        sprite_proc = pygame.transform.scale(sprite_proc, (nova_w, nova_h))
        escala_roto = 1.0
    else:
        escala_roto = escala_x_total

    angulo_graus = -math.degrees(angulo_rad)
    if abs(angulo_graus) > 0.5 or abs(escala_roto - 1.0) > 0.02:
        sprite_proc = pygame.transform.rotozoom(sprite_proc, angulo_graus, escala_roto)

    m_completa = m_visao @ m_modelo
    pos_tela = aplicar(m_completa, [0.0, ancora_y_relativa])
    rect = sprite_proc.get_rect(center=(int(round(pos_tela[0])), int(round(pos_tela[1]))))
    superficie.blit(sprite_proc, rect)


class BancoAssetsV2:
    """Singleton / container de todos os sprites, animações, tiles e telas da Versão 2."""

    def __init__(self):
        # Telas de UI
        self.title_frames: list[pygame.Surface] = []
        self.fundo_green_hill: pygame.Surface | None = None

        # Animações do protagonista (todas normalizadas olhando para a DIREITA)
        self.heroi_animacoes: dict[str, list[pygame.Surface]] = {}

        # Anéis dourados animados (8 quadros) e Portal Arco-Íris
        self.anel_frames: list[pygame.Surface] = []
        self.anel_hud: pygame.Surface | None = None
        self.portal_rainbow: pygame.Surface | None = None

        # Inimigos animados
        self.badnik_voador: pygame.Surface | None = None
        self.eggman_run: list[pygame.Surface] = []
        self.eggmobile_cinza: list[pygame.Surface] = []
        self.eggmobile_vermelho: list[pygame.Surface] = []

        # Tileset 32x32 e props de cenário
        self.tiles: dict[str, pygame.Surface] = {}
        self.rampas: dict[int, pygame.Surface] = {}
        self.props: dict[str, pygame.Surface] = {}

        self._carregar_tudo()

    def _carregar_tudo(self) -> None:
        self._carregar_telas_ui()
        self._carregar_fundo_green_hill()
        self._carregar_tileset_e_props()
        self._carregar_aneis_e_portal()
        self._carregar_sprites_heroi()
        self._carregar_sprites_inimigos()

    # ------------------------------------------------------------------
    # 1. Telas de Título (assets/ui/title.png e title2.png)
    # ------------------------------------------------------------------
    def _carregar_telas_ui(self) -> None:
        for nome in ("title.png", "title2.png"):
            caminho = os.path.join("assets", "ui", nome)
            if os.path.exists(caminho):
                raw = _converter_superficie(pygame.image.load(caminho))
                # Recorta a região central do emblema (remove o círculo laranja auxiliar no canto inferior esquerdo)
                w, h = raw.get_size()
                if w >= 700 and h >= 500:
                    recorte = pygame.Surface((w - 152, min(h, 505)), pygame.SRCALPHA)
                    recorte.blit(raw, (0, 0), pygame.Rect(152, 0, w - 152, min(h, 505)))
                    img = _recortar_alpha(recorte)
                else:
                    img = _recortar_alpha(raw)
                img = _escalar_por_altura(img, 260)
                self.title_frames.append(img)

    # ------------------------------------------------------------------
    # 2. Fundo Green Hill (assets/reference_sega/sprite47.sprite3)
    # ------------------------------------------------------------------
    def _carregar_fundo_green_hill(self) -> None:
        caminho = os.path.join("assets", "reference_sega", "sprite47.sprite3")
        if os.path.exists(caminho):
            try:
                with zipfile.ZipFile(caminho, "r") as zf:
                    for nome in zf.namelist():
                        if nome.lower().endswith(".png"):
                            dados = zf.read(nome)
                            img = pygame.image.load(io.BytesIO(dados))
                            img = _converter_superficie(img)
                            # Remove a margem direita de 10px da imagem original para tiling horizontal perfeito
                            w, h = img.get_size()
                            if w > 20:
                                limpa = pygame.Surface((w - 10, h), pygame.SRCALPHA)
                                limpa.blit(img, (0, 0), pygame.Rect(0, 0, w - 10, h))
                                img = limpa
                            # Ajusta altura para cobrir a tela com folga vertical
                            self.fundo_green_hill = _escalar_por_altura(img, config.ALTURA_TELA)
                            break
            except Exception:
                self.fundo_green_hill = None

    # ------------------------------------------------------------------
    # 3. Tileset 32x32 + Rampas Texturizadas + Props (generic_platformer_tiles.png)
    # ------------------------------------------------------------------
    def _carregar_tileset_e_props(self) -> None:
        caminho = os.path.join("assets", "tiles", "generic_platformer_tiles.png")
        if not os.path.exists(caminho):
            return

        sheet = pygame.image.load(caminho)
        if pygame.display.get_surface() is not None:
            sheet = sheet.convert_alpha()
        else:
            # Em modo headless sem display setado, trata o colorkey manualmente
            ck = sheet.get_colorkey()
            temp = pygame.Surface(sheet.get_size(), pygame.SRCALPHA)
            temp.blit(sheet, (0, 0))
            if ck is not None:
                temp = _remover_fundo_cor(temp, (ck[0], ck[1], ck[2]), tolerancia=4)
            sheet = temp

        def cortar(col: int, lin: int, w_tiles: int = 1, h_tiles: int = 1) -> pygame.Surface:
            rect = pygame.Rect(col * 32, lin * 32, w_tiles * 32, h_tiles * 32)
            sub = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
            sub.blit(sheet, (0, 0), rect)
            return sub

        # Blocos de solo luminosos (grama + tijolinho dourado sem borda de sombra interna)
        self.tiles["grama_topo"] = cortar(24, 1)
        self.tiles["grama_topo_alt"] = cortar(25, 1)
        self.tiles["grama_esq"] = cortar(22, 1)
        self.tiles["grama_dir"] = cortar(26, 1)
        self.tiles["terra_centro"] = cortar(24, 2)
        self.tiles["terra_centro_alt"] = cortar(25, 2)
        self.tiles["terra_fundo"] = cortar(24, 6)  # Versão sombreada para profundidade
        self.tiles["plataforma"] = cortar(23, 4)
        self.tiles["agua_topo"] = cortar(21, 12)
        self.tiles["agua_corpo"] = cortar(21, 13)
        self.tiles["escada"] = cortar(23, 12)

        # Gera tiles inclinados (rampas 2..7) mascarando a textura de terra + borda de grama!
        self._gerar_tiles_rampas()

        # Props decorativos do cenário (recortados com transparência limpa)
        self.props["arbusto"] = _recortar_alpha(cortar(22, 16))
        self.props["tufo"] = _recortar_alpha(cortar(21, 16))
        self.props["arvore_media"] = _recortar_alpha(cortar(23, 15, 2, 2))
        self.props["arvore_grande"] = _recortar_alpha(cortar(25, 14, 3, 3))
        self.props["flor"] = _recortar_alpha(cortar(21, 17))
        self.props["cogumelo_peq"] = _recortar_alpha(cortar(22, 17))
        self.props["cogumelo_grd"] = _recortar_alpha(cortar(23, 17))
        self.props["ponte"] = _recortar_alpha(cortar(21, 9, 8, 3))

        # Nuvem fofa (remove o azul do céu do retângulo da nuvem)
        nuvem_raw = cortar(21, 18, 5, 2)
        cor_ceu = nuvem_raw.get_at((0, 0))
        self.props["nuvem"] = _recortar_alpha(
            _remover_fundo_cor(nuvem_raw, (cor_ceu[0], cor_ceu[1], cor_ceu[2]), tolerancia=14)
        )

    def _gerar_tiles_rampas(self) -> None:
        """
        Constrói tiles de rampa (IDs 2..7) texturizados a partir da textura de terra
        com faixa de grama pixel-art ao longo da inclinação exata do heightmap.
        """
        base_terra = self.tiles.get("terra_centro")
        if base_terra is None:
            return

        t = config.TAMANHO_TILE
        poligonos_rampa = {
            2: [(0, t), (t, 0), (t, t)],                          # 45° sobe (/)
            3: [(0, 0), (t, t), (0, t)],                          # 45° desce (\)
            4: [(0, t), (t, t // 2), (t, t)],                     # 22.5° sobe baixa
            5: [(0, t // 2), (t, 0), (t, t), (0, t)],             # 22.5° sobe alta
            6: [(0, 0), (t, t // 2), (t, t), (0, t)],             # 22.5° desce alta
            7: [(0, t // 2), (t, t), (0, t)],                     # 22.5° desce baixa
        }
        arestas_grama = {
            2: ((0, t), (t, 0)),
            3: ((0, 0), (t, t)),
            4: ((0, t), (t, t // 2)),
            5: ((0, t // 2), (t, 0)),
            6: ((0, 0), (t, t // 2)),
            7: ((0, t // 2), (t, t)),
        }

        for tipo, poly in poligonos_rampa.items():
            # Máscara poligonal
            mascara = pygame.Surface((t, t), pygame.SRCALPHA)
            pygame.draw.polygon(mascara, (255, 255, 255, 255), poly)

            tile_rampa = pygame.Surface((t, t), pygame.SRCALPHA)
            tile_rampa.blit(base_terra, (0, 0))
            # Aplica máscara no canal alfa usando NumPy
            alfa_tile = pygame.surfarray.pixels_alpha(tile_rampa)
            alfa_mask = pygame.surfarray.array_alpha(mascara)
            alfa_tile[:] = np.minimum(alfa_tile, alfa_mask)
            del alfa_tile

            # Desenha borda de grama verde vibrante acompanhando a inclinação
            p0, p1 = arestas_grama[tipo]
            pygame.draw.line(tile_rampa, (36, 128, 36), (p0[0], p0[1] + 5), (p1[0], p1[1] + 5), 5)
            pygame.draw.line(tile_rampa, (92, 214, 52), (p0[0], p0[1] + 2), (p1[0], p1[1] + 2), 4)
            pygame.draw.line(tile_rampa, (176, 248, 88), p0, p1, 2)

            self.rampas[tipo] = tile_rampa

    # ------------------------------------------------------------------
    # 4. Anéis Dourados (8 frames) e Portal Arco-Íris
    # ------------------------------------------------------------------
    def _carregar_aneis_e_portal(self) -> None:
        ref_dir = os.path.join("assets", "reference_sega")
        for i in range(8):
            caminho = os.path.join(ref_dir, f"Sonic_ring_by_gamigeek (1)-{i}.png")
            if os.path.exists(caminho):
                raw = pygame.image.load(caminho)
                limpo = _remover_fundo_cor(raw, (0, 0, 0), tolerancia=24)
                limpo = _escalar_por_altura(limpo, 26)
                self.anel_frames.append(limpo)

        if self.anel_frames:
            self.anel_hud = _escalar_por_altura(self.anel_frames[0], 22)

        caminho_portal = os.path.join("assets", "sprites", "120px-Rainbow_Ring.png")
        if os.path.exists(caminho_portal):
            portal = _converter_superficie(pygame.image.load(caminho_portal))
            portal = _recortar_alpha(portal)
            self.portal_rainbow = _escalar_por_altura(portal, 86)

    # ------------------------------------------------------------------
    # 5. Sprites Animados do Protagonista (FREE DOWNLOAD SONIC SPRITES!!!!!!!)
    # ------------------------------------------------------------------
    def _carregar_sprites_heroi(self) -> None:
        base_dir = os.path.join("assets", "reference_sega", "FREE DOWNLOAD SONIC SPRITES!!!!!!!")
        proj_path = os.path.join(base_dir, "project.json")
        if not os.path.exists(proj_path):
            return

        with open(proj_path, "r", encoding="utf-8") as f:
            projeto = json.load(f)

        targets = {t["name"]: t["costumes"] for t in projeto.get("targets", [])}

        def carregar_grupo(
            nome_sprite: str,
            altura_alvo: int,
            espelhar_x: bool = False,
            recorte_direito_frac: float = 0.0,
            max_frames: int | None = None
        ) -> list[pygame.Surface]:
            frames: list[pygame.Surface] = []
            vistos: set[str] = set()
            for costume in targets.get(nome_sprite, []):
                arquivo = costume["md5ext"]
                if arquivo in vistos:
                    continue
                vistos.add(arquivo)
                caminho = os.path.join(base_dir, arquivo)
                if not os.path.exists(caminho):
                    continue
                img = _converter_superficie(pygame.image.load(caminho))
                if recorte_direito_frac > 0.0:
                    w, h = img.get_size()
                    x0 = int(w * recorte_direito_frac)
                    sub = pygame.Surface((w - x0, h), pygame.SRCALPHA)
                    sub.blit(img, (0, 0), pygame.Rect(x0, 0, w - x0, h))
                    img = sub
                img = _recortar_alpha(img)
                if espelhar_x:
                    img = pygame.transform.flip(img, True, False)
                img = _escalar_por_altura(img, altura_alvo)
                frames.append(img)
                if max_frames is not None and len(frames) >= max_frames:
                    break
            return frames

        # Todas as animações padronizadas com orientação natural olhando para a DIREITA:
        # Idle: Sprite13 (Sonic_Look, olha para a esquerda -> espelha)
        self.heroi_animacoes["idle"] = carregar_grupo("Sprite13", altura_alvo=44, espelhar_x=True)
        # Run / Walk: Sprite9 (SonicRunPeace, 7 frames nítidos sem sombra xadrez -> espelha)
        self.heroi_animacoes["run"] = carregar_grupo("Sprite9", altura_alvo=44, espelhar_x=True)
        # Super Run (velocidade alta): Sprite6 (figure-8 peel-out, já olha para a direita!)
        self.heroi_animacoes["super_run"] = carregar_grupo("Sprite6", altura_alvo=44, espelhar_x=False)
        # Roll no chão (com faíscas de spindash): Sprite7 completo (já olha para a direita!)
        self.heroi_animacoes["roll_ground"] = carregar_grupo("Sprite7", altura_alvo=44, espelhar_x=False)
        # Bola aérea / rolamento limpo (recorta só o orbe azul à direita de Sprite7)
        self.heroi_animacoes["roll_air"] = carregar_grupo(
            "Sprite7", altura_alvo=32, espelhar_x=False, recorte_direito_frac=0.58
        )
        # Pulo / ação aérea: Sprite14 (4 frames, já olha para a direita!)
        self.heroi_animacoes["jump"] = carregar_grupo("Sprite14", altura_alvo=42, espelhar_x=False)
        # Aterrissagem: Sprite10
        self.heroi_animacoes["land"] = carregar_grupo("Sprite10", altura_alvo=40, espelhar_x=False)
        # Dano e Derrota: Sprite11 (frame 0 = hurt, frame 1 = dead)
        hurt_frames = carregar_grupo("Sprite11", altura_alvo=42, espelhar_x=False)
        if hurt_frames:
            self.heroi_animacoes["hurt"] = [hurt_frames[0]]
            self.heroi_animacoes["dead"] = [hurt_frames[-1]]
        # Vitória (joinha): Sprite2 (olha para a esquerda -> espelha para frente/direita)
        self.heroi_animacoes["victory"] = carregar_grupo("Sprite2", altura_alvo=110, espelhar_x=True)

    # ------------------------------------------------------------------
    # 6. Inimigos Animados (badnik1-0.png e EGGMAN SPRITES!!!.zip)
    # ------------------------------------------------------------------
    def _carregar_sprites_inimigos(self) -> None:
        # Badnik voador (Buzz Bomber - olha para a direita!)
        caminho_badnik = os.path.join("assets", "reference_sega", "badnik1-0.png")
        if os.path.exists(caminho_badnik):
            img = _converter_superficie(pygame.image.load(caminho_badnik))
            img = _recortar_alpha(img)
            self.badnik_voador = _escalar_por_altura(img, 42)

        # Eggman & Eggmobiles do arquivo zip
        caminho_eggman = os.path.join("assets", "reference_sega", "EGGMAN SPRITES!!!.zip")
        if os.path.exists(caminho_eggman):
            try:
                with zipfile.ZipFile(caminho_eggman, "r") as zf:
                    proj = json.loads(zf.read("project.json").decode("utf-8"))
                    targets = {t["name"]: t["costumes"] for t in proj.get("targets", [])}

                    def ler_zip_grupo(nome: str, altura: int, espelhar: bool) -> list[pygame.Surface]:
                        frames: list[pygame.Surface] = []
                        vistos: set[str] = set()
                        for c in targets.get(nome, []):
                            md5 = c["md5ext"]
                            if md5 in vistos or md5 not in zf.namelist():
                                continue
                            vistos.add(md5)
                            im = pygame.image.load(io.BytesIO(zf.read(md5)))
                            im = _converter_superficie(im)
                            im = _recortar_alpha(im)
                            if espelhar:
                                im = pygame.transform.flip(im, True, False)
                            im = _escalar_por_altura(im, altura)
                            frames.append(im)
                        return frames

                    # Sprite1: Eggman correndo (original olha para a esquerda -> espelha)
                    self.eggman_run = ler_zip_grupo("Sprite1", altura=48, espelhar=True)
                    # Sprite2: Eggmobile cinza com propulsor (já olha para a direita!)
                    self.eggmobile_cinza = ler_zip_grupo("Sprite2", altura=52, espelhar=False)
                    # Sprite4: Eggmobile vermelho clássico (original olha para a esquerda -> espelha)
                    self.eggmobile_vermelho = ler_zip_grupo("Sprite4", altura=64, espelhar=True)
            except Exception:
                pass
