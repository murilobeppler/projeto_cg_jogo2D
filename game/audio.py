"""
game/audio.py - Gerenciamento de Efeitos Sonoros e Músicas Livres de Direitos.

Carrega e executa os efeitos sonoros do Freesound (Brad Wesson, Harriet Niamh, Euphrosyyn)
e as trilhas sonoras livres organizadas na Fase 0.
Possui proteção contra ausência de dispositivo de áudio (fallback silencioso resiliente).
"""

from __future__ import annotations
import os
import pygame


class GerenciadorAudio:
    """Gerencia reprodução de trilhas musicais (BGM) e efeitos sonoros (SFX)."""

    def __init__(self):
        self.disponivel = False
        self.efeitos: dict[str, pygame.mixer.Sound] = {}
        self.musica_atual: str | None = None

        self._inicializar_mixer()
        if self.disponivel:
            self._carregar_efeitos()

    def _inicializar_mixer(self) -> None:
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
            self.disponivel = True
        except Exception:
            self.disponivel = False

    def _carregar_efeitos(self) -> None:
        sfx_dir = os.path.join("assets", "audio", "sfx")
        mapeamento = {
            "pulo": os.path.join(sfx_dir, "415081__harrietniamh__video-game-jump.wav"),
            "anel": os.path.join(sfx_dir, "135936__bradwesson__collectcoin.wav"),
            "game_over": os.path.join(sfx_dir, "Gameover.wav"),
            "game_over_8bit": os.path.join(sfx_dir, "442127__euphrosyyn__8-bit-game-over.wav"),
            "selecao": os.path.join(sfx_dir, "Select.wav"),
        }

        for nome, caminho in mapeamento.items():
            if os.path.exists(caminho):
                try:
                    som = pygame.mixer.Sound(caminho)
                    som.set_volume(0.6)
                    self.efeitos[nome] = som
                except Exception:
                    pass

    def tocar_efeito(self, nome: str) -> None:
        """Toca um efeito sonoro caso o mixer esteja disponível."""
        if not self.disponivel:
            return
        som = self.efeitos.get(nome)
        if som:
            som.play()

    def tocar_musica(self, nome_arquivo: str = "Overworld.wav", loop: bool = True) -> None:
        """Inicia reprodução em loop da trilha de fundo BGM."""
        if not self.disponivel:
            return
        caminho_bgm = os.path.join("assets", "audio", "bgm", nome_arquivo)
        if os.path.exists(caminho_bgm):
            try:
                pygame.mixer.music.load(caminho_bgm)
                pygame.mixer.music.set_volume(0.4)
                pygame.mixer.music.play(-1 if loop else 0)
                self.musica_atual = nome_arquivo
            except Exception:
                pass

    def parar_musica(self) -> None:
        if self.disponivel:
            try:
                pygame.mixer.music.stop()
            except Exception:
                pass

