"""Testes de integração e gameplay para verificar o ciclo de vida do jogo sem display físico."""

import os
import pygame
import pytest

import config
from game.engine import MotorJogo, EstadoJogo


@pytest.fixture
def superficie_teste():
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    os.environ["SDL_AUDIODRIVER"] = "dummy"
    pygame.init()
    surf = pygame.Surface((config.LARGURA_TELA, config.ALTURA_TELA))
    return surf


def test_fluxo_inicializacao_e_gameplay(superficie_teste):
    motor = MotorJogo(superficie_teste)
    assert motor.estado == EstadoJogo.MENU_PRINCIPAL

    # Inicia um novo jogo
    motor.iniciar_novo_jogo()
    assert motor.estado == EstadoJogo.JOGANDO
    assert motor.heroi is not None
    assert motor.nivel is not None

    pos_inicial_x = motor.heroi.x
    pos_inicial_y = motor.heroi.y

    # Simula entrada: pressiona seta para a direita
    motor.entrada._teclas_pressionadas.add(pygame.K_RIGHT)

    # Executa 30 ticks de física (0.5s de jogo)
    for _ in range(30):
        motor._atualizar_fisica(1.0 / 60.0)

    # O herói deve ter acelerado e se movido para a direita com momentum
    assert motor.heroi.vx > 0.0
    assert motor.heroi.x > pos_inicial_x

    # Simula pulo
    motor.entrada._teclas_apenas_pressionadas.add(pygame.K_SPACE)
    motor.entrada._teclas_pressionadas.add(pygame.K_SPACE)
    motor._atualizar_fisica(1.0 / 60.0)
    assert motor.heroi.vy < 0.0  # Velocidade ascendente

    # Renderiza um frame com interpolação alfa = 0.5
    motor._renderizar(0.5)

    # Ativa Modo Debug (F1) e renderiza novamente
    motor.ui.alternar_debug()
    assert motor.ui.modo_debug
    motor._renderizar(1.0)

