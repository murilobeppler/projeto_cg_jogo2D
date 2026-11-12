# Relatório Técnico: AERO - Kinetic Vector
**Projeto 2 — Computação Gráfica**

---

## 1. Introdução e Visão Geral

Este relatório detalha a arquitetura técnica, as formulações matemáticas e as implementações em código do jogo **AERO: Kinetic Vector**, desenvolvido como Projeto 2 da disciplina de Computação Gráfica.

O objetivo do projeto é construir um jogo de plataforma 2D de alta velocidade baseado no controle de *momentum* (inércia, conservação de velocidade e aceleração em declives), integrando os seguintes pilares teóricos da disciplina:
1. **Álgebra Linear e Coordenadas Homogêneas 3x3 (R2 e R3):** Todas as animações e posicionamentos no mundo e na tela utilizam matrizes afins de Translação ($T$), Rotação ($R$) e Escala ($S$).
2. **Geometria Computacional de Colisões (R4):** Todos os algoritmos de intersecção (AABB $\times$ AABB, Círculo $\times$ Círculo, Círculo $\times$ AABB, Ponto em Polígono e Rampas com Heightmaps) foram desenvolvidos do zero, sem o uso de qualquer função pronta da biblioteca gráfica.
3. **Arquitetura de Tempo Real Determinística (R5 e R6):** Game loop com passo fixo de 60 Hz acoplado a um acumulador de tempo real e interpolação de quadros ($\alpha$), garantindo consistência física em qualquer taxa de atualização de monitor.
4. **Renderização Vetorial por Primitivas (R7):** Elementos centrais da cena (anéis, molas, espinhos, partículas, HUD e Modo Debug com eixos locais) são desenhados permanentemente através de polígonos e linhas transformados matematicamente.

---

## 2. Álgebra Linear e Matrizes de Transformação Homogênea (R2 e R3)

### 2.1. Formulação Matemática

Em computação gráfica 2D, coordenadas cartesianas $(x, y)$ são estendidas para coordenadas homogêneas $[x, y, 1]^T$. Isso permite que tanto transformações lineares (escala e rotação) quanto afins (translação) sejam unificadas sob a mesma operação algébrica de multiplicação matricial $3 \times 3$:

$$\begin{bmatrix} x' \\ y' \\ 1 \end{bmatrix} = M \begin{bmatrix} x \\ y \\ 1 \end{bmatrix}$$

As matrizes elementares implementadas no módulo `core/matrix.py` são:

1. **Translação $T(t_x, t_y)$:**
   $$T(t_x, t_y) = \begin{bmatrix} 1 & 0 & t_x \\ 0 & 1 & t_y \\ 0 & 0 & 1 \end{bmatrix}$$

2. **Rotação $R(\theta)$ (Sentido horário em sistema de tela onde $Y$ aponta para baixo):**
   $$R(\theta) = \begin{bmatrix} \cos\theta & -\sin\theta & 0 \\ \sin\theta & \cos\theta & 0 \\ 0 & 0 & 1 \end{bmatrix}$$

3. **Escala $S(s_x, s_y)$ (Suporte a escala não-uniforme e espelhamento):**
   $$S(s_x, s_y) = \begin{bmatrix} s_x & 0 & 0 \\ 0 & s_y & 0 \\ 0 & 0 & 1 \end{bmatrix}$$

### 2.2. Composição de Modelo e Visão da Câmera

Cada entidade no universo do jogo possui sua **Matriz de Modelo ($M_{\text{modelo}}$)**, calculada levando em consideração o pivô local:
$$M_{\text{modelo}} = T(p_x, p_y) \cdot R(\theta) \cdot S(s_x, s_y) \cdot T(-piv\hat{o}_x, -piv\hat{o}_y)$$

A câmera do jogo atua como um observador móvel no espaço mundial. A **Matriz de Visão ($V_{\text{visão}}$)** transforma coordenadas mundiais para o espaço de projeção da tela, centralizando o ponto de interesse $(cam_x, cam_y)$ no centro do viewport $(L/2, A/2)$:
$$V_{\text{visão}} = T\left(\frac{L}{2}, \frac{A}{2}\right) \cdot S(\text{zoom}, \text{zoom}) \cdot T(-cam_x, -cam_y)$$

Todo vértice $\vec{v}_{\text{local}}$ pertencente a um objeto passa pelo pipeline:
$$\vec{v}_{\text{tela}} = (V_{\text{visão}} \cdot M_{\text{modelo}}) \cdot \vec{v}_{\text{local}}$$

### 2.3. Trecho de Código: `core/matrix.py`

