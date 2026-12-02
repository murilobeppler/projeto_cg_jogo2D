"""
game_v2/player_v2.py - Protagonista Animado por Sprite Sheet + Matrizes 3x3 (Versão 2).

Combina a física de alta velocidade baseada em momentum do Sonic Physics Guide (config.py)
com animações completas por sprite sheet controladas pelo tempo do loop:
  - idle, run (velocidade proporcional ao momentum), super_run (peel-out),
    roll_ground (spindash), roll_air (bola giratória), jump, land, hurt.
  - Todas as transformações (translação, rotação nas rampas/rolamento, reflexão horizontal
    e squash & stretch elástico) passam estritamente pela matriz de modelo M = T · R · S.
  - Detecção de colisão 100% própria via core/collision.py (incluindo plataformas móveis).
"""

from __future__ import annotations
import math
import numpy as np

import config
from core.matrix import matriz_modelo
from core.collision import (
    AABB,
    criar_aabb_por_centro,
    obter_altura_solo_tile,
    obter_tiles_vizinhos,
)
from core.renderer import RenderizadorMatricial
from game_v2.assets_loader import BancoAssetsV2, desenhar_sprite_matricial


class HeroiV2:
    """Protagonista com física de momentum, rampas, plataformas móveis e sprites animados."""

    def __init__(self, pos_x: float, pos_y: float):
        self.x = float(pos_x)
        self.y = float(pos_y)
        self.x_anterior = float(pos_x)
        self.y_anterior = float(pos_y)

        self.vx = 0.0
        self.vy = 0.0

        # Estados físicos
        self.no_chao = False
        self.rolando = False
        self.olhando_direita = True
        self.angulo_corpo = 0.0
        self.angulo_rampa = 0.0

        # Squash & Stretch via matriz S(sx, sy)
        self.escala_x = 1.0
        self.escala_y = 1.0

        # Temporizadores de animação
        self.tempo_animacao = 0.0
        self.tempo_pouso = 0.0
        self.tempo_dano_pose = 0.0
        self.estado_animacao = "idle"

        # Status de gameplay
        self.aneis = 0
        self.pontuacao = 0
        self.vidas = 3
        self.tempo_invulneravel = 0.0
        self.esta_vivo = True

        self.checkpoint_x = float(pos_x)
        self.checkpoint_y = float(pos_y)

    @property
    def aabb(self) -> AABB:
        altura = config.ALTURA_HEROI_ROLANDO if self.rolando else config.ALTURA_HEROI_PE
        cy = self.y - altura * 0.5
        return criar_aabb_por_centro(self.x, cy, config.LARGURA_HEROI, altura)

    def obter_matriz_modelo(self, alfa: float = 1.0) -> np.ndarray:
        """Gera a Matriz de Modelo M = T · R · S interpolada para o frame atual."""
        pos_x = self.x_anterior + (self.x - self.x_anterior) * alfa
        pos_y = self.y_anterior + (self.y - self.y_anterior) * alfa

        altura = config.ALTURA_HEROI_ROLANDO if self.rolando else config.ALTURA_HEROI_PE
        centro_y = pos_y - altura * 0.5

        sx = self.escala_x if self.olhando_direita else -self.escala_x
        sy = self.escala_y

        # No rolamento no chão (spindash com poeira), alinha à rampa sem girar de cabeça para baixo;
        # no ar (bola giratória), aplica a rotação contínua de spin!
        angulo = self.angulo_rampa if (self.rolando and self.no_chao) else self.angulo_corpo

        return matriz_modelo(
            pos_x=pos_x,
            pos_y=centro_y,
            angulo_rad=angulo,
            escala_x=sx,
            escala_y=sy,
            pivo_x=0.0,
            pivo_y=0.0
        )

    def atualizar_fisica(
        self,
        dt: float,
        entrada,
        mapa,
        plataformas_moveis: list | None = None
    ) -> list[tuple[float, float, float, float]]:
        """Executa um passo fixo de 1/60 s de física, colisão e máquina de estados de animação."""
        self.x_anterior = self.x
        self.y_anterior = self.y

        particulas_geradas: list[tuple[float, float, float, float]] = []

        if self.tempo_invulneravel > 0.0:
            self.tempo_invulneravel = max(0.0, self.tempo_invulneravel - dt)
        if self.tempo_pouso > 0.0:
            self.tempo_pouso = max(0.0, self.tempo_pouso - dt)
        if self.tempo_dano_pose > 0.0:
            self.tempo_dano_pose = max(0.0, self.tempo_dano_pose - dt)

        eixo_x = entrada.eixo_horizontal
        quer_rolar = entrada.quer_rolar
        pulo_apenas = entrada.pulo_apenas_pressionado
        pulo_mantido = entrada.pulo_mantido

        if eixo_x > 0:
            self.olhando_direita = True
        elif eixo_x < 0:
            self.olhando_direita = False

        # ------------------------------------------------------------------
        # 1. Momentum Horizontal (Solo vs Ar)
        # ------------------------------------------------------------------
        if self.no_chao:
            if quer_rolar and not self.rolando and abs(self.vx) >= config.VELOCIDADE_MIN_ROLAMENTO:
                self.rolando = True
                self.escala_x = 1.15
                self.escala_y = 0.85

            if self.rolando:
                sin_rampa = math.sin(self.angulo_rampa)
                if abs(sin_rampa) > 0.01:
                    descendo = (self.vx * sin_rampa) > 0.0
                    fator = (
                        config.FATOR_RAMPA_ROLAMENTO_DESCIDA
                        if descendo
                        else config.FATOR_RAMPA_ROLAMENTO_SUBIDA
                    )
                    self.vx += sin_rampa * fator * dt

                if (eixo_x > 0 and self.vx < 0) or (eixo_x < 0 and self.vx > 0):
                    self.vx -= math.copysign(config.DESACELERACAO_ROLAMENTO * dt, self.vx)
                else:
                    self.vx -= math.copysign(min(abs(self.vx), config.ATRITO_ROLAMENTO * dt), self.vx)

                if abs(self.vx) > 120.0:
                    particulas_geradas.append((self.x, self.y, -math.copysign(40.0, self.vx), -25.0))

                if abs(self.vx) < 18.0 and not quer_rolar:
                    self.rolando = False
            else:
                sin_rampa = math.sin(self.angulo_rampa)
                if abs(sin_rampa) > 0.01:
                    self.vx += sin_rampa * config.FATOR_RAMPA_CORRIDA * dt

                if eixo_x != 0:
                    if (eixo_x > 0 and self.vx < 0) or (eixo_x < 0 and self.vx > 0):
                        self.vx += eixo_x * config.DESACELERACAO_CHAO * dt
                        if abs(self.vx) > 95.0:
                            particulas_geradas.append((self.x, self.y, -eixo_x * 90.0, -35.0))
                    elif abs(self.vx) < config.VELOCIDADE_MAXIMA_BASE:
                        self.vx += eixo_x * config.ACELERACAO_CHAO * dt
                        if abs(self.vx) > config.VELOCIDADE_MAXIMA_BASE:
                            self.vx = math.copysign(config.VELOCIDADE_MAXIMA_BASE, self.vx)
                else:
                    self.vx -= math.copysign(min(abs(self.vx), config.ATRITO_CHAO * dt), self.vx)

            if pulo_apenas:
                self.vy = config.FORCA_PULO
                self.no_chao = False
                self.rolando = True
                self.escala_x = 0.78
                self.escala_y = 1.32
                particulas_geradas.append((self.x, self.y, 0.0, -30.0))
        else:
            self.vy += config.GRAVIDADE * dt
            if self.vy > config.VELOCIDADE_QUEDA_TERMINAL:
                self.vy = config.VELOCIDADE_QUEDA_TERMINAL

            if not pulo_mantido and self.vy < config.CORTE_PULO:
                self.vy = config.CORTE_PULO

            if eixo_x != 0:
                self.vx += eixo_x * config.ACELERACAO_AEREA * dt
                if abs(self.vx) > config.VELOCIDADE_MAXIMA_BASE:
                    self.vx = math.copysign(
                        max(abs(self.vx) - config.ATRITO_CHAO * dt, config.VELOCIDADE_MAXIMA_BASE),
                        self.vx
                    )

        if abs(self.vx) > config.VELOCIDADE_ABSOLUTA_MAX:
            self.vx = math.copysign(config.VELOCIDADE_ABSOLUTA_MAX, self.vx)

        # ------------------------------------------------------------------
        # 2. Integração + Colisões (Terreno, Rampas e Plataformas Móveis)
        # ------------------------------------------------------------------
        self.x += self.vx * dt
        # Mantém dentro dos limites horizontais do mapa
        largura_mapa = mapa.colunas * config.TAMANHO_TILE
        if self.x < 16.0:
            self.x = 16.0
            self.vx = max(0.0, self.vx)
        elif self.x > largura_mapa - 16.0:
            self.x = largura_mapa - 16.0
            self.vx = min(0.0, self.vx)

        self._resolver_colisao_horizontal(mapa)

        vy_antes_impacto = self.vy
        era_no_chao = self.no_chao
        y_antes = self.y
        self.y += self.vy * dt
        self._resolver_colisao_vertical(mapa, y_antes)

        # Colisão com o topo de plataformas móveis (permite subir e ser transportado!)
        if plataformas_moveis and self.vy >= 0.0:
            self._resolver_plataformas_moveis(plataformas_moveis, y_antes)

        if not era_no_chao and self.no_chao:
            impacto = min(1.38, max(1.08, abs(vy_antes_impacto) / 280.0))
            self.escala_x = impacto
            self.escala_y = 1.0 / impacto
            self.tempo_pouso = 0.09
            if abs(self.vx) < config.VELOCIDADE_MIN_ROLAMENTO or not quer_rolar:
                self.rolando = False

        # Queda em buraco / abismo
        if self.y > (mapa.linhas + 3) * config.TAMANHO_TILE:
            self._perder_vida_ou_renascer()

        # ------------------------------------------------------------------
        # 3. Recuperação Elástica da Escala, Rotação e Estado de Animação
        # ------------------------------------------------------------------
        self.escala_x += (1.0 - self.escala_x) * 14.0 * dt
        self.escala_y += (1.0 - self.escala_y) * 14.0 * dt

        if self.rolando and not self.no_chao:
            vel_ang = (self.vx / config.RAIO_HEROI_ROLANDO) * 1.6
            if abs(vel_ang) < 8.0:
                vel_ang = 12.0 if self.olhando_direita else -12.0
            self.angulo_corpo += vel_ang * dt
        elif self.no_chao:
            self.angulo_corpo += (self.angulo_rampa - self.angulo_corpo) * 18.0 * dt
        else:
            self.angulo_corpo += (0.0 - self.angulo_corpo) * 10.0 * dt

        self._atualizar_estado_animacao(dt)
        return particulas_geradas

    def _atualizar_estado_animacao(self, dt: float) -> None:
        if self.tempo_dano_pose > 0.0:
            self.estado_animacao = "hurt"
            self.tempo_animacao += dt * 6.0
        elif not self.no_chao:
            if self.rolando:
                self.estado_animacao = "roll_air"
                self.tempo_animacao += dt * 16.0
            else:
                self.estado_animacao = "jump"
                self.tempo_animacao += dt * 10.0
        elif self.rolando:
            self.estado_animacao = "roll_ground"
            self.tempo_animacao += dt * max(10.0, abs(self.vx) * 0.045)
        elif self.tempo_pouso > 0.0 and abs(self.vx) < 90.0:
            self.estado_animacao = "land"
            self.tempo_animacao += dt * 8.0
        elif abs(self.vx) >= 305.0:
            self.estado_animacao = "super_run"
            self.tempo_animacao += dt * max(14.0, abs(self.vx) * 0.048)
        elif abs(self.vx) >= 18.0:
            self.estado_animacao = "run"
            self.tempo_animacao += dt * max(7.0, abs(self.vx) * 0.042)
        else:
            self.estado_animacao = "idle"
            self.tempo_animacao += dt * 3.5

    def _resolver_colisao_horizontal(self, mapa) -> None:
        caixa = self.aabb
        tam = config.TAMANHO_TILE
        tiles_rampa = (2, 3, 4, 5, 6, 7)

        for col, lin in obter_tiles_vizinhos(caixa, tam, mapa.colunas, mapa.linhas):
            if mapa.obter_tile(col, lin) == 1:
                tile_aabb = AABB(col * tam, lin * tam, (col + 1) * tam, (lin + 1) * tam)

                # Se houver uma rampa conectada lateralmente ou logo acima deste bloco sólido,
                # o degrau faz parte da transição da rampa (não deve atuar como parede bloqueando vx).
                viz_esq = mapa.obter_tile(col - 1, lin)
                viz_dir = mapa.obter_tile(col + 1, lin)
                viz_cima = mapa.obter_tile(col, lin - 1)
                if (
                    (self.vx > 0 and viz_esq in tiles_rampa)
                    or (self.vx < 0 and viz_dir in tiles_rampa)
                    or viz_cima in tiles_rampa
                ):
                    continue

                # Se o personagem está sobre uma rampa e a altura do degrau é pequena, deixa o sensor vertical subir
                penetracao_topo = caixa.y_max - tile_aabb.y_min
                if abs(self.angulo_rampa) > 0.05 and 0.0 <= penetracao_topo <= tam * 0.65:
                    continue

                if (
                    caixa.x_max > tile_aabb.x_min
                    and caixa.x_min < tile_aabb.x_max
                    and caixa.y_max > tile_aabb.y_min + 6.0
                    and caixa.y_min < tile_aabb.y_max - 4.0
                ):
                    if self.vx > 0:
                        self.x = tile_aabb.x_min - config.LARGURA_HEROI * 0.5
                        self.vx = 0.0
                    elif self.vx < 0:
                        self.x = tile_aabb.x_max + config.LARGURA_HEROI * 0.5
                        self.vx = 0.0
                    caixa = self.aabb

    def _resolver_colisao_vertical(self, mapa, y_antes: float) -> None:
        tam = config.TAMANHO_TILE
        estava_no_chao = self.no_chao
        self.no_chao = False
        self.angulo_rampa = 0.0

        offset_sensores = config.LARGURA_HEROI * 0.38
        sensores_x = (self.x - offset_sensores, self.x + offset_sensores)

        melhor_solo_y = 1e9
        encontrou_solo = False
        angulos_detectados: list[float] = []

        for sx in sensores_x:
            col = int(math.floor(sx / tam))
            lin_pe = int(math.floor((self.y + 2.0) / tam))

            melhor_sensor_y = 1e9
            melhor_sensor_ang: float | None = None

            for lin in (lin_pe - 1, lin_pe, lin_pe + 1):
                if 0 <= col < mapa.colunas and 0 <= lin < mapa.linhas:
                    tipo_tile = mapa.obter_tile(col, lin)
                    if tipo_tile > 0:
                        # Ignora blocos sólidos soterrados logo abaixo de outro tile sólido/rampa
                        if tipo_tile == 1 and lin > 0 and mapa.obter_tile(col, lin - 1) in (1, 2, 3, 4, 5, 6, 7):
                            continue

                        # Plataforma semi-sólida (tipo 8): só colide vindo de cima!
                        if tipo_tile == 8 and y_antes > (lin * tam) + 8.0:
                            continue

                        x_local = sx - (col * tam)
                        dados_solo = obter_altura_solo_tile(tipo_tile, x_local, tam)
                        if dados_solo is not None:
                            y_local_solo, ang = dados_solo
                            y_solo_mundo = (lin * tam) + y_local_solo

                            dist_vertical = self.y - y_solo_mundo
                            tolerancia_snap = 16.0 if estava_no_chao else 6.0

                            if -tolerancia_snap <= dist_vertical <= 20.0 and self.vy >= 0.0:
                                if y_solo_mundo < melhor_sensor_y:
                                    melhor_sensor_y = y_solo_mundo
                                    melhor_sensor_ang = ang

            if melhor_sensor_ang is not None:
                if melhor_sensor_y < melhor_solo_y:
                    melhor_solo_y = melhor_sensor_y
                    encontrou_solo = True
                angulos_detectados.append(melhor_sensor_ang)

        if encontrou_solo:
            self.y = melhor_solo_y
            self.vy = 0.0
            self.no_chao = True
            if angulos_detectados:
                self.angulo_rampa = float(np.mean(angulos_detectados))

        # Colisão de teto
        if self.vy < 0.0:
            altura = config.ALTURA_HEROI_ROLANDO if self.rolando else config.ALTURA_HEROI_PE
            topo_y = self.y - altura
            col_centro = int(math.floor(self.x / tam))
            lin_topo = int(math.floor(topo_y / tam))
            if 0 <= col_centro < mapa.colunas and 0 <= lin_topo < mapa.linhas:
                if mapa.obter_tile(col_centro, lin_topo) == 1:
                    self.y = (lin_topo + 1) * tam + altura
                    self.vy = 0.0

    def _resolver_plataformas_moveis(self, plataformas_moveis: list, y_antes: float) -> None:
        caixa = self.aabb
        for plat in plataformas_moveis:
            pa = plat.aabb
            if caixa.x_max > pa.x_min + 2.0 and caixa.x_min < pa.x_max - 2.0:
                topo_plat = pa.y_min
                if y_antes <= topo_plat + 10.0 and self.y >= topo_plat - 4.0 and self.y <= topo_plat + 16.0:
                    self.y = topo_plat
                    self.vy = 0.0
                    self.no_chao = True
                    self.angulo_rampa = 0.0
                    # Carrega o protagonista junto com o movimento da plataforma!
                    self.x += plat.dx
                    return

    def tomar_dano(self) -> int:
        if self.tempo_invulneravel > 0.0:
            return 0

        if self.aneis > 0:
            aneis_perdidos = self.aneis
            self.aneis = 0
            self.tempo_invulneravel = config.TEMPO_INVULNERABILIDADE
            self.tempo_dano_pose = 0.55
            self.vy = config.PULO_RECUO_DANO
            self.vx = -config.FORCA_RECUO_DANO if self.olhando_direita else config.FORCA_RECUO_DANO
            self.no_chao = False
            self.rolando = False
            return aneis_perdidos
        else:
            self._perder_vida_ou_renascer()
            return 0

    def _perder_vida_ou_renascer(self) -> None:
        self.vidas -= 1
        self.tempo_invulneravel = config.TEMPO_INVULNERABILIDADE
        if self.vidas > 0:
            self.x = self.checkpoint_x
            self.y = self.checkpoint_y
            self.x_anterior = self.x
            self.y_anterior = self.y
            self.vx = 0.0
            self.vy = 0.0
            self.rolando = False
            self.no_chao = False
        else:
            self.esta_vivo = False

    def impulsionar_mola(self, forca_y: float = config.FORCA_MOLA_VERTICAL) -> None:
        self.vy = forca_y
        self.no_chao = False
        self.rolando = False
        self.escala_x = 0.72
        self.escala_y = 1.42

    def desenhar(
        self,
        renderizador: RenderizadorMatricial,
        m_visao: np.ndarray,
        assets: BancoAssetsV2,
        alfa: float = 1.0
    ) -> None:
        if self.tempo_invulneravel > 0.0 and int(self.tempo_invulneravel * 16.0) % 2 == 0:
            return

        m_modelo = self.obter_matriz_modelo(alfa)
        frames = assets.heroi_animacoes.get(self.estado_animacao) or assets.heroi_animacoes.get("idle")
        if frames:
            idx = int(self.tempo_animacao) % len(frames)
            desenhar_sprite_matricial(renderizador.superficie, frames[idx], m_modelo, m_visao)
        else:
            # Fallback vetorial
            renderizador.desenhar_circulo_primitiva(
                14.0, m_modelo, m_visao, config.COR_HEROI, (255, 255, 255), 2
            )
