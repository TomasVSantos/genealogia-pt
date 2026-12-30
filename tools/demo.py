"""Reproducible fictional data for the public tree viewer only."""

import datetime as dt
import random

from . import tree

NAMES = {
    'M': 'José João Manuel António Luís Bento André Pedro Tomás Gaspar Duarte Simão Miguel Paulo Domingos Diogo Rui Abel Jorge Jaime Vasco Elias'.split(),
    'F': 'Maria Ana Rosa Amélia Inês Rita Teresa Clara Isabel Joana Leonor Luísa Alice Elisa Marta Emília Antónia Sara Júlia Laura Branca Eva'.split(),
}
SURNAMES = 'Sousa Silva Costa Lopes Cruz Melo Reis Dias Alves Pires Neves Pinto Lima Ramos Rocha Gomes Leal Serra Matos Vaz Braga Vale Paiva Maia Faria'.split()
PLACES = ['Braga', 'Barcelos', 'Ponte de Lima', 'Viana do Castelo', 'Vila Verde', 'Amares']


def family_data(seed=1890):
    rng = random.Random(seed)
    people, families = [], []

    def add(slot, year, surname, place):
        depth = slot.bit_length() - 1
        sex = 'F' if slot % 2 else 'M'
        pid = f'P-{slot:04d}'
        birth = dict(type='birth', gedcom='BIRT', date=str(year), place=place)
        if depth >= 3 and rng.random() < .4:
            birth['qualifier'] = 'approximate'
        events = [birth]
        if depth < 2 or rng.random() > depth * .08:
            events.append(dict(type='death', gedcom='DEAT', date=str(year + rng.randint(48, 87)), place=place))
        people.append(dict(id=pid, name=rng.choice(NAMES[sex]), surname=surname, sex=sex, events=events))
        if depth < 6:
            union = dict(id=f'F-{slot:04d}', children=[pid])
            for side, key in enumerate(('husband_id', 'wife_id')):
                if rng.random() < (0, 0, .05, .09, .16, .28)[depth]:
                    continue
                town = place if rng.random() < .65 else rng.choice(PLACES)
                union[key] = add(slot * 2 + side, year - rng.randint(21, 38),
                                 rng.choice(SURNAMES) if side else surname, town)
            if 'husband_id' in union or 'wife_id' in union:
                families.append(union)
        return pid

    add(1, 1896, rng.choice(SURNAMES), rng.choice(PLACES))
    # Give whole branches a shared country without changing the seeded pedigree.
    origins = {5: 'Salvador, Bahia, Brasil', 13: 'Luanda, Angola',
               15: 'Goa, Índia', 19: 'Boston, Massachusetts, Estados Unidos'}
    for person in people:
        ancestor = int(person['id'][2:])
        while ancestor and ancestor not in origins:
            ancestor //= 2
        for fact in person['events']:
            town = fact['place']
            district = 'Viana do Castelo' if town in ('Viana do Castelo', 'Ponte de Lima') else 'Braga'
            fact['place'] = origins.get(ancestor, f'{town}, {district}, Portugal')
    people.sort(key=lambda person: person['id'])
    return dict(title='Sete gerações de uma família fictícia', people=people, families=families)


def render():
    return tree.generate(family_data(), dt.date(2026, 12, 30), root='P-0001', fictional=True)
