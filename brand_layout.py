"""Place full-bleed banners above the shared catalogue layout."""
from html import escape
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

from site_design import apply_site_design


STYLESHEET = '<link rel="stylesheet" href="/brand-layout.css?v=20261210-photo-headers">'
SHELL = re.compile(
    r'</header>(?P<breadcrumb>\s*(?:<div class="wrap breadcrumb">.*?</div>\s*)?)'
    r'(?P<layout><div class="wrap layout(?: unified-layout)?">\s*<aside\b.*?</aside>\s*)'
    r'(?P<main><main\b[^>]*>)(?P<body>.*?)</main>\s*</div>',
    re.S,
)
LEAD = r'(<h1>.*?</h1>\s*<p\b[^>]*>.*?</p>)'
HOME = re.compile(r'\s*<section class="hero"><div class="hero-copy">(.*?)</div>\s*<figure\b.*?</section>', re.S)
CATALOG = re.compile(r'(\s*<section class="intro">)(.*?)' + LEAD + r'(.*?)</section>', re.S)
NEWS = re.compile(r'\s*' + LEAD + r'(?=\s*<div class="news-grid">)', re.S)
COMPANY = re.compile(r'\s*<section class="company-story" id="company">' + LEAD, re.S)
CANONICAL = re.compile(r'<link rel="canonical" href="https?://[^/]+([^"]+)">')
HEADER_NAV = re.compile(r'(<div class="nav-band"><nav class="wrap">)(.*?)(</nav>)', re.S)
PAGE_LANG = re.compile(r'<html\b[^>]*\blang="([^"]+)"')
TECHNICAL_PAGES = {
    '/productos', '/products', '/products-zh', '/guide-zh-cn', '/products-ru', '/products-ja',
    '/pt/guia-tecnico-materiais.htm',
}
ROLLS_PHOTO = ('catalog-jumbo-rolls.webp', 1920, 640)
FACTORY_PHOTO = ('factory-entrance.webp', 1200, 800)
COATER_PHOTO = ('roll-to-roll-coater-photo.webp', 794, 348)
SECTION_BACKDROPS = {'catalog': ROLLS_PHOTO, 'company': FACTORY_PHOTO, 'technical': COATER_PHOTO}
SECTION_PHOTOS = {
    'applications': ('rigid', 'appsAlt'),
    'request': ('parcel', 'samplesAlt'),
    'news': ('news-barcode', 'newsAlt'),
}
SECTION_BANNER = re.compile(
    r'<section class="brand-banner brand-banner--(?P<kind>company|catalog|news)"(?P<attrs>[^>]*)>'
    r'<div class="brand-banner-content wrap">(?P<content>.*?)</div></section>',
    re.S,
)
APPLICATIONS = re.compile(
    r'(<section class="home-applications" id="select-by-use">)<div class="wrap">(<h2>.*?</h2>)', re.S
)
def banner(kind, content, anchor=''):
    return (
        f'<section class="brand-banner brand-banner--{kind}"{anchor}>'
        f'<div class="brand-banner-content wrap">{content}</div></section>'
    )


def arrange_shell(match):
    body = match['body']
    if home := HOME.match(body):
        feature = banner('home', home[1])
        body = body[home.end():]
    elif catalog := CATALOG.match(body):
        feature = banner('catalog', catalog[2] + catalog[3])
        intro = catalog[1] + catalog[4] + '</section>' if catalog[4].strip() else ''
        body = intro + body[catalog.end():]
    elif news := NEWS.match(body):
        feature = banner('news', news[1])
        body = body[news.end():]
    elif company := COMPANY.match(body):
        feature = banner('company', company[1], ' id="company"')
        body = '<section class="company-story">' + body[company.end():]
    else:
        return match[0]

    content = match['main'].replace('<main', '<div', 1)
    return (
        '</header><main class="brand-page">' + feature + match['breadcrumb']
        + match['layout'] + content + body + '</div></div></main>'
    )


def mark_current_page(html):
    canonical = CANONICAL.search(html)[1]

    def mark_navigation(match):
        current = re.compile(r'(<a\b[^>]*\bhref="' + re.escape(canonical) + r'")(?=[^>]*>)')
        return match[1] + current.sub(r'\1 aria-current="page"', match[2], count=1) + match[3]

    return HEADER_NAV.sub(mark_navigation, html, count=1)


def banner_intro(content, photo=None, *, lazy=False):
    media = ''
    if photo:
        file, width, height = photo
        loading = ' loading="lazy"' if lazy else ''
        media = (
            '<figure class="section-banner-backdrop">'
            f'<img src="/photos/{file}" width="{width}" height="{height}" alt=""{loading} decoding="async">'
            '</figure>'
        )
    return (
        '<div class="section-intro wrap">'
        f'<div class="section-intro-copy">{content}</div>{media}</div>'
    )


