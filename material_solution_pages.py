"""Build the localized material-solutions hub and three independent guides."""

from html import escape
import json
from pathlib import Path
import re
from urllib.parse import urlencode

from news_library import CATALOG, CODES, HEADERS, REQUEST, file_for, news_picker
from priority_locales import ROUTES as PRIORITY_ROUTES


ROOT = Path(__file__).parent
SOLUTION_TYPES = (
    ('direct-thermal', 'logistics', 'thermal', 'jumbo-thermal.webp'),
    ('glassine-liners', 'converting', 'release-paper', 'release-liner.webp'),
    ('pressure-sensitive-labelstock', None, None, 'jumbo-coated.webp'),
)
APPLICATIONS = (('logistics', 'thermal'), ('rigid', 'bopp'), ('squeeze', 'pe'), ('equipment', 'pet'))
TRIAL_LABELS = {
    'es-419': 'Qué probar', 'en': 'What to test', 'zh-Hant': '試樣重點',
    'zh-Hans': '试样重点', 'ru': 'Что проверить при испытании', 'ja': '試作で確認すること',
    'pt-PT': 'O que testar', 'ko': '시험에서 확인할 사항', 'ur-PK': 'نمونے میں کیا جانچیں',
    'it': 'Cosa verificare con il campione', 'de': 'Was am Muster zu prüfen ist',
}
MAIN = re.compile(r'<main\b[^>]*>.*?</main>', re.S)
HEADER = re.compile(r'<header\b[^>]*>.*?</header>', re.S)
NAV = re.compile(r'<nav\b[^>]*>.*?</nav>', re.S)
ASSETS = re.compile(r'<link rel="stylesheet" href="[^"]+">|<script defer src="/purchase-layout\.js[^"]*"></script>')


def solution_path(lang, slug='index'):
    return f'/solutions/{CODES[lang]}/{slug}.htm'


def link(path, title, *, classes=''):
    attr = f' class="{classes}"' if classes else ''
    return f'<a{attr} href="{escape(path, quote=True)}">{escape(title)}</a>'


def sample_path(lang, material=None):
    query = {'mode': 'sample'}
    if material:
        query['material'] = material
    return f'{REQUEST[lang]}?{urlencode(query)}'


def catalog_path(lang, use=None):
    query = '?' + urlencode({'use': use}) if use else ''
    return f'{CATALOG[lang]}{query}#product-finder'


def overview_body(lang, data, guide, template):
    cards = []
    for (slug, _, _, photo), (title, _, _, _, check) in zip(SOLUTION_TYPES, data['solutions']):
        cards.append(
            '<article class="application-scenario">'
            f'<img class="solution-photo" src="/photos/{photo}" width="880" height="660" alt="" decoding="async">'
            f'<h2>{link(solution_path(lang, slug), title + " →")}</h2>'
            f'<p>{escape(check)}</p></article>'
        )
    scenarios = []
    can_filter = 'data-product-finder' in template
    for (use, material), (title, candidates, tests) in zip(APPLICATIONS, guide['scenarios']):
        href = catalog_path(lang, use) if can_filter else sample_path(lang, material)
        label = guide['filterLink'] if can_filter else guide['sampleLink']
        scenarios.append(
            f'<article class="application-scenario"><h3>{escape(title)}</h3><p>{escape(candidates)}</p>'
            f'<p>{escape(tests)}</p>{link(href, label + " →")}</article>'
        )
    compare = re.search(r'href="([^"]+#compare)"', template)
    compare_link = link(compare[1], guide['specsLink'] + ' →') if compare else ''
    fields = ''.join(f'<dt>{escape(label)}</dt><dd>{escape(detail)}</dd>'
                     for label, detail in zip(guide['fieldLabels'], guide['fieldDetails']))
    return (
        '<main class="brand-page solutions-page"><div class="wrap solutions-content">'
        '<div class="material-solutions-panel">'
        f'<h1>{escape(data["title"])}</h1><p>{escape(data["intro"])}</p>'
        f'<div class="application-scenarios application-scenarios--materials">{"".join(cards)}</div></div>'
        f'<section class="catalog-guidance application-guide"><h2>{escape(guide["heading"])}</h2>'
        f'<p>{escape(guide["intro"])}</p><div class="application-scenarios">{"".join(scenarios)}</div></section>'
        f'<section class="catalog-guidance application-guide"><h2>{escape(guide["specsHeading"])}</h2>'
        f'<p>{escape(guide["specsIntro"])}</p><dl class="application-specs">{fields}</dl>'
        f'<p>{escape(guide["confirm"])}</p><div class="application-guide-actions">{compare_link}'
        f'{link(sample_path(lang), guide["sampleLink"], classes="button")}</div></section></div></main>'
    )


