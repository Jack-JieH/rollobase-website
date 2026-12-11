"""Add eleven-language buyer guides and connect the existing news editions."""
from html import escape, unescape
import json
from pathlib import Path
import re
from urllib.parse import parse_qs, urlsplit

from design_update import replace_once
from japanese import ALTERNATE
from news import REFS, SLUGS, UI
from priority_locales import ROUTES as PRIORITY_ROUTES, language_option

ROOT = Path(__file__).parent
DATE = '2026-11-29'
PRACTICE_DATE = '2026-12-05'
MATERIAL_LINKS_DATE = '2026-12-11'
COLD_DATE = '2026-11-21'
COLD = 'bopp-chilled-bottles'
ORIGINAL_GUIDES = tuple(SLUGS) + (COLD,)
NEW_GUIDES = ('glassine-vs-pet-liners', 'cold-chain-adhesive-trial', 'jumbo-roll-storage')
PRACTICE_GUIDES = ('die-cut-matrix-stripping', 'finished-label-barcode-verification', 'thermal-transfer-ribbon-compatibility')
GUIDES = ORIGINAL_GUIDES + NEW_GUIDES + PRACTICE_GUIDES
GUIDE_MATERIALS = {
    'thermal-transfer-ribbon-compatibility': ('coated',),
    'thermal-vs-semigloss': ('thermal', 'coated'),
    'bopp-vs-pe': ('bopp', 'pe'),
    'woodfree-a-d': ('woodfree',),
    'finished-label-barcode-verification': ('thermal', 'bopp'),
    'glassine-vs-pet-liners': ('release-paper',),
    COLD: ('bopp',),
    'cold-chain-adhesive-trial': ('bopp',),
}
LIMITED = ('ko', 'ur-PK', 'it', 'de')
CODES = {
    'es-419': 'es', 'en': 'en', 'zh-Hant': 'zh', 'zh-Hans': 'zh-cn', 'ru': 'ru',
    'ja': 'ja', 'pt-PT': 'pt', 'ko': 'ko', 'ur-PK': 'ur', 'it': 'it', 'de': 'de',
}
PRACTICE_IMAGES = dict(zip(PRACTICE_GUIDES, (
    ('/photos/release-liner.webp', 880, 660),
    ('/photos/news-barcode-quiet-zone.webp', 1000, 560),
    ('/photos/ribbon-wax-resin.webp', 880, 660),
)))
COVER_IMAGES = {
    'choose-labelstock': ('jumbo-coated.webp', 880, 660, 'coated'),
    'bopp-vs-pe': ('jumbo-bopp.webp', 880, 660, 'bopp'),
    'thermal-vs-semigloss': ('jumbo-thermal.webp', 880, 660, 'thermal'),
    'woodfree-a-d': ('paper-roll-detail.jpg', 820, 520, 'paper'),
    'label-adhesion-troubleshooting': ('squeezable-bottles.jpg', 900, 600, 'bottles'),
    'master-roll-quotation': ('jumbo-coated.webp', 880, 660, 'coated'),
    COLD: ('cold-bottle.png', 250, 802, 'cold'),
    'glassine-vs-pet-liners': ('release-liner.webp', 880, 660, 'liner'),
    'cold-chain-adhesive-trial': ('cold-bottle.png', 250, 802, 'cold'),
    'jumbo-roll-storage': ('jumbo-color-coated.webp', 880, 660, 'colored'),
}
ARTICLE_IMAGE_SUBJECTS = ('coated', 'bopp', 'thermal', 'paper', 'bottles', 'cold', 'liner', 'colored')
ARTICLE_IMAGE_ALTS = {
    'es-419': ('Bobina jumbo de papel semibrillante', 'Bobina jumbo de película BOPP', 'Bobina jumbo de papel térmico directo', 'Acercamiento del canto de un rollo de papel', 'Envases flexibles de plástico', 'Botella de plástico refrigerada con condensación', 'Rollo de papel siliconado', 'Bobinas de papel estucado de varios colores'),
    'en': ('Jumbo roll of semi-gloss coated paper', 'Jumbo roll of BOPP film', 'Jumbo roll of direct thermal paper', 'Close-up of the edge of a paper roll', 'Squeezable plastic bottles', 'Chilled plastic bottle with condensation', 'Roll of release liner paper', 'Rolls of coated paper in several colours'),
    'zh-Hant': ('半光銅版紙母卷', 'BOPP 薄膜母卷', '直熱感紙母卷', '紙卷端面特寫', '可擠壓塑膠瓶', '有凝結水氣的冷藏塑膠瓶', '離型底紙卷', '數捲不同顏色的銅版紙母卷'),
    'zh-Hans': ('半光铜版纸母卷', 'BOPP 薄膜母卷', '直热敏纸母卷', '纸卷端面特写', '可挤压塑料瓶', '表面凝结水汽的冷藏塑料瓶', '离型底纸卷', '数卷不同颜色的铜版纸母卷'),
    'ru': ('Джамбо-рулон полуглянцевой мелованной бумаги', 'Джамбо-рулон плёнки БОПП', 'Джамбо-рулон бумаги для прямой термопечати', 'Торец бумажного рулона крупным планом', 'Сжимаемые пластиковые флаконы', 'Охлаждённая пластиковая бутылка с конденсатом', 'Рулон антиадгезионной бумаги', 'Рулоны мелованной бумаги разных цветов'),
    'ja': ('半光沢コート紙の原反', 'BOPP フィルムの原反', 'ダイレクト感熱紙の原反', '紙ロールの端面の拡大写真', '押し出して使うプラスチック容器', '結露した冷蔵プラスチックボトル', '剥離紙のロール', '複数色のカラーコート紙原反'),
    'pt-PT': ('Bobine-mãe de papel revestido semibrilhante', 'Bobine-mãe de película BOPP', 'Bobine-mãe de papel térmico direto', 'Pormenor da extremidade de uma bobine de papel', 'Frascos de plástico flexíveis', 'Garrafa de plástico refrigerada com condensação', 'Bobine de papel siliconado', 'Bobines de papel revestido de várias cores'),
    'ko': ('반광 코팅지 점보롤', 'BOPP 필름 점보롤', '직접 감열지 점보롤', '종이 롤 단면의 확대 사진', '눌러 쓰는 플라스틱 용기', '표면에 결로가 생긴 냉장 플라스틱병', '이형지 롤', '여러 색상의 코팅지 점보롤'),
    'ur-PK': ('نیم چمک دار کوٹڈ کاغذ کا جمبو رول', 'BOPP فلم کا جمبو رول', 'براہ راست حرارتی کاغذ کا جمبو رول', 'کاغذ کے رول کے سرے کی قریب سے تصویر', 'دب جانے والی پلاسٹک کی بوتلیں', 'ٹھنڈی پلاسٹک کی بوتل جس پر نمی جمی ہوئی ہے', 'ریلیز لائنر کاغذ کا رول', 'مختلف رنگوں کے کوٹڈ کاغذ کے رول'),
    'it': ('Bobina madre di carta patinata semilucida', 'Bobina madre di film BOPP', 'Bobina madre di carta termica diretta', 'Primo piano del bordo di un rotolo di carta', 'Flaconi di plastica comprimibili', 'Bottiglia di plastica refrigerata con condensa', 'Rotolo di carta siliconata', 'Bobine di carta patinata di vari colori'),
    'de': ('Jumborolle aus halbglänzendem gestrichenem Papier', 'Jumborolle aus BOPP-Folie', 'Jumborolle aus Thermodirektpapier', 'Nahaufnahme der Stirnseite einer Papierrolle', 'Flexible Kunststoffflaschen', 'Gekühlte Kunststoffflasche mit Kondenswasser', 'Rolle mit Trennpapier', 'Rollen aus gestrichenem Papier in verschiedenen Farben'),
}
IMAGE_ALTS = {
    'es-419': ('Rollo de papel siliconado', 'Ejemplo de un código de barras con zona de silencio libre y otro con interferencias', 'Rollos de cinta de transferencia térmica'),
    'en': ('Roll of release liner paper', 'Two barcodes illustrating a clear and an obstructed quiet zone', 'Rolls of thermal transfer ribbon'),
    'zh-Hant': ('離型底紙卷', '條碼留白完整與留白遭侵入的對照示意', '熱轉印碳帶卷'),
    'zh-Hans': ('离型底纸卷', '条码留白完整与留白被侵占的对照示意', '热转印碳带卷'),
    'ru': ('Рулон антиадгезионной бумаги', 'Штрихкоды со свободной и перекрытой зоной покоя', 'Рулоны термотрансферной ленты'),
    'ja': ('剥離紙のロール', '余白が確保されたバーコードと余白に印刷が入り込んだ例', '熱転写リボンのロール'),
    'pt-PT': ('Bobine de papel siliconado', 'Códigos de barras com margens de silêncio livre e obstruída', 'Rolos de fita de transferência térmica'),
    'ko': ('이형지 롤', '여백이 확보된 바코드와 여백이 침범된 바코드 비교', '열전사 리본 롤'),
    'ur-PK': ('ریلیز لائنر کاغذ کا رول', 'بارکوڈ کے گرد صاف اور رکاوٹ والی خالی جگہ کی مثالیں', 'تھرمل ٹرانسفر ربن کے رول'),
    'it': ('Rotolo di carta siliconata', 'Due codici a barre con zona di rispetto libera e con interferenze', 'Rotoli di nastro a trasferimento termico'),
    'de': ('Rolle mit Trennpapier', 'Zwei Strichcodes mit freier und beeinträchtigter Ruhezone', 'Rollen mit Thermotransfer-Farbband'),
}
PRACTICE_CSS = '''
.news-cover,.news-article .news-photo{display:block;width:100%;height:auto;aspect-ratio:16/9;object-fit:contain;background:#eef0f2;border-radius:8px}
.news-card .news-cover{margin-bottom:16px}
main :is(.news-cover,.news-photo){margin:22px 0 26px}
main .news-card .news-cover{margin:0 0 16px}
.news-material-links{display:grid;gap:12px;list-style:none;padding:0;margin:0}
.news-material-links li{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:6px 18px}
.news-material-links li a{margin:0}
'''
NEWS_STYLESHEET = '<link rel="stylesheet" href="/news.css?v=20261211-materials">'
NEWS_CARD = re.compile(r'(<article class="news-card">)(.*?</article>)', re.S)
CARD_LINK = re.compile(r'<h2><a href="([^"]+)"')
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


