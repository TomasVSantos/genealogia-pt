#!/usr/bin/env python3
"""Generate the static site in docs/ and the single-file guide.

Usage:
    python tools/build.py            # generate
    python tools/build.py --check    # check that docs/ is up to date (used by the tests)

The site is deterministic: running it twice in a row gives the same result. That is what lets the
freshness test compare what is in docs/ with what the generator produces.
"""

from __future__ import annotations

import argparse
import html
import json
import posixpath
import re
import shutil
import sys
from pathlib import Path

from markdown_it import MarkdownIt

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tools import demo
from tools.journey import journey, PT

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / 'docs'
GITHUB = 'https://github.com/TomasVSantos/genealogia-pt'
BASE_URL = 'https://tomasvsantos.github.io/genealogia-pt/'
GITHUB_BLOB = GITHUB + '/blob/main/'

# Method pages, in order, with the short title used in listings.
MODULES = [
    ('00-como-usar', 'Como usar isto com um assistente'),
    ('01-entrevista', 'Entrevista'),
    ('02-territorio', 'Território'),
    ('03-nomes', 'Nomes'),
    ('04-paleografia', 'Paleografia'),
    ('05-prova', 'Prova'),
    ('06-diario', 'Diário'),
    ('07-arvore', 'Árvore e GEDCOM'),
    ('08-privacidade', 'Privacidade'),
    ('09-bloqueios', 'Bloqueios'),
    ('10-emigrantes', 'Emigrantes'),
    ('11-ilhas', 'Ilhas'),
    ('12-roteiro', 'O primeiro passo, hoje'),
    ('13-imigrantes', 'Imigrantes'),
]

CASES = [
    ('oleiros', 'Qual dos três Joões era de Vale dos Pinheiros?', 'Portugal rural'),
    ('lisboa', 'Em que dia morreu Fernando Pessoa?', 'Portugal urbano'),
    ('moncao', 'Qual dos dois Manueis de Monção?', 'Identidade ambígua'),
    ('sinal', 'Maria da Conceição já estava batizada?', 'Documento contraditório'),
    ('ilhas', 'A ilha toda numa lista de 67 nomes', 'Madeira e Açores'),
    ('emigrantes', 'O passaporte que só diz o destino', 'Emigrantes'),
]

# Keys are the level values stored in fontes/*.json; the first item of each pair is the
# Portuguese label shown on the site, the second is the tooltip.
LEVELS = {
    'image': ('imagem', 'Abriu-se a página digitalizada e leu-se o texto.'),
    'record': ('registo', 'Leu-se uma transcrição ou ficha de índice.'),
    'catalog': ('catálogo', 'Leu-se apenas a descrição arquivística.'),
    'information': ('informação', 'Leu-se informação institucional.'),
    'blocked': ('bloqueado', 'Tentou-se e não foi possível. Fica registado.'),
}

LEVEL_CLASS = {
    'image': 'image',
    'record': 'record',
    'catalog': 'catalog',
    'information': 'information',
    'blocked': 'blocked',
}

# Category values stored in fontes/*.json, with the Portuguese label shown on the site.
CATEGORY_LABELS = {
    'Catalogs': 'Catálogos',
    'Indexes': 'Índices',
    'Archives': 'Arquivos',
    'Parish': 'Paroquiais',
    'Civil': 'Civil',
    'Press': 'Imprensa',
    'Emigration': 'Emigração',
    'Services': 'Serviços',
    'Blocked': 'Bloqueio',
    'Territory': 'Território',
    'Military': 'Militares',
    'Notarial': 'Notariais',
    'Community': 'Comunidade',
}


# --------------------------------------------------------------------------- markdown

def md_renderer() -> MarkdownIt:
    md = MarkdownIt('commonmark')
    md.enable(['table', 'strikethrough'])
    return md


def title_of(text: str, fallback: str) -> str:
    for line in text.splitlines():
        if line.startswith('# '):
            return line[2:].strip()
    return fallback


