"""The single-file tree: one file, no network, with living people left out."""

from __future__ import annotations

import datetime as dt
import json
import re
import tempfile
import unittest
from pathlib import Path

from common import ROOT, load_json, schema

from tools import demo
import tools.tree as tree
from jsonschema import Draft202012Validator

EXAMPLE = ROOT / 'exemplos' / 'familia.json'
COMMITTED = ROOT / 'exemplos' / 'arvore.html'
TODAY = dt.date(2026, 12, 29)
NAMES = ('Manuel Augusto Crespo', 'Luciano António Crespo', 'Maria do Carmo da Cruz',
         'João', 'Ana de Jesus')


def test_family(people: list[dict] | None = None,
                     families: list[dict] | None = None) -> dict:
    """Bento Jatobá was born in 1880 and has no death record: by the rules, he has died."""
    bento = {'id': 'P-0001', 'name': 'Bento', 'surname': 'Jatobá', 'sex': 'M',
             'events': [{'type': 'birth', 'gedcom': 'BIRT', 'date': '1880-05-02',
                          'qualifier': 'exact'}]}
    return {'people': [bento] + (people or []), 'families': families or []}


class FictionalDemo(unittest.TestCase):
    def test_connected_family_with_gaps(self):
        data = demo.family_data()
        Draft202012Validator(schema('familia.schema.json')).validate(data)
        self.assertEqual([], tree.validate(data))
        slots = tree.ancestors(tree.model(data), 'P-0001', 6)
        self.assertEqual(len(data['people']), len(slots))
        self.assertEqual(7, max(slots).bit_length())
        self.assertTrue(80 < len(slots) < 127)
        self.assertTrue(any(len(p['events']) == 1 for p in data['people']))
        self.assertFalse(data.get('sources'))
        html = demo.render()
        self.assertIn('Família fictícia', html)
        self.assertEqual(len(slots) - 1, html.count('class="slice '))
        self.assertNotIn('sem dados inventados', html)


class File(unittest.TestCase):
    def test_writes_one_file_and_only_one(self):
        with tempfile.TemporaryDirectory() as folder:
            destination = Path(folder) / 'arvore.html'
            self.assertEqual(0, tree.main([str(EXAMPLE), '-o', str(destination), '--today', '2026-12-29']))
            self.assertEqual(['arvore.html'], sorted(p.name for p in Path(folder).iterdir()))
            self.assertGreater(destination.stat().st_size, 4000)

    def test_opens_without_loading_anything_external(self):
        text = COMMITTED.read_text(encoding='utf-8')
        self.assertNotIn('src=', text, 'the page must not load anything from outside')
        self.assertNotIn('<link', text)
        self.assertNotIn('@import', text)
        external = re.findall(r'<a ([^>]*)href="(https?://[^"]+)"', text)
        self.assertTrue(external, 'the citations should be openable')
        for attributes, link in external:
            with self.subTest(link=link):
                self.assertIn('class="source-link"', attributes)

    def test_is_small_and_repeatable(self):
        data = load_json(EXAMPLE)
        self.assertEqual(tree.generate(data, TODAY), tree.generate(data, TODAY))
        # Keep the original viewer budget and account separately for the embedded maps.
        html = COMMITTED.read_text(encoding='utf-8')
        maps = re.search(r'<section id="map".*?</section>', html, re.S).group()
        self.assertLess(len(maps.encode()), 100_000)
        self.assertLess(len(html.replace(maps, '').encode()), 300_000)

    def test_committed_example_is_up_to_date(self):
        """The committed file must be exactly what the program writes."""
        text = COMMITTED.read_text(encoding='utf-8')
        match = re.search(r'Limite aplicado em (\d{4}-\d{2}-\d{2})', text)
        self.assertIsNotNone(match, 'the footer should date the privacy filter')
        expected = tree.generate(load_json(EXAMPLE), dt.date.fromisoformat(match.group(1)))
        self.assertEqual(expected, text, 'corra tools/tree.py outra vez')


