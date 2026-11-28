"""Publish the complete European Portuguese site using the shared page layouts."""
import csv
from html import escape, unescape
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

from japanese import ALTERNATE, PICKER, SCHEMA
from localization import LocalizedPage
from priority_locales import ROUTES, SOURCE_ROUTES, language_option

ROOT = Path(__file__).parent
LANG = 'pt-PT'
PUBLISHED = '2026-11-29'
COLD = '/guia-bopp-botellas-refrigeradas'
SLUGS = {
    '/en': 'index',
    '/about': 'empresa',
    '/products': 'guia-tecnico-materiais',
    '/bopp-film': 'pelicula-bopp-autoadesiva',
    '/pe-film': 'pelicula-pe-autoadesiva',
    '/pet-film': 'pelicula-pet-autoadesiva',
    '/color-thermal-en': 'papel-termico-colorido',
    '/color-coated-en': 'papel-revestido-colorido',
    '/synthetic-paper-en': 'papel-sintetico-autoadesivo',
    '/release-paper-en': 'papel-antiaderente',
    '/sourcing': 'aprovisionamento-inspecao',
    '/quality-traceability': 'qualidade-rastreabilidade',
    '/printing-compatibility': 'ensaios-impressao',
    '/news-en': 'noticias-guias',
    '/news-choose-labelstock-en': 'escolher-materiais-etiquetas',
    '/news-thermal-vs-semigloss-en': 'papel-termico-direto-ou-semibrilhante',
    '/news-bopp-vs-pe-en': 'bopp-ou-pe',
    '/news-woodfree-a-d-en': 'ensaio-papel-nao-revestido-a-d',
    '/news-master-roll-quotation-en': 'pedir-orcamento-bobines-mae',
    '/news-label-adhesion-troubleshooting-en': 'resolver-falhas-aderencia',
    COLD: 'bopp-garrafas-refrigeradas',
}
DESTINATIONS = {source: f'/pt/{slug}.htm' for source, slug in SLUGS.items()}
DESTINATIONS.update({'/' + source: ROUTES[LANG][key] for key, source in SOURCE_ROUTES.items()})
DOWNLOADS = {
    '/brief-en.txt': '/pt/ficha-amostras.txt',
    '/brief-es-419.txt': '/pt/ficha-amostras.txt',
    '/registro-prueba-bopp-refrigeracion.csv': '/pt/registo-ensaio-bopp.csv',
}
CANONICAL = re.compile(r'<link rel="canonical" href="([^"]+)">')


class PortuguesePage(LocalizedPage):
    def url(self, value):
        url = urlsplit(value)
        if url.scheme not in ('', 'https', 'http') or (url.netloc and url.netloc != urlsplit(self.origin).netloc):
            return value
        if not url.path and not url.netloc:
            return value
        target = self.mapping.get('/' + url.path.strip('/').removesuffix('.html'))
        if target:
            return url._replace(path=target).geturl()
        return value

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        for key in ('data-keywords', 'data-contact', 'data-format', 'data-message', 'title'):
            if attrs.get(key):
                attrs[key] = self.translate(attrs[key])
        if tag == 'meta' and attrs.get('property') == 'og:locale':
            attrs['content'] = 'pt_PT'
        super().handle_starttag(tag, attrs.items())

    def schema(self, node, key=None):
        if isinstance(node, dict) and node.get('@type') in ('WebSite', 'Organization'):
            return node
        if isinstance(node, str):
            if key in ('headline', 'articleSection'):
                return self.translate(node)
            if key == 'mainEntityOfPage':
                return self.url(node)
            if key == '@id' and urlsplit(node).fragment in ('website', 'organization'):
                return node
            if key == 'dateModified':
                return PUBLISHED
        return super().schema(node, key)


def update_site_languages(html):
    def update(match):
        graph = json.loads(match[2])
        for node in graph.get('@graph', [graph]):
            if node.get('@type') == 'WebSite' and isinstance(node.get('inLanguage'), list):
                if LANG not in node['inLanguage']:
                    node['inLanguage'].append(LANG)
                    return match[1] + json.dumps(graph, ensure_ascii=False).replace('</', '<\\/') + match[3]
        return match[0]
    return SCHEMA.sub(update, html)


def connect_pt(html, route, origin, active=False):
    html = ALTERNATE.sub(lambda m: '' if m[1] == LANG else m[0], html)
    alternate = f'<link rel="alternate" hreflang="{LANG}" href="{origin}{route}">'
    html = html.replace('</head>', alternate + '</head>', 1)

    def update(menu_match):
        menu = re.sub(r'<a\b[^>]*\blang="pt-PT"[^>]*>.*?</a>', '', menu_match[0], flags=re.S)
        if active:
            menu = menu.replace(' aria-current="page"', '')
            menu = re.sub(
                r'<summary[^>]*>.*?</summary>',
                '<summary aria-label="Idioma: Português (Portugal)"><img class="language-flag" '
                'src="/flags/pt.png" width="28" height="21" alt=""><span>PT</span>'
                '<span class="language-chevron" aria-hidden="true"></span></summary>',
                menu, count=1, flags=re.S,
            )
        return menu.replace('</div></details>', language_option(LANG, route, LANG if active else None) + '</div></details>', 1)

    html, changed = PICKER.subn(update, html, count=1)
    if changed != 1:
        raise ValueError(f'Missing language picker for {route}')
    return update_site_languages(html)