def cover_media(guide, lang):
    if guide in PRACTICE_IMAGES:
        return (*PRACTICE_IMAGES[guide], IMAGE_ALTS[lang][PRACTICE_GUIDES.index(guide)])
    filename, width, height, subject = COVER_IMAGES[guide]
    return f'/photos/{filename}', width, height, ARTICLE_IMAGE_ALTS[lang][ARTICLE_IMAGE_SUBJECTS.index(subject)]


def cover(guide, lang, decorative=False):
    url, width, height, alt = cover_media(guide, lang)
    alt = '' if decorative else alt
    return (f'<img class="news-cover" src="{url}" width="{width}" height="{height}" '
            f'alt="{escape(alt, quote=True)}" loading="lazy" decoding="async">')


def existing_article_cover(html, guide, lang, origin):
    # The older article generator already placed product photography on four guides.
    if 'class="news-photo"' not in html:
        previous = r'<p class="news-lead">.*?</p>' if 'class="news-lead"' in html else r'<h1\b[^>]*>.*?</h1>'
        html = replace_once(previous, lambda match: match[0] + cover(guide, lang), html)
    source = cover_media(guide, lang)[0]
    if 'property="og:image"' not in html:
        html = html.replace('</head>', f'<meta property="og:image" content="{origin}{source}"></head>', 1)
    if '<link rel="stylesheet" href="/news.css">' not in html:
        return html.replace('</head>', NEWS_STYLESHEET + '</head>', 1)
    return html.replace('<link rel="stylesheet" href="/news.css">', NEWS_STYLESHEET, 1)


