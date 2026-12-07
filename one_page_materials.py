"""Reuse the published product finder and A–D comparison on the landing page."""
import re


PRODUCTS = re.compile(r'<section\b[^>]*\bid="product-finder"[^>]*>.*?</section>', re.S)
COMPARISON = re.compile(r'<section\b[^>]*\bid="compare"[^>]*>.*?</section>', re.S)
CARD = re.compile(r'(<article class="finder-card[^"\n]*"[^>]*>)(.*?</article>)', re.S)
PE_SCENARIO = re.compile(r'<figure><img src="/photos/squeezable-bottles\.jpg"[^>]*><figcaption>[^<]+</figcaption></figure>')


def materials_section(catalog_html):
    found = PRODUCTS.search(catalog_html)
    if not found:
        raise ValueError('The catalog has no product finder section.')
    section = found[0]
    scenario = PE_SCENARIO.search(catalog_html)
    if not scenario:
        return section

    def show_pe_application(card):
        opening, content = card.groups()
        if 'data-product="pe"' in opening and '<img ' not in content:
            return opening + scenario[0] + content
        if 'src="/photos/squeezable-bottles.jpg"' in content and '<figcaption>' not in content:
            return opening + re.sub(r'<img\b[^>]*>', lambda _: scenario[0], content, count=1)
        return card[0]

    return CARD.sub(show_pe_application, section)


def comparison_section(woodfree_html):
    found = COMPARISON.search(woodfree_html)
    if not found:
        raise ValueError('The uncoated paper page has no A–D comparison section.')
    return found[0]
