"""
game/level.py - Gerenciamento de Mapa de Tiles, Rampas e Parallax por Matrizes.

Carrega a fase a partir do arquivo JSON e constrói a grade de colisão e renderização.
Implementa Parallax de Múltiplas Camadas (R2 e R3) através de matrizes de visão transladadas
com fatores proporcionais à profundidade da cena.
"""

from __future__ import annotations
import json
import math
import os
import pygame
import numpy as np

import config
from core.matrix import matriz_modelo, matriz_visao
from core.renderer import RenderizadorMatricial
from game.items import Anel, Mola, Espinho, PlataformaMovel, Checkpoint, PortalVitoria
from game.enemies import InimigoTerrestre, InimigoVoador


class Mapa:
    """Grade bidimensional de tiles com suporte a rampas e heightmaps."""

    def __init__(self, colunas: int, linhas: int, tamanho_tile: int = config.TAMANHO_TILE):
        self.colunas = colunas
        self.linhas = linhas
        self.tamanho_tile = float(tamanho_tile)
        self.grid = np.zeros((linhas, colunas), dtype=np.int32)

    def definir_tile(self, col: int, lin: int, tipo: int) -> None:
        if 0 <= col < self.colunas and 0 <= lin < self.linhas:
            self.grid[lin, col] = tipo

    def obter_tile(self, col: int, lin: int) -> int:
        if 0 <= col < self.colunas and 0 <= lin < self.linhas:
            return int(self.grid[lin, col])
        return 0


