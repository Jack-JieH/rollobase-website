"""Add eleven-language buyer guides and connect the existing news editions."""
from html import escape, unescape
import json
from pathlib import Path
import re

from design_update import replace_once
from japanese import ALTERNATE
from news import REFS, SLUGS, UI
from priority_locales import ROUTES as PRIORITY_ROUTES, language_option

ROOT = Path(__file__).parent
DATE = '2026-11-29'
COLD_DATE = '2026-11-21'
COLD = 'bopp-chilled-bottles'
ORIGINAL_GUIDES = tuple(SLUGS) + (COLD,)
NEW_GUIDES = ('glassine-vs-pet-liners', 'cold-chain-adhesive-trial', 'jumbo-roll-storage')
GUIDES = ORIGINAL_GUIDES + NEW_GUIDES
LIMITED = ('ko', 'ur-PK', 'it', 'de')
CODES = {
    'es-419': 'es', 'en': 'en', 'zh-Hant': 'zh', 'zh-Hans': 'zh-cn', 'ru': 'ru',
    'ja': 'ja', 'pt-PT': 'pt', 'ko': 'ko', 'ur-PK': 'ur', 'it': 'it', 'de': 'de',
}
CATALOG = {
    'es-419': '/materiales-autoadhesivos-bobinas-madre',
    'en': '/self-adhesive-labelstock-jumbo-rolls',
    'zh-Hant': '/labelstock-jumbo-rolls-zh', 'zh-Hans': '/labelstock-jumbo-rolls-zh-cn',
    'ru': '/labelstock-jumbo-rolls-ru', 'ja': '/materials-ja',
    'pt-PT': '/pt/bobines-mae-autoadesivas.htm',
    **{lang: PRIORITY_ROUTES[lang]['catalog'] for lang in LIMITED},
}
REQUEST = {
    'es-419': '/cotizacion-muestras', 'en': '/quote-sample', 'zh-Hant': '/request-zh',
    'zh-Hans': '/request-zh-cn', 'ru': '/request-ru', 'ja': '/request-ja',
    'pt-PT': '/pt/amostras-orcamentos.htm',
    **{lang: PRIORITY_ROUTES[lang]['request'] for lang in LIMITED},
}
PT_ARTICLES = (
    'escolher-materiais-etiquetas', 'bopp-ou-pe', 'papel-termico-direto-ou-semibrilhante',
    'ensaio-papel-nao-revestido-a-d', 'resolver-falhas-aderencia', 'pedir-orcamento-bobines-mae',
)
COLD_EXISTING = {
    'es-419': '/guia-bopp-botellas-refrigeradas', 'ja': '/cold-bopp-ja',
    'pt-PT': '/pt/bopp-garrafas-refrigeradas.htm',
}
HEADERS = { # Hub, lead, sources, samples, catalogue.
    'es-419': (UI[0][0], UI[0][1], UI[0][8], UI[0][6], 'Catálogo de materiales'),
    'en': (UI[1][0], UI[1][1], UI[1][8], UI[1][6], 'Materials catalog'),
    'zh-Hant': (UI[2][0], UI[2][1], UI[2][8], UI[2][6], '產品目錄'),
    'ru': (UI[3][0], UI[3][1], UI[3][8], UI[3][6], 'Каталог материалов'),
    'zh-Hans': (UI[4][0], UI[4][1], UI[4][8], UI[4][6], '产品目录'),
    'ja': ('ニュース・材料ガイド', '粘着ラベル原反の選定、試験、調達に役立つ技術ガイド。', '技術資料', 'サンプルを依頼', '材料カタログ'),
    'pt-PT': ('Notícias e guias', 'Guias práticos para escolher, ensaiar e comprar materiais para etiquetas autoadesivas.', 'Referências técnicas', 'Pedir amostras', 'Catálogo de materiais'),
    'ko': ('뉴스·소재 가이드', '점착 라벨 원단의 선택, 시험 및 구매를 위한 실무 자료입니다.', '기술 참고 자료', '샘플 요청', '소재 카탈로그'),
    'ur-PK': ('خبریں اور تکنیکی رہنما', 'خود چپکنے والے لیبل مواد کے انتخاب، آزمائش اور خریداری کے لیے عملی رہنما۔', 'تکنیکی حوالہ جات', 'نمونہ طلب کریں', 'مواد کا کیٹلاگ'),
    'it': ('Notizie e guide', 'Guide pratiche per scegliere, provare e acquistare materiali autoadesivi per etichette.', 'Riferimenti tecnici', 'Richiedi campioni', 'Catalogo materiali'),
    'de': ('Neuigkeiten und Materialratgeber', 'Praxisratgeber zur Auswahl, Prüfung und Beschaffung von Haftmaterial für Etiketten.', 'Technische Quellen', 'Muster anfragen', 'Materialkatalog'),
}
OLD_HEADINGS = {
    'ko': ('원단 선택','시험에서 확인할 항목','문의에 필요한 정보'),
    'ur-PK': ('مواد کا انتخاب','آزمائش میں کیا جانچیں','درخواست کے لیے درکار معلومات'),
    'it': ('Scelta del materiale','Controlli durante la prova','Dati da inviare'),
    'de': ('Materialauswahl','Prüfpunkte im Versuch','Angaben für die Anfrage'),
}
FINAT = ('FINAT · Technical Handbook, 10th edition',
         'https://finat.com/documents/540/technical-handbook-2019-folder-low.pdf')
