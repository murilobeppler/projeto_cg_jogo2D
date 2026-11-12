"""
core/collision.py - Detecção e Resolução de Colisões do Zero.

Implementado sem o uso de NENHUMA função de colisão pré-fabricada do pygame:
  - Totalmente livre de Rect.colliderect, collidepoint, collidelist, mask ou sprite.collide_*
  - AABB x AABB com vetor de menor penetração (MTV)
  - Círculo x Círculo
  - Círculo x AABB
  - Ponto em Polígono (Ray-Casting Algorithm)
  - Colisão com Terreno via Grade de Tiles e Heightmaps de Rampas Inclinadas

Cumpre integralmente o requisito inegociável R4.
"""

from __future__ import annotations
import math
from typing import NamedTuple, Sequence
import numpy as np


class AABB(NamedTuple):
    """Bounding Box alinhada aos eixos: (x_min, y_min, x_max, y_max)."""
    x_min: float
    y_min: float
    x_max: float
    y_max: float

    @property
    def largura(self) -> float:
        return max(0.0, self.x_max - self.x_min)

    @property
    def altura(self) -> float:
        return max(0.0, self.y_max - self.y_min)

    @property
    def centro_x(self) -> float:
        return (self.x_min + self.x_max) * 0.5

    @property
    def centro_y(self) -> float:
        return (self.y_min + self.y_max) * 0.5


class Circulo(NamedTuple):
    """Círculo de colisão: (centro_x, centro_y, raio)."""
    centro_x: float
    centro_y: float
    raio: float


class ResultadoColisao(NamedTuple):
    """Resultado detalhado de um teste de colisão com vetor de resolução."""
    colidiu: bool
    normal_x: float
    normal_y: float
    penetracao: float


def criar_aabb_por_centro(cx: float, cy: float, largura: float, altura: float) -> AABB:
    """Cria uma AABB a partir das coordenadas do centro e suas dimensões."""
    meia_largura = largura * 0.5
    meia_altura = altura * 0.5
    return AABB(
        x_min=cx - meia_largura,
        y_min=cy - meia_altura,
        x_max=cx + meia_largura,
        y_max=cy + meia_altura
    )


def colisao_aabb_aabb(a: AABB, b: AABB) -> ResultadoColisao:
    """
    Testa a intersecção entre duas caixas AABB e calcula o vetor de separação mínima (MTV)
    para empurrar a caixa 'a' para fora da caixa 'b'.
    """
    # Sobreposição nos eixos X e Y
    sobreposicao_x = min(a.x_max, b.x_max) - max(a.x_min, b.x_min)
    sobreposicao_y = min(a.y_max, b.y_max) - max(a.y_min, b.y_min)

    if sobreposicao_x <= 0.0 or sobreposicao_y <= 0.0:
        return ResultadoColisao(colidiu=False, normal_x=0.0, normal_y=0.0, penetracao=0.0)

    # Resolução pelo eixo de menor penetração
    if sobreposicao_x < sobreposicao_y:
        # Separação horizontal
        if a.centro_x < b.centro_x:
            return ResultadoColisao(colidiu=True, normal_x=-1.0, normal_y=0.0, penetracao=sobreposicao_x)
        else:
            return ResultadoColisao(colidiu=True, normal_x=1.0, normal_y=0.0, penetracao=sobreposicao_x)
    else:
        # Separação vertical
        if a.centro_y < b.centro_y:
            return ResultadoColisao(colidiu=True, normal_x=0.0, normal_y=-1.0, penetracao=sobreposicao_y)
        else:
            return ResultadoColisao(colidiu=True, normal_x=0.0, normal_y=1.0, penetracao=sobreposicao_y)