class Nivel:
    """Contém todo o estado do nível: tiles, entidades, itens e parallax."""

    def __init__(self, caminho_json: str):
        self.caminho_json = caminho_json
        self.nome = "Fase"
        self.colunas = 120
        self.linhas = 20
        self.tamanho_tile = config.TAMANHO_TILE
        self.mapa = Mapa(self.colunas, self.linhas, self.tamanho_tile)

        self.posicao_inicial = (96.0, 480.0)
        self.portal: PortalVitoria | None = None
        self.checkpoints: list[Checkpoint] = []
        self.aneis: list[Anel] = []
        self.molas: list[Mola] = []
        self.espinhos: list[Espinho] = []
        self.plataformas_moveis: list[PlataformaMovel] = []
        self.inimigos_terrestres: list[InimigoTerrestre] = []
        self.inimigos_voadores: list[InimigoVoador] = []

        # Camadas de montanhas para o Parallax vetorial
        self._construir_geometria_parallax()

        # Textura opcional de tiles
        self.textura_tiles: pygame.Surface | None = None
        self._carregar_texturas()

        self._carregar_fase()

    def _carregar_texturas(self) -> None:
        caminho_tiles = os.path.join("assets", "tiles", "generic_platformer_tiles.png")
        if os.path.exists(caminho_tiles):
            try:
                self.textura_tiles = pygame.image.load(caminho_tiles).convert_alpha()
            except Exception:
                self.textura_tiles = None

    def _construir_geometria_parallax(self) -> None:
        """Cria as silhuetas poligonais das cadeias de montanhas para o fundo parallax."""
        # Camada 1: Montanhas distantes (mais lentas)
        pontos_distantes = [[-400.0, 600.0]]
        x = -400.0
        while x < 5000.0:
            pontos_distantes.append([x, 180.0 + math.sin(x * 0.003) * 80.0])
            x += 160.0
        pontos_distantes.append([5000.0, 600.0])
        self.poligono_montanhas_distantes = np.array(pontos_distantes, dtype=np.float64)

        # Camada 2: Colinas intermediárias
        pontos_colinas = [[-400.0, 600.0]]
        x = -400.0
        while x < 5000.0:
            pontos_colinas.append([x, 280.0 + math.cos(x * 0.007) * 60.0])
            x += 100.0
        pontos_colinas.append([5000.0, 600.0])
        self.poligono_colinas = np.array(pontos_colinas, dtype=np.float64)

    def _carregar_fase(self) -> None:
        with open(self.caminho_json, "r", encoding="utf-8") as f:
            dados = json.load(f)

        self.nome = dados.get("nome", "Emerald Velocity Zone")
        self.colunas = dados.get("colunas", 120)
        self.linhas = dados.get("linhas", 20)
        self.tamanho_tile = dados.get("tamanho_tile", 32)
        self.mapa = Mapa(self.colunas, self.linhas, self.tamanho_tile)

        pos_ini = dados.get("posicao_inicial", [96, 480])
        self.posicao_inicial = (float(pos_ini[0]), float(pos_ini[1]))

        # Constrói o relevo básico e rampas na grade
        self._construir_terreno_padrao()

        # Carrega itens
        for a in dados.get("aneis", []):
            self.aneis.append(Anel(a[0], a[1]))

        for m in dados.get("molas", []):
            self.molas.append(Mola(m["x"], m["y"], m.get("forca", config.FORCA_MOLA_VERTICAL)))

        for e in dados.get("espinhos", []):
            self.espinhos.append(Espinho(e["x"], e["y"], e.get("angulo", 0.0)))

        for p in dados.get("plataformas_moveis", []):
            self.plataformas_moveis.append(
                PlataformaMovel(p["x1"], p["y1"], p["x2"], p["y2"], p.get("velocidade", 60.0))
            )

        for it in dados.get("inimigos_terrestres", []):
            self.inimigos_terrestres.append(
                InimigoTerrestre(it["x"], it["y"], it["limite_esq"], it["limite_dir"], it.get("velocidade", 50.0))
            )

        for iv in dados.get("inimigos_voadores", []):
            self.inimigos_voadores.append(
                InimigoVoador(iv["x"], iv["y"], iv["limite_esq"], iv["limite_dir"], iv.get("velocidade", 65.0))
            )

        for cp in dados.get("checkpoints", []):
            self.checkpoints.append(Checkpoint(cp[0], cp[1]))

        portal_pos = dados.get("portal_vitoria", [3680, 448])
        self.portal = PortalVitoria(portal_pos[0], portal_pos[1])

    def _construir_terreno_padrao(self) -> None:
        """Gera um layout dinâmico com retas planas, encostas de 45° e rampas suaves de 22.5°."""
        tam = self.tamanho_tile

        # Linha 16 (y = 512) é o piso contínuo
        for col in range(self.colunas):
            for lin in range(16, self.linhas):
                self.mapa.definir_tile(col, lin, 1)

        # Colina 1 (45°): entre as colunas 16 e 24
        # Col 16: rampa subindo (/)
        self.mapa.definir_tile(16, 15, 2)
        # Col 17 a 20: topo plano
        for c in (17, 18, 19, 20):
            self.mapa.definir_tile(c, 15, 1)
        # Col 21: rampa descendo (\)
        self.mapa.definir_tile(21, 15, 3)

        # Grande Encosta Suave de Alta Velocidade (22.5°): colunas 45 a 58
        # Subida suave
        self.mapa.definir_tile(45, 15, 4)  # 22.5° parte baixa
        self.mapa.definir_tile(46, 15, 5)  # 22.5° parte alta
        self.mapa.definir_tile(47, 14, 4)  # sobe mais um nível
        self.mapa.definir_tile(48, 14, 5)
        # Topo elevado da colina
        for c in range(49, 54):
            self.mapa.definir_tile(c, 14, 1)
            self.mapa.definir_tile(c, 15, 1)
        # Descida veloz para rolamento (descida suave)
        self.mapa.definir_tile(54, 14, 6)
        self.mapa.definir_tile(55, 14, 7)
        self.mapa.definir_tile(56, 15, 6)
        self.mapa.definir_tile(57, 15, 7)

        # Plataforma suspensa intermediária: colunas 75 a 84
        for c in range(75, 84):
            self.mapa.definir_tile(c, 11, 8)  # semi-sólida

        # Pequena colina final com mola: colunas 95 a 102
        self.mapa.definir_tile(95, 15, 2)
        for c in range(96, 100):
            self.mapa.definir_tile(c, 15, 1)
        self.mapa.definir_tile(100, 15, 3)

    def atualizar(self, dt: float, heroi, sistema_particulas) -> bool:
        """
        Atualiza todos os elementos do nível e processa interações com o herói.
        Retorna True se o jogador alcançou o Portal de Vitória.
        """
        # Atualiza itens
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

        # ----------------------------------------------------------------------
        # Colisão do Herói com Elementos
        # ----------------------------------------------------------------------
        heroi_aabb = heroi.aabb

        # 1. Coleta de Anéis
        for anel in self.aneis:
            if not anel.coletado:
                # Distância círculo x centro do herói
                dist_anel = math.hypot(heroi.x - anel.x, (heroi.y - 18.0) - anel.y)
                if dist_anel < anel.raio_colisao + 16.0:
                    anel.coletado = True
                    heroi.aneis += 1
                    sistema_particulas.emitir_faiscas_anel(anel.x, anel.y)

        # Remove anéis coletados
        self.aneis = [a for a in self.aneis if not a.coletado]

        # 2. Molas
        for mola in self.molas:
            # Herói pisando no topo da mola com velocidade para baixo
            if (heroi_aabb.x_max > mola.aabb.x_min and heroi_aabb.x_min < mola.aabb.x_max and
                    abs(heroi.y - mola.aabb.y_min) < 14.0 and heroi.vy >= 0.0):
                impulso = mola.acionar()
                heroi.impulsionar_mola(impulso)
                sistema_particulas.emitir_poeira(mola.x, mola.y - 12.0, 0.0, -100.0, 6)

        # 3. Espinhos
        for espinho in self.espinhos:
            if (heroi_aabb.x_max > espinho.aabb.x_min and heroi_aabb.x_min < espinho.aabb.x_max and
                    heroi_aabb.y_max > espinho.aabb.y_min and heroi_aabb.y_min < espinho.aabb.y_max):
                aneis_perdidos = heroi.tomar_dano()
                if aneis_perdidos > 0:
                    self._dispersar_aneis(heroi.x, heroi.y - 16.0, aneis_perdidos)

        # 4. Inimigos Terrestres
        for it in self.inimigos_terrestres:
            if it.vivo:
                if (heroi_aabb.x_max > it.aabb.x_min and heroi_aabb.x_min < it.aabb.x_max and
                        heroi_aabb.y_max > it.aabb.y_min and heroi_aabb.y_min < it.aabb.y_max):
                    # Se atingir caindo ou no rolamento
                    if heroi.rolando or (heroi.vy > 50.0 and heroi.y < it.aabb.y_min + 12.0):
                        it.vivo = False
                        heroi.vy = -260.0  # Quique de combate
                        sistema_particulas.emitir_explosao_inimigo(it.x, it.y - 12.0)
                    else:
                        aneis_perdidos = heroi.tomar_dano()
                        if aneis_perdidos > 0:
                            self._dispersar_aneis(heroi.x, heroi.y - 16.0, aneis_perdidos)

        # 5. Inimigos Voadores
        for iv in self.inimigos_voadores:
            if iv.vivo:
                if (heroi_aabb.x_max > iv.aabb.x_min and heroi_aabb.x_min < iv.aabb.x_max and
                        heroi_aabb.y_max > iv.aabb.y_min and heroi_aabb.y_min < iv.aabb.y_max):
                    if heroi.rolando or (heroi.vy > 0.0 and heroi.y < iv.aabb.y_min + 10.0):
                        iv.vivo = False
                        heroi.vy = -280.0
                        sistema_particulas.emitir_explosao_inimigo(iv.x, iv.y)
                    else:
                        aneis_perdidos = heroi.tomar_dano()
                        if aneis_perdidos > 0:
                            self._dispersar_aneis(heroi.x, heroi.y - 16.0, aneis_perdidos)

        # 6. Checkpoints
        for cp in self.checkpoints:
            if not cp.ativado:
                if (heroi_aabb.x_max > cp.aabb.x_min and heroi_aabb.x_min < cp.aabb.x_max and
                        heroi_aabb.y_max > cp.aabb.y_min and heroi_aabb.y_min < cp.aabb.y_max):
                    cp.ativar()
                    heroi.checkpoint_x = cp.x
                    heroi.checkpoint_y = cp.y - 10.0
                    sistema_particulas.emitir_faiscas_anel(cp.x, cp.y - 32.0, 10)

        # 7. Portal de Vitória
        if self.portal:
            if (heroi_aabb.x_max > self.portal.aabb.x_min and heroi_aabb.x_min < self.portal.aabb.x_max and
                    heroi_aabb.y_max > self.portal.aabb.y_min and heroi_aabb.y_min < self.portal.aabb.y_max):
                return True

        return False

    def _dispersar_aneis(self, centro_x: float, centro_y: float, quantidade: int) -> None:
        """Gera anéis saltitantes espalhados em leque com física balística ao tomar dano."""
        qtd = min(16, quantidade)  # Limite máximo de dispersão
        for i in range(qtd):
            angulo = (math.pi / (qtd + 1)) * (i + 1)
            velocidade = 260.0
            vx = -math.cos(angulo) * velocidade * 1.2
            vy = -math.sin(angulo) * velocidade
            self.aneis.append(Anel(centro_x, centro_y, disperso=True, vx=vx, vy=vy))

    def desenhar_parallax(self, renderizador: RenderizadorMatricial, cam_x: float, cam_y: float) -> None:
        """
        Desenha o fundo com Parallax de Múltiplas Camadas (R2 e R3):
        Usa matrizes de visão com deslocamento atenuado para criar sensação de profundidade infinita.
        """
        largura = config.LARGURA_TELA
        altura = config.ALTURA_TELA

        # Camada 1: Céu com gradiente e montanhas distantes (fator 0.1)
        v_distante = matriz_visao(cam_x * 0.1, cam_y * 0.05, largura, altura)
        renderizador.desenhar_poligono(
            vertices_locais=self.poligono_montanhas_distantes,
            m_modelo=matriz_modelo(0.0, 0.0),
            m_visao=v_distante,
            cor_preenchimento=(40, 50, 75),
            cor_borda=None
        )

        # Camada 2: Colinas intermediárias (fator 0.3)
        v_colinas = matriz_visao(cam_x * 0.3, cam_y * 0.15, largura, altura)
        renderizador.desenhar_poligono(
            vertices_locais=self.poligono_colinas,
            m_modelo=matriz_modelo(0.0, 0.0),
            m_visao=v_colinas,
            cor_preenchimento=(35, 75, 65),
            cor_borda=None
        )

    def desenhar_terreno(self, renderizador: RenderizadorMatricial, m_visao: np.ndarray) -> None:
        """
        Renderiza os blocos do cenário e as rampas utilizando primitivas geométricas transformadas.
        """
        tam = self.tamanho_tile

        # Vértices locais para cada tipo de primitiva de terreno
        v_quadrado = np.array([[0.0, 0.0], [tam, 0.0], [tam, tam], [0.0, tam]])
        v_rampa_sobe_45 = np.array([[0.0, tam], [tam, 0.0], [tam, tam]])
        v_rampa_desce_45 = np.array([[0.0, 0.0], [tam, tam], [0.0, tam]])

        v_rampa_sobe_suave_1 = np.array([[0.0, tam], [tam, tam * 0.5], [tam, tam]])
        v_rampa_sobe_suave_2 = np.array([[0.0, tam * 0.5], [tam, 0.0], [tam, tam], [0.0, tam]])

        v_rampa_desce_suave_1 = np.array([[0.0, 0.0], [tam, tam * 0.5], [tam, tam], [0.0, tam]])
        v_rampa_desce_suave_2 = np.array([[0.0, tam * 0.5], [tam, tam], [0.0, tam]])

        for lin in range(self.linhas):
            for col in range(self.colunas):
                tipo = self.mapa.grid[lin, col]
                if tipo == 0:
                    continue

                m_tile = matriz_modelo(col * tam, lin * tam)

                if tipo == 1 or tipo == 8:
                    renderizador.desenhar_poligono(
                        v_quadrado, m_tile, m_visao,
                        config.COR_CHAO if tipo == 1 else config.COR_PLATAFORMA,
                        (30, 90, 45) if tipo == 1 else (100, 60, 30), 1
                    )
                elif tipo == 2:
                    renderizador.desenhar_poligono(v_rampa_sobe_45, m_tile, m_visao, config.COR_RAMPA, (40, 120, 60), 1)
                elif tipo == 3:
                    renderizador.desenhar_poligono(v_rampa_desce_45, m_tile, m_visao, config.COR_RAMPA, (40, 120, 60), 1)
                elif tipo == 4:
                    renderizador.desenhar_poligono(v_rampa_sobe_suave_1, m_tile, m_visao, config.COR_RAMPA, (40, 120, 60), 1)
                elif tipo == 5:
                    renderizador.desenhar_poligono(v_rampa_sobe_suave_2, m_tile, m_visao, config.COR_RAMPA, (40, 120, 60), 1)
                elif tipo == 6:
                    renderizador.desenhar_poligono(v_rampa_desce_suave_1, m_tile, m_visao, config.COR_RAMPA, (40, 120, 60), 1)
                elif tipo == 7:
                    renderizador.desenhar_poligono(v_rampa_desce_suave_2, m_tile, m_visao, config.COR_RAMPA, (40, 120, 60), 1)

    def desenhar_itens_e_inimigos(self, renderizador: RenderizadorMatricial, m_visao: np.ndarray, alfa: float = 1.0) -> None:
        """Renderiza todas as entidades e itens interativos na ordem correta."""
        for cp in self.checkpoints:
            cp.desenhar(renderizador, m_visao)

        for mola in self.molas:
            mola.desenhar(renderizador, m_visao)

        for esp in self.espinhos:
            esp.desenhar(renderizador, m_visao)

        for plat in self.plataformas_moveis:
            plat.desenhar(renderizador, m_visao, alfa)

        if self.portal:
            self.portal.desenhar(renderizador, m_visao)

        for it in self.inimigos_terrestres:
            it.desenhar(renderizador, m_visao)

        for iv in self.inimigos_voadores:
            iv.desenhar(renderizador, m_visao)

        for anel in self.aneis:
            anel.desenhar(renderizador, m_visao, alfa)

