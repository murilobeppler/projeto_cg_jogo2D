"""Testes unitários para o módulo core/collision.py (R4)."""

import math
import pytest
from core.collision import (
    AABB,
    Circulo,
    criar_aabb_por_centro,
    colisao_aabb_aabb,
    colisao_circulo_circulo,
    colisao_circulo_aabb,
    ponto_em_poligono,
    obter_altura_solo_tile,
    obter_tiles_vizinhos,
)


def test_colisao_aabb_aabb_sem_interseccao():
    a = AABB(0, 0, 10, 10)
    b = AABB(15, 0, 25, 10)
    res = colisao_aabb_aabb(a, b)
    assert not res.colidiu


def test_colisao_aabb_aabb_com_interseccao_e_mtv():
    # 'a' penetra 'b' por 2 pixels no eixo X
    a = AABB(0, 0, 12, 10)
    b = AABB(10, 0, 20, 10)
    res = colisao_aabb_aabb(a, b)
    assert res.colidiu
    assert res.normal_x == -1.0  # deve empurrar 'a' para a esquerda
    assert res.normal_y == 0.0
    assert pytest.approx(res.penetracao) == 2.0


def test_colisao_aabb_aabb_resolucao_vertical():
    # 'a' caindo sobre 'b', penetra 3 pixels no eixo Y
    a = AABB(0, 5, 20, 13)
    b = AABB(0, 10, 20, 30)
    res = colisao_aabb_aabb(a, b)
    assert res.colidiu
    assert res.normal_x == 0.0
    assert res.normal_y == -1.0  # empurra 'a' para cima
    assert pytest.approx(res.penetracao) == 3.0


def test_colisao_circulo_circulo():
    c1 = Circulo(0.0, 0.0, 10.0)
    c2 = Circulo(15.0, 0.0, 10.0)
    res = colisao_circulo_circulo(c1, c2)
    assert res.colidiu
    # Penetração esperada: (10 + 10) - 15 = 5
    assert pytest.approx(res.penetracao) == 5.0
    assert pytest.approx(res.normal_x) == -1.0

    c3 = Circulo(25.0, 0.0, 10.0)
    res_sem = colisao_circulo_circulo(c1, c3)
    assert not res_sem.colidiu


def test_colisao_circulo_aabb():
    # Círculo colidindo com a face superior da caixa
    c = Circulo(15.0, 8.0, 10.0)
    caixa = AABB(0.0, 10.0, 30.0, 40.0)
    res = colisao_circulo_aabb(c, caixa)
    assert res.colidiu
    # Centro Y está em 8, o topo da caixa em 10 -> distância = 2, penetração = 10 - 2 = 8
    assert pytest.approx(res.penetracao) == 8.0
    assert res.normal_y < 0.0


def test_ponto_em_poligono():
    # Triângulo: (0,0), (10, 0), (5, 10)
    triangulo = [(0.0, 0.0), (10.0, 0.0), (5.0, 10.0)]
    assert ponto_em_poligono((5.0, 3.0), triangulo)
    assert not ponto_em_poligono((15.0, 5.0), triangulo)
    assert not ponto_em_poligono((5.0, -2.0), triangulo)


def test_obter_altura_solo_tile_rampas():
    tam = 32.0
    # Tile 1: Sólido plano -> topo em 0.0 e ângulo 0
    alt, ang = obter_altura_solo_tile(1, 16.0, tam)
    assert alt == 0.0
    assert ang == 0.0

    # Tile 2: Rampa 45° subindo para a direita (/)
    # No início (x=0), y_local = 32 (base)
    alt0, ang0 = obter_altura_solo_tile(2, 0.0, tam)
    assert pytest.approx(alt0) == 32.0
    assert pytest.approx(ang0) == -math.pi / 4.0

    # No meio (x=16), y_local = 16
    alt_meio, _ = obter_altura_solo_tile(2, 16.0, tam)
    assert pytest.approx(alt_meio) == 16.0

    # No fim (x=32), y_local = 0 (topo)
    alt_fim, _ = obter_altura_solo_tile(2, 32.0, tam)
    assert pytest.approx(alt_fim) == 0.0


def test_obter_tiles_vizinhos():
    caixa = AABB(10.0, 20.0, 70.0, 80.0)
    tiles = obter_tiles_vizinhos(caixa, tamanho_tile=32.0, max_colunas=10, max_linhas=10)
    # col: 10/32=0 até 70/32=2 -> cols 0, 1, 2
    # lin: 20/32=0 até 80/32=2 -> lins 0, 1, 2
    assert len(tiles) == 9
    assert (0, 0) in tiles
    assert (2, 2) in tiles

