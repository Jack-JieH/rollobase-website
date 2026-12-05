"""Assemble the shared material selection and purchase layout from published pages."""
from html import escape, unescape
import json
from pathlib import Path
import re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit


HEAD = re.compile(r'<header>(.*?)</header>', re.S)
NAV = re.compile(r'<nav\b[^>]*>(.*?)</nav>', re.S)
ANCHOR = re.compile(r'<a\b[^>]*\bhref="([^"]+)"[^>]*>(.*?)</a>', re.S)
LANG = re.compile(r'<html\b[^>]*\blang="([^"]+)"')
CANONICAL = re.compile(r'<link rel="canonical" href="([^"]+)">')
CARD = re.compile(r'<article class="finder-card[^"]*"[^>]*\bdata-product="([^"]+)"[^>]*>(.*?)</article>', re.S)
HEADING = re.compile(r'<h[123][^>]*>(.*?)</h[123]>', re.S)
PHOTO = re.compile(r'<figure class="site-photo[^"]*">.*?</figure>', re.S)
BUY_HEAD = re.compile(r'<section class="buy-head"><div>(.*?)</div><div>(.*?)</div></section>(<div class="site-photo-pair">.*?</div>)?', re.S)
FORM = re.compile(r'(<form id="inquiry"[^>]*>)(.*?)(</form>)', re.S)
FIELD = re.compile(r'<label\b[^>]*>.*?</label>', re.S)
MODE = ('family', 'use')
APPLICATION_SCENARIOS = (('logistics', 'thermal'), ('rigid', 'bopp'), ('squeeze', 'pe'), ('equipment', 'pet'))
MATERIAL_SOLUTIONS = (
    ('logistics', 'thermal', 'jumbo-thermal.webp'),
    ('converting', 'release-paper', 'release-liner.webp'),
    (None, None, 'jumbo-coated.webp'),
)


