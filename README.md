# AERO: Kinetic Vector

> **Projeto 2 da disciplina de Computação Gráfica**  
> Jogo de plataforma 2D de alta velocidade baseado em momentum, com pipeline matemático de matrizes homogêneas 3x3, detecção própria de colisões, animações afins, gerador automático de 10 fases e renderização vetorial por primitivas.

---

## 🎮 Visão Geral das Duas Versões

O repositório mantém **duas versões independentes** que compartilham o mesmo núcleo matemático (`core/`) e as constantes de física (`config.py`):

1. **Versão 1 (`main.py` + `game/`):** Protótipo 100% original em primitivas geométricas (focado integralmente nas regras de originalidade da entrega acadêmica R1–R7).
2. **Versão 2 (`main_v2.py` + `game_v2/`):** Edição completa com sprites animados, tileset 32x32, rampas texturizadas, modo Tela Cheia (`F11`), 3 trilhas musicais trocáveis (`M`), **gerador procedural de mapas**, **campanha de 10 fases com bloqueio progressivo**, **Mapa de Fases interativo**, **portais selados em fases de Chefe** e **Tela de Conclusão com Mini-Créditos**.

---

## 📋 Regras da Disciplina e Conformidade (R1 a R7)

- **R1. Sem Engine:** Implementado do zero em Python com `pygame-ce` (apenas janela, eventos brutos e rasterização) e `numpy` (vetores e matrizes).
- **R2. Transformações Geométricas:** Animações controladas via **Translação ($T$)**, **Rotação ($R$)** e **Escala ($S$)**.
- **R3. Matrizes Homogêneas 3x3:** Pipeline composto por matriz de modelo $M = T \cdot R \cdot S \cdot T(-piv\hat{o})$ e matriz de visão da câmera $V$, com renderização via $\vec{p}' = V \cdot M \cdot \vec{p}$.
- **R4. Detecção de Colisão Própria:** Algoritmos próprios de AABB $\times$ AABB (com vetor de menor penetração — MTV), Círculo $\times$ Círculo, Círculo $\times$ AABB, Point-in-Polygon (Ray-Casting) e colisão com terreno/rampas inclinadas via Heightmaps (sem uso de `colliderect`, `collidepoint` ou `pygame.mask`).
- **R5. Game Loop de Passo Fixo:** Loop determinístico a 60 Hz ($\Delta t = 1/60\text{ s}$) com acumulador de tempo real e interpolação linear ponderada ($\alpha$).
- **R6. Eventos em Tempo Real:** Mapeamento de teclado e mouse com detecção de borda (`just_pressed` / `just_released`).
- **R7. Primitivas Gráficas Permanentes:** Molas elásticas, espinhos, cadeados/selos, partículas, trilhos, HUD, estrelas de dificuldade e Modo Debug (`F1`) desenhados permanentemente via polígonos e linhas transformados.

---

## 🗺️ Progressão das 10 Fases (O que Muda a Cada Nível)