def rewrite_links(html_text: str, source_rel: str) -> str:
    """Convert .md to .html, README.md to index.html and keep the rest."""
    def replace_link(m: re.Match[str]) -> str:
        href = m.group(1)
        if href.startswith(('http://', 'https://', 'mailto:', '#')):
            return m.group(0)
        path, _, anchor = href.partition('#')
        if not path:
            return m.group(0)
        if path.endswith('.md'):
            base, _, file = path.rpartition('/')
            if file == 'README.md':
                file = 'index.html'
            else:
                file = file[:-3] + '.html'
            path = f"{base}/{file}" if base else file
        elif path.endswith('/'):
            path = path + 'index.html'
        new = path + ('#' + anchor if anchor else '')
        return 'href="' + new + '"'
    return re.sub(r'href="([^"]+)"', replace_link, html_text)


def render(text: str, source_rel: str) -> str:
    body = md_renderer().render(text)
    return rewrite_links(body, source_rel)


# --------------------------------------------------------------------------- pages

def page(shell: str, *, title: str, description: str, body: str, depth: int,
           lang: str = 'pt-PT', locale: str = 'pt_PT', landing: bool = False) -> str:
    root = '../' * depth
    shell = shell.replace('{{home}}', '#comecar' if landing else
                          '{{root}}' + ('en/' if lang == 'en' else '') + 'index.html')
    if lang == 'en':
        shell = shell.replace('Saltar para o conteúdo', 'Skip to content').replace('Principal', 'Main')
        shell = shell.replace('genealogia portuguesa, sem nomes inventados', 'Portuguese family history')
        shell = re.sub(r'(<nav .*?>).*?</nav>', r"""\1
      <a href="{{root}}en/index.html#comecar">Start</a>
      <a href="{{root}}en/index.html#investigar">Archives</a>
      <a href="{{root}}en/index.html#continuar">Notebook</a>
      <a href="{{root}}metodo/en/index.html">Method</a>
      <a href="{{translation}}" lang="pt-PT">Português</a></nav>""", shell, flags=re.S)
        shell = re.sub(r'<footer .*?</footer>', """<footer class="site"><div class="wrap">
      <a href="{{root}}metodo/en/08-privacidade.html">Privacy</a> ·
      <a href="{{root}}metodo/en/12-roteiro.html">First hour</a> ·
      <a href="{{github}}">Open source · MIT</a></div></footer>""", shell, flags=re.S)
    if landing:
        local_home = '{{root}}' + ('en/' if lang == 'en' else '') + 'index.html'
        shell = shell.replace(local_home + '#', '#')
    return (shell
            .replace('{{title}}', html.escape(title))
            .replace('{{description}}', html.escape(description))
            .replace('{{body}}', body)
            .replace('{{root}}', root)
            .replace('{{lang}}', lang)
            .replace('{{locale}}', locale)
            .replace('{{github}}', GITHUB)
            .replace('{{base}}', BASE_URL))


def address(rel: str) -> str:
    """The canonical version of an index page is the folder, with a trailing slash. That is the one
    that gets shared, and the one a social network card identifies itself by:
    pointing at index.html gives the same page three addresses."""
    return BASE_URL + (rel[:-len('index.html')] if rel.endswith('index.html') else rel)


# Each Portuguese page that has an English one.
TRANSLATIONS = {'index.html': 'en/index.html', 'metodo/index.html': 'metodo/en/index.html',
                **{f'metodo/{slug}.html': f'metodo/en/{slug}.html' for slug, _ in MODULES}}


def alternates(rel: str) -> str:
    """Links between a page and its translation. A page with no translation gets none."""
    for portuguese, english in TRANSLATIONS.items():
        if rel in (portuguese, english):
            return (f'<link rel="alternate" hreflang="pt-PT" href="{address(portuguese)}">\n'
                    f'<link rel="alternate" hreflang="en" href="{address(english)}">\n')
    return ''


def translation(rel: str) -> str:
    """Relative link to the same page in the other language, or to the English home page."""
    to_portuguese = {english: portuguese for portuguese, english in TRANSLATIONS.items()}
    other = to_portuguese.get(rel) or TRANSLATIONS.get(rel, 'en/index.html')
    return posixpath.relpath(other, posixpath.dirname(rel) or '.')


