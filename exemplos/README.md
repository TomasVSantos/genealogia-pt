# Exemplos

## Explorar a família Vale

[Abra a árvore](vale.html) para percorrer cinco gerações, consultar as fichas e selecionar
lugares no mapa. As 31 pessoas, os parentescos e os acontecimentos são fictícios.
O [ficheiro de exemplo](vale.json) usa `"fictional": true` e não contém fontes.

O mapa funciona sem internet. Usa o contorno de Portugal continental e 20 cidades da
[cartografia de domínio público Natural Earth](https://www.naturalearthdata.com/).
O nome tem de coincidir com o do índice, por exemplo `Coimbra, Portugal`.
Os restantes lugares ficam na lista. Cada número conta acontecimentos, incluindo
vários da mesma pessoa. Quando nenhum lugar coincide, aparece apenas a lista.


Ficheiros prontos a copiar. Servem para não inventar formatos.

| Ficheiro | O que é |
| --- | --- |
| [`familia.json`](familia.json) | Duas famílias de exemplo, com fontes. Entrada do gerador de GEDCOM. |
| [`familia.ged`](familia.ged) | O GEDCOM 5.5.1 gerado a partir do ficheiro acima. |
| [`transcricao.md`](transcricao.md) | Modelo de ficha de transcrição de um assento. |
| [`ler-um-assento.md`](ler-um-assento.md) | Da paróquia e do ano até uma transcrição conferida, com o caso de Oleiros. |
| [`diario.md`](diario.md) | Modelo de diário de pesquisa, com linhas reais. |
| [`citacao.md`](citacao.md) | Modelos de citação, do estilo curto ao completo. |

## Regerar o GEDCOM

```bash
python tools/gedcom.py exemplos/familia.json
```

O comando valida o JSON, escreve `exemplos/familia.ged` e falha se houver identificadores repetidos,
referências a pessoas inexistentes, ou datas que não consegue converter. É de propósito: um GEDCOM que
importa sem avisos é melhor do que um que parece bem e perde gente.

## Porque estes exemplos são pequenos

Um exemplo com trinta pessoas não se lê. Estes têm cinco pessoas e duas famílias, e mostram as duas
situações que interessam:

1. **Filiação documentada por índice** — Manuel Augusto Crespo, filho de Luciano António Crespo e Maria
   do Carmo da Cruz. Nível de leitura: `registo`. A imagem não foi lida.
2. **Pai não nomeado** — João, filho de Ana de Jesus, sem pai no assento. A família `F-0002` tem só
   mulher e filho, e é assim que deve ficar.

O segundo caso é o teste mais importante do gerador: se ele inventar um pai para preencher a família,
está errado.
