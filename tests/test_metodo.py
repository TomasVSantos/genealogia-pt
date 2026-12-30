"""Tests of the method, the getting-started block, the cases and the agent skill."""

from __future__ import annotations

import re
import unittest

from common import ROOT, markdown_files, all_sources

import tools.build as build

MODULES = sorted((ROOT / 'metodo').glob('[0-9][0-9]-*.md'))
CASES = [f for f in sorted((ROOT / 'casos').glob('*.md')) if f.stem != 'README']
PROTOCOL = ROOT / 'PROTOCOLO.md'
READMES = (ROOT / 'README.md', ROOT / 'README.en.md')
BLOCKS = re.compile(r'```\n([^\n`]+\nhttps://github\.com/TomasVSantos/genealogia-pt\n.*?)```', re.S)


def block(path) -> str:
    """The block that gets sent, between the fences of the file."""
    found = BLOCKS.search(path.read_text(encoding='utf-8'))
    assert found, f'{path.name} no longer has the getting-started block'
    return found.group(1).strip('\n')


RE_DATE_LONG = r'em \d{1,2} de [a-zçãéíóúâêô]+ de \d{4}'
RE_DATE_ISO = r'em \d{4}-\d{2}-\d{2}'
RE_DATE_YEAR = r'em \d{4}\b'
RE_DATE_SLASH = r'em \d{1,2}/\d{1,2}/\d{4}'
LIMIT_MARKERS = (
    'o que falta', 'não permite concluir', 'não prova', 'em conflito', 'não se conseguiu',
    'não confirmad', 'por confirmar', 'em aberto', 'desconheço', 'não foi possível',
)


class MethodTests(unittest.TestCase):
    def test_fourteen_modules_exist(self):
        self.assertEqual(14, len(MODULES), [m.name for m in MODULES])

    def test_modules_have_title_and_length(self):
        for file in MODULES:
            with self.subTest(module=file.name):
                text = file.read_text(encoding='utf-8')
                self.assertTrue(text.startswith('# '), 'the module should start with a title')
                self.assertGreater(len(text), 2500, 'module too short to be useful')

    def test_every_module_has_an_english_edition(self):
        english = {f.stem for f in (ROOT / 'metodo' / 'en').glob('[0-9][0-9]-*.md')}
        for file in MODULES:
            with self.subTest(module=file.name):
                self.assertIn(file.stem, english)

    def test_index_lists_every_module(self):
        index = (ROOT / 'metodo' / 'README.md').read_text(encoding='utf-8')
        for file in MODULES:
            with self.subTest(module=file.name):
                self.assertIn(file.name, index)

    def test_level_scale_is_defined(self):
        index = (ROOT / 'metodo' / 'README.md').read_text(encoding='utf-8')
        for level in ('imagem', 'registo', 'catálogo', 'informação', 'bloqueado'):
            with self.subTest(level=level):
                self.assertIn('`' + level + '`', index)

    def test_modules_end_with_a_next_step(self):
        without_next_step = []
        for file in MODULES[:-1]:
            text = file.read_text(encoding='utf-8').lower()
            if 'próximo passo' not in text:
                without_next_step.append(file.name)
        self.assertEqual([], without_next_step)


class StartBlockTests(unittest.TestCase):
    """One block, and the assistant fetches the rest from the repository."""

    TARGETS = ('AGENTS.md', 'PROTOCOLO.md', 'metodo/README.md', 'skills/genealogia-pt/SKILL.md')

    def test_each_readme_has_exactly_one_block(self):
        for path in READMES:
            with self.subTest(readme=path.name):
                self.assertEqual(1, len(BLOCKS.findall(path.read_text(encoding='utf-8'))))

    def test_block_does_not_start_like_a_url(self):
        """iOS Safari percent-encodes copied text that starts with a URL scheme."""
        for path in (ROOT / 'README.md', ROOT / 'README.en.md'):
            with self.subTest(readme=path.name):
                self.assertNotRegex(block(path), r'^[A-Za-z][A-Za-z0-9+.-]*:')

    def test_block_points_to_existing_files(self):
        text = block(ROOT / 'README.md')
        for target in self.TARGETS:
            with self.subTest(target=target):
                self.assertIn(target, text)
                self.assertTrue((ROOT / target).is_file(), f'{target} does not exist')

    def test_block_forbids_invention_and_asks_for_one_question(self):
        text = block(ROOT / 'README.md').lower()
        self.assertIn('não inventes', text)
        self.assertIn('uma pergunta de cada vez', text)
        self.assertIn('a tua primeira resposta é uma pergunta', text)

    def test_readme_block_and_module_00_block_are_the_same(self):
        """Whoever pastes the guide instead of the README must find the same sentence."""
        self.assertEqual(block(ROOT / 'README.md'),
                         block(ROOT / 'metodo' / '00-como-usar.md'))

    def test_site_publishes_the_block_from_the_readme(self):
        """The Começar page and the README must not diverge: it is the same text."""
        self.assertEqual(block(ROOT / 'README.md'), build.start_block())