# --------------------------------------------------------------------------- guide

def absolutize_links(text: str, source_rel: str) -> str:
    """In a single-file guide, relative links are made to point to the repository."""
    def replace_link(m: re.Match[str]) -> str:
        target = m.group(1)
        if target.startswith(('http://', 'https://', 'mailto:', '#')):
            return m.group(0)
        path, _, anchor = target.partition('#')
        base = posixpath.dirname(source_rel)
        resolved = posixpath.normpath(posixpath.join(base, path))
        if resolved.startswith('..'):
            return m.group(0)
        if path.endswith('/'):
            url = GITHUB + '/tree/main/' + resolved.rstrip('/')
        else:
            url = GITHUB_BLOB + resolved
        if anchor:
            url = url + '#' + anchor
        return '](' + url + ')'
    return re.sub(r']\(([^)]+)\)', replace_link, text)


def guide_markdown() -> str:
    """Concatenate the essentials into a single file, with absolute links."""
    parts: list[str] = []
    header = [
        '# Raízes — guia completo',
        '',
        'Versão portátil de ficheiro único. Pode ser lida num editor de texto, impressa, ou colada numa',
        'conversa com o ChatGPT ou o Claude (em partes, porque é longa).',
        '',
        f'Repositório: {GITHUB}',
        '',
        'As ligações relativas deste guia apontam para o repositório. A versão portuguesa é a fonte de',
        'verdade.',
        '',
        '---',
        '',
    ]
    parts.append('\n'.join(header))

    order = [
        ('metodo/README.md', 'Parte I — O método'),
        ('metodo/00-como-usar.md', ''),
        ('metodo/01-entrevista.md', ''),
        ('metodo/02-territorio.md', ''),
        ('metodo/03-nomes.md', ''),
        ('metodo/04-paleografia.md', ''),
        ('metodo/05-prova.md', ''),
        ('metodo/06-diario.md', ''),
        ('metodo/07-arvore.md', ''),
        ('metodo/08-privacidade.md', ''),
        ('metodo/09-bloqueios.md', ''),
        ('metodo/10-emigrantes.md', ''),
        ('metodo/11-ilhas.md', ''),
        ('metodo/12-roteiro.md', ''),
        ('metodo/13-imigrantes.md', ''),
        ('PROTOCOLO.md', 'Parte II — Protocolo'),
        ('casos/README.md', 'Parte III — Casos'),
        ('casos/oleiros.md', ''),
        ('casos/lisboa.md', ''),
        ('casos/moncao.md', ''),
        ('casos/sinal.md', ''),
        ('casos/ilhas.md', ''),
        ('casos/emigrantes.md', ''),
        ('exemplos/transcricao.md', 'Parte IV — Exemplos'),
        ('exemplos/ler-um-assento.md', ''),
        ('exemplos/diario.md', ''),
        ('exemplos/citacao.md', ''),
    ]

    for path, title in order:
        file = ROOT / path
        if not file.exists():
            continue
        if title:
            parts.append(f'\n# {title}\n')
        text = file.read_text(encoding='utf-8')
        text = text.lstrip('\ufeff')
        text = absolutize_links(text, path)
        # The first heading is already in the part header; it is kept for reference.
        parts.append(text.rstrip() + '\n')
        parts.append('\n---\n')

    parts.append('\n# Parte V — Fontes verificadas\n')
    parts.append(sources_directory_markdown())

    parts.append('\n---\n\nEste guia foi gerado por `tools/build.py` a partir dos ficheiros do '
                  'repositório. Se encontrar um erro, a correção faz-se no ficheiro original.\n')
    return '\n'.join(parts)


