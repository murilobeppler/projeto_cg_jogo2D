"""Testes unitários para o módulo core/input.py (R6)."""

import pygame
import pytest
from core.input import GerenciadorEntrada


def test_gerenciador_entrada_teclas():
    # Inicializa pygame headless para os testes
    pygame.init()
    entrada = GerenciadorEntrada()

    # Simula pressionar a tecla ESPACO
    entrada._teclas_apenas_pressionadas.add(pygame.K_SPACE)
    entrada._teclas_pressionadas.add(pygame.K_SPACE)

    assert entrada.tecla_pressionada(pygame.K_SPACE)
    assert entrada.tecla_apenas_pressionada(pygame.K_SPACE)
    assert entrada.pulo_apenas_pressionado
    assert entrada.pulo_mantido

    # Simula transição para o próximo quadro (mantém pressionada, mas não just_pressed)
    entrada._teclas_apenas_pressionadas.clear()
    assert entrada.tecla_pressionada(pygame.K_SPACE)
    assert not entrada.tecla_apenas_pressionada(pygame.K_SPACE)
    assert entrada.pulo_mantido

    # Simula soltar a tecla
    entrada._teclas_pressionadas.discard(pygame.K_SPACE)
    entrada._teclas_apenas_soltas.add(pygame.K_SPACE)
    assert not entrada.tecla_pressionada(pygame.K_SPACE)
    assert entrada.tecla_apenas_solta(pygame.K_SPACE)


def test_gerenciador_entrada_eixo_horizontal():
    entrada = GerenciadorEntrada()

    assert entrada.eixo_horizontal == 0.0

    # Pressiona seta direita
    entrada._teclas_pressionadas.add(pygame.K_RIGHT)
    assert entrada.eixo_horizontal == 1.0

    # Pressiona também seta esquerda (anula)
    entrada._teclas_pressionadas.add(pygame.K_LEFT)
    assert entrada.eixo_horizontal == 0.0

    # Solta direita
    entrada._teclas_pressionadas.discard(pygame.K_RIGHT)
    assert entrada.eixo_horizontal == -1.0

