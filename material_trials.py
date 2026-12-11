"""Publish localized buyer questions and sample-selection guidance."""
from html import escape
import json
from pathlib import Path
import re

from japanese import SCHEMA
from label_selection import WOODFREE
from news_library import file_for
from priority_locales import ROUTES, schema_text
from site_design import plain, product_data


GUIDANCE = json.loads(Path(__file__).with_name('material-trial-copy.json').read_text(encoding='utf-8'))
STYLES = '<link rel="stylesheet" href="/material-trials.css">'
COMPARISON = re.compile(r'<section id="compare">.*?</section>', re.S)
TRIAL_TABLE = re.compile(r'<table class="trial-comparison">.*?</table>', re.S)
PRODUCT_INTRO = re.compile(r'<section class="(?:buy-head product-lead[^"]*|expanded-product)">.*?</section>', re.S)


def landing_faq(html, lang):
    """Use the landing page's FAQ graph as the source for its readable answers."""
    for script in SCHEMA.finditer(html):
        data = json.loads(script[2])
        graph = data.get('@graph', [])
        page = next((item for item in graph if item.get('@type') == 'WebPage'), None)
        if page is None:
            continue
        faq = next((item for item in graph if item.get('@type') == 'FAQPage'), None)
        if faq is None:
            question, answer = GUIDANCE[lang]['faq']
            faq = {
                '@type': 'FAQPage', '@id': page['url'] + '#questions', 'inLanguage': lang,
                'mainEntity': [{'@type': 'Question', 'name': question,
                                'acceptedAnswer': {'@type': 'Answer', 'text': answer}}],
            }
            graph.append(faq)
            page['hasPart'] = {'@id': faq['@id']}
            html = html[:script.start(2)] + schema_text(data) + html[script.end(2):]
        answers = ''.join(
            f'<h3>{escape(item["name"])}</h3><p>{escape(item["acceptedAnswer"]["text"])}</p>'
            for item in faq['mainEntity']
        )
        title = escape(GUIDANCE[lang]['faqTitle'])
        return html, (
            f'<section class="wrap one-page-panel landing-questions" id="questions">'
            f'<h2>{title}</h2>{answers}</section>'
        )
    raise ValueError(f'Missing WebPage graph for {lang} landing page')


def wrap_comparison(match, lang):
    section = match[0]
    table = TRIAL_TABLE.search(section)
    if not table:
        raise ValueError(f'Missing A–D table for {lang}')
    lead = '<p class="trial-lead">' + escape(GUIDANCE[lang]['compare']) + '</p>'
    scroll = (
        f'<div class="trial-table-scroll" role="region" aria-labelledby="trial-caption" tabindex="0">'
        + table[0].replace('<caption>', '<caption id="trial-caption">', 1) + '</div>'
    )
    # Keep the availability note and any existing worked example with the table.
    return section[:table.start()].replace('</h2>', '</h2>' + lead, 1) + scroll + section[table.end():]


def compact_thermal_page(html, copy):
    if 'trialRecord' not in copy:
        # Short product pages already describe the ribbonless process in the steps.
        return re.sub(r'<section><h2>[^<]*</h2><p>[^<]*</p></section>', '', html, count=1)

    def section(opening):
        return re.search(re.escape(opening) + r'.*?</section>', html, re.S)[0]

    trial = section('<section class="questions">')
    order = section('<section class="record-callout">')
    specs = section('<section class="product-specs">')
    buyer = section('<section id="buyer-answers" class="buyer-answers">')
    procurement = section('<section class="questions procurement-questions" id="procurement">')
    bpa = section('<section class="record-callout" id="thermal-bpa">')

    # Move the trial record and reference links into the existing technical sheet.
    links = ''.join(re.findall(r'<a\b[^>]*>.*?</a>', trial + order, re.S))
    compact_specs = re.sub(r'<dd>[^<]*</dd></dl>', lambda _: f'<dd>{escape(copy["trialRecord"])}</dd></dl>', specs)
    compact_specs = compact_specs.replace('<button class="print-sheet"', links + '<button class="print-sheet"', 1)

    pairs = re.findall(r'<article><h3>(.*?)</h3><p>(.*?)</p></article>', buyer, re.S)
    pairs.extend(re.findall(r'<details><summary>(.*?)</summary><p>(.*?)</p></details>', procurement, re.S))
    bpa_pair = re.search(r'<h2>(.*?)</h2><p>(.*?)</p>', bpa, re.S).groups()
    pairs.append(bpa_pair)
    if len(pairs) < 3:
        raise ValueError('Missing product questions on thermal material page')
    details = []
    for pair in pairs:
        question, answer = pair
        anchor = ' id="thermal-bpa"' if pair == bpa_pair else ''
        details.append(f'<details{anchor}><summary>{question}</summary><p>{answer}</p></details>')
    heading = re.search(r'<h2>(.*?)</h2>', buyer, re.S)[1]
    faq = (
        '<section id="buyer-answers" class="questions procurement-questions">'
        f'<h2 id="questions">{heading}</h2><div id="procurement">{"".join(details)}</div></section>'
    )
    html = html.replace(specs, compact_specs, 1).replace(buyer, faq, 1)
    for old in (trial, order, procurement, bpa):
        html = html.replace(old, '', 1)

    def sync_schema(script):
        data = json.loads(script[2])
        for node in data.get('@graph', []):
            if node.get('@type') == 'FAQPage':
                node['mainEntity'] = [
                    {'@type': 'Question', 'name': plain(question),
                     'acceptedAnswer': {'@type': 'Answer', 'text': plain(answer)}}
                    for question, answer in pairs
                ]
                return script[1] + schema_text(data) + script[3]
        return script[0]

    return SCHEMA.sub(sync_schema, html)


def add_trial_guidance(dist, lang, catalog):
    woodfree = file_for(dist, WOODFREE[lang])
    html = woodfree.read_text(encoding='utf-8')
    html, count = COMPARISON.subn(lambda match: wrap_comparison(match, lang), html, count=1)
    if count != 1:
        raise ValueError(f'Missing comparison on {woodfree}')
    woodfree.write_text(html.replace('</head>', STYLES + '</head>', 1), encoding='utf-8')

    route = ROUTES[lang]['thermal'] if lang in ROUTES else product_data(catalog)['thermal'][1]
    thermal = file_for(dist, route)
    markup = thermal.read_text(encoding='utf-8')
    copy = GUIDANCE[lang]
    items = ''.join(f'<li>{escape(step)}</li>' for step in copy['steps'])
    steps = f'<section class="thermal-trial"><h2>{escape(copy["thermalTitle"])}</h2><ol>{items}</ol></section>'
    markup = compact_thermal_page(markup, copy)
    markup, count = PRODUCT_INTRO.subn(lambda match: match[0] + steps, markup, count=1)
    if count != 1:
        raise ValueError(f'Missing product intro on {thermal}')
    thermal.write_text(markup.replace('</head>', STYLES + '</head>', 1), encoding='utf-8')
    return html