LABEL_NAMES = (
    'language apps materials by_family by_use quote white clear ribbon photo '
    'face glue liner confirm more person organization contact quantity destination unsure menu'
).split()
LABELS = {
    'es-419': 'Español|Aplicaciones|Encuentra tu material|Por material|Por aplicación|Solicitar cotización|BOPP blanco|BOPP transparente|Ribbons en bobinas jumbo|Foto por incorporar|Material frontal|Adhesivo|Liner|Confirmar por referencia|Medidas y requisitos adicionales (opcional)|Nombre de contacto|Empresa (opcional)|Correo electrónico o WhatsApp|Cantidad estimada y unidad|País de destino|Aún no sé|Menú',
    'en': 'English|Applications|Find your material|By material|By application|Request a quote|White BOPP|Clear BOPP|Thermal transfer ribbon jumbo rolls|Product photo pending|Facestock|Adhesive|Release liner|Confirm by grade|Roll dimensions and other details (optional)|Contact name|Company (optional)|Email or WhatsApp|Estimated quantity and unit|Destination country|Not sure yet|Menu',
    'zh-Hant': '繁體中文|應用選材|找到適合的母卷材料|按材料找|按使用條件找|詢價|白色 BOPP|透明 BOPP|碳帶母卷|待補實拍照片|面材|膠黏劑|離型底材|依規格核對|補充卷寬、卷長或用途（選填）|聯絡人姓名|公司名稱（選填）|Email 或 WhatsApp|預估數量及單位|目的國|尚未確定|選單',
    'zh-Hans': '简体中文|应用选材|找到合适的母卷材料|按材料查找|按使用条件查找|询价|白色 BOPP|透明 BOPP|碳带母卷|待补实拍照片|面材|胶黏剂|离型底材|按规格核对|补充卷宽、卷长或用途（选填）|联系人姓名|公司名称（选填）|邮箱或 WhatsApp|预估数量及单位|目的国|尚未确定|菜单',
    'ru': 'Русский|Применение|Подберите материал|По материалу|По применению|Запросить цену|Белый БОПП|Прозрачный БОПП|Джамбо-рулоны термотрансферной ленты|Фото уточняется|Лицевой материал|Клей|Подложка|Уточняется по спецификации|Размеры рулона и прочие данные (необязательно)|Имя контактного лица|Компания (необязательно)|Эл. почта или WhatsApp|Ориентировочное количество и единица|Страна назначения|Пока не определено|Меню',
    'ja': '日本語|用途から探す|ラベル原反を選ぶ|基材で探す|用途で探す|見積依頼|白色 BOPP|透明 BOPP|熱転写リボン原反|製品写真準備中|表面基材|粘着剤|剥離基材|品種ごとに確認|巻幅・巻長・用途など（任意）|ご担当者名|会社名（任意）|メールまたは WhatsApp|予定数量と単位|仕向国|未定|メニュー',
    'pt-PT': 'Português|Aplicações|Encontre o seu material|Por material|Por aplicação|Pedir orçamento|BOPP branco|BOPP transparente|Bobines-mãe de fitas de transferência térmica|Fotografia por adicionar|Material frontal|Adesivo|Suporte siliconizado|Confirmar por referência|Medidas da bobine e outros dados (opcional)|Nome do contacto|Empresa (opcional)|Email ou WhatsApp|Quantidade estimada e unidade|País de destino|Ainda não definido|Menu',
    'ko': '한국어|용도|적합한 소재 찾기|소재별|용도별|견적 요청|백색 BOPP|투명 BOPP|열전사 리본 점보롤|제품 사진 준비 중|표면재|점착제|이형지|사양별 확인|롤 치수 및 용도 추가 (선택)|담당자 이름|회사명 (선택)|이메일 또는 WhatsApp|예상 수량 및 단위|도착 국가|미정|메뉴',
    'ur-PK': 'اردو|استعمال|موزوں مواد تلاش کریں|مواد کے لحاظ سے|استعمال کے لحاظ سے|قیمت کی درخواست|سفید BOPP|شفاف BOPP|تھرمل ٹرانسفر ربن کے جمبو رول|تصویر زیرِ تیاری|سطحی مواد|چپکنے والا مادہ|ریلیز لائنر|خصوصیات کی تصدیق کریں|رول کے طول و عرض اور دیگر تفصیل (اختیاری)|رابطہ فرد کا نام|کمپنی (اختیاری)|ای میل یا WhatsApp|اندازاً مقدار اور اکائی|منزل کا ملک|ابھی معلوم نہیں|مینو',
    'it': 'Italiano|Applicazioni|Trova il materiale adatto|Per materiale|Per applicazione|Richiedi preventivo|BOPP bianco|BOPP trasparente|Bobine madri di nastri a trasferimento termico|Foto da aggiungere|Frontale|Adesivo|Supporto siliconato|Da confermare per referenza|Misure della bobina e altri dati (facoltativo)|Nome del referente|Azienda (facoltativo)|Email o WhatsApp|Quantità stimata e unità|Paese di destinazione|Da definire|Menu',
    'de': 'Deutsch|Anwendungen|Passendes Material finden|Nach Material|Nach Anwendung|Angebot anfragen|Weißes BOPP|Transparentes BOPP|Jumborollen mit Thermotransferband|Produktfoto folgt|Obermaterial|Klebstoff|Trennmaterial|Sortenbezogen bestätigen|Rollenmaße und weitere Angaben (optional)|Name der Kontaktperson|Firma (optional)|E-Mail oder WhatsApp|Voraussichtliche Menge und Einheit|Bestimmungsland|Noch offen|Menü',
}
LABELS = {lang: dict(zip(LABEL_NAMES, row.split('|'))) for lang, row in LABELS.items()}
ABOUT_EN_LABELS = {
    'ko': '회사 소개 (EN)',
    'ur-PK': 'کمپنی کا تعارف (EN)',
    'it': 'Chi siamo (EN)',
    'de': 'Über uns (EN)',
}


def plain(value):
    return unescape(re.sub(r'<[^>]+>', '', value)).strip()


def url_with(path, **params):
    url = urlsplit(unescape(path))
    query = dict(parse_qsl(url.query, keep_blank_values=True))
    query.update(params)
    return escape(urlunsplit(url._replace(query=urlencode(query))), quote=True)


