# AERO: Kinetic Vector

> **Projeto 2 da disciplina de Computação Gráfica**  
> Jogo de plataforma 2D de alta velocidade baseado em momentum, com pipeline matemático de matrizes homogêneas 3x3, detecção própria de colisões, animações afins e renderização vetorial por primitivas.

---

## 🎮 Visão Geral

Inspirado na física newtoniana e na engenharia de movimento clássica dos jogos de plataforma 16-bits (*Sonic Physics Guide*), **AERO** é um jogo original onde a velocidade é uma consequência direta do controle do momentum, da inclinação do relevo e do uso estratégico do rolamento cinético.

O projeto foi concebido estritamente dentro das exigências da disciplina de Computação Gráfica, sem engines prontas e com todas as transformações geométricas e colisões calculadas do zero por meio de matrizes.

---

## 📋 Regras da Disciplina e Conformidade (R1 a R7)

- **R1. Sem Engine:** Implementado do zero em Python com `pygame-ce` (apenas janela, eventos brutos e rasterização) e `numpy` (vetores e matrizes).
- **R2. Transformações Geométricas:** Animações controladas via **Translação ($T$)**, **Rotação ($R$)** e **Escala ($S$)**.
- **R3. Matrizes Homogêneas 3x3:** Pipeline composto por matriz de modelo $M = T \cdot R \cdot S \cdot T(-piv\hat{o})$ e matriz de visão da câmera $V$, com renderização via $\vec{p}' = V \cdot M \cdot \vec{p}$.
- **R4. Detecção de Colisão Própria:** Algoritmos próprios de AABB $\times$ AABB (com vetor de menor penetração - MTV), Círculo $\times$ Círculo, Círculo $\times$ AABB, Point-in-Polygon (Ray-Casting) e colisão com terreno/rampas inclinadas via Heightmaps (sem uso de `colliderect` ou `pygame.mask`).
- **R5. Game Loop de Passo Fixo:** Loop determinístico a 60 Hz ($\Delta t = 1/60\text{ s}$) com acumulador de tempo real e interpolação linear ponderada ($\alpha$).
- **R6. Eventos em Tempo Real:** Mapeamento de teclado e mouse com detecção de borda (`just_pressed` / `just_released`).
- **R7. Primitivas Gráficas Permanentes:** Anéis, molas, espinhos, partículas, HUD e Modo Debug (F1) desenhados permanentemente via polígonos e linhas transformados.

---

## 📂 Estrutura do Repositório

```text
projeto_cg_jogo2D/
├── assets/
│   ├── audio/
│   │   ├── bgm/                # Trilhas musicais (CC0 / Royalty-Free)
│   │   └── sfx/                # Efeitos sonoros (Freesound CC0: moedas, pulo, game over)
│   ├── reference_sega/         # Material isolado para estudo de proporções (não usado na entrega)
│   ├── sprites/                # Spritesheets livres (CC0)
│   ├── tiles/                  # Tilesets de plataforma neutros
│   └── ui/                     # Telas conceituais de menu
├── core/                       # Núcleo matemático e motor geométrico
│   ├── matrix.py               # Matrizes homogêneas 3x3 (T, R, S, composição e projeção)
│   ├── collision.py            # Colisão matemática do zero (AABB, Círculo, Rampas)
│   ├── loop.py                 # Game loop de passo fixo a 60 Hz com acumulador
│   ├── input.py                # Gerenciador de eventos em tempo real
│   └── renderer.py             # Renderizador matricial de primitivas e sprites
├── data/
│   └── level1.json             # Descrição modular da fase (tiles, rampas, itens, inimigos)
├── docs/                       # Documentação técnica e acadêmica
│   ├── pesquisa.md             # Síntese das fórmulas do Sonic Physics Guide
│   ├── assets.md               # Catálogo de pacotes CC0/CC-BY (Kenney, Pixel Frog, Ansimuz)
│   ├── gdd.md                  # Game Design Document de 1 página e cronograma
│   ├── requisitos.md           # Matriz de rastreabilidade R1-R7 completa
│   └── relatorio.md            # Relatório técnico completo com trechos de código e fórmulas
├── game/                       # Entidades e lógica de jogo
│   ├── camera.py               # Câmera com antecipação (lead ahead) e amortecimento suave
│   ├── player.py               # Protagonista Aero (momentum, rolamento, squash & stretch)
│   ├── items.py                # Anéis pulsantes, molas elásticas, espinhos, checkpoints e portal
│   ├── enemies.py              # Inimigos terrestres e aéreos derrotáveis por momentum
│   ├── particles.py            # Sistema de partículas vetoriais (poeira, faíscas, explosões)
│   ├── level.py                # Parser de fase, colisão de terreno e parallax multicamadas
│   ├── ui.py                   # HUD vetorial, tacômetro, menus, telas e Modo Debug F1
│   ├── audio.py                # Gerenciador de áudio com fallback resiliente
│   └── engine.py               # Orquestrador central e máquina de estados
├── tests/                      # Bateria de 22 testes unitários e de integração
│   ├── test_matrix.py          # Testes de álgebra linear homogênea
│   ├── test_collision.py       # Testes de algoritmos de colisão
│   ├── test_loop.py            # Testes de avanço temporal determinístico
│   ├── test_input.py           # Testes de transição de teclas
│   └── test_gameplay.py        # Testes de integração de ciclo de vida
├── config.py                   # Central de constantes físicas calibradas a 60 Hz
├── CREDITS.md                  # Atribuições completas de autores e licenças
├── README.md                   # Este arquivo
├── pytest.ini                  # Configuração do executor de testes
├── requirements.txt            # Dependências oficiais (pygame-ce, numpy, pytest)
└── main.py                     # Ponto de entrada executável oficial
```

---

## 🕹️ Controles de Jogabilidade

| Tecla / Ação | Ação no Jogo | Detalhes Mecânicos |
| :--- | :--- | :--- |
| **Setas / A, D** | Correr Esquerda / Direita | Aceleração gradual com inércia e derrapagem rápida |
| **Seta Baixo / S** | Agachar / Rolar (Spin) | Reduz caixa de colisão, diminui atrito e ganha super aceleração em descidas |
| **Espaço / Z / Cima** | Pulo (Altura Variável) | Pulo curto com toque rápido; pulo longo ao manter a tecla pressionada |
| **F1** | Modo Debug | **Projeta caixas de colisão e eixos locais (X/Y) das matrizes** |
| **Esc / P** | Pausar Jogo | Menu de pausa com sobreposição escurecida |
| **R** | Reiniciar Nível | Renasce no ponto de partida ou no último checkpoint ativado |

---

## 🚀 Como Executar o Jogo

### 1. Pré-requisitos
- Python 3.11 ou superior

### 2. Instalação das Dependências
```bash
pip install -r requirements.txt
```

### 3. Execução dos Testes Unitários e de Integração
```bash
pytest
```
*Todos os 22 testes devem passar com 100% de sucesso.*

### 4. Inicialização do Jogo
```bash
python main.py
```
