# Pesquisa Técnica: Sonic Physics Guide (Sonic Retro)

Este documento sintetiza as regras e constantes matemáticas extraídas do **Sonic Physics Guide** (da comunidade Sonic Retro), adaptadas para o nosso motor em Python com passo fixo de 60 Hz e renderização com matrizes geométricas 2D.

---

## 1. Fundamentos e Sistema de Unidades

No hardware original (Sega Genesis / Mega Drive a 60 Hz NTSC), a física utiliza aritmética de ponto fixo 16.16 (ou 8.8) para evitar imprecisões de arredondamento. Em nossa implementação com passo fixo ($\Delta t = 1/60\text{ s} \approx 0.01667\text{ s}$), as variáveis de física são representadas em ponto flutuante padrão IEEE-754:

- **1 sub-pixel unit** no Genesis = $1/256\text{ px} \approx 0.00390625\text{ px}$.
- Fórmulas de conversão:
  $$\text{Velocidade (px/s)} = \text{Velocidade (px/frame)} \times 60$$
  $$\text{Aceleração (px/s}^2) = \text{Aceleração (px/frame}^2) \times 3600$$

---

## 2. Movimento no Solo (Ground Physics)

| Parâmetro | Notação Original | Hex 16.16 | Valor (px/frame) | Valor SI (px/s ou px/s²) | Descrição |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Aceleração** | `acc` | `$000C` | $0.046875\text{ px/frame}^2$ | $168.75\text{ px/s}^2$ | Aceleração gradual ao manter a direção pressionada |
| **Desaceleração** | `dec` | `$0080` | $0.500000\text{ px/frame}^2$ | $1800.00\text{ px/s}^2$ | Frenagem rápida ao pressionar o direcional oposto |
| **Atrito** | `frc` | `$000C` | $0.046875\text{ px/frame}^2$ | $168.75\text{ px/s}^2$ | Perda natural de velocidade quando nada é pressionado |
| **Velocidade Base Máxima** | `top` | `$0600` | $6.000000\text{ px/frame}$ | $360.00\text{ px/s}$ | Velocidade máxima atingível no plano em piso horizontal |

> **Nota de Momentum:** O valor `top` limita apenas a aceleração pelo teclado no piso reto. Se o personagem estiver descendo uma ladeira ou vier de um rolamento/mola, o momentum não é limitado por `top`, permitindo velocidades supersônicas de até $16.0\text{ px/frame}$ ($960\text{ px/s}$) ou mais.

---

## 3. Pulo e Física Aérea (Air Physics)

| Parâmetro | Notação Original | Hex 16.16 | Valor (px/frame) | Valor SI (px/s ou px/s²) | Descrição |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Força do Salto** | `jmp` | `-$0680` | $-6.500000\text{ px/frame}$ | $-390.00\text{ px/s}$ | Impulso inicial ascendente |
| **Gravidade** | `grv` | `$0038` | $0.218750\text{ px/frame}^2$ | $787.50\text{ px/s}^2$ | Aceleração vertical descendente contínua |
| **Corte de Pulo (Variável)** | `jmp_cut`| `-$0400` | $-4.000000\text{ px/frame}$ | $-240.00\text{ px/s}$ | Teto de velocidade vertical ao soltar o botão de pulo |
| **Aceleração Aérea** | `air_acc` | `$0018` | $0.093750\text{ px/frame}^2$ | $337.50\text{ px/s}^2$ | Controle horizontal no ar (o dobro da aceleração do solo) |
| **Velocidade Terminal** | `term_vel`| `$1000` | $16.000000\text{ px/frame}$| $960.00\text{ px/s}$ | Velocidade máxima de queda livre |

### Lógica do Pulo de Altura Variável
O pulo de altura variável confere ao jogo a responsividade tátil característica da era 16-bits:
```python
# Ao soltar o botão de pulo enquanto ainda está subindo rápido:
if not input_jump_held and velocity.y < -4.0:
    velocity.y = -4.0  # corta a subida imediatamente
```
Isso produz saltos curtos (tap) de apenas ~20 pixels de altura ou saltos completos (hold) de até ~96 pixels de altura.

---