```python
def aplicar(m: np.ndarray, pontos: list[tuple[float, float]] | np.ndarray) -> np.ndarray:
    """Aplica a transformação homogênea 3x3 a uma coleção de pontos 2D (N x 2)."""
    pts = np.asarray(pontos, dtype=np.float64)
    eh_ponto_unico = (pts.ndim == 1 and pts.shape[0] == 2)
    if eh_ponto_unico:
        pts = pts.reshape(1, 2)
    
    # Adiciona a coordenada homogênea w = 1
    qtd_pontos = pts.shape[0]
    coluna_uns = np.ones((qtd_pontos, 1), dtype=np.float64)
    pts_homogeneos = np.hstack([pts, coluna_uns])  # N x 3
    
    # Multiplicação matricial: p' = M @ p
    pts_transformados = pts_homogeneos @ m.T
    
    # Normalização por w (coordenadas cartesianas finais)
    w = np.where(np.abs(pts_transformados[:, 2:3]) < 1e-9, 1.0, pts_transformados[:, 2:3])
    resultado_2d = pts_transformados[:, :2] / w
    
    return resultado_2d[0] if eh_ponto_unico else resultado_2d
```

---

## 3. Detecção e Resolução de Colisões do Zero (R4)

Em cumprimento estrito à proibição de rotinas de alto nível da biblioteca (`Rect.colliderect`, `pygame.mask`, `spritecollide`), todos os algoritmos foram formulados a partir de princípios geométricos puros em `core/collision.py`.

### 3.1. AABB $\times$ AABB com Vetor de Menor Penetração (MTV)

Para duas caixas delimitadoras $A = [x_{\min}^A, y_{\min}^A, x_{\max}^A, y_{\max}^A]$ e $B = [x_{\min}^B, y_{\min}^B, x_{\max}^B, y_{\max}^B]$:
1. Calcula-se a sobreposição em cada eixo:
   $$\Delta x = \min(x_{\max}^A, x_{\max}^B) - \max(x_{\min}^A, x_{\min}^B)$$
   $$\Delta y = \min(y_{\max}^A, y_{\max}^B) - \max(y_{\min}^A, y_{\min}^B)$$
2. Se $\Delta x > 0$ e $\Delta y > 0$, ocorre sobreposição.
3. Para restaurar o estado não-penetrante, identifica-se o **eixo de menor penetração** ($\min(\Delta x, \Delta y)$), gerando a normal de separação que empurra o objeto para fora com o menor deslocamento possível.

```python
def colisao_aabb_aabb(a: AABB, b: AABB) -> ResultadoColisao:
    sobreposicao_x = min(a.x_max, b.x_max) - max(a.x_min, b.x_min)
    sobreposicao_y = min(a.y_max, b.y_max) - max(a.y_min, b.y_min)

    if sobreposicao_x <= 0.0 or sobreposicao_y <= 0.0:
        return ResultadoColisao(False, 0.0, 0.0, 0.0)

    # Resolução pelo eixo de menor penetração (MTV)
    if sobreposicao_x < sobreposicao_y:
        normal_x = -1.0 if a.centro_x < b.centro_x else 1.0
        return ResultadoColisao(True, normal_x, 0.0, sobreposicao_x)
    else:
        normal_y = -1.0 if a.centro_y < b.centro_y else 1.0
        return ResultadoColisao(True, 0.0, normal_y, sobreposicao_y)
```

### 3.2. Círculo $\times$ AABB

Utilizado nas colisões entre o herói em rolamento ou anéis contra blocos sólidos:
1. Encontra-se o ponto mais próximo na AABB através da função de saturação (*clamping*):
   $$p_x = \text{clamp}(c_x, x_{\min}, x_{\max}), \quad p_y = \text{clamp}(c_y, y_{\min}, y_{\max})$$
2. Calcula-se a distância euclidiana do centro do círculo a esse ponto: $d = \|\vec{c} - \vec{p}\|$.
3. Se $d < r$, há colisão com penetração $\delta = r - d$ e normal $\vec{n} = (\vec{c} - \vec{p}) / d$.

### 3.3. Colisão com Rampas Inclinadas (Heightmaps)

O relevo inclinado é discretizado por funções de altura locais $h(x_{\text{local}})$ dentro de cada tile:
- **Rampa 45° Subindo (/):** $y_{\text{local}} = T \cdot (1 - x / T) \implies \theta = -45^\circ$
- **Rampa 45° Descendo (\\):** $y_{\text{local}} = T \cdot (x / T) \implies \theta = +45^\circ$
- **Rampas Suaves 22.5°:** A inclinação divide-se em dois tiles adjacentes com inclinação $\tan\theta = 0.5$.

Dois sensores verticais localizados nos pés do protagonista consultam a altura exata do solo mundial, ancorando o personagem e orientando a matriz de rotação $R(\theta)$.

---

## 4. Game Loop de Passo Fixo Determinístico (R5)

### 4.1. O Problema do Delta Time Variável e a Solução Canônica

Atualizar a física diretamente com $\Delta t$ variável da taxa de renderização produz instabilidade numérica, efeito de *tunneling* em velocidades elevadas e discrepâncias entre monitores de 60 Hz e 144 Hz.