def sources_directory_markdown() -> str:
    lines = [
        'Nível de leitura: `imagem` (leu-se a digitalização), `registo` (índice ou transcrição),',
        '`catálogo` (descrição arquivística), `informação` (página institucional), `bloqueado`',
        '(tentou-se e não foi possível).',
        '',
        '| id | Fonte | Região | Nível | Verificada |',
        '| --- | --- | --- | --- | --- |',
    ]
    for file in sorted((ROOT / 'fontes').glob('*.json')):
        for entry in json.loads(file.read_text(encoding='utf-8')):
            lines.append('| `{id}` | [{name}]({url}) | {region} | `{level}` | {checked} |'.format(
                id=entry['id'],
                name=entry['name'].replace('|', '/'),
                url=entry['url'],
                region=entry['region'],
                level=LEVELS.get(entry['level'], (entry['level'],))[0],
                checked=entry['checked'],
            ))
    return '\n'.join(lines) + '\n'


# --------------------------------------------------------------------------- home

def start_block() -> str:
    """The block that gets sent, read from the README.

    The site and the README say the same thing because it is the same text. A block copied by hand into
    the generator drifted at the first change, and the reader was left with two versions of different
    reliability.
    """
    text = (ROOT / 'README.md').read_text(encoding='utf-8')
    pattern = r'```\n([^\n`]+\nhttps://github\.com/TomasVSantos/genealogia-pt\n.*?)```'
    found = re.search(pattern, text, re.S)
    if not found:
        raise ValueError('README.md no longer has the fenced getting-started block')
    return found.group(1).rstrip('\n')


def thousands(characters: int) -> str:
    return f'{characters // 1000:.0f} mil'


def home(shell: str, sources: list[dict], en=False) -> str:
    if en:
        return page(shell, title='Raízes · Find Portuguese family records',
                    description='Trace your family to a Portuguese parish, find archives and keep a private research notebook.',
                    body=journey(sources, True), landing=True, depth=1, lang='en', locale='en_GB')
    return page(shell, title='Raízes · Genealogia portuguesa e arquivos de família',
                description='Procure batismos, casamentos e óbitos em Portugal. Compare documentos e guarde a pesquisa na sua Caderneta.',
                body=journey(sources, False), landing=True, depth=0)


# --------------------------------------------------------------------------- sources

def sources_page(shell: str, sources: list[dict]) -> str:
    blocks = []
    level_order = {'image': 0, 'record': 1, 'catalog': 2, 'information': 3, 'blocked': 4}
    for entry in sorted(sources, key=lambda e: (level_order.get(e['level'], 9), e['name'].lower())):
        level = entry['level']
        links = ''.join(
            f'<li><a href="{html.escape(u)}" rel="noopener">{html.escape(u)}</a></li>'
            for u in entry.get('links', [])
        )
        blocks.append(f'''
<article class="source" data-level="{level}" data-region="{html.escape(entry['region'])}">
  <h3>{html.escape(entry['name'])}</h3>
  <p class="meta"><span class="badge badge--{LEVEL_CLASS[level]}">{LEVELS[level][0]}</span>
  · {html.escape(entry['region'])} · {html.escape(CATEGORY_LABELS[entry['category']])}
  · verificada em {entry['checked']} · <code>{entry['id']}</code></p>
  <dl>
    <dt>Cobertura</dt><dd>{html.escape(entry['coverage'])}</dd>
    <dt>Como pesquisar</dt><dd>{html.escape(entry['search'])}</dd>
    <dt>Acesso</dt><dd>{html.escape(entry['access'])}</dd>
    <dt>API</dt><dd>{html.escape(entry['api'])}</dd>
    <dt>Se falhar</dt><dd>{html.escape(entry['fallback'])}</dd>
    <dt>O que se verificou</dt><dd>{html.escape(entry['evidence'])}</dd>
  </dl>
  <p class="small"><a href="{html.escape(entry['url'])}" rel="noopener">{html.escape(entry['url'])}</a></p>
  {f'<ul class="small">{links}</ul>' if links else ''}
</article>''')

    counts = {n: sum(1 for f in sources if f['level'] == n) for n in LEVELS}
    buttons = [f'<button data-filter="all" aria-pressed="true">Todas ({len(sources)})</button>']
    for level, (_, description) in LEVELS.items():
        buttons.append(f'<button data-filter="{level}" aria-pressed="false" '
                      f'title="{html.escape(description)}">{LEVELS[level][0]} ({counts[level]})</button>')

    body = f'''
<section class="wrap doc doc--wide">
  <p class="breadcrumb"><a href="../index.html">Início</a> › Fontes</p>
  <h1>Fontes</h1>
  <p>{len(sources)} entradas verificadas. Nenhuma é apenas uma ligação: cada uma diz o que cobre, como se
  pesquisa, o que impede o acesso, o que fazer quando falha, e o que se conseguiu ler na data da
  verificação.</p>

  <div class="notice"><strong>Um código 200 não prova acesso.</strong> Em dezembro de 2026, várias
  fichas do DigitArq devolveram apenas «A atualizar dados». Isso está registado como
  <code>bloqueado</code>, com data, em vez de ser escondido.</div>

  <div class="filters" role="group" aria-label="Filtrar fontes por nível de leitura">
    {''.join(buttons)}
  </div>
  <p class="small">A mostrar <span id="source-count">{len(sources)}</span> fontes.</p>

  {''.join(blocks)}

  <h2>Como acrescentar uma fonte</h2>
  <p>Escolha o ficheiro em <code>fontes/</code>, preencha todos os campos do esquema
  <code>fontes/../schemas/fonte.schema.json</code>, verifique de facto, e descreva em
  <code>evidence</code> o que viu, com nomes e datas. Se não conseguiu entrar, use
  <code>level: "blocked"</code> e o erro exato. Corra os testes antes de propor a alteração.</p>
</section>
'''
    return page(shell, title='Fontes verificadas · Raízes',
                  description=f'{len(sources)} fontes portuguesas verificadas com nível de leitura: Torre do Tombo, '
                            'DigitArq, GeneaPT, Tombo.pt, arquivos distritais, ilhas, emigração.',
                  body=body, depth=1)


