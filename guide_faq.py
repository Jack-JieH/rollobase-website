"""Render the selection FAQ using the final, localized article and product URLs."""
from html import escape
import json
from pathlib import Path
import re

from news_library import CATALOG, article_path, file_for, hub_path
from one_page_blocks import NEWS_CARDS
from site_design import ANCHOR, plain

ROOT = Path(__file__).parent
GROUPS = ('materials', 'adhesives', 'liners')
# Stable IDs also let support staff share a link to a specific question.
QUESTIONS = (
    ('rolls', 'choose-labelstock'),
    ('construction', 'choose-labelstock'),
    ('printer', 'thermal-vs-semigloss'),
    ('trial', 'finished-label-barcode-verification'),
    ('price', 'master-roll-quotation'),
    ('tack', 'label-adhesion-troubleshooting'),
    ('glue', 'choose-labelstock'),
    ('cold', 'cold-chain-adhesive-trial'),
    ('detachment', 'label-adhesion-troubleshooting'),
    ('edges', 'label-adhesion-troubleshooting'),
    ('lots', 'jumbo-roll-storage'),
    ('die', 'die-cut-matrix-stripping'),
    ('release', 'choose-labelstock'),
    ('matrix', 'die-cut-matrix-stripping'),
)
ASSETS = ('<link rel="stylesheet" href="/guide-faq.css?v=1">'
          '<script defer src="/guide-faq.js?v=1"></script>')


def render(lang, copy, articles, paths, models, labels, sample):
    if len(copy['items']) != len(QUESTIONS) or len(copy['groups']) != len(GROUPS):
        raise ValueError(f'Incomplete guide FAQ: {lang}')
    buttons, groups = [], []
    for i, (start, end) in enumerate(((0,5), (5,11), (11,len(QUESTIONS)))):
        key = 'faq-' + GROUPS[i]
        name = escape(copy['groups'][i])
        buttons.append(f'<button type="button" aria-controls="{key}" aria-pressed="{str(i==0).lower()}">{name}</button>')
        rows = []
        for idx in range(start, end):
            slug, guide = QUESTIONS[idx]
            question, answer = copy['items'][idx]
            target = article_path(lang, guide)
            title = escape(articles[target].removeprefix('RolloBase・材料指南'))
            links = []
            for model in dict.fromkeys(re.findall(r'[A-Z]{2}\d{4}X?',answer)):
                category = models[model]
                spec = paths[category][lang] + '#' + model
                links.append(f'<div class="faq-model"><bdi>{model}</bdi>'
                             f'<a href="{spec}">{escape(labels["spec"])}</a>'
                             f'<a href="{sample(lang,category,model)}">{escape(labels["sample"])}</a></div>')
            opened = ' open' if idx == start else ''
            rows.append(f'<details id="faq-{slug}"{opened}><summary>{escape(question)}</summary>'
                        f'<div class="faq-answer"><p>{escape(answer)}</p>{"".join(links)}'
                        f'<a class="faq-reading" href="{target}">{title} <span aria-hidden="true">↗</span></a>'
                        '</div></details>')
        groups.append(f'<div class="faq-group" id="{key}"><h3>{name}</h3>{"".join(rows)}</div>')
    return (f'<section class="guide-faq" id="faq" aria-labelledby="faq-title">'
            f'<div class="faq-head"><h2 id="faq-title">{escape(copy["title"])}</h2>'
            f'<a href="#technology">{escape(copy["articles"])} ↓</a></div>'
            f'<div class="faq-switch" hidden>{"".join(buttons)}</div>{"".join(groups)}</section>')


def publish_faq(dist, paths, catalogue, labels, sample):
    data = json.loads((ROOT / 'guide-faq.json').read_text())
    models = {row['model']:g for g, rows in catalogue.items() for row in rows if row['model']}
    for asset in ('guide-faq.css', 'guide-faq.js'):
        (dist / asset).write_bytes((ROOT / asset).read_bytes())
    for lang in CATALOG:
        page = file_for(dist, hub_path(lang))
        html = page.read_text()
        articles = {}
        for card in NEWS_CARDS.findall(html):
            url, title = ANCHOR.search(card).groups()
            articles[url] = plain(title)
        markup = render(lang, data[lang], articles, paths, models, labels[lang], sample)
        grid = '<div class="news-grid" id="technology">'
        if html.count(grid) != 1:
            raise ValueError(f'Guide library not found: {page}')
        html = html.replace(grid, markup + grid, 1).replace('</head>',ASSETS + '</head>',1)
        page.write_text(html)
