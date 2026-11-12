"""
main.py - Ponto de Entrada Oficial do Jogo AERO: Kinetic Vector.

Projeto 2 da disciplina de Computação Gráfica.
Executável via: python main.py
"""

import sys
import pygame
import config
from game.engine import MotorJogo


def main() -> None:
    # Inicialização dos subsistemas do Pygame
    pygame.init()
    pygame.display.set_caption(config.TITULO_JOGO)

    # Criação da janela gráfica
    tela = pygame.display.set_mode((config.LARGURA_TELA, config.ALTURA_TELA))

    # Instancia e executa o motor do jogo
    motor = MotorJogo(tela)
    try:
        motor.executar()
    except KeyboardInterrupt:
        pass
    finally:
        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    main()

