#!/usr/bin/env python3
"""Generate and validate GEDCOM 5.5.1 from a family JSON file.

Usage:
    python tools/gedcom.py exemplos/familia.json                 # writes exemplos/familia.ged
    python tools/gedcom.py exemplos/familia.json --out x.ged
    python tools/gedcom.py exemplos/familia.json --check         # only validates, does not write

The goal is an honest file: where the father is missing, no father is invented.
"""

from __future__ import annotations

import argparse
import calendar
import json
import re
import sys
from pathlib import Path

MONTHS = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN',
         'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC']

# EVEN says nothing about what happened: GEDCOM 5.5.1 asks for a TYPE below it.
EVENT_TYPES = {'marriage': 'casamento', 'exposure': 'exposição', 'other': 'outro'}

QUALIFIERS = {
    'exact': '',
    'approximate': 'ABT ',
    'before': 'BEF ',
    'after': 'AFT ',
}

# Leaves room for the level and the tag within the 255 characters of a line.
MAX_VALUE = 240


def _month(number: int) -> str:
    if not 1 <= number <= 12:
        raise ValueError(f'invalid month: {number}')
    return MONTHS[number - 1]


def _day_month_year(day: int, month: int, year: int) -> str:
    """Reject days that do not exist. Until 1582 leap years are those of the Julian calendar."""
    month_name = _month(month)
    leap = calendar.isleap(year) or (year <= 1582 and year % 4 == 0)
    last = 29 if month == 2 and leap else calendar.mdays[month]
    if not 1 <= day <= last:
        raise ValueError(f'invalid day: {day:02d}/{month:02d}/{year}')
    return f'{day:02d} {month_name} {year}'


def gedcom_date(text: str, qualifier: str = 'exact') -> str:
    """Convert 26/11/1899 or 1875-03-27 into a GEDCOM date, with a qualifier."""
    text = (text or '').strip()
    if not text:
        return ''
    prefix = QUALIFIERS.get(qualifier, '')

    m = re.fullmatch(r'(\d{1,2})[/-](\d{1,2})[/-](\d{4})', text)
    if m:
        day, month, year = int(m.group(1)), int(m.group(2)), int(m.group(3))
        return prefix + _day_month_year(day, month, year)

    m = re.fullmatch(r'(\d{4})-(\d{2})-(\d{2})', text)
    if m:
        year, month, day = int(m.group(1)), int(m.group(2)), int(m.group(3))
        return prefix + _day_month_year(day, month, year)

    m = re.fullmatch(r'(\d{4})', text)
    if m:
        return f'{prefix}{m.group(1)}'

    # Explicit range: "1893-1895"
    m = re.fullmatch(r'(\d{4})\s*[–-]\s*(\d{4})', text)
    if m:
        if m.group(1) > m.group(2):
            raise ValueError(f'range ends before it starts: {text}')
        return f'BET {m.group(1)} AND {m.group(2)}'

    raise ValueError(f'unrecognised date: {text!r}')


def _xref(identifier: str) -> str:
    """GEDCOM only accepts letters, digits and underscores inside @...@."""
    return '@' + re.sub(r'[^A-Za-z0-9_]', '', identifier) + '@'


def _clean(text: str) -> str:
    """GEDCOM 5.5.1 does not like line breaks inside values, and an @ is written twice."""
    return ' '.join(str(text).split()).replace('@', '@@')


def _long_value(level: int, tag: str, text: str) -> list[str]:
    """Continue a long value with CONC: a GEDCOM 5.5.1 line has at most 255 characters.

    Readers may drop spaces at the edge of a line and read @@ as a pair, so no cut
    falls next to a space or an @.
    """
    value = _clean(text)
    parts = []
    while len(value) > MAX_VALUE:
        cut = next((i for i in range(MAX_VALUE, 0, -1)
                    if not {value[i - 1], value[i]} & {' ', '@'}), MAX_VALUE)
        parts.append(value[:cut])
        value = value[cut:]
    parts.append(value)
    return [f'{level} {tag} {parts[0]}'] + [f'{level + 1} CONC {part}' for part in parts[1:]]


def _gedcom_name(person: dict) -> str:
    """Only the recorded surname goes between slashes. It is never inferred from the last word of the name."""
    name = _clean(person['name'])
    surname = _clean(person.get('surname', ''))
    if not surname or '/' in name:
        return name
    return f"{name.removesuffix(f' {surname}')} /{surname}/"


def validate(data: dict) -> list[str]:
    """Return the list of problems found. An empty list means valid."""
    problems: list[str] = []
    people = data.get('people', [])
    families = data.get('families', [])

    if not people:
        problems.append('no people')

    ids = [p.get('id') for p in people]
    if len(ids) != len(set(ids)):
        problems.append('duplicate person identifiers')
    for i in ids:
        if not re.fullmatch(r'P-\d{4}', i or ''):
            problems.append(f'invalid identifier: {i!r}')

    known = set(ids)
    sources = {str(source.get('id')) for source in data.get('sources', [])}

    def check_event(owner: str, event: dict) -> None:
        if event.get('date'):
            try:
                gedcom_date(event['date'], event.get('qualifier', 'exact'))
            except ValueError as error:
                problems.append(f'{owner}: {error}')
        if event.get('source') and str(event['source']) not in sources:
            problems.append(f'{owner}: cites source {event["source"]}, which is not in the file')

    families_per_child: dict[str, int] = {}
    for family in families:
        family_id = family.get('id', '?')
        if not re.fullmatch(r'F-\d{4}', family_id):
            problems.append(f'invalid family identifier: {family_id!r}')
        for key in ('husband_id', 'wife_id'):
            ref = family.get(key)
            if ref and ref not in known:
                problems.append(f'{family_id}: {key} points to a person who does not exist ({ref})')
        for child in family.get('children', []):
            if child not in known:
                problems.append(f'{family_id}: child does not exist ({child})')
            families_per_child[child] = families_per_child.get(child, 0) + 1
        if not family.get('husband_id') and not family.get('wife_id'):
            problems.append(f'{family_id}: family without any spouse')
        check_event(family_id, family.get('marriage') or {})

    for person, n in families_per_child.items():
        if n > 1:
            problems.append(f'{person}: appears as a child in {n} families')

    for person in people:
        for event in person.get('events', []):
            check_event(person.get('id'), event)
    return problems


