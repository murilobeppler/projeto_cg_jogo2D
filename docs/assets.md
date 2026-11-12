# Catálogo de Assets e Candidatos de Domínio Público

Este documento cataloga os pacotes de assets candidatos para o projeto, em estrito cumprimento às **regras inegociáveis do professor**:
1. **Arte e Personagem 100% Originais**: Proibido uso de sprites, nomes, logotipos ou músicas protegidas pela SEGA (Sonic, Eggman, Badniks oficiais, Green Hill Zone).
2. **Licenças Permitidas**: Somente licenças **CC0 (Domínio Público)** ou **CC-BY (Atribuição)**.
3. **Regra R7 (Primitivas Gráficas)**: Elementos avaliados obrigatoriamente como primitivas geométricas (anéis, molas, espinhos, partículas, HUD e eixos locais) são desenhados **matematicamente por código**, sem depender de texturas de terceiros.

---

## 1. Pacotes Candidatos Recomendados

### A. Kenney.nl (Licença: CC0 1.0 Universal)
*Autor: Kenney Vleugels (Asset Jesus) — Domínio Público total, sem necessidade de pagamento de royalties.*

| Pacote | Conteúdo | Link | Licença | Uso Previsto |
| :--- | :--- | :--- | :--- | :--- |
| **Kenney Pixel Platformer** | Personagens originais, tilesets modulares de encostas e grama, armadilhas | [kenney.nl/assets/pixel-platformer](https://kenney.nl/assets/pixel-platformer) | CC0 | Tiles de cenário e rampas |
| **Kenney Impact Sounds** | Efeitos de colisão, pulos, quique e aterrissagem | [kenney.nl/assets/impact-sounds](https://kenney.nl/assets/impact-sounds) | CC0 | SFX de mola e impacto |
| **Kenney UI Audio** | Cliques, bipes e navegação de menu | [kenney.nl/assets/ui-audio](https://kenney.nl/assets/ui-audio) | CC0 | Navegação no menu inicial e pausa |

### B. itch.io: Pixel Frog (Licença: CC0 1.0 Universal)
*Autor: Pixel Frog — Alta resolução em pixel art com animações fluidas.*

| Pacote | Conteúdo | Link | Licença | Uso Previsto |
| :--- | :--- | :--- | :--- | :--- |
| **Pixel Adventure 1** | Personagens originais (Ninja Frog, Mask Dude, Pink Man), corrida veloz, rolamento, pulo duplo, poeira de arrancada | [pixelfrog-assets.itch.io/pixel-adventure-1](https://pixelfrog-assets.itch.io/pixel-adventure-1) | CC0 | **Candidato Principal para o Herói Original** |
| **Pixel Adventure 2** | Inimigos originais (Chameleon, Radish, Bunny), caixas de madeira, plataformas flutuantes | [pixelfrog-assets.itch.io/pixel-adventure-2](https://pixelfrog-assets.itch.io/pixel-adventure-2) | CC0 | Inimigos e plataformas móveis |

### C. itch.io: Ansimuz (Licença: CC0 1.0 Universal)
*Autor: Luis Zuno (Ansimuz) — Especialista em jogos de plataforma estilo retrô.*

| Pacote | Conteúdo | Link | Licença | Uso Previsto |
| :--- | :--- | :--- | :--- | :--- |
| **Sunny Land Forest** | Personagem original (Raposa veloz / Foxy), cenários parallax com árvores, nuvens distantes e montanhas | [ansimuz.itch.io/sunny-land-pixel-game-art](https://ansimuz.itch.io/sunny-land-pixel-game-art) | CC0 | Camadas de Parallax de fundo e bioma de colinas |

### D. OpenGameArt.org (Licença: CC0 / CC-BY 3.0)
| Autor / Pacote | Conteúdo | Link | Licença | Uso Previsto |
| :--- | :--- | :--- | :--- | :--- |
| **Buch (Platformer Tiles)** | Conjunto de terrenos inclinados em 45° e 22.5° | [opengameart.org/content/platformer-tiles-0](https://opengameart.org/content/platformer-tiles-0) | CC0 | Mapeamento de rampas com heightmap |
| **SubspaceAudio** | Pacote 8-bit / 16-bit Jingle & Chiptune pack | [opengameart.org/content/512-sound-effects-8-bit-style](https://opengameart.org/content/512-sound-effects-8-bit-style) | CC0 | Efeitos sonoros complementares |

---

## 2. Assets Integrados e Organizados no Projeto

Os arquivos que estavam na raiz foram triados e organizados na pasta `assets/`:

### A. Efeitos Sonoros Livres (`assets/audio/sfx/`)
1. `135936__bradwesson__collectcoin.wav`: Som de coleta de energia (Autor: Brad Wesson via Freesound, CC0).
2. `415081__harrietniamh__video-game-jump.wav`: Som de impulso de salto (Autora: Harriet Niamh via Freesound, CC0).
3. `442127__euphrosyyn__8-bit-game-over.wav`: Som de derrota chiptune (Autora: euphrosyyn via Freesound, CC0).
4. `Select.wav`: Efeito de confirmação na UI.
5. `Gameover.wav`: Jingle curto de fim de jogo.

### B. Trilhas de Fundo (`assets/audio/bgm/`)
1. `Overworld.wav`: Música chiptune animada para a fase de plataforma.
2. `Escape.wav`: Música de alta adrenalina e ritmo rápido.

### C. Cenário e Interface (`assets/tiles/` e `assets/ui/`)
1. `assets/tiles/generic_platformer_tiles.png`: Folha de tiles neutros de 1024x768 contendo blocos sólidos e plataformas.
2. `assets/ui/title.png` e `assets/ui/title2.png`: Telas conceituais para menus.

### D. Isolamento de Arquivos de Referência (`assets/reference_sega/`)
Os arquivos contendo material ripado da SEGA (`Sonic art assets.7z`, `FREE DOWNLOAD SONIC SPRITES!!!!!!!`, `badnik1-0.png`, `Green hill.wav`, etc.) foram **isolados nesta subpasta exclusivamente para estudo mecânico e consulta de proporções**. Eles **não** farão parte do release final nem da entrega do trabalho, resguardando a originalidade do projeto perante a banca.

---

## 3. Elementos Vetoriais Nativos (Regra R7)
Para atender à exigência do professor de desenhar elementos essenciais com **primitivas gráficas (linhas e polígonos transformados)**:
- **Anel de Energia:** Polígono regular de 8 ou 12 vértices, animado via rotação $R(\theta)$ e pulsação de escala $S(s, s)$.
- **Mola Impulsionadora:** Estrutura formada por losango/ziguezague de linhas e base retangular, animada via escala não-uniforme $S(1.4, 0.4)$ na compressão e $S(0.7, 1.6)$ na extensão.
- **Espinhos:** Triângulos regulares com preenchimento e borda, posicionados e orientados pela matriz $T \cdot R$.
- **Partículas:** Triângulos e polígonos concêntricos com translação balística, escala decrescente e rotação própria.
- **HUD e Modo Debug:** Vetores e texto renderizados com retângulos, círculos e eixos cartesianos locais de cada entidade.

