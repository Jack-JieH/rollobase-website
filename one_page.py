"""Put the buyer journey on each localized landing page with deep links intact."""
from html import escape, unescape
import json
from pathlib import Path
import re
from shutil import copyfile
from urllib.parse import urlsplit

from brand_layout import add_coater_credit
from label_selection import HERO, HOMES, WOODFREE
from material_solution_pages import solution_path
from material_trials import STYLES as TRIAL_STYLES, add_trial_guidance, landing_faq
from news_library import CATALOG, HEADERS, REQUEST, NEWS_STYLESHEET, file_for, hub_path
from one_page_blocks import company_section, news_section, solutions_section, technology_card
from one_page_form import request_section
from one_page_materials import comparison_section, materials_section
from site_design import ANCHOR, plain


SOURCE = Path(__file__).parent
COMPANY = {
    'es-419': '/empresa', 'en': '/about', 'zh-Hant': '/about-zh', 'zh-Hans': '/about-zh-cn',
    'ru': '/about-ru', 'ja': '/about-ja', 'pt-PT': '/pt/empresa.htm',
}
TECHNICAL = {
    'es-419': '/productos', 'en': '/products', 'zh-Hant': '/products-zh', 'zh-Hans': '/guide-zh-cn',
    'ru': '/products-ru', 'ja': '/products-ja', 'pt-PT': '/pt/guia-tecnico-materiais.htm',
}
ADDITIONAL_TECH_LABELS = {
    'ko': '소재 기술', 'ur-PK': 'مواد کی تکنیکی معلومات', 'it': 'Tecnica dei materiali',
    'de': 'Materialtechnik',
}
NAV = re.compile(r'(<nav class="purchase-nav">|<nav>)(.*?)(</nav>)', re.S)
MAIN = re.compile(r'<main class="brand-page">.*?</main>', re.S)
SECTION_TAG = re.compile(r'</?section\b[^>]*>')
CHOOSER = re.compile(r'<section\b[^>]*\bid="select-by-use"[^>]*>')
HEADER = re.compile(r'<header class="purchase-header\b[^"]*".*?</header>', re.S)
FINDER_STYLESHEET = '<link rel="stylesheet" href="/product-finder.css">'
FINDER_SCRIPT = '<script defer src="/product-finder.js"></script>'
ASSETS = (
    NEWS_STYLESHEET +
    '<link rel="stylesheet" href="/one-page.css?v=20261215-company">'
    '<script defer src="/one-page.js?v=20261215-company"></script>'
)


def section_html(html, start):
    depth = 0
    for token in SECTION_TAG.finditer(html, start):
        depth += -1 if token[0].startswith('</') else 1
        if depth == 0:
            return html[start:token.end()]
    raise ValueError('Unclosed landing page section')


def section_link(href, title):
    return f'<a href="{escape(href, quote=True)}">{escape(title)}</a>'


def update_header(html, navigation):
    def update(match):
        header = match[0].replace('class="purchase-header"', 'class="purchase-header one-page-header"', 1)
        return NAV.sub(
            lambda menu: menu[1] + navigation + ''.join(
                link[0] for link in ANCHOR.finditer(menu[2]) if 'class="button purchase-quote"' in link[0]
            ) + menu[3],
            header,
        )
    return HEADER.sub(update, html, count=1)


RELATED_GUIDES = re.compile(r'<div class="shared-tech"><h3>.*?</h3>(.*?)</div>', re.S)


def company_and_guide_links(html, lang):
    """Apply to the finished site, including pages copied from product templates."""
    home = HOMES.get(lang, CATALOG[lang])
    company = ('/' if home == '/index' else home) + '#company'
    tech = TECHNICAL.get(lang)
    hub = hub_path(lang)
    guide = section_link(hub, HEADERS[lang][0])
    sidebar = RELATED_GUIDES.search(html)
    related = [href for href, _ in ANCHOR.findall(sidebar[1])] if sidebar else []
    canonical = re.search(r'<link rel="canonical" href="([^"]+)"', html)
    is_technical = canonical and urlsplit(canonical[1]).path in [tech, *related]

    def menu_link(link):
        if link[1] == tech:
            return ''
        if is_technical and link[1] == hub:
            return f'<a href="{hub}" aria-current="page">{link[2]}</a>'
        if lang not in COMPANY and link[1] == '/about':
            return section_link(company, plain(link[2]).removesuffix(' (EN)'))
        return link[0]

    def header(match):
        block = re.sub(r'<a\b(?=[^>]*class="brand")[^>]*>',
                       lambda m: re.sub(r'href="[^"]+"', f'href="{company}"', m[0]), match[0])
        return NAV.sub(lambda m: m[1] + ANCHOR.sub(menu_link, m[2]) + m[3], block)

    html = HEADER.sub(header, html, count=1)
    if sidebar:
        html = RELATED_GUIDES.sub(lambda m: f'<div class="shared-tech"><h3>{guide}</h3>{m[1]}</div>', html)
    if tech:
        html = re.sub(r'<footer>.*?</footer>', lambda m: ANCHOR.sub(
            lambda a: guide if a[1] == tech else a[0], m[0]), html, flags=re.S)
    if is_technical:
        html = re.sub(r'(<p class="crumb">.*?</a>)', lambda m: m[1] + ' / ' + guide, html, count=1)
    return html


