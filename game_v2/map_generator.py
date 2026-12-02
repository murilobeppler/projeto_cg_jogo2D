"""
game_v2/map_generator.py - Gerador Automático / Procedural de Mapas para a Versão 2.

Fornece funções modulares para criação automática de fases completas em formato JSON,
com garantia de jogabilidade (alturas alcançáveis, rampas coerentes, anéis em arcos,
molas, plataformas móveis, checkpoints, inimigos escalonados, chefes e decorações):
  - gerar_mapa_automatico(numero_fase, seed=None) -> dict
  - gerar_campanha_10_mapas(diretorio_saida="data/levels_v2") -> list[str]
  - salvar_mapa_json(dados_mapa, caminho) -> str
"""

from __future__ import annotations
import json
import math
import os
import random
from typing import Any

import config


# Metadados temáticos das 10 fases da campanha
TEMAS_FASES: list[dict[str, Any]] = [
    {
        "numero": 1,
        "nome": "Green Hill — Ato 1",
        "subtitulo": "Colinas Clássicas",
        "colunas": 135,
        "musica": "Green Hill",
        "dificuldade": 1,
        "cor_ceu": [36, 132, 240],
        "tint_atmosfera": [0, 0, 0, 0],
        "tem_chefe": False,
        "seed": 1001,
    },
    {
        "numero": 2,
        "nome": "Costa das Palmeiras",
        "subtitulo": "Lagos e Pontes Suspensas",
        "colunas": 145,
        "musica": "Green Hill",
        "dificuldade": 1,
        "cor_ceu": [46, 156, 248],
        "tint_atmosfera": [0, 35, 55, 20],
        "tem_chefe": False,
        "seed": 2002,
    },
    {
        "numero": 3,
        "nome": "Vale das Encostas",
        "subtitulo": "Descidas Supersônicas",
        "colunas": 155,
        "musica": "Overworld",
        "dificuldade": 2,
        "cor_ceu": [34, 128, 224],
        "tint_atmosfera": [10, 40, 15, 22],
        "tem_chefe": True,
        "vida_chefe": 3,
        "seed": 3003,
    },
    {
        "numero": 4,
        "nome": "Rota das Molas",
        "subtitulo": "Saltos em Altitude",
        "colunas": 155,
        "musica": "Green Hill",
        "dificuldade": 2,
        "cor_ceu": [64, 150, 245],
        "tint_atmosfera": [15, 10, 45, 22],
        "tem_chefe": False,
        "seed": 4004,
    },
    {
        "numero": 5,
        "nome": "Ponte dos Ventos",
        "subtitulo": "Plataformas Aéreas",
        "colunas": 165,
        "musica": "Overworld",
        "dificuldade": 3,
        "cor_ceu": [52, 138, 225],
        "tint_atmosfera": [0, 20, 60, 28],
        "tem_chefe": False,
        "seed": 5005,
    },
    {
        "numero": 6,
        "nome": "Crepúsculo Esmeralda",
        "subtitulo": "Entardecer Dourado",
        "colunas": 170,
        "musica": "Escape",
        "dificuldade": 3,
        "cor_ceu": [224, 118, 62],
        "tint_atmosfera": [140, 52, 18, 48],
        "tem_chefe": True,
        "vida_chefe": 3,
        "seed": 6006,
    },
    {
        "numero": 7,
        "nome": "Cânion Supersônico",
        "subtitulo": "Momentum Máximo",
        "colunas": 175,
        "musica": "Green Hill",
        "dificuldade": 4,
        "cor_ceu": [188, 92, 68],
        "tint_atmosfera": [110, 35, 20, 40],
        "tem_chefe": False,
        "seed": 7007,
    },
    {
        "numero": 8,
        "nome": "Corredor das Turbinas",
        "subtitulo": "Patrulha Eggmobile",
        "colunas": 180,
        "musica": "Overworld",
        "dificuldade": 4,
        "cor_ceu": [46, 56, 118],
        "tint_atmosfera": [25, 20, 90, 58],
        "tem_chefe": True,
        "vida_chefe": 4,
        "seed": 8008,
    },
    {
        "numero": 9,
        "nome": "Avanço da Fortaleza",
        "subtitulo": "Corrida Noturna",
        "colunas": 190,
        "musica": "Escape",
        "dificuldade": 5,
        "cor_ceu": [26, 30, 74],
        "tint_atmosfera": [18, 12, 65, 72],
        "tem_chefe": True,
        "vida_chefe": 4,
        "seed": 9009,
    },
    {
        "numero": 10,
        "nome": "Velocity Peak — Final",
        "subtitulo": "Confronto Definitivo",
        "colunas": 205,
        "musica": "Escape",
        "dificuldade": 5,
        "cor_ceu": [52, 18, 72],
        "tint_atmosfera": [70, 12, 55, 65],
        "tem_chefe": True,
        "vida_chefe": 5,
        "seed": 10100,
    },
]


