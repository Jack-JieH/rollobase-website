"""Shared multilingual navigation, guide integration and homepage generation."""
from html import escape
import json
from pathlib import Path
import re
from shutil import copyfile
from urllib.parse import urlsplit

from brand_layout import add_coater_credit
from label_selection import HOMES
from material_solution_pages import solution_path
from news_library import CATALOG, HEADERS, REQUEST, CODES, file_for, hub_path, alternatives, news_picker
from one_page_blocks import NEWS_CARDS, technology_card
from section_photos import COATER_PHOTO, FACTORY_PHOTO, ROLLS_PHOTO, photo_banner
from site_design import ANCHOR, plain

SOURCE = Path(__file__).parent
FAMILIES = {
    'paper-labels': ('thermal', 'coated', 'writing'),
    'film-labels': ('film', 'thermal-film'),
    'print-packaging': ('receipt', 'protected', 'glassine', 'cck'),
}
COMPANY = {
    'es-419': '/empresa', 'en': '/about', 'zh-Hant': '/about-zh', 'zh-Hans': '/about-zh-cn',
    'ru': '/about-ru', 'ja': '/about-ja', 'pt-PT': '/pt/empresa.htm',
    'ko': '/ko/about.htm', 'ur-PK': '/ur/about.htm', 'it': '/it/chi-siamo.htm', 'de': '/de/ueber-uns.htm',
}
LANDING = {lang: '/' if lang == 'es-419' else HOMES.get(lang, f'/{CODES[lang]}/index.htm') for lang in CATALOG}
TECHNICAL = {
    'es-419': '/productos', 'en': '/products', 'zh-Hant': '/products-zh', 'zh-Hans': '/guide-zh-cn',
    'ru': '/products-ru', 'ja': '/products-ja', 'pt-PT': '/pt/guia-tecnico-materiais.htm',
}
ADDITIONAL_TECH_LABELS = {
    'ko': '소재 기술', 'ur-PK': 'مواد کی تکنیکی معلومات', 'it': 'Tecnica dei materiali', 'de': 'Materialtechnik',
}
TEXT = {
    'zh-Hant': ('首頁','最新消息','熱門產品','上一張','下一張','暫停輪播','播放輪播'),
    'zh-Hans': ('首页','最新消息','热门产品','上一张','下一张','暂停轮播','播放轮播'),
    'es-419': ('Inicio','Últimas noticias','Productos destacados','Anterior','Siguiente','Pausar','Reproducir'),
    'en': ('Home','Latest news','Popular products','Previous slide','Next slide','Pause','Play'),
    'ru': ('Главная','Последние новости','Популярные товары','Назад','Далее','Пауза','Продолжить'),
    'ja': ('ホーム','新着情報','人気製品','前へ','次へ','一時停止','再生'),
    'pt-PT': ('Início','Últimas notícias','Produtos em destaque','Anterior','Seguinte','Pausar','Reproduzir'),
    'ko': ('홈','새 소식','인기 제품','이전','다음','일시 정지','재생'),
    'ur-PK': ('صفحہ اول','تازہ ترین خبریں','مقبول مصنوعات','پچھلی تصویر','اگلی تصویر','روکیں','چلائیں'),
    'it': ('Home','Ultime notizie','Prodotti in evidenza','Precedente','Successiva','Pausa','Riproduci'),
    'de': ('Startseite','Aktuelles','Beliebte Produkte','Vorheriges Bild','Nächstes Bild','Pause','Abspielen'),
}
NAV = re.compile(r'(<nav class="purchase-nav">|<nav>)(.*?)(</nav>)', re.S)
HEADER = re.compile(r'<header class="purchase-header\b[^"]*".*?</header>', re.S)
RELATED_GUIDES = re.compile(r'<div class="shared-tech"><h3>.*?</h3>(.*?)</div>', re.S)
MAIN = re.compile(r'<main\b.*?</main>', re.S)
NOTES = json.loads((SOURCE / 'section-banner-copy.json').read_text())


def link(path, label, current=False):
    selected = ' aria-current="page"' if current else ''
    return f'<a href="{path}"{selected}>{escape(label)}</a>'