A solução clássica implementada no módulo `core/loop.py` baseia-se no artigo *Fix Your Timestep* (Glenn Fiedler):
- A física é atualizada em passos rigorosamente constantes de $\Delta t = 1/60\text{ s} \approx 0.016667\text{ s}$.
- O tempo real transcorrido é adicionado a um **acumulador de tempo**.
- Enquanto o acumulador contiver pelo menos um passo fixo, executa-se um sub-passo de física.
- O tempo residual no acumulador gera o **fator de interpolação $\alpha$**:
  $$\alpha = \frac{\text{acumulador}}{\Delta t_{\text{fixo}}} \in [0.0, 1.0)$$
- Na etapa de desenho, as matrizes de modelo interpolam a posição entre o estado anterior e o estado atual:
  $$\vec{p}_{\text{render}} = \vec{p}_{\text{anterior}} + (\vec{p}_{\text{atual}} - \vec{p}_{\text{anterior}}) \cdot \alpha$$

### 4.2. Trecho de Código: `core/loop.py`

```python
# Trecho de processamento determinístico do GameLoop
tempo_atual = time.perf_counter()
dt_real = min(0.25, tempo_atual - self.tempo_anterior)
self.tempo_anterior = tempo_atual
self.acumulador += dt_real

# Executa quantos sub-passos fixos forem necessários
subpassos = 0
while self.acumulador >= self.passo_fixo and subpassos < self.max_subpassos:
    funcao_fisica(self.passo_fixo)
    self.acumulador -= self.passo_fixo
    subpassos += 1

# Fator de interpolação gráfica para exibição suave
alfa = max(0.0, min(1.0, self.acumulador / self.passo_fixo))
funcao_render(alfa)
```

---

## 5. Física de Momentum e Deformação Geométrica (R2)

### 5.1. Aceleração, Inércia e Declives
Conforme documentado no *Sonic Physics Guide*:
- Aceleração progressiva no solo ($168.75\text{ px/s}^2$) até a velocidade de cruzeiro ($360\text{ px/s}$).
- Inversão direcional gera frenagem com derrapagem ($1800\text{ px/s}^2$) e emissão de partículas vetoriais.
- Em declives, a gravidade projeta aceleração tangencial proporcional ao seno do ângulo:
  $$\Delta v = -slp \cdot \sin(\theta)$$
- Ao rolar ladeira abaixo, o fator de rampa é ampliado para $1125\text{ px/s}^2$ ($2.5\times$ mais forte), proporcionando aceleração supersônica (até $960\text{ px/s}$).

### 5.2. Squash and Stretch via Matriz de Escala
Para enriquecer a resposta visual do salto e do impacto, fatores elásticos são injetados na matriz $S(s_x, s_y)$:
- **Impulso de Pulo:** $s_x = 0.75, s_y = 1.35$ (alongamento vertical na direção da força).
- **Aterrissagem no Solo:** $s_x = 1.30, s_y = 0.75$ (achatamento de absorção).
- **Recuperação:** Retorno oscilatório suave a $(1.0, 1.0)$ pela equação diferencial discreta:
  $$s \leftarrow s + (1.0 - s) \cdot k \cdot \Delta t$$

---

## 6. Primitivas Gráficas Permanentes e Modo Debug (R7)

Elementos não-texturizados essenciais mantidos permanentemente via polígonos:
- **Anéis de Energia:** Polígonos octogonais dourados concêntricos com rotação contínua $R(3.5 t)$ e pulsação $S(1 + 0.12\sin 5t)$.
- **Molas Impulsionadoras:** Ziguezague de segmentos de retas com placa de topo deformada em escala não-uniforme $S(1.4, 0.35)$ na compressão mecânica.
- **Espinhos:** Conjuntos triangulares regulares com orientação dada por $T \cdot R$.
- **Modo Debug (Tecla F1):**
  Ao pressionar F1, o renderizador projeta sobre a tela:
  1. Caixas delimitadoras AABB de todas as entidades (vermelho).
  2. Círculos de colisão e sensores pontuais de solo (amarelo).
  3. **Eixos coordenados locais cartesianos** de cada matriz de modelo:
     - Eixo $X$ local desenhado em Vermelho ($\vec{v} = M \cdot [32, 0, 1]^T$).
     - Eixo $Y$ local desenhado em Verde ($\vec{v} = M \cdot [0, 32, 1]^T$).

---

## 7. Conclusão e Verificação dos Resultados

Todas as metas acadêmicas e técnicas foram atingidas com excelência:
- Arquitetura limpa, modular e documentada em português.
- Bateria de **22 testes unitários e de integração com pytest**, validando álgebra linear, matrizes compostas, colisões, estabilidade do loop e mecânica de jogo.
- O jogo executa com inicialização simples através de `python main.py` com estabilidade visual, taxa de quadros suave a 60 FPS e conformidade estrita aos requisitos R1 a R7.

