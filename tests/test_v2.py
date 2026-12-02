"""Testes automatizados para a Versão 2 (assets, 10 mapas, mapa-múndi, áudio BGM, tela cheia e créditos)."""

import math
import os
import pygame
import pytest

import config
from core.matrix import matriz_modelo
from core.collision import AABB
from game_v2.assets_loader import BancoAssetsV2, _decompor_matriz_modelo
from game_v2.engine_v2 import MotorJogoV2, EstadoJogoV2
from game_v2.map_generator import gerar_mapa_automatico, gerar_campanha_10_mapas
from game_v2.ui_v2 import ponto_em_aabb, POSICOES_NOS_MAPA


@pytest.fixture
def superficie_v2():
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    os.environ["SDL_AUDIODRIVER"] = "dummy"
    pygame.init()
    return pygame.Surface((config.LARGURA_TELA, config.ALTURA_TELA))


def test_decomposicao_matriz_com_espelhamento_e_rotacao():
    ang = math.radians(30.0)
    m = matriz_modelo(100.0, 200.0, angulo_rad=ang, escala_x=-1.2, escala_y=0.8)
    ang_ext, sx, sy, espelhado = _decompor_matriz_modelo(m)
    assert espelhado is True
    assert pytest.approx(ang_ext, abs=1e-5) == ang
    assert pytest.approx(sx, abs=1e-5) == 1.2
    assert pytest.approx(sy, abs=1e-5) == 0.8


def test_carregamento_completo_assets_v2(superficie_v2):
    assets = BancoAssetsV2()
    assert len(assets.title_frames) == 2
    assert assets.fundo_green_hill is not None
    assert len(assets.anel_frames) == 8
    assert assets.portal_rainbow is not None
    assert assets.badnik_voador is not None
    assert len(assets.eggman_run) >= 3
    assert len(assets.eggmobile_cinza) >= 4
    assert len(assets.eggmobile_vermelho) >= 2
    assert "idle" in assets.heroi_animacoes and len(assets.heroi_animacoes["idle"]) >= 1
    assert "run" in assets.heroi_animacoes and len(assets.heroi_animacoes["run"]) >= 5
    assert "super_run" in assets.heroi_animacoes and len(assets.heroi_animacoes["super_run"]) >= 4
    assert "roll_ground" in assets.heroi_animacoes
    assert "roll_air" in assets.heroi_animacoes
    assert "victory" in assets.heroi_animacoes
    assert set(assets.rampas.keys()) == {2, 3, 4, 5, 6, 7}
    assert "arvore_grande" in assets.props and "nuvem" in assets.props and "ponte" in assets.props


def test_ponto_em_aabb_botoes_menu():
    caixa = AABB(100.0, 200.0, 300.0, 240.0)
    assert ponto_em_aabb(150.0, 220.0, caixa)
    assert not ponto_em_aabb(99.0, 220.0, caixa)
    assert not ponto_em_aabb(150.0, 250.0, caixa)


def test_gerador_automatico_10_mapas(tmp_path):
    caminhos = gerar_campanha_10_mapas(str(tmp_path))
    assert len(caminhos) == 10
    for idx, p in enumerate(caminhos, start=1):
        assert os.path.exists(p)
        mapa = gerar_mapa_automatico(idx)
        assert mapa["numero"] == idx
        assert len(mapa["aneis"]) >= 15
        assert len(mapa["checkpoints"]) >= 1
        assert len(mapa["portal_vitoria"]) == 2
        assert len(mapa["terreno_extra"]) > 0
    # Fase 10 sempre tem chefe final com 5 HP
    m10 = gerar_mapa_automatico(10)
    assert m10["chefe"] is not None
    assert m10["chefe"]["vida"] == 5


def test_troca_musica_e_tela_cheia(superficie_v2):
    motor = MotorJogoV2(superficie_v2)
    faixa_inicial = motor.audio.musica_atual_nome
    faixa_2 = motor.audio.proxima_faixa()
    faixa_3 = motor.audio.proxima_faixa()
    faixa_volta = motor.audio.proxima_faixa()

    assert faixa_2 != faixa_inicial
    assert faixa_3 != faixa_2
    assert faixa_volta == faixa_inicial
    assert len(motor.audio.faixas_carregadas) == 3

    # Alternância de tela cheia
    assert motor.tela_cheia is False
    assert motor.alternar_tela_cheia() is True
    assert motor.alternar_tela_cheia() is False


