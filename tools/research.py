"""Offline lead generation. No tree writes, external requests or identity decisions."""
import argparse
from datetime import date
from difflib import SequenceMatcher
import json
from pathlib import Path
import re
import unicodedata

# Only expand explicitly selected languages. Preserve the supplied form first.
LANGUAGES = 'pt es fr en de it la'.split()
NAMES = [row.split() for row in (
    'João Juan Jean John Johann Giovanni Joannes',
    'Frederico Federico Frédéric Frederick Friedrich Federico Fridericus',
    'José José Joseph Joseph Josef Giuseppe Josephus',
    'António Antonio Antoine Anthony Anton Antonio Antonius',
    'Maria María Marie Mary Maria Maria Maria',
    'Ana Ana Anne Anne Anna Anna Anna',
    'Pedro Pedro Pierre Peter Peter Pietro Petrus',
    'Carlos Carlos Charles Charles Karl Carlo Carolus',
    'Francisco Francisco François Francis Franz Francesco Franciscus',
    'Catarina Catalina Catherine Catherine Katharina Caterina Catharina',
    'Isabel Isabel Isabelle Elizabeth Elisabeth Elisabetta Elisabeth',
)]
# These belong to the surname that follows them, so they never end a name.
PARTICLES = 'da das de do dos e del della der di du la las le los van von y'.split()
FIELDS = ('name', 'year', 'birthplace', 'father', 'mother', 'spouse', 'occupation')
KIN = ('sibling', 'godparent', 'witness', 'neighbour', 'employer', 'companion', 'compatriot')
REQUESTS = {
    'pt': 'Procuro {event} de {name} ({place}, {years}). Podem indicar o livro e as condições de consulta?',
    'es': 'Busco {event} de {name} ({place}, {years}). ¿Podrían indicar el libro y las condiciones de consulta?',
    'en': 'I am looking for {event} for {name} ({place}, {years}). Which register should I consult and how can I access it?',
    'fr': 'Je recherche {event} de {name} ({place}, {years}). Quel registre consulter et comment y accéder ?',
    'it': 'Cerco {event} di {name} ({place}, {years}). Quale registro posso consultare e come?',
    'de': 'Ich suche folgenden Eintrag für {name} ({place}, {years}): {event}. Welches Register kommt in Frage und wie kann ich es einsehen?',
}


def fold(value):
    text = unicodedata.normalize('NFKD', value.casefold().translate(str.maketrans('ŁłØø', 'LlOo')))
    return ' '.join(re.findall(r'[^\W_]+', ''.join(c for c in text if not unicodedata.combining(c))))


def romanize(text):
    """Generate an additional query for common Cyrillic letters, retaining the original."""
    alphabet = 'абвгдеёжзийклмнопрстуфхцчшщъыьэюяіїєґ'
    latin = 'a b v g d e yo zh z i y k l m n o p r s t u f kh ts ch sh shch - y - e yu ya i yi ye g'
    table = {c: v.strip('-') for c, v in zip(alphabet, latin.split(), strict=True)}
    return ''.join(table.get(c.lower(), c).title() if c.isupper() else table.get(c, c)
                   for c in text)


def surnames(words):
    """Split into parts, keeping particles with their surname: João / de Sousa / e Melo."""
    parts = [[]]
    for word in words:
        if parts[-1] and parts[-1][-1] not in PARTICLES:
            parts.append([])
        parts[-1].append(word)
    return [' '.join(part) for part in parts]


def variants(name, languages=(), aliases=()):
    """Aliases include documented married forms, phonetic readings and transliterations."""
    parts = name.split()
    if not parts or not fold(name):
        raise ValueError('Name required')
    forms = list(dict.fromkeys([name, romanize(name), *aliases]))
    for lang in languages:
        index = LANGUAGES.index(lang)
        translated = parts.copy()
        for i, word in enumerate(parts[:-1]):
            row = next((r for r in NAMES if fold(word) in map(fold, r)), None)
            if not row:
                break
            translated[i] = row[index]
        forms.append(' '.join(translated))
    for form in forms.copy():
        words = form.split()
        if not words or not fold(form):
            raise ValueError('Empty alias')
        forms.extend([fold(form), form.translate(str.maketrans({
            'ä':'ae', 'ü':'ue', 'ö':'oe', 'Ä':'Ae', 'Ü':'Ue', 'Ö':'Oe', 'ß':'ss'}))])
        if len(words) > 1:
            forms.append(f"{words[-1]}, {' '.join(words[:-1])}")
        if len(words) > 2:
            forms.append(f'{words[0]} {words[-1]}')
        names = surnames(words)
        if len(names) > 2:
            forms.extend([' '.join(names[:-1]),
                          ' '.join([*names[:-2], names[-1].removeprefix('e '), names[-2]])])
    return list(dict.fromkeys(forms))


def similarity(left, right):
    a, b = fold(left).split(), fold(right).split()
    if not a or not b:
        return 0
    if a == b:
        return 100
    if sorted(a) == sorted(b):
        return 95
    short, long = sorted((a, b), key=len)
    if len(short) >= 2 and short[-1] == long[-1]:
        remaining = iter(long[:-1])
        if all(any(word == other or (len(word) == 1 and other.startswith(word))
                   for other in remaining) for word in short[:-1]):
            return 90
    return int(85 * SequenceMatcher(None, ' '.join(a), ' '.join(b)).ratio())


