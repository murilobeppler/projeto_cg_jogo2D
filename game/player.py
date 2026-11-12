"""
game/player.py - Protagonista AERO: Física de Momentum, Rolamento e Matrizes.

Implementa a mecânica clássica de alta velocidade inspirada no Sonic Physics Guide:
  - Aceleração progressiva, frenagem rápida com derrapagem e inércia contínua.
  - Pulo de altura variável e rolamento cinético (com conservação de momentum).
  - Slope Physics com ganho massivo de aceleração em declives.
  - Animação puramente geométrica por matrizes (squash & stretch, rotação contínua e alinhamento).
  - Detecção de colisão matemática própria com o relevo e rampas.
"""

from __future__ import annotations
import math
import numpy as np
import pygame

import config
from core.matrix import matriz_modelo
from core.collision import AABB, criar_aabb_por_centro, obter_altura_solo_tile, obter_tiles_vizinhos
from core.renderer import RenderizadorMatricial


class Heroi:
    """Protagonista Aero: manipulador de momentum cinético e energia vetorial."""

    def __init__(self, pos_x: float, pos_y: float):
        self.x = float(pos_x)
        self.y = float(pos_y)
        self.x_anterior = float(pos_x)
        self.y_anterior = float(pos_y)

        self.vx = 0.0
        self.vy = 0.0

        # Estados de locomoção
        self.no_chao = False
        self.rolando = False
        self.olhando_direita = True
        self.angulo_corpo = 0.0
        self.angulo_rampa = 0.0

        # Transformações de escala (Squash and Stretch)
        self.escala_x = 1.0
        self.escala_y = 1.0

        # Status de jogo
        self.aneis = 0
        self.vidas = 3
        self.tempo_invulneravel = 0.0
        self.esta_vivo = True

        # Checkpoint de renascimento
        self.checkpoint_x = float(pos_x)
        self.checkpoint_y = float(pos_y)

        # Polígonos vetoriais locais do personagem (no espaço do modelo)
        self._construir_geometria_local()

    def _construir_geometria_local(self) -> None:
        """Define os vértices das formas geométricas do herói em torno da origem (0, 0)."""
        # Corpo em pé (cápsula / polígono aerodinâmico)
        self.vertices_corpo_pe = np.array([
            [-10.0, -18.0],
            [  0.0, -22.0],
            [ 10.0, -18.0],
            [ 12.0,   2.0],
            [  8.0,  16.0],
            [ -8.0,  16.0],
            [-12.0,   2.0],
        ], dtype=np.float64)

        # Viseira / Olho biométrico
        self.vertices_viseira = np.array([
            [ 2.0, -14.0],
            [11.0, -14.0],
            [12.0,  -8.0],
            [ 2.0,  -8.0],
        ], dtype=np.float64)

        # Faixas de energia nas costas (antena/crista cinética)
        self.vertices_crista = np.array([
            [-8.0, -16.0],
            [-18.0, -10.0],
            [-10.0,  -4.0],
            [-16.0,   4.0],
            [-6.0,    6.0],
        ], dtype=np.float64)

        # Forma de orbe de rolamento (octógono regular de raio 13)
        angulos = np.linspace(0.0, 2.0 * math.pi, 8, endpoint=False)
        raio = config.RAIO_HEROI_ROLANDO
        self.vertices_esfera_rolamento = np.column_stack([
            raio * np.cos(angulos),
            raio * np.sin(angulos)
        ])

    @property
    def aabb(self) -> AABB:
        """Gera a Bounding Box mundial atual do herói para testes de colisão."""
        if self.rolando:
            altura = config.ALTURA_HEROI_ROLANDO
            # Ao rolar, o centro fica levemente mais próximo do chão
            cy = self.y - altura * 0.5
        else:
            altura = config.ALTURA_HEROI_PE
            cy = self.y - altura * 0.5
        return criar_aabb_por_centro(self.x, cy, config.LARGURA_HEROI, altura)

    def obter_matriz_modelo(self, alfa: float = 1.0) -> np.ndarray:
        """
        Gera a Matriz de Modelo M = T · R · S · T(-pivô) interpolada para o quadro atual.
        """
        # Interpolação de posição entre quadros de física
        pos_x = self.x_anterior + (self.x - self.x_anterior) * alfa
        pos_y = self.y_anterior + (self.y - self.y_anterior) * alfa

        # Se estiver em pé, pivô é o centro do corpo; se rolando, centro da esfera
        altura = config.ALTURA_HEROI_ROLANDO if self.rolando else config.ALTURA_HEROI_PE
        centro_y = pos_y - altura * 0.5

        # Orientação horizontal por escala espelhada (sx negativo se olhando para a esquerda)
        sx = self.escala_x if self.olhando_direita else -self.escala_x
        sy = self.escala_y

        return matriz_modelo(
            pos_x=pos_x,
            pos_y=centro_y,
            angulo_rad=self.angulo_corpo,
            escala_x=sx,
            escala_y=sy,
            pivo_x=0.0,
            pivo_y=0.0
        )

    def atualizar_fisica(self, dt: float, entrada, mapa) -> list[tuple[float, float, float, float]]:
        """
        Executa um tick determinístico de física a 60 Hz.
        Retorna eventuais posições de partículas a serem geradas (ex: derrapagem).
        """
        self.x_anterior = self.x
        self.y_anterior = self.y

        particulas_geradas = []

        if self.tempo_invulneravel > 0.0:
            self.tempo_invulneravel = max(0.0, self.tempo_invulneravel - dt)

        eixo_x = entrada.eixo_horizontal
        quer_rolar = entrada.quer_rolar
        pulo_apenas = entrada.pulo_apenas_pressionado
        pulo_mantido = entrada.pulo_mantido

        # Atualiza a direção do olhar
        if eixo_x > 0:
            self.olhando_direita = True
        elif eixo_x < 0:
            self.olhando_direita = False

        # ----------------------------------------------------------------------
        # 1. Movimento Horizontal e Momentum
        # ----------------------------------------------------------------------
        if self.no_chao:
            # Ativação do Rolamento (Rolling)
            if quer_rolar and not self.rolando and abs(self.vx) >= config.VELOCIDADE_MIN_ROLAMENTO:
                self.rolando = True
                self.escala_x = 0.85
                self.escala_y = 0.85

            # Física de rolamento no chão
            if self.rolando:
                # Efeito de encostas (Slope Factor amplificado ladeira abaixo)
                sin_rampa = math.sin(self.angulo_rampa)
                if abs(sin_rampa) > 0.01:
                    # Se rolando na direção da descida: super aceleração
                    descendo = (self.vx * sin_rampa) > 0.0
                    fator_rampa = config.FATOR_RAMPA_ROLAMENTO_DESCIDA if descendo else config.FATOR_RAMPA_ROLAMENTO_SUBIDA
                    self.vx += sin_rampa * fator_rampa * dt

                # Desaceleração / Frenagem ao rolar
                if (eixo_x > 0 and self.vx < 0) or (eixo_x < 0 and self.vx > 0):
                    self.vx -= math.copysign(config.DESACELERACAO_ROLAMENTO * dt, self.vx)
                else:
                    # Atrito reduzido do rolamento
                    self.vx -= math.copysign(min(abs(self.vx), config.ATRITO_ROLAMENTO * dt), self.vx)

                # Se a velocidade ficar quase nula, encerra o rolamento
                if abs(self.vx) < 15.0 and not quer_rolar:
                    self.rolando = False

            # Física de corrida a pé no chão
            else:
                sin_rampa = math.sin(self.angulo_rampa)
                if abs(sin_rampa) > 0.01:
                    self.vx += sin_rampa * config.FATOR_RAMPA_CORRIDA * dt

                if eixo_x != 0:
                    if (eixo_x > 0 and self.vx < 0) or (eixo_x < 0 and self.vx > 0):
                        # Frenagem com derrapagem
                        self.vx += eixo_x * config.DESACELERACAO_CHAO * dt
                        # Gera partículas de poeira na derrapagem
                        if abs(self.vx) > 100.0:
                            particulas_geradas.append((self.x, self.y, -eixo_x * 80.0, -30.0))
                    elif abs(self.vx) < config.VELOCIDADE_MAXIMA_BASE:
                        # Aceleração progressiva até a velocidade máxima base
                        self.vx += eixo_x * config.ACELERACAO_CHAO * dt
                        if abs(self.vx) > config.VELOCIDADE_MAXIMA_BASE:
                            self.vx = math.copysign(config.VELOCIDADE_MAXIMA_BASE, self.vx)
                else:
                    # Atrito de desaceleração natural
                    self.vx -= math.copysign(min(abs(self.vx), config.ATRITO_CHAO * dt), self.vx)

            # Pulo a partir do chão
            if pulo_apenas:
                self.vy = config.FORCA_PULO
                self.no_chao = False
                self.rolando = True  # Pulo no Sonic assume estado ofensivo de orbe
                self.escala_x = 0.75
                self.escala_y = 1.35  # Squash & Stretch de salto!

        else:
            # ------------------------------------------------------------------
            # 2. Física Aérea
            # ------------------------------------------------------------------
            # Gravidade constante
            self.vy += config.GRAVIDADE * dt
            if self.vy > config.VELOCIDADE_QUEDA_TERMINAL:
                self.vy = config.VELOCIDADE_QUEDA_TERMINAL

            # Pulo de Altura Variável: ao soltar a tecla enquanto sobe rápido, corta o pulo
            if not pulo_mantido and self.vy < config.CORTE_PULO:
                self.vy = config.CORTE_PULO

            # Controle aéreo horizontal
            if eixo_x != 0:
                self.vx += eixo_x * config.ACELERACAO_AEREA * dt
                # Limite de manobra aérea
                if abs(self.vx) > config.VELOCIDADE_MAXIMA_BASE:
                    self.vx = math.copysign(max(abs(self.vx) - config.ATRITO_CHAO * dt, config.VELOCIDADE_MAXIMA_BASE), self.vx)

        # Limite de velocidade terminal absoluta
        if abs(self.vx) > config.VELOCIDADE_ABSOLUTA_MAX:
            self.vx = math.copysign(config.VELOCIDADE_ABSOLUTA_MAX, self.vx)

        # ----------------------------------------------------------------------
        # 3. Integração de Posição e Colisão com o Cenário
        # ----------------------------------------------------------------------
        # Movimento em X
        self.x += self.vx * dt
        self._resolver_colisao_horizontal(mapa)

        # Movimento em Y
        self.y += self.vy * dt
        era_no_chao = self.no_chao
        self._resolver_colisao_vertical(mapa)

        # Squash & Stretch na aterrissagem
        if not era_no_chao and self.no_chao:
            # Impacto com o solo: achata horizontalmente
            impacto = min(1.5, max(1.1, abs(self.vy) / 250.0))
            self.escala_x = impacto
            self.escala_y = 1.0 / impacto

        # ----------------------------------------------------------------------
        # 4. Amortecimento de Escala e Atualização de Rotação
        # ----------------------------------------------------------------------
        # Retorna elastiamente a escala para (1.0, 1.0)
        self.escala_x += (1.0 - self.escala_x) * 14.0 * dt
        self.escala_y += (1.0 - self.escala_y) * 14.0 * dt

        # Rotação do modelo M
        if self.rolando:
            # Gira continuamente na velocidade da corrida
            velocidade_angular = (self.vx / config.RAIO_HEROI_ROLANDO) * 1.5
            self.angulo_corpo += velocidade_angular * dt
        elif self.no_chao:
            # Alinha suavemente ao ângulo da rampa
            self.angulo_corpo += (self.angulo_rampa - self.angulo_corpo) * 18.0 * dt
        else:
            # No ar (se não estiver rolando), retorna suavemente para 0
            self.angulo_corpo += (0.0 - self.angulo_corpo) * 10.0 * dt

        return particulas_geradas

    def _resolver_colisao_horizontal(self, mapa) -> None:
        """Resolve colisões laterais da AABB contra paredes sólidas de tiles."""
        caixa = self.aabb
        tam = config.TAMANHO_TILE
        tiles_vizinhos = obter_tiles_vizinhos(caixa, tam, mapa.colunas, mapa.linhas)

        for col, lin in tiles_vizinhos:
            tipo_tile = mapa.obter_tile(col, lin)
            if tipo_tile == 1:  # Bloco sólido completo
                tile_aabb = AABB(col * tam, lin * tam, (col + 1) * tam, (lin + 1) * tam)
                # Verifica sobreposição horizontal
                if (caixa.x_max > tile_aabb.x_min and caixa.x_min < tile_aabb.x_max and
                        caixa.y_max > tile_aabb.y_min + 4.0 and caixa.y_min < tile_aabb.y_max - 4.0):
                    if self.vx > 0:
                        self.x = tile_aabb.x_min - config.LARGURA_HEROI * 0.5
                        self.vx = 0.0
                    elif self.vx < 0:
                        self.x = tile_aabb.x_max + config.LARGURA_HEROI * 0.5
                        self.vx = 0.0
                    caixa = self.aabb

    def _resolver_colisao_vertical(self, mapa) -> None:
        """
        Resolve colisão vertical usando dois sensores nos pés para detectar solo e rampas,
        além de colisão de teto com a AABB superior.
        """
        tam = config.TAMANHO_TILE
        self.no_chao = False
        self.angulo_rampa = 0.0

        # Posições dos sensores nos pés esquerdo e direito
        offset_sensores = config.LARGURA_HEROI * 0.38
        sensores_x = [self.x - offset_sensores, self.x + offset_sensores]

        maior_solo_y = -1e9
        encontrou_solo = False
        angulos_detectados = []

        # Se estiver caindo ou próximo do solo
        for sx in sensores_x:
            col = int(math.floor(sx / tam))
            # Testa o tile atual dos pés e o tile logo abaixo
            lin_pe = int(math.floor((self.y + 2.0) / tam))

            for lin in (lin_pe, lin_pe + 1):
                if 0 <= col < mapa.colunas and 0 <= lin < mapa.linhas:
                    tipo_tile = mapa.obter_tile(col, lin)
                    if tipo_tile > 0:
                        x_local = sx - (col * tam)
                        dados_solo = obter_altura_solo_tile(tipo_tile, x_local, tam)
                        if dados_solo is not None:
                            y_local_solo, ang = dados_solo
                            y_solo_mundo = (lin * tam) + y_local_solo

                            # Tolerância vertical de captura de solo (snap to floor)
                            dist_vertical = self.y - y_solo_mundo
                            tolerancia = 12.0 if self.no_chao else 8.0

                            # Se estiver próximo ou penetrando o chão
                            if -tolerancia <= dist_vertical <= 16.0 and self.vy >= 0.0:
                                if y_solo_mundo > maior_solo_y:
                                    maior_solo_y = y_solo_mundo
                                    encontrou_solo = True
                                    angulos_detectados.append(ang)

        if encontrou_solo:
            self.y = maior_solo_y
            self.vy = 0.0
            self.no_chao = True
            if angulos_detectados:
                self.angulo_rampa = float(np.mean(angulos_detectados))

        # Colisão de teto ao pular
        if self.vy < 0.0:
            topo_y = self.y - (config.ALTURA_HEROI_ROLANDO if self.rolando else config.ALTURA_HEROI_PE)
            col_centro = int(math.floor(self.x / tam))
            lin_topo = int(math.floor(topo_y / tam))
            if 0 <= col_centro < mapa.colunas and 0 <= lin_topo < mapa.linhas:
                if mapa.obter_tile(col_centro, lin_topo) == 1:
                    # Bateu no teto sólido
                    self.y = (lin_topo + 1) * tam + (config.ALTURA_HEROI_ROLANDO if self.rolando else config.ALTURA_HEROI_PE)
                    self.vy = 0.0

    def tomar_dano(self) -> int:
        """
        Aplica dano ao herói.
        Retorna a quantidade de anéis a serem dispersos no cenário.
        Se não tiver anéis, perde uma vida.
        """
        if self.tempo_invulneravel > 0.0:
            return 0

        if self.aneis > 0:
            aneis_perdidos = self.aneis
            self.aneis = 0
            self.tempo_invulneravel = config.TEMPO_INVULNERABILIDADE
            # Knockback físico
            self.vy = config.PULO_RECUO_DANO
            self.vx = -config.FORCA_RECUO_DANO if self.olhando_direita else config.FORCA_RECUO_DANO
            self.no_chao = False
            return aneis_perdidos
        else:
            # Morte e renascimento no checkpoint
            self.vidas -= 1
            self.tempo_invulneravel = config.TEMPO_INVULNERABILIDADE
            if self.vidas > 0:
                self.x = self.checkpoint_x
                self.y = self.checkpoint_y
                self.vx = 0.0
                self.vy = 0.0
            else:
                self.esta_vivo = False
            return 0

    def impulsionar_mola(self, forca_y: float = config.FORCA_MOLA_VERTICAL) -> None:
        """Impulso vertical de alta energia ao acionar uma mola."""
        self.vy = forca_y
        self.no_chao = False
        self.rolando = False
        self.escala_x = 0.7
        self.escala_y = 1.45

    def desenhar(self, renderizador: RenderizadorMatricial, m_visao: np.ndarray, alfa: float = 1.0) -> None:
        """
        Renderiza o protagonista utilizando estritamente a matriz de modelo M e primitivas gráficas.
        """
        # Efeito de piscar em invulnerabilidade (60 Hz: alterna visibilidade)
        if self.tempo_invulneravel > 0.0 and int(self.tempo_invulneravel * 16.0) % 2 == 0:
            return

        m_modelo = self.obter_matriz_modelo(alfa)

        if self.rolando:
            # Desenha o orbe de energia cinético (octógono regular com núcleo)
            renderizador.desenhar_poligono(
                vertices_locais=self.vertices_esfera_rolamento,
                m_modelo=m_modelo,
                m_visao=m_visao,
                cor_preenchimento=config.COR_HEROI_ROLAMENTO,
                cor_borda=(255, 255, 255),
                largura_borda=2
            )
            # Núcleo concêntrico em escala 0.5
            renderizador.desenhar_circulo_primitiva(
                raio=config.RAIO_HEROI_ROLANDO * 0.5,
                m_modelo=m_modelo,
                m_visao=m_visao,
                cor_preenchimento=(255, 140, 20),
                cor_borda=None
            )
        else:
            # Desenha a crista de energia nas costas
            renderizador.desenhar_poligono(
                vertices_locais=self.vertices_crista,
                m_modelo=m_modelo,
                m_visao=m_visao,
                cor_preenchimento=(0, 160, 230),
                cor_borda=(0, 110, 180),
                largura_borda=1
            )
            # Desenha o corpo aerodinâmico
            renderizador.desenhar_poligono(
                vertices_locais=self.vertices_corpo_pe,
                m_modelo=m_modelo,
                m_visao=m_visao,
                cor_preenchimento=config.COR_HEROI,
                cor_borda=(255, 255, 255),
                largura_borda=2
            )
            # Desenha a viseira biométrica frontal
            renderizador.desenhar_poligono(
                vertices_locais=self.vertices_viseira,
                m_modelo=m_modelo,
                m_visao=m_visao,
                cor_preenchimento=(255, 230, 0),
                cor_borda=(200, 160, 0),
                largura_borda=1
            )

