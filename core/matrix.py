"""
core/matrix.py - Álgebra Linear e Matrizes Homogêneas 3x3 para Computação Gráfica 2D.

Implementa transformações afins completas em 2D usando coordenadas homogêneas:
  - Translação T(tx, ty)
  - Rotação R(theta)
  - Escala S(sx, sy)
  - Composição por multiplicação matricial
  - Matriz de Modelo (Model Matrix) M = T · R · S
  - Matriz de Visão da Câmera (View Matrix) V
  - Aplicação de transformações a conjuntos de pontos e vetores

Em conformidade rigorosa com os requisitos R2 e R3 do projeto.
"""

from __future__ import annotations
import math
import numpy as np


def identidade() -> np.ndarray:
    """Retorna a matriz identidade homogênea 3x3."""
    return np.identity(3, dtype=np.float64)


def translacao(tx: float, ty: float) -> np.ndarray:
    """
    Retorna a matriz homogênea 3x3 de translação 2D:
    [ 1  0  tx ]
    [ 0  1  ty ]
    [ 0  0   1 ]
    """
    return np.array([
        [1.0, 0.0, float(tx)],
        [0.0, 1.0, float(ty)],
        [0.0, 0.0, 1.0]
    ], dtype=np.float64)


def rotacao(rad: float) -> np.ndarray:
    """
    Retorna a matriz homogênea 3x3 de rotação 2D no sentido horário
    (convenção gráfica de tela onde Y aponta para baixo):
    [  cos(θ)  -sin(θ)   0 ]
    [  sin(θ)   cos(θ)   0 ]
    [    0        0      1 ]
    """
    c = math.cos(rad)
    s = math.sin(rad)
    return np.array([
        [c, -s, 0.0],
        [s,  c, 0.0],
        [0.0, 0.0, 1.0]
    ], dtype=np.float64)


def rotacao_graus(graus: float) -> np.ndarray:
    """Retorna a matriz de rotação a partir do ângulo em graus."""
    return rotacao(math.radians(graus))


def escala(sx: float, sy: float) -> np.ndarray:
    """
    Retorna a matriz homogênea 3x3 de escala 2D (suporta escala não-uniforme):
    [ sx   0   0 ]
    [  0  sy   0 ]
    [  0   0   1 ]
    """
    return np.array([
        [float(sx), 0.0, 0.0],
        [0.0, float(sy), 0.0],
        [0.0, 0.0, 1.0]
    ], dtype=np.float64)


def multiplicar(*matrizes: np.ndarray) -> np.ndarray:
    """
    Multiplica uma sequência de matrizes na ordem fornecida:
    multiplicar(A, B, C) = A @ B @ C
    """
    if not matrizes:
        return identidade()
    resultado = matrizes[0].copy()
    for m in matrizes[1:]:
        resultado = resultado @ m
    return resultado


def inversa(m: np.ndarray) -> np.ndarray:
    """Retorna a inversa de uma matriz homogênea 3x3."""
    return np.linalg.inv(m)


def aplicar(m: np.ndarray, pontos: list[tuple[float, float]] | np.ndarray) -> np.ndarray:
    """
    Aplica a transformação homogênea 3x3 a uma coleção de pontos 2D (N x 2).
    Retorna um array NumPy (N x 2) com os novos pontos transformados.
    
    Matematicamente:
    [x']   [m00 m01 m02] [x]
    [y'] = [m10 m11 m12] [y]
    [1 ]   [ 0   0   1 ] [1]
    """
    pts = np.asarray(pontos, dtype=np.float64)
    if pts.size == 0:
        return np.empty((0, 2), dtype=np.float64)
    
    # Se for um único ponto (2,), reformata para (1, 2)
    eh_ponto_unico = (pts.ndim == 1 and pts.shape[0] == 2)
    if eh_ponto_unico:
        pts = pts.reshape(1, 2)
    
    # Converte para coordenadas homogêneas (adiciona coluna de 1s: N x 3)
    qtd_pontos = pts.shape[0]
    coluna_uns = np.ones((qtd_pontos, 1), dtype=np.float64)
    pts_homogeneos = np.hstack([pts, coluna_uns])  # N x 3
    
    # Multiplicação: (M @ pts_homogeneos.T).T => pts_homogeneos @ M.T
    pts_transformados = pts_homogeneos @ m.T  # N x 3
    
    # Normalização de perspectiva por w (para transformações afins, w = 1.0)
    w = pts_transformados[:, 2:3]
    # Evita divisão por zero caso w seja nulo
    w = np.where(np.abs(w) < 1e-9, 1.0, w)
    resultado_2d = pts_transformados[:, :2] / w
    
    if eh_ponto_unico:
        return resultado_2d[0]
    return resultado_2d


def matriz_modelo(
    pos_x: float,
    pos_y: float,
    angulo_rad: float = 0.0,
    escala_x: float = 1.0,
    escala_y: float = 1.0,
    pivo_x: float = 0.0,
    pivo_y: float = 0.0
) -> np.ndarray:
    """
    Constrói a Matriz de Modelo (M) completa de uma entidade:
    M = T(pos) · R(ângulo) · S(escala) · T(-pivô)
    
    Translada o pivô local para a origem, aplica escala e rotação no espaço local,
    e posiciona o pivô da entidade exatamente na coordenada mundial (pos_x, pos_y).
    """
    t_pos = translacao(pos_x, pos_y)
    r_ang = rotacao(angulo_rad)
    s_esc = escala(escala_x, escala_y)
    t_inv_pivo = translacao(-pivo_x, -pivo_y)
    
    return t_pos @ r_ang @ s_esc @ t_inv_pivo


def matriz_visao(
    cam_x: float,
    cam_y: float,
    largura_tela: float,
    altura_tela: float,
    zoom: float = 1.0
) -> np.ndarray:
    """
    Constrói a Matriz de Visão (V) da Câmera:
    Mapeia coordenadas do mundo para a tela, centralizando a câmera no viewport:
    V = T(largura/2, altura/2) · S(zoom, zoom) · T(-cam_x, -cam_y)
    """
    t_centro = translacao(largura_tela * 0.5, altura_tela * 0.5)
    s_zoom = escala(zoom, zoom)
    t_cam = translacao(-cam_x, -cam_y)
    
    return t_centro @ s_zoom @ t_cam


def extrair_angulo_e_escala(m: np.ndarray) -> tuple[float, float, float]:
    """
    Extrai o ângulo de rotação (em radianos) e os fatores de escala (sx, sy)
    a partir dos coeficientes da matriz homogênea 3x3:
    m = [ [ sx*cos(θ), -sy*sin(θ), tx ],
          [ sx*sin(θ),  sy*cos(θ), ty ],
          [    0     ,     0     ,  1 ] ]
    
    Utilizado estritamente para parametrizar a rasterização de sprites via rotozoom,
    garantindo que as matrizes matemáticas continuem sendo a única fonte de verdade.
    """
    m00 = m[0, 0]
    m10 = m[1, 0]
    m01 = m[0, 1]
    m11 = m[1, 1]
    
    sx = math.hypot(m00, m10)
    sy = math.hypot(m01, m11)
    
    # Determina o determinante da submatriz 2x2 para detectar reflexão
    det = m00 * m11 - m01 * m10
    if det < 0:
        sy = -sy
        
    angulo = math.atan2(m10, m00)
    return angulo, sx, sy
