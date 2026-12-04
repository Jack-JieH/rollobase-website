"""Place full-bleed banners above the shared catalogue layout."""
import re
from pathlib import Path

from site_design import apply_site_design


STYLESHEET = '<link rel="stylesheet" href="/brand-layout.css?v=20261204-review">'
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


def apply_brand_layout(dist):
    source = Path(__file__).parent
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
        page.write_text(html, encoding='utf-8')
