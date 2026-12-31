"""Research plans are private leads, never evidence."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from common import ROOT
from tools.benchmark import cohort, evaluate
from tools.research import plan, resume, variants, similarity

EXAMPLE = ROOT / 'exemplos/pesquisa.json'


class ResearchTests(unittest.TestCase):
    def setUp(self):
        self.case = json.loads(EXAMPLE.read_text(encoding='utf-8'))

    def test_expansion(self):
        forms = plan(self.case)['variants']
        self.assertEqual(forms[0], 'João Frederico Müller')
        self.assertIn('Johann Friedrich Mueller', forms)
        self.assertIn('Jean Frédéric Müller', forms)
        self.assertIn('João Frederico Miler', forms)
        self.assertIn('Ivan Petrov', variants('Иван Петров'))
        self.assertIn('Ana Silva Costa', variants('Ana Costa Silva'))
        self.assertIn('李明', variants('李明', aliases=['Li Ming']))
        self.assertEqual(len(set(forms)), len(forms))
        self.assertNotIn('John Smith', variants('João Smith'))

    def test_family_conflict(self):
        result = plan(self.case)
        first, other = result['candidates']
        self.assertEqual(first['candidate']['id'], 'B')
        self.assertEqual(first['matches'], ['year', 'mother'])
        self.assertIn('father', first['unknown'])
        self.assertEqual(other['conflicts'], ['mother'])
        self.assertEqual(result['check_next'], 'mother')
        self.assertEqual(result['record_to_check'], 'birth or baptism')
        self.assertIn('Lisboa', result['draft'])
        self.assertTrue(any('sibling' in q for q in result['pending']))

    def test_history(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'case.json'
            path.write_bytes(EXAMPLE.read_bytes())
            query = resume(path)['pending'][0]
            entry = dict(query=query, status='blocked', note='Viewer unavailable')
            result = resume(path, entry)
            self.assertNotIn(query, result['pending'])
            self.assertEqual(result['retry'][0]['query'], query)
            resume(path, dict(query=query, status='searched', note='No entry in range'))
            resume(path, dict(query='A', status='rejected', note='Different family'))
            result = resume(path)
            self.assertEqual(len(result['history']), 3)
            self.assertNotIn(query, result['pending'])
            self.assertFalse(result['retry'])
            self.assertEqual(result['rejected'][0]['id'], 'A')
            self.assertEqual(len(result['candidates']), 1)
            self.assertEqual(path.read_bytes(), EXAMPLE.read_bytes())
            with self.assertRaises(ValueError):
                resume(path, dict(status='found'))
            self.assertEqual(len(resume(path)['history']), 3)

    def test_history_keeps_unusual_line_separators(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'case.json'
            path.write_bytes(EXAMPLE.read_bytes())
            note = 'First line\u2028second line\x85third line\nfourth line'
            resume(path, dict(query='Pasted text', status='searched', note=note))
            resume(path, dict(query='Another', status='searched', note='No entry in range'))
            self.assertEqual([note, 'No entry in range'],
                             [entry['note'] for entry in resume(path)['history']])

    def test_privacy(self):
        for flag in (False, None, 'true', 1):
            with self.assertRaises(ValueError):
                plan(dict(self.case, deceased=flag))

    def test_case_attestation_cannot_override_living_person(self):
        for person in [self.case['target'], *self.case['network'], *self.case['candidates']]:
            person['deceased'] = False
            with self.assertRaises(ValueError):
                plan(self.case)
            del person['deceased']

    def test_output_does_not_depend_on_the_local_code_page(self):
        self.case['target']['name'] = 'Иван Петров'
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'case.json'
            path.write_text(json.dumps(self.case), encoding='utf-8')
            result = subprocess.run([sys.executable, str(ROOT / 'tools/research.py'), str(path)],
                                    env=dict(os.environ, PYTHONIOENCODING='cp1252', PYTHONUTF8='0'),
                                    capture_output=True, timeout=60)
        self.assertEqual(0, result.returncode, result.stderr.decode('utf-8', 'replace'))
        self.assertIn('Иван Петров', json.loads(result.stdout.decode('utf-8'))['variants'])

    def test_initials_and_ambiguity(self):
        self.assertGreater(similarity('A. Silva', 'Ana Maria Silva'),
                           similarity('A. Silva', 'Rui Silva'))
        result = evaluate([('1', 'A Silva', 'Ana Silva'), ('2', 'Artur Silva', 'Artur Silva')])
        self.assertEqual(result['tied_first'], 1)
        self.assertEqual(result['first'], 0)
        self.assertEqual(result['cases'], 1)
        wrong = evaluate([('1', 'Ana Silva', 'Ana Costa'), ('2', 'Ana Silva', 'Ana Silva')])
        self.assertEqual(wrong['wrong_first'], 1)

    def test_benchmark_filters(self):
        person = dict(id='1', knownName={'en': 'A'}, fullName={'en': 'Ana'},
                      birth={'year': '1850'}, death={'date': '1920-01-01'})
        self.assertEqual(cohort({'laureates': [person, dict(person, death={}),
                                              dict(person, birth={'year': '1950'}), {}]}),
                         [('1', 'A', 'Ana')])

    def test_illegible_parent_does_not_promote_unrelated_person(self):
        for marker in ('[…]', '[ilegível]', '[ilegível: 3 palavras]'):
            with self.subTest(marker=marker):
                target = {'name': 'Ana Silva', 'mother': marker}
                candidates = [{'name': 'Rui Costa', 'mother': marker},
                              {'name': 'Ana Silva', 'mother': 'Maria'}]
                result = plan(dict(deceased=True, target=target, candidates=candidates))
                self.assertEqual(result['candidates'][0]['candidate'], candidates[1])
                for row in result['candidates']:
                    self.assertIn('mother', row['unknown'])

    def test_imported_rejections_require_evidence(self):
        entry = dict(status='rejected', query='A', date='1900-01-01', note='Different parents')
        for change in (dict(note=' '), dict(date='invalid'), dict(query='missing')):
            with self.assertRaises(ValueError):
                plan(dict(self.case, history=[dict(entry, **change)]))
        for key in ('date', 'note'):
            with self.assertRaises(ValueError):
                plan(dict(self.case, history=[{k: v for k, v in entry.items() if k != key}]))

    def test_latest_search_state(self):
        query = plan(self.case)['pending'][0]
        self.case['history'] = []
        for status in ('searched', 'blocked', 'transcribe', 'blocked', 'found'):
            self.case['history'].append(dict(query=query, date='1900-01-01', note='test', status=status))
            result = plan(self.case)
            self.assertEqual(bool(result['retry']), status == 'blocked')
            self.assertNotIn(query, result['pending'])

    def test_tied_wrong_names_are_a_miss(self):
        result = evaluate([('1', 'A Silva', 'Rui Costa'), ('2', 'Ana Silva', 'Ana Silva'),
                           ('3', 'Artur Silva', 'Artur Silva')])
        self.assertEqual(result['wrong_first'], 1)
        self.assertEqual(result['tied_first'], 0)
