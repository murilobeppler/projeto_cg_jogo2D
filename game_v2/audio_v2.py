"""
game_v2/audio_v2.py - Gerenciador Completo de Áudio e Trilhas Sonoras da Versão 2.

Corrige a reprodução de arquivos WAV em formato IMA ADPCM (format 17, exportados do Scratch):
  - pygame.mixer.music.load() não decodifica IMA ADPCM em SDL2_mixer, mas pygame.mixer.Sound()
    decodifica nativamente! Por isso reservamos o Canal 0 exclusivamente para a trilha BGM
    com troca instantânea (tecla M), pausa/mudo (tecla N) e volume independente.

Integra TODOS os áudios da pasta assets/:
  - BGM: Green Hill (assets/reference_sega/Green hill.wav),
         Overworld (assets/audio/bgm/Overworld.wav),
         Escape (assets/audio/bgm/Escape.wav)
  - SFX: collectcoin, video-game-jump, Select, Gameover, 8-bit-game-over.
"""

from __future__ import annotations
import os
import pygame


class GerenciadorAudioV2:
    """Controla BGM (via canal reservado) e todos os SFX do projeto."""

    FAIXAS_BGM = [
        ("Green Hill", os.path.join("assets", "reference_sega", "Green hill.wav")),
        ("Overworld", os.path.join("assets", "audio", "bgm", "Overworld.wav")),
        ("Escape", os.path.join("assets", "audio", "bgm", "Escape.wav")),
    ]

    def __init__(self):
        self.disponivel = False
        self.efeitos: dict[str, pygame.mixer.Sound] = {}
        self.faixas_carregadas: dict[str, pygame.mixer.Sound] = {}
        self.canal_bgm: pygame.mixer.Channel | None = None

        self.indice_faixa = 0
        self.musica_atual_nome = "Green Hill"
        self.volume_bgm = 0.40
        self.mudo = False

        self._inicializar_mixer()
        if self.disponivel:
            self._carregar_efeitos()
            self._carregar_musicas()

    def _inicializar_mixer(self) -> None:
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
            pygame.mixer.set_num_channels(max(8, pygame.mixer.get_num_channels()))
            pygame.mixer.set_reserved(1)
            self.canal_bgm = pygame.mixer.Channel(0)
            self.disponivel = True
        except Exception:
            self.disponivel = False
            self.canal_bgm = None

    def _carregar_efeitos(self) -> None:
        sfx_dir = os.path.join("assets", "audio", "sfx")
        mapa_sfx = {
            "anel": (os.path.join(sfx_dir, "135936__bradwesson__collectcoin.wav"), 0.55),
            "pulo": (os.path.join(sfx_dir, "415081__harrietniamh__video-game-jump.wav"), 0.60),
            "mola": (os.path.join(sfx_dir, "415081__harrietniamh__video-game-jump.wav"), 0.75),
            "selecao": (os.path.join(sfx_dir, "Select.wav"), 0.65),
            "checkpoint": (os.path.join(sfx_dir, "Select.wav"), 0.70),
            "game_over": (os.path.join(sfx_dir, "Gameover.wav"), 0.75),
            "game_over_8bit": (os.path.join(sfx_dir, "442127__euphrosyyn__8-bit-game-over.wav"), 0.55),
            "dano": (os.path.join(sfx_dir, "Gameover.wav"), 0.45),
        }

        for nome, (caminho, vol) in mapa_sfx.items():
            if os.path.exists(caminho):
                try:
                    som = pygame.mixer.Sound(caminho)
                    som.set_volume(vol)
                    self.efeitos[nome] = som
                except Exception:
                    pass

    def _carregar_musicas(self) -> None:
        """Pré-carrega todas as faixas BGM como Sound (decodifica IMA ADPCM perfeitamente)."""
        for nome, caminho in self.FAIXAS_BGM:
            if os.path.exists(caminho):
                try:
                    som = pygame.mixer.Sound(caminho)
                    som.set_volume(self.volume_bgm)
                    self.faixas_carregadas[nome] = som
                except Exception:
                    pass

    def tocar_efeito(self, nome: str) -> None:
        if not self.disponivel or self.mudo:
            return
        som = self.efeitos.get(nome)
        if som is not None:
            som.play()

    def tocar_faixa_por_nome(self, nome_faixa: str, loop: bool = True, forcar_reinicio: bool = False) -> None:
        for idx, (nome, _) in enumerate(self.FAIXAS_BGM):
            if nome.lower() == nome_faixa.lower():
                ja_tocando_mesma = (
                    self.musica_atual_nome == nome
                    and self.canal_bgm is not None
                    and self.canal_bgm.get_busy()
                    and not forcar_reinicio
                )
                self.indice_faixa = idx
                self.musica_atual_nome = nome
                if not ja_tocando_mesma:
                    self._tocar_som_bgm(nome, loop=loop)
                return

    def proxima_faixa(self) -> str:
        """Alterna imediatamente para a próxima música disponível (tecla M)."""
        self.indice_faixa = (self.indice_faixa + 1) % len(self.FAIXAS_BGM)
        nome, _ = self.FAIXAS_BGM[self.indice_faixa]
        self.musica_atual_nome = nome
        self._tocar_som_bgm(nome, loop=True)
        return nome

    def _tocar_som_bgm(self, nome: str, loop: bool = True) -> None:
        if not self.disponivel or self.canal_bgm is None:
            return
        som = self.faixas_carregadas.get(nome)
        if som is None:
            return
        try:
            self.canal_bgm.stop()
            som.set_volume(0.0 if self.mudo else self.volume_bgm)
            self.canal_bgm.play(som, loops=-1 if loop else 0)
            if self.mudo:
                self.canal_bgm.pause()
        except Exception:
            pass

    def alternar_mudo(self) -> bool:
        self.mudo = not self.mudo
        if self.disponivel and self.canal_bgm is not None:
            try:
                if self.mudo:
                    self.canal_bgm.pause()
                else:
                    som = self.faixas_carregadas.get(self.musica_atual_nome)
                    if som is not None:
                        som.set_volume(self.volume_bgm)
                    if self.canal_bgm.get_busy():
                        self.canal_bgm.unpause()
                    else:
                        self._tocar_som_bgm(self.musica_atual_nome, loop=True)
            except Exception:
                pass
        return self.mudo

    def parar_musica(self) -> None:
        if self.disponivel and self.canal_bgm is not None:
            try:
                self.canal_bgm.stop()
            except Exception:
                pass