# --------------------------------------------------------------------------- other pages

def start_page(shell: str, characters: int) -> str:
    body = f'''
<section class="wrap doc narrow">
  <p class="breadcrumb"><a href="../index.html">Início</a> › Começar</p>
  <h1>Começar em três minutos</h1>
  <p>Copie a mensagem e cole-a numa conversa nova no assistente que preferir. Basta uma pista sobre alguém já falecido. Deixe de fora pessoas vivas e menores.</p>
  <div class="promptbox"><button class="copy" data-copy="#starter">Copiar</button><pre id="starter">{PT}</pre></div>
  <p>Se quiser guardar notas, use a <a href="../index.html#continuar">Caderneta</a>.</p>
  <details><summary>Para assistentes com acesso ao GitHub</summary>
  <div class="promptbox"><button class="copy" data-copy="#bloco-arranque">Copiar</button>
  <pre id="bloco-arranque">{html.escape(start_block(), quote=False)}</pre></div></details>
  <p><a href="../metodo/12-roteiro.html">Roteiro da primeira hora</a> ·
  <a href="../metodo/index.html">Método</a> · <a href="../PROTOCOLO.html">Protocolo</a></p>
</section>
'''
    return page(shell, title='Começar · Raízes',
                  description='Comece a investigar a sua família portuguesa em três minutos: use a '
                            'mensagem pronta a copiar.',
                  body=body, depth=1)