def route(html):
    return urlsplit(unescape(CANONICAL.search(html)[1])).path or '/'


def product_data(html):
    cards = {}
    for key, inner in CARD.findall(html):
        links = ANCHOR.findall(inner)
        title = HEADING.search(inner)
        photo = PHOTO.search(inner)
        caption = re.search(r'<p class="finder-caption">.*?</p>', inner, re.S)
        description = re.search(r'<p>(.*?)</p>', inner, re.S)
        if title and links:
            cards[key] = (title[1], links[0][0], photo[0] if photo else '', description[1] if description else '',
                          caption[0] if caption else '')
    return cards


def header(html, labels, routes, material_solutions):
    block = HEAD.search(html)[1]
    nav = NAV.search(block)
    brand = re.search(r'<a\b[^>]*\bclass="brand"[^>]*>.*?</a>', block, re.S)[0]
    picker = re.search(r'<details class="languages language-picker">.*?</details>', block, re.S)[0]
    picker = re.sub(r'(<img[^>]*>)<span>[^<]*</span>', lambda m: m[1] + '<span>' + escape(labels['language']) + '</span>', picker, count=1)
    current = route(html)
    links = [(unescape(a), b) for a, b in ANCHOR.findall(nav[1])]
    home = routes.get('home')
    catalog = routes['catalog']
    request = routes['request']
    company = routes.get('company')
    current_nav = [(p, t) for p, t in links if p not in (home, catalog, request, company)]
    if company:
        nav_links = [(p, t) for p, t in links if p == company]
    else:
        nav_links = [('/about', escape(ABOUT_EN_LABELS[LANG.search(html)[1]]))]
    nav_links.append((catalog, next((t for p, t in links if p == catalog), escape(labels['materials']))))
    nav_links.append((catalog + '#application-solutions', escape(material_solutions['nav'])))
    nav_links += current_nav
    nav_links.append((request, next((t for p, t in links if p == request), escape(labels['quote']))))
    markup = ''.join(
        '<a href="' + escape(p, quote=True) + '"' + (' aria-current="page"' if p == current else '')
        + (' hreflang="en"' if company is None and p == '/about' else '') + f'>{t}</a>'
        for p, t in nav_links
    )
    quote = f'<a class="button purchase-quote" href="{url_with(request, mode="quote")}">{escape(labels["quote"])}</a>'
    mobile = f'<details class="purchase-mobile"><summary aria-label="{escape(labels["menu"], quote=True)}">☰</summary><nav>{markup}{quote}</nav></details>'
    updated = (
        f'<header class="purchase-header"><div class="topline wrap">{brand}'
        f'<nav class="purchase-nav">{markup}</nav><div class="purchase-head-actions">{picker}{quote}{mobile}</div></div></header>'
    )
    return HEAD.sub(lambda _: updated, html, count=1)