def navigation(html, lang):
    labels = {href: plain(title) for href, title in ANCHOR.findall(NAV.search(html)[2])}
    return {
        LANDING[lang]: TEXT[lang][0],
        COMPANY[lang]: labels[COMPANY[lang] if lang in HOMES else '/about'].removesuffix(' (EN)'),
        **{path: labels[path] for path in (CATALOG[lang],solution_path(lang),hub_path(lang),REQUEST[lang])},
    }


def company_and_guide_links(html, lang, menu, t):
    home, company = LANDING[lang], COMPANY[lang]
    tech, hub = TECHNICAL.get(lang), hub_path(lang)
    guide = link(hub, menu[hub])
    sidebar = RELATED_GUIDES.search(html)
    related = [href for href, _ in ANCHOR.findall(sidebar[1])] if sidebar else []
    current = urlsplit(re.search(r'<link rel="canonical" href="([^"]+)"', html)[1]).path
    is_technical = current in [tech, *related]
    if is_technical or 'class="news-article' in html or current.startswith('/news'):
        current = hub
    elif 'class="site-main roll-detail"' in html:
        current = CATALOG[lang]
    elif current.startswith('/solutions/'):
        current = solution_path(lang)
    def nav_item(url, title):
        anchor = link(url, 'News' if url == hub else title, url == current)
        if url != CATALOG[lang]:
            return anchor
        sublinks = ''.join(link(url + '#' + key, t[key]) for key in FAMILIES)
        return (f'<div class="family-nav">{anchor}'
                f'<button type="button" aria-label="{escape(title)}" aria-expanded="false" hidden></button>'
                f'<div class="family-popup" hidden>{sublinks}</div></div>')
    links = ''.join(nav_item(url, title) for url, title in menu.items())

    def header(match):
        block = re.sub(r'<a\b(?=[^>]*class="brand")[^>]*>',
                       lambda m: re.sub(r'href="[^"]+"', f'href="{company}"', m[0]), match[0])
        return NAV.sub(lambda m: m[1] + links + ''.join(
            a[0] for a in ANCHOR.finditer(m[2]) if 'class="button purchase-quote"' in a[0]) + m[3], block)
    html = HEADER.sub(header, html, count=1)
    if sidebar:
        html = RELATED_GUIDES.sub(lambda m: f'<div class="shared-tech"><h3>{guide}</h3>{m[1]}</div>', html)
    if tech:
        html = re.sub(r'<footer>.*?</footer>', lambda m: ANCHOR.sub(
            lambda a: guide if a[1] == tech else a[0], m[0]), html, flags=re.S)
    if is_technical:
        html = re.sub(r'(<p class="crumb">.*?</a>)', lambda m: m[1] + ' / ' + guide, html, count=1)
    if current == hub and 'class="news-grid"' in html:
        html = html.replace('<div class="news-grid">','<div class="news-grid" id="technology">',1)
    if lang not in HOMES:
        html = re.sub(r'(<p class="crumb"><a href=")[^"]*"', rf'\g<1>{home}"', html)
    return html.replace('href="#one-request"',f'href="{REQUEST[lang]}?mode=sample"')


def add_one_page(dist):
    """Retain the build hook, but put technical content only in the guide library."""
    for asset in ('one-page.css','one-page.js'):
        copyfile(SOURCE / asset, dist / asset)
    for lang in CATALOG:
        path = file_for(dist, hub_path(lang))
        news = path.read_text()
        tech = file_for(dist,TECHNICAL[lang]).read_text() if lang in TECHNICAL else None
        solutions = file_for(dist,solution_path(lang)).read_text()
        guide = technology_card(tech, solutions, ADDITIONAL_TECH_LABELS.get(lang), TECHNICAL.get(lang))
        related = RELATED_GUIDES.search(news)
        if related:
            guide = guide.replace('</article>', f'<div class="guide-topics">{related[1]}</div></article>')
        grid = '<div class="news-grid">'
        if news.count(grid) != 1:
            raise ValueError(path)
        news = news.replace(grid, grid + guide, 1)
        path.write_text(add_coater_credit(news, NOTES[lang]['cropNote']))


