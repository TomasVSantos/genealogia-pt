"""Static archive routes. Dates describe example collections, never individual acts."""

from html import escape
import json

# Parish and district archive date bounds from fontes/distritos.json.
# For split holdings, give only the local archive's range.
PARISHES = {
    'ad-aveiro': ('Aradas', 1690, 1911),
    'ad-beja': ('Baleizão', 1622, 1911),
    'ad-braga': ('Adaúfe', 1593, 1911),
    'ad-braganca': ('Baçal', 1596, 1911),
    'ad-castelo-branco': ('Oleiros', 1842, 1904),
    'auc-coimbra': ('Almalaguês', 1558, 1911),
    'ad-evora': ('Santo Antão', 1535, 1911),
    'ad-faro': ('São Martinho de Estoi', 1848, 1911),
    'ad-guarda': ('Adão', 1860, 1911),
    'ad-leiria': ('Amor', 1811, 1911),
    'antt-distrito-lisboa': ('Santa Maria de Belém', 1834, 1911),
    'ad-portalegre': ('Alegrete', 1591, 1911),
    'ad-porto': ('Campanhã', 1587, 1911),
    'ad-santarem': ('Abitureiras', 1849, 1911),
    'ad-setubal': ('Nossa Senhora da Anunciada', 1581, 1911),
    'ad-viana-do-castelo': ('Afife', 1584, 1911),
    'ad-vila-real': ('Abaças', 1593, 1912),
    'ad-viseu': ('Calde', 1600, 1911),
}

# Offered with their region, since names such as Santa Maria are also those of many parishes.
ISLANDS = [*(f'{island}, Açores' for island in (
    'Corvo', 'Faial', 'Flores', 'Graciosa', 'Pico', 'Santa Maria', 'São Jorge', 'São Miguel', 'Terceira')),
    'Funchal, Madeira', 'Porto Santo, Madeira']


def finder(sources: list[dict], en: bool) -> str:
    def tr(pt, english):
        return english if en else pt

    by_id = {source['id']: source for source in sources}
    routes = {}
    places = ['Madeira', 'Açores', *ISLANDS]
    for key in [*PARISHES, 'tombo-pt', 'travessa', 'drabl', 'acores-portal',
                'passaportes', 'passaportes-aveiro', 'digitarq', 'registo-civil']:
        source = by_id[key]
        route = {field: source[field] for field in ('region', 'name', 'level', 'checked', 'url')}
        if key in PARISHES:
            route['parish'], route['start'], route['end'] = PARISHES[key]
            places.extend([route['region'], f"{route['parish']}, {route['region']}"])
        if key == 'registo-civil':
            route['marriage'] = source['links'][0]
        routes[key] = route
    data = escape(json.dumps(routes, ensure_ascii=False))
    options = ''.join(f'<option value="{escape(place)}"></option>' for place in sorted(places))
    return f'''
<p>{tr("Indique a freguesia, o distrito ou a região que conhece.", "Enter the parish, district or region you know.")}</p>
<form id="archive-finder" data-routes="{data}" hidden>
  <label for="finder-place">{tr("Localidade", "Place in Portugal")}</label>
  <input id="finder-place" required maxlength="90" list="finder-places" pattern=".*\\S.*">
  <datalist id="finder-places">{options}</datalist>
  <label for="finder-year">{tr("Ano aproximado", "Approximate year")}</label>
  <input id="finder-year" required inputmode="numeric" pattern="[1-9][0-9]{{3}}" maxlength="4">
  <label for="finder-type">{tr("Documento", "Record type")}</label>
  <select id="finder-type">
    <option value="birth">{tr("Nascimento ou batismo", "Birth or baptism")}</option>
    <option value="marriage">{tr("Casamento", "Marriage")}</option>
    <option value="death">{tr("Óbito", "Death")}</option>
    <option value="passport">{tr("Passaporte", "Passport")}</option>
  </select>
  <button type="submit" class="btn">{tr("Onde procurar", "Find an archive")}</button>
</form>
<noscript><a href="{escape(routes['tombo-pt']['url'])}">{tr("Pesquisar livros no Tombo.pt", "Find books on Tombo.pt")}</a></noscript>
<div id="finder-result" role="status"></div>
<div id="finder-next" hidden>
  <h3>{tr("Leve esta pesquisa para a conversa", "Take this search to your assistant")}</h3>
  <pre id="finder-prompt"></pre>
</div>'''
