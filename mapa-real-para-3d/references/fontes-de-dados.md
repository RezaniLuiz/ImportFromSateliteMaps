# Fontes de dados

## Qual usar

| Preciso de | Melhor fonte | Alternativa |
|---|---|---|
| Contorno dos prédios | Cadastro da prefeitura | OpenStreetMap |
| Altura dos prédios | Cadastro (altura ou cota do topo) | `height` ou `building:levels` × 3 m no OSM |
| Ruas | OSM (eixo e tipo) + meio-fio do cadastro | OSM com largura típica |
| Relevo | Curvas de nível de 1 m do cadastro | Terrain Tiles (cerca de 30 m) |
| Postes, pontos de ônibus | Cadastro | OSM, quando mapeado |
| Mata, praça, estacionamento | OSM + foto aérea | Foto aérea |
| Cores e materiais | Fotos enviadas pelo usuário | Olhar o satélite como referência |

Vale procurar o cadastro. Em Belo Horizonte, ele trouxe mais de mil prédios com altura, curvas de 1 m, meio-fio, lotes e a posição de cada poste. O OSM do mesmo trecho não tinha nem perto disso.

## OpenStreetMap (Overpass)

`scripts/buscar_osm.py` já faz a consulta. Pontos de atenção:

- Use `out tags geom;` para receber as coordenadas junto.
- Mantenha o raio pequeno (até uns 800 m) e guarde a resposta em disco. O servidor é público e gratuito.
- Identifique o cliente com um nome genérico. Não ponha e-mail nem nome do usuário sem ele pedir.
- `building:levels` e `height` faltam na maioria dos prédios. Marque como estimada a altura que você calcular.

## Cadastro municipal (WFS)

Procure por "geoportal", "dados abertos" ou "IDE" mais o nome da cidade. Muitos usam GeoServer, com o mesmo padrão de endereço:

```
.../wfs?service=WFS&version=2.0.0&request=GetCapabilities
.../wfs?service=WFS&version=2.0.0&request=GetFeature&typeNames=CAMADA&srsName=EPSG:31983&outputFormat=application/json&bbox=X0,Y0,X1,Y1,EPSG:31983
```

1. Liste as camadas com `GetCapabilities` e procure: edificação, meio-fio, quadra, lote, curva de nível, poste, iluminação, ponto de ônibus, semáforo, árvore.
2. Leia `AccessConstraints` e a página do conjunto para saber a licença.
3. Peça em coordenadas UTM: já vêm em metros. No Brasil, SIRGAS 2000 / UTM sul é EPSG:31978 (fuso 18) a 31985 (fuso 25). Fuso = `floor((lon + 180) / 6) + 1`.
4. Compare `numberMatched` com a quantidade recebida. O servidor corta em um limite (12.000 é comum) sem avisar; pegue o resto com `startIndex` e `sortBy`.
5. Campos vazios existem. Trate topo ou altura nulos.

Belo Horizonte: `https://bhmap.pbh.gov.br/v2/api/idebhgeo/wfs`, camadas `ide_bhgeo:EDIFICACAO`, `MEIO_FIO_QUADRA`, `CURVA_NIVEL_SEGMENTADA_1M`, `POSTE`, `UNIDADE_ILUMINACAO_PUBLICA`, `PONTO_ONIBUS`.

## Relevo

O script lê os Terrain Tiles públicos (formato Terrarium): `altura = R*256 + G + B/256 - 32768`. A precisão é de uns 30 m: serve para a forma do morro, não para um degrau. A camada pode incluir prédios e copas, então suavize.

Com curvas de nível, interpole os pontos mais próximos (peso pelo inverso da distância) numa grade de 5 a 10 m e suavize duas vezes para tirar os degraus.

## Coordenadas

Para áreas de até uns 2 km, uma projeção local basta:

```
x (leste)  = (lon - lon0) * 111320 * cos(lat0)
y (norte)  = (lat - lat0) * 110574
```

Se já existe um objeto no jogo (um estádio, por exemplo), alinhe o mapa a ele: ache o centro e a direção do mesmo objeto nos dois lados e calcule giro, escala e deslocamento. Confira com pelo menos três pontos distantes. Três coisas dão errado com frequência:

- **Espelhamento**: em Y para cima, o norte vira `-Z`. Se as ruas parecem certas mas invertidas, é isso.
- **Altura**: descubra a cota do piso do objeto e a use como zero.
- **Escala do objeto**: estádios de jogos nem sempre estão em escala real. Meça o objeto e use a escala dele, senão o prédio ao lado fica gigante ou minúsculo.

## Usando a foto aérea

Marque o centro e um ponto conhecido, calcule metros por pixel e leia as posições do que falta no mapa vetorial. Anote que essas partes são aproximadas. A foto e o cadastro podem ser de anos diferentes: prédio novo aparece em um e não no outro.
