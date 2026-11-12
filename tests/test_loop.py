"""Testes unitários para o módulo core/loop.py (R5)."""

import pytest
from core.loop import GameLoop


def test_game_loop_passo_fixo():
    loop = GameLoop(passo_fixo=1.0 / 60.0, max_subpassos=5)
    loop.iniciar()

    ticks_executados = 0
    frames_executados = 0

    def mock_eventos():
        return True

    def mock_fisica(dt):
        nonlocal ticks_executados
        ticks_executados += 1
        assert pytest.approx(dt) == 1.0 / 60.0

    def mock_render(alfa):
        nonlocal frames_executados
        frames_executados += 1
        assert 0.0 <= alfa <= 1.0

    # Simula um avanço de tempo injetando no acumulador
    loop.acumulador = (1.0 / 60.0) * 2.5  # Deve rodar 2 sub-passos de física e sobrar 0.5

    loop.processar_passo(mock_eventos, mock_fisica, mock_render)

    assert ticks_executados == 2
    assert frames_executados == 1
    # Sobrou 0.5 passo, então alfa deve ser ~0.5
    assert pytest.approx(loop.acumulador, abs=1e-4) == (1.0 / 60.0) * 0.5