# ==============================================================================
# Funções Modulares de Construção de Segmentos de Mapa
# ==============================================================================

def _adicionar_arco_aneis(
    aneis: list[list[float]],
    cx: float,
    y_base: float,
    qtd: int = 5,
    espaco_x: float = 36.0,
    altura_arco: float = 48.0,
) -> None:
    """Distribui anéis em um arco parabólico suave para guiar saltos."""
    meio = (qtd - 1) * 0.5
    for i in range(qtd):
        frac = (i - meio) / max(1.0, meio)  # [-1, 1]
        x = cx + (i - meio) * espaco_x
        y = y_base - altura_arco * (1.0 - frac * frac)
        aneis.append([round(x, 1), round(y, 1)])


def _adicionar_linha_aneis(
    aneis: list[list[float]],
    x_ini: float,
    y: float,
    qtd: int = 4,
    espaco_x: float = 36.0,
) -> None:
    """Distribui uma fileira horizontal de anéis."""
    for i in range(qtd):
        aneis.append([round(x_ini + i * espaco_x, 1), round(y, 1)])


def _adicionar_colina_45(
    tiles_extra: list[list[int]],
    aneis: list[list[float]],
    col_ini: int,
    largura_topo: int,
    tam: int,
    superficie_lin: int = 16,
) -> int:
    """Insere uma colina 45° (rampa /, platô, rampa \\) e retorna a coluna final."""
    lin_colina = superficie_lin - 1
    tiles_extra.append([col_ini, lin_colina, 2])  # Rampa 45° subindo
    for c in range(col_ini + 1, col_ini + 1 + largura_topo):
        tiles_extra.append([c, lin_colina, 1])
    col_desce = col_ini + 1 + largura_topo
    tiles_extra.append([col_desce, lin_colina, 3])  # Rampa 45° descendo

    cx = (col_ini + 0.5 + (largura_topo + 1) * 0.5) * tam
    _adicionar_arco_aneis(aneis, cx, lin_colina * tam - 36.0, qtd=5, espaco_x=34.0, altura_arco=42.0)
    return col_desce + 2


