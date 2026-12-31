#!/usr/bin/env python3
"""Generate a family's tree as a single HTML file that opens without internet.

Usage:
    python tools/tree.py exemplos/familia.json -o exemplos/arvore.html
    python tools/tree.py minha-familia.json -o arvore.html --root P-0007
    python tools/tree.py minha-familia.json -o arvore.html --include-living

The offline file embeds the viewer and municipal outlines. No external requests are needed.

Every link and every fact carries the status the method gives it: documented
when the source was read from the image, probable when only an index or a
transcription says so, hypothesis when only the book's description or nothing does. The level
is written in the source note (`Nível: imagem`); when it is missing, it counts as a
hypothesis.

Living people are not included. Included are those with a death record, those born more than 110
years ago, and those who are the father or mother of someone born more than 110 years ago. The rest
are left out and counted in the footer. `--include-living` shows everything.
"""

from __future__ import annotations

import argparse
import base64
import calendar
import datetime as dt
import json
import math
import re
import sys
from html import escape as esc
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIVING_LIMIT = 110
GENERATIONS = 4

LEVELS = ('image', 'record', 'catalog', 'information', 'blocked')
WEIGHT = {'image': 0, 'record': 1, 'catalog': 2, 'information': 3, 'blocked': 4}
STATUS_CLASSES = {'documented': 'status--documented', 'probable': 'status--probable',
           'hypothesis': 'status--hypothesis'}
# Portuguese labels for the status values, as shown on the page.
STATUS_LABELS = {'documented': 'documentado', 'probable': 'provável', 'hypothesis': 'hipótese'}
# Level words as written in Portuguese source notes ("Nível: registo"), as regex fragments.
NOTE_LEVELS = {'image': 'imagem', 'record': 'registo', 'catalog': 'cat[áa]logo',
               'information': 'informa[çc][ãa]o', 'blocked': 'bloqueado'}
# Portuguese level labels shown on the cards.
LEVEL_LABELS = {'image': 'imagem', 'record': 'registo', 'catalog': 'catálogo',
                'information': 'informação', 'blocked': 'bloqueado'}

RE_LEVEL = re.compile(
    r'n[íi]vel\s*:?\s*\**\s*(imagem|registo|cat[áa]logo|informa[çc][ãa]o|bloqueado)', re.I)
RE_URL = re.compile(r'https?://[^\s<>)\]]+')
RE_DATE = re.compile(r'(?P<dia>\d{1,2})[/-](?P<mes>\d{1,2})[/-](?P<ano>\d{4})')
RE_ISO = re.compile(r'(?P<ano>\d{4})-(?P<mes>\d{2})-(?P<dia>\d{2})')
RE_RANGE = re.compile(r'(?P<de>\d{4})\s*[–-]\s*(?P<ate>\d{4})')
RE_YEAR = re.compile(r'(?P<ano>\d{4})')
MONTHS = ('janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho', 'julho',
         'agosto', 'setembro', 'outubro', 'novembro', 'dezembro')
QUALIFIERS = {'exact': '', 'approximate': 'cerca de ', 'before': 'antes de ',
                  'after': 'depois de ', 'range': ''}


def read_date(text: str, qualifier: str = 'exact') -> tuple[int | None, int | None, str]:
    """Return (first year, last year, readable text) of a schema date."""
    text = (text or '').strip()
    if not text:
        return None, None, ''
    prefix = QUALIFIERS.get(qualifier, '')
    match = RE_RANGE.fullmatch(text)
    if match:
        return int(match['de']), int(match['ate']), f"{match['de']}–{match['ate']}"
    match = RE_DATE.fullmatch(text) or RE_ISO.fullmatch(text)
    if match:
        year, month, day = int(match['ano']), int(match['mes']), int(match['dia'])
        if 1 <= month <= 12:
            return year, year, f'{prefix}{day:02d}/{month:02d}/{year}'
        return year, year, f'{prefix}{year}'
    match = RE_YEAR.fullmatch(text)
    if match:
        year = int(match['ano'])
        return year, year, f'{prefix}{year}'
    return None, None, f'{prefix}{text}'


def impossible_date(text: str) -> bool:
    """A day that is not in the calendar, or a range that ends before it starts."""
    text = (text or '').strip()
    match = RE_RANGE.fullmatch(text)
    if match:
        return int(match['de']) > int(match['ate'])
    match = RE_DATE.fullmatch(text) or RE_ISO.fullmatch(text)
    if not match:
        return False
    year, month, day = int(match['ano']), int(match['mes']), int(match['dia'])
    # Until 1582 leap years are those of the Julian calendar.
    leap = calendar.isleap(year) or (year <= 1582 and year % 4 == 0)
    return not (1 <= month <= 12
                and 1 <= day <= (29 if month == 2 and leap else calendar.mdays[month]))


def event(person: dict, types: tuple[str, ...]) -> dict | None:
    """The first event of these types, or the first with a date if there is one."""
    found = [current for current in person.get('events', []) if current.get('type') in types]
    return next((current for current in found if current.get('date')), found[0] if found else None)


def years(person: dict, types: tuple[str, ...]) -> tuple[int | None, int | None]:
    found = event(person, types)
    if not found or not found.get('date'):
        return None, None
    first, last, _ = read_date(found['date'], found.get('qualifier', 'exact'))
    return first, last