class Views(unittest.TestCase):
    def test_cover_and_theme_travel_with_the_file(self):
        text = tree.generate(load_json(EXAMPLE), TODAY)
        self.assertEqual(2, text.count('data:font/woff2;base64,'))
        self.assertIn('data:image/webp;base64,', text)
        self.assertIn('SIL OPEN FONT LICENSE', text)
        for view in ('home', 'fan', 'tree', 'map', 'cards', 'timeline'):
            self.assertIn(f'href="#{view}"', text)
            self.assertIn(f'<section id="{view}"', text)

    def test_the_five_people_of_the_example(self):
        text = COMMITTED.read_text(encoding='utf-8')
        for name in NAMES:
            with self.subTest(name=name):
                self.assertIn(name, text)

    def test_legend_names_the_three_statuses(self):
        text = COMMITTED.read_text(encoding='utf-8')
        for status_ in ('documentado', 'provável', 'hipótese'):
            with self.subTest(status=status_):
                self.assertIn(f'<b>{status_}</b>', text)

    def test_status_comes_from_the_source_level(self):
        family = tree.model(load_json(EXAMPLE))
        statuses = {person: tree.status(family['people'][person], family['sources'])
                   for person in ('P-0001', 'P-0002', 'P-0004')}
        self.assertEqual({'P-0001': 'probable', 'P-0002': 'hypothesis', 'P-0004': 'documented'},
                         statuses)

    def test_surname_already_in_the_name_is_not_repeated(self):
        self.assertEqual('Ana Crespo', tree.name({'name': 'Ana Crespo', 'surname': 'Crespo'}))
        self.assertEqual('Ana Crespo', tree.name({'name': 'Ana', 'surname': 'Crespo'}))
        self.assertEqual('Ana', tree.name({'name': 'Ana'}))

    def test_fan_centres_on_the_chosen_person(self):
        data = load_json(EXAMPLE)
        family = tree.model(data)
        slots = tree.ancestors(family, 'P-0004')
        self.assertEqual('P-0004', slots[1])
        self.assertEqual('P-0005', slots[3], 'the mother is slot 3')
        self.assertNotIn(2, slots, 'the father is not named in the entry')

    def test_fan_root_can_change_person(self):
        text = tree.generate(load_json(EXAMPLE), TODAY, root='P-0004')
        self.assertIn('Leque dos ascendentes de João', text)
        self.assertIn('Ana de Jesus — ligação documentado', text)

    def test_timeline_axis_reaches_the_last_document(self):
        data = test_family()
        data['people'][0]['events'].append({'type': 'other', 'gedcom': 'EVEN', 'date': '1950'})
        text = tree.generate(data, TODAY)
        left, width = map(float, re.search(r'left:([\d.]+)%;width:([\d.]+)%', text).groups())
        self.assertLessEqual(left + width, 100)
        self.assertIn('max="1952"', text)

    def test_dated_baptism_counts_when_the_birth_has_no_date(self):
        data = test_family()
        data['people'][0]['events'] = [
            {'type': 'birth', 'gedcom': 'BIRT', 'place': 'Oleiros'},
            {'type': 'baptism', 'gedcom': 'BAPM', 'date': '1880-05-09'}]
        text = tree.generate(data, TODAY)
        self.assertIn('data-birth="1880"', text)
        self.assertNotIn('Sem datas conhecidas', text)

    def test_timeline_has_a_year_control(self):
        text = COMMITTED.read_text(encoding='utf-8')
        self.assertRegex(text, r'<input type="range" id="year" min="\d{4}" max="\d{4}"')
        self.assertIn('data-birth="1875"', text)

    def test_marriage_is_on_both_cards_and_counts_once(self):
        data = test_family(
            [{'id': 'P-0002', 'name': 'Rita', 'events': [
                {'type': 'death', 'gedcom': 'DEAT', 'date': '1950'}]}],
            [{'id': 'F-0001', 'husband_id': 'P-0001', 'wife_id': 'P-0002',
              'marriage': {'date': '1905-06-07', 'place': 'Oleiros', 'source': '1'}}])
        data['sources'] = [{'id': '1', 'title': 'Livro de casamentos', 'note': 'Nível: imagem'}]
        self.assertEqual([], tree.validate(data))
        text = tree.generate(data, TODAY)
        self.assertEqual(2, text.count('<td>07/06/1905</td>'))
        self.assertEqual(2, text.count('Livro de casamentos'))
        self.assertLess(text.index('<th>Casamento</th>', text.index('id="P-0002"')),
                        text.index('<th>Óbito</th>'))
        self.assertEqual(['2', '3', '1', '1'], re.findall(r'<dd>([0-9]+)</dd>', text))
        data['sources'] = []
        self.assertTrue(any('F-0001' in problem for problem in tree.validate(data)))

    def test_map_uses_birthplaces_without_coordinates_or_private_records(self):
        data = load_json(EXAMPLE)
        data['people'].append(dict(id='P-9999', name='Private', events=[
            dict(type='birth', date='2020', place='Salvador, Bahia, Brasil')]))
        html = tree.generate(data, TODAY)
        atlas = re.search(r'<section id="map".*?</section>', html, re.S).group()
        self.assertIn('Portugal <b>2</b>', atlas)
        self.assertIn('Sem país identificado <b>3</b>', atlas)
        self.assertIn('Oleiros <b>1</b>', atlas)
        self.assertNotIn('Salvador', atlas)
        self.assertNotIn('P-9999', html)
        self.assertIn('Brasil <b>', demo.render())

    def test_map_finds_every_municipality(self):
        rows = load_json(ROOT / 'tools' / 'raizes' / 'municipalities.json')
        self.assertEqual(308, len(rows))
        twice = {'Lagoa', 'Calheta'}
        self.assertEqual(306, len({row[0] for row in rows}))
        places = [f'{row[0]}, Distrito, Portugal' for row in rows if row[0] not in twice]
        places += ['Lagoa, Faro, Portugal', 'Lagoa, Açores, Portugal', 'Calheta, Funchal, Portugal',
                   'Calheta, Açores, Portugal', 'Setúbal, Setúbal, Portugal', 'Aljezur, Faro, Portugal']
        family = {'people': {str(i): {'name': 'Ana', 'events': [{'type': 'birth', 'place': place}]}
                             for i, place in enumerate(places)}}
        atlas = tree.municipalities(family, list(family['people']))
        self.assertNotIn('Sem concelho identificado', atlas)
        # Setúbal and Aljezur are there twice, with and without the accent, and take one pin each.
        self.assertEqual(308, atlas.count('<button data-town='))
        family['people'] = {'1': {'name': 'Ana', 'events': [{'type': 'birth', 'place': 'Lagoa, Lisboa, Portugal'}]}}
        self.assertIn('Sem concelho identificado', tree.municipalities(family, ['1']))


