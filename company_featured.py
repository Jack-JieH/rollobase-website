"""Place featured catalog materials after each company profile."""

from html import escape
import re

from news_library import CATALOG, file_for
from site_design import LANG, product_data


FEATURED = ('thermal', 'coated', 'bopp')
HEADINGS = {
    'es-419': 'Materiales destacados',
    'en': 'Featured materials',
    'zh-Hant': '熱門材料',
    'zh-Hans': '热门材料',
    'ru': 'Популярные материалы',
    'ja': '人気のラベル材料',
    'pt-PT': 'Materiais em destaque',
}
STORY = re.compile(r'<section class="company-story">.*?</section>', re.S)


def add_company_featured(dist):
    for page in dist.rglob('*.htm'):
        html = page.read_text(encoding='utf-8')
        if 'brand-banner--company brand-banner--section' not in html:
            continue
        lang = LANG.search(html)[1]
        catalog = file_for(dist, CATALOG[lang]).read_text(encoding='utf-8')
        materials = product_data(catalog)
        cards = []
        for material in FEATURED:
            title, link, photo, _, _ = materials[material]
            if not photo:
                raise ValueError(f'Missing photo for featured {material}: {page}')
            href = escape(link.split('?', 1)[0], quote=True)
            cards.append(
                f'<a class="home-material-card" href="{href}">{photo}'
                f'<div><h3>{title}</h3><span aria-hidden="true">→</span></div></a>'
            )
        featured = (
            '<section class="home-materials company-featured" id="featured-materials" '
            'aria-labelledby="featured-materials-title">'
            f'<h2 id="featured-materials-title">{escape(HEADINGS[lang])}</h2>'
            f'<div>{"".join(cards)}</div></section>'
        )
        html, count = STORY.subn(lambda story: story[0] + featured, html, count=1)
        if count != 1:
            raise ValueError(f'Company story missing: {page}')
        page.write_text(html, encoding='utf-8')