def generate(data: dict) -> str:
    people = data['people']
    families = data.get('families', [])
    sources = data.get('sources', [])

    child_family_of: dict[str, str] = {}
    spouse_families_of: dict[str, list[str]] = {}
    for family in families:
        for child in family.get('children', []):
            child_family_of[child] = family['id']
        for key in ('husband_id', 'wife_id'):
            if family.get(key):
                spouse_families_of.setdefault(family[key], []).append(family['id'])

    lines: list[str] = [
        '0 HEAD',
        '1 SOUR genealogia-pt',
        '2 VERS 1.0',
        '2 NAME Raízes',
        '1 GEDC',
        '2 VERS 5.5.1',
        '2 FORM LINEAGE-LINKED',
        '1 CHAR UTF-8',
        '1 SUBM @U1@',
        '0 @U1@ SUBM',
        '1 NAME genealogia-pt',
    ]

    for source in sources:
        lines.append(f'0 {_xref("S" + str(source["id"]))} SOUR')
        if source.get('title'):
            lines += _long_value(1, 'TITL', source['title'])
        if source.get('author'):
            lines += _long_value(1, 'AUTH', source['author'])
        if source.get('publication'):
            lines += _long_value(1, 'PUBL', source['publication'])
        if source.get('note'):
            lines += _long_value(1, 'NOTE', source['note'])

    for person in people:
        lines.append(f'0 {_xref(person["id"])} INDI')
        lines.append(f'1 NAME {_gedcom_name(person)}')
        if person.get('sex') in ('M', 'F'):
            lines.append(f'1 SEX {person["sex"]}')
        for event in person.get('events', []):
            # In 5.5.1 only a family can have MARR. One read without the couple is a generic event.
            tag = 'EVEN' if event['gedcom'] == 'MARR' else event['gedcom']
            lines.append(f'1 {tag}')
            if tag == 'EVEN':
                kind = event.get('type', 'other')
                lines.append(f'2 TYPE {EVENT_TYPES.get(kind, kind)}')
            if event.get('date'):
                lines.append(f'2 DATE {gedcom_date(event["date"], event.get("qualifier", "exact"))}')
            if event.get('place'):
                lines.append(f'2 PLAC {_clean(event["place"])}')
            if event.get('source'):
                lines.append(f'2 SOUR {_xref("S" + str(event["source"]))}')
                if event.get('page'):
                    lines.append(f'3 PAGE {_clean(event["page"])}')
        if person['id'] in child_family_of:
            lines.append(f'1 FAMC {_xref(child_family_of[person["id"]])}')
        for family_id in spouse_families_of.get(person['id'], []):
            lines.append(f'1 FAMS {_xref(family_id)}')

    for family in families:
        lines.append(f'0 {_xref(family["id"])} FAM')
        if family.get('husband_id'):
            lines.append(f'1 HUSB {_xref(family["husband_id"])}')
        if family.get('wife_id'):
            lines.append(f'1 WIFE {_xref(family["wife_id"])}')
        for child in family.get('children', []):
            lines.append(f'1 CHIL {_xref(child)}')
        marriage = family.get('marriage') or {}
        if marriage.get('date') or marriage.get('place') or marriage.get('source'):
            lines.append('1 MARR')
            if marriage.get('date'):
                lines.append(f'2 DATE {gedcom_date(marriage["date"])}')
            if marriage.get('place'):
                lines.append(f'2 PLAC {_clean(marriage["place"])}')
            if marriage.get('source'):
                lines.append(f'2 SOUR {_xref("S" + str(marriage["source"]))}')

    lines.append('0 TRLR')
    return '\r\n'.join(lines) + '\r\n'


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description='Generate GEDCOM 5.5.1 from JSON.')
    parser.add_argument('source', type=Path, help='family JSON file')
    parser.add_argument('--out', type=Path, default=None, help='output .ged file')
    parser.add_argument('--check', action='store_true', help='validate without writing')
    args = parser.parse_args(argv)

    data = json.loads(args.source.read_text(encoding='utf-8'))
    problems = validate(data)
    if problems:
        for p in problems:
            print(f'ERROR: {p}', file=sys.stderr)
        return 1

    ged = generate(data)
    if args.check:
        print(f'{args.source}: {len(data["people"])} people, '
              f'{len(data.get("families", []))} families, no problems')
        return 0

    destination = args.out or args.source.with_suffix('.ged')
    destination.write_text(ged, encoding='utf-8', newline='')
    print(f'wrote {destination} ({len(ged)} bytes)')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