def prepare_assets(html):
    if '/product-finder.css' not in html:
        html = html.replace('<link rel="stylesheet" href="/catalog-layout.css">', FINDER_STYLESHEET + '<link rel="stylesheet" href="/catalog-layout.css">', 1)
    if '/product-finder.js' not in html:
        html = html.replace('<script defer src="/purchase-layout.js', FINDER_SCRIPT + '<script defer src="/purchase-layout.js', 1)
    html = re.sub(r'(/buyer\.js)(?:\?[^"]*)?"', r'\1?v=20261207-inline-request"', html, count=1)
    return html.replace('</head>', ASSETS + TRIAL_STYLES + '</head>', 1)


def add_one_page(dist):
    for asset in ('one-page.css', 'one-page.js', 'material-trials.css'):
        copyfile(SOURCE / asset, dist / asset)
    section_copy = json.loads((SOURCE / 'section-banner-copy.json').read_text(encoding='utf-8'))

    def page(route):
        return file_for(dist, route).read_text(encoding='utf-8')

    for lang, catalog_route in CATALOG.items():
        landing = HOMES.get(lang, catalog_route)
        entry = page(landing)
        catalog = page(catalog_route)
        about = page(COMPANY[lang]) if lang in COMPANY else None
        tech = page(TECHNICAL[lang]) if lang in TECHNICAL else None
        solution_route = solution_path(lang)
        solutions = page(solution_route)
        news_route = hub_path(lang)
        news = page(news_route)
        form_route = REQUEST[lang]
        request = page(form_route)
        woodfree = add_trial_guidance(dist, lang, catalog)
        entry, faq = landing_faq(entry, lang)
        nav = re.search(r'<nav class="purchase-nav">(.*?)</nav>', entry, re.S)[1]
        labels = {unescape(href): plain(label) for href, label in ANCHOR.findall(nav)}
        company_label = labels[COMPANY.get(lang, '/about')].removesuffix(' (EN)')
        technology_label = labels.get(TECHNICAL.get(lang)) or ADDITIONAL_TECH_LABELS.get(lang)
        links = (
            ('#company', company_label), ('#product-finder', labels[catalog_route]),
            ('#solutions', labels[solution_route]),
            ('#news', labels[news_route]), ('#one-request', labels[form_route]),
        )
        navigation = ''.join(section_link(href, title) for href, title in links)
        hero = HERO.search(entry)[0].replace(f'href="{catalog_route}#product-finder"', 'href="#product-finder"')
        hero = hero.replace('<h1>', '<h2 id="catalog-title">').replace('</h1>', '</h2>')
        chooser = CHOOSER.search(entry)
        selector = section_html(entry, chooser.start())
        selector = selector.replace(f'href="{catalog_route}#product-finder"', 'href="#product-finder"')
        selector = selector.replace(f'href="{WOODFREE[lang]}#compare"', 'href="#compare"')
        company = company_section(catalog, about, company_label)
        # Share one featured guide across the hub and landing page, retaining the full article URL.
        grid = '<div class="news-grid">'
        if news.count(grid) != 1:
            raise ValueError(f'Missing guide grid: {news_route}')
        guide = technology_card(tech, solutions, technology_label, TECHNICAL.get(lang))
        news = news.replace(grid, grid + guide, 1)
        hub = add_coater_credit(news, section_copy[lang]['cropNote'])
        related = RELATED_GUIDES.search(hub)
        if related:
            # On mobile the sidebar is hidden. Keep its links with the featured guide.
            hub = hub.replace(guide, guide.replace('</article>', f'<div class="guide-topics">{related[1]}</div></article>'), 1)
        file_for(dist, news_route).write_text(hub, encoding='utf-8')
        full_products = (
            '<div class="wrap one-page-products">'
            + materials_section(catalog) + comparison_section(woodfree) + '</div>'
        )
        blocks = (
            company, hero, selector, faq, full_products,
            solutions_section(solutions, labels[solution_route], solution_route),
            news_section(news, labels[news_route], news_route),
            request_section(request, form_route),
        )
        main = f'<main class="brand-page one-page">{"".join(blocks)}</main>'
        new, replacements = MAIN.subn(lambda _: main, entry, count=1)
        if replacements != 1:
            raise ValueError(f'Missing landing main: {landing}')
        new = new.replace("if(matchMedia('(max-width:760px)').matches)document.querySelector('.category-menu').open=false;", '')
        new = add_coater_credit(new, section_copy[lang]['cropNote'])
        file_for(dist, landing).write_text(prepare_assets(update_header(new, navigation)), encoding='utf-8')
