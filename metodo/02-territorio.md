# 02 · Território

Um nome de terra não é um endereço. «Vale dos Pinheiros» pode ser um lugar de uma freguesia, e
essa freguesia pode hoje pertencer a outro concelho, e o livro pode estar num arquivo distrital
que não é o do distrito de hoje. Este módulo resolve isso antes de se procurar um único nome.

## As camadas que é preciso separar

Um assento antigo identifica o sítio em quatro camadas, e as quatro mudam a ritmos diferentes.

| Camada | Exemplo | Onde se consulta hoje |
| --- | --- | --- |
| Lugar / aldeia | Vale dos Pinheiros | Cabeçalho e margem dos assentos; Memórias Paroquiais |
| Freguesia (paróquia) | Oleiros, orago Nossa Senhora da Conceição | Tombo.pt, Digitarq, GeneaPT |
| Concelho | Oleiros | Carta Administrativa; listas de concelhos extintos |
| Distrito / diocese | Castelo Branco / Portalegre | Arquivo distrital; arquivo diocesano |

Duas armadilhas que custam tardes:

- **O distrito civil e a diocese não coincidem.** Oleiros é do distrito de Castelo Branco e da
  diocese de Portalegre. Se procurar nos arquivos diocesanos de Castelo Branco, não encontra.
- **O concelho antigo desapareceu.** Muitos concelhos foram extintos em 1836, 1855 e 1895, e as
  freguesias passaram para o vizinho. Um assento de 1870 pode dizer «concelho de Pedrógão» para
  uma terra que hoje é de Oleiros.

## As quatro rotas

Não há uma porta única. Há quatro, e servem para coisas diferentes.

### 1. Tombo.pt — o mapa dos livros

`https://tombo.pt` é o atalho mais rápido para saber **que livros existem e onde estão**. As
páginas seguem um padrão previsível: `/d/` para o distrito, `/m/` para o concelho, `/f/` para a
freguesia. Por exemplo, para Oleiros: `/d/castelo-branco`, `/m/olr`, `/f/olr08`.

Cada página de freguesia lista os intervalos de batismos, casamentos e óbitos, com a ligação ao
visualizador do arquivo. É a forma mais rápida de perceber se o ano que quer está digitalizado, e
em que arquivo. A pesquisa por nome de terra (`/search?keys=Oleiros`) devolve homónimos de outros
distritos: Oleiros existe também em Vila Verde, Guimarães e Ponte da Barca. **Escolha sempre pelo
distrito antes do nome.**

Limite importante: o Tombo.pt indica onde está o livro, não o que o livro diz. Não é um índice de
nomes.

### 2. Digitarq — o catálogo da rede DGLAB

`https://digitarq.arquivos.pt` descreve fundos, séries, livros e documentos de dezenas de
arquivos. É onde se confirma a cota, o código de referência, as datas extremas e quantas imagens
tem o volume.

Como pesquisar sem se perder:

1. **Pesquisa avançada → Documentos.** Combine o título da série («Livro de registo de baptismos»)
   com o arquivo, ou use directamente o **código de referência** quando já o tem.
2. **Não pesquise nomes de pessoas no campo geral.** O catálogo descreve volumes, não indexa a
   letra dos assentos. Um resultado para «Maria Fernandes» é quase sempre um livro de que ela é
   produtora ou assunto institucional, não um batismo.
3. **Confirme a hierarquia.** Um livro aparece dentro de uma série, dentro de um fundo. Se a
   série é de 1852–1904 e o seu ano é 1850, está no fundo errado — provavelmente no arquivo
   nacional.
4. **Veja se há representação digital.** Se a ficha não indicar imagens, consulte também o
   livro ou maço, como explica o [módulo 09](09-bloqueios.md).

Duas observações de campo, de quem já lá esteve:

- O **visualizador** depende de JavaScript e às vezes fica em «A atualizar dados». O catálogo pode
  estar bom e o visualizador parado. Nesse caso, a cota já vale: é com ela que se escreve ao
  arquivo.
- Os **pedidos de reprodução** passaram a ser feitos em `https://crav.arquivos.pt/`. É esse o
  caminho para pedir uma digitalização.

### 3. GeneaPT — o índice de assentos

`https://paroquiais.genea.pt` descreve assentos individuais: tipo, data, paróquia, livro, número
do assento, arquivo, pessoas e filiação. É o único sítio destes que responde à pergunta «quem se
chamava Manuel e foi batizado em Monção em 1875».

Duas cautelas:

- As fichas têm um campo de **confiança** («Alta — vem do índice do arquivo ou da lista de um
  autor»). Isso diz de onde veio a informação, não que a leitura esteja certa.
- Muitas fichas dizem **«imagem não ligada no arquivo»**. A ficha é uma pista; o assento é outra
  coisa. Vá sempre que puder à imagem indicada na ficha.

### 4. FamilySearch — o acervo filmado

`https://www.familysearch.org` tem uma parte grande dos registos paroquiais portugueses em
microfilme, com colecções por distrito (por exemplo Braga, registos paroquiais 1530–1911, e
processos de habilitação sacerdotal 1596–1911). Registo gratuito. Muitas imagens só se vêem
dentro de um centro de história familiar ou com sessão iniciada.

Serve para três coisas: anos que faltam nos arquivos portugueses, colecções que o arquivo
nacional não digitalizou, e índices pesquisáveis por nome. Não serve como substituto da citação
portuguesa: cite sempre o arquivo que detém o original, e o FamilySearch como via de acesso.

## Receita: de uma terra a um livro

1. **Escreva a terra como a família a diz.** «Vale dos Pinheiros», não «Vale de Pinheiros».
2. **Procure no Tombo.pt** com o nome do distrito, depois o concelho, depois a freguesia.
3. **Anote os intervalos.** Batismos, casamentos, óbitos — com anos de início e fim e o arquivo.
4. **Verifique no Digitarq** a cota, o código de referência e o número de imagens.
5. **Vá ao GeneaPT** procurar o nome próprio e o ano, para ver se existe índice.
6. **Só então** procure a imagem, e leia-a.

Se o passo 2 devolver várias freguesias com o mesmo nome, use o orago e a diocese. O cabeçalho
dos assentos costuma dizer «Paróquia de X, concelho de Y, diocese de Z» — é a identificação mais
fiável que existe, porque foi escrita por quem lá estava.

## Exemplo trabalhado: Oleiros

Este é o percurso completo, com dados reais, do caso [Qual dos três Joões era de Vale dos
Pinheiros?](../casos/oleiros.md).

| Passo | O que se viu |
| --- | --- |
| Freguesia | Oleiros, orago Nossa Senhora da Conceição, diocese de Portalegre |
| Fundo antigo | Torre do Tombo, `PT/TT/PRQ/POLR08`, 1581–1856 |
| Fundo moderno | Arquivo Distrital de Castelo Branco, `PT/ADCTB/PRQ/POLR08`, 1842–1904 |
| Série | Batismos, 1852–1904 |
| Livro de 1900 | `PT/ADCTB/PRQ/POLR08/001/00012`, cota `POLR08/1/Liv12B Cx 10` |
| Imagens | 35; o termo de abertura na imagem 2; assentos nas imagens 3 e 4 |

Repare no que aconteceu: a mesma paróquia tem **dois fundos**, um no arquivo nacional e outro no
distrital, divididos por ano. Quem procura um batismo de 1850 num e de 1900 no outro não é
capricho: é a organização real dos papéis. E é por isso que a pergunta «em que ano» tem de vir
antes da pergunta «em que arquivo».

## Quando a freguesia já não existe

Depois de 2013 muitas freguesias foram agrupadas em «Uniões das freguesias». O nome antigo
continua a ser o que aparece nos assentos e nas certidões, e é por ele que deve procurar. Se não
encontrar o nome em listas actuais, procure:

- no **Tombo.pt**, que mantém as designações históricas;
- nas **Memórias Paroquiais de 1758**, que descrevem o termo, o orago e as anexas de cada
  paróquia;
- na **Carta Administrativa Oficial de Portugal**, para a correspondência actual.

Uma nota para o diário: sempre que encontrar uma freguesia com dois nomes, escreva os dois. O
próximo investigador — ou você daqui a um ano — vai precisar de ambos.

## Erros frequentes

- Procurar pelo nome da aldeia no catálogo do arquivo. O catálogo descreve volumes, não lugares.
- Assumir que o distrito de hoje é o distrito do assento. Use o que o documento diz.
- Confundir a freguesia civil com a paróquia. Em Portugal coincidem quase sempre, mas nem sempre
  no território e quase nunca na documentação.
- Desistir porque o visualizador não abre. A cota já é resultado; ver [09 · Bloqueios](09-bloqueios.md).

## Próximo passo

Já sabe onde procurar. Antes de abrir o livro, leia [03 · Nomes](03-nomes.md): a forma como os
nomes são escritos vai decidir se encontra o assento à primeira ou à quarta tentativa.
