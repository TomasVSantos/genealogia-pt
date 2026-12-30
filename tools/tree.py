#!/usr/bin/env python3
"""Generate a family's tree as a single HTML file that opens without internet.

Usage:
    python tools/tree.py exemplos/familia.json -o exemplos/arvore.html
    python tools/tree.py minha-familia.json -o arvore.html --root P-0007
    python tools/tree.py minha-familia.json -o arvore.html --include-living

All views are embedded. The map uses only exact matches from a small
offline Natural Earth index of cities in mainland Portugal.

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
STATUS_CLASSES = {'fictional': 'status--fictional', 'documented': 'status--documented', 'probable': 'status--probable',
           'hypothesis': 'status--hypothesis'}
# Portuguese labels for the status values, as shown on the page.
STATUS_LABELS = {'fictional': 'ficção', 'documented': 'documentado', 'probable': 'provável', 'hypothesis': 'hipótese'}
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


def event(person: dict, types: tuple[str, ...]) -> dict | None:
    for current in person.get('events', []):
        if current.get('type') in types:
            return current
    return None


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
    sources = {source.get('id') for source in data.get('sources') or []}
    for person in people:
        for fact in person.get('events') or []:
            if fact.get('source') and fact['source'] not in sources:
                problems.append(f"{person.get('id')}: the fact cites source {fact['source']}, which is not in the file")
    return problems


def model(data: dict) -> dict:
    """Relationship indexes, so they are not recomputed in every view."""
    family = {'fictional': data.get('fictional') is True, 'people': {p['id']: p for p in data['people']},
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
    return ' '.join(part for part in (person.get('name'), person.get('surname')) if part)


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


def record_status(family: dict, person: dict) -> str:
    return 'fictional' if family['fictional'] else status(person, family['sources'])


def visible_slots(family: dict, root: str, show: list[str]) -> dict[int, str]:
    allowed = set(show)
    slots = {}
    for slot, key in ancestors(family, root).items():
        if key in allowed and (slot == 1 or slot // 2 in slots):
            slots[slot] = key
    return slots


def pedigree(family: dict, root: str, show: list[str]) -> str:
    slots = visible_slots(family, root, show)

    def node(slot: int) -> str:
        key = slots[slot]
        person = family['people'][key]
        level = record_status(family, person)
        parents = ''
        if level != 'hypothesis':
            parents = ''.join(node(n) for n in (slot * 2, slot * 2 + 1) if n in slots)
        branch = _branch(slot, slot.bit_length() - 1) if slot > 1 else 'origin'
        kinship = [('Pessoa de partida',) * 2, ('Pai', 'Mãe'), ('Avô', 'Avó'),
                   ('Bisavô', 'Bisavó'), ('Trisavô', 'Trisavó')]
        label = kinship[slot.bit_length() - 1][slot % 2]
        born = years(person, ('birth',))[0]
        died = years(person, ('death',))[1]
        detail = f'{born or "?"} – {died or "?"}' if born or died else 'Sem datas'
        if not family['fictional']:
            detail += ' · ' + STATUS_LABELS[level]
        return (f'<li class="{level}">'
                + (f'<ul>{parents}</ul>' if parents else '')
                + f'<a class="node {branch}" href="#{esc(key)}"><small>{label}</small>'
                f'{esc(name(person))}<small>{detail}</small></a></li>')

    return f'<ul class="pedigree">{node(1)}</ul>'


def places(family: dict, show: list[str]) -> str:
    groups = {}
    for key in show:
        person = family['people'][key]
        for fact in person.get('events', []):
            place = fact.get('place', '').strip()
            if not place:
                continue
            kind = fact.get('type', '')
            date = read_date(fact.get('date', ''), fact.get('qualifier', 'exact'))[2]
            groups.setdefault(place, []).append(
                f'<li><a href="#{esc(key)}">{esc(name(person))}</a> · '
                f'{esc(EVENT_LABELS.get(kind, kind))} · {esc(date) or "sem data"}</li>')
    atlas = json.loads(Path(__file__).with_name('portugal.json').read_text(encoding='utf-8'))
    pins = []
    entries = []
    for index, (place, rows) in enumerate(sorted(groups.items(), key=lambda item: -len(item[1]))):
        point = atlas['cities'].get(place)
        if point:
            x, y = point
            left = x < 140 and place != 'Braga, Portugal'
            end = 12 if left else 292
            label_y = y + {'Guarda, Portugal': 12, 'Viseu, Portugal': -8,
                           'Setúbal, Portugal': 6, 'Lisboa, Portugal': -4}.get(place, 0)
            anchor = 'end' if left else 'start'
            pins.append(
                f'<a href="#place-{index}"><title>{esc(place)} · {len(rows)}</title>'
                f'<path d="M{x},{y} L{end},{label_y}" stroke="currentColor" stroke-dasharray="2 3"/>'
                f'<circle cx="{x}" cy="{y}" r="{min(13, 7 + math.sqrt(len(rows))*2):.1f}"/>'
                f'<text x="{x}" y="{y+4}" text-anchor="middle" class="count">{len(rows)}</text>'
                f'<text x="{end}" y="{label_y-5}" text-anchor="{anchor}">{esc(place.split(",")[0])}</text></a>')
        entries.append(
            f'<details id="place-{index}" class="card"><summary>{esc(place)} <span class="status">{len(rows)}</span>'
        f'</summary><ul>{"".join(rows)}</ul></details>'
        )
    listing = ''.join(entries) or '<p>Sem lugares indicados nos factos.</p>'
    if not pins:
        return listing
    return (f'<div class="atlas"><figure><svg viewBox="-110 0 530 560" role="group" '
            f'aria-label="Portugal continental"><path class="land" d="{atlas["outline"]}"/>'
            f'{"".join(pins)}</svg><figcaption>Portugal continental · Natural Earth</figcaption>'
            f'</figure><div class="index"><h3>Índice de lugares</h3>'
            f'<p class="small">{len(pins)} de {len(entries)} lugares no mapa. '
            f'Os números indicam factos.</p>{listing}</div></div>')


def fan(family: dict, root: str, show: list[str], width: int = 780) -> str:
    """The fan of ancestors, in SVG generated here: no borrowed chart.

    The line of a slice says what is known about the link to the child one
    generation below, not about the person's record: it is the child's entry that names them as
    father or mother, and it is that entry that has to be read.
    """
    slots = visible_slots(family, root, show)
    radius0, step = 54.0, 64.0
    center_x, center_y = width / 2, 356.0
    radius = radius0 + step * (max(slots).bit_length() - 1) + 6
    pieces = [f'<svg class="fan" viewBox="{center_x - radius} {center_y - radius} '
              f'{2 * radius} {radius + radius0 + 6}" role="group" '
              'aria-label="Leque dos ascendentes">']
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
        link = record_status(family, family['people'][slots[slot // 2]])
        pieces.append(
            f'<a href="#{esc(slots[slot])}"><path class="slice {link} {_branch(slot, generation)}" '
            f'd="{_slice(inner, outer, a0, a1, center_x, center_y)}">'
            f'<title>{esc(name(person))} — ligação {STATUS_LABELS[link]}</title></path></a>')
        angle = (a0 + a1) / 2
        radius = (inner + outer) / 2
        x = center_x + radius * math.cos(angle)
        y = center_y + radius * math.sin(angle)
        words = name(person).split(maxsplit=1)
        lines = [word if len(word) <= 8 else word[:7] + '…' for word in words]
        for index, line in enumerate(lines):
            offset = (index - (len(lines) - 1) / 2) * 11
            pieces.append(f'<text class="name-in-fan" x="{x:.1f}" '
                          f'y="{y + offset:.1f}">{esc(line)}</text>')

    person = family['people'][root]
    card = record_status(family, person)
    pieces.append(f'<a href="#{esc(root)}"><circle class="root branch-0 {card}" cx="{center_x:.1f}" '
                 f'cy="{center_y:.1f}" r="{radius0:.1f}"><title>{esc(name(person))} — '
                 f'ficha {STATUS_LABELS[card]}</title></circle></a>')
    pieces.append(f'<text class="name-in-root" x="{center_x:.1f}" y="{center_y:.1f}">'
                 f'{esc(name(person) if len(name(person)) <= 15 else name(person)[:14] + "…")}</text>')
    pieces.append('</svg>')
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
    if family['fictional']:
        return (f'<tr><th>{esc(EVENT_LABELS.get(fact.get("type"), "facto").capitalize())}</th>'
                f'<td>{esc(date_text)}</td><td>{esc(fact.get("place", ""))}</td><td>Ficção</td></tr>')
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
        person_status = record_status(family, person)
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
    deaths = [years(family['people'][pid], ('death', 'burial'))[1] for pid in show]
    with_date = [year for year in births if year]
    if not with_date:
        return '<p class="empty">Nenhuma pessoa desta árvore tem data de nascimento.</p>', ''
    start = min(with_date) - 2
    end = max([year for year in deaths if year] + with_date) + 2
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
        person_status = record_status(family, person)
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

CSS = """
:root{color-scheme:light;--paper:#f8f6ef;--paper-high:#fffdf7;--ink:#183e36;--ink-faint:#53685f;
--blue:#176153;--seal:#98492f;--ochre:#835512;--line:#d5d9cd;
--serif:"Iowan Old Style","Palatino Linotype","Book Antiqua",Palatino,Georgia,serif;
--sans:ui-sans-serif,system-ui,"Segoe UI",Roboto,Arial,sans-serif;
--mono:ui-monospace,Consolas,"Liberation Mono",monospace}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);font:1rem/1.55 var(--serif)}
header{display:grid;grid-template-columns:1fr auto 1fr;align-items:center;gap:1rem;
padding:1rem 4vw;border-top:5px solid var(--ink);border-bottom:1px solid var(--line)}
h1{font:500 .78rem var(--sans);margin:0;color:var(--ink-faint)}
.mark{display:block;color:var(--ink);font:bold 1.65rem var(--serif);letter-spacing:-.04em}
.mark:before{content:"✳";color:var(--seal);margin-right:.45rem}
.views,.zoom,.controls{display:flex;align-items:center;justify-content:center;gap:.45rem}
button,#search{font:600 .9rem var(--sans);color:var(--ink);padding:.7rem .95rem}
button{border:none;background:none;cursor:pointer;border-bottom:2px solid transparent}
button:hover,summary:hover{color:var(--seal)}
button[aria-pressed=true]{border-bottom-color:var(--seal);color:var(--seal)}
#search,.zoom,#depth{background:var(--paper-high);border:1px solid var(--line);border-radius:.35rem}
#search{justify-self:end;width:min(15rem,100%);min-width:0;font-weight:400}
#search::placeholder{color:var(--ink-faint)}
.controls{margin:1rem auto;gap:1rem;flex-wrap:wrap}
.kicker,figcaption,.node small:first-child{font:600 .68rem var(--sans);letter-spacing:.13em;text-transform:uppercase}
.kicker{margin-top:2rem;color:var(--seal)}
.kicker+h2{margin-top:.4rem}
.atlas{display:grid;grid-template-columns:1.3fr 1fr;gap:2rem}
figure{margin:0;background:repeating-linear-gradient(0deg,#d9e7de 0 1px,transparent 1px 42px),
repeating-linear-gradient(90deg,#d9e7de 0 1px,#edf3ed 1px 42px);text-align:center;padding:1rem}
.atlas svg{width:100%;height: min(60vh,36rem);display:block}
.land{fill:#fffaf0;stroke:#769887;stroke-width:1.5}
.atlas a{color:var(--blue);font:bold 16px var(--serif);fill:var(--ink)}
.atlas circle{fill:var(--seal);stroke:white;stroke-width:1.5}
.atlas a:hover circle,.atlas a:focus circle{fill:var(--blue)}
.atlas .count{font:600 11px var(--sans);fill:white}
.index{max-height:calc(min(60vh,36rem) + 3rem);overflow:auto;padding-right:.5rem}
.index h3{font-size:1.5rem}
.index details{padding:.8rem;margin:.5rem 0}
.index ul{font: .85rem/1.8 var(--sans);padding-left:1rem}
@media(max-width:760px){.atlas{display:block}.index{margin-top:1rem;max-height:none}.atlas svg{height:auto}}
main,footer{margin:auto;max-width:76rem;padding:0 4vw 2rem;overflow-wrap:anywhere}
#tree,#fan{text-align:center}
.canvas{overflow:auto;background:radial-gradient(#c5d4c8 1px,transparent 1px) center/18px 18px;
border-block:1px solid var(--line);background-color:#eff2e9;margin-top:1.6rem}
.pedigree,.pedigree ul{display:flex;align-items:flex-end;list-style:none;padding:0;margin:0}
.pedigree{width:max-content;margin:auto;padding:2rem .2rem;align-items:center}
.pedigree:not(.expanded) ul ul ul ul{display:none}
.pedigree li{position:relative;display:flex;flex-direction:column;align-items:center;padding:0 .35rem}
.node{position:relative;display:grid;align-content:center;gap:.45rem;width:10rem;min-height:6rem;
padding:.45rem;border-radius:.45rem;color:white;text-decoration:none;font-size:1.1rem;font-weight:bold;
border:1px solid #ffffff70;box-shadow:0 8px 18px #14382812}
.node small{font:500 .75rem var(--sans);color:#fff6e8}
.node:hover,.node:focus-visible{outline:2px solid var(--blue)}
.origin{background:#173f36}
.branch-0{background:#256654;fill:#256654}.branch-1{background:#a95338;fill:#a95338}
.pedigree ul{position:relative;margin-bottom:2rem}
.pedigree ul:after,.pedigree ul li:after{content:"";position:absolute;height:1rem;
top:100%;left:50%;border-left:2px solid #889e91}
.pedigree ul:after{top:calc(100% + 1rem)}
.pedigree ul li:has(+li):after{width:50%;border-bottom:2px solid #889e91;border-radius:0 0 0 .6rem}
.pedigree ul li+li:after{left:0;width:50%;border:solid #889e91;border-width:0 2px 2px 0;border-radius:0 0 .6rem}
.pedigree .probable>ul:after,.pedigree .probable>ul>li:after{border-style:dashed;border-width:0 0 0 2px}
.pedigree .probable>ul>li:has(+li):after{border-bottom-width:2px}
.pedigree .probable>ul>li+li:after{border-width:0 2px 2px 0}
.zoom{width:max-content}
summary{cursor:pointer;font-size:1.15rem;font-weight:bold}
summary span{float:right}
.card:target{outline:2px solid var(--blue)}
.card h3{font-size:1.35rem}
section[hidden]{display:none}
h2{font-size:clamp(1.5rem,3vw,2.25rem);margin:1.6rem 0 .6rem;line-height:1.2}
h3{font-size:1rem;margin:0 0 .2rem}
h4{margin:0 0 .1rem;font-size:.78rem;text-transform:uppercase;letter-spacing:.04em;
color:var(--ink-faint);font-family:var(--sans)}
a{color:var(--blue)}
.small{font-family:var(--sans);font-size:.78rem;color:var(--ink-faint)}
.empty{font-family:var(--sans);font-size:.85rem;color:var(--ink-faint);font-style:italic}
/* fan */
.fan{width:100%;height:auto;max-width:48rem;display:block;margin:2rem auto}
.slice,.root{stroke:var(--paper);stroke-width:1.6;fill-opacity:.9;stroke-linejoin:round}
.slice.probable,.root.probable{stroke:var(--ink);stroke-dasharray:7 4}
.slice.hypothesis,.root.hypothesis{stroke:var(--ink);stroke-dasharray:2 3;fill-opacity:.85}
.name-in-fan{font:600 10px var(--sans);fill:white;text-anchor:middle;
dominant-baseline:middle;pointer-events:none}
.name-in-root{font:600 10px var(--sans);fill:white;text-anchor:middle;
dominant-baseline:middle;pointer-events:none}
.fan a:hover,.fan a:focus{filter:brightness(1.6)}
.legend{text-align:left;margin-top:1rem;border-top:1px solid var(--line);padding-top:.8rem}
.legend ul{list-style:none;margin:0 0 .8rem;padding:0;display:flex;flex-wrap:wrap;gap:.2rem 1.4rem;
font-family:var(--sans);font-size:.82rem}
.legend .sample{display:inline-block;width:2.2rem;height:0;border-top:2.5px solid var(--ink);
vertical-align:middle;margin-right:.4rem}
.legend .sample.probable{border-top-style:dashed}
.legend .sample.hypothesis{border-top-style:dotted}
.legend .sample.branch-0,.legend .sample.branch-1{height:11px;border:0;border-radius:2px}
/* cards */
.card{background:var(--paper-high);border:1px solid var(--line);border-radius:.4rem;
padding:1.2rem;margin:1rem 0}
.status{font-family:var(--sans);font-size:.7rem;text-transform:uppercase;letter-spacing:.05em;
padding:.12rem .45rem;border-radius:2px;border:1px solid;vertical-align:middle}
.status--documented{color:var(--blue);border-color:var(--blue)}
.status--probable{color:var(--seal);border-color:var(--seal)}
.status--hypothesis{color:var(--ochre);border-color:var(--ochre)}
table.facts{width:100%;border-collapse:collapse;margin:.6rem 0;font-family:var(--sans);font-size:.82rem}
table.facts caption{text-align:left;font-size:.78rem;color:var(--ink-faint);padding-bottom:.2rem}
table.facts th,table.facts td{text-align:left;vertical-align:top;padding:.35rem .5rem;
border-top:1px solid var(--line)}
table.facts th{font-weight:600;white-space:nowrap}
.citation{max-width:22rem}
.citation .level{font-family:var(--mono);font-size:.72rem;color:var(--ink-faint)}
.relatives-row{display:flex;flex-wrap:wrap;gap:.4rem 1.6rem}
.relatives ul{list-style:none;margin:0;padding:0;font-family:var(--sans);font-size:.84rem}
/* timeline */
.control{display:flex;flex-wrap:wrap;align-items:center;gap:.6rem;font-family:var(--sans);
font-size:.85rem;margin:.4rem 0 1rem}
.control input[type=range]{flex:1 1 18rem;accent-color:var(--blue)}
.control output{font-family:var(--mono);font-weight:700;min-width:3.4rem}
.control p{flex:1 0 100%;margin:0}
.lives{list-style:none;margin:0;padding:0}
.life{padding-block:.6rem;display:flex;align-items:center;gap:.6rem;font-family:var(--sans);font-size:.84rem}
.life .who{flex:0 0 12rem;color:var(--ink);text-decoration:none;white-space:nowrap;
overflow:hidden;text-overflow:ellipsis}
.life .bar{position:relative;flex:1 1 auto;height:.7rem;background:var(--line);
border-radius:2px;min-width:6rem}
.life .bar span{position:absolute;top:0;bottom:0;border-radius:2px}
.bar--fictional span,.bar--documented span{background:var(--blue)}
.bar--probable span{background:var(--seal);opacity:.55}
.bar--hypothesis span{background:var(--ochre);opacity:.45}
.life .dates{flex:0 0 5.5rem;text-align:right;color:var(--ink-faint);font-family:var(--mono);font-size:.76rem}
.life.living .who{font-weight:700;color:var(--seal)}
footer{border-top:1px solid var(--line);padding:1.2rem;font-family:var(--sans);
font-size:.78rem;color:var(--ink-faint)}
footer p{margin:.2rem 0}
@media(max-width:980px){
header{grid-template-columns:1fr 1fr}
.views{grid-row:2;grid-column:1/-1;justify-self:center;max-width:100%;flex-wrap:wrap;justify-content:center}
button{padding:.65rem .6rem;font-size:.8rem}
}
@media(max-width:600px){
header{padding:.8rem;gap:.7rem}h1{font-size:1rem}
.views{gap:.15rem}.views button{padding:.65rem .45rem;font-size:.75rem}
table.facts :is(tbody,tr,td,th){display:block;white-space:normal;border:none;padding:.15rem 0}
table.facts thead{display:none}table.facts tr{border-top:1px solid var(--line);padding:.6rem 0}
.life .who{flex:1;white-space:normal}.life .bar{min-width:3rem;flex:1}
.control input[type=range]{flex:1;min-width:5rem}
.pedigree:not(.expanded) ul ul ul{display:none}
.node{width:7.6rem;font-size:1rem}.pedigree{padding:2rem 0}.pedigree li{padding:0 .25rem}
}
@media print{
:root{color-scheme:light;--ink:black;--ink-faint:#444;--paper:white;--paper-high:white;
--blue:#17416f;--seal:#a95338;--ochre:#704200}
nav.views,#search,.controls{display:none}section[hidden],article[hidden]{display:block}
.pedigree:not(.expanded) ul ul ul,.pedigree:not(.expanded) ul ul ul ul{display:flex}.canvas{overflow:visible}.pedigree{zoom:.55!important}.node,.node small{color:black}
.card{break-inside:avoid}
}
"""

JS = """
const buttons = [...document.querySelectorAll('nav.views button')];
const views = [...document.querySelectorAll('main section')];
buttons.forEach(button => button.addEventListener('click', () => {
  buttons.forEach(other => other.setAttribute('aria-pressed', String(other === button)));
  views.forEach(view => { view.hidden = view.id !== button.dataset.view; });
}));
const search = document.getElementById('search');
const cards = [...document.querySelectorAll('article.card')];
const normalize = value => value.normalize('NFD').replace(/[\\u0300-\\u036f]/g, '').toLowerCase();
function filterCards() {
  const term = normalize(search.value.trim());
  cards.forEach(card => {
    card.hidden = !normalize(card.querySelector('h3').firstChild.textContent + card.id).includes(term);
  });
  document.getElementById('results').textContent = term
    ? 'Resultados: ' + cards.filter(card => !card.hidden).length : '';
}
search.addEventListener('input', () => {
  buttons.find(b => b.dataset.view === 'cards').click();
  filterCards();
});
document.addEventListener('keydown', event => {
  if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') {
    event.preventDefault();
    search.select();
    search.focus();
  }
});
document.querySelectorAll('.atlas a').forEach(pin => {
  pin.addEventListener('click', event => {
    event.preventDefault();
    const entry = document.getElementById(pin.getAttribute('href').slice(1));
    entry.open = true;
    entry.scrollIntoView({block: 'nearest'});
    entry.querySelector('summary').focus({preventScroll: true});
  });
});
const chart = document.querySelector('.pedigree');
const zoom = document.querySelectorAll('.zoom button');
let scale;
function resizeTree(reset) {
  const canvas = chart.parentElement;
  if (reset) {
    chart.style.zoom = '100%';
    scale = Math.max(65, Math.min(100, Math.floor(100 * canvas.clientWidth / chart.scrollWidth)));
  }
  chart.style.zoom = scale + '%';
  canvas.scrollLeft = (canvas.scrollWidth - canvas.clientWidth) / 2;
  zoom[1].textContent = scale + '%';
}
resizeTree(true);
zoom.forEach((button, index) => button.addEventListener('click', () => {
  scale = Math.min(200, Math.max(25, scale + (index - 1) * 15));
  resizeTree(index === 1);
}));
const depth = document.getElementById('depth');
const narrow = matchMedia('(max-width: 600px)');
function updateDepth() {
  const selector = narrow.matches ? ':scope > li > ul > li > ul > li > ul'
    : ':scope > li > ul > li > ul > li > ul > li > ul';
  depth.hidden = !chart.querySelector(selector);
  depth.textContent = chart.classList.contains('expanded') ? 'Mostrar menos' : 'Ver todas as gerações';
}
updateDepth();
depth.addEventListener('click', () => {
  chart.classList.toggle('expanded');
  updateDepth();
  resizeTree(true);
});
narrow.addEventListener('change', () => {
  updateDepth();
  if (chart.offsetWidth) resizeTree(true);
});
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
function openCard(hash) {
  const card = document.getElementById(hash.slice(1));
  if (!card || !card.matches('article.card')) return;
  search.value = '';
  filterCards();
  buttons.find(b => b.dataset.view === 'cards').click();
  card.scrollIntoView({block: 'center'});
}
document.querySelectorAll('a[href^="#"]').forEach(link => {
  link.addEventListener('click', () => openCard(link.getAttribute('href')));
});
window.addEventListener('hashchange', () => openCard(location.hash));
if (location.hash) openCard(location.hash);
"""


def page(title: str, body: str, footer: str) -> str:
    return f"""<!doctype html>
<html lang="pt-PT">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="{esc(title)}: árvore de ficheiro único, gerada por tools/tree.py, que abre sem internet.">
<title>{esc(title)}</title>
<style>{CSS}</style>
</head>
<body>
<header class="header-bar">
<h1><span class="mark">Caderneta</span>{esc(title)}</h1>
<nav class="views" aria-label="Vistas da árvore">
<button aria-pressed="true" data-view="tree">Árvore</button>
<button aria-pressed="false" data-view="fan">Leque</button>
<button aria-pressed="false" data-view="cards">Fichas</button>
<button aria-pressed="false" data-view="timeline">Datas</button>
<button aria-pressed="false" data-view="places">{"Mapa" if 'class="atlas"' in body else "Lugares"}</button>
</nav>
<input id="search" type="search" placeholder="Pesquisar pessoas" aria-label="Pesquisar pessoas">
</header>
<main>
{body}
</main>
<footer>
{footer}
</footer>
<script>{JS}</script>
</body>
</html>
"""


def generate(data: dict, today: dt.date, root: str | None = None,
          include_living: bool = False) -> str:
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

    lives_list, control = timeline(family, show)
    demo = family['fictional']
    intro = 'Simulação · Pessoas, datas e relações fictícias.' if demo else 'As linhas tracejadas indicam ligações prováveis.'
    body = f"""<section id="tree">
<div class="kicker">{len(show)} pessoas · {max(visible_slots(family, chosen_root, show)).bit_length()} gerações</div>
<h2>Ascendentes de {esc(name(family['people'][chosen_root]))}</h2>
<p class="small">{intro} Selecione uma pessoa para consultar a ficha.</p>
<div class="canvas" tabindex="0">{pedigree(family, chosen_root, show)}</div>
<div class="controls"><button id="depth">Ver todas as gerações</button><div class="zoom"><button aria-label="Reduzir">−</button><button aria-label="Repor escala">100%</button><button aria-label="Ampliar">+</button></div></div>
</section>
<section id="places" hidden>
<h2>Geografia da família</h2>
{places(family, show)}
</section>
<section id="fan" hidden>
<h2>Leque dos ascendentes de {esc(name(family['people'][chosen_root]))}</h2>
{fan(family, chosen_root, show)}
{'<p>Ramo paterno a verde · ramo materno a terracota</p>' if demo else legend()}
</section>
<section id="cards" hidden>
<h2>Fichas</h2><output id="results" aria-live="polite"></output>
<p class="small">{"Exemplo fictício, sem fontes documentais." if demo else "Consulte a citação e o nível de cada facto."}</p>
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
              '<p>Gerado por <code>tools/tree.py</code>. Nenhum pedido externo. O CSS e o '
              f'JavaScript estão neste ficheiro.</p>'
              '<p>Um leque não é uma prova. Abra a ficha, leia a citação, e vá à imagem.</p>')
    if demo:
        footer = f'<p>Simulação sem valor documental · {today.isoformat()} · Cartografia Natural Earth.</p>'
    title = data.get('title', 'Árvore de família').split(':')[0].strip()[:90]
    if demo:
        title += ' · Exemplo fictício'
    return page(title, body, footer)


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
