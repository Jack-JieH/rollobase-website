"""Render homepage summaries from the current localized website content."""

from html import escape
import re
from urllib.parse import urlsplit


LANG = re.compile(r'<html\b[^>]*\blang="([^"]+)"')
CANONICAL = re.compile(r'<link rel="canonical" href="([^"]+)">')
ABOUT = re.compile(
    r'<section class="brand-banner brand-banner--company brand-banner--section"[^>]*>.*?'
    r'<h1>(.*?)</h1>(<p\b[^>]*>.*?</p>).*?(<figure\b.*?</figure>)',
    re.S,
)
FEATURED = re.compile(r'<section class="home-materials company-featured"[^>]*>.*?</section>', re.S)
SOLUTION_LEAD = re.compile(
    r'<div class="material-solutions-panel"><h1>(.*?)</h1>(<p\b[^>]*>.*?</p>)',
    re.S,
)
SOLUTION_CARDS = re.compile(
    r'<div class="application-scenarios application-scenarios--materials">(.*?)</div>',
    re.S,
)
TECH_LEAD = re.compile(
    r'<section class="brand-banner brand-banner--technical brand-banner--section"[^>]*>.*?'
    r'<h1>(.*?)</h1>(<p\b[^>]*>.*?</p>).*?(<figure\b.*?</figure>)',
    re.S,
)
TECH_LAYERS = re.compile(r'<section id="layers"><h2>.*?</h2><div class="grid">(.*?)</div></section>', re.S)
NEWS_CARDS = re.compile(r'<article class="news-card">.*?</article>', re.S)
NEWS_LEAD = re.compile(r'(<p class="news-lead">.*?</p>)', re.S)

MORE = {
    'es-419': ('Conoce RolloBase', 'Ver todas las soluciones', 'Consultar la guía técnica', 'Todas las noticias y guías'),
    'en': ('About RolloBase', 'View all solutions', 'Read the technical guide', 'All news and guides'),
    'zh-Hant': ('認識 RolloBase', '查看完整解決方案', '閱讀材料技術指南', '查看所有新聞與指南'),
    'zh-Hans': ('了解 RolloBase', '查看完整解决方案', '阅读材料技术指南', '查看所有新闻与指南'),
    'ru': ('О компании RolloBase', 'Все решения', 'Открыть техническое руководство', 'Все новости и руководства'),
    'ja': ('RolloBaseについて', 'ソリューション一覧', '技術ガイドを読む', 'ニュース・ガイド一覧'),
    'pt-PT': ('Conheça a RolloBase', 'Ver todas as soluções', 'Consultar o guia técnico', 'Todas as notícias e guias'),
    'ko': ('RolloBase 소개', '전체 솔루션 보기', '기술 가이드 보기', '모든 뉴스와 가이드 보기'),
    'ur-PK': ('رولوبیس کا تعارف', 'تمام حل دیکھیں', 'تکنیکی رہنما پڑھیں', 'تمام خبریں اور رہنما دیکھیں'),
    'it': ('Scopri RolloBase', 'Tutte le soluzioni', 'Consulta la guida tecnica', 'Tutte le notizie e le guide'),
    'de': ('Über RolloBase', 'Alle Lösungen anzeigen', 'Technischen Leitfaden lesen', 'Alle Nachrichten und Leitfäden'),
}

# These editions have localized product, solution, and sample pages but no separate
# company or technical landing page.
LOCAL_SUMMARIES = {
    'ko': (
        'RolloBase는 라벨 인쇄 및 가공 업체에 점착 라벨 원단을 공급합니다. 종이·필름 점보롤과 이형지를 제공하며, 실제 인쇄 방식과 부착 환경에 맞춰 샘플을 검토할 수 있습니다.',
        '점착 라벨 원단은 인쇄할 표면재, 부착을 위한 점착제, 점착층을 보호하는 이형재로 구성됩니다. 실제 포장과 장비에서 인쇄, 다이커팅, 부착 성능을 함께 확인하세요.',
        '라벨 원단을 코팅하는 롤투롤 설비 도해',
    ),
    'ur-PK': (
        'RolloBase لیبل پرنٹنگ اور کنورٹنگ اداروں کو خود چپکنے والے لیبل کا خام مال فراہم کرتا ہے۔ کاغذ اور فلم کے جمبو رول اور ریلیز لائنر دستیاب ہیں۔ نمونوں کو پرنٹنگ کے طریقے اور استعمال کی اصل صورتحال کے مطابق جانچیں۔',
        'خود چپکنے والے لیبل میں پرنٹنگ کے لیے سطحی مواد، دباؤ سے چپکنے والی تہہ اور اس تہہ کو محفوظ رکھنے والا ریلیز لائنر شامل ہوتے ہیں۔ پرنٹنگ، ڈائی کٹنگ اور چپکنے کی کارکردگی اصل پیکجنگ اور مشین پر جانچیں۔',
        'رول سے رول تک کوٹنگ کے نظام کی وضاحتی تصویر',
    ),
    'it': (
        'RolloBase fornisce materiali autoadesivi agli stampatori e ai trasformatori di etichette. La gamma comprende bobine madri di carta e film e supporti siliconati. I campioni consentono di verificare la stampa e l’adesione nelle condizioni di utilizzo previste.',
        'Il materiale per etichette autoadesive comprende un frontale stampabile, un adesivo sensibile alla pressione e un supporto protettivo. Verifica stampa, fustellatura e adesione con l’imballaggio e le attrezzature effettivamente utilizzati.',
        'Schema di una macchina spalmatrice da bobina a bobina',
    ),
    'de': (
        'RolloBase beliefert Etikettendruckereien und Verarbeitungsbetriebe mit selbstklebenden Etikettenmaterialien. Das Sortiment umfasst Papier- und Folienjumborollen sowie Trennmaterialien. Muster helfen, Druck und Haftung unter den vorgesehenen Einsatzbedingungen zu prüfen.',
        'Selbstklebendes Etikettenmaterial besteht aus bedruckbarem Obermaterial, Haftklebstoff und Trennmaterial. Prüfen Sie Druck, Stanzen und Haftung mit der tatsächlich eingesetzten Verpackung und Anlage.',
        'Schema einer Rolle-zu-Rolle-Beschichtungsanlage',
    ),
}