NEW_REFS = {
    'glassine-vs-pet-liners': [
        ('Avery Dennison · Liner Materials Technical Guide',
         'https://label.averydennison.com/eu/en/home/customer-tools-eu/customer-tools/document-library/technical-guides-liners-en.html'),
        FINAT,
    ],
    'cold-chain-adhesive-trial': [
        ('Avery Dennison · Adhesives Glossary',
         'https://label.averydennison.com/eu/en/home/products/adhesives/adhesives-glossary.html'),
        FINAT,
    ],
    'jumbo-roll-storage': [
        ('Avery Dennison · Label Storage and Conversion',
         'https://label.averydennison.com/content/dam/averydennison/lpm-responsive/europe/english/documents/technical-bulletins/product/compliance/certificates/recommendations/compliance-label-storage-conditions-conversion-dispensing.pdf'),
        ('Fedrigoni / Ritrama · Roll Products Technical Information',
         'https://selfadhesives.fedrigoni.com/wp-content/uploads/2021/03/brochure-roll-technical-data-2019-web-lv5.pdf'),
    ],
    COLD: [
        ('Avery Dennison · Adhesives Glossary',
         'https://label.averydennison.com/eu/en/home/products/adhesives/adhesives-glossary.html'),
        FINAT,
    ],
}
ARTICLE_PAGE = re.compile(r'<main\b[^>]*>(.*?)</main>', re.S)
STYLESHEET = re.compile(r'<link rel="stylesheet" href="[^"]+">')


def file_for(dist, route):
    if route.endswith('.htm'):
        return dist / route.removeprefix('/')
    return dist / '_pages' / (route.strip('/') + '.htm')


def hub_path(lang):
    if lang == 'pt-PT':
        return '/pt/noticias-guias.htm'
    if lang in LIMITED:
        return f'/news/{CODES[lang]}/index.htm'
    return f'/news-{CODES[lang]}'


def article_path(lang, guide):
    if guide == COLD and lang in COLD_EXISTING:
        return COLD_EXISTING[lang]
    if guide in SLUGS and lang == 'pt-PT':
        return '/pt/' + PT_ARTICLES[SLUGS.index(guide)] + '.htm'
    if guide in SLUGS and lang not in LIMITED:
        return f'/news-{guide}-{CODES[lang]}'
    return f'/news/{CODES[lang]}/{guide}.htm'


