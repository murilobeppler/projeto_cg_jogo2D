# Game Design Document (GDD)
## **AERO: KINETIC VECTOR**
*Jogo de Plataforma 2D de Alta Velocidade Baseado em Momentum*

---

## 1. Visão Geral e Identidade do Projeto
- **Título:** *AERO: Kinetic Vector*
- **Gênero:** Plataforma 2D / Física de Momentum / Alta Velocidade (Fast-Paced Platformer).
- **Público-Alvo:** Fãs de jogos clássicos de plataforma dos anos 90 e entusiastas de computação gráfica matemática.
- **Protagonista Original:** **Aero**, uma criatura cibernética bio-cinética capaz de armazenar e redirecionar energia mecânica. Aero pode contrair seu corpo em uma esfera rotacional defensiva (rolamento) para maximizar o ganho de velocidade em encostas e destruir obstáculos.
- **Identidade e Originalidade:** Projeto 100% autoral em conformidade com as diretrizes acadêmicas. Toda a arte, nomes, mecânicas e músicas são livres de direitos autorais ou desenvolvidos especificamente para a disciplina (sem sprites, nomes ou assets da Sega).

---

## 2. Pilares de Design e Mecânicas Centrais

### 2.1. Momentum e Inércia (Newtoniana / 16-bits)
- A velocidade máxima não é obtida instantaneamente: o jogador deve manter o direcional para acelerar de forma contínua.
- **Física de Encostas:** O relevo afeta diretamente a velocidade tangencial através da projeção da gravidade ($\Delta v = -slp \cdot \sin\theta$).
- **Curva de Maestria:** Pistas e terrenos foram desenhados para recompensar o bom uso da inércia, permitindo saltos em arcos longos e ultrapassagem de rampas em alta velocidade.

### 2.2. Ações do Personagem
1. **Corrida Direcional (Run):** Aceleração progressiva, frenagem com derrapagem ao inverter a direção.
2. **Pulo de Altura Variável (Variable Jump):** Duração da pressão na tecla determina a altura do salto (pulo curto com toque rápido; pulo longo segurando a tecla).
3. **Rolamento Cinético (Rolling):** Ao pressionar para baixo em movimento, Aero reduz sua caixa de colisão vertical, minimiza o atrito pela metade e ganha aceleração massiva em descidas íngremes.
4. **Alinhamento às Superfícies:** A matriz de modelo $M$ rotaciona continuamente o personagem acompanhando a inclinação do terreno.

### 2.3. Elementos Interativos e Perigos
- **Anéis Cinéticos (Energy Rings):** Coletáveis que orbitam e giram no cenário. Servem de proteção: ao tomar dano, os anéis se dispersam em trajetória parabólica refletora.
- **Molas Mecânicas (Springs):** Impulsionam o herói com velocidade instantânea, deformando-se visualmente via matrizes de escala não uniforme.
- **Espinhos (Spikes):** Obstáculos pontiagudos que causam dispersão de anéis e recuo (knockback).
- **Inimigos (Patrulheiros Terrestres e Aéreos):** Derrotáveis com um salto ou rolamento de impacto; causam dano em contato desprotegido.
- **Checkpoints e Meta:** Postes de checagem e portal final de fase que calcula o tempo de conclusão.

### 2.4. Câmera com Antecipação (Lead Ahead)
- A matriz de visão da câmera $V$ antecipa o enquadramento na direção do movimento em função da velocidade horizontal, permitindo que o jogador reaja a obstáculos em alta velocidade.
- Suavização via interpolação linear exponencial (lerp).

---

## 3. Arquitetura Gráfica e Transformações (R2, R3 e R7)

1. **Pipeline de Matrizes Homogêneas 3x3:**
   $$\vec{p}_{\text{tela}} = V_{\text{câmera}} \cdot M_{\text{modelo}} \cdot \vec{p}_{\text{local}}$$
