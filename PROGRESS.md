# Diário de construção

## 29 de dezembro de 2026

- Ponto de partida confirmado. Repositório local vazio, ramo main, destino configurado em TomasVSantos/genealogia-pt. Sem publicação.
- Li o [projeto de jotage0410](https://github.com/jotage0410/genealogia-brasil), nomeadamente o início da conversa, os critérios de prova, o guia de leitura e a licença MIT. Mantive o aviso original na licença. A entrevista, o percurso nos arquivos e o tratamento da prova são escritos de novo para Portugal.
- Dividi a verificação de fontes por território e por problema. O primeiro teste apanhou o sítio da Torre do Tombo em manutenção, mas o Digitarq apresentou a pesquisa avançada. A disponibilidade precisa de ser registada por camada. Um código 200, por si, não prova acesso.
- Decisão de arquitetura. Editar o método em Markdown e as fichas em JSON. Gerar localmente uma edição portátil e páginas estáticas. O leitor deve poder continuar com texto simples quando não há acesso à Web, anexos ou memória entre conversas.

### O que ficou feito

- **Método em treze módulos** (`metodo/`), em português europeu, com a escala de níveis — `imagem`, `registo`, `catálogo`, `informação`, `bloqueado` — como vocabulário comum entre método, fontes, casos e citações. Treze edições inglesas de trabalho em `metodo/en/`.
- **Um bloco de arranque**, no `README.md`, mais o `PROTOCOLO.md`: o endereço do repositório e quatro ficheiros por ordem. Proíbe referências inventadas e pede uma pergunta de cada vez.
- **Seis casos** (`casos/`): Oleiros (rural), Lisboa (urbano), Monção (identidade ambígua), sinal de exposto (documento contraditório), Madeira e Açores (índices insulares), passaporte (emigrante). Os quatro primeiros já existiam; os dois últimos foram escritos nesta sessão.
- **Sessenta e três fontes verificadas** (`fontes/`), em cinco ficheiros, cada uma com cobertura, pesquisa, acesso, alternativa, nível e data. `fontes/a-verificar.md` lista as pistas por confirmar.
- **Esquemas, exemplos e ferramentas**: cinco esquemas JSON, GEDCOM 5.5.1 gerado e validado a partir de `exemplos/familia.json`, transcrição, diário e citações.
- **Sítio estático** gerado em `docs/` por `tools/build.py`, com identidade portuguesa — papel, azulejo, lacre — e marca **Caderneta**. Inclui diretório de fontes filtrável, páginas de método, casos, protocolo e guia de ficheiro único com cerca de 167 mil caracteres.
- **Competência para agentes** (`skills/genealogia-pt/`) e **servidor MCP de leitura** sem dependências (`integrations/mcp/`).
- **Setenta e um testes**: esquemas, frescura de `docs/`, ligações internas, GEDCOM, paridade português/inglês, frontmatter da competência, servidor MCP e ausência de marcadores por preencher.
- **Materiais de lançamento** (`launch/`), já publicados: metadados, anúncios em português e inglês, roteiro de contribuição a seis meses e checklist.

### O que a verificação encontrou

- O **DigitArq** descreve volumes e não indexa nomes nos livros paroquiais, mas **indexa os registos de passaporte item a item**, com requerente, destino e número. É uma porta que quase nenhum guia menciona, e resolve o problema clássico de «não sei por onde começar» num ramo emigrante.
- A mesma instalação aparece com duas referências — `PT/ADLSB/AC/GCL/H-D/001/00009` e `PT/TT/AC/GCL/H-D/001/0009` — porque o arquivo distrital de Lisboa passou para a Torre do Tombo. Citações antigas falham na pesquisa por código.
- O **DRABL**, na Madeira, indexa casamentos de 1539 a 1911 e registos civis de 1911 a 1962, e avisa que **os registos posteriores a 1860 não estão conferidos**. Esse aviso é informação genealógica de primeira ordem.
- A lista de locais do DRABL tem 67 entradas: 53 paróquias, 11 conservatórias, a Administração do Concelho do Funchal e duas igrejas não católicas. A presença da Igreja Inglesa e da Presbiteriana muda o que se procura num ramo protestante do Funchal.
- **Bloqueios reais registados com data**: visualizadores do DigitArq em «A atualizar dados»; `arquivos.azores.gov.pt` e a BPARPD com desafio de segurança; `abm.madeira.gov.pt` sem DNS; `repositoriohistorico.pt` com certificado inválido; `purl.pt` com tempo esgotado; Hemeroteca Digital com 403.

### Publicação

- O sítio está no ar em `https://tomasvsantos.github.io/genealogia-pt/`, servido do ramo `main`, pasta `/docs`, com HTTPS forçado. Verificado por HTTP e num navegador: home, fontes, método, casos, inglês, guia e assets respondem 200; o 404 devolve a página personalizada com estado 404.
- O guia é servido como `text/markdown` (172 565 bytes, o ficheiro inteiro) porque o `docs/.nojekyll` desliga o processamento do Jekyll. Sem isso, o Pages teria convertido o Markdown em HTML e a promessa de «descarregar o guia» seria falsa.
- Descrição, `homepage` e doze tópicos aplicados ao repositório. A imagem de pré-visualização social continua a exigir um passo manual no GitHub (Settings → Social preview), porque não há API para isso.
- O primeiro CI falhou depois do push, e por uma razão que só aparece fora do Windows: `.gitignore` com `*.ged` apanhava também `docs/exemplos/familia.ged`. No Linux, o clone não trazia o ficheiro, o build copiava menos um e dois testes caíram. Localmente passava porque o ficheiro existia em disco. Corrigido com regras explícitas de reabertura, e o gerador passou a falhar quando falta um asset ou um estático — melhor um erro na construção do que uma ligação morta publicada.
- Anúncios continuam por publicar. Pôr o sítio no ar não é anunciar; a decisão de anunciar é outra.

### O que não foi feito

- Os **arquivos diocesanos** de Vila Real e Lamego já têm exemplos no diretório. As instituições ainda por verificar são a mais importante lacuna do diretório, porque é lá que estão as dispensas de impedimento.
- Os **destinos de emigração** além do Brasil e de São Tomé estão listados como «por verificar». Preferi a lacuna ao roteiro inventado.
- A **imprensa local** fora de Lisboa, de Ponte de Lima e de Vila Verde, e os **fundos notariais** além do exemplo de Fermedo.
- A **pesquisa no DRABL** não devolveu um resultado concreto em modo automatizado: o formulário exige interacção no navegador. O caso madeirense apresenta o instrumento e o percurso, e diz isso mesmo.
- O **sítio e o anúncio** foram publicados, por decisão do autor. `launch/` fica como registo.

### Decisões de escrita que valem a pena registar

- **Não traduzir «exposto» para linguagem moderna** dentro de uma transcrição. O documento diz o que diz.
- **Recusar «não existe»** quando a pesquisa falhou. Escreve-se «não encontrei».
- **Chamar ao sítio Caderneta** e deixar o repositório com o nome descritivo. Um nome que se diz em voz alta e um nome que se encontra numa pesquisa são coisas diferentes.
- **Não redistribuir imagens de arquivo.** Citar e ligar, porque as condições de reprodução variam e algumas exigem autorização.
- **Dizer o nível de leitura em cada entrada.** É a única forma de um leitor saber se está a ver um documento ou uma descrição de documento.

### A página de entrada, refeita

- A home tinha nove secções seguidas, cada uma com um título e uma grelha simétrica de cartões iguais. Catorze caixas com a mesma sombra e a mesma borda davam o mesmo peso a tudo, e a página lia-se como um modelo. A identidade estava certa — papel, azul de azulejo, lacre —; o que estava errado era a composição.
- Troquei as grelhas por fios. Página de rosto com título, promessa e uma ficha de números; a oposição entre guias antigos e guias de IA em duas colunas com um fio de cor; os três passos em figuras de lacre; o método como índice de catálogo, com fio de pontos entre o título e a descrição; os casos como processos; os números das fontes numa linha de figuras; o que o projeto não faz em lista de definições. Um botão de acção, e o resto em texto.
- A página interior ganhou medida de leitura de 40 rem, centrada, com tabelas e blocos de prompt a romper a coluna como estampas. Havia linhas com mais de 140 letras.
- **Cada bloco de código passou a ter botão de copiar**, acrescentado por JavaScript. Havia dois blocos com botão escrito à mão e trinta e quatro sem ele no guia de ficheiro único — exactamente o documento que as pessoas colam numa conversa.
- Medi o que se pode medir: nenhum estouro horizontal em oitenta e quatro páginas entre 320 e 1920 px. O cabeçalho estourava a 360 px por causa do lema ao lado da marca e passou a escondê-lo abaixo de 384. Duas páginas estouravam 22 px por causa de uma cota do DigitArq e de um endereço do Arquivo.pt sem pontos de quebra — anterior a esta sessão, corrigido com `overflow-wrap`.
- Saíram os cartões, as grelhas, o selo rodado e o fundo de dois gradientes. O CSS ficou com menos regras do que tinha, e não entrou nenhuma dependência externa nem fonte descarregada.

## 30 de dezembro de 2026

- O projeto passou a chamar-se **Raízes**. O sítio e a árvore de família partilham a gravura da árvore e as fontes EB Garamond e Inter. O repositório mantém o nome `genealogia-pt`.

## Próxima sessão

1. Abrir os arquivos diocesanos, começando por Braga e Portalegre, com uma dispensa de impedimento citada como exemplo.
2. Fazer uma pesquisa real no DRABL, no navegador, e fechar o caso madeirense com um casal identificado.
3. Verificar um destino de emigração por completo — Havaí ou Venezuela — e substituir a linha «por verificar».
4. Pedir a alguém que leia o método de paleografia com um livro do século XVIII à frente. É o módulo com mais risco de erro.