def home_layout(html, labels, routes, catalog, material_solutions):
    materials = product_data(catalog)
    if not all(code in materials for code in ('coated', 'thermal', 'bopp', 'pet', 'synthetic-paper')):
        raise ValueError('Homepage needs the existing paper, thermal and film catalog entries')
    coated, thermal, bopp, pet, synthetic = (materials[i] for i in ('coated', 'thermal', 'bopp', 'pet', 'synthetic-paper'))
    links = re.search(r'<div class="hero-actions">(.*?)</div>', html, re.S)
    catalog_link, sample, quote = re.findall(r'<a\b.*?</a>', links[1], re.S)
    quote = quote.replace('class="hero-quote"', 'class="button purchase-quote"')
    sample = sample.replace('class="button button-outline"', 'class="button purchase-secondary"')
    catalog_link = catalog_link.replace('class="button"', 'class="button purchase-secondary"')
    html = html[:links.start(1)] + quote + catalog_link + sample + html[links.end(1):]
    if LANG.search(html)[1] == 'es-419':
        intro = ('<h1>Bobinas jumbo para etiquetas autoadhesivas</h1>'
                 '<p>Bobinas de papel y película sin imprimir para impresores y convertidores de etiquetas. '
                 'Las cintas de transferencia térmica se cotizan por separado.</p>')
        html = re.sub(r'<h1>.*?</h1><p>.*?</p>', lambda _: intro, html, count=1, flags=re.S)
    image = thermal[2].replace('loading="lazy"', 'fetchpriority="high"')
    html = html.replace('</section>', f'{image}</section>', 1)

    def home_card(title, path, photo, description):
        media = photo or f'<div class="product-photo-pending">{escape(labels["photo"])}</div>'
        return f'<a class="home-material-card" href="{path}">{media}<div><h3>{title}</h3>{f"<p>{description}</p>" if description else ""}<span aria-hidden="true">→</span></div></a>'

    cards = [
        home_card(coated[0], coated[1], coated[2], coated[3]),
        home_card(thermal[0], thermal[1], thermal[2], thermal[3]),
        home_card(escape(labels['clear']), url_with(bopp[1], bopp_face='clear'), bopp[2], ''),
        home_card(pet[0], pet[1], pet[2], pet[3]),
        home_card(synthetic[0], synthetic[1], synthetic[2], synthetic[3]),
    ]
    filters = re.findall(r'<option value="(logistics|rigid|squeeze|equipment)">(.*?)</option>', catalog, re.S)
    applications = ''.join(f'<a href="{url_with(routes["catalog"], use=key)}">{text}<span aria-hidden="true"> →</span></a>' for key, text in filters)
    groups = (
        f'<section class="wrap home-materials"><h2>{escape(labels["materials"])}</h2><div>{"".join(cards)}</div></section>'
        f'<section class="home-applications" id="select-by-use"><div class="wrap"><h2>{escape(material_solutions["nav"])}</h2>'
        f'<div>{applications}</div><p class="application-guide-link">'
        f'<a href="{routes["catalog"]}#application-solutions">{escape(material_solutions["title"])} →</a></p></div></section>'
    )
    html = re.sub(r'<section id="materials">.*?</section>', '', html, count=1, flags=re.S)
    groups = groups.replace('class="wrap home-materials"', 'class="wrap home-materials" id="materials"', 1)
    groups = groups.replace('</div></section>', '</div>' + catalog_link.replace('class="button purchase-secondary"', 'class="button purchase-secondary home-catalog-link"') + '</section>', 1)
    return html.replace('</section>', '</section>' + groups, 1)


def structure(labels, face):
    parts = ((labels['face'], face), (labels['glue'], escape(labels['confirm'])), (labels['liner'], escape(labels['confirm'])))
    return '<dl class="material-structure">' + ''.join(f'<div><dt>{escape(key)}</dt><dd>{value}</dd></div>' for key, value in parts) + '</dl>'


def catalog_layout(html, labels):
    if 'data-product-finder' not in html:
        return html
    tabs = '<div class="finder-modes">' + ''.join(
        f'<button type="button" data-filter-mode="{mode}" aria-pressed="{str(mode == "family").lower()}">{escape(labels[key])}</button>'
        for mode, key in zip(MODE, ('by_family', 'by_use'))
    ) + '</div>'
    html = re.sub(r'(<form class="finder-toolbar"[^>]*>)', lambda m: m[1] + tabs, html, count=1)

    def card(match):
        if match[1] == 'release-paper':
            return match[0]
        title = HEADING.search(match[2])
        summary = structure(labels, title[1])
        if match[1] == 'bopp':
            destination = ANCHOR.search(match[2])[1]
            summary += '<div class="bopp-catalog-variants">' + ''.join(
                f'<a href="{url_with(destination, bopp_face=face)}">{escape(labels[face])} →</a>'
                for face in ('clear', 'white')
            ) + '</div>'
        patched = match[0][:match.start(2)-match.start()] + match[2].replace(
            title[0], title[0] + summary, 1
        )
        return patched + '</article>'

    return CARD.sub(card, html)