def write_downloads(folder):
    fields = (
        'Aplicação da etiqueta', 'Embalagem e condições de utilização',
        'Temperatura de aplicação e de serviço (°C)', 'Material frontal, adesivo e suporte antiaderente',
        'Máquina de impressão, tinta ou fita', 'Largura útil (mm) e comprimento (m)',
        'Diâmetro interior do núcleo e diâmetro exterior máximo (mm)', 'Quantidade (m²) e destino',
        'Ensaio e critérios de aceitação',
    )
    (folder / 'ficha-amostras.txt').write_text(
        'Pedido de amostra ou orçamento de materiais para etiquetas\n\n'
        + '\n\n'.join(f'{field} ___________________' for field in fields) + '\n',
        encoding='utf-8-sig',
    )
    with (folder / 'registo-ensaio-bopp.csv').open('w', encoding='utf-8-sig', newline='') as target:
        csv.writer(target).writerow((
            'Data', 'ID da garrafa', 'Material e acabamento da garrafa', 'Referência e lote da amostra',
            'Material frontal', 'Adesivo', 'Suporte antiaderente', 'Grafismo ou fundo branco',
            'Estado da superfície na aplicação', 'Temperatura da garrafa na aplicação (°C)',
            'Tempo entre aplicação e refrigeração', 'Temperatura de refrigeração (°C)',
            'Tempo de refrigeração', 'Exposição adicional', 'Momento da inspeção',
            'Transparência e bolhas', 'Bordos levantados e rugas', 'Contraste e leitura do código',
            'Sensor, corte e vinco e dispensação', 'Fotografia ou ficheiro', 'Critério de aceitação',
            'Resultado', 'Observações',
        ))


def link_cold_guide(html, source):
    if source not in ('/bopp-film', '/news-en', '/news-bopp-vs-pe-en'):
        return html
    target = DESTINATIONS[COLD]
    return html.replace(
        '</main>', '<section class="record-callout"><h2>BOPP para garrafas refrigeradas</h2>'
        '<p>Compare BOPP branco e transparente e registe a aderência em garrafas secas e com condensação.</p>'
        f'<a href="{target}">Ver o guia de seleção e ensaio →</a></section></main>', 1,
    )


def add_portuguese(dist, origin):
    """Translate every page group and keep the five existing public Portuguese paths."""
    published = {}
    for file in (dist / '_pages').glob('*.htm'):
        html = file.read_text(encoding='utf-8')
        canonical = urlsplit(unescape(CANONICAL.search(html)[1])).path
        published[canonical] = (file, html, dict(ALTERNATE.findall(html)))

    equivalents = {}
    for canonical, (_, _, alternates) in published.items():
        source = urlsplit(alternates['en']).path if 'en' in alternates else COLD
        if source not in DESTINATIONS:
            raise ValueError(f'Portuguese route required for {source!r}')
        equivalents[canonical] = DESTINATIONS[source]

    if DESTINATIONS.keys() - published.keys():
        raise ValueError(f'Missing Portuguese source pages: {DESTINATIONS.keys() - published.keys()}')

    copy = json.loads((ROOT / 'portuguese.json').read_text(encoding='utf-8'))
    missing = set()

    def translate(text):
        term = text.strip()
        if term in copy:
            return text.replace(term, copy[term], 1)
        if re.search(r'[a-zA-ZÀ-ÿ]', term) and not re.fullmatch(
            r'(?:\d+[,.]?\d*|[ /×≈±–-])+(?:\s*(?:g/m²|µm|mm|m²|m|°C))?', term,
        ):
            missing.add(term)
        return text

    output = {}
    # Only published pages and the two documented downloads are mapped.
    # Navigation to other languages is explicitly left to the language picker.
    mapping = {**equivalents, **DOWNLOADS}
    placeholder = '<template id="portuguese-language-picker"></template>'
    for source, route in DESTINATIONS.items():
        _, html, _ = published[source]
        original_picker = PICKER.search(html)[0]
        page = PortuguesePage(translate, mapping, origin, LANG)
        page.feed(PICKER.sub(placeholder, html, count=1))
        page.close()
        translated = ''.join(page.out)
        # Restore the menu at its original location after translating the page.
        translated = translated.replace(placeholder, original_picker, 1)
        if source == '/quote-sample' and '<details class="sample-specs"' not in translated:
            translated = translated.replace(
                '<a id="send-whatsapp"',
                '<details class="sample-specs" hidden><summary>Empresa e especificações opcionais</summary>'
                '<div class="fieldgrid"></div></details><a id="send-whatsapp"', 1,
            )
        translated = connect_pt(translated, route, origin, active=True)
        translated = link_cold_guide(translated, source)
        if 'property="og:locale"' not in translated:
            translated = translated.replace('</head>', '<meta property="og:locale" content="pt_PT"></head>', 1)
        output[route] = translated

    if missing:
        raise ValueError('Missing Portuguese translations:\n' + '\n'.join(sorted(missing)))

    for canonical, (file, html, _) in published.items():
        file.write_text(connect_pt(html, equivalents[canonical], origin), encoding='utf-8')
    for route, html in output.items():
        (dist / route.lstrip('/')).write_text(html, encoding='utf-8')
    write_downloads(dist / 'pt')

    sitemap = dist / 'sitemap.xml'
    xml = sitemap.read_text(encoding='utf-8')
    xml = re.sub(r'<url><loc>[^<]+/pt/[^<]+</loc><lastmod>[^<]+</lastmod></url>', '', xml)
    entries = ''.join(f'<url><loc>{escape(origin + route)}</loc><lastmod>{PUBLISHED}</lastmod></url>' for route in sorted(output))
    sitemap.write_text(xml.replace('</urlset>', entries + '</urlset>'), encoding='utf-8')
    return len(output) - len(ROUTES[LANG])