def guide_page(shell: str, characters: int, source_count: int) -> str:
    body = f'''
<section class="wrap doc narrow">
  <p class="breadcrumb"><a href="../index.html">Início</a> › Guia</p>
  <h1>Guia completo, num ficheiro</h1>
  <p>Todo o método, o protocolo, os casos, os exemplos e o diretório de fontes num único ficheiro
  Markdown. Serve para ler sem rede, imprimir, guardar, ou colar numa conversa em partes.</p>

  <div class="actions">
    <a class="btn" href="genealogia-pt-guia.md" download>Descarregar o Markdown</a>
    <a class="btn btn--ghost" href="genealogia-pt-guia.html">Ler no navegador</a>
  </div>

  <h2>Para que serve</h2>
  <ul>
    <li><strong>Sem rede.</strong> Markdown abre em qualquer editor de texto, inclusive no telemóvel.</li>
    <li><strong>Sem depender de um modelo.</strong> O texto é o mesmo, seja qual for o assistente.</li>
    <li><strong>Como contexto.</strong> Pode colar secções no início de uma conversa, quando o
      assistente precisa de saber o método.</li>
  </ul>

  <h2>Como colar numa conversa</h2>
  <p>O ficheiro tem cerca de {thousands(characters)} caracteres. Cole por partes, nesta ordem, dizendo sempre o que
  está a colar:</p>
  <ol>
    <li>«Vou colar-te a parte I do método. Lê-a e confirma em duas linhas.»</li>
    <li>«Agora a parte II, o protocolo. Segue-o a partir daqui.»</li>
    <li>«Agora a parte V, as fontes. Usa só estas quando citares arquivos.»</li>
  </ol>

  <div class="notice"><strong>Um aviso honesto.</strong> Colar um guia não torna um assistente capaz de
  abrir arquivos que exigem JavaScript ou sessão. O que o guia faz é impedi-lo de inventar quando não
  consegue abrir. Essa é a parte que interessa.</div>

  <h2>O que está lá dentro</h2>
  <ul>
    <li>Parte I — O método, catorze módulos.</li>
    <li>Parte II — O protocolo, e o bloco que se manda ao assistente.</li>
    <li>Parte III — Os seis casos.</li>
    <li>Parte IV — Exemplos: transcrição, diário, citação.</li>
    <li>Parte V — Tabela das {source_count} fontes verificadas, com nível e data.</li>
  </ul>
</section>
'''
    return page(shell, title='Guia completo · Raízes',
                  description='Descarregue todo o método, protocolo, casos e fontes num único '
                            'ficheiro Markdown autónomo.',
                  body=body, depth=1)


def about_page(shell: str, sources: list[dict]) -> str:
    body = f'''
<section class="wrap doc narrow">
  <p class="breadcrumb"><a href="../index.html">Início</a> › Sobre</p>
  <h1>Sobre, crédito e licença</h1>

  <h2>O que é isto</h2>
  <p>Um método de investigação genealógica portuguesa, escrito para ser usado dentro de uma conversa
  com o ChatGPT ou o Claude. O produto não é o código: é o método verificado — o que procurar, em que
  ordem, e como não concluir o que os documentos não sustentam.</p>

  <h2>Crédito</h2>
  <p>Inspirado no <a href="https://github.com/jotage0410/genealogia-brasil">Genealogia Brasil</a>, de
  <strong>jotage0410</strong>, publicado sob licença MIT. A estrutura de trabalho — entrevistar uma
  pessoa de cada vez, separar prova de hipótese, registar o que falhou — vem de lá, e o crédito é
  dele. O texto português é escrito de novo e trata fontes portuguesas.</p>

  <h2>Licença</h2>
  <p>Código e texto sob licença MIT. Ver o ficheiro <code>LICENSE</code> no repositório. As imagens de
  arquivo citadas pertencem aos respetivos detentores e <strong>não</strong> são redistribuídas: são
  citadas e ligadas, porque as condições de reprodução variam e algumas exigem autorização.</p>

  <h2>Estado</h2>
  <p>O que está verificado tem data. O que não está, está dito. Em {sources[0]["checked"] if sources else "2026"},
  o diretório tem {len(sources)} entradas, e falta verificar os arquivos diocesanos, os destinos de
  emigração, os fundos notariais e a imprensa local — a lista de pistas está em
  <code>fontes/a-verificar.md</code>.</p>

  <h2>Como contribuir</h2>
  <p>Fontes verificadas, casos novos, traduções e revisão de paleografia são bem-vindos. Se sabe mais
  do que este documento sobre um arquivo, essa é a contribuição mais valiosa que pode dar.</p>

  <h2>Contacto</h2>
  <p>Correções e remoções: abra uma issue no <a href="{GITHUB}">repositório</a>. Um projeto de
  genealogia que não tem forma de ser corrigido não é um projeto comunitário.</p>
</section>
'''
    return page(shell, title='Sobre · Raízes',
                  description='Crédito, licença e estado do projeto Raízes.',
                  body=body, depth=1)


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8', newline='\n')


