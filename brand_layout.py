"""Place full-bleed banners above the shared catalogue layout."""
import json
import re
from html import escape
from pathlib import Path


STYLESHEET = '<link rel="stylesheet" href="/brand-layout.css?v=20261130-2">'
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
PHOTO_CREDIT_LABELS = {
    'en': ('Illustrative photo of coloured paper rolls', 'Cropped and resized'),
    'es-419': ('Imagen ilustrativa de bobinas de papel de color', 'Recortada y redimensionada'),
    'ja': ('色紙ロールの参考写真', 'トリミング・サイズ変更'),
    'pt-PT': ('Imagem ilustrativa de bobinas de papel de cor', 'Recortada e redimensionada'),
    'ru': ('Иллюстрация: рулоны цветной бумаги', 'Кадрирование и изменение размера'),
    'zh-Hans': ('彩色纸卷示意图', '已裁切和缩放'),
    'zh-Hant': ('彩色紙卷示意圖', '經裁切與縮放'),
}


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


def add_home_photo_credit(html, photo):
    language = re.search(r'<html\b[^>]*\blang="([^"]+)"', html)[1]
    description, changes = PHOTO_CREDIT_LABELS.get(language, PHOTO_CREDIT_LABELS['en'])
    source, author, license_url, license_name = (
        escape(photo[key], quote=True) for key in ('source', 'author', 'license_url', 'license')
    )
    credit = (
        f'<small class="wrap banner-photo-credit">{description} · '
        f'<a href="{source}">{author}</a> · '
        f'<a href="{license_url}">{license_name}</a> · {changes}</small>'
    )
    return html.replace('</footer>', credit + '</footer>', 1)


def apply_brand_layout(dist):
    asset = Path(__file__).with_name('brand-layout.css')
    (dist / asset.name).write_bytes(asset.read_bytes())
    photographs = json.loads(asset.with_name('photo-credits.json').read_text(encoding='utf-8'))
    home_photo = next(photo for photo in photographs if photo['file'] == 'hero-rolls.webp')
    for page in sorted(dist.rglob('*.htm')):
        html = page.read_text(encoding='utf-8')
        html = SHELL.sub(arrange_shell, html, count=1)
        if '<section class="brand-banner brand-banner--home">' in html:
            html = add_home_photo_credit(html, home_photo)
        html = mark_current_page(html).replace('</head>', STYLESHEET + '</head>', 1)
        page.write_text(html, encoding='utf-8')