class Privacy(unittest.TestCase):
    def test_cover_counts_only_visible_records_and_their_citations(self):
        data = test_family([{'id': 'P-0002', 'name': 'Rita', 'events': [
            {'type': 'birth', 'date': '1990', 'place': 'Local privado', 'source': '1'}]}])
        data['sources'] = [{'id': '1', 'title': 'Fonte privada'}]
        data['title'] = 'A & B <teste>'
        text = tree.generate(data, TODAY)
        self.assertIn('<p>A &amp; B &lt;teste&gt;</p>', text)
        self.assertNotIn('Local privado', text)
        self.assertNotIn('Fonte privada', text)
        self.assertEqual(['1', '1', '0', '0'], re.findall(r'<dd>([0-9]+)</dd>', text))

    def test_living_people_are_left_out(self):
        data = test_family([{'id': 'P-0002', 'name': 'Rita', 'surname': 'Curió',
                                   'sex': 'F', 'events': [
                                       {'type': 'birth', 'gedcom': 'BIRT',
                                        'date': '1990-01-09', 'qualifier': 'exact'}]}])
        text = tree.generate(data, TODAY)
        self.assertIn('Bento', text)
        self.assertNotIn('Rita', text)
        self.assertIn('1 pessoa viva não é mostrada', text)
        with_living = tree.generate(data, TODAY, include_living=True)
        self.assertIn('Rita', with_living)

    def test_marriage_to_someone_left_out_is_left_out(self):
        data = test_family(
            [{'id': 'P-0002', 'name': 'Rita', 'events': []}],
            [{'id': 'F-0001', 'husband_id': 'P-0001', 'wife_id': 'P-0002',
              'marriage': {'date': '1955', 'place': 'Local privado', 'source': '1'}}])
        data['sources'] = [{'id': '1', 'title': 'Casamento de Bento e Rita'}]
        self.assertNotIn('Local privado', tree.generate(data, TODAY))
        self.assertNotIn('Rita', tree.generate(data, TODAY))
        self.assertIn('Local privado', tree.generate(data, TODAY, include_living=True))

    def test_parent_of_someone_born_over_the_limit_counts_as_deceased(self):
        data = test_family([{'id': 'P-0002', 'name': 'Rita', 'sex': 'F', 'events': []}],
                                 [{'id': 'F-0001', 'wife_id': 'P-0002', 'children': ['P-0001']}])
        family = tree.model(data)
        self.assertTrue(tree.deceased(family['people']['P-0002'], family, TODAY))

    def test_footer_states_the_limit_and_the_date(self):
        text = COMMITTED.read_text(encoding='utf-8')
        self.assertIn(f'nasceu há menos de {tree.LIVING_LIMIT} anos', text)
        self.assertRegex(text, r'Limite aplicado em \d{4}-\d{2}-\d{2}')