def action(href, label):
    return (
        f'<a class="one-page-more" href="{escape(href, quote=True)}">'
        f'{escape(label)} <span aria-hidden="true">↗</span></a>'
    )


def fragment(anchor, body):
    return (
        f'<section id="{anchor}" class="one-page-panel one-page-{anchor}" aria-labelledby="{anchor}-title">'
        f'<div class="wrap">{body}</div></section>'
    )


def title(anchor, label):
    return f'<h2 id="{anchor}-title">{label}</h2>'


def subsection_cards(markup):
    return re.sub(r'(<\/?h)2(?=[> ])', r'\g<1>3', markup)


def company_section(catalog_html, about_html_or_none, label, factory_alt, factory_caption):
    lang = LANG.search(catalog_html)[1]
    if about_html_or_none:
        heading, lead, photo = ABOUT.search(about_html_or_none).groups()
        about_url = urlsplit(CANONICAL.search(about_html_or_none)[1]).path
        featured_match = FEATURED.search(about_html_or_none)
        featured = subsection_cards(featured_match[0]) if featured_match else ''
        more = action(about_url, MORE[lang][0])
    else:
        heading = escape(label)
        lead = f'<p>{escape(LOCAL_SUMMARIES[lang][0])}</p>'
        photo = (
            '<figure class="section-intro-media section-intro-media--factory">'
            '<img src="/photos/factory-entrance.webp" width="1200" height="800" '
            f'alt="{escape(factory_alt, quote=True)}" loading="lazy" decoding="async">'
            f'<figcaption>{escape(factory_caption)}</figcaption></figure>'
        )
        featured = more = ''
    photo = photo.replace('decoding="async"', 'loading="lazy" decoding="async"') if about_html_or_none else photo
    return fragment(
        'company',
        '<div class="one-page-company-grid">'
        f'<div>{title("company", heading)}{lead}{more}</div>{photo}</div>{featured}',
    )


def solutions_section(solution_html, label, solution_href):
    lang = LANG.search(solution_html)[1]
    heading, lead = SOLUTION_LEAD.search(solution_html).groups()
    cards = subsection_cards(SOLUTION_CARDS.search(solution_html)[1])
    cards = cards.replace('decoding="async"', 'loading="lazy" decoding="async"')
    return fragment(
        'solutions', f'{title("solutions", heading or escape(label))}{lead}'
        f'<div class="one-page-card-grid">{cards}</div>{action(solution_href, MORE[lang][1])}',
    )


def technology_section(technical_html_or_none, solution_html, tech_label, tech_href_or_none):
    lang = LANG.search(solution_html)[1]
    if technical_html_or_none:
        heading, lead, photo = TECH_LEAD.search(technical_html_or_none).groups()
        photo = photo.replace('decoding="async"', 'loading="lazy" decoding="async"')
        layers_match = TECH_LAYERS.search(technical_html_or_none)
        layers = f'<div class="one-page-card-grid one-page-technical-layers">{layers_match[1]}</div>' if layers_match else ''
        more = action(tech_href_or_none, MORE[lang][2])
    else:
        heading = escape(tech_label)
        lead = f'<p>{escape(LOCAL_SUMMARIES[lang][1])}</p>'
        alt = escape(LOCAL_SUMMARIES[lang][2], quote=True)
        photo = (
            '<figure class="section-intro-watermark">'
            '<img src="/photos/roll-to-roll-coater-watermark.webp" width="1200" height="472" '
            f'alt="{alt}" loading="lazy" decoding="async"></figure>'
        )
        layers = ''
        target = tech_href_or_none or re.search(r'href="([^"]+/pressure-sensitive-labelstock\.htm)"', solution_html)[1]
        more = action(target, MORE[lang][2])
    return fragment(
        'technology', '<div class="one-page-technology-grid">'
        f'<div>{title("technology", heading)}{lead}{more}</div>{photo}</div>{layers}',
    )


def news_section(news_html, label, hub_href):
    lang = LANG.search(news_html)[1]
    cards = NEWS_CARDS.findall(news_html)[:3]
    if len(cards) != 3:
        raise ValueError(f'{hub_href}: expected three news cards for the home page')
    lead = NEWS_LEAD.search(news_html)
    return fragment(
        'news', f'{title("news", escape(label))}{lead[1] if lead else ""}'
        f'<div class="one-page-card-grid one-page-news-cards">{subsection_cards("".join(cards))}</div>'
        f'{action(hub_href, MORE[lang][3])}',
    )
