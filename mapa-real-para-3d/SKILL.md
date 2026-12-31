---
name: mapa-real-para-3d
description: Recria lugares reais em 3D (bairros, quarteirões, entorno de estádios, cidades) a partir de mapas e imagens de satélite, com malhas, texturas PBR, relevo e iluminação que segue o jogo. Use sempre que o usuário pedir um mapa, cidade ou cenário baseado em um local real, enviar link do Google Maps, foto aérea ou coordenadas, falar em satélite, OpenStreetMap, prédios reais, ou reclamar que uma cidade "não está realista" ou "sem textura", mesmo que não cite a palavra "mapa". Cobre Blender, GLB e importação no Roblox Studio. Also use for "recreate a real place in 3D", "satellite to 3D map", "real city in Roblox/Blender", "OSM to mesh".
---

# Mapa real para 3D

Transforma um lugar real em cenário 3D. O princípio que decide o resultado:

> **A geometria vem de dados vetoriais. O satélite serve para conferir.**

Uma foto aérea não traz altura, fachada nem contorno exato, e modelar "de olho" gera uma cidade inspirada, não a real. Mapas abertos (OpenStreetMap, cadastro da prefeitura) já têm o contorno de cada prédio e o eixo de cada rua. Use a foto para achar o que falta neles (praças, mata, estacionamentos), escolher cores e comparar o resultado.

## Antes de começar

Descubra no pedido, e só pergunte o que não der para deduzir:

- **Local**: coordenadas, link ou nome. Num link do Google Maps, `@-19.93,-44.01` é latitude, longitude.
- **De onde o jogador vê**: de dentro da rua, de cima ou por frestas. Isso define onde gastar detalhe.
- **Destino**: Blender, Roblox ou outro motor; se o cenário tem colisão ou é só visual.
- **O que muda durante o jogo**: hora, céu, clima, modo gráfico baixo.

## Fluxo

1. **Buscar os dados.** `scripts/buscar_osm.py` baixa prédios, ruas, áreas verdes, postes e relevo e converte para metros. Se a cidade tiver cadastro aberto, ele costuma ser bem melhor que o OSM: veja `references/fontes-de-dados.md`.
2. **Conferir em planta.** Compare a vista de cima com o satélite antes de modelar. Erro de escala, eixo espelhado ou norte girado custa um minuto aqui e horas depois.
3. **Gerar as texturas.** `scripts/texturas_pbr.py` cria cor, normal e rugosidade ladrilháveis, sem depender de imagem de terceiros. Detalhes em `references/texturas-pbr.md`.
4. **Gerar a geometria.** `scripts/montar_cidade.py` (Blender) monta chão, calçadas, prédios com janelas recuadas e telhados, já dividido em blocos. As regras e como ir além estão em `references/geometria.md`.
5. **Ver antes de exportar.** Renderize de cima, da altura da rua e **do ponto de vista real do jogador**. Compare com as fotos.
6. **Importar.** Para Roblox, leia `references/roblox.md` antes do primeiro envio: há armadilhas de escala, giro, cor e textura que só aparecem no Studio.
7. **Ligar ao jogo.** Janelas e postes acendem à noite, chuva molha o chão, neve cobre os telhados. Modelo em `assets/EntornoDinamico.client.luau`.
8. **Testar e contar o que é real.** Meça o desempenho com e sem o cenário, e separe para o usuário o que veio do mapa do que foi aproximado.

```bash
python scripts/buscar_osm.py --lat -19.9320 --lon -43.9380 --raio 250 --relevo --saida mapa.json
python scripts/texturas_pbr.py --saida texturas
blender -b --factory-startup -P scripts/montar_cidade.py -- --mapa mapa.json --saida saida --texturas texturas --previa
```

`texturas_pbr.py` precisa de numpy. Sem ele, use o Python que vem com o Blender.

Os scripts dão uma base correta, não o resultado final. Olhe a prévia e ajuste para o lugar: tipo de telhado, cores, muros, fiação e vegetação mudam muito de cidade para cidade, e é isso que faz a pessoa reconhecer o local.

## O que faz parecer real

Em ordem de impacto:

1. **Traçado e relevo certos.** Quem conhece o lugar reconhece a rua antes do prédio.
2. **Janelas com profundidade.** Recuo de 10 a 15 cm, moldura e peitoril. Janela desenhada na parede lisa denuncia a maquete.
3. **Telhados com beiral e espessura.** De cima, o telhado é quase tudo que se vê.
4. **Coisas pequenas repetidas**: meio-fio, postes, fios, caixas d'água, calhas, carros estacionados.
5. **Variação controlada.** Cada casa com sua cor e desgaste, sorteados por uma semente fixa (o ID do prédio), para o resultado não mudar a cada geração.
6. **Sujeira na base das paredes e manchas suaves no chão**, gravadas na cor dos vértices. Escondem a repetição da textura quase de graça.

## Erros que custam caro

| Sintoma | Causa | Correção |
|---|---|---|
| Cidade "genérica" | Prédios inventados | Volte aos contornos reais; não preencha lacuna sem avisar |
| Texturas esticadas ou de tamanhos diferentes | UV de 0 a 1 por face | UV em metros: posição dividida pelo tamanho real do ladrilho |
| Casas com a parede fora do chão no morro | Base numa altura só | Desça a parede até o ponto mais baixo do terreno em cada lado |
| Faixas da rua flutuando ou sumindo | Altura calculada pela fórmula, não pela malha | Projete na malha do chão com raio e suba 1 cm |
| Rua com bordas serrilhadas | Bordas não entram na triangulação | Triangulação com as bordas como restrição |
| Janelas dentro da casa vizinha | Paredes coladas | Teste se o lado está encostado em outro prédio |
| Chuvisco entre superfícies | Duas faces no mesmo plano | Afaste alguns milímetros ou recorte |
| Tudo pesado igual | Detalhe igual em toda parte | Detalhe só no que o jogador vê; longe, caixa com textura |

## Direitos e honestidade

- **Google Maps e Street View são só referência visual.** Os termos proíbem extrair, baixar em massa ou transformar as imagens em textura. Não copie blocos do mapa nem fachadas de lá.
- **OpenStreetMap exige crédito**: "© OpenStreetMap contributors" (ODbL). Dados de prefeitura têm licença própria: leia e registre. Ponha o crédito no arquivo e lembre o usuário de publicá-lo.
- **Marcas e nomes** em fachadas têm dono. Prefira versões genéricas, salvo se o usuário tiver autorização.
- **Diga o que é aproximado.** Contorno, rua e relevo costumam ser reais. Cor de fachada, árvore, carro e altura sem medição não são. `mapa.json` marca a origem de cada altura em `fonte_altura`.
- **Envio para conta ou grupo publica arquivos.** Peça autorização, dizendo o destino e a quantidade.