## 4. Rolamento (Rolling Mechanics)

| Parâmetro | Notação Original | Hex 16.16 | Valor (px/frame) | Valor SI (px/s ou px/s²) | Descrição |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Gatilho de Ativação** | `roll_min` | `$0108` | $1.031250\text{ px/frame}$ | $61.875\text{ px/s}$ | Velocidade mínima no solo para iniciar rolamento |
| **Atrito ao Rolar** | `roll_frc` | `$0006` | $0.0234375\text{ px/frame}^2$| $84.375\text{ px/s}^2$ | Metade do atrito normal: conserva o momentum |
| **Frenagem ao Rolar** | `roll_dec` | `$0020` | $0.125000\text{ px/frame}^2$ | $450.00\text{ px/s}^2$ | Desaceleração manual ao pressionar o sentido contrário |

### Efeito no Bounding Box
- **Em pé / Correndo:** Caixa de colisão retangular padrão ($20\text{ px} \times 38\text{ px}$).
- **Rolando:** A caixa encolhe verticalmente para ($20\text{ px} \times 28\text{ px}$), e o offset do pivô é ajustado, permitindo que o personagem atravesse túneis estreitos e atinja inimigos sem sofrer dano (estado ofensivo).

---

## 5. Física de Rampas e Declives (Slope Physics)

No Sonic clássico, as rampas afetam a aceleração tangencial através da projeção da gravidade sobre o ângulo da superfície $\theta$:

$$\Delta v_{\text{ground}} = -slp \times \sin(\theta)$$

| Situação | Fator `slp` (px/frame²) | Valor SI (px/s²) | Efeito |
| :--- | :--- | :--- | :--- |
| **Correndo (Subindo ou Descendo)** | $0.125000$ | $450.00$ | Reduz velocidade ao subir; ganha velocidade moderada ao descer |
| **Rolando Ladeira Abaixo** | $0.312500$ | $1125.00$ | **Boost massivo de velocidade** ($2.5\times$ mais forte que a pé) |
| **Rolando Ladeira Acima** | $0.078125$ | $281.25$ | Perde momentum rapidamente, podendo parar e voltar de ré |

### Aderência ao Solo e Sensores (Ground Raycasting)
1. **Dois Sensores Verticais:** O personagem projeta dois sensores verticais (Sensor Esquerdo $S_L$ e Sensor Direito $S_R$), espaçados pela largura da base ($w \approx 18\text{ px}$).
2. **Cálculo da Altura do Terreno:** A partir dos tiles inclinados (representados por heightmaps de $0$ a $16$ por coluna de tile), cada sensor encontra a coordenada $y$ exata do solo ($y_L$ e $y_R$).
3. **Cálculo do Ângulo da Superfície:**
   $$\theta = \arctan2(y_R - y_L, x_R - x_L)$$
4. **Descolamento (Slip/Fall):** Se o personagem tentar subir uma rampa íngreme ($|\theta| > 45^\circ$) com velocidade tangencial menor que $2.5\text{ px/frame}$, ele não consegue vencer a gravidade e descola ou escorrega de volta.

---

## 6. Integração com as Matrizes de Transformação (R2 e R3)

O ângulo $\theta$ obtido na colisão com as rampas e o estado de rolamento alimentam diretamente a matriz de modelo $M$:

$$M = T(p_x, p_y) \cdot R(\theta) \cdot S(s_x, s_y)$$

- Em movimento numa rampa: $\theta$ rotaciona o personagem para que suas patas/rodas fiquem tangentes ao chão.
- Ao rolar: além do ângulo da rampa, soma-se um ângulo de rotação contínuo proporcional à velocidade angular:
  $$\Delta \theta_{\text{roll}} = \frac{v_{\text{ground}}}{R_{\text{colisão}}}$$
- No pulo e aterrissagem: a matriz de escala $S(s_x, s_y)$ aplica o efeito clássico de animação de **Squash & Stretch**:
  - Salto/lançamento: $s_x = 0.8$, $s_y = 1.2$ (alongamento na direção do impulso).
  - Aterrissagem: $s_x = 1.25$, $s_y = 0.75$ (achatamento ao absorver o impacto).