A campanha da Versão 2 possui **10 fases geradas automaticamente** ([game_v2/map_generator.py](file:///c:/Users/User/Documents/dev/compgraf/projeto_cg_jogo2D/game_v2/map_generator.py)) salvas em `data/levels_v2/level_01.json` até `level_10.json`.

### Regras de Desbloqueio e Chefe
- **Bloqueio Sequencial de Fases:** Somente a **Fase 1** começa liberada. No Mapa de Fases, os níveis futuros ficam marcados com um **cadeado vetorial (`BLOQ.`)** e o personagem só consegue avançar até a última fase desbloqueada — para liberar a Fase $N$, é obrigatório concluir a Fase $N - 1$.
- **Portal Selado em Fases de Chefe:** Nas fases com **Chefe Eggmobile** (Fases **3, 6, 8, 9 e 10**), o **Portal Arco-Íris** final começa selado por uma barreira vermelha em X + cadeado. Tentar entrar no portal antes de derrotar o chefe repele o jogador de volta à arena. Só após zerar o HP do chefe o selo se rompe e libera a passagem de fase.
- **Conclusão do Jogo (Fase 10):** Ao derrotar o Chefe Final (5 HP) e atravessar o portal da Fase 10, o jogo abre a **Tela de Conclusão da Campanha** com pontuação acumulada, tempo total, anéis e os **Mini-Créditos da Equipe de Devs**.

### Tabela de Progressão (Fases 1 a 10)

| Fase | Nome | Tamanho | Dificuldade | Atmosfera / Céu | Trilha Padrão | Chefe Eggmobile | O que muda na jogabilidade |
| :---: | :--- | :---: | :---: | :--- | :---: | :---: | :--- |
| **01** | Green Hill — Ato 1 | 135 tiles (4320 px) | 1 / 5 | Dia claro | Green Hill | Não | Reta introdutória, colinas 45°, poucos inimigos lentos (`58 px/s`), sem espinhos em plataformas |
| **02** | Costa das Palmeiras | 145 tiles (4640 px) | 1 / 5 | Costa ciano | Green Hill | Não | Mais pontes suspensas sobre lagos e arcos de anéis |
| **03** | Vale das Encostas | 155 tiles (4960 px) | 2 / 5 | Vale esmeralda | Overworld | **Sim (3 HP)** | Introduz espinhos, Badniks voadores após rampas e o **1º Chefe Eggmobile** (portal selado até derrotar) |
| **04** | Rota das Molas | 155 tiles (4960 px) | 2 / 5 | Céu vibrante | Green Hill | Não | Mais rotas aéreas com molas, plataformas semi-sólidas e inimigos mais rápidos (`66–76 px/s`) |
| **05** | Ponte dos Ventos | 165 tiles (5280 px) | 3 / 5 | Azul profundo | Overworld | Não | Passa a gerar **Escortes Eggmobile** com propulsor a fogo e plataformas móveis mais rápidas (`89 px/s`) |
| **06** | Crepúsculo Esmeralda | 170 tiles (5440 px) | 3 / 5 | Entardecer dourado | Escape | **Sim (3 HP)** | Filtro dourado de pôr do sol, trechos de alta velocidade + **2º Chefe Eggmobile** |
| **07** | Cânion Supersônico | 175 tiles (5600 px) | 4 / 5 | Cânion avermelhado | Green Hill | Não | Conjuntos duplos de espinhos sob plataformas, inimigos velozes (`82–90 px/s`) e descidas em sequência |
| **08** | Corredor das Turbinas | 180 tiles (5760 px) | 4 / 5 | Crepúsculo azul | Overworld | **Sim (4 HP)** | Alta densidade de drones/escortes + **Chefe Eggmobile reforçado (4 HP)** que acelera a cada golpe |
| **09** | Avanço da Fortaleza | 190 tiles (6080 px) | 5 / 5 | Noite escura | Escape | **Sim (4 HP)** | Fase longa noturna com máxima velocidade de plataformas (`105 px/s`), inimigos (`90–113 px/s`) e **Chefe (4 HP)** |
| **10** | Velocity Peak — Final | 205 tiles (6560 px) | 5 / 5 | Pico violeta | Escape | **Sim (5 HP)** | Fase mais longa da campanha, desafio máximo e **Confronto Final (5 HP)** que libera a Tela de Conclusão & Créditos |

> **Escalonamento numérico automático no gerador (`dif` de 1 a 5):**
> - Velocidade de inimigos terrestres: $50 + 8 \cdot \text{dif}$ px/s (de `58` até `90 px/s`).
> - Velocidade de Badniks voadores: $62 + 7 \cdot \text{dif}$ px/s (de `69` até `97 px/s`).
> - Velocidade de plataformas móveis: $65 + 8 \cdot \text{dif}$ px/s (de `73` até `105 px/s`).
> - Velocidade do Chefe Eggmobile: $(105 + 12 \cdot \text{dif}) \cdot (1 + 0{,}28 \cdot \text{golpes sofridos})$ px/s — fica mais rápido conforme perde HP!

---

## ⚡ Como a Velocidade e os Efeitos do Personagem São Calculados

Todas as constantes físicas estão em [config.py](file:///c:/Users/User/Documents/dev/compgraf/projeto_cg_jogo2D/config.py) (convertidas do *Sonic Physics Guide* para passo fixo $\Delta t = 1/60\text{ s}$) e aplicadas em [game_v2/player_v2.py](file:///c:/Users/User/Documents/dev/compgraf/projeto_cg_jogo2D/game_v2/player_v2.py):

### 1. Movimento no Solo e Momentum
- **Aceleração progressiva:** ao segurar Esquerda/Direita com $|v_x| < 360\text{ px/s}$, aplica $v_x \leftarrow v_x + \text{direção} \cdot 168{,}75 \cdot \Delta t$.
- **Frenagem com derrapagem:** ao pressionar a direção oposta à velocidade atual, aplica desaceleração forte de $1800\text{ px/s}^2$ (mais de $10\times$ a aceleração normal) e emite partículas vetoriais de poeira sempre que $|v_x| > 95\text{ px/s}$.
- **Atrito natural:** sem direcional pressionado, reduz $|v_x|$ em $168{,}75 \cdot \Delta t$ até parar.
- **Velocidade base vs. máxima:** o teclado acelera até `VELOCIDADE_MAXIMA_BASE = 360 px/s`, mas **o teto não corta velocidade vinda de descidas ou rolamento**, permitindo alcançar até `VELOCIDADE_ABSOLUTA_MAX = 960 px/s`.

### 2. Pulo de Altura Variável e Física Aérea
- **Impulso inicial:** ao pular do chão, $v_y = -390\text{ px/s}$ e o herói entra no estado ofensivo de bola (`rolando = True`).
- **Gravidade:** a cada tick no ar, $v_y \leftarrow \min(960,\; v_y + 787{,}5 \cdot \Delta t)$.
- **Pulo variável:** se o jogador soltar a tecla de pulo enquanto ainda sobe rápido ($v_y < -240\text{ px/s}$), a velocidade vertical é imediatamente cortada para $v_y = -240\text{ px/s}$ — toque rápido gera salto baixo; segurar gera salto alto.
- **Controle aéreo:** aceleração horizontal dobrada no ar ($337{,}5\text{ px/s}^2$).

### 3. Rolamento Cinético (`Seta Baixo` / `S`)
- Ativado no chão quando $|v_x| \ge 61{,}875\text{ px/s}$:
  - **Atrito cai pela metade** (`84.375 px/s²`), conservando o embalo por muito mais distância.
  - **Caixa de colisão encolhe** de `38 px` para `26 px` de altura e o personagem entra em estado ofensivo contra inimigos.

### 4. Efeitos Visuais via Matrizes 3x3 ($M = T \cdot R \cdot S$)
- **Squash & Stretch (Matriz de Escala $S$):**
  - Ao pular: alonga verticalmente $(s_x = 0{,}78,\; s_y = 1{,}32)$; em molas: $(0{,}72,\; 1{,}42)$.
  - Ao aterrissar: achata horizontalmente proporcional à velocidade de queda ($s_x \in [1{,}08,\; 1{,}38],\; s_y = 1 / s_x$).
  - Recuperação elástica contínua: $s \leftarrow s + (1 - s) \cdot 14 \cdot \Delta t$.
- **Rotação e Espelhamento (Matriz $R$ e sinal de $s_x$):**
  - Olhar para esquerda aplica reflexão $s_x < 0$ diretamente na matriz $M$.
  - No chão, o corpo alinha suavemente ao ângulo da rampa $\theta$; no ar rolando, gira com velocidade angular $\omega \propto v_x / r$.
- **Animação adaptativa por velocidade:**
  - $|v_x| < 18$: `idle` | $18 \le |v_x| < 305$: `run` (taxa de quadros cresce com $|v_x|$) | $|v_x| \ge 305$: `super_run` (*peel-out*) | `roll_ground` / `roll_air` / `jump` / `land` / `hurt`.

---

## ⛰️ Por que o Personagem Ficava Lento ao Encostar nas Rampas?

Existiam **duas causas** (uma intencional da física de rampas e um bug de colisão lateral que já foi corrigido):

1. **Causa 1 — Física de Declive (Slope Physics do *Sonic Physics Guide*):**
   Em qualquer rampa de ângulo $\theta$, a gravidade projeta uma componente tangencial sobre a velocidade horizontal:
   $$\Delta v_x = \sin(\theta) \cdot \text{fator\_rampa} \cdot \Delta t$$
   - **Subindo uma rampa de 45° a pé:** $\sin(-45^\circ) \cdot 450 \approx -318{,}2\text{ px/s}^2$, que puxa o personagem para trás com força **maior** que a aceleração parada a pé ($+168{,}75\text{ px/s}^2$). Ou seja, **sem velocidade prévia (momentum)**, subir uma encosta íngreme desacelera naturalmente o personagem — exatamente como no Sonic clássico, onde você precisa pegar embalo antes da subida.
   - **Descendo rolando:** o fator de rampa sobe para **`1125 px/s²`** ($2{,}5\times$ mais forte que a pé!), gerando aceleração supersônica ladeira abaixo!
2. **Causa 2 — Bug de Colisão Horizontal na Transição Rampa → Platô (Corrigido!):**
   Antes da correção, quando o personagem subia uma rampa (tile tipo `2` ou `5`) e a borda direita de sua caixa AABB encostava no bloco sólido plano adjacente no topo (tile tipo `1`) antes dos pés atingirem a altura total, `_resolver_colisao_horizontal()` interpretava esse bloco vizinho como uma **parede vertical** e executava `self.vx = 0.0`, freando bruscamente o herói no meio da rampa! Além disso, blocos sólidos soterrados logo abaixo da rampa chegavam a interferir na média do ângulo do solo.
   - **Correção aplicada em `game_v2/player_v2.py`:** blocos sólidos adjacentes lateralmente a rampas (ou logo abaixo delas) deixam de bloquear `vx` como parede vertical, e cada sensor de pé seleciona exclusivamente a superfície mais alta válida — agora o personagem cruza toda a rampa de 45° mantendo **360 px/s constantes** quando vem embalado!

---

## 💥 Como São Identificadas as Colisões com Inimigos e Espinhos

Toda colisão é calculada do zero em [core/collision.py](file:///c:/Users/User/Documents/dev/compgraf/projeto_cg_jogo2D/core/collision.py) (sem `Rect.colliderect` ou `pygame.mask`):

### 1. Teste Matemático AABB $\times$ AABB (`colisao_aabb_aabb`)
Cada entidade gera sua caixa delimitadora mundial `AABB(x_min, y_min, x_max, y_max)`:
$$\Delta x = \min(x_{\max}^A, x_{\max}^B) - \max(x_{\min}^A, x_{\min}^B), \qquad \Delta y = \min(y_{\max}^A, y_{\max}^B) - \max(y_{\min}^A, y_{\min}^B)$$
Há colisão se e somente se $\Delta x > 0$ **e** $\Delta y > 0$.

### 2. Inimigos (Eggman, Badnik Voador, Escorte e Chefe Eggmobile)
Quando `colisao_aabb_aabb(heroi.aabb, inimigo.aabb).colidiu` é verdadeiro:
- **Condição de Ataque (herói vence o choque):**
  - O herói está em estado de bola (`heroi.rolando == True`, tanto pulando quanto rolando no chão), **OU**
  - Está caindo por cima do inimigo (`heroi.vy > 30` e pés acima do centro vertical do inimigo).
  - **Resultado:**
    - Inimigo comum é destruído (`vivo = False`), gera 14 partículas de explosão, soma **`+100 pontos`** e aplica quique ascendente (`vy = -310 px/s`).
    - No **Chefe Eggmobile**, subtrai `1 HP`, aplica `0.9 s` de invulnerabilidade + deformação *squash* no chefe, rebate o herói (`vy = -360 px/s`, `vx = ±220 px/s`) e, ao zerar o HP, dá **`+500 pontos`** e **destrava o Portal Arco-Íris**.
- **Condição de Dano (herói perde o choque):**
  - Contato lateral ou desprotegido enquanto não está invulnerável (`tempo_invulneravel <= 0`) chama `heroi.tomar_dano()`.

### 3. Espinhos (`EspinhoV2`)
- Testados igualmente por `colisao_aabb_aabb(heroi.aabb, espinho.aabb)`.
- **Diferença importante:** espinhos **não** podem ser destruídos nem pulando/rolando por cima — qualquer contato sem invulnerabilidade ativa dispara `heroi.tomar_dano()`, aplicando knockback (`vx = ±300 px/s`, `vy = -270 px/s`) e **`2.0 segundos` de invulnerabilidade** (sprite piscando).

---

## 🪙 Coleta de Moedas (Anéis) e Quantas Se Perde ao Tomar Dano

### 1. Como a Coleta é Identificada (`colisao_circulo_aabb`)
Cada anel é modelado como um **Círculo** de raio `12 px` (`Circulo(x, y, 12.0)`). A cada frame, [game_v2/level_v2.py](file:///c:/Users/User/Documents/dev/compgraf/projeto_cg_jogo2D/game_v2/level_v2.py) testa **Círculo $\times$ AABB** contra a caixa do herói:
1. Projeta o centro do anel no ponto mais próximo da caixa do herói (*clamping*):
   $$p_x = \text{clamp}(c_x,\; x_{\min},\; x_{\max}), \qquad p_y = \text{clamp}(c_y,\; y_{\min},\; y_{\max})$$
2. Calcula a distância ao quadrado $d^2 = (c_x - p_x)^2 + (c_y - p_y)^2$.
3. Se $d^2 \le r^2$ (e o anel não estiver no tempo de bloqueio de `0.35 s` pós-dispersão), o anel é coletado: **`+1 anel`**, **`+10 pontos`**, som `collectcoin.wav` e 8 faíscas douradas.

### 2. Quantas Moedas (Anéis) São Perdidas ao Tomar Dano?
A regra segue fielmente o sistema clássico de proteção por anéis (`HeroiV2.tomar_dano()` + `NivelV2._dispersar_aneis()`):
- **Se você tiver 1 ou mais anéis (`aneis > 0`):**
  - Você **não perde vida** (os anéis absorvem o golpe!).
  - Seu contador de anéis vai **para `0`** (você perde **todos** os anéis que carregava no bolso).
  - Para você ter chance de recuperar parte deles, o jogo espalha fisicamente no cenário **até 16 anéis** (`min(16, quantidade_perdida)`) em um leque parabólico simétrico (`velocidade = 270 px/s`), quicando no chão com coeficiente de restituição `0.72` e atrito `0.88`.
  - Os anéis espalhados ficam bloqueados para recoleta nos primeiros **`0.35 s`** (evitando pegá-los instantaneamente durante o recuo), duram **`4.0 segundos`** (`TEMPO_DISPERSAO_ANEIS`) e piscam nos últimos **`1.5 segundos`** antes de sumirem.
- **Se você tiver `0` anéis (`aneis == 0`):**
  - Você perde **1 vida** (começa com `3` vidas) e renasce no último **Checkpoint** ativado (ou no início da fase).
  - Ao chegar a **`0` vidas**, entra na tela de **Game Over**.

---

## 📂 Estrutura do Repositório

```text
projeto_cg_jogo2D/
├── assets/                     # Sprites, tileset, telas UI, músicas (BGM) e efeitos (SFX)
├── core/                       # Núcleo matemático compartilhado (V1 e V2)
│   ├── matrix.py               # Matrizes homogêneas 3x3 (T, R, S, modelo M, visão V)
│   ├── collision.py            # Colisões do zero (AABB, Círculo, Polígono, Heightmaps)
│   ├── loop.py                 # Game loop fixo 60 Hz com acumulador e interpolação
│   ├── input.py                # Teclado e mouse em tempo real
│   └── renderer.py             # Renderizador matricial de primitivas e eixos locais
├── data/
│   ├── level1.json             # Fase da Versão 1
│   ├── level_v2.json           # Fase base da Versão 2
│   └── levels_v2/              # 10 mapas gerados automaticamente (level_01.json .. level_10.json)
├── docs/                       # Pesquisa, catálogo de assets, GDD, requisitos e relatório
├── game/                       # Versão 1 (Primitivas originais — preservada intacta)
├── game_v2/                    # Versão 2 (Sprites, 10 mapas, Mapa-Múndi, Chefes, Créditos)
│   ├── assets_loader.py        # Carregamento de sprites/tileset/rampas + rasterizador matricial
│   ├── audio_v2.py             # Áudio com canal BGM dedicado (suporte nativo a IMA ADPCM)
│   ├── map_generator.py        # Gerador automático/procedural dos 10 mapas
│   ├── player_v2.py            # Protagonista animado + física de momentum e rampas corrigida
│   ├── items_v2.py             # Anéis 8 frames, Portal Arco-Íris com selo de chefe, molas/espinhos
│   ├── enemies_v2.py           # Eggman patrulha, Badnik voador, Escorte e Chefe Eggmobile
│   ├── level_v2.py             # Loader de mapas procedurais, parallax e interações
│   ├── ui_v2.py                # Menu, Mapa de Fases 1–10 com cadeados, HUD, Debug e Créditos
│   └── engine_v2.py            # Orquestrador da campanha, bloqueio de fases e Tela Cheia
├── tests/                      # Suíte automatizada com pytest (V1 + V2)
├── config.py                   # Constantes físicas calibradas para 60 Hz
├── main.py                     # Launcher da Versão 1
└── main_v2.py                  # Launcher da Versão 2
```

---

## 🕹️ Controles de Jogabilidade

| Tecla / Ação | Ação no Jogo |
| :--- | :--- |
| **Setas / A, D** | Correr com momentum \| Passear entre as fases desbloqueadas no Mapa-Múndi |
| **Seta Baixo / S** | Rolar em alta velocidade (reduz atrito e acelera $2{,}5\times$ em descidas) |
| **Espaço / Z / Cima / W** | Pulo de altura variável (segure para saltar mais alto) |
| **F11 ou Alt + Enter** | Alternar **Tela Cheia / Janela** (V2) |
| **M / N** | Trocar música (**Green Hill / Overworld / Escape**) \| `N`: Mudo (V2) |
| **F1** | Modo Debug (caixas AABB, círculos, sensores de solo e eixos locais das matrizes) |
| **Esc / P** | Pausar / Voltar |
| **R / TAB** | `R`: Reiniciar fase \| `TAB` (na Pausa/Game Over): Voltar ao Mapa de Fases |
| **G / C** *(no Mapa V2)* | `G`: Gerar 10 novos mapas procedurais \| `C`: Ver Tela de Conclusão & Mini-Créditos |

---

## 🚀 Como Executar

### 1. Instalação das Dependências (Python 3.11+)
```bash
pip install -r requirements.txt
```

### 2. Executar os Testes Automatizados
```bash
.venv\Scripts\pytest.exe
```

### 3. Executar o Jogo
- **Versão 2 (Campanha 10 Fases, Mapa-Múndi, Chefes, Tela Cheia, Sprites e Trilhas):**
  ```bash
  .venv\Scripts\python.exe main_v2.py
  ```
- **Versão 1 (Primitivas Vetoriais Originais — Entrega Acadêmica R1–R7):**
  ```bash
  .venv\Scripts\python.exe main.py
  ```