2. **Transformações Obrigatórias em Uso:**
   - **Translação ($T$):** Movimento de entidades, rolagem de câmera e parallax em múltiplas camadas.
   - **Rotação ($R$):** Rolamento do protagonista, rotação contínua de anéis, orientação de espinhos e inclinação em rampas.
   - **Escala ($S$):** Squash & stretch no salto/impacto, pulsação de anéis e compressão elástica de molas.
3. **Primitivas Permanentes (R7):**
   Anéis, molas, espinhos, partículas, HUD e modo debug (F1) são desenhados permanentemente via primitivas gráficas transformadas pela matriz de projeção/visão.

---

## 4. Plano de Marcos Semanais e Divisão de Tarefas

O desenvolvimento está estruturado para uma equipe de **3 integrantes** ao longo de **4 semanas**:

```mermaid
flowchart TD
    M0["Marco 0: Pesquisa, Assets e GDD"] --> M1["Marco 1: Núcleo Matemático e Testes"]
    M1 --> M2["Marco 2: Protótipo com Primitivas"]
    M2 --> M3["Marco 3: Animações por Transformação"]
    M3 --> M4["Marco 4: Sprites, Áudio e Relatório"]
```

### Divisão de Responsabilidades:
- **Pessoa A (Álgebra Linear & Arquitetura):** Módulo de matrizes 3x3 homogêneas, pipeline de visão da câmera, game loop com passo fixo de 60 Hz e interpolação, sistema de input em tempo real.
- **Pessoa B (Física, Rampas & Colisões):** Módulo de colisão do zero (AABB, círculo, polígono), colisão com grade de tiles e heightmaps de rampas, física de momentum e rolamento.
- **Pessoa C (Renderização, Animação & Design):** Animações geométricas por matrizes (squash & stretch, molas, anéis, partículas), level design em JSON, HUD, integração de áudio e relatório final.

| Semana | Marco | Entregas Principais | Responsáveis | Critério de Aceitação |
| :--- | :--- | :--- | :--- | :--- |
| **Semana 1** | **Marco 0 & 1** | - Pesquisa técnica, Assets e GDD aprovados.<br>- `core/matrix.py`, `core/collision.py`, `core/loop.py`, `core/input.py`.<br>- Testes unitários com `pytest`. | Equipe completa (A: Matrizes/Loop, B: Colisão, C: Testes/Docs) | `pytest` passa com 100% de sucesso; nenhuma função nativa de colisão utilizada. |
| **Semana 2** | **Marco 2** | - Protótipo 100% funcional desenhado puramente com primitivas.<br>- Movimento de momentum, pulo variável, rolamento e rampas.<br>- Anéis, molas, espinhos e câmera com antecipação. | A: Câmera e Loop, B: Rampas e Física, C: Primitivas e Mapa JSON | O jogo é completamente jogável do início ao fim usando apenas vetores e polígonos. |
| **Semana 3** | **Marco 3** | - Animações por matrizes: anéis girando/pulsando, molas comprimindo com escala não-uniforme, squash & stretch do herói.<br>- Partículas geométricas e parallax multicamadas.<br>- 2 inimigos simples com IA de patrulha. | A: Parallax e Matrizes Compostas, B: Inimigos e Dano, C: Animações e Partículas | Todas as transformações $T, R, S$ comprovadas visualmente via código de matrizes. |
| **Semana 4** | **Marco 4** | - Integração de spritesheets livres (mantendo primitivas permanentes para R7).<br>- Modo Debug com tecla F1 (eixos locais e caixas de colisão).<br>- Áudio completo (SFX e BGM), telas de vitória/gameover.<br>- `README.md`, `CREDITS.md` e `docs/relatorio.md`. | Equipe completa (A: Debug e Empacotamento, B: Revisão de Requisitos, C: Áudio e Relatório) | O jogo roda com `python main.py` a 60 FPS estáveis, documentação completa e conformidade total com R1-R7. |