def test_bloqueio_fases_e_chefe_obrigatorio(superficie_v2):
    motor = MotorJogoV2(superficie_v2)
    assert motor.estado == EstadoJogoV2.MENU_PRINCIPAL
    assert len(motor.caminhos_fases) == 10
    assert len(POSICOES_NOS_MAPA) == 10

    # Inicialmente apenas a Fase 1 está desbloqueada!
    assert motor.fase_esta_desbloqueada(1) is True
    assert motor.fase_esta_desbloqueada(2) is False
    assert motor.fase_esta_desbloqueada(10) is False
    assert motor.iniciar_fase(2) is False
    assert motor.estado == EstadoJogoV2.MENU_PRINCIPAL

    # Conclui Fase 1 -> libera Fase 2
    assert motor.iniciar_fase(1) is True
    assert motor.estado == EstadoJogoV2.JOGANDO
    motor.heroi.x = motor.nivel.portal.x
    motor.heroi.y = motor.nivel.portal.y + 10.0
    motor._atualizar_fisica(1.0 / 60.0)
    assert motor.estado == EstadoJogoV2.VITORIA
    assert 1 in motor.fases_concluidas
    assert motor.fase_esta_desbloqueada(2) is True
    assert motor.fase_esta_desbloqueada(3) is False

    # Libera fases 1..9 para testar Fase 10 (fase de chefe final!)
    motor.fases_concluidas = set(range(1, 10))
    assert motor.fase_esta_desbloqueada(10) is True
    assert motor.iniciar_fase(10) is True
    assert motor.nivel.chefe is not None
    assert motor.nivel.portal_bloqueado is True

    # Tentar atravessar o portal com o chefe VIVO deve bloquear e repelir o jogador!
    motor.heroi.x = motor.nivel.portal.x
    motor.heroi.y = motor.nivel.portal.y + 10.0
    motor._atualizar_fisica(1.0 / 60.0)
    assert motor.estado == EstadoJogoV2.JOGANDO
    assert motor.heroi.vx < 0.0
    assert 10 not in motor.fases_concluidas

    # Renderiza portal selado + HUD do chefe
    motor._renderizar(1.0)

    # Derrota o Chefe Eggmobile (5 golpes) -> destrava o portal!
    while motor.nivel.chefe.vivo:
        motor.nivel.chefe.tempo_invulneravel = 0.0
        motor.nivel.chefe.receber_golpe()
    assert motor.nivel.portal_bloqueado is False

    # Agora atravessar o portal da Fase 10 leva à Tela de Conclusão + Mini-Créditos!
    motor.heroi.x = motor.nivel.portal.x
    motor.heroi.y = motor.nivel.portal.y + 10.0
    motor._atualizar_fisica(1.0 / 60.0)
    assert motor.estado == EstadoJogoV2.CONCLUSAO_JOGO
    assert 10 in motor.fases_concluidas

    # Renderiza Mapa, Conclusão, Vitória, Pausa e Game Over
    motor._atualizar_fisica(0.5)
    motor._renderizar(1.0)
    motor.abrir_mapa_mundo(10)
    motor._renderizar(1.0)
    motor.estado = EstadoJogoV2.VITORIA
    motor._renderizar(1.0)
    motor.estado = EstadoJogoV2.PAUSADO
    motor._renderizar(1.0)
    motor.estado = EstadoJogoV2.GAME_OVER
    motor._renderizar(1.0)


def test_rampa_nao_zera_velocidade_ao_subir(superficie_v2):
    motor = MotorJogoV2(superficie_v2)
    assert motor.iniciar_fase(1) is True
    motor.entrada._teclas_pressionadas.add(pygame.K_RIGHT)

    # Acelera na reta inicial e sobe a primeira colina 45° (x ~ 480..580)
    subiu_colina = False
    for _ in range(150):
        motor._atualizar_fisica(1.0 / 60.0)
        if 510.0 <= motor.heroi.x <= 580.0 and motor.heroi.y <= 485.0:
            subiu_colina = True
            assert motor.heroi.vx > 200.0
            break
    assert subiu_colina is True
