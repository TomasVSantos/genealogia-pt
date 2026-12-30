# 09 · Bloqueios

Numa investigação real, a maior parte das horas perde-se aqui. Não porque os documentos não
existam, mas porque o caminho digital está fechado — e é preciso saber distinguir **«o documento
não está digitalizado»** de **«o sítio não me deixa entrar»**.

A segunda situação resolve-se. A primeira também, por correio.

## Tipos de bloqueio

Estes são os que encontrámos a verificar fontes para este projecto, em Dezembro de 2026. Não são
teóricos.

| Tipo | Como se reconhece | Exemplo observado |
| --- | --- | --- |
| **Manutenção institucional** | Aviso na página inicial; menu ausente | O sítio institucional da Torre do Tombo apresentou aviso, com a pesquisa a funcionar no DigitArq. |
| **Visualizador dependente de JavaScript** | Página com «A atualizar dados» ou corpo vazio; o texto do documento não aparece | O visualizador do livro de óbitos da 5.ª Conservatória de Lisboa. Ver [caso](../casos/lisboa.md). |
| **Desafio de segurança** | «Just a moment…», 403, «enable JavaScript and cookies» | Biblioteca Pública e Arquivo Regional de Ponta Delgada; Hemeroteca Digital de Lisboa. |
| **Endereço antigo** | Redireccionamento para a página inicial genérica | Um endereço de arquivo distrital que passou a abrir a entrada geral. |
| **Certificado ou DNS inválido** | Erro de certificado SSL, nome que não resolve | `repositoriohistorico.pt` (certificado), `abm.madeira.gov.pt` (domínio). |
| **Sem imagens na ficha** | A ficha não indica imagens, mas o livro ou maço pode tê-las | Comum em séries notariais e em parte da imprensa local. |
| **Não comunicável** | «Comunicável, salvo os originais em mau estado de conservação» | Vários volumes do século XIX. |
| **Autenticação** | Pedido de conta institucional | Serviços de pedido de reprodução. |

A lição geral: **um código 200 não prova acesso**. Uma página pode abrir e não conter o documento.
Foi por isso que este projecto passou a registar, para cada fonte, o nível de leitura alcançado e a
data da verificação — e não apenas se o endereço responde.

## E se as imagens estiverem no maço?

No DigitArq, guarde o código da ficha e suba pela hierarquia até ao maço ou ao livro.
Abra aí o visualizador. Num maço, compare a capa do processo com a ficha e procure o início
do processo seguinte. Num livro de registos, procure o assento pela data e pelo número,
se o tiver, e confira os nomes com a ficha. O número do assento ou do processo não indica
a posição da imagem.

Se também não encontrar imagens no livro ou maço, registe onde procurou e consulte o arquivo.
Enquanto não houver resposta conclusiva, registe «imagens por confirmar». Reserve «só em papel»
para os casos em que o arquivo confirme que o documento existe apenas nesse suporte.

