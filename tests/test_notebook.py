"""Portable field contract and offline browser-event simulation."""

import json
import re
import shutil
import subprocess
import unittest

from common import ROOT
from jsonschema import Draft202012Validator
from tools.notebook import notebook


class NotebookTests(unittest.TestCase):
    def test_language_independent_fields(self):
        schema = json.loads((ROOT / 'schemas/caderneta-v1.schema.json').read_text(encoding='utf-8'))
        Draft202012Validator.check_schema(schema)
        for en in (True, False):
            markup = notebook(en)
            fields = re.findall(r'data-note="(\w+)"', markup)
            self.assertCountEqual([*fields, 'format', 'version'], schema['required'])
            for key in fields:
                self.assertIn(f'for="note-{key}"', markup)
                self.assertIn(f'id="note-{key}"', markup)

    @unittest.skipUnless(shutil.which('node'), 'requires Node.js 18+')
    def test_local_handoff(self):
        subprocess.run(['node', 'tests/notebook.cjs'], cwd=ROOT, check=True)
