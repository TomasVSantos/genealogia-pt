"""Static contracts only. Actual model behaviour requires the trials in EVALUATION.md."""

import unittest
from common import DOCS
from tools.journey import EN, PT


class JourneyTests(unittest.TestCase):
    def test_self_contained_starters(self):
        for locale, prompt, requirements in [
            ('en', EN, ['Reply in English', 'one question', 'living people', 'namesakes',
                        'Never invent', 'anonymised excerpt', 'conflicts', 'Caderneta']),
            ('', PT, ['português europeu', 'uma pergunta', 'pessoas vivas', 'homónimos',
                      'Nunca inventes', 'excerto anonimizado', 'divergências', 'Caderneta']),
        ]:
            with self.subTest(locale=locale):
                home = (DOCS / locale / 'index.html').read_text(encoding='utf-8')
                self.assertIn(f'<pre id="starter">{prompt}</pre>', home)
                self.assertNotRegex(prompt.lower(), 'https?://|github')
                for rule in requirements:
                    self.assertIn(rule, prompt)
                for section in ('comecar', 'investigar', 'continuar'):
                    self.assertIn(f'href="#{section}"', home)
                    self.assertEqual(home.count(f'id="{section}"'), 1)
                self.assertIn('casos/oleiros.html', home)
                self.assertIn('casos/lisboa.html', home)
                self.assertIn('mailto:?', home)
