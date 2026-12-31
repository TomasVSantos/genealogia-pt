"""Static contracts only. Actual model behaviour requires the trials in EVALUATION.md."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from tools.evaluate_journey import read_download
from common import DOCS, ROOT
from tools.journey import EN, PT


class JourneyTests(unittest.TestCase):
    def test_download_on_legacy_locale(self):
        class LegacyPath(type(Path())):
            def read_text(self, encoding='cp1252', **kwargs):
                return super().read_text(encoding=encoding, **kwargs)

        with TemporaryDirectory() as directory:
            file = LegacyPath(directory) / 'notebook.json'
            file.write_bytes('{"next":"João · Açores"}'.encode('utf-8'))
            self.assertEqual(read_download(file), {'next': 'João · Açores'})

    def test_self_contained_starters(self):
        for locale, prompt, requirements in [
            ('en', EN, ['Reply in English', 'one question', 'living people', 'namesakes',
                        'Never invent', 'anonymised excerpt', 'conflicts', 'Caderneta']),
            ('', PT, ['português europeu', 'uma pergunta', 'pessoas vivas', 'homónimos',
                      'Nunca inventes', 'excerto anonimizado', 'divergências', 'Caderneta']),
        ]:
            with self.subTest(locale=locale):
                home = (DOCS / locale / 'index.html').read_text(encoding='utf-8')
                readme = ROOT / ('README.en.md' if locale else 'README.md')
                self.assertEqual(readme.read_text(encoding='utf-8').split('```')[1].strip(), prompt)
                self.assertIn(f'<pre id="starter">{prompt}</pre>', home)
                readme = DOCS.parent / ('README.en.md' if locale else 'README.md')
                self.assertEqual(readme.read_text(encoding='utf-8').split('```')[1].strip(), prompt)
                self.assertIn('https://github.com/TomasVSantos/genealogia-pt', prompt)
                for reference in ('PROTOCOLO.md', 'metodo/', 'fontes/'):
                    self.assertIn(reference, prompt)
                fallback = 'If you cannot access it' if locale else 'Se não conseguires'
                self.assertIn(fallback, prompt)
                for rule in requirements:
                    self.assertIn(rule, prompt)
                for section in ('comecar', 'investigar', 'continuar'):
                    self.assertIn(f'href="#{section}"', home)
                    self.assertEqual(home.count(f'id="{section}"'), 1)
                self.assertIn('casos/oleiros.html', home)
                self.assertIn('casos/lisboa.html', home)
                self.assertIn('mailto:?', home)