def _adicionar_encosta_suave(
    tiles_extra: list[list[int]],
    aneis: list[list[float]],
    col_ini: int,
    largura_topo: int,
    tam: int,
    superficie_lin: int = 16,
) -> int:
    """Insere uma grande colina suave 22.5° de 2 níveis para descida de alta velocidade."""
    l1 = superficie_lin - 1
    l2 = superficie_lin - 2
    # Subida 22.5° em 4 tiles
    tiles_extra.append([col_ini, l1, 4])
    tiles_extra.append([col_ini + 1, l1, 5])
    tiles_extra.append([col_ini + 2, l2, 4])
    tiles_extra.append([col_ini + 2, l1, 1])
    tiles_extra.append([col_ini + 3, l2, 5])
    tiles_extra.append([col_ini + 3, l1, 1])

    # Platô elevado
    c_plato = col_ini + 4
    for c in range(c_plato, c_plato + largura_topo):
        tiles_extra.append([c, l2, 1])
        tiles_extra.append([c, l1, 1])

    # Descida 22.5° em 4 tiles (ideal para rolar e atingir velocidade máxima!)
    c_desc = c_plato + largura_topo
    tiles_extra.append([c_desc, l2, 6])
    tiles_extra.append([c_desc, l1, 1])
    tiles_extra.append([c_desc + 1, l2, 7])
    tiles_extra.append([c_desc + 1, l1, 1])
    tiles_extra.append([c_desc + 2, l1, 6])
    tiles_extra.append([c_desc + 3, l1, 7])

    # Anéis acompanhando o topo e a descida
    _adicionar_linha_aneis(aneis, (c_plato + 0.5) * tam, l2 * tam - 32.0, qtd=max(3, largura_topo), espaco_x=34.0)
    _adicionar_arco_aneis(aneis, (c_desc + 2.0) * tam, l1 * tam - 38.0, qtd=4, espaco_x=34.0, altura_arco=26.0)
    return c_desc + 6


def _adicionar_rota_aerea_mola(
    tiles_extra: list[list[int]],
    molas: list[dict[str, Any]],
    aneis: list[list[float]],
    col_ini: int,
    largura_plat: int,
    tam: int,
    superficie_lin: int = 16,
) -> int:
    """Cria uma mola impulsionadora levando a uma plataforma semi-sólida aérea cheia de anéis."""
    mola_x = (col_ini + 1.0) * tam
    molas.append({"x": round(mola_x, 1), "y": float(superficie_lin * tam), "forca": -760.0})

    lin_plat = superficie_lin - 5
    c_plat_ini = col_ini + 3
    for c in range(c_plat_ini, c_plat_ini + largura_plat):
        tiles_extra.append([c, lin_plat, 8])  # Semi-sólida

    _adicionar_linha_aneis(
        aneis, (c_plat_ini + 0.5) * tam, lin_plat * tam - 34.0, qtd=min(6, largura_plat), espaco_x=34.0
    )
    return c_plat_ini + largura_plat + 2


def _adicionar_ponte_agua(
    piscinas_agua: list[list[int]],
    pontes: list[list[float]],
    aneis: list[list[float]],
    col_ini: int,
    tam: int,
    superficie_lin: int = 16,
) -> int:
    """Adiciona lago decorativo com ponte suspensa e arco de anéis."""
    col_fim = col_ini + 6
    piscinas_agua.append([col_ini, col_fim, superficie_lin])
    pontes.append([round((col_ini + 3.5) * tam, 1), float(superficie_lin * tam + 10.0)])
    _adicionar_arco_aneis(
        aneis, (col_ini + 3.5) * tam, superficie_lin * tam - 36.0, qtd=5, espaco_x=36.0, altura_arco=46.0
    )
    return col_fim + 3


def _adicionar_plataforma_movel_secao(
    plataformas_moveis: list[dict[str, Any]],
    espinhos: list[dict[str, Any]],
    aneis: list[list[float]],
    col_ini: int,
    velocidade: float,
    tam: int,
    superficie_lin: int = 16,
    colocar_espinhos: bool = True,
) -> int:
    """Adiciona uma plataforma móvel elevada (opcionalmente sobre espinhos evitáveis)."""
    x1 = (col_ini + 1.0) * tam
    x2 = (col_ini + 7.5) * tam
    y_plat = float((superficie_lin - 4) * tam + 10.0)
    plataformas_moveis.append({
        "x1": round(x1, 1),
        "y1": y_plat,
        "x2": round(x2, 1),
        "y2": y_plat,
        "velocidade": round(velocidade, 1),
    })
    _adicionar_arco_aneis(aneis, (x1 + x2) * 0.5, y_plat - 42.0, qtd=4, espaco_x=38.0, altura_arco=28.0)

    if colocar_espinhos:
        esp_x = (col_ini + 4.0) * tam
        espinhos.append({"x": round(esp_x, 1), "y": float(superficie_lin * tam), "angulo": 0.0})
        espinhos.append({"x": round(esp_x + 32.0, 1), "y": float(superficie_lin * tam), "angulo": 0.0})

    return col_ini + 10