def news_items(dist, lang):
    items = []
    for card in NEWS_CARDS.findall(file_for(dist, hub_path(lang)).read_text())[1:]:
        path, title = ANCHOR.search(card).groups()
        article = file_for(dist,path).read_text()
        date = re.search(r'<time datetime="(\d{4}-\d{2}-\d{2})',article)
        if not date or 'http-equiv="refresh"' in article:
            continue
        img = re.search(r'<img [^>]*src="([^"]+)"', card)[1]
        items.append((date[1], f'<a href="{path}"><img src="{img}" alt="" loading="lazy">'
                      f'<div><time datetime="{date[1]}">{date[1].replace("-",".")}</time><h3>{title}</h3></div></a>'))
    if len(items) < 3:
        raise ValueError((lang,'missing latest articles'))
    return ''.join(item for _,item in sorted(items,key=lambda row:row[0],reverse=True)[:3])


HIGHLIGHTS = json.loads((SOURCE / 'home-highlights.json').read_text(encoding='utf-8'))
ODM_CUSTOMERS = '200+'


def home_highlights(lang, spec_count):
    text = HIGHLIGHTS[lang]
    photos = (COATER_PHOTO[0], 'color-bottles.jpg', ROLLS_PHOTO[0])
    counts = (escape(text['years']), f'<bdi dir="ltr">{ODM_CUSTOMERS}</bdi>', spec_count)
    numbers = ''.join(
        f'<div><dt>{escape(label)}</dt><dd><span class="rb-hex">'
        f'<img loading="lazy" decoding="async" src="/photos/{photo}" alt=""></span>'
        f'<strong>{number}</strong></dd></div>'
        for label, photo, number in zip(text['stats'], photos, counts, strict=True)
    )
    urls = (COMPANY[lang], COMPANY[lang] + '#quality',
            CATALOG[lang] + '#product-finder', REQUEST[lang] + '?mode=sample')
    links = ''.join(
        f'<a href="{escape(url)}"><h3>{escape(title)} <span aria-hidden="true">→</span></h3>'
        f'<p>{escape(description)}</p></a>'
        for url, (title, description) in zip(urls, text['links'], strict=True)
    )
    return f'''<section class="rb-highlights" id="label-selection" aria-labelledby="rb-highlights-title">
<div class="wrap"><h2 id="rb-highlights-title">{escape(text['title'])}</h2>
<dl>{numbers}</dl></div>
<div class="rb-services"><div class="wrap">{links}</div></div>
</section>'''


def homepage(dist,lang,menu,t,headline,featured,spec_count):
    home, news, popular, prev, nxt, pause, play = TEXT[lang]
    company, catalog, hub = COMPANY[lang], CATALOG[lang], hub_path(lang)
    slides = ''
    for i,(photo,target,title,lead) in enumerate([
        (FACTORY_PHOTO,company,'RolloBase',HIGHLIGHTS[lang]['lead']),
        (ROLLS_PHOTO,catalog,headline,t['intro']),
        (COATER_PHOTO,hub,menu[hub],HEADERS[lang][1]),
    ]):
        name,w,h = photo
        priority = 'high' if i==0 else 'low'
        state = '' if i==0 else ' inert aria-hidden="true"'
        lead_html = escape(lead)
        actions = f'<a href="{target}">{escape(menu[target])} <span aria-hidden="true">→</span></a>'
        if not i:
            catalog_label = escape(menu[catalog])
            if lang == 'zh-Hant':
                title = headline
                catalog_label = '看產品目錄<span aria-hidden="true">→</span>'
            actions = f'<div class="rb-actions"><a href="{catalog}">{catalog_label}</a>{actions}</div>'
        slides += f'''<div class="rb-slide"{state}><img src="/photos/{name}" width="{w}" height="{h}" alt="" fetchpriority="{priority}">
<div class="wrap"><h{1 if not i else 2}>{escape(title)}</h{1 if not i else 2}><p>{lead_html}</p>
{actions}</div></div>'''
    def shelf(title,path,body,kind):
        return f'''<section class="wrap rb-shelf"><div class="rb-heading"><h2>{title}</h2>
<a href="{path}">{escape(menu[path])} <span aria-hidden="true">→</span></a></div>
<div class="rb-{kind}">{body}</div></section>'''
    return f'''<main class="rb-home">
<section class="rb-show" aria-label="RolloBase">{slides}
<div class="wrap rb-controls" hidden><button type="button" aria-label="{prev}">←</button>
<span dir="ltr">01 / 03</span><button type="button" aria-label="{nxt}">→</button>
<button type="button" aria-label="{pause}" data-play="{play}" data-pause="{pause}">Ⅱ</button></div></section>
{shelf(popular,catalog,featured,'products')}
{home_highlights(lang, spec_count)}
{shelf(news, hub, news_items(dist,lang),'news')}</main>'''


