# Importar no Roblox

Observado no Studio em dezembro de 2026. O Roblox muda rápido: se algo não bater, confie na documentação atual e em um teste pequeno.

## Escala

1 stud = 0,28 m, ou 3,571 studs por metro. Se o cenário vai ao lado de algo que já está no jogo, meça esse objeto e use a escala dele.

## Envio

- Manual: **Importar 3D** no Studio.
- Automático: Open Cloud, `POST /assets/v1/assets`, em `multipart`, com `request` (tipo, nome, criador) e `fileContent`. Aceitou GLB como `Model` e PNG como `Image`.
- O **criador precisa ser o dono da experiência**. Se ela é de um grupo, envie para o grupo; enviar para a conta pessoal deu erro 403 na nossa sessão.
- Corrigiu a malha? `PATCH /assets/v1/assets/{id}` cria uma revisão no mesmo ID, sem encher o inventário. Com GLB funcionou, embora a documentação só citasse FBX.
- Arquivos de até uns 17 MB passaram sem problema. Divida acima disso.
- O envio é assíncrono: consulte a operação até `done` e confira a moderação antes de usar.
- Nunca escreva chaves de API em script, repositório ou conversa.

## Posição

Não confie na posição em que o modelo cai. O Studio o põe diante da câmera e ele pode vir girado 180° em relação ao GLB. O que funciona:

1. Pegue no `indice.json` o centro esperado de duas malhas distantes.
2. Alinhe tudo pela primeira, com `CFrame.Angles(0, math.pi, 0)` se precisar.
3. Meça o desvio na segunda. Deve ficar perto de 0,001 stud. Se der centenas, o giro está errado.

## Material: a parte que mais engana

| Quero | Use |
|---|---|
| Parede ou chão com cor por vértice | `MaterialVariant` |
| Telhado, vidro, tijolo, peça com UV próprio | `SurfaceAppearance` |

- **`SurfaceAppearance` esconde a cor dos vértices** em malhas enviadas. As casas ficam todas brancas. `MaterialVariant` respeita a cor.
- `MaterialVariant` projeta a textura pelo mundo e ignora o UV. Ajuste `StudsPerTile`. É ótimo para chão e reboco, ruim para telha.
- Para variar a cor com `SurfaceAppearance`, separe em duas ou três malhas e mude `SurfaceAppearance.Color`.
- O Roblox lê a cor do vértice como sRGB. Exporte o valor sRGB direto; convertida para linear, ela sai saturada e escura. O script já faz assim.
- Folhas: `AlphaMode = Transparency` e `DoubleSided = true`.

## Propriedades

Para cenário só visual: `Anchored = true`; `CanCollide`, `CanTouch` e `CanQuery` em `false`; `CollisionFidelity = Box`; `RenderFidelity = Automatic`. Desligue `CastShadow` no chão, nas janelas e nas peças finas. Tudo em pastas com nome claro.

Guarde créditos em um `StringValue`. Um atributo com esse texto foi removido no teste ao iniciar o jogo.

## Cenário que segue o jogo

O modelo `assets/EntornoDinamico.client.luau` só lê o estado do jogo e muda o cenário no cliente. É a versão genérica de um script testado em jogo; a genérica só teve a sintaxe conferida, então teste no Play. Copie, ajuste o bloco de configuração e ligue às variáveis reais do jogo.

- **Janelas**: `SurfaceAppearance` de noite pronta em uma pasta, trocada na hora de acender. Só aumentar `EmissiveStrength` com a textura de dia quase não aparece, porque o brilho é **multiplicado pela textura de cor**, e a de dia é escura. A versão de noite usa o interior aceso como cor.
- **Carregue a textura de noite antes** (`ContentProvider:PreloadAsync`), ou as janelas piscam em branco na primeira vez.
- **Postes**: malha em `Neon` à noite mais `SpotLight` nos próximos. Ponha a luz em um `Attachment` dentro da malha, sem criar peça extra. Sem sombra e em pouca quantidade (umas 80 no total).
- **Dentro dos prédios**: `PointLight` nos mais próximos dá o brilho na rua.
- **Chuva**: chão mais escuro e `Reflectance` de 0,1 a 0,2.
- **Neve**: chão em `Material.Snow`; telhado com uma `SurfaceAppearance` clara, porque a cor do vértice tinge a neve.
- **Modo gráfico baixo**: apague as luzes reais e esconda as peças finas.
- **Se o mapa sai e volta** (troca de estádio, menu que clona), desfaça tudo ao sair e reaplique ao entrar. Clone sempre de um modelo limpo.

## Testar

- Capture dia, noite, chuva e neve, da rua e do ponto de vista do jogador.
- Trocar a câmera e capturar na mesma hora mostra a luz **antiga**: a iluminação local demora alguns segundos. Segure a câmera antes de julgar os postes.
- Meça o FPS com o cenário e sem ele, na mesma posição. Só o número com ele não diz nada.
- PC não representa celular. Teste em um aparelho fraco, ou diga que não testou.
- Avise antes de usar o Play do usuário, apague os objetos de teste e lembre que é ele quem salva e publica.