def compare(target, candidate, forms):
    matches, conflicts, unknown = [], [], []
    for field in FIELDS[1:]:
        a, b = target.get(field), candidate.get(field)
        if not known(a) or not known(b):
            unknown.append(field)
            continue
        same = (abs(int(a)-int(b)) <= target.get('margin', 0) if field == 'year'
                else fold(a) == fold(b))
        (matches if same else conflicts).append(field)
    score = max(similarity(form, candidate['name']) for form in forms)
    return dict(candidate=candidate, matches=matches, conflicts=conflicts, unknown=unknown,
                name_similarity=score, review='conflict' if conflicts else 'lead')


def rank(target, candidates):
    forms = variants(target['name'], target.get('languages', []), target.get('aliases', []))
    rows = [compare(target, c, forms) for c in candidates]

    def priority(row):
        # A shared occupation or year should never outweigh an exact family match.
        relatives = sum(k in row['matches'] for k in ('mother', 'father', 'spouse'))
        return (bool(row['conflicts']), -relatives, -row['name_similarity'], -len(row['matches']))

    return sorted(rows, key=priority)


def validate_observation(case, entry):
    if entry.get('status') not in ('searched', 'found', 'blocked', 'rejected', 'transcribe',
                                   'conflict', 'lead') or not all(
            isinstance(entry.get(k), str) and entry[k].strip() for k in ('query', 'note', 'date')):
        raise ValueError('Supply a query, status date and explanatory note')
    if entry['status'] == 'rejected' and not any(
            c.get('id') == entry['query'] for c in case.get('candidates', [])):
        raise ValueError('Rejection requires a known candidate ID')
    date.fromisoformat(entry['date'])


def known(value):
    text = str(value).strip()
    if re.fullmatch(r'\[\s*ilegível(?:\s*:[^\]]*)?\s*\]', text, re.IGNORECASE):
        return False
    return bool(value and fold(text))


def plan(case):
    people = [case, case['target'], *case.get('network', []), *case.get('candidates', [])]
    if case.get('deceased') is not True or any(
            person.get('deceased', True) is not True or person.get('living') for person in people):
        raise ValueError('Only deceased people, including associates, may be supplied')
    target = case['target']
    forms = variants(target['name'], target.get('languages', []), target.get('aliases', []))
    history = case.get('history', [])
    for entry in history:
        validate_observation(case, entry)
    rejected = {h['query'] for h in history if h['status'] == 'rejected'}
    candidates = case.get('candidates', [])
    ids = [c['id'] for c in candidates if 'id' in c]
    if len(set(ids)) != len(ids) or any(not isinstance(i, str) or not i.strip() for i in ids):
        raise ValueError('Candidate IDs must be unique non-empty strings')
    rows = rank(target, [c for c in candidates if c.get('id') not in rejected])
    # Journal order resolves same-day transitions. Candidate IDs are not search queries.
    latest = {h['query']: h for h in history if h['status'] != 'rejected'}
    queries = []
    for search in case.get('searches', []):
        for name in forms:
            queries.append(' | '.join([name, search['collection'], search['place'], search['years']]))
        for person in case.get('network', []):
            if person['role'] not in KIN:
                raise ValueError('Unknown network role')
            queries.append(' | '.join([person['name'], person['role'], search['collection'],
                                       search['place'], search['years']]))
    result = dict(variants=forms, candidates=rows, history=history,
                  rejected=[c for c in candidates if c.get('id') in rejected],
                  pending=[q for q in dict.fromkeys(queries) if q not in latest or latest[q]['status'] in ('lead', 'conflict')],
                  retry=[h for h in latest.values() if h['status'] == 'blocked'])
    # Choose one discriminating field, keeping unresolved conflicts visible.
    fields = ['birthplace', 'mother', 'father', 'spouse', 'year', 'occupation']
    different = [f for f in fields if len({fold(str(r['candidate'][f])) for r in rows
                                           if known(r['candidate'].get(f))}) > 1]
    result['check_next'] = next(iter(different or [f for f in fields if not known(target.get(f))]),
                                'original record')
    result['record_to_check'] = {
        'birthplace': 'marriage file', 'mother': 'birth or baptism', 'father': 'birth or baptism',
        'spouse': 'marriage', 'year': 'birth or baptism', 'occupation': 'employment record',
        'original record': 'original record',
    }[result['check_next']]
    if request := case.get('request'):
        result['draft'] = REQUESTS[request['language']].format(name=target['name'],
            event=request['event'], place=request['place'], years=request['years'])
    return result


def resume(path, entry=None):
    """Append observations separately so edits to the case preserve the audit trail."""
    case = json.loads(path.read_text(encoding='utf-8'))
    log = path.with_suffix(path.suffix + '.jsonl')
    history = case.setdefault('history', [])
    if log.exists():
        history.extend(json.loads(line) for line in log.read_text(encoding='utf-8').splitlines())
    if entry is None:
        return plan(case)
    entry.setdefault('date', date.today().isoformat())
    history.append(entry)
    result = plan(case)
    if not log.exists():
        log.touch(mode=0o600, exist_ok=False)
    with log.open('a', encoding='utf-8') as stream:
        print(json.dumps(entry, ensure_ascii=False), file=stream)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('case', type=Path)
    parser.add_argument('--record', type=Path, help='Private JSON observation file')
    args = parser.parse_args()
    observation = json.loads(args.record.read_text(encoding='utf-8')) if args.record else None
    print(json.dumps(resume(args.case, observation), indent=2, ensure_ascii=False))