class CaseTests(unittest.TestCase):
    def test_six_cases_exist(self):
        self.assertEqual(6, len(CASES), [c.name for c in CASES])

    def test_case_has_a_consultation_date(self):
        for file in CASES:
            with self.subTest(case=file.name):
                text = file.read_text(encoding='utf-8')
                has_date = any(re.search(pattern, text)
                               for pattern in (RE_DATE_LONG, RE_DATE_ISO, RE_DATE_YEAR, RE_DATE_SLASH))
                self.assertTrue(has_date, 'missing access date')
                self.assertRegex(text.lower(), r'consult|verifica', 'missing verification word')

    def test_case_says_what_is_missing(self):
        for file in CASES:
            with self.subTest(case=file.name):
                text = file.read_text(encoding='utf-8').lower()
                self.assertTrue(any(m in text for m in LIMIT_MARKERS),
                                'the case should say what was not proven')

    def test_cases_cover_the_requested_situations(self):
        names = {c.stem for c in CASES}
        for expected in ('oleiros', 'lisboa', 'ilhas', 'emigrantes', 'moncao', 'sinal'):
            with self.subTest(case=expected):
                self.assertIn(expected, names)


class SkillTests(unittest.TestCase):
    def test_valid_frontmatter(self):
        text = (ROOT / 'skills' / 'genealogia-pt' / 'SKILL.md').read_text(encoding='utf-8')
        self.assertTrue(text.startswith('---\n'), 'frontmatter ausente')
        block = text.split('---')[1]
        name = re.search(r'^name:\s*(\S+)$', block, re.M)
        description = re.search(r'^description:\s*(.+)$', block, re.M)
        self.assertIsNotNone(name)
        self.assertIsNotNone(description)
        self.assertRegex(name.group(1), r'^[a-z0-9]+(-[a-z0-9]+)*$')
        self.assertLessEqual(len(description.group(1)), 1024)

    def test_name_matches_the_directory(self):
        folder = ROOT / 'skills' / 'genealogia-pt'
        text = (folder / 'SKILL.md').read_text(encoding='utf-8')
        name = re.search(r'^name:\s*(\S+)$', text.split('---')[1], re.M).group(1)
        self.assertEqual(folder.name, name)

    def test_skill_references_exist(self):
        folder = ROOT / 'skills' / 'genealogia-pt'
        text = (folder / 'SKILL.md').read_text(encoding='utf-8')
        targets = re.findall(r'\((referencias/[^)]+)\)', text)
        self.assertTrue(targets, 'the skill should point to the references')
        for target in targets:
            with self.subTest(reference=target):
                self.assertTrue((folder / target).exists())

    def test_skill_cites_real_sources(self):
        text = (ROOT / 'skills' / 'genealogia-pt' / 'referencias' / 'fontes.md').read_text(
            encoding='utf-8')
        ids = {f['id'] for f in all_sources()}
        cited = set(re.findall(r'^\| `([a-z0-9-]+)` \|', text, re.M))
        self.assertTrue(cited, 'the skill table should cite identifiers')
        self.assertEqual(set(), cited - ids, 'the skill cites sources that do not exist')


