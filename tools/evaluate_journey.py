"""Offline production smoke tests. See EVALUATION.md for the pinned dev tools."""

import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory


DOCS = Path(__file__).resolve().parents[1] / 'docs'


def read_download(notebook):
    return json.loads(notebook.read_text(encoding='utf-8'))


def evaluate(browser, axe, width, directory):
    errors = []
    notebook = Path(directory) / 'session.json'
    for en in (False, True):
        page = browser.new_page(viewport={'width': width, 'height': 800},
                                permissions=['clipboard-read', 'clipboard-write'])
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.on('request', lambda request: errors.append(request.url)
                if request.url.startswith('http') else None)
        page.goto((DOCS / ('en/index.html' if en else 'index.html')).as_uri())
        page.evaluate('document.fonts.ready')
        if page.locator('#menu a[href*="#"][aria-current="page"]').count():
            errors.append('Section links marked as current pages')
        button = page.locator('[data-copy="#starter"]')
        assert button.bounding_box()['y'] < 800
        button.click()
        page.wait_for_selector('[data-state=done]')
        prompt = page.evaluate('navigator.clipboard.readText()')
        assert prompt == page.locator('#starter').text_content()
        assert 'https://github.com/TomasVSantos/genealogia-pt' in prompt
        assert page.is_hidden('#archive-finder') and page.is_hidden('#notebook')

        def follow(fragment):
            page.locator(f'#menu a[href="#{fragment}"]').evaluate('(a) => a.click()')
            page.wait_for_selector('#' + fragment, timeout=3000)

        follow('investigar')
        for place, year, kind, expected in [
            ('Oleiros', 1900, 'birth', '1842'),
            ('Coimbra', 1845, 'death', 'blocked' if en else 'bloqueado'),
            ('Madeira', 1950, 'marriage', '1860'),
            ('Lisboa', 1880, 'passport', '1839'),
            ('Lisbon', 1880, 'passport', '1839'),
            ('Sertã, Castelo Branco', 1890, 'birth', '1842'),
            ('Pico, Açores, Portugal', 1890, 'birth', 'blocked' if en else 'bloqueado'),
            ('<unknown>', 1890, 'birth', 'No reliable' if en else 'Sem correspondência')
        ]:
            page.fill('#finder-place', place)
            page.fill('#finder-year', str(year))
            page.select_option('#finder-type', kind)
            page.click('#archive-finder button')
            result = page.inner_text('#finder-result')
            assert expected in result and 'undefined' not in result, (errors, result)
            if place == 'Lisboa':
                lisboa = result
            elif place == 'Lisbon':
                assert result == lisboa
            assert place in page.text_content('#finder-prompt')
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), width
        follow('continuar')
        assert page.is_hidden('#note-confirmed')
        page.fill('#note-hypotheses', 'retained')
        page.locator('#menu a[href="#investigar"]').evaluate('(a) => a.click()')
        assert page.input_value('#note-hypotheses') == 'retained'
        page.fill('#note-hypotheses', '')
        if not en:
            with page.expect_download() as single:
                page.fill('#note-hypotheses', 'one clue')
                page.click('#note-save')
            assert read_download(single.value.path())['hypotheses'] == 'one clue'
            page.click('#note-more summary')
            for field in page.locator('[data-note]').all():
                field.fill('João · ' + field.get_attribute('data-note') + '\n? <dados>')
            with page.expect_download() as save:
                page.click('#note-save')
            save.value.save_as(notebook)
            warning = "!window.dispatchEvent(new Event('beforeunload', {cancelable: true}))"
            assert page.evaluate(warning)
            page.click('#note-saved')
            assert not page.evaluate(warning)
            page.fill('#note-next', 'updated')
            assert page.evaluate(warning) and page.is_hidden('#note-saved')
        else:
            page.set_input_files('#note-file', notebook)
            page.wait_for_function('document.querySelector("#note-next").value.length > 0')
            assert page.is_visible('#note-next')
            assert page.is_disabled('#note-copy')
            page.check('#note-private')
            page.click('#note-copy')
            page.wait_for_function('document.querySelector("#note-status").textContent.includes("Copied")')
            resume = page.evaluate('navigator.clipboard.readText()')
            assert json.loads(resume.split('\n\n', 1)[1]) == read_download(notebook)
            page.fill('#note-next', 'changed')
            assert page.is_disabled('#note-copy')
        page.evaluate("""() => {
            navigator.clipboard.writeText = async () => { throw Error('denied') };
            document.execCommand = () => false;
        }""")
        button.click()
        page.wait_for_selector('#starter', state='visible')
        assert page.evaluate('getSelection().toString()') == prompt
        page.add_script_tag(path=axe)
        violations = page.evaluate('''async () => (await axe.run(document, {
          runOnly: ['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']
        })).violations.map(v => [v.id,v.nodes.map(n => n.target)])''')
        errors.extend(violations)
        page.close()
    assert not errors, errors
    print(width, 'PT → EN: passed')


if __name__ == '__main__':
    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw, TemporaryDirectory() as directory:
        browser = pw.chromium.launch(executable_path=sys.argv[2] if len(sys.argv) > 2 else None)
        for width in (320, 390, 768, 1440):
            evaluate(browser, sys.argv[1], width, directory)
        browser.close()
