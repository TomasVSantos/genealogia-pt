"""Tests of the site build: freshness, internal links and the single-file guide."""

from __future__ import annotations

import re
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path

from common import DOCS, ROOT, load_json
from jsonschema import Draft202012Validator

import tools.build as build


class CollectLinks(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.links: list[str] = []
        self.resources: list[str] = []

    def handle_starttag(self, tag, attrs):
        data = dict(attrs)
        if tag == 'a' and 'href' in data:
            self.links.append(data['href'])
        if tag in ('link', 'script', 'img') and ('href' in data or 'src' in data):
            self.resources.append(data.get('href') or data.get('src'))


def html_pages() -> list[Path]:
    return sorted(DOCS.rglob('*.html'))


# The single-file tree is a standalone document: it opens from file:// and cannot
# depend on the site's domain, so it has no card and no canonical link.
STANDALONE = {'exemplos/arvore.html', 'exemplos/demo.html'}


def site_pages() -> list[Path]:
    return [p for p in html_pages() if p.relative_to(DOCS).as_posix() not in STANDALONE]


class BuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages = html_pages()

    def test_pages_share_the_offline_theme_assets(self):
        for name in ('tree.webp', 'inter.woff2', 'eb-garamond.woff2', 'inter-OFL.txt', 'eb-garamond-OFL.txt'):
            self.assertEqual((ROOT / 'tools' / 'raizes' / name).read_bytes(),
                             (DOCS / 'assets' / name).read_bytes())
        for home in ('index.html', 'en/index.html'):
            text = (DOCS / home).read_text(encoding='utf-8')
            self.assertIn('<h1>Raízes</h1>', text)
            self.assertIn('assets/tree.webp', text)
            self.assertIn('exemplos/demo.html', text)

    def test_docs_is_up_to_date(self):
        """docs/ must be exactly what the generator produces."""
        with tempfile.TemporaryDirectory() as tmp:
            build.build(Path(tmp))
            generated = {p.relative_to(tmp) for p in Path(tmp).rglob('*') if p.is_file()}
            existing = {p.relative_to(DOCS) for p in DOCS.rglob('*') if p.is_file()}
            self.assertEqual(generated, existing,
                             'files in docs/ differ from the generated output; run tools/build.py')
            for rel in sorted(generated):
                with self.subTest(file=str(rel)):
                    self.assertEqual((Path(tmp) / rel).read_bytes(), (DOCS / rel).read_bytes())

    def test_there_is_one_page_per_module(self):
        for file in sorted((ROOT / 'metodo').glob('[0-9][0-9]-*.md')):
            with self.subTest(module=file.name):
                self.assertTrue((DOCS / 'metodo' / (file.stem + '.html')).exists())

    def test_there_is_one_page_per_case(self):
        for file in sorted((ROOT / 'casos').glob('[a-z]*.md')):
            if file.name in ('README.md',):
                continue
            with self.subTest(case=file.name):
                self.assertTrue((DOCS / 'casos' / (file.stem + '.html')).exists())

    def test_internal_links_and_resources_resolve(self):
        """No relative link may point to nothing."""
        problems: list[str] = []
        for page in self.pages:
            parser = CollectLinks()
            parser.feed(page.read_text(encoding='utf-8'))
            for target in parser.links + parser.resources:
                if not target or target.startswith(('http://', 'https://', 'mailto:', '#', 'data:')):
                    continue
                path = target.split('#')[0].split('?')[0]
                if not path:
                    continue
                resolved = (page.parent / path).resolve()
                if not resolved.exists():
                    problems.append(f'{page.relative_to(DOCS)} → {target}')
        self.assertEqual([], problems[:15], '\n'.join(problems[:15]))

    def test_markdown_links_only_to_existing_files(self):
        """A .md link is only acceptable when it is a real download."""
        problems = []
        for page in self.pages:
            for target in re.findall(r'href="([^"]+\.md)"', page.read_text(encoding='utf-8')):
                if target.startswith('http'):
                    continue
                if not (page.parent / target).exists():
                    problems.append(f'{page.relative_to(DOCS)} → {target}')
        self.assertEqual([], problems)

    def test_guide_has_every_part(self):
        guide = (DOCS / 'guia' / 'genealogia-pt-guia.md').read_text(encoding='utf-8')
        for part in ['Parte I', 'Parte II', 'Parte III', 'Parte IV', 'Parte V']:
            with self.subTest(part=part):
                self.assertIn(part, guide)
        self.assertGreater(len(guide), 100_000, 'the guide should be substantial')

    def test_guide_has_every_source(self):
        guide = (DOCS / 'guia' / 'genealogia-pt-guia.md').read_text(encoding='utf-8')
        sources = []
        for file in sorted((ROOT / 'fontes').glob('*.json')):
            sources.extend(load_json(file))
        for entry in sources:
            with self.subTest(source=entry['id']):
                self.assertIn(f'`{entry["id"]}`', guide)

    def test_home_lists_the_right_numbers(self):
        home = (DOCS / 'index.html').read_text(encoding='utf-8')
        sources = []
        for file in sorted((ROOT / 'fontes').glob('*.json')):
            sources.extend(load_json(file))
        self.assertIn(f'{len(sources)} fontes', home)
        self.assertIn('Nenhum nome entra na árvore sem rasto', home)

    def test_pages_have_meta_and_language(self):
        for page in self.pages:
            text = page.read_text(encoding='utf-8')
            with self.subTest(page=str(page.relative_to(DOCS))):
                self.assertIn('<meta name="viewport"', text)
                self.assertIn('<meta name="description"', text)
                self.assertRegex(text, r'<html lang="(pt-PT|en)"')

    def test_description_is_in_the_language_of_the_page(self):
        for page in sorted((DOCS / 'metodo').rglob('*.html')):
            with self.subTest(page=str(page.relative_to(DOCS))):
                text = page.read_text(encoding='utf-8')
                english = '<html lang="en"' in text
                self.assertEqual(3 * english, text.count('Portuguese genealogy method.">'))
                self.assertEqual(3 * (not english), text.count('método de genealogia portuguesa.">'))

    def test_translations_link_to_each_other(self):
        """Search engines ignore the pair unless both pages exist and name each other."""
        found = {}
        for page in site_pages():
            text = page.read_text(encoding='utf-8')
            links = dict(re.findall(r'<link rel="alternate" hreflang="([^"]+)" href="([^"]+)">', text))
            if links:
                own = re.search(r'<link rel="canonical" href="([^"]+)">', text).group(1)
                language = re.search(r'<html lang="([^"]+)"', text).group(1)
                self.assertEqual(own, links[language])
                found[own] = links
        self.assertEqual(2 * len(list((ROOT / 'metodo').glob('*.md'))) + 2, len(found))
        for own, links in found.items():
            with self.subTest(page=own):
                self.assertEqual({'pt-PT', 'en'}, set(links))
                for other in links.values():
                    self.assertEqual(links, found[other])

    def test_menu_switches_language_on_the_same_page(self):
        for page, link in {
            'index.html': '<a href="en/index.html" lang="en">English</a>',
            'en/index.html': '<a href="../index.html" lang="pt-PT">Português</a>',
            'metodo/01-entrevista.html': '<a href="en/01-entrevista.html" lang="en">English</a>',
            'metodo/en/01-entrevista.html': '<a href="../01-entrevista.html" lang="pt-PT">Português</a>',
            'metodo/en/index.html': '<a href="../index.html" lang="pt-PT">Português</a>',
            # A page with no translation still offers the English home page.
            'casos/oleiros.html': '<a href="../en/index.html" lang="en">English</a>',
        }.items():
            with self.subTest(page=page):
                self.assertIn(link, (DOCS / page).read_text(encoding='utf-8'))

    def test_canonical_version_of_an_index_is_the_folder(self):
        """One page, one address: it is what a share card identifies itself by."""
        for page in site_pages():
            with self.subTest(page=str(page.relative_to(DOCS))):
                text = page.read_text(encoding='utf-8')
                canonical = re.search(r'<link rel="canonical" href="([^"]+)">', text)
                self.assertIsNotNone(canonical, 'missing canonical link')
                self.assertNotIn('index.html', canonical.group(1),
                                 'the canonical of an index is the folder, not the file')
                og_url = re.search(r'<meta property="og:url" content="([^"]+)">', text)
                self.assertIsNotNone(og_url, 'missing og:url')
                self.assertEqual(canonical.group(1), og_url.group(1), 'og:url and canonical differ')

    def test_every_page_has_a_share_card(self):
        for page in site_pages():
            with self.subTest(page=str(page.relative_to(DOCS))):
                text = page.read_text(encoding='utf-8')
                self.assertIn('<meta name="twitter:card" content="summary_large_image">', text)
                for name, pattern in (('og:image', r'<meta property="og:image" content="([^"]+)">'),
                                     ('twitter:image', r'<meta name="twitter:image" content="([^"]+)">')):
                    image = re.search(pattern, text)
                    self.assertIsNotNone(image, f'missing {name}')
                    self.assertTrue(image.group(1).startswith('https://'),
                                    f'{name} must be absolute')


    def test_no_unfilled_placeholders(self):
        problems: list[str] = []
        for page in self.pages:
            text = page.read_text(encoding='utf-8')
            for marker in ('TODO', 'TBD', 'FIXME', 'XXX', 'Lorem ipsum'):
                if re.search(r'' + marker + r'', text):
                    problems.append(f'{page.relative_to(DOCS)}: {marker}')
        self.assertEqual([], problems)


if __name__ == '__main__':
    unittest.main()
