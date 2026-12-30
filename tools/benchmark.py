"""Evaluate known-name retrieval against independently labelled Nobel Prize API data."""
import argparse
import json
from pathlib import Path
import random

if __package__:
    from .research import rank
else:
    from research import rank


def cohort(data):
    people = []
    for row in data['laureates']:
        birth = row.get('birth', {}).get('year', '')
        death = row.get('death', {}).get('date', '')
        known = row.get('knownName', {}).get('en')
        full = row.get('fullName', {}).get('en')
        if (birth.isdigit() and int(birth) < 1900 and death[:4].isdigit()
                and int(death[:4]) > int(birth) and known and full):
            people.append((row['id'], known, full))
    return sorted(people)


def evaluate(people):
    pool = [{'name': full} for _, _, full in people]
    labels = {id(record): key for record, (key, _, _) in zip(pool, people, strict=True)}
    random.Random(13).shuffle(pool)
    totals = dict(cases=0, first=0, top_five=0, tied_first=0, wrong_first=0)
    for expected, known, full in people:
        if known == full or totals['cases'] == 150:
            continue
        rows = rank({'name': known}, pool)
        best = rows[0]['name_similarity']
        tied = sum(r['name_similarity'] == best for r in rows) > 1
        position = next(i for i, r in enumerate(rows) if labels[id(r['candidate'])] == expected)
        tied = tied and rows[position]['name_similarity'] == best
        totals['cases'] += 1
        totals['first'] += position == 0 and not tied
        totals['wrong_first'] += position != 0 and not tied
        totals['tied_first'] += tied
        totals['top_five'] += sum(r['name_similarity'] >= rows[position]['name_similarity']
                                  for r in rows) <= 5
    return dict(pool=len(pool), **totals)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshots', nargs='+', type=Path)
    args = parser.parse_args()
    people = sorted(person for path in args.snapshots
                    for person in cohort(json.loads(path.read_text(encoding='utf-8'))))
    if len({key for key, _, _ in people}) != len(people):
        parser.error('Overlapping snapshots')
    print(json.dumps(evaluate(people)))
