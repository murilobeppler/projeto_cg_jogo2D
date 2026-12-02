"""
game_v2/level_v2.py - Fase Completa com Tileset Pixel-Art, Rampas Texturizadas, Parallax e Cenário.

Utiliza:
  - Fundo Green Hill (sprite47.sprite3) + nuvens do tileset em parallax multicamadas via matriz V.
  - Tiles 32x32 recortados de assets/tiles/generic_platformer_tiles.png + rampas 45°/22.5° texturizadas.
  - Decorações pixel-art (árvores, arbustos, flores, cogumelos, ponte suspensa, água).
  - Colisões 100% implementadas com core/collision.py (colisao_aabb_aabb, colisao_circulo_aabb).
"""

from __future__ import annotations
import json
import math
import numpy as np
import pygame

import config
from core.matrix import matriz_modelo, matriz_visao, aplicar
from core.collision import colisao_aabb_aabb, colisao_circulo_aabb
from core.renderer import RenderizadorMatricial
from game.level import Mapa
from game_v2.assets_loader import BancoAssetsV2, desenhar_sprite_matricial
from game_v2.items_v2 import (
    AnelV2,
    MolaV2,
    EspinhoV2,
    PlataformaMovelV2,
    CheckpointV2,
    PortalV2,
)
from game_v2.enemies_v2 import (
    InimigoEggmanPatrulha,
    InimigoBadnikVoador,
    InimigoEggmobileEscorte,
    ChefeEggmobile,
)


