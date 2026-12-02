"""
main_v2.py - Ponto de Entrada da Versão 2 (10 Mapas Procedurais, Mapa-Múndi, Tela Cheia e Áudio).

Executa a segunda versão do jogo preservando integralmente a primeira versão em main.py.
Executável via: python main_v2.py  (ou .venv\\Scripts\\python.exe main_v2.py)
Pressione F11 (ou Alt+Enter) a qualquer momento para alternar Tela Cheia.
"""

import sys
import pygame
import config
from game_v2.engine_v2 import MotorJogoV2


def main() -> None:
    pygame.init()
    pygame.display.set_caption(f"{config.TITULO_JOGO} — Versão 2 (Campanha 10 Fases)")

    try:
        tela = pygame.display.set_mode((config.LARGURA_TELA, config.ALTURA_TELA), pygame.SCALED)
    except pygame.error:
        tela = pygame.display.set_mode((config.LARGURA_TELA, config.ALTURA_TELA))

    motor = MotorJogoV2(tela, tela_cheia_inicial=False)
    try:
        motor.executar()
    except KeyboardInterrupt:
        pass
    finally:
        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    main()