def alternatives(paths, origin):
    es_code = 'es-419' if paths['es-419'] == COLD_EXISTING['es-419'] else 'es'
    return ''.join(
        f'<link rel="alternate" hreflang="{es_code if code == "es-419" else code}" href="{origin}{url}">'
        for code, url in paths.items()
    ) + f'<link rel="alternate" hreflang="x-default" href="{origin}{paths["es-419"]}">'


def news_picker(html, paths, lang):
    links = ''.join(
        language_option('es' if code == 'es-419' else code, url,
                        'es' if lang == 'es-419' else lang)
        for code, url in paths.items()
    )
    return replace_once(
        r'(<details class="languages language-picker">.*?</summary>)<div class="language-options">.*?</div></details>',
        lambda m: m[1] + '<div class="language-options">' + links + '</div></details>',
        html,
    )


def add_news_nav(html, lang):
    link = f'<a class="news-nav-link" href="{hub_path(lang)}">{escape(HEADERS[lang][0])}</a>'
    return replace_once(
        r'(<header\b[^>]*>.*?</nav>)',
        lambda m: m[1].removesuffix('</nav>') + link + '</nav>',
        html,
    )


def card(route, title, description):
    return (
        f'<article class="news-card"><h2><a href="{route}">{escape(title)}</a></h2>'
        f'<p>{escape(description)}</p></article>'
    )


def article_body(guide, lang, copy):
    title, description, *sections = copy
    hub, _, sources, sample, catalog = HEADERS[lang]
    date = COLD_DATE if guide == COLD else DATE if guide in NEW_GUIDES else '2026-11-24'
    source_links = NEW_REFS.get(guide, REFS.get(SLUGS.index(guide)) if guide in SLUGS else None)
    body = (
        f'<article class="news-article"><nav><a href="{hub_path(lang)}">{escape(hub)}</a></nav><h1>{escape(title)}</h1>'
        f'<p class="news-meta">RolloBase · <time datetime="{date}">{date}</time></p><p class="news-lead">{escape(description)}</p>'
    )
    body += ''.join(f'<h2>{escape(heading)}</h2><p>{escape(text)}</p>' for heading, text in zip(sections[::2], sections[1::2]))
    if source_links:
        body += f'<h2>{escape(sources)}</h2><ul class="news-links">'
        body += ''.join(f'<li><a href="{escape(url, quote=True)}" rel="noopener">{escape(label)}</a></li>' for label, url in source_links)
        body += '</ul>'
    material = 'bopp' if guide in (COLD, 'cold-chain-adhesive-trial') else ''
    query = '?mode=sample' + ('&amp;material=' + material if material else '')
    body += (f'<aside class="news-related"><a href="{CATALOG[lang]}">{escape(catalog)}</a>'
             f'<a class="button" href="{REQUEST[lang]}{query}">{escape(sample)} →</a></aside></article>')
    return body, date


def render_new(template, title, description, body, paths, lang, origin, date=None):
    shell = news_picker(template.split('</head>', 1)[1], paths, lang)
    shell = replace_once(r'(<main\b[^>]*>).*?(</main>)', lambda m: m[1] + body + m[2], shell)
    styles = ''.join(STYLESHEET.findall(template)).replace('<link rel="stylesheet" href="/news.css">', '')
    canonical = origin + paths[lang]
    kind = 'Article' if date else 'CollectionPage'
    graph = {'@context':'https://schema.org', '@type':kind, 'name':title, 'description':description,
             'url':canonical, 'inLanguage':lang, 'publisher':{'@id':origin + '/#organization',
                                                              '@type':'Organization', 'name':'RolloBase'}}
    if date:
        graph.update(headline=title, datePublished=date, dateModified=DATE,
                     mainEntityOfPage=canonical, author={'@type':'Organization','name':'RolloBase'})
    encoded = json.dumps(graph, ensure_ascii=False).replace('</', '<\\/')
    lang_attr = f'lang="{lang}"' + (' dir="rtl"' if lang == 'ur-PK' else '')
    return (
        f'<!doctype html><html {lang_attr}><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f'<title>{escape(title)} | RolloBase</title><meta name="description" content="{escape(description, quote=True)}">'
        f'<link rel="canonical" href="{canonical}">{alternatives(paths, origin)}'
        f'<meta property="og:title" content="{escape(title, quote=True)}">'
        f'<meta property="og:description" content="{escape(description, quote=True)}">'
        f'<meta property="og:url" content="{canonical}"><meta property="og:type" content="{"article" if date else "website"}">'
        f'<meta property="og:site_name" content="RolloBase">{styles}<link rel="stylesheet" href="/news.css">'
        f'<script type="application/ld+json">{encoded}</script></head>{shell}'
    )