def card(route, title, description, image=''):
    return (
        f'<article class="news-card">{image}<h2><a href="{route}">{escape(title)}</a></h2>'
        f'<p>{escape(description)}</p></article>'
    )


def catalog_materials(html):
    """Use the same product names, destinations and language fallbacks as the catalog."""
    materials = {}
    for item in re.findall(r'<article class="finder-card\b[^>]*>.*?</article>', html, re.S):
        title = re.search(r'<h[23]>(.*?)</h[23]>', item, re.S)[1]
        actions = re.search(r'<div class="finder-actions">(.*?)</div>', item, re.S)[1]
        details, sample = re.findall(r'<a\b([^>]*\bhref="([^"]+)"[^>]*)>', actions)
        sample_url = urlsplit(unescape(sample[1]))
        if sample_url.fragment == 'compare':
            code = 'woodfree'
            route = unescape(sample[1])
        else:
            code = parse_qs(sample_url.query)['material'][0]
            route = unescape(details[1])
        materials[code] = (unescape(re.sub('<[^>]+>', '', title)), route, 'hreflang="en"' in details[0])
    return materials


def material_links(guide, lang, materials):
    rows = []
    sample = HEADERS[lang][3]
    for code in GUIDE_MATERIALS[guide]:
        title, route, english = materials[code]
        language = ' hreflang="en"' if english else ''
        label = title + (' (EN)' if english else '')
        sample_href = f'{REQUEST[lang]}?mode=sample&material={code}'
        rows.append(
            f'<li><a href="{escape(route, quote=True)}"{language}>{escape(label)}</a>'
            f'<a class="button" href="{escape(sample_href, quote=True)}" '
            f'aria-label="{escape(sample + " · " + title, quote=True)}">{escape(sample)} →</a></li>'
        )
    return '<aside class="news-related"><ul class="news-material-links">' + ''.join(rows) + '</ul></aside>'