def collect_sources() -> list[dict]:
    sources: list[dict] = []
    for file in sorted((ROOT / 'fontes').glob('*.json')):
        sources.extend(json.loads(file.read_text(encoding='utf-8')))
    return sources


def build(destination: Path = DOCS) -> dict:
    shell = (ROOT / 'tools' / 'templates' / 'base.html').read_text(encoding='utf-8')
    sources = collect_sources()
    generated: list[Path] = []

    def emit(rel: str, text: str) -> None:
        path = destination / rel
        write(path, text.replace('{{absolute}}', address(rel)).replace('{{alternates}}', alternates(rel))
              .replace('{{translation}}', translation(rel)))
        generated.append(path)

    if destination.exists():
        shutil.rmtree(destination)
    destination.mkdir(parents=True)

    # Share the offline theme assets and distribute the font licenses alongside them.
    for name in ('tree.webp', 'inter.woff2', 'eb-garamond.woff2', 'inter-OFL.txt', 'eb-garamond-OFL.txt'):
        target = destination / 'assets' / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / 'tools' / 'raizes' / name, target)
        generated.append(target)

    # assets
    for name in ('style.css', 'app.js', 'finder.js', 'notebook.js', 'marca.svg', 'social.png'):
        source_path = ROOT / 'tools' / 'assets' / name
        if not source_path.exists():
            raise FileNotFoundError(f'missing asset tools/assets/{name}')
        (destination / 'assets').mkdir(parents=True, exist_ok=True)
        shutil.copy2(source_path, destination / 'assets' / name)
        generated.append(destination / 'assets' / name)

    # markdown pages, keeping the directory structure
    markdown_sources = [
        'metodo/README.md', 'metodo/en/README.md',
        'PROTOCOLO.md', 'casos/README.md', 'exemplos/README.md', 'fontes/README.md',
        'fontes/a-verificar.md', 'CONTRIBUTING.md',
        'metodo/en/00-como-usar.md', 'metodo/en/01-entrevista.md', 'metodo/en/02-territorio.md',
        'metodo/en/03-nomes.md', 'metodo/en/04-paleografia.md', 'metodo/en/05-prova.md',
        'metodo/en/06-diario.md', 'metodo/en/07-arvore.md', 'metodo/en/08-privacidade.md',
        'metodo/en/09-bloqueios.md', 'metodo/en/10-emigrantes.md', 'metodo/en/11-ilhas.md',
        'metodo/en/12-roteiro.md', 'metodo/en/13-imigrantes.md',
    ]
    markdown_sources += [f'metodo/{slug}.md' for slug, _ in MODULES]
    markdown_sources += [f'casos/{slug}.md' for slug, _, _ in CASES]
    markdown_sources += ['exemplos/transcricao.md', 'exemplos/diario.md', 'exemplos/citacao.md',
                  'exemplos/ler-um-assento.md']
    markdown_sources += ['integrations/README.md', 'integrations/mcp/README.md', 'skills/README.md',
                  'skills/genealogia-pt/SKILL.md',
                  'skills/genealogia-pt/referencias/fontes.md',
                  'skills/genealogia-pt/referencias/paleografia.md']

    for rel in dict.fromkeys(markdown_sources):
        file = ROOT / rel
        if not file.exists():
            print(f'warning: missing {rel}', file=sys.stderr)
            continue
        text = file.read_text(encoding='utf-8')
        title = title_of(text, file.stem)
        body = render(text, rel)
        depth = rel.count('/')
        if rel.startswith('metodo/en/'):
            lang, locale, subject = 'en', 'en_GB', 'Portuguese genealogy method'
        else:
            lang, locale, subject = 'pt-PT', 'pt_PT', 'método de genealogia portuguesa'
        output = rel[:-3] + '.html'
        if output.endswith('README.html'):
            output = output.replace('README.html', 'index.html')
        emit(output, page(shell, title=title + ' · Raízes',
                           description=f'{title} — {subject}.',
                           body=f'<section class="wrap doc">{body}</section>',
                           depth=depth, lang=lang, locale=locale))

    # custom pages
    guide = guide_markdown()
    emit('index.html', home(shell, sources))
    emit('comecar/index.html', start_page(shell, len(guide)))
    emit('guia/index.html', guide_page(shell, len(guide), len(sources)))
    emit('sobre/index.html', about_page(shell, sources))
    emit('fontes/index.html', sources_page(shell, sources))
    emit('en/index.html', home(shell, sources, en=True))

    emit('exemplos/demo.html', demo.render())

    # downloadable static files (schemas, data, licence)
    static_files = [
        *[(f, 'schemas/' + f.name) for f in sorted((ROOT / 'schemas').glob('*.json'))],
        *[(f, 'fontes/' + f.name) for f in sorted((ROOT / 'fontes').glob('*.json'))],
        *[(f, 'exemplos/' + f.name) for f in sorted((ROOT / 'exemplos').glob('*.json'))],
        *[(f, 'exemplos/' + f.name) for f in sorted((ROOT / 'exemplos').glob('*.ged'))],
        *[(f, 'exemplos/' + f.name) for f in sorted((ROOT / 'exemplos').glob('*.html'))],
        (ROOT / 'LICENSE', 'LICENSE'),
        (ROOT / 'tools' / 'assets' / 'nojekyll', '.nojekyll'),
    ]
    for source_path, rel in static_files:
        if not source_path.exists():
            raise FileNotFoundError(
                f'missing static file {source_path.relative_to(ROOT)}: the published site would have '
                f'a dead link to {rel}')
        destination_file = destination / rel
        destination_file.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source_path, destination_file)
        generated.append(destination_file)

    emit('404.html', page(
        shell,
        title='Página não encontrada · Raízes',
        description='Esta página não existe. Volte ao início ou procure nas fontes verificadas.',
        body='<section class="wrap doc narrow"><h1>Esta página não existe</h1>'
              '<p>Pode ter mudado de endereço, ou nunca ter existido. Nada aqui é inventado, '
              'incluindo esta página.</p>'
              '<div class="actions"><a class="btn" href="' + BASE_URL + '">Voltar ao início</a>'
              '<a class="btn btn--ghost" href="' + BASE_URL + 'fontes/">Ver as fontes</a></div>'
              '</section>',
        depth=0))

    # single-file guide
    emit('guia/genealogia-pt-guia.md', guide)
    emit('guia/genealogia-pt-guia.html',
         page(shell, title='Guia completo · Raízes',
                description='Guia completo de genealogia portuguesa num ficheiro.',
                body='<section class="wrap doc">' + render(guide, 'guia.md') + '</section>',
                depth=1))

    return {'files': len(generated), 'sources': len(sources), 'guide_chars': len(guide)}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true',
                        help='fail if docs/ does not match the generated output')
    args = parser.parse_args(argv)

    if not args.check:
        info = build()
        print(f"docs/: {info['files']} files, {info['sources']} sources, "
              f"guide with {info['guide_chars']} characters")
        return 0

    # check mode: generate into a temporary directory and compare
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        build(Path(tmp))
        temporary = Path(tmp)
        problems = []
        for file in sorted(temporary.rglob('*')):
            if file.is_dir():
                continue
            rel = file.relative_to(temporary)
            current = DOCS / rel
            if not current.exists():
                problems.append(f'missing from docs/: {rel}')
            elif current.read_bytes() != file.read_bytes():
                problems.append(f'out of date: {rel}')
        if DOCS.exists():
            for file in DOCS.rglob('*'):
                if file.is_file() and not (temporary / file.relative_to(DOCS)).exists():
                    problems.append(f'extra in docs/: {file.relative_to(DOCS)}')
    if problems:
        for p in problems[:20]:
            print(f'ERROR: {p}', file=sys.stderr)
        print('run `python tools/build.py` to regenerate', file=sys.stderr)
        return 1
    print('docs/ is up to date')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