def gerar_mapa_automatico(numero_fase: int, seed: int | None = None) -> dict[str, Any]:
    """
    Gera automaticamente uma fase completa e balanceada para o número informado (1 a 10).
    Se `seed` for None, usa a semente determinística da campanha para reprodutibilidade.
    """
    idx_tema = max(0, min(len(TEMAS_FASES) - 1, numero_fase - 1))
    tema = TEMAS_FASES[idx_tema]
    rng = random.Random(seed if seed is not None else tema["seed"])

    tam = config.TAMANHO_TILE
    colunas = int(tema["colunas"])
    linhas = 20
    superficie_lin = 16
    y_chao = float(superficie_lin * tam)
    dif = int(tema["dificuldade"])

    tiles_extra: list[list[int]] = []
    piscinas_agua: list[list[int]] = []
    pontes: list[list[float]] = []
    aneis: list[list[float]] = []
    molas: list[dict[str, Any]] = []
    espinhos: list[dict[str, Any]] = []
    plataformas_moveis: list[dict[str, Any]] = []
    inimigos_terrestres: list[dict[str, Any]] = []
    inimigos_voadores: list[dict[str, Any]] = []
    escortes_eggmobile: list[dict[str, Any]] = []
    checkpoints: list[list[float]] = []
    decoracoes: list[dict[str, Any]] = []

    # Reta inicial amigável com fileira de anéis
    _adicionar_linha_aneis(aneis, 210.0, y_chao - 32.0, qtd=5, espaco_x=36.0)

    # Reserva espaço no final para arena do chefe / portal
    col_limite_geracao = colunas - (28 if tema["tem_chefe"] else 16)
    col_atual = 15
    col_meio = col_limite_geracao // 2
    checkpoint_colocado = False

    # Conjunto de colunas ocupadas por obstáculos/água para não sobrepor decorações
    colunas_ocupadas: set[int] = set()

    # Pool de segmentos variados (pesos ajustados pela fase)
    segmentos = ["colina_45", "encosta_suave", "mola_aerea", "ponte_agua", "plat_movel"]
    ultimo_seg = ""

    while col_atual < col_limite_geracao - 12:
        # Checkpoint próximo à metade da fase
        if not checkpoint_colocado and col_atual >= col_meio:
            cp_x = (col_atual + 2.0) * tam
            checkpoints.append([round(cp_x, 1), y_chao])
            for c in range(col_atual, col_atual + 5):
                colunas_ocupadas.add(c)
            col_atual += 5
            checkpoint_colocado = True
            continue

        # Escolhe segmento diferente do anterior para variedade
        opcoes = [s for s in segmentos if s != ultimo_seg]
        seg = rng.choice(opcoes)
        ultimo_seg = seg
        col_antes = col_atual

        if seg == "colina_45":
            larg = rng.randint(3, 5)
            col_atual = _adicionar_colina_45(tiles_extra, aneis, col_atual, larg, tam, superficie_lin)
            # Inimigo patrulheiro depois da colina
            if col_atual + 5 < col_limite_geracao:
                ex = (col_atual + 2.0) * tam
                inimigos_terrestres.append({
                    "x": round(ex, 1),
                    "y": y_chao,
                    "limite_esq": round(ex - 64.0, 1),
                    "limite_dir": round(ex + 64.0, 1),
                    "velocidade": float(50 + dif * 8),
                })
                col_atual += 5

        elif seg == "encosta_suave":
            larg = rng.randint(4, 6)
            col_atual = _adicionar_encosta_suave(tiles_extra, aneis, col_atual, larg, tam, superficie_lin)
            # Badnik voador acima da saída da rampa
            if dif >= 2 and rng.random() < 0.75:
                vx = (col_atual - 2.0) * tam
                inimigos_voadores.append({
                    "x": round(vx, 1),
                    "y": y_chao - 140.0,
                    "limite_esq": round(vx - 95.0, 1),
                    "limite_dir": round(vx + 95.0, 1),
                    "velocidade": float(62 + dif * 7),
                })

        elif seg == "mola_aerea":
            larg = rng.randint(5, 7)
            col_atual = _adicionar_rota_aerea_mola(tiles_extra, molas, aneis, col_atual, larg, tam, superficie_lin)
            # Espinho opcional sob a plataforma aérea em fases mais avançadas
            if dif >= 2 and rng.random() < 0.7:
                sx = (col_antes + 5.0) * tam
                espinhos.append({"x": round(sx, 1), "y": y_chao, "angulo": 0.0})
                if dif >= 4:
                    espinhos.append({"x": round(sx + 32.0, 1), "y": y_chao, "angulo": 0.0})

        elif seg == "ponte_agua":
            col_atual = _adicionar_ponte_agua(piscinas_agua, pontes, aneis, col_atual, tam, superficie_lin)
            # Badnik sobre a ponte
            if rng.random() < 0.65:
                bx = (col_antes + 3.5) * tam
                inimigos_voadores.append({
                    "x": round(bx, 1),
                    "y": y_chao - 125.0,
                    "limite_esq": round(bx - 80.0, 1),
                    "limite_dir": round(bx + 80.0, 1),
                    "velocidade": float(60 + dif * 6),
                })

        elif seg == "plat_movel":
            vel_p = float(65 + dif * 8)
            col_atual = _adicionar_plataforma_movel_secao(
                plataformas_moveis,
                espinhos,
                aneis,
                col_atual,
                vel_p,
                tam,
                superficie_lin,
                colocar_espinhos=(dif >= 2),
            )
            # Eggmobile escorte em fases 3+
            if dif >= 3 and rng.random() < 0.6:
                ex = (col_antes + 5.0) * tam
                escortes_eggmobile.append({
                    "x": round(ex, 1),
                    "y": y_chao - 95.0,
                    "limite_esq": round(ex - 110.0, 1),
                    "limite_dir": round(ex + 110.0, 1),
                    "velocidade": float(78 + dif * 7),
                })

        for c in range(col_antes, col_atual):
            colunas_ocupadas.add(c)

        # Espaço de respiro entre segmentos
        col_atual += rng.randint(2, 4)

    # Garante pelo menos 1 checkpoint
    if not checkpoints:
        checkpoints.append([round((colunas * 0.5) * tam, 1), y_chao])

    # Arena do Chefe (quando aplicável)
    chefe = None
    if tema["tem_chefe"]:
        col_arena = col_limite_geracao + 3
        # Mola de entrada + plataforma elevada de apoio na arena
        molas.append({"x": float((col_arena - 1) * tam), "y": y_chao, "forca": -720.0})
        for c in range(col_arena + 4, col_arena + 9):
            tiles_extra.append([c, superficie_lin - 4, 8])
        _adicionar_arco_aneis(aneis, (col_arena + 6.5) * tam, y_chao - 55.0, qtd=5, espaco_x=36.0, altura_arco=45.0)

        arena_cx = (col_arena + 10.0) * tam
        chefe = {
            "x": round(arena_cx, 1),
            "y": y_chao - 115.0,
            "limite_esq": round((col_arena + 2.0) * tam, 1),
            "limite_dir": round((col_arena + 17.0) * tam, 1),
            "velocidade": float(105 + dif * 12),
            "vida": int(tema.get("vida_chefe", 3)),
        }

    # Portal final (Rainbow Ring) com linha de anéis de boas-vindas
    portal_x = float((colunas - 6) * tam)
    _adicionar_linha_aneis(aneis, portal_x - 190.0, y_chao - 32.0, qtd=4, espaco_x=36.0)

    # Decorações automáticas ao longo das colunas planas livres
    tipos_dec = ["arvore_grande", "arvore_media", "arbusto", "flor", "cogumelo_peq", "cogumelo_grd"]
    pesos_dec = [0.22, 0.22, 0.20, 0.16, 0.10, 0.10]

    # Mapa rápido para saber colunas com água ou rampa
    cols_agua: set[int] = set()
    for c0, c1, _ in piscinas_agua:
        for c in range(c0 - 1, c1 + 2):
            cols_agua.add(c)
    cols_elevadas: dict[int, int] = {}
    for col, lin, tipo in tiles_extra:
        if tipo in (1, 2, 3, 4, 5, 6, 7):
            cols_elevadas[col] = min(cols_elevadas.get(col, superficie_lin), lin)

    col_d = 4
    while col_d < colunas - 8:
        if col_d not in cols_agua:
            lin_topo = cols_elevadas.get(col_d, superficie_lin)
            # Só coloca decoração em topo plano (não diretamente sobre rampa)
            eh_rampa = any(c == col_d and t in (2, 3, 4, 5, 6, 7) for c, _, t in tiles_extra)
            if not eh_rampa:
                tipo_escolhido = rng.choices(tipos_dec, weights=pesos_dec, k=1)[0]
                decoracoes.append({
                    "tipo": tipo_escolhido,
                    "x": round((col_d + 0.5) * tam, 1),
                    "y": float(lin_topo * tam),
                })
        col_d += rng.randint(4, 8)

    return {
        "numero": tema["numero"],
        "nome": tema["nome"],
        "subtitulo": tema["subtitulo"],
        "dificuldade": dif,
        "musica_padrao": tema["musica"],
        "cor_ceu": tema["cor_ceu"],
        "tint_atmosfera": tema["tint_atmosfera"],
        "colunas": colunas,
        "linhas": linhas,
        "tamanho_tile": tam,
        "posicao_inicial": [96, int(y_chao)],
        "terreno_extra": tiles_extra,
        "piscinas_agua": piscinas_agua,
        "pontes": pontes,
        "checkpoints": checkpoints,
        "portal_vitoria": [round(portal_x, 1), round(y_chao - 64.0, 1)],
        "aneis": aneis,
        "molas": molas,
        "espinhos": espinhos,
        "plataformas_moveis": plataformas_moveis,
        "inimigos_terrestres": inimigos_terrestres,
        "inimigos_voadores": inimigos_voadores,
        "escortes_eggmobile": escortes_eggmobile,
        "chefe": chefe,
        "decoracoes": decoracoes,
    }


def salvar_mapa_json(dados_mapa: dict[str, Any], caminho: str) -> str:
    """Salva o dicionário do mapa em JSON formatado UTF-8."""
    os.makedirs(os.path.dirname(caminho) or ".", exist_ok=True)
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(dados_mapa, f, indent=2, ensure_ascii=False)
    return caminho


def gerar_campanha_10_mapas(diretorio_saida: str = os.path.join("data", "levels_v2")) -> list[str]:
    """Gera automaticamente todos os 10 mapas oficiais da campanha da Versão 2."""
    os.makedirs(diretorio_saida, exist_ok=True)
    caminhos: list[str] = []
    for num in range(1, 11):
        dados = gerar_mapa_automatico(num)
        caminho = os.path.join(diretorio_saida, f"level_{num:02d}.json")
        salvar_mapa_json(dados, caminho)
        caminhos.append(caminho)
    return caminhos


if __name__ == "__main__":
    arquivos = gerar_campanha_10_mapas()
    print(f"Gerados {len(arquivos)} mapas automaticamente em data/levels_v2/:")
    for arq in arquivos:
        print(" -", arq)