def apply_news_library(dist, origin):
    data = json.loads((ROOT / 'news-library-copy.json').read_text(encoding='utf-8'))
    templates = {}
    hubs = {lang: hub_path(lang) for lang in CODES}
    for lang in CODES:
        if lang in LIMITED:
            for route in PRIORITY_ROUTES[lang].values():
                file = file_for(dist, route)
                html = file.read_text(encoding='utf-8')
                file.write_text(add_news_nav(html, lang), encoding='utf-8')
            templates[lang] = file_for(dist, CATALOG[lang]).read_text(encoding='utf-8')
        else:
            templates[lang] = file_for(dist, hubs[lang]).read_text(encoding='utf-8')

    entries = {}
    new_cards = {lang: {} for lang in CODES}
    for guide in GUIDES:
        paths = {lang: article_path(lang, guide) for lang in CODES}
        for lang, route in paths.items():
            file = file_for(dist, route)
            if file.exists():
                html = file.read_text(encoding='utf-8')
                html = ALTERNATE.sub('', html).replace('</head>', alternatives(paths, origin) + '</head>', 1)
                html = news_picker(html, paths, lang)
                if guide == COLD:
                    title = unescape(re.search(r'<h1>([^<]+)</h1>', html)[1])
                    description = unescape(re.search(r'<meta name="description" content="([^"]+)"', html)[1])
                    new_cards[lang][guide] = card(route, title, description)
            else:
                copy = data[guide][lang]
                if len(copy) == 5:
                    copy = list(copy[:2]) + [part for pair in zip(OLD_HEADINGS[lang], copy[2:]) for part in pair]
                title, description = copy[:2]
                body, date = article_body(guide, lang, copy)
                html = render_new(templates[lang], title, description, body, paths, lang, origin, date)
                new_cards[lang][guide] = card(route, title, description)
                entries[route] = DATE
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(html, encoding='utf-8')

    for lang, route in hubs.items():
        file = file_for(dist, route)
        heading, description, *_ = HEADERS[lang]
        cards = ''.join(new_cards[lang][guide] for guide in NEW_GUIDES + (COLD,) + tuple(SLUGS)
                        if guide in new_cards[lang])
        if file.exists():
            html = templates[lang]
            html = replace_once(r'<div class="news-grid">', '<div class="news-grid">' + cards, html)
            html = ALTERNATE.sub('', html).replace('</head>', alternatives(hubs, origin) + '</head>', 1)
            html = news_picker(html, hubs, lang)
        else:
            body = f'<h1>{escape(heading)}</h1><p class="news-lead">{escape(description)}</p><div class="news-grid">{cards}</div>'
            html = render_new(templates[lang], heading, description, body, hubs, lang, origin)
        entries[route] = DATE
        file.write_text(html, encoding='utf-8')

    sitemap = dist / 'sitemap.xml'
    xml = sitemap.read_text(encoding='utf-8')
    added = 0
    for route, date in entries.items():
        loc = f'<loc>{escape(origin + route)}</loc>'
        if loc in xml:
            xml = replace_once(rf'({re.escape(loc)}<lastmod>)[^<]+', lambda m: m[1] + date, xml)
        else:
            xml = xml.replace('</urlset>', f'<url>{loc}<lastmod>{date}</lastmod></url></urlset>', 1)
            added += 1
    sitemap.write_text(xml, encoding='utf-8')
    return added