def born_before_limit(person: dict, today: dt.date) -> bool:
    _, last = years(person, ('birth', 'baptism'))
    return last is not None and today.year - last >= LIVING_LIMIT


def deceased(person: dict, family: dict, today: dt.date) -> bool:
    """Death record read, or old birth, or father/mother of someone born more than 110 years ago."""
    death_event = event(person, ('death', 'burial'))
    if death_event and death_event.get('date'):
        return True
    if born_before_limit(person, today):
        return True
    return any(born_before_limit(family['people'][child], today)
               for child in family['children'].get(person['id'], ()))


def source_level(source: dict | None) -> str | None:
    if not source:
        return None
    match = RE_LEVEL.search(source.get('note', ''))
    if not match:
        return None
    word = match.group(1).lower()
    for level, label in NOTE_LEVELS.items():
        if re.fullmatch(label, word):
            return level
    return None


def status(person: dict, sources: dict) -> str:
    best = len(LEVELS)
    for fact in person.get('events', []):
        level = source_level(sources.get(fact.get('source')))
        if level in WEIGHT:
            best = min(best, WEIGHT[level])
    if best == 0:
        return 'documented'
    return 'probable' if best == 1 else 'hypothesis'


def note_url(source: dict | None) -> str:
    match = RE_URL.search((source or {}).get('note', ''))
    return match.group().rstrip('.,;') if match else ''


def validate(data: dict) -> list[str]:
    """Problems that prevent generating an honest tree."""
    problems: list[str] = []
    people = data.get('people') or []
    if not people:
        problems.append('no people')
    ids = [p.get('id') for p in people]
    for identifier in ids:
        if not re.fullmatch(r'P-\d{4}', identifier or ''):
            problems.append(f'invalid person identifier: {identifier!r}')
    if len(set(ids)) != len(ids):
        problems.append('duplicate person identifiers')
    known = set(ids)
    for family in data.get('families') or []:
        for key in ('husband_id', 'wife_id'):
            reference = family.get(key)
            if reference and reference not in known:
                problems.append(f"{family.get('id')}: {key} points to {reference}, which does not exist")
        for child in family.get('children') or []:
            if child not in known:
                problems.append(f"{family.get('id')}: child {child} does not exist")
    for owner in [*people, *(data.get('families') or [])]:
        for fact in [*(owner.get('events') or []), owner.get('marriage') or {}]:
            if impossible_date(fact.get('date', '')):
                problems.append(f"{owner.get('id')}: impossible date {fact['date']}")
    sources = {source.get('id') for source in data.get('sources') or []}
    for person in people:
        for fact in person.get('events') or []:
            if fact.get('source') and fact['source'] not in sources:
                problems.append(f"{person.get('id')}: the fact cites source {fact['source']}, which is not in the file")
    for family in data.get('families') or []:
        source = (family.get('marriage') or {}).get('source')
        if source and source not in sources:
            problems.append(f"{family.get('id')}: the marriage cites source {source}, which is not in the file")
    return problems


def model(data: dict) -> dict:
    """Relationship indexes, so they are not recomputed in every view."""
    family = {'people': {p['id']: p for p in data['people']},
               'sources': {f['id']: f for f in data.get('sources') or []},
               'father': {}, 'mother': {}, 'children': {}, 'spouses': {}, 'siblings': {}}
    for union in data.get('families') or []:
        if union.get('husband_id') and union.get('wife_id'):
            family['spouses'].setdefault(union['husband_id'], []).append(union['wife_id'])
            family['spouses'].setdefault(union['wife_id'], []).append(union['husband_id'])
        children = list(union.get('children') or [])
        for parent_id in (union.get('husband_id'), union.get('wife_id')):
            if parent_id:
                family['children'].setdefault(parent_id, []).extend(children)
        for child in children:
            if union.get('husband_id'):
                family['father'][child] = union['husband_id']
            if union.get('wife_id'):
                family['mother'][child] = union['wife_id']
            family['siblings'][child] = [other for other in children if other != child]
    for key in ('children', 'siblings', 'spouses'):
        for person, items_ in family[key].items():
            family[key][person] = list(dict.fromkeys(items_))
    return family


def add_marriages(family: dict, unions: list[dict], show: list[str]) -> None:
    """Give both spouses the marriage recorded in their family, before death and burial.

    If one of them is left out for possibly being alive, the marriage is left out too.
    """
    for union in unions:
        couple = [pid for pid in (union.get('husband_id'), union.get('wife_id')) if pid]
        if not union.get('marriage') or any(pid not in show for pid in couple):
            continue
        marriage = {'type': 'marriage', **union['marriage']}
        for pid in couple:
            events = list(family['people'][pid].get('events', []))
            position = next((i for i, fact in enumerate(events)
                             if fact.get('type') in ('death', 'burial')), len(events))
            events.insert(position, marriage)
            family['people'][pid] = {**family['people'][pid], 'events': events}


def visible(family: dict, today: dt.date, include_living: bool = False) -> tuple[list[str], int]:
    """The people who may appear, in identifier order, and how many were left out."""
    kept = []
    for identifier in sorted(family['people']):
        person = family['people'][identifier]
        if include_living or deceased(person, family, today):
            kept.append(identifier)
    return kept, len(family['people']) - len(kept)