def colisao_circulo_circulo(a: Circulo, b: Circulo) -> ResultadoColisao:
    """Testa colisão entre dois círculos e calcula a normal de impacto e penetração."""
    dx = b.centro_x - a.centro_x
    dy = b.centro_y - a.centro_y
    dist_sq = dx * dx + dy * dy
    raio_soma = a.raio + b.raio

    if dist_sq >= raio_soma * raio_soma:
        return ResultadoColisao(colidiu=False, normal_x=0.0, normal_y=0.0, penetracao=0.0)

    dist = math.sqrt(dist_sq)
    if dist < 1e-9:
        # Centros coincidentes: empurra verticalmente por padrão
        return ResultadoColisao(colidiu=True, normal_x=0.0, normal_y=-1.0, penetracao=raio_soma)

    penetracao = raio_soma - dist
    # Normal apontando para fora de 'b' em direção a 'a'
    normal_x = -dx / dist
    normal_y = -dy / dist

    return ResultadoColisao(colidiu=True, normal_x=normal_x, normal_y=normal_y, penetracao=penetracao)


def colisao_circulo_aabb(circulo: Circulo, caixa: AABB) -> ResultadoColisao:
    """
    Testa colisão entre um círculo e uma AABB encontrando o ponto mais próximo
    na caixa em relação ao centro do círculo (projeção clamp).
    """
    ponto_mais_proximo_x = max(caixa.x_min, min(circulo.centro_x, caixa.x_max))
    ponto_mais_proximo_y = max(caixa.y_min, min(circulo.centro_y, caixa.y_max))

    dx = circulo.centro_x - ponto_mais_proximo_x
    dy = circulo.centro_y - ponto_mais_proximo_y
    dist_sq = dx * dx + dy * dy

    if dist_sq > circulo.raio * circulo.raio:
        return ResultadoColisao(colidiu=False, normal_x=0.0, normal_y=0.0, penetracao=0.0)

    dist = math.sqrt(dist_sq)
    if dist < 1e-9:
        # Centro do círculo está dentro da caixa: resolve usando o eixo mais próximo da borda
        dist_esq = circulo.centro_x - caixa.x_min
        dist_dir = caixa.x_max - circulo.centro_x
        dist_cima = circulo.centro_y - caixa.y_min
        dist_baixo = caixa.y_max - circulo.centro_y

        menor_dist = min(dist_esq, dist_dir, dist_cima, dist_baixo)
        if menor_dist == dist_cima:
            return ResultadoColisao(colidiu=True, normal_x=0.0, normal_y=-1.0, penetracao=circulo.raio + dist_cima)
        elif menor_dist == dist_baixo:
            return ResultadoColisao(colidiu=True, normal_x=0.0, normal_y=1.0, penetracao=circulo.raio + dist_baixo)
        elif menor_dist == dist_esq:
            return ResultadoColisao(colidiu=True, normal_x=-1.0, normal_y=0.0, penetracao=circulo.raio + dist_esq)
        else:
            return ResultadoColisao(colidiu=True, normal_x=1.0, normal_y=0.0, penetracao=circulo.raio + dist_dir)

    penetracao = circulo.raio - dist
    normal_x = dx / dist
    normal_y = dy / dist

    return ResultadoColisao(colidiu=True, normal_x=normal_x, normal_y=normal_y, penetracao=penetracao)


def ponto_em_poligono(ponto: tuple[float, float], vertices: Sequence[tuple[float, float] | Sequence[float]]) -> bool:
    """
    Algoritmo de Ray-Casting (teste de cruzamentos par/ímpar):
    Determina se um ponto (x, y) está no interior de um polígono arbitrário.
    """
    px, py = ponto
    qtd_vertices = len(vertices)
    if qtd_vertices < 3:
        return False

    dentro = False
    x1, y1 = vertices[-1][:2]

    for v in vertices:
        x2, y2 = v[:2]
        # Testa se a semi-reta horizontal à direita do ponto intersecta a aresta (x1, y1)-(x2, y2)
        intersecta = ((y1 > py) != (y2 > py)) and (px < (x2 - x1) * (py - y1) / (y2 - y1 + 1e-12) + x1)
        if intersecta:
            dentro = not dentro
        x1, y1 = x2, y2

    return dentro


# ==============================================================================
# Colisão com o Terreno (Tiles e Heightmaps de Rampas)
# ==============================================================================