def article_body(guide, lang, copy):
    title, description, *sections = copy
    hub, _, sources, sample, catalog = HEADERS[lang]
    date = COLD_DATE if guide == COLD else DATE if guide in NEW_GUIDES else '2026-11-24'
    if guide in PRACTICE_GUIDES:
        date = PRACTICE_DATE
    source_links = NEW_REFS.get(guide, REFS.get(SLUGS.index(guide)) if guide in SLUGS else None)
    body = (
        f'<article class="news-article"><nav><a href="{hub_path(lang)}">{escape(hub)}</a></nav><h1>{escape(title)}</h1>'
        f'<p class="news-meta">RolloBase · <time datetime="{date}">{date}</time></p><p class="news-lead">{escape(description)}</p>'
        + cover(guide, lang)
    )
    body += ''.join(f'<h2>{escape(heading)}</h2><p>{escape(text)}</p>' for heading, text in zip(sections[::2], sections[1::2]))
    if source_links:
        body += f'<h2>{escape(sources)}</h2><ul class="news-links">'
        body += ''.join(f'<li><a href="{escape(url, quote=True)}" rel="noopener">{escape(label)}</a></li>' for label, url in source_links)
        body += '</ul>'
    body += (f'<aside class="news-related"><a href="{CATALOG[lang]}">{escape(catalog)}</a>'
             f'<a class="button" href="{REQUEST[lang]}?mode=sample">{escape(sample)} →</a></aside></article>')
    return body, date


def render_new(template, title, description, body, paths, lang, origin, date=None, image_url=''):
    shell = news_picker(template.split('</head>', 1)[1], paths, lang)
    shell = replace_once(r'(<main\b[^>]*>).*?(</main>)', lambda m: m[1] + body + m[2], shell)
    styles = ''.join(STYLESHEET.findall(template)).replace('<link rel="stylesheet" href="/news.css">', '')
    canonical = origin + paths[lang]
    kind = 'Article' if date else 'CollectionPage'
    graph = {'@context':'https://schema.org', '@type':kind, 'name':title, 'description':description,
             'url':canonical, 'inLanguage':lang, 'publisher':{'@id':origin + '/#organization',
                                                              '@type':'Organization', 'name':'RolloBase'}}
    if date:
        graph.update(headline=title, datePublished=date, dateModified=max(date, DATE),
                     mainEntityOfPage=canonical, author={'@type':'Organization','name':'RolloBase'})
    if image_url:
        graph['image'] = image_url
    social_image = f'<meta property="og:image" content="{image_url}">' if image_url else ''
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
        f'<meta property="og:site_name" content="RolloBase">{social_image}{styles}{NEWS_STYLESHEET}'
        f'<script type="application/ld+json">{encoded}</script></head>{shell}'
    )