def ancestors(family: dict, root: str, generations: int = GENERATIONS) -> dict[int, str]:
    """Ahnentafel numbering: 1 is the root, the father is 2n, the mother 2n+1."""
    slots = {1: root}
    for generation in range(1, generations + 1):
        for slot in range(2 ** generation, 2 ** (generation + 1)):
            child = slots.get(slot // 2)
            if not child:
                continue
            father = family['father'].get(child) if slot % 2 == 0 else family['mother'].get(child)
            if father:
                slots[slot] = father
    return slots


def choose_root(family: dict, show: list[str], requested: str | None) -> str:
    if requested:
        return requested
    order = {identifier: position for position, identifier in enumerate(show)}
    return min(show, key=lambda pid: (-len(ancestors(family, pid)), order[pid]))


def name(person: dict) -> str:
    """Full name. The surname may also be written in the name, as in the GEDCOM generator."""
    full, surname = person.get('name') or '', person.get('surname') or ''
    if full.endswith(f' {surname}'):
        return full
    return ' '.join(part for part in (full, surname) if part)


# --------------------------------------------------------------------------- fan

def _point(angle: float, radius: float, center_x: float, center_y: float) -> str:
    return f'{center_x + radius * math.cos(angle):.1f} {center_y + radius * math.sin(angle):.1f}'


def _slice(inner: float, outer: float, a0: float, a1: float,
           center_x: float, center_y: float) -> str:
    wide = 1 if (a1 - a0) > math.pi + 1e-9 else 0
    return ('M ' + _point(a0, inner, center_x, center_y)
            + ' L ' + _point(a0, outer, center_x, center_y)
            + f' A {outer:.1f} {outer:.1f} 0 {wide} 1 {_point(a1, outer, center_x, center_y)}'
            + ' L ' + _point(a1, inner, center_x, center_y)
            + f' A {inner:.1f} {inner:.1f} 0 {wide} 0 ' + _point(a0, inner, center_x, center_y)
            + ' Z')


def _branch(slot: int, generation: int) -> str:
    """One side, one colour: the left half of the fan is the father, the right is the mother."""
    if generation == 0:
        return 'branch-0'
    return 'branch-0' if (slot - 2 ** generation) * 2 < 2 ** generation else 'branch-1'


def fan_label(full_name: str, x: float, y: float, limit: int) -> str:
    """Keep the full name in the SVG title and fit two lines inside the sector."""
    words = full_name.split()
    lines = [words[0], words[-1]] if len(words) > 1 else [full_name]
    parts = []
    for index, line in enumerate(lines):
        label = line if len(line) <= limit else line[:limit - 1] + '…'
        offset = (index - (len(lines) - 1) / 2) * 13
        parts.append(f'<text x="{x:.1f}" y="{y + offset:.1f}">{esc(label)}</text>')
    return ''.join(parts)


def fan(family: dict, root: str, show: list[str], width: int = 780, generations: int = GENERATIONS) -> str:
    """The fan of ancestors, in SVG generated here: no borrowed chart.

    The line of a slice says what is known about the link to the child one
    generation below, not about the person's record: it is the child's entry that names them as
    father or mother, and it is that entry that has to be read.
    """
    slots = ancestors(family, root, generations)
    radius0, step = 54.0, 64.0
    center_x, center_y = width / 2, 356.0
    depth = max(slot.bit_length() - 1 for slot, pid in slots.items() if pid in show)
    extent = radius0 + step * max(1, depth) + 10
    pieces = [f'<svg class="fan" viewBox="{center_x - extent} {center_y - extent} '
              f'{extent * 2} {extent + radius0 + 10}" role="group" aria-label="Leque dos ascendentes">']
    for slot in sorted(slots):
        generation = slot.bit_length() - 1
        if generation == 0:
            continue
        person = family['people'][slots[slot]]
        if person['id'] not in show:
            continue
        wide = 2 ** generation
        a0 = math.pi + math.pi * (slot - wide) / wide
        a1 = math.pi + math.pi * (slot - wide + 1) / wide
        inner = radius0 + step * (generation - 1)
        outer = radius0 + step * generation
        link = status(family['people'][slots[slot // 2]], family['sources'])
        pieces.append(
            f'<a href="#{esc(person["id"])}"><path class="slice {link} {_branch(slot, generation)}" '
            f'd="{_slice(inner, outer, a0, a1, center_x, center_y)}">'
            f'<title>{esc(name(person))} — ligação {STATUS_LABELS[link]}</title></path>')
        angle = (a0 + a1) / 2
        radius = (inner + outer) / 2
        x, y = center_x + radius * math.cos(angle), center_y + radius * math.sin(angle)
        if generation >= 4:
            rotation = math.degrees(angle) - (180 if angle < 1.5 * math.pi else 360)
            pieces.append(f'<g transform="translate({x:.1f} {y:.1f}) rotate({rotation:.1f})">')
            label = person['name'].split()[0] if generation >= 5 else name(person)
            pieces.append(fan_label(label, 0, 0, 7))
            pieces.append('</g>')
        else:
            pieces.append(fan_label(name(person), x, y, 7))
        pieces.append('</a>')

    person = family['people'][root]
    card = status(person, family['sources'])
    pieces.append(f'<a href="#{esc(root)}"><circle class="root branch-0 {card}" cx="{center_x:.1f}" '
                 f'cy="{center_y:.1f}" r="{radius0:.1f}"><title>{esc(name(person))} — '
                 f'ficha {STATUS_LABELS[card]}</title></circle>')
    pieces.append(fan_label(name(person), center_x, center_y, 11))
    pieces.append('</a></svg>')
    return '\n'.join(pieces)


LEGEND_STATUSES = (
    ('documented', 'linha cheia', 'o assento foi lido na imagem.'),
    ('probable', 'linha tracejada', 'só um índice ou uma transcrição o diz.'),
    ('hypothesis', 'linha pontilhada', 'só a descrição do livro, ou nada.'),
)


def legend() -> str:
    lines = ''.join(
        f'<li><span class="sample {status_}"></span><b>{STATUS_LABELS[status_]}</b>: {label} — {text}</li>'
        for status_, label, text in LEGEND_STATUSES)
    branches = ''.join(
        f'<li><span class="sample branch-{index}"></span>{label}</li>'
        for index, label in enumerate(('lado do pai', 'lado da mãe')))
    return (f'<div class="legend"><h3>Como ler as linhas</h3><ul>{lines}</ul>'
            f'<h3>Como ler as cores</h3><ul class="branches">{branches}</ul>'
            '<p class="small">Uma cor por ramo; a linha diz o que se sabe. Um leque bonito '
            'que esconda a diferença entre um batismo e um boato de família é um defeito.</p></div>')


# --------------------------------------------------------------------------- cards

def _fact(family: dict, fact: dict) -> str:
    source = family['sources'].get(fact.get('source'))
    level = source_level(source)
    _, _, date_text = read_date(fact.get('date', ''), fact.get('qualifier', 'exact'))
    citation = esc((source or {}).get('title') or 'sem fonte')
    if fact.get('page'):
        citation += f"<br>{esc(fact['page'])}"
    fact_status = esc(LEVEL_LABELS[level] if level else 'sem nível')
    link = note_url(source)
    if link:
        citation += (f'<br><a class="source-link" href="{esc(link)}">'
                    f'{esc(link.split("//")[-1][:46])}</a>')
    return (f'<tr><th>{esc(EVENT_LABELS.get(fact.get("type", ""), fact.get("type", "")).capitalize())}</th>'
            f'<td>{esc(date_text) or "sem data"}</td>'
            f'<td>{esc(fact.get("place", "")) or "sem lugar"}</td>'
            f'<td class="citation">{citation}<br><span class="level">{fact_status}</span></td></tr>')


def _relatives(family: dict, show: list[str], key: str, person_id: str, label: str) -> str:
    targets = family[key].get(person_id) or []      # father and mother are single values; the rest are lists
    if isinstance(targets, str):
        targets = [targets]
    names = [family['people'][other] for other in targets if other in show]
    if not names:
        return ''
    items = ''.join(f'<li><a href="#{esc(other["id"])}">{esc(name(other))}</a></li>' for other in names)
    return f'<div class="relatives"><h4>{label}</h4><ul>{items}</ul></div>'


NO_RELATIVES = '<p class="empty">Sem parentes neste ficheiro.</p>'
SEXES = {'M': 'homem', 'F': 'mulher', 'U': 'sexo não indicado'}
# Event types stored in the family JSON, with the Portuguese label shown on the card.
EVENT_LABELS = {'birth': 'nascimento', 'baptism': 'batismo', 'marriage': 'casamento',
                'death': 'óbito', 'burial': 'sepultura', 'exposure': 'exposição', 'other': 'outro'}


def cards(family: dict, show: list[str]) -> str:
    pieces = []
    for person_id in show:
        person = family['people'][person_id]
        person_status = status(person, family['sources'])
        facts = ''.join(_fact(family, fact) for fact in person.get('events', []))
        table = (f'<table class="facts"><caption>Factos</caption><thead><tr><th>Acto</th>'
                  f'<th>Data</th><th>Lugar</th><th>Citação e nível</th></tr></thead>'
                  f'<tbody>{facts}</tbody></table>' if facts
                  else '<p class="empty">Sem factos documentados. É uma ficha sem prova.</p>')
        relatives_html = ''.join((
            _relatives(family, show, 'father', person_id, 'Pai'),
            _relatives(family, show, 'mother', person_id, 'Mãe'),
            _relatives(family, show, 'spouses', person_id, 'Cônjuge'),
            _relatives(family, show, 'children', person_id, 'Filhos'),
            _relatives(family, show, 'siblings', person_id, 'Irmãos'))
        ) or NO_RELATIVES
        pieces.append(
            f'<article class="card" id="{esc(person_id)}">'
            f'<h3>{esc(name(person))} <span class="status {STATUS_CLASSES[person_status]}">'
            f'{STATUS_LABELS[person_status]}</span></h3>'
            f'<p class="small">{esc(person_id)} · {esc(SEXES.get(person.get("sex"), "sexo não indicado"))}</p>'
            f'{table}<div class="relatives-row">{relatives_html}</div></article>')
    return '\n'.join(pieces)


# --------------------------------------------------------------------------- timeline

def last_year(person: dict) -> int | None:
    """The last year in which there is a document about this person."""
    known_years = [read_date(fact.get('date', ''), fact.get('qualifier', 'exact'))[1]
                       for fact in person.get('events', [])]
    return max((year for year in known_years if year), default=None)


def timeline(family: dict, show: list[str]) -> tuple[str, str]:
    """Return (html of the list of lives, html of the year control).

    The bar of someone with no known death ends at the last year in which there is a
    document: a bar running to the end of the axis would say the person was living there.
    """
    births = [years(family['people'][pid], ('birth', 'baptism'))[0] for pid in show]
    ends = [last_year(family['people'][pid]) for pid in show]
    with_date = [year for year in births if year]
    if not with_date:
        return '<p class="empty">Nenhuma pessoa desta árvore tem data de nascimento.</p>', ''
    start = min(with_date) - 2
    end = max(year for year in ends if year) + 2
    wide = max(1, end - start)

    lines, undated = [], []
    for person_id in show:
        person = family['people'][person_id]
        first, _ = years(person, ('birth', 'baptism'))
        _, death = years(person, ('death', 'burial'))
        if not first:
            undated.append(f'<li><a href="#{esc(person_id)}">{esc(name(person))}</a></li>')
            continue
        left = (first - start) / wide * 100
        right = ((death or last_year(person) or first) - start) / wide * 100
        width = max(0.6, right - left)
        person_status = status(person, family['sources'])
        lines.append(
            f'<li class="life {person_status}" data-birth="{first}" '
            f'data-death="{death or ""}" data-name="{esc(name(person))}">'
            f'<a class="who" href="#{esc(person_id)}">{esc(name(person))}</a>'
            f'<span class="bar bar--{person_status}"><span style="left:{left:.2f}%;'
            f'width:{width:.2f}%"></span></span>'
            f'<span class="dates">{first}–{death or "?"}</span></li>')

    control = (f'<div class="control"><label for="year">Ano</label>'
                f'<input type="range" id="year" min="{start}" max="{end}" value="{max(with_date)}" '
                f'step="1"><output id="year-output">{max(with_date)}</output>'
                '<p id="who-lived" class="small"></p></div>')
    items_ = f'<ol class="lives">{"".join(lines)}</ol>'
    if undated:
        items_ += ('<h3>Sem datas conhecidas</h3><p class="small">Não aparecem no '
                  f'controlo do ano porque não se sabe quando viveram.</p><ul>{"".join(undated)}</ul>')
    return items_, control


# --------------------------------------------------------------------------- page

THEME = ROOT / 'tools' / 'raizes'


def stylesheet() -> str:
    """Embed the theme, including both font licenses, in each offline export."""
    css = (THEME / 'theme.css').read_text(encoding='utf-8')
    for file, family, weights in [('inter', 'Inter', '100 900'), ('eb-garamond', 'EB Garamond', '400 800')]:
        license_text = (THEME / f'{file}-OFL.txt').read_text(encoding='utf-8')
        font = base64.b64encode((THEME / f'{file}.woff2').read_bytes()).decode('ascii')
        css += (f'/* {license_text} */\n@font-face{{font-family:"{family}";font-weight:{weights};'
                f'src:url(data:font/woff2;base64,{font}) format("woff2")}}\n')
    image = base64.b64encode((THEME / 'tree.webp').read_bytes()).decode('ascii')
    return css + f'.engraving{{background-image:url(data:image/webp;base64,{image})}}'


JS = """
const links = [...document.querySelectorAll('nav.views a')];
const views = [...document.querySelectorAll('main > section')];
function navigate() {
  const target = document.getElementById(location.hash.slice(1));
  const view = target?.closest('main > section') || views[0];
  views.forEach(section => { section.hidden = section !== view; });
  links.forEach(link => {
    if (link.hash === '#' + view.id) link.setAttribute('aria-current', 'page');
    else link.removeAttribute('aria-current');
  });
  if (!location.hash && document.activeElement === document.body) return;
  const card = target?.closest('article');
  const focus = card || view.querySelector('h1, h2');
  focus.tabIndex = -1;
  focus.focus({preventScroll: true});
  if (card) card.scrollIntoView();
  else window.scrollTo(0, 0);
}
window.addEventListener('hashchange', navigate);
navigate();
const year = document.getElementById('year');
if (year) {
  const lives = [...document.querySelectorAll('.life')];
  const output = document.getElementById('year-output');
  const who = document.getElementById('who-lived');
  const joinNames = (names) => names.join(', ');
  const update = () => {
    const value = Number(year.value);
    const certain = [];
    const noDeath = [];
    lives.forEach(row => {
      const bornYear = Number(row.dataset.birth);
      const diedYear = Number(row.dataset.death) || 0;
      const born = bornYear <= value;
      row.classList.toggle('living', born && (!diedYear || value <= diedYear));
      if (!born) return;
      if (diedYear && value <= diedYear) certain.push(row.dataset.name);
      if (!diedYear) noDeath.push(row.dataset.name);
    });
    output.textContent = String(value);
    const parts = [];
    if (certain.length) parts.push(`vivia${certain.length > 1 ? 'm' : ''} ${joinNames(certain)}`);
    if (noDeath.length) {
      parts.push(`já tinha${noDeath.length > 1 ? 'm' : ''} nascido, sem óbito conhecido, `
        + joinNames(noDeath));
    }
    who.textContent = parts.length
      ? `Em ${value}: ${parts.join('. ')}.`
      : `Em ${value} nenhuma das pessoas com data conhecida tinha nascido.`;
  };
  year.addEventListener('input', update);
  update();
}
"""


def pedigree(family, show, root):
    nodes = []
    for pid in show:
        person = family['people'][pid]
        parents = [family[key].get(pid) for key in ('father', 'mother')]
        dates = []
        for kind in ('birth', 'death'):
            fact = event(person, (kind,)) or {}
            first, last, text = read_date(fact.get('date', ''), fact.get('qualifier', 'exact'))
            dates.append(str(first) if first and first == last and fact.get('qualifier', 'exact') == 'exact'
                         else text or '?')
        label = ' – '.join(dates)
        nodes.append(f'<a href="#{esc(pid)}" data-parents="{esc(" ".join(p if p in show else "" for p in parents))}">'
                     f'{esc(name(person))}<small>{esc(label)}</small></a>')
    return f"""<section id="tree" hidden>
<div class="tree-tools"><h2>Árvore</h2>
<select aria-label="Pessoa de partida" id="origin">
{''.join(f'<option value="{esc(pid)}"{" selected" if pid == root else ""}>{esc(name(family["people"][pid]))} · {esc(pid)}</option>' for pid in show)}
</select>
<button id="less" aria-label="Reduzir">−</button><button id="fit">Ver tudo</button>
<button id="more" aria-label="Ampliar">+</button></div>
<div class="canvas" tabindex="0"><div class="branches"><svg aria-hidden="true"></svg>{''.join(nodes)}</div></div>
</section>"""


def birth_map(family, show):
    """Use only the explicit country at the end of a birthplace."""
    world = json.loads((THEME / 'world.json').read_text(encoding='utf-8'))
    names = {label.casefold(): row[0] for row in world for label in row[:2]}
    groups, portuguese = {}, []
    for pid in show:
        person = family['people'][pid]
        birth = event(person, ('birth',)) or {}
        place = birth.get('place', '')
        country = names.get(place.split(',')[-1].strip().casefold(), 'Sem país identificado')
        if country == 'Portugal':
            portuguese.append(pid)
        date = read_date(birth.get('date', ''), birth.get('qualifier', 'exact'))[2]
        detail = ' · '.join(item for item in (date, place) if item)
        groups.setdefault(country, []).append(
            f'<a href="#{esc(pid)}">{esc(name(person))}<small>{esc(detail)}</small></a>')
    places = sorted(groups, key=lambda town: -len(groups[town]))
    layers, pins, rows = [], [], []
    for country, _, x, y, path in world:
        attr = ''
        if country in groups:
            i = places.index(country)
            attr = f' data-region="{i}"'
            pins.append(f'<button data-town="{i}" aria-label="{esc(country)}" '
                        f'style="left:{x/14.4:.3f}%;top:{y/7.2:.3f}%">{len(groups[country])}'
                        f'<span>{esc(country)}</span></button>')
        layers.append(f'<path{attr} d="{path}"/>')
    for country in places:
        rows.append(f'<details><summary>{esc(country)} <b>{len(groups[country])}</b></summary>'
                    f'{"".join(groups[country])}</details>')
    local = municipalities(family, portuguese) if portuguese else ''
    switch = '<button id="scope">Concelhos de Portugal</button>' if local else ''
    return f"""<section id="map" hidden><div class="tree-tools"><h2>Onde nasceram</h2>{switch}</div>
<div class="atlas"><aside>{''.join(rows)}</aside>
<div><div class="terrain world"><svg viewBox="0 0 1440 720">{''.join(layers)}</svg>{''.join(pins)}</div>
<small>Países atuais · Natural Earth · os números indicam pessoas</small></div></div>{local}</section>"""


# Lagoa and Calheta are each the name of two municipalities. The district or region written after
# the name tells them apart: 0 is the Azores, 1 is Madeira, 2 is the mainland, from west to east.
REGIONS = {'acores': 0, 'angra do heroismo': 0, 'horta': 0, 'ponta delgada': 0,
           'madeira': 1, 'funchal': 1, 'faro': 2}


def municipalities(family, show):
    """Match only named municipalities, never infer a birth from a baptism."""
    import unicodedata

    def key(text):
        return unicodedata.normalize('NFD', text.casefold()).encode('ascii', 'ignore').decode()

    areas = json.loads((THEME / 'municipalities.json').read_text(encoding='utf-8'))
    index = {}
    for number, area in enumerate(areas):
        index.setdefault(key(area[0]), []).append(number)
    groups, names, unknown = {}, {}, []
    for pid in show:
        person = family['people'][pid]
        birth = event(person, ('birth',)) or {}
        place = birth.get('place', '')
        parts = [part.strip() for part in place.split(',')]
        town = (parts[-3] if len(parts) >= 3 and parts[-1] == 'Portugal' else '')
        matches = index.get(key(town), [])
        label = town
        if len(matches) > 1:
            label = f'{town}, {parts[-2]}'
            matches = [number for number in matches
                       if (areas[number][1][0] > 8000) + (areas[number][1][0] > 14000)
                       == REGIONS.get(key(parts[-2]))]
        date = read_date(birth.get('date', ''), birth.get('qualifier', 'exact'))[2]
        link = f'<a href="#{esc(pid)}">{esc(name(person))}<small>{esc(date)}</small></a>'
        if len(matches) == 1:
            names.setdefault(matches[0], label)
            groups.setdefault(matches[0], []).append(link)
        else:
            unknown.append(link)
    places = sorted(groups, key=lambda town: -len(groups[town]))
    layers, pins, rows = [], [], []
    if places:
        points = [areas[number][1] for number in places]
        xs, ys = zip(*points)
        span = max(50, max(xs)-min(xs), (max(ys)-min(ys))*1.35) * 1.65
        x, y = (min(xs)+max(xs)-span)/2, (min(ys)+max(ys)-span/1.35)/2
        for number, (_, _, rings) in enumerate(areas):
            for ring in rings:
                if not any(x-30 <= a <= x+span+30 and y-30 <= b <= y+span/1.35+30 for a,b in ring):
                    continue
                path = 'M' + ' '.join(f'{a},{b}' for a,b in ring) + 'Z'
                attr = f' data-region="{places.index(number)}"' if number in groups else ''
                layers.append(f'<path{attr} d="{path}"/>')
        for i, (a,b) in enumerate(points):
            pins.append(f'<button data-town="{i}" aria-label="{esc(names[places[i]])}" '
                        f'style="left:{100*(a-x)/span:.2f}%;top:{135*(b-y)/span:.2f}%">'
                        f'{len(groups[places[i]])}<span>{esc(names[places[i]])}</span></button>')
        chart = f'<svg viewBox="{x} {y} {span} {span/1.35}">{"".join(layers)}</svg>'
    else:
        chart = '<p>Sem concelhos identificados.</p>'
    if unknown:
        places.append(None)
        names[None], groups[None] = 'Sem concelho identificado', unknown
    for town in places:
        rows.append(f'<details><summary>{esc(names[town])} <b>{len(groups[town])}</b></summary>'
                    f'{"".join(groups[town])}</details>')
    return f"""<div class="atlas" hidden><aside>{''.join(rows)}</aside>
<div><div class="terrain">{chart}{''.join(pins)}</div>
<small>Concelhos de Portugal · limites aproximados de 2020 · geoBoundaries (CC0)</small></div></div>"""


def page(title: str, body: str, footer: str, fictional: bool = False) -> str:
    icons = {
        'home': 'M3 10 12 3l9 7v11h-7v-7h-4v7H3Z',
        'tree': 'M4 5h5v4H4zM15 5h5v4h-5zM6 9v4h12V9M12 13v4M9 17h6v4H9z',
        'map': 'M3 5l6-2 6 2 6-2v16l-6 2-6-2-6 2zM9 3v16M15 5v16',
        'fan': 'M12 5v5M5 15v-5h14v5M9 2h6v4H9zM2 15h6v6H2zM16 15h6v6h-6z',
        'cards': 'M3 4h18v16H3zM7 9h10M7 14h6',
        'timeline': 'M2 12h20M6 8v8M12 5v14M18 9v6',
    }
    navigation = ''.join(
        f'<a href="#{key}"><svg width="17" height="17" viewBox="0 0 24 24" fill="none" '
        f'stroke="currentColor" stroke-width="1.7" stroke-linejoin="round" aria-hidden="true">'
        f'<path d="{icons[key]}"/></svg>{label}</a>'
        for key, label in [('home', 'Início'), ('fan', 'Leque'), ('tree', 'Árvore'), ('map', 'Mapa'), ('cards', 'Fichas'), ('timeline', 'Cronologia')]
    )
    demo_style = '''
.fan { max-height: 65dvh; max-width: 100% }
.legend { margin-top: 6rem }
@media (max-width: 420px) {
  header { gap: 4px }
  header small { font-size: 11px }
  header a:last-child { padding: 6px; font-size: 12px }
}
''' if fictional else ''
    return f"""<!doctype html>
<html lang="pt-PT">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="{esc(title)}: árvore de ficheiro único, gerada por tools/tree.py, que abre sem internet.">
<title>{esc(title)}</title>
<style>{stylesheet()}{demo_style}</style>
<noscript><style>main section[hidden] {{ display: block }}</style></noscript>
</head>
<body>
<header>
<a href="#home" class="brand"><svg viewBox="0 0 42 46" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
<path d="M21 43C21 32 19 24 22 5M21 34Q8 31 4 22M21 25Q32 21 37 10M20 21L8 9M21 38Q30 34 36 25"/>
<path fill="currentColor" d="M22 14Q16 7 24 0Q28 9 22 14M15 16Q6 16 5 5Q15 7 15 16M28 20Q27 10 39 7Q38 16 28 20M14 31Q4 32 1 19Q11 20 14 31M27 36Q28 26 39 22Q39 34 27 36"/>
</svg>Raízes</a>{'<small>Família fictícia</small>' if fictional else ''}
<a href="#cards">Ver pessoas</a>
</header>
<nav class="views" aria-label="Vistas da árvore">
{navigation}
</nav>
<main>
{body}
</main>
<footer>
{footer}
</footer>
<dialog aria-label="Ficha individual">{'<small>Família fictícia</small>' if fictional else ''}<button id="dismiss">Fechar ×</button><div></div></dialog>
<script>{JS}{(THEME / 'explore.js').read_text(encoding='utf-8')}</script>
</body>
</html>
"""


def generate(data: dict, today: dt.date, root: str | None = None,
          include_living: bool = False, *, fictional: bool = False) -> str:
    family = model(data)
    show, omitted = visible(family, today, include_living)
    if not show:
        raise SystemExit('No person can be shown: all are without a death record and younger than '
                         f'{LIVING_LIMIT} years. Use --include-living to see them.')
    if root is not None and root not in family['people']:
        raise SystemExit(f'{root} does not exist in the file.')
    chosen_root = choose_root(family, show, root)
    if chosen_root not in show:
        raise SystemExit(f'{chosen_root}: that root was requested, but the person is living or not in the file.')

    add_marriages(family, data.get('families') or [], show)
    lives_list, control = timeline(family, show)
    title = data.get('title', '').split(':')[0].strip()[:90] or 'A história da nossa família'
    # A marriage is on two cards and counts once.
    facts = list({id(fact): fact for pid in show
                  for fact in family['people'][pid].get('events', [])}.values())
    places = {fact['place'] for fact in facts if fact.get('place')}
    sources = {fact['source'] for fact in facts if fact.get('source') in family['sources']}
    body = f"""<section id="home">
<div class="cover">
<div>
<h1>Raízes</h1>
<p>{esc(title)}</p>
<div class="actions">
<a href="#fan" class="primary">Explorar a árvore <span aria-hidden="true">→</span></a>
<a href="#timeline">Ver a cronologia</a>
</div>
</div>
<div class="engraving" aria-hidden="true"></div>
</div>
<dl class="totals">
<div><dt>Pessoas</dt><dd>{len(show)}</dd></div>
<div><dt>Factos</dt><dd>{len(facts)}</dd></div>
<div><dt>Lugares</dt><dd>{len(places)}</dd></div>
<div><dt>Fontes citadas</dt><dd>{len(sources)}</dd></div>
</dl>
</section>
<section id="fan" hidden>
<h2>Leque dos ascendentes de {esc(name(family['people'][chosen_root]))}</h2>
{fan(family, chosen_root, show, generations=6 if fictional else GENERATIONS)}
{legend()}
</section>
{pedigree(family, show, chosen_root)}
{birth_map(family, show)}
<section id="cards" hidden>
<h2>Fichas</h2>
<p class="small">Cada facto com a sua citação e o nível que se alcançou. Um parentesco sem
documento não entra na árvore; fica na lista de pistas.</p>
{cards(family, show)}
</section>
<section id="timeline" hidden>
<h2>Linha do tempo</h2>
{control}
{lives_list}
</section>"""

    living_note = '' if include_living else (
        f'{omitted} pessoa{"" if omitted == 1 else "s"} viva{"" if omitted == 1 else "s"} '
        f'não {"é mostrada" if omitted == 1 else "são mostradas"}'
        if omitted else 'Nenhuma pessoa ficou de fora por estar viva')
    footer = (f'<p>{esc(living_note)}. Limite aplicado em {today.isoformat()}: quem não tem óbito, '
              f'nasceu há menos de {LIVING_LIMIT} anos, ou não é pai nem mãe de quem nasceu há '
              f'mais de {LIVING_LIMIT} anos.</p>'
              f'<p>Gerado por <code>tools/tree.py</code> a partir do JSON da família, sem '
              f'geocodificação e sem dados inventados. Nenhum pedido externo: o CSS e o '
              f'JavaScript estão neste ficheiro.</p>'
              '<p>Um leque não é uma prova. Abra a ficha, leia a citação, e vá à imagem.</p>')
    if fictional:
        footer = '<p>Os nomes, as datas e as relações foram gerados aleatoriamente. Não há fontes associadas.</p>'
    return page(title, body, footer, fictional)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description='Generate the family tree as a single HTML file.')
    ap.add_argument('source', type=Path, help='family JSON (see schemas/familia.schema.json)')
    ap.add_argument('-o', '--output', type=Path, help='HTML file to write')
    ap.add_argument('--root', help='person the fan starts from')
    ap.add_argument('--include-living', action='store_true', help='also show people who may be living')
    ap.add_argument('--today', type=dt.date.fromisoformat, default=None,
                    help='reference date for the privacy limit (YYYY-MM-DD)')
    args = ap.parse_args(argv)

    data = json.loads(args.source.read_text(encoding='utf-8'))
    problems = validate(data)
    if problems:
        for problem in problems:
            print(f'ERROR: {problem}', file=sys.stderr)
        return 1

    today = args.today or dt.date.today()
    text = generate(data, today, args.root, args.include_living)
    destination = args.output or args.source.with_suffix('.html')
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(text, encoding='utf-8', newline='\n')
    print(f'wrote {destination} ({len(text.encode("utf-8")) / 1024:.0f} KB, '
          f'{len(data["people"])} people, {len(data.get("families", []))} families)')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