def add_application_guide(html, copy, material_solutions, routes):
    can_filter = 'data-product-finder' in html
    catalog, request = routes['catalog'], routes['request']
    material_cards = []
    for (use, material, photo), (title, overview, trial, link) in zip(MATERIAL_SOLUTIONS, material_solutions['solutions']):
        if use and can_filter:
            href = url_with(catalog, use=use) + '#product-finder'
        elif material and not can_filter:
            href = url_with(request, mode='sample', material=material)
            link = copy['sampleLink']
        else:
            href = catalog + '#product-finder'
        material_cards.append(
            f'<article class="application-scenario"><h3>{escape(title)}</h3>'
            f'<img class="solution-photo" src="/photos/{photo}" width="880" height="660" alt="" loading="lazy" decoding="async">'
            f'<p>{escape(overview)}</p>'
            f'<p>{escape(trial)}</p><a href="{href}">{escape(link)} →</a></article>'
        )
    cards = []
    for (use, material), (title, candidates, tests) in zip(APPLICATION_SCENARIOS, copy['scenarios']):
        if can_filter:
            href = url_with(catalog, use=use) + '#product-finder'
            label = copy['filterLink']
        else:
            href = url_with(request, mode='sample', material=material)
            label = copy['sampleLink']
        cards.append(
            f'<article class="application-scenario"><h3>{escape(title)}</h3><p>{escape(candidates)}</p>'
            f'<p>{escape(tests)}</p><a href="{href}">{escape(label)} →</a></article>'
        )
    compare = re.search(r'href="([^"]+#compare)"', html)
    compare_link = f'<a href="{compare[1]}">{escape(copy["specsLink"])} →</a>' if compare else ''
    fields = ''.join(f'<dt>{escape(label)}</dt><dd>{escape(detail)}</dd>'
                     for label, detail in zip(copy['fieldLabels'], copy['fieldDetails']))
    sample = f'<a class="button" href="{url_with(request, mode="sample")}">{escape(copy["sampleLink"])}</a>'
    guide = (
        f'<section class="catalog-guidance application-guide" id="application-solutions" aria-labelledby="application-title">'
        f'<div class="material-solutions-panel">'
        f'<h2 id="application-title">{escape(material_solutions["title"])}</h2>'
        f'<p>{escape(material_solutions["intro"])}</p>'
        f'<div class="application-scenarios application-scenarios--materials">{"".join(material_cards)}</div></div>'
        f'<h2>{escape(copy["heading"])}</h2><p>{escape(copy["intro"])}</p>'
        f'<div class="application-scenarios">{"".join(cards)}</div>'
        f'<h2>{escape(copy["specsHeading"])}</h2><p>{escape(copy["specsIntro"])}</p>'
        f'<dl class="application-specs">{fields}</dl><p>{escape(copy["confirm"])}</p>'
        f'<div class="application-guide-actions">{compare_link}{sample}</div></section>'
    )
    marker = re.compile(r'(<section class="products")([^>]*>)(.*?</section>)', re.S)

    def add_after_products(found):
        anchor = ' id="product-finder"' if not re.search(r'\bid=', found[2]) else ''
        return found[1] + anchor + found[2] + found[3] + guide

    html, count = marker.subn(add_after_products, html, count=1)
    if count != 1:
        raise ValueError(f'Product catalog section missing: {catalog}')
    return html


def detail_layout(html, labels):
    def replace(match):
        lead, actions, photo = match.groups()
        material = re.search(r'(?:\?|&amp;)material=([^&"]+)', actions)
        if not material:
            return match[0]
        title = HEADING.search(lead)
        bopp = material[1] == 'bopp'
        face = title[1]
        if bopp:
            choices = ''.join(
                f'<button type="button" data-bopp-variant="{variant}" aria-pressed="false">{escape(labels[variant])}</button>'
                for variant in ('clear', 'white')
            )
            lead += '<div class="bopp-variants">' + choices + '</div>'
            face = f'<span data-selected-face>{face}</span>'
        summary = f'<div id="construction-summary">{structure(labels, face)}</div>'
        actions = re.sub(r'<a\b[^>]*>', lambda a: a[0].replace('class="buy-link"', 'class="button purchase-quote"' if 'mode=quote' in a[0] else 'class="button purchase-secondary"'), actions)
        anchors = re.findall(r'<a\b.*?</a>', actions, re.S)
        if len(anchors) == 2:
            actions = ''.join(sorted(anchors, key=lambda a: 'mode=quote' not in a))
        pending = f'<div class="bopp-photo-pending product-photo-pending">{escape(labels["photo"])}</div>' if photo and bopp else ''
        return (
            '<section class="buy-head product-lead' + (' has-photo' if photo else '') + '">'
            + (photo or '') + pending + f'<div class="product-lead-copy">{lead}{summary}'
            f'<div class="product-lead-actions">{actions}</div></div></section>'
        )

    return BUY_HEAD.sub(replace, html, count=1)