def apply_news_library(dist, origin):
    data = json.loads((ROOT / 'news-library-copy.json').read_text(encoding='utf-8'))
    data.update(json.loads((ROOT / 'news-practice-copy.json').read_text(encoding='utf-8')))
    barcode_photo = ROOT / 'news-barcode-quiet-zone.webp'
    (dist / 'photos' / barcode_photo.name).write_bytes(barcode_photo.read_bytes())
    with (dist / 'news.css').open('a', encoding='utf-8') as stylesheet:
        stylesheet.write(PRACTICE_CSS)
    templates = {}
    materials = {}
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
        materials[lang] = catalog_materials(file_for(dist, CATALOG[lang]).read_text(encoding='utf-8'))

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
                html = existing_article_cover(html, guide, lang, origin)
                if guide == COLD:
                    title = unescape(re.search(r'<h1>([^<]+)</h1>', html)[1])
                    description = unescape(re.search(r'<meta name="description" content="([^"]+)"', html)[1])
                    new_cards[lang][guide] = card(route, title, description, cover(guide, lang, decorative=True))
            else:
                copy = data[guide][lang]
                if len(copy) == 5:
                    copy = list(copy[:2]) + [part for pair in zip(OLD_HEADINGS[lang], copy[2:]) for part in pair]
                title, description = copy[:2]
                body, date = article_body(guide, lang, copy)
                image_url = origin + cover_media(guide, lang)[0]
                html = render_new(templates[lang], title, description, body, paths, lang, origin, date, image_url)
                new_cards[lang][guide] = card(route, title, description, cover(guide, lang, decorative=True))
                entries[route] = max(date, DATE)
            # The three full chilled-bottle guides already link both product and BOPP sample.
            if guide in GUIDE_MATERIALS and not (guide == COLD and lang in COLD_EXISTING):
                html = replace_once(r'<aside class="news-related">.*?</aside>',
                                    lambda _: material_links(guide, lang, materials[lang]), html)
                html = replace_once(r'("dateModified"\s*:\s*")[^"]+', lambda m: m[1] + MATERIAL_LINKS_DATE, html)
                entries[route] = MATERIAL_LINKS_DATE
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(html, encoding='utf-8')

    for lang, route in hubs.items():
        file = file_for(dist, route)
        heading, description, *_ = HEADERS[lang]
        cards = ''.join(new_cards[lang][guide] for guide in PRACTICE_GUIDES + NEW_GUIDES + (COLD,) + tuple(SLUGS)
                        if guide in new_cards[lang])
        if file.exists():
            html = templates[lang]
            existing_guides = {article_path(lang, guide): guide for guide in GUIDES}

            def add_thumbnail(match):
                existing_guide = existing_guides[CARD_LINK.search(match[2])[1]]
                return match[1] + cover(existing_guide, lang, decorative=True) + match[2]

            html = NEWS_CARD.sub(add_thumbnail, html)
            html = html.replace('<link rel="stylesheet" href="/news.css">', NEWS_STYLESHEET, 1)
            html = replace_once(r'<div class="news-grid">', '<div class="news-grid">' + cards, html)
            html = ALTERNATE.sub('', html).replace('</head>', alternatives(hubs, origin) + '</head>', 1)
            html = news_picker(html, hubs, lang)
        else:
            body = f'<h1>{escape(heading)}</h1><p class="news-lead">{escape(description)}</p><div class="news-grid">{cards}</div>'
            html = render_new(templates[lang], heading, description, body, hubs, lang, origin)
        entries[route] = PRACTICE_DATE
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
