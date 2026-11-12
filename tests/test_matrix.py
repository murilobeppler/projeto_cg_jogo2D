"""Testes unitários para o módulo core/matrix.py (R2 e R3)."""

import math
import numpy as np
import pytest
from core.matrix import (
    identidade,
    translacao,
    rotacao,
    rotacao_graus,
    escala,
    multiplicar,
    inversa,
    aplicar,
    matriz_modelo,
    matriz_visao,
    extrair_angulo_e_escala,
)


def test_identidade():
    m = identidade()
    assert m.shape == (3, 3)
    assert np.allclose(m, np.eye(3))


def test_translacao():
    t = translacao(10.0, -25.0)
    ponto = np.array([5.0, 5.0])
    p_trans = aplicar(t, ponto)
    assert np.allclose(p_trans, [15.0, -20.0])


def test_rotacao():
    # Rotação de 90 graus (pi/2) em sentido horário (y para baixo)
    # (1, 0) rotacionado em 90 graus vira (0, 1)
    r = rotacao(math.pi / 2.0)
    ponto = np.array([1.0, 0.0])
    p_rot = aplicar(r, ponto)
    assert np.allclose(p_rot, [0.0, 1.0], atol=1e-7)

    # Rotação em graus
    r_graus = rotacao_graus(90.0)
    assert np.allclose(r, r_graus)


def test_escala():
    s = escala(2.0, 3.0)
    ponto = np.array([4.0, 5.0])
    p_esc = aplicar(s, ponto)
    assert np.allclose(p_esc, [8.0, 15.0])


def test_composicao_multiplicar():
    # T * S deve primeiro escalar e depois transladar o ponto
    t = translacao(10.0, 20.0)
    s = escala(2.0, 2.0)
    m = multiplicar(t, s)

    ponto = np.array([5.0, 5.0])
    # 5 * 2 + 10 = 20, 5 * 2 + 20 = 30
    p_final = aplicar(m, ponto)
    assert np.allclose(p_final, [20.0, 30.0])


def test_inversa():
    t = translacao(50.0, -30.0)
    r = rotacao_graus(45.0)
    s = escala(1.5, 0.8)
    m = multiplicar(t, r, s)
    m_inv = inversa(m)

    ponto = np.array([12.0, 34.0])
    p_trans = aplicar(m, ponto)
    p_recuperado = aplicar(m_inv, p_trans)
    assert np.allclose(ponto, p_recuperado, atol=1e-7)


def test_aplicar_multiplos_pontos():
    t = translacao(10.0, 5.0)
    pontos = np.array([
        [0.0, 0.0],
        [10.0, 0.0],
        [10.0, 10.0]
    ])
    pts_trans = aplicar(t, pontos)
    esperado = np.array([
        [10.0, 5.0],
        [20.0, 5.0],
        [20.0, 15.0]
    ])
    assert np.allclose(pts_trans, esperado)


def test_matriz_modelo_com_pivo():
    # Rotaciona 90 graus em torno do centro (10, 10) e posiciona em (100, 200)
    m = matriz_modelo(100.0, 200.0, angulo_rad=math.pi / 2.0, pivo_x=10.0, pivo_y=10.0)
    # O pivô (10, 10) deve ser mapeado exatamente para a posição (100, 200)
    p_pivo = aplicar(m, [10.0, 10.0])
    assert np.allclose(p_pivo, [100.0, 200.0], atol=1e-7)


def test_matriz_visao_camera():
    # Câmera em (500, 300) em uma tela de 800x600:
    # O ponto (500, 300) do mundo deve ir exatamente para o centro da tela (400, 300)
    v = matriz_visao(cam_x=500.0, cam_y=300.0, largura_tela=800.0, altura_tela=600.0)
    p_tela = aplicar(v, [500.0, 300.0])
    assert np.allclose(p_tela, [400.0, 300.0], atol=1e-7)


def test_extrair_angulo_e_escala():
    ang_original = math.radians(35.0)
    sx_original = 1.4
    sy_original = 0.8
    m = multiplicar(
        translacao(120.0, 45.0),
        rotacao(ang_original),
        escala(sx_original, sy_original)
    )

    ang_ext, sx_ext, sy_ext = extrair_angulo_e_escala(m)
    assert pytest.approx(ang_ext, abs=1e-5) == ang_original
    assert pytest.approx(sx_ext, abs=1e-5) == sx_original
    assert pytest.approx(sy_ext, abs=1e-5) == sy_original