def detail_body(lang, data, guide, template, index):
    slug, use, material, photo = SOLUTION_TYPES[index]
    title, overview, trial, material_label, _ = data['solutions'][index]
    materials = catalog_path(lang, use)
    if use and 'data-product-finder' not in template:
        if material == 'thermal':
            materials = PRIORITY_ROUTES[lang]['thermal']
        else:
            materials = catalog_path(lang)
            material_label = HEADERS[lang][4]
    siblings = ''.join(
        '<li>' + link(solution_path(lang, other_slug), content[0] + ' →') + '</li>'
        for (other_slug, *_rest), content in zip(SOLUTION_TYPES, data['solutions']) if other_slug != slug
    )
    return (
        '<main class="brand-page solutions-page solution-detail-page">'
        '<section class="brand-banner brand-banner--section solution-detail-hero">'
        '<div class="section-intro wrap"><div class="section-intro-copy">'
        f'<h1>{escape(title)}</h1><p>{escape(overview)}</p></div>'
        '<figure class="section-intro-media section-intro-media--contain">'
        f'<img src="/photos/{photo}" width="880" height="660" alt="{escape(title, quote=True)}" decoding="async">'
        '</figure></div></section><div class="wrap solutions-content">'
        f'<p class="solution-overview-link">{link(solution_path(lang), data["title"])}</p>'
        f'<section class="solution-detail-trial catalog-guidance"><h2>{escape(TRIAL_LABELS[lang])}</h2><p>{escape(trial)}</p>'
        f'<div class="application-guide-actions">{link(materials, material_label + " →")}'
        f'{link(sample_path(lang, material), guide["sampleLink"], classes="button")}</div></section>'
        f'<nav class="solution-siblings" aria-label="{escape(data["title"], quote=True)}"><ul>{siblings}</ul></nav>'
        '</div></main>'
    )


def render_page(template, lang, slug, title, description, body, origin, image=None):
    head, shell = template.split('</head>', 1)
    paths = {locale: solution_path(locale, slug) for locale in CODES}
    canonical = origin + paths[lang]
    alternates = ''.join(
        f'<link rel="alternate" hreflang="{locale}" href="{origin}{path}">'
        for locale, path in paths.items()
    )
    alternates += f'<link rel="alternate" hreflang="x-default" href="{origin}{paths["es-419"]}">'
    shell = news_picker(shell, paths, lang)

    def mark_nav(header):
        def mark_links(nav):
            markup = nav[0].replace(' aria-current="page"', '')
            current = 'page' if slug == 'index' else 'location'
            marker = f'href="{solution_path(lang)}"'
            return markup.replace(marker, f'{marker} aria-current="{current}"', 1)
        return NAV.sub(mark_links, header[0])

    shell = HEADER.sub(mark_nav, shell, count=1)
    shell, changed = MAIN.subn(lambda _: body, shell, count=1)
    if changed != 1:
        raise ValueError(f'Cannot build solution page: {lang}, {slug}')
    graph = {'@context': 'https://schema.org', '@type': 'CollectionPage' if slug == 'index' else 'WebPage',
             'inLanguage': lang, 'name': title, 'description': description, 'url': canonical,
             'publisher': {'@type': 'Organization', 'name': 'RolloBase'}}
    if image:
        graph['image'] = origin + '/photos/' + image
    encoded = json.dumps(graph, ensure_ascii=False).replace('</', '<\\/')
    lang_attr = f'lang="{lang}"' + (' dir="rtl"' if lang == 'ur-PK' else '')
    title_attr, desc_attr = escape(title, quote=True), escape(description, quote=True)
    social_image = f'<meta property="og:image" content="{graph["image"]}">' if image else ''
    return (
        f'<!doctype html><html {lang_attr}><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f'<title>{escape(title)} | RolloBase</title><meta name="description" content="{desc_attr}">'
        f'<link rel="canonical" href="{canonical}">{alternates}'
        f'<meta property="og:title" content="{title_attr}"><meta property="og:description" content="{desc_attr}">'
        f'<meta property="og:url" content="{canonical}"><meta property="og:type" content="website">'
        f'<meta property="og:site_name" content="RolloBase">{social_image}{"".join(ASSETS.findall(head))}'
        f'<script type="application/ld+json">{encoded}</script></head>{shell}'
    )


def add_solution_pages(dist, origin):
    materials = json.loads((ROOT / 'material-solutions-copy.json').read_text(encoding='utf-8'))
    guides = json.loads((ROOT / 'application-spec-copy.json').read_text(encoding='utf-8'))
    entries = []
    for lang, data in materials.items():
        template = file_for(dist, CATALOG[lang]).read_text(encoding='utf-8')
        guide = guides[lang]
        pages = [('index', data['title'], data['intro'], overview_body(lang, data, guide, template), None)]
        for index, ((slug, _, _, photo), (title, description, *_)) in enumerate(zip(SOLUTION_TYPES, data['solutions'])):
            pages.append((slug, title, description, detail_body(lang, data, guide, template, index), photo))
        for slug, title, description, body, photo in pages:
            path = solution_path(lang, slug)
            destination = file_for(dist, path)
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_text(render_page(template, lang, slug, title, description, body, origin, photo), encoding='utf-8')
            entries.append(f'<url><loc>{origin}{path}</loc><lastmod>2026-12-05</lastmod></url>')
    sitemap = dist / 'sitemap.xml'
    xml = sitemap.read_text(encoding='utf-8')
    sitemap.write_text(xml.replace('</urlset>', ''.join(entries) + '</urlset>', 1), encoding='utf-8')
    return len(entries)