class Data(unittest.TestCase):
    def test_example_validates_against_the_schema(self):
        validator = Draft202012Validator(schema('familia.schema.json'))
        errors = sorted(validator.iter_errors(load_json(EXAMPLE)), key=lambda e: list(e.path))
        self.assertEqual([], [f'{list(e.path)}: {e.message}' for e in errors])

    def test_dates_in_the_schema_formats(self):
        self.assertEqual((1875, 1875, '20/03/1875'), tree.read_date('1875-03-20'))
        self.assertEqual((1899, 1899, '26/11/1899'), tree.read_date('26/11/1899'))
        self.assertEqual((1866, 1866, 'cerca de 1866'), tree.read_date('1866', 'approximate'))
        self.assertEqual((1893, 1895, '1893–1895'), tree.read_date('1893-1895'))
        self.assertEqual((None, None, ''), tree.read_date(''))

    def test_impossible_date_is_an_error(self):
        def problems(date):
            data = test_family(families=[{'id': 'F-0001', 'husband_id': 'P-0001',
                                          'marriage': {'date': date}}])
            data['people'][0]['events'][0]['date'] = date
            return tree.validate(data)
        for date in ('31/02/1900', '1900-02-29', '1875-13-01', '00/05/1875', '1895-1893'):
            with self.subTest(date=date):
                self.assertEqual([f'P-0001: impossible date {date}',
                                  f'F-0001: impossible date {date}'], problems(date))
        for date in ('29/02/1896', '29/02/1500', '1893-1895', '1893-1893', '1875', 'Março de 1875'):
            with self.subTest(date=date):
                self.assertEqual([], problems(date))

    def test_reference_to_missing_source_is_an_error(self):
        data = {'people': [{'id': 'P-0001', 'name': 'Bento', 'events': [
            {'type': 'birth', 'gedcom': 'BIRT', 'date': '1880', 'source': '99'}]}],
            'families': []}
        self.assertTrue(any('99' in problem for problem in tree.validate(data)))


if __name__ == '__main__':
    unittest.main()