def request_layout(html, labels):
    def compact(match):
        form = match[2]
        fields = {re.search(r'\bname="([^"]+)"', label)[1]: label for label in FIELD.findall(form)}
        basic = ('mode', 'material', 'option', 'bopp_face', 'quantity', 'port', 'company', 'buyer_contact')
        for field, key in [('company', 'person'), ('buyer_contact', 'contact'), ('port', 'destination'), ('quantity', 'quantity')]:
            fields[field] = re.sub(r'(<label[^>]*>)[^<]*', lambda m: m[1] + escape(labels[key]), fields[field], count=1)
        fields['quantity'] = re.sub(r'type="number"[^>]*', 'type="text"', fields['quantity'], count=1)
        fields['material'] = re.sub(r'(<option value="">).*?(</option>)', lambda m: m[1] + escape(labels['unsure']) + m[2], fields['material'], count=1)
        other = f'<label>{escape(labels["organization"])}<input name="company_name" type="text" autocomplete="organization"></label>'
        other += ''.join(markup for name, markup in fields.items() if name not in basic)
        essentials = ''.join(fields[name] for name in basic)
        actions = form[form.index('<a id="send-whatsapp"'):]
        modes = ''.join(f'<button type="button" data-request-mode="{value}" aria-pressed="false">{label}</button>'
                        for value, label in re.findall(r'<option value="(sample|quote)">(.*?)</option>', fields['mode'], re.S))
        return (
            match[1] + f'<div class="request-switch" hidden>{modes}</div><p class="request-selection-summary" aria-live="polite" hidden></p><div class="request-basics fieldgrid">{essentials}</div>'
            f'<details class="sample-specs"><summary>{escape(labels["more"])}</summary><div class="fieldgrid">{other}</div></details>'
            f'<div class="request-actions">{actions}</div>' + match[3]
        )

    return FORM.sub(compact, html, count=1).replace('<body class="unified-site"', '<body class="unified-site purchase-request"', 1)


def apply_site_design(pages):
    guide_copy = json.loads(Path(__file__).with_name('application-spec-copy.json').read_text(encoding='utf-8'))
    material_solutions = json.loads(Path(__file__).with_name('material-solutions-copy.json').read_text(encoding='utf-8'))
    routes = {}
    catalogs = {}
    for html in pages.values():
        lang = LANG.search(html)[1]
        locale = routes.setdefault(lang, {})
        if 'brand-banner--home"' in html:
            locale['home'] = route(html)
        if 'brand-banner--catalog"' in html:
            locale['catalog'] = route(html)
            catalogs[lang] = html
        if 'brand-banner--company"' in html:
            locale['company'] = route(html)
        if '<form id="inquiry"' in html:
            locale['request'] = route(html)

    for page, html in pages.items():
        lang = LANG.search(html)[1]
        labels = LABELS[lang]
        html = header(html, labels, routes[lang], material_solutions[lang])
        if 'brand-banner--home"' in html:
            html = home_layout(html, labels, routes[lang], catalogs[lang], material_solutions[lang])
        elif 'brand-banner--catalog"' in html:
            html = add_application_guide(catalog_layout(html, labels), guide_copy[lang], material_solutions[lang], routes[lang])
        elif '<form id="inquiry"' in html:
            html = request_layout(html, labels)
        elif '<section class="buy-head"' in html:
            html = detail_layout(html, labels)
        pages[page] = html