class ProtocolTests(unittest.TestCase):
    """The protocol is the canonical text; the skill points to it and does not repeat it."""

    PROTOCOL = ROOT / 'PROTOCOLO.md'
    SKILL = ROOT / 'skills' / 'genealogia-pt' / 'SKILL.md'
    QUESTIONS = ('Onde está?', 'Quem leu?', 'O que é que isto prova')
    LEVELS = ('imagem', 'registo', 'catálogo', 'informação', 'bloqueado')

    def test_pasted_alone_opens_with_a_question(self):
        text = self.PROTOCOL.read_text(encoding='utf-8').lower()
        self.assertIn('a tua primeira resposta é uma pergunta', text)
        self.assertIn('uma pergunta de cada vez', text)
        self.assertIn('não resumas', text)

    def test_protocol_and_skill_agree_on_the_three_questions(self):
        for file in (self.PROTOCOL, self.SKILL):
            text = file.read_text(encoding='utf-8')
            for question in self.QUESTIONS:
                with self.subTest(file=file.name, question=question):
                    self.assertIn(question, text, 'the two versions diverged')

    def test_protocol_and_skill_agree_on_the_five_levels(self):
        for file in (self.PROTOCOL, self.SKILL):
            text = file.read_text(encoding='utf-8')
            for level in self.LEVELS:
                with self.subTest(file=file.name, level=level):
                    self.assertIn('`' + level + '`', text, 'the two versions diverged')

    def test_skill_points_to_the_protocol(self):
        self.assertIn('../../PROTOCOLO.md', self.SKILL.read_text(encoding='utf-8'))

    def test_routing_table_has_the_fourteen_modules(self):
        skill = self.SKILL.read_text(encoding='utf-8')
        self.assertEqual([f'{number:02d}' for number in range(14)],
                         re.findall(r'^\| (\d\d) \|', skill, re.M))
        for module in MODULES:
            with self.subTest(module=module.name):
                self.assertIn(f'metodo/{module.name}', skill)

    def test_routing_table_points_to_existing_files(self):
        skill = self.SKILL.read_text(encoding='utf-8')
        targets = re.findall(r'\]\(\.\./\.\./([^)#]+)\)', skill)
        self.assertTrue(targets, 'the table should point to the method')
        for target in targets:
            with self.subTest(target=target):
                self.assertTrue((ROOT / target).exists(), f'{target} does not exist')


class AgentTests(unittest.TestCase):
    def test_agents_md_is_short(self):
        text = (ROOT / 'AGENTS.md').read_text(encoding='utf-8')
        self.assertLessEqual(len(text.splitlines()), 15, 'AGENTS.md must fit in fifteen lines')

    def test_agents_md_says_where_the_rules_are(self):
        text = (ROOT / 'AGENTS.md').read_text(encoding='utf-8')
        for target in ('metodo/README.md', 'PROTOCOLO.md'):
            with self.subTest(target=target):
                self.assertIn(target, text)
        self.assertIn('checked', text)
        self.assertIn('inventado', text)


class ContributionTests(unittest.TestCase):
    FORM = ROOT / '.github' / 'ISSUE_TEMPLATE' / 'fonte-nova.yml'

    def test_source_form_requires_what_was_read_and_the_level(self):
        text = self.FORM.read_text(encoding='utf-8')
        self.assertIn('O que conseguiu ler', text)
        self.assertIn('Em que nível', text)
        for field in ('read', 'level'):
            with self.subTest(field=field):
                block = text.split(f'id: {field}')[1].split('- type:')[0]
                self.assertIn('required: true', block, f'{field} is no longer required')

    def test_there_is_only_one_source_form(self):
        templates = sorted(p.name for p in self.FORM.parent.glob('fonte-nova.*'))
        self.assertEqual(['fonte-nova.yml'], templates, 'the old template came back')

    def test_security_policy_gives_a_private_channel(self):
        text = (ROOT / 'SECURITY.md').read_text(encoding='utf-8')
        self.assertIn('security/advisories/new', text)
        self.assertIn('pessoa viva', text)


class RepositoryTests(unittest.TestCase):
    def test_readme_credits_the_original(self):
        for name in ('README.md', 'README.en.md'):
            with self.subTest(file=name):
                text = (ROOT / name).read_text(encoding='utf-8')
                self.assertIn('jotage0410', text)
                self.assertIn('MIT', text)

    def test_license_keeps_the_original_notice(self):
        text = (ROOT / 'LICENSE').read_text(encoding='utf-8')
        self.assertIn('jotage0410', text)
        self.assertIn('MIT License', text)

    def test_markdown_without_placeholders(self):
        for file in markdown_files():
            with self.subTest(file=str(file.relative_to(ROOT))):
                text = file.read_text(encoding='utf-8')
                for marker in ('TODO', 'TBD', 'FIXME', 'Lorem ipsum'):
                    self.assertNotIn(marker, text)

    def test_no_emojis(self):
        pattern = re.compile('[\U0001F300-\U0001FAFF\u2600-\u27BF\uFE0F]')
        problems = [str(f.relative_to(ROOT)) for f in markdown_files()
                     if pattern.search(f.read_text(encoding='utf-8'))]
        self.assertEqual([], problems)

    def test_project_files(self):
        for name in ('requirements-dev.txt', '.gitignore', 'CONTRIBUTING.md', 'PROGRESS.md'):
            with self.subTest(file=name):
                self.assertTrue((ROOT / name).exists())


if __name__ == '__main__':
    unittest.main()