class NivelV2:
    """Gerencia o mapa texturizado, decorações, entidades e interações da Versão 2."""

    def __init__(self, caminho_json: str, assets: BancoAssetsV2):
        self.caminho_json = caminho_json
        self.assets = assets
        self.numero = 1
        self.nome = "Green Hill Velocity - V2"
        self.subtitulo = "Colinas Clássicas"
        self.dificuldade = 1
        self.musica_padrao = "Green Hill"
        self.cor_ceu = (36, 132, 240)
        self.tint_atmosfera = (0, 0, 0, 0)

        self.colunas = 150
        self.linhas = 20
        self.tamanho_tile = config.TAMANHO_TILE
        self.mapa = Mapa(self.colunas, self.linhas, self.tamanho_tile)

        self.posicao_inicial = (96.0, 512.0)
        self.portal: PortalV2 | None = None
        self.checkpoints: list[CheckpointV2] = []
        self.aneis: list[AnelV2] = []
        self.molas: list[MolaV2] = []
        self.espinhos: list[EspinhoV2] = []
        self.plataformas_moveis: list[PlataformaMovelV2] = []
        self.inimigos_terrestres: list[InimigoEggmanPatrulha] = []
        self.inimigos_voadores: list[InimigoBadnikVoador] = []
        self.escortes_eggmobile: list[InimigoEggmobileEscorte] = []
        self.chefe: ChefeEggmobile | None = None
        self.decoracoes: list[dict] = []
        self.pontes: list[tuple[float, float]] = []
        self.piscinas_agua: list[tuple[int, int, int]] = []  # (col_ini, col_fim, lin_topo)

        self.tempo_nivel = 0.0
        self.zona_chefe_ativada = False
        self._cooldown_aviso_portal = 0.0
        self._camada_tint: pygame.Surface | None = None

        # Nuvens flutuantes em parallax
        self.nuvens = [
            (180.0, 90.0, 1.0),
            (540.0, 62.0, 0.85),
            (920.0, 110.0, 1.15),
            (1320.0, 74.0, 0.95),
            (1760.0, 96.0, 1.05),
        ]

        self._carregar_fase()

    def _carregar_fase(self) -> None:
        with open(self.caminho_json, "r", encoding="utf-8") as f:
            dados = json.load(f)

        self.numero = int(dados.get("numero", 1))
        self.nome = dados.get("nome", self.nome)
        self.subtitulo = dados.get("subtitulo", self.subtitulo)
        self.dificuldade = int(dados.get("dificuldade", 1))
        self.musica_padrao = dados.get("musica_padrao", "Green Hill")

        cor_ceu = dados.get("cor_ceu", [36, 132, 240])
        self.cor_ceu = (int(cor_ceu[0]), int(cor_ceu[1]), int(cor_ceu[2]))

        tint = dados.get("tint_atmosfera", [0, 0, 0, 0])
        self.tint_atmosfera = (int(tint[0]), int(tint[1]), int(tint[2]), int(tint[3]))
        if self.tint_atmosfera[3] > 0:
            self._camada_tint = pygame.Surface((config.LARGURA_TELA, config.ALTURA_TELA), pygame.SRCALPHA)
            self._camada_tint.fill(self.tint_atmosfera)

        self.colunas = dados.get("colunas", 150)
        self.linhas = dados.get("linhas", 20)
        self.tamanho_tile = dados.get("tamanho_tile", 32)
        self.mapa = Mapa(self.colunas, self.linhas, self.tamanho_tile)

        pos_ini = dados.get("posicao_inicial", [96, 512])
        self.posicao_inicial = (float(pos_ini[0]), float(pos_ini[1]))

        # Carrega terreno procedural do JSON ou usa layout padrão se não especificado
        if "terreno_extra" in dados:
            for col in range(self.colunas):
                for lin in range(16, self.linhas):
                    self.mapa.definir_tile(col, lin, 1)
            for col, lin, tipo in dados["terreno_extra"]:
                self.mapa.definir_tile(int(col), int(lin), int(tipo))
            for c0, c1, l_topo in dados.get("piscinas_agua", []):
                self.piscinas_agua.append((int(c0), int(c1), int(l_topo)))
            for px, py in dados.get("pontes", []):
                self.pontes.append((float(px), float(py)))
        else:
            self._construir_terreno()

        for a in dados.get("aneis", []):
            self.aneis.append(AnelV2(a[0], a[1]))

        for m in dados.get("molas", []):
            self.molas.append(MolaV2(m["x"], m["y"], m.get("forca", config.FORCA_MOLA_VERTICAL)))

        for e in dados.get("espinhos", []):
            self.espinhos.append(EspinhoV2(e["x"], e["y"], e.get("angulo", 0.0)))

        for p in dados.get("plataformas_moveis", []):
            self.plataformas_moveis.append(
                PlataformaMovelV2(p["x1"], p["y1"], p["x2"], p["y2"], p.get("velocidade", 70.0))
            )

        for it in dados.get("inimigos_terrestres", []):
            self.inimigos_terrestres.append(
                InimigoEggmanPatrulha(it["x"], it["y"], it["limite_esq"], it["limite_dir"], it.get("velocidade", 55.0))
            )

        for iv in dados.get("inimigos_voadores", []):
            self.inimigos_voadores.append(
                InimigoBadnikVoador(iv["x"], iv["y"], iv["limite_esq"], iv["limite_dir"], iv.get("velocidade", 70.0))
            )

        for es in dados.get("escortes_eggmobile", []):
            self.escortes_eggmobile.append(
                InimigoEggmobileEscorte(es["x"], es["y"], es["limite_esq"], es["limite_dir"], es.get("velocidade", 85.0))
            )

        ch = dados.get("chefe")
        if ch:
            self.chefe = ChefeEggmobile(
                ch["x"], ch["y"], ch["limite_esq"], ch["limite_dir"],
                ch.get("velocidade", 115.0), ch.get("vida", 3)
            )

        for cp in dados.get("checkpoints", []):
            self.checkpoints.append(CheckpointV2(cp[0], cp[1]))

        portal_pos = dados.get("portal_vitoria", [4590, 448])
        self.portal = PortalV2(portal_pos[0], portal_pos[1])

        self.decoracoes = dados.get("decoracoes", [])

    def _construir_terreno(self) -> None:
        """Monta o relevo da fase com colinas 45°, descidas 22.5°, lago decorativo e plataformas."""
        # Piso contínuo na linha 16 (y = 512)
        for col in range(self.colunas):
            for lin in range(16, self.linhas):
                self.mapa.definir_tile(col, lin, 1)

        # Colina 1 (45°): colunas 16 a 22
        self.mapa.definir_tile(16, 15, 2)
        for c in range(17, 21):
            self.mapa.definir_tile(c, 15, 1)
        self.mapa.definir_tile(21, 15, 3)

        # Plataforma aérea sobre a seção de molas (colunas 37 a 42)
        for c in range(37, 43):
            self.mapa.definir_tile(c, 11, 8)

        # Grande Colina Suave de Momentum (22.5°): colunas 45 a 64
        self.mapa.definir_tile(45, 15, 4)
        self.mapa.definir_tile(46, 15, 5)
        self.mapa.definir_tile(47, 14, 4)
        self.mapa.definir_tile(48, 14, 5)
        for c in range(49, 55):
            self.mapa.definir_tile(c, 14, 1)
            self.mapa.definir_tile(c, 15, 1)
        # Descida longa para ganhar velocidade supersônica rolando!
        self.mapa.definir_tile(55, 14, 6)
        self.mapa.definir_tile(56, 14, 7)
        self.mapa.definir_tile(57, 15, 6)
        self.mapa.definir_tile(58, 15, 7)

        # Pequeno lago decorativo com ponte suspensa (colunas 62 a 68)
        self.piscinas_agua.append((62, 68, 16))
        self.pontes.append((65.5 * self.tamanho_tile, 16 * self.tamanho_tile + 10.0))

        # Plataformas suspensas na seção intermediária (colunas 92 a 101)
        for c in range(92, 101):
            self.mapa.definir_tile(c, 11, 8)

        # Colina rápida antes da arena do chefe (colunas 104 a 112)
        self.mapa.definir_tile(104, 15, 4)
        self.mapa.definir_tile(105, 15, 5)
        for c in range(106, 110):
            self.mapa.definir_tile(c, 15, 1)
        self.mapa.definir_tile(110, 15, 6)
        self.mapa.definir_tile(111, 15, 7)

        # Plataforma elevada na arena do chefe para facilitar ataques aéreos (colunas 122 a 126)
        for c in range(122, 127):
            self.mapa.definir_tile(c, 12, 8)

    @property
    def portal_bloqueado(self) -> bool:
        """Em fases com chefe, o Portal Arco-Íris permanece selado até o chefe ser derrotado."""
        return bool(self.chefe is not None and self.chefe.vivo)

    def atualizar(self, dt: float, heroi, sistema_particulas) -> tuple[bool, list[str]]:
        """
        Atualiza entidades e resolve interações usando apenas core/collision.py.
        Retorna (venceu_fase, eventos_de_audio).
        """
        self.tempo_nivel += dt
        if self._cooldown_aviso_portal > 0.0:
            self._cooldown_aviso_portal = max(0.0, self._cooldown_aviso_portal - dt)
        eventos: list[str] = []

        for a in self.aneis:
            a.atualizar(dt, self.mapa)
        for m in self.molas:
            m.atualizar(dt)
        for p in self.plataformas_moveis:
            p.atualizar(dt)
        for cp in self.checkpoints:
            cp.atualizar(dt)
        if self.portal:
            self.portal.atualizar(dt)
        for it in self.inimigos_terrestres:
            it.atualizar(dt)
        for iv in self.inimigos_voadores:
            iv.atualizar(dt)
        for es in self.escortes_eggmobile:
            es.atualizar(dt)
        if self.chefe:
            self.chefe.atualizar(dt)

        # Dispara troca para música de ação (Escape.wav) ao se aproximar do mini-chefe
        if self.chefe and self.chefe.vivo and not self.zona_chefe_ativada:
            if heroi.x >= self.chefe.limite_esq - 300.0:
                self.zona_chefe_ativada = True
                eventos.append("musica_chefe")

        heroi_aabb = heroi.aabb

        # 1. Coleta de Anéis (Círculo x AABB próprio)
        for anel in self.aneis:
            if anel.pode_coletar and colisao_circulo_aabb(anel.circulo, heroi_aabb).colidiu:
                anel.coletado = True
                heroi.aneis += 1
                heroi.pontuacao += 10
                sistema_particulas.emitir_faiscas_anel(anel.x, anel.y)
                eventos.append("anel")

        self.aneis = [a for a in self.aneis if not a.coletado]

        # 2. Molas (AABB x AABB próprio)
        for mola in self.molas:
            if colisao_aabb_aabb(heroi_aabb, mola.aabb).colidiu and heroi.vy >= 0.0:
                impulso = mola.acionar()
                heroi.impulsionar_mola(impulso)
                sistema_particulas.emitir_poeira(mola.x, mola.y - 12.0, 0.0, -110.0, 7)
                eventos.append("mola")

        # 3. Espinhos (AABB x AABB próprio)
        for esp in self.espinhos:
            if colisao_aabb_aabb(heroi_aabb, esp.aabb).colidiu:
                if heroi.tempo_invulneravel <= 0.0:
                    aneis_perdidos = heroi.tomar_dano()
                    eventos.append("dano")
                    if aneis_perdidos > 0:
                        self._dispersar_aneis(heroi.x, heroi.y - 18.0, aneis_perdidos)

        # 4. Inimigos comuns (Terrestres, Badniks e Escortes)
        inimigos_comuns = [
            *self.inimigos_terrestres,
            *self.inimigos_voadores,
            *self.escortes_eggmobile,
        ]
        for inim in inimigos_comuns:
            if not inim.vivo:
                continue
            if colisao_aabb_aabb(heroi_aabb, inim.aabb).colidiu:
                atacando = heroi.rolando or (heroi.vy > 30.0 and heroi.y < inim.aabb.centro_y + 10.0)
                if atacando:
                    inim.vivo = False
                    heroi.vy = -310.0
                    heroi.pontuacao += 100
                    sistema_particulas.emitir_explosao_inimigo(inim.x, inim.aabb.centro_y)
                    eventos.append("pulo")
                elif heroi.tempo_invulneravel <= 0.0:
                    aneis_perdidos = heroi.tomar_dano()
                    eventos.append("dano")
                    if aneis_perdidos > 0:
                        self._dispersar_aneis(heroi.x, heroi.y - 18.0, aneis_perdidos)

        # 5. Mini-Chefe Eggmobile
        if self.chefe and self.chefe.vivo:
            if colisao_aabb_aabb(heroi_aabb, self.chefe.aabb).colidiu:
                atacando = heroi.rolando or (heroi.vy > 0.0 and heroi.y < self.chefe.aabb.centro_y + 12.0)
                if atacando:
                    if self.chefe.receber_golpe():
                        heroi.vy = -360.0
                        heroi.vx = -math.copysign(220.0, heroi.vx if abs(heroi.vx) > 20 else 1.0)
                        sistema_particulas.emitir_explosao_inimigo(self.chefe.x, self.chefe.y, 18)
                        eventos.append("pulo")
                        if not self.chefe.vivo:
                            heroi.pontuacao += 500
                            sistema_particulas.emitir_faiscas_anel(self.chefe.x, self.chefe.y, 20)
                            if self.portal is not None:
                                sistema_particulas.emitir_faiscas_anel(self.portal.x, self.portal.y, 18)
                            eventos.append("chefe_derrotado")
                elif heroi.tempo_invulneravel <= 0.0:
                    aneis_perdidos = heroi.tomar_dano()
                    eventos.append("dano")
                    if aneis_perdidos > 0:
                        self._dispersar_aneis(heroi.x, heroi.y - 18.0, aneis_perdidos)

        # 6. Checkpoints
        for cp in self.checkpoints:
            if not cp.ativado and colisao_aabb_aabb(heroi_aabb, cp.aabb).colidiu:
                cp.ativar()
                heroi.checkpoint_x = cp.x
                heroi.checkpoint_y = cp.y - 10.0
                heroi.pontuacao += 50
                sistema_particulas.emitir_faiscas_anel(cp.x, cp.y - 44.0, 12)
                eventos.append("checkpoint")

        # 7. Portal de Vitória (Rainbow Ring) — só libera se o Chefe da fase já foi derrotado!
        if self.portal and colisao_aabb_aabb(heroi_aabb, self.portal.aabb).colidiu:
            if self.portal_bloqueado:
                # Repele o personagem de volta para a arena do chefe e emite alerta
                heroi.x = min(heroi.x, self.portal.aabb.x_min - config.LARGURA_HEROI * 0.65)
                heroi.vx = -240.0
                heroi.vy = min(heroi.vy, -140.0)
                if self._cooldown_aviso_portal <= 0.0:
                    self._cooldown_aviso_portal = 1.1
                    eventos.append("portal_bloqueado")
            else:
                return True, eventos

        return False, eventos

    def _dispersar_aneis(self, cx: float, cy: float, quantidade: int) -> None:
        qtd = min(16, quantidade)
        for i in range(qtd):
            angulo = (math.pi / (qtd + 1)) * (i + 1)
            vel = 270.0
            vx = -math.cos(angulo) * vel * 1.15
            vy = -math.sin(angulo) * vel
            self.aneis.append(AnelV2(cx, cy, disperso=True, vx=vx, vy=vy))

    def desenhar_parallax(self, renderizador: RenderizadorMatricial, cam_x: float, cam_y: float) -> None:
        """
        Renderiza o cenário de fundo em múltiplas camadas de parallax usando matrizes de visão V:
          1. Céu azul vibrante Green Hill.
          2. Fundo Green Hill (sprite47.sprite3) rolado continuamente com fator 0.25.
          3. Nuvens pixel-art (generic_platformer_tiles.png) flutuando com fator 0.14.
        """
        sup = renderizador.superficie
        largura = config.LARGURA_TELA
        altura = config.ALTURA_TELA
        sup.fill(self.cor_ceu)

        # Camada 1: Fundo Green Hill (palmeiras, cachoeira, lago) transladado via matriz de visão
        bg = self.assets.fundo_green_hill
        if bg is not None:
            bw, bh = bg.get_size()
            v_bg = matriz_visao(cam_x * 0.25, altura * 0.5, largura, altura)
            # Calcula qual tile inicial cobre a borda esquerda da tela
            offset_mundo_x = cam_x * 0.25 - largura * 0.5
            primeiro_idx = int(math.floor(offset_mundo_x / bw)) - 1
            for idx in range(primeiro_idx, primeiro_idx + 4):
                m_bg = matriz_modelo(idx * bw + bw * 0.5, altura * 0.5)
                pos = aplicar(v_bg @ m_bg, [0.0, 0.0])
                rect = bg.get_rect(center=(int(round(pos[0])), int(round(pos[1]))))
                sup.blit(bg, rect)

        # Filtro atmosférico do bioma/horário da fase (ex: entardecer, noite, crepúsculo)
        if self._camada_tint is not None:
            sup.blit(self._camada_tint, (0, 0))

        # Camada 2: Nuvens fofas do tileset com deriva lenta + parallax via matriz V
        nuvem = self.assets.props.get("nuvem")
        if nuvem is not None:
            v_nuvem = matriz_visao(cam_x * 0.14, altura * 0.5, largura, altura)
            ciclo = 2100.0
            for nx, ny, esc in self.nuvens:
                mundo_x = ((nx + self.tempo_nivel * 12.0) % ciclo)
                # Repete para cobrir toda a fase
                for bloco in range(0, 3):
                    m_n = matriz_modelo(mundo_x + bloco * ciclo - 200.0, ny, escala_x=esc, escala_y=esc)
                    pos = aplicar(v_nuvem @ m_n, [0.0, 0.0])
                    if -180 <= pos[0] <= largura + 180:
                        desenhar_sprite_matricial(sup, nuvem, m_n, v_nuvem)

    def desenhar_terreno_e_decoracoes(self, renderizador: RenderizadorMatricial, m_visao: np.ndarray, cam_x: float) -> None:
        """Renderiza decorações atrás do herói, água, tiles 32x32 e rampas texturizadas."""
        sup = renderizador.superficie
        tam = self.tamanho_tile

        # 1. Decorações (árvores, arbustos, flores, cogumelos) ancoradas ao chão
        for dec in self.decoracoes:
            sprite = self.assets.props.get(dec["tipo"])
            if sprite is None:
                continue
            dx, dy = float(dec["x"]), float(dec["y"])
            if abs(dx - cam_x) > config.LARGURA_TELA * 0.75:
                continue
            # Ancora pela base do sprite
            h_meia = sprite.get_height() * 0.5
            m_dec = matriz_modelo(dx, dy - h_meia)
            desenhar_sprite_matricial(sup, sprite, m_dec, m_visao)

        # 2. Ponte suspensa decorativa
        ponte_img = self.assets.props.get("ponte")
        if ponte_img is not None:
            for px, py in self.pontes:
                if abs(px - cam_x) <= config.LARGURA_TELA * 0.85:
                    m_ponte = matriz_modelo(px, py - 18.0)
                    desenhar_sprite_matricial(sup, ponte_img, m_ponte, m_visao)

        # 3. Tiles do terreno com culling horizontal pela câmera
        col_ini = max(0, int(math.floor((cam_x - config.LARGURA_TELA * 0.65) / tam)))
        col_fim = min(self.colunas - 1, int(math.ceil((cam_x + config.LARGURA_TELA * 0.65) / tam)))

        tiles_dict = self.assets.tiles
        rampas_dict = self.assets.rampas

        for lin in range(self.linhas):
            for col in range(col_ini, col_fim + 1):
                # Verifica se este tile pertence a uma piscina de água decorativa
                em_agua = False
                for c0, c1, l_topo in self.piscinas_agua:
                    if c0 <= col <= c1 and lin >= l_topo:
                        em_agua = True
                        tile_surf = tiles_dict.get("agua_topo" if lin == l_topo else "agua_corpo")
                        if tile_surf is not None:
                            m_tile = matriz_modelo(col * tam + tam * 0.5, lin * tam + tam * 0.5)
                            pos = aplicar(m_visao @ m_tile, [0.0, 0.0])
                            sup.blit(tile_surf, tile_surf.get_rect(center=(int(round(pos[0])), int(round(pos[1])))))
                        break
                if em_agua:
                    continue

                tipo = int(self.mapa.grid[lin, col])
                if tipo == 0:
                    continue

                m_tile = matriz_modelo(col * tam + tam * 0.5, lin * tam + tam * 0.5)
                tile_surf = None

                if tipo == 1:
                    acima = int(self.mapa.grid[lin - 1, col]) if lin > 0 else 0
                    if acima == 0:
                        tile_surf = tiles_dict.get("grama_topo" if (col % 2 == 0) else "grama_topo_alt")
                    elif lin >= 18:
                        tile_surf = tiles_dict.get("terra_fundo")
                    else:
                        tile_surf = tiles_dict.get("terra_centro" if ((col + lin) % 2 == 0) else "terra_centro_alt")
                elif tipo == 8:
                    tile_surf = tiles_dict.get("plataforma")
                elif tipo in rampas_dict:
                    tile_surf = rampas_dict[tipo]

                if tile_surf is not None:
                    pos = aplicar(m_visao @ m_tile, [0.0, 0.0])
                    sup.blit(tile_surf, tile_surf.get_rect(center=(int(round(pos[0])), int(round(pos[1])))))
                else:
                    # Fallback vetorial
                    v_quad = np.array([[-tam * 0.5, -tam * 0.5], [tam * 0.5, -tam * 0.5],
                                       [tam * 0.5, tam * 0.5], [-tam * 0.5, tam * 0.5]])
                    renderizador.desenhar_poligono(v_quad, m_tile, m_visao, config.COR_CHAO, (30, 90, 45), 1)

    def desenhar_entidades(self, renderizador: RenderizadorMatricial, m_visao: np.ndarray, alfa: float = 1.0) -> None:
        for cp in self.checkpoints:
            cp.desenhar(renderizador, m_visao)
        for mola in self.molas:
            mola.desenhar(renderizador, m_visao)
        for esp in self.espinhos:
            esp.desenhar(renderizador, m_visao)
        for plat in self.plataformas_moveis:
            plat.desenhar(renderizador, m_visao, self.assets, alfa)
        if self.portal:
            self.portal.desenhar(renderizador, m_visao, self.assets, bloqueado=self.portal_bloqueado)
        for it in self.inimigos_terrestres:
            it.desenhar(renderizador, m_visao, self.assets, alfa)
        for iv in self.inimigos_voadores:
            iv.desenhar(renderizador, m_visao, self.assets, alfa)
        for es in self.escortes_eggmobile:
            es.desenhar(renderizador, m_visao, self.assets, alfa)
        if self.chefe:
            self.chefe.desenhar(renderizador, m_visao, self.assets, alfa)
        for anel in self.aneis:
            anel.desenhar(renderizador, m_visao, self.assets, alfa)
