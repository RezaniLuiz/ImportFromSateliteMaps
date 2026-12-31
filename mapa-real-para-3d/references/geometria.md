# Geometria

`scripts/montar_cidade.py` implementa a base abaixo. Edite uma cópia dele para o lugar que estiver fazendo.

## Chão

1. Junte as bordas de tudo: ruas, calçadas, quadras, praças, mata. Rua é uma faixa **fechada** (duas laterais e as pontas); linhas soltas deixam dentes na triangulação.
2. Some pontos de grade a cada 10 a 15 m, para o chão acompanhar o relevo.
3. Triangule com restrições (`mathutils.geometry.delaunay_2d_cdt`).
4. Classifique cada triângulo pelo centro: rua, calçada, quintal, grama.
5. Calçada e quintal ficam 15 cm acima da rua. Onde dois triângulos vizinhos têm alturas diferentes, feche o degrau com uma face vertical: isso é o meio-fio, em qualquer formato de esquina.
6. Suavize as normais entre os blocos, somando por posição, para a emenda não aparecer.

Se um objeto já existente encosta no terreno, estenda o chão um pouco **por baixo** dele. Parar na borda deixa um vão por onde se vê o céu. Meça a altura do piso em vários ângulos com raios, em vez de confiar em um ponto.

## Prédios

- **Limpe o contorno**: tire pontos repetidos e quase alinhados, e force o sentido anti-horário.
- **Tipo pela forma**: área, altura e o quanto o contorno preenche o retângulo mínimo separam bem casa, prédio, galpão e anexo.
- **Andares**: altura dividida por 3 m, arredondada.
- **Paredes com furos de verdade**: corte a parede em faixas verticais nas laterais das aberturas e preencha só o que sobra. Depois faça o recuo, a moldura, o peitoril e o vidro.
- **Lado encostado em vizinho** não leva janela. Porta e garagem vão no lado voltado para a rua.
- **Telhado inclinado**: ache o retângulo mínimo; a cumeeira segue o lado maior. Recorte o contorno com beiral em duas águas e feche as empenas. Inclinação típica: cerâmica 30%, fibrocimento e metal de 10 a 15%.
- **Laje**: platibanda de 0,4 a 1 m com espessura e pingadeira.
- **Sementes fixas**: `random.Random(id_do_predio)`.

## Detalhe onde importa

Teste do ponto de vista do jogador, com raios contra o que já existe na cena, o que de fato aparece. Use três níveis:

| Nível | Quando | O que tem |
|---|---|---|
| Completo | Visível e perto | Janela recuada, moldura, calha, sacada |
| Médio | Visível de longe | Janela plana poucos centímetros à frente da parede |
| Mínimo | Quase nunca visível | Volume, telhado e textura |

Se o jogador também puder voar ou ver de cima, mantenha telhados e ruas completos em todos.

## Dividir em blocos

- Uma malha por **material e célula** (uns 200 m). Material por malha mantém poucas chamadas de desenho; a célula deixa o motor descartar o que está fora da tela.
- Respeite o limite do motor. No Roblox: até 20.000 triângulos e 2.048 studs por malha. Use folga (18.000).
- Agrupe peças pequenas (antena, fio, grade) num só material com uma paleta de cores em atlas. Deixe as muito finas em um grupo separado, que o modo gráfico baixo possa esconder.
- Nomes previsíveis: `material_celula_parte`. Grave um `indice.json` com material, triângulos e limites de cada malha; ele serve para posicionar e conferir depois.

## Rede de rua

Postes reais ficam na beira da calçada; ligue os fios entre vizinhos com uma curva (barriga de 2 a 3% do vão). Projete postes, carros, faixas e árvores na malha final do chão, com raio. Carros estacionados: paralelos à rua, junto ao meio-fio, longe das esquinas.

## Conferências rápidas

- Base de prédio acima do chão: tem de dar 0.
- Triângulos degenerados: remova os de área quase nula.
- Contagem por material: um material com metade dos triângulos indica exagero.
- Vista de cima contra o satélite; vista da rua contra as fotos.

## O que o script base não faz

- Pátios internos: usa só o contorno de fora do prédio.
- Pontes e viadutos: ficam no nível do chão.
- Portas, garagens, muros, fios, carros, calhas, sacadas e faixas pintadas: acrescente conforme o lugar.
- Monumentos e prédios famosos: saem como blocos com janelas. Modele à parte os que identificam o local.
- Áreas sem uso mapeado viram `quintal`. Confira com a foto aérea.