Em 30 de dezembro de 2026, a [ficha PT/ADBJA/DIO/CEBJA/003/0285/00079](https://digitarq.arquivos.pt/documentDetails/b49221a95f0e47b1be7e5ca618e4c69b)
não indicava imagens. O [maço 0285](https://digitarq.arquivos.pt/documentDetails/402542d8a7694ddbb9229f64cae28918)
tinha 1908. Até aqui, nível `catálogo`. Na [imagem m1837](https://digitarq.arquivos.pt/api/rdigital/dissemination?fileId=36564141)
li o ano de 1865 e a abertura das diligências. Em [m1863](https://digitarq.arquivos.pt/api/rdigital/dissemination?fileId=36564178)
começa outro processo, também de 1865. Registe **m1837–m1862** como intervalo a conferir.
O nível `imagem` vale apenas para o que leu. Cite a ficha e a imagem concreta do maço.

## A escada dos sete degraus

Desça um degrau de cada vez. Pare quando funcionar.

1. **Rota alternativa em Portugal.** O Tombo.pt liga ao visualizador actual; o NÓS Portugueses
   conduz pelo livro; o GeneaPT pode ter o assento indexado. Mudar de porta resolve mais do que
   se espera.
2. **Arquivo web.** `https://arquivo.pt/textsearch?q=%22termo%22&siteSearch=digitarq.arquivos.pt`
   procura no texto de páginas preservadas. E
   `https://arquivo.pt/noFrame/replay/AAAAMMDDHHMMSS/https://…` abre a página como estava. Serve
   para ler descrições, cotas e, às vezes, transcrições antigas — não para ver imagens.
3. **FamilySearch.** Muitos livros foram microfilmados antes de qualquer digitalização. Procure a
   colecção do distrito e o ano. Registo gratuito.
4. **Pedido ao arquivo.** Um email bem escrito resolve o que nenhum sítio resolve. Modelo abaixo.
5. **Arquivo diocesano ou mitra.** Para assentos paroquiais, há muitas vezes uma cópia na diocese,
   sobretudo para os livros mais antigos.
6. **Presencial.** Se o documento é decisivo e o ramo é grande, uma manhã no arquivo distrital
   equivale a meses de tentativa e erro.
7. **Registar e seguir.** Se nada funcionar, escreva no diário: `bloqueado`, a data, o erro exacto.
   Depois mude de pergunta. Há sempre outra pergunta possível.

## O email que funciona

A diferença entre uma resposta e o silêncio está na precisão. Um arquivo recebe dezenas de pedidos
vagos; responde primeiro aos que consegue satisfazer sem investigação.

> **Assunto:** Pedido de referência — Paróquia de Oleiros, livro de baptismos de 1900
>
> Exmos. Senhores,
>
> Solicito a V. referência sobre um assento de batismo que penso encontrar-se nesse Arquivo.
>
> - **Fundo:** Paróquia de Oleiros, concelho de Oleiros, distrito de Castelo Branco
> - **Série:** Livro de registo de baptismos, 1900
> - **Código de referência:** `PT/ADCTB/PRQ/POLR08/001/00012`
> - **Cota:** `POLR08/1/Liv12B Cx 10`
> - **Assento:** n.º 2, fólio 1 verso (a confirmar)
> - **Conteúdo procurado:** batismo de João, nascido a 26 de Novembro de 1899, filho de Ana de
>   Jesus, do lugar de Vale dos Pinheiros
>
> Perguntas concretas:
>
> 1. O assento existe nesse livro e nesse fólio?
> 2. O assento nomeia o pai? Em caso afirmativo, com que palavras?
> 3. Existe algum averbamento posterior (óbito, casamento, legitimação)?
> 4. Sendo o volume de 1900, está disponível para consulta presencial? Em que horário?
> 5. Caso disponham de reprodução digital, qual o procedimento e o custo?
>
> Agradeço a atenção e o trabalho de conservação que tornou este livro consultável.
>
> Com os melhores cumprimentos,
> [nome, localidade, contacto]

Cinco perguntas numeradas produzem cinco respostas. Um parágrafo a contar a história da família
produz uma resposta educada e inútil.

Para a rede DGLAB, os pedidos de reprodução fazem-se em `https://crav.arquivos.pt/`.

## O que dizer ao assistente quando está bloqueado

> Este visualizador não abre em modo automatizado. Não tentes adivinhar o conteúdo. Ajuda-me a
> escrever um pedido ao arquivo com estes dados: [cota, série, assento, nomes, datas]. Pergunta-me
> o que faltar, uma coisa de cada vez. No fim, actualiza a linha do diário com `bloqueado`, a data
> e o motivo.

Isto transforma um bloqueio num resultado. E impede o pior comportamento possível de um assistente:
preencher a lacuna com uma descrição plausível.

## Quando o problema é a leitura, não o acesso

Um volume pode estar disponível e ser ilegível: mancha, tinta a transbordar, encadernação que corta
a margem, digitalização de 2007 a 72 dpi. Antes de desistir:

- peça ao arquivo uma reprodução em resolução superior, indicando o fólio;
- procure o mesmo ato noutra fonte: habilitação matrimonial, processo de casamento, traslado;
- leia o assento seguinte, escrito pela mesma mão;
- compare com um livro do mesmo período na mesma paróquia, que muitas vezes está em melhor estado.

## O que não fazer

- Não inventar uma cota para «preencher» o diário.
- Não copiar a descrição de um livro e apresentá-la como se tivesse lido o assento.
- Não contornar protecções técnicas com automatismos. Se um sítio pede verificação, o pedido é para
  uma pessoa; escreva ao arquivo.
- Não citar uma imagem que não abriu. Se só viu a ficha, cite a ficha e diga isso mesmo.

## Lição de método

Três dos quatro primeiros casos deste projeto tropeçaram num bloqueio real: um visualizador parado, uma
notícia com a data repartida no fim da linha, e duas inscrições que se contradizem. Nos três, a
conclusão honesta foi mais estreita do que a pergunta inicial — e nos três ficou escrito **o que
falta fazer**. É isso que torna o trabalho transmissível.

## Próximo passo

Se o ramo desapareceu do país, o bloqueio muda de natureza. [10 · Emigrantes](10-emigrantes.md).
