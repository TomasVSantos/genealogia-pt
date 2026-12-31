"""Finder suggestions must remain traceable to reviewed source entries."""

import json
import re
import unittest
from html import unescape

from common import all_sources
from tools.finder import PARISHES, finder


class FinderTests(unittest.TestCase):
    def test_examples_are_local_and_dates_are_documented(self):
        sources = {s['id']: s for s in all_sources()}
        for key, (parish, start, end) in PARISHES.items():
            with self.subTest(key=key):
                entry = sources[key]
                self.assertEqual('Parish', entry['category'])
                self.assertIn(parish, entry['coverage'])
                self.assertRegex(entry['coverage'], f'{start}(?:–| a | e ){end}')

    def test_locales_use_identical_verified_routes(self):
        sources = all_sources()
        by_id = {s['id']: s for s in sources}
        def routes(en):
            html = finder(sources, en)
            self.assertIn('Find an archive' if en else 'Onde procurar', html)
            return json.loads(unescape(re.search(r'data-routes="([^"]+)"', html)[1]))
        pt = routes(False)
        self.assertEqual(pt, routes(True))
        for key, route in pt.items():
            with self.subTest(key=key):
                for field in ('url', 'checked', 'level', 'name', 'region'):
                    self.assertEqual(by_id[key][field], route[field])
        self.assertIn('casamento', pt['registo-civil']['marriage'])
        self.assertIn(pt['registo-civil']['marriage'], by_id['registo-civil']['links'])
        self.assertEqual(18, len({pt[key]['region'] for key in PARISHES}))

    def test_islands_are_offered_with_their_region(self):
        html = finder(all_sources(), False)
        for place in ('Pico, Açores', 'Santa Maria, Açores', 'Porto Santo, Madeira'):
            self.assertIn(f'<option value="{place}">', html)