def add_coater_credit(html, crop_note):
    credit = (
        '<p class="wrap coater-photo-credit">'
        '<a href="https://arxiv.org/abs/2305.09000v1">Wagner et al. (2023), Fig. S2(c)</a>'
        ' · <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>'
        f' · {escape(crop_note)}</p>'
    )
    return html.replace('</footer>', credit + '</footer>', 1)


def section_intro(kind, content, copy, photos):
    if kind in SECTION_BACKDROPS:
        return banner_intro(content, SECTION_BACKDROPS[kind])
    key, alt = SECTION_PHOTOS[kind]
    photo = photos[key]
    width, height = photo['size']
    media_class = 'section-intro-media'
    if key == 'news-barcode':
        media_class += ' section-intro-media--contain'
    credit = ''
    if key == 'parcel':
        credit = (
            f'<figcaption><a href="{escape(photo["page"], quote=True)}">{escape(photo["author"])}</a>'
            f' · <a href="{escape(photo["license_url"], quote=True)}">{escape(photo["license"])}</a>'
            f'{(" · " + escape(copy["cropNote"])) if photo.get("cropped") else ""}</figcaption>'
        )
    alternative = escape(copy[alt], quote=True)
    return (
        '<div class="section-intro wrap">'
        f'<div class="section-intro-copy">{content}</div><figure class="{media_class}">'
        f'<img src="/photos/{escape(photo["file"], quote=True)}" width="{width}" height="{height}" '
        f'alt="{alternative}" decoding="async">{credit}</figure></div>'
    )


def add_section_banners(html, copy, photos):
    def full_banner(kind, content, attrs=''):
        intro = section_intro(kind, content, copy, photos)
        return f'<section class="brand-banner brand-banner--{kind} brand-banner--section"{attrs}>{intro}</section>'

    html = SECTION_BANNER.sub(
        lambda found: full_banner(
            found['kind'],
            re.sub(r'<p\b[^>]*>.*?</p>', lambda _: f'<p>{escape(copy["catalog"])}</p>', found['content'], count=1, flags=re.S)
            if found['kind'] == 'catalog' else found['content'],
            found['attrs'],
        ),
        html,
        count=1,
    )
    html = APPLICATIONS.sub(
        lambda found: found[1] + section_intro(
            'applications', found[2] + f'<p>{escape(copy["applications"])}</p>', copy, photos
        ) + '<div class="wrap">', html, count=1,
    )

    canonical = urlsplit(CANONICAL.search(html)[1]).path
    kind = 'technical' if canonical in TECHNICAL_PAGES else 'request' if '<form id="inquiry"' in html else ''
    if not kind:
        return html

    def move_lead(match):
        body = match['body']
        lead = re.search(LEAD, body, re.S)
        if not lead:
            raise ValueError(f'Missing section introduction: {canonical}')
        remaining = body[:lead.start()] + body[lead.end():]
        if kind == 'technical':
            remaining = remaining.replace('<section class="lead"><div></div>',
                                          '<section class="lead section-technical-detail">', 1)
        content = match['main'].replace('<main', '<div', 1)
        return (
            '</header><main class="brand-page">' + full_banner(kind, lead[1]) + match['breadcrumb']
            + match['layout'] + content + remaining + '</div></div></main>'
        )

    published, replacements = SHELL.subn(move_lead, html, count=1)
    if replacements != 1:
        raise ValueError(f'Missing section layout: {canonical}')
    return add_coater_credit(published, copy["cropNote"]) if kind == "technical" else published


def apply_brand_layout(dist):
    source = Path(__file__).parent
    section_copy = json.loads((source / 'section-banner-copy.json').read_text(encoding='utf-8'))
    section_photos = json.loads((source / 'site-photos.json').read_text(encoding='utf-8'))['photos']
    section_photos['news-barcode'] = {'file': 'news-barcode-quiet-zone.webp', 'size': (1000, 560)}
    for file, _, _ in SECTION_BACKDROPS.values():
        (dist / 'photos' / file).write_bytes((source / file).read_bytes())
    for asset in ('brand-layout.css', 'purchase-layout.js'):
        (dist / asset).write_bytes((source / asset).read_bytes())
    pages = {}
    for page in sorted(dist.rglob('*.htm')):
        html = page.read_text(encoding='utf-8')
        html = SHELL.sub(arrange_shell, html, count=1)
        html = mark_current_page(html)
        html = re.sub(r'src="/buyer\.js(?:\?[^"]*)?"', 'src="/buyer.js?v=20261204-review"', html)
        pages[page] = html.replace(
            '</head>', STYLESHEET + '<script defer src="/purchase-layout.js?v=20261201"></script></head>', 1
        )
    apply_site_design(pages)
    for page, html in pages.items():
        page.write_text(add_section_banners(html, section_copy[PAGE_LANG.search(html)[1]], section_photos), encoding='utf-8')
