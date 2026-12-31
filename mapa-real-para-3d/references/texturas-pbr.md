# Texturas PBR

`scripts/texturas_pbr.py` gera reboco, tijolo, telha, fibrocimento, metal, concreto, calçada, asfalto, quintal, grama, madeira, vidro e folha. Todas são criadas por fórmula, sem imagem de terceiros.

## Mapas

| Arquivo | Uso |
|---|---|
| `*_cor` | Cor, com uma oclusão leve gravada |
| `*_nrm` | Normal no padrão OpenGL (verde para cima), aceito por Blender e Roblox |
| `*_rug` | Rugosidade: branco é fosco, preto é espelhado |
| `vidro_noite`, `vidro_luz` | Interior aceso e máscara de brilho |

O normal e a oclusão saem da **mesma altura** usada para desenhar a cor. É isso que faz o rejunte parecer fundo, e não pintado.

## Como ficam boas

- **Ladrilhável**: gere o ruído por FFT (ele fecha nas bordas) e use um número inteiro de fiadas.
- **Várias escalas somadas**: manchas grandes, granulado médio e poro fino. Uma escala só parece plástico.
- **Sujeira com direção**: escorrido vertical em parede e telhado, acúmulo na base.
- **Contraste baixo.** O que marca demais no ladrilho vira repetição visível a distância. Prefira pôr a variação grande na cor dos vértices.
- **Cores medidas, não puras**: branco de parede perto de 228, asfalto perto de 74. Nada em 0 ou 255.

## Escala

UV em metros: divida a posição pelo tamanho real do ladrilho.

| Material | Metros por ladrilho |
|---|---|
| Tijolo | 2,0 |
| Telha, metal, calçada | 2,4 |
| Concreto, reboco | 3,0 a 3,2 |
| Asfalto | 7 |
| Quintal, grama | 8 a 9 |

Em telhado, alinhe o V com a queda da água, senão a telha fica de lado.

## Cor por casa

Faça o reboco neutro e claro e multiplique pela cor de cada casa nos vértices: uma textura atende o bairro todo. Tons que funcionam no Brasil: branco, creme, bege, amarelo queimado, salmão, azul e verde claros, cinza. Varie um pouco o brilho por casa. Não sorteie vermelho, verde e azul separadamente em faixas largas: sai colorido de brinquedo.

## Vidro e janelas acesas

Um atlas 4×4 com 16 interiores (cortina, persiana, móvel, vazio) evita que todas as janelas sejam iguais. Sorteie o quadro no UV.

Para acender à noite, divida as janelas em três grupos (A, B e C) espalhados pelos prédios. Cada grupo é uma malha com horário próprio, então o bairro acende aos poucos com poucas malhas.

## Reflexo

Reflexo planar (espelho perfeito) não existe em todo motor. Vidro e asfalto molhado com rugosidade baixa refletem o céu e passam a mesma ideia. Avise o usuário da troca se ele tiver pedido reflexo planar.
