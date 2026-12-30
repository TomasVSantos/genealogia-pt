# Exemplos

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

## Pesquisa internacional

A [ficha fictícia](pesquisa.json) mostra duas pessoas com nomes parecidos. O planeador sugere ler
a filiação no nascimento ou batismo. Para experimentar no computador, a partir da raiz do projeto,

```bash
mkdir -p private
cp exemplos/pesquisa.json private/caso.json
python tools/research.py private/caso.json
```

Trabalhe apenas com falecidos, incluindo as testemunhas. A declaração `deceased` abrange toda a
ficha. A pasta `private` fica fora do Git. O diário é texto simples no disco. Guarde-o com a ficha
e proteja as cópias. Nunca ponha dados familiares na pasta de exemplos, que é publicada no sítio.

Copie uma pesquisa de `pending` para `query` num ficheiro `private/nota.json`. Exemplo fictício,

```json
{"query":"João Frederico Müller | Casamentos | Lisboa | 1888–1892","status":"blocked","note":"O visualizador não abriu."}
```

```bash
python tools/research.py private/caso.json --record private/nota.json
python tools/research.py private/caso.json
```

Cada nota recebe uma data e fica em `private/caso.json.jsonl`. Use `searched` para uma pesquisa
concluída, `found` para um resultado, `blocked` para voltar a tentar, `transcribe` para uma imagem
pendente, `conflict` para uma divergência e `lead` para uma pista. Para retirar um candidato da
comparação use `rejected` com o identificador único em `query` e explique a razão em `note`.
Conserve a fonte, o nível de leitura e a transcrição com o facto a que dizem respeito.

As línguas dos nomes são `pt es fr en de it la`. Há um pequeno vocabulário de nomes próprios
e uma conversão parcial do cirílico. Acrescente leituras fonéticas, outros alfabetos e nomes de
casamento em `aliases`. Os papéis da rede são `sibling godparent witness neighbour employer
companion compatriot`. Para um rascunho use `request` com o ato já escrito na língua escolhida
(português, espanhol, francês, inglês, italiano ou alemão). O programa não envia pedidos.
