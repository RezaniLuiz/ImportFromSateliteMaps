# mapa-real-para-3d

Skill para o Claude recriar lugares reais em 3D a partir de mapas abertos, com malhas, texturas PBR, relevo e iluminação dinâmica. Funciona com Blender e tem um guia de importação para o Roblox Studio.

## Instalar

Copie a pasta `mapa-real-para-3d` para a pasta de skills:

- Todos os projetos: `~/.claude/skills/`
- Um projeto só: `.claude/skills/` dentro dele

Depois peça, por exemplo: *"Recrie em 3D os quarteirões em volta desta coordenada: -19.9320, -43.9380"*.

## Requisitos

- Python 3.9 ou mais novo (numpy só para as texturas)
- Blender 4.2 ou mais novo (testado no 5.3)
- Internet para baixar o mapa

## Conteúdo

| Arquivo | Para quê |
|---|---|
| `SKILL.md` | Fluxo de trabalho e erros comuns |
| `references/` | Fontes de dados, geometria, texturas e Roblox |
| `scripts/buscar_osm.py` | Baixa prédios, ruas, áreas e relevo |
| `scripts/texturas_pbr.py` | Gera as texturas |
| `scripts/montar_cidade.py` | Monta, confere e exporta em GLB |
| `assets/EntornoDinamico.client.luau` | Luzes, chuva e neve no Roblox |

## Créditos dos dados

Cenários feitos com o OpenStreetMap precisam mostrar "© OpenStreetMap contributors". Os dados do OSM usam a licença ODbL. Imagens do Google Maps servem só como referência visual e não devem ser copiadas.

Isso foi totalmente feito com IA, usei para Roblox Studio
