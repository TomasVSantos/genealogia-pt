"""Tests of the GEDCOM generator and validator."""

from __future__ import annotations

import json
import re
import unittest

from common import ROOT

import tools.gedcom as gedcom

DATA = json.loads((ROOT / 'exemplos' / 'familia.json').read_text(encoding='utf-8'))


class DateTests(unittest.TestCase):
    def test_date_with_slashes(self):
        self.assertEqual('26 NOV 1899', gedcom.gedcom_date('26/11/1899'))

    def test_range_cannot_end_before_it_starts(self):
        with self.assertRaises(ValueError):
            gedcom.gedcom_date('1895-1893')

    def test_iso_date(self):
        self.assertEqual('27 MAR 1875', gedcom.gedcom_date('1875-03-27'))

    def test_approximate(self):
        self.assertEqual('ABT 1866', gedcom.gedcom_date('1866', 'approximate'))

    def test_bounds(self):
        self.assertEqual('BEF 1911', gedcom.gedcom_date('1911', 'before'))
        self.assertEqual('AFT 1893', gedcom.gedcom_date('1893', 'after'))

    def test_range(self):
        self.assertEqual('BET 1893 AND 1895', gedcom.gedcom_date('1893-1895'))

    def test_invalid_date_fails(self):
        with self.assertRaises(ValueError):
            gedcom.gedcom_date('39 do segundo mês')

    def test_invalid_month_fails(self):
        with self.assertRaises(ValueError):
            gedcom.gedcom_date('01/13/1900')

    def test_nonexistent_day_fails(self):
        for data in ('45/01/1900', '1900-02-31', '29/02/1900', '00/05/1880'):
            with self.subTest(data), self.assertRaises(ValueError):
                gedcom.gedcom_date(data)

    def test_leap_year(self):
        self.assertEqual('29 FEB 1896', gedcom.gedcom_date('29/02/1896'))

    def test_julian_leap_year(self):
        """1500 was a leap year in the Julian calendar, used in Portugal until 1582."""
        self.assertEqual('29 FEB 1500', gedcom.gedcom_date('29/02/1500'))


class NameTests(unittest.TestCase):
    def test_does_not_invent_a_surname(self):
        self.assertEqual('Maria da Conceição', gedcom._gedcom_name({'name': 'Maria da Conceição'}))

    def test_compound_surname_stays_whole(self):
        for name in ('João', 'João Dias Antunes'):
            with self.subTest(name):
                self.assertEqual('João /Dias Antunes/',
                                 gedcom._gedcom_name({'name': name, 'surname': 'Dias Antunes'}))

    def test_name_already_with_slashes(self):
        self.assertEqual('João /Ferreira/', gedcom._gedcom_name({'name': 'João /Ferreira/'}))


class ValidationTests(unittest.TestCase):
    def test_example_is_valid(self):
        self.assertEqual([], gedcom.validate(DATA))

    def test_detects_missing_reference(self):
        data = json.loads(json.dumps(DATA))
        data['families'][0]['husband_id'] = 'P-9999'
        problems = gedcom.validate(data)
        self.assertTrue(any('does not exist' in p for p in problems))

    def test_detects_duplicate_identifiers(self):
        data = json.loads(json.dumps(DATA))
        data['people'][1]['id'] = data['people'][0]['id']
        self.assertTrue(any('duplicate' in p for p in gedcom.validate(data)))

    def test_detects_child_in_two_families(self):
        data = json.loads(json.dumps(DATA))
        data['families'].append({'id': 'F-0003', 'husband_id': 'P-0002',
                                  'children': ['P-0001']})
        self.assertTrue(any('as a child in' in p for p in gedcom.validate(data)))

    def test_detects_family_without_spouses(self):
        data = json.loads(json.dumps(DATA))
        data['families'].append({'id': 'F-0004', 'children': []})
        self.assertTrue(any('without any spouse' in p for p in gedcom.validate(data)))

    def test_detects_missing_source(self):
        data = json.loads(json.dumps(DATA))
        data['people'][0]['events'][0]['source'] = '99'
        data['families'][0]['marriage'] = {'source': '98'}
        self.assertEqual(['F-0001: cites source 98, which is not in the file',
                          'P-0001: cites source 99, which is not in the file'],
                         gedcom.validate(data))

    def test_detects_invalid_marriage_date(self):
        data = json.loads(json.dumps(DATA))
        data['families'][0]['marriage'] = {'date': '31/02/1874'}
        self.assertEqual(['F-0001: invalid day: 31/02/1874'], gedcom.validate(data))


class GenerationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ged = gedcom.generate(DATA)
        cls.lines = cls.ged.replace('\r\n', '\n').split('\n')

    def test_minimal_structure(self):
        self.assertTrue(self.ged.startswith('0 HEAD'))
        self.assertEqual('0 TRLR', self.lines[-2])
        self.assertIn('1 CHAR UTF-8', self.lines)
        self.assertIn('2 VERS 5.5.1', self.lines)

    def test_header_names_a_submitter_and_no_made_up_date(self):
        header = self.ged.split('\r\n0 ')[0]
        self.assertIn('1 SUBM @U1@', header)
        self.assertIn('0 @U1@ SUBM\r\n1 NAME ', self.ged)
        self.assertNotIn('1 DATE', header)

    def test_levels_are_consecutive(self):
        previous = 0
        for line in self.lines:
            if not line.strip():
                continue
            level = int(line.split(' ', 1)[0])
            self.assertLessEqual(level - previous, 1, f'level jump in: {line!r}')
            previous = level

    def test_all_references_are_defined(self):
        defined = set(re.findall(r'^0 @([A-Za-z0-9_]+)@', self.ged, re.M))
        used = set(re.findall(r'@([A-Za-z0-9_]+)@', self.ged))
        self.assertEqual(set(), used - defined, 'reference to an undefined object')

    def test_one_record_per_person(self):
        individuals = re.findall(r'^0 @(P[0-9]+)@ INDI', self.ged, re.M)
        self.assertEqual(len(DATA['people']), len(individuals))

    def test_does_not_invent_a_father(self):
        """João's family has only a wife and a child: the generator must not create a husband."""
        block = self.ged.split('0 @F0002@ FAM')[1].split('0 @')[0]
        self.assertIn('1 WIFE', block)
        self.assertNotIn('1 HUSB', block)
        self.assertNotIn('UNKNOWN', self.ged)

    def test_generic_event_says_what_it_is(self):
        data = {'people': [{'id': 'P-0001', 'name': 'Ana', 'events': [
            {'type': 'exposure', 'gedcom': 'EVEN', 'date': '1790-10-12'},
            {'type': 'baptism', 'gedcom': 'BAPM', 'date': '1790-10-13'}]}]}
        ged = gedcom.generate(data)
        self.assertIn('1 EVEN\r\n2 TYPE exposição\r\n2 DATE 12 OCT 1790\r\n', ged)
        self.assertEqual(1, ged.count('2 TYPE'))

    def test_marriage_of_one_person_is_a_generic_event(self):
        """GEDCOM 5.5.1 has no MARR under INDI."""
        data = {'people': [{'id': 'P-0001', 'name': 'Ana', 'events': [
            {'type': 'marriage', 'gedcom': 'MARR', 'date': '1874-05-02'}]}]}
        ged = gedcom.generate(data)
        self.assertIn('1 EVEN\r\n2 TYPE casamento\r\n2 DATE 02 MAY 1874\r\n', ged)
        self.assertNotIn('MARR', ged)

    def test_source_linked_to_the_baptism(self):
        self.assertIn('2 SOUR @S2@', self.ged)
        self.assertIn('3 PAGE fl. 1v', self.ged)

    def test_marriage_known_only_by_its_source_is_kept(self):
        data = json.loads(json.dumps(DATA))
        data['families'][0]['marriage'] = {'source': '1'}
        self.assertIn('1 MARR\r\n2 SOUR @S1@\r\n', gedcom.generate(data))

    def test_repository_file_is_up_to_date(self):
        current = (ROOT / 'exemplos' / 'familia.ged').read_text(encoding='utf-8')
        self.assertEqual(self.ged.replace(chr(13), ''), current.replace(chr(13), ''),
                         'exemplos/familia.ged desactualizado: corra tools/gedcom.py')

    def test_long_note_is_continued_without_losing_text(self):
        note = 'Assento lido na imagem, com o nome da avó materna. ' * 12 + 'arquivo@exemplo.pt ' * 30
        data = json.loads(json.dumps(DATA))
        data['sources'][0]['note'] = note
        lines = gedcom.generate(data).split('\r\n')
        self.assertLessEqual(max(map(len, lines)), 255)
        start = next(i for i, line in enumerate(lines) if line.startswith('1 NOTE'))
        parts = [lines[start].removeprefix('1 NOTE ')]
        for line in lines[start + 1:]:
            if not line.startswith('2 CONC '):
                break
            parts.append(line.removeprefix('2 CONC '))
        self.assertGreater(len(parts), 2)
        for part in parts:
            self.assertEqual(part.strip(), part)
            self.assertEqual(0, part.count('@') % 2)
        self.assertEqual(note.strip(), ''.join(parts).replace('@@', '@'))


if __name__ == '__main__':
    unittest.main()