# Definição dos IDs de Tiles:
# 0 = Vazio (ar)
# 1 = Bloco Sólido Completo
# 2 = Rampa 45° Subindo para a Direita (/)
# 3 = Rampa 45° Descendo para a Direita (\)
# 4 = Rampa Suave 22.5° Subindo Parte Baixa
# 5 = Rampa Suave 22.5° Subindo Parte Alta
# 6 = Rampa Suave 22.5° Descendo Parte Alta
# 7 = Rampa Suave 22.5° Descendo Parte Baixa
# 8 = Plataforma Semi-Sólida (Passa por baixo, colide por cima)

def obter_altura_solo_tile(tipo_tile: int, x_local: float, tamanho_tile: float) -> tuple[float, float] | None:
    """
    Calcula a coordenada Y da superfície do solo dentro do tile e o ângulo da rampa em radianos.
    
    x_local: Coordenada X relativa ao canto superior esquerdo do tile (0 <= x_local <= tamanho_tile).
    Retorna (altura_y_local_do_solo, angulo_rampa_rad) ou None se não houver solo sólido.
    Obs: Y cresce para baixo, logo solo mais alto significa Y menor.
    """
    x_clamped = max(0.0, min(float(x_local), tamanho_tile))
    frac_x = x_clamped / tamanho_tile

    if tipo_tile == 1 or tipo_tile == 8:
        # Sólido plano: o topo está no topo do tile (y_local = 0.0)
        return 0.0, 0.0

    elif tipo_tile == 2:
        # Rampa 45° subindo para a direita (/):
        # x=0 -> y=tamanho_tile (chão); x=tamanho_tile -> y=0 (topo)
        y_local = tamanho_tile * (1.0 - frac_x)
        # Ângulo negativo: inclinado para cima (-45°)
        return y_local, -math.pi / 4.0

    elif tipo_tile == 3:
        # Rampa 45° descendo para a direita (\):
        # x=0 -> y=0 (topo); x=tamanho_tile -> y=tamanho_tile (chão)
        y_local = tamanho_tile * frac_x
        # Ângulo positivo: inclinado para baixo (+45°)
        return y_local, math.pi / 4.0

    elif tipo_tile == 4:
        # Rampa suave subindo - parte baixa (vai de 1.0 a 0.5 da altura)
        y_local = tamanho_tile * (1.0 - 0.5 * frac_x)
        return y_local, -math.atan(0.5)

    elif tipo_tile == 5:
        # Rampa suave subindo - parte alta (vai de 0.5 a 0.0 da altura)
        y_local = tamanho_tile * (0.5 - 0.5 * frac_x)
        return y_local, -math.atan(0.5)

    elif tipo_tile == 6:
        # Rampa suave descendo - parte alta (vai de 0.0 a 0.5 da altura)
        y_local = tamanho_tile * (0.5 * frac_x)
        return y_local, math.atan(0.5)

    elif tipo_tile == 7:
        # Rampa suave descendo - parte baixa (vai de 0.5 a 1.0 da altura)
        y_local = tamanho_tile * (0.5 + 0.5 * frac_x)
        return y_local, math.atan(0.5)

    return None


def obter_tiles_vizinhos(caixa: AABB, tamanho_tile: float, max_colunas: int, max_linhas: int) -> list[tuple[int, int]]:
    """
    Retorna a lista de coordenadas (coluna, linha) dos tiles que cruzam
    a vizinhança da caixa AABB para verificação rápida (Broad-Phase).
    """
    col_min = max(0, int(math.floor(caixa.x_min / tamanho_tile)))
    col_max = min(max_colunas - 1, int(math.floor(caixa.x_max / tamanho_tile)))
    lin_min = max(0, int(math.floor(caixa.y_min / tamanho_tile)))
    lin_max = min(max_linhas - 1, int(math.floor(caixa.y_max / tamanho_tile)))

    tiles = []
    for lin in range(lin_min, lin_max + 1):
        for col in range(col_min, col_max + 1):
            tiles.append((col, lin))
    return tiles