def build_landings(dist,origin,paths,copy,metadata,photo,overview,groups):
    spec_count = sum(len(group) for group in groups.values())
    menus = {}
    stylesheet = '<link rel="stylesheet" href="/one-page.css?v=profile1">'
    headlines = json.loads((SOURCE / 'label-selection-copy.json').read_text())
    for lang, route in CATALOG.items():
        t = copy[lang]
        profile = HIGHLIGHTS[lang]
        story_title = profile.get('story_title', profile['title'])
        story = f'<section class="company-story"><h2>{escape(story_title)}</h2>' + ''.join(
            f'<p{attr}>{escape(paragraph)}</p>'
            for attr, paragraph in zip(('', '', ' id="quality"', ''), profile['story'], strict=True)
        ) + '</section>'
        template = file_for(dist,route).read_text()
        menus[lang] = menu = navigation(template,lang)
        headline = headlines['es' if lang=='es-419' else lang]['headline']
        featured = ''.join(
            f'<a href="{paths[g][lang]}"><img loading="lazy" src="{photo(g)}" alt="">'
            f'<h3>{t[g]} <span aria-hidden="true">↗</span></h3><p>{overview(g)}</p></a>'
            for g in ('thermal','coated','film','glassine'))
        def make(html,urls,main,title,image):
            html = MAIN.sub(lambda _:main,html,count=1)
            html = re.sub(r'<link rel="alternate"[^>]*>|<p class="wrap rolls-photo-credit">.*?</p>', '',html,flags=re.S)
            html = re.sub(r'<script [^>]*src="/(?:product-finder|label-selection|buyer)\.js[^"]*"></script>', '', html)
            html = news_picker(html, urls, lang)
            html = html.replace('</head>', alternatives(urls,origin) + stylesheet + '</head>')
            description = profile['story'][0] if urls == COMPANY else profile['lead']
            return metadata(html,title+' | RolloBase',description,origin+urls[lang],origin+'/photos/'+image)
        if lang not in HOMES:
            banner = photo_banner('company',f'<h1>{menu[COMPANY[lang]]}</h1>',FACTORY_PHOTO)
            main = f'''<main class="rb-home">{banner}<section class="wrap rb-shelf">{story}
<div class="rb-heading"><h2>{TEXT[lang][2]}</h2>{link(route,menu[route])}</div>
<div class="rb-products">{featured}</div></section></main>'''
            file_for(dist,COMPANY[lang]).write_text(make(template,COMPANY,main,menu[COMPANY[lang]],FACTORY_PHOTO[0]))
        else:
            about = file_for(dist,COMPANY[lang])
            markup = re.sub(r'<link rel="alternate"[^>]*>', '',about.read_text())
            # Company pages keep featured materials and the contact block in the main column.
            markup = re.sub(r'<aside class="sidebar">.*?</aside>', '', markup, count=1, flags=re.S)
            markup = markup.replace('class="wrap layout unified-layout"', 'class="wrap company-profile"', 1)
            markup = re.sub(r'<section class="company-story">.*?</section>', lambda _: story, markup, count=1, flags=re.S)
            markup = re.sub(r'</h1><p>.*?</p>', '</h1>', markup, count=1, flags=re.S)
            title = re.search(r'<h1>(.*?)</h1>', markup)[1]
            markup = metadata(markup, title+' | RolloBase', profile['story'][0],
                              origin+COMPANY[lang], origin+'/photos/'+FACTORY_PHOTO[0])
            about.write_text(news_picker(markup,COMPANY,lang).replace('</head>',alternatives(COMPANY,origin) + stylesheet + '</head>'))
        home = file_for(dist,HOMES.get(lang,LANDING[lang]))
        entry = home.read_text() if lang in HOMES else template
        main = homepage(dist,lang,menu,t,headline,featured,spec_count)
        html = make(entry, LANDING, main, headline, FACTORY_PHOTO[0])
        # The template already links to the localized image licenses.
        home.write_text(html)
    return menus
