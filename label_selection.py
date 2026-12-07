"""Publish the application-first chooser on each language's entry page."""
from html import escape
import json
from pathlib import Path
import re
from shutil import copyfile

from material_solution_pages import sample_path
from news_library import CATALOG, file_for
from priority_locales import ROUTES
from site_design import product_data


SOURCE = Path(__file__).parent
HOMES = {
    'es-419': '/index', 'en': '/en', 'zh-Hant': '/zh', 'zh-Hans': '/zh-cn',
    'ru': '/ru', 'ja': '/ja', 'pt-PT': '/pt/index.htm',
}
WOODFREE = {
    'es-419': '/papel-no-estucado', 'en': '/uncoated-woodfree', 'zh-Hant': '/woodfree-zh',
    'zh-Hans': '/woodfree-zh-cn', 'ru': '/woodfree-ru', 'ja': '/woodfree-ja',
    **{lang: pages['woodfree'] for lang, pages in ROUTES.items()},
}
PRODUCTS = {
    'thermal': ('jumbo-thermal.webp', 880, 660),
    'coated': ('jumbo-coated.webp', 880, 660),
    'bopp': ('jumbo-bopp.webp', 880, 660),
    'pe': ('squeezable-bottles.jpg', 900, 600),
    'synthetic-paper': ('jumbo-synthetic.webp', 880, 660),
    'pet': ('jumbo-pet.webp', 880, 660),
}
USES = {
    'logistics': (('news-barcode-quiet-zone.webp', 1000, 560), ('thermal', 'coated')),
    'rigid': (('color-bottles.jpg', 900, 1350), ('bopp',)),
    'squeeze': (PRODUCTS['pe'], ('pe', 'synthetic-paper')),
    'equipment': (PRODUCTS['pet'], ('pet',)),
}
ASSETS = (
    '<link rel="stylesheet" href="/label-selection.css?v=20261207">'
    '<script defer src="/label-selection.js?v=20261207"></script>'
)
HERO = re.compile(r'(<section class="brand-banner brand-banner--(?:home|catalog)[^"]*">)(.*?</section>)', re.S)
HOME_BLOCKS = re.compile(r'<section class="(?:wrap home-materials|home-applications)"[^>]*>.*?</section>', re.S)


def photo(asset, alt=''):
    name, width, height = asset
    return (
        f'<img src="/photos/{name}" width="{width}" height="{height}" alt="{escape(alt)}" '
        'loading="lazy" decoding="async">'
    )


def action(href, title, css, arrow=''):
    suffix = f' <span aria-hidden="true">{arrow}</span>' if arrow else ''
    return f'<a class="{css}" href="{escape(href)}">{escape(title)}{suffix}</a>'


def product_card(lang, material, copy, details, text, usage):
    name, description, _ = copy
    material_title = action(details[material], name, 'selection-detail') if material in details else escape(name)
    caption = f'<figcaption>{escape(text["useExample"])}</figcaption>' if material == 'pe' else ''
    image = photo(PRODUCTS[material], usage if caption else name)
    sample = action(sample_path(lang, material), text['orderSample'], 'selection-sample', '→')
    return (
        f'<article class="selection-material"><figure>{image}{caption}</figure>'
        f'<div class="selection-material-copy"><h4 data-selection-name>{material_title}</h4>'
        f'<p>{escape(description)}</p>{sample}</div></article>'
    )


def compare_table(identifier, table_headers, rows):
    headers = ''.join(f'<th scope="col">{escape(title)}</th>' for title in table_headers)
    body = ''.join(
        f'<tr><th scope="row">{escape(name)}</th><td>{escape(usage)}</td><td>{escape(trial)}</td></tr>'
        for name, usage, trial in rows
    )
    return f'<div id="{identifier}" class="selection-table" hidden><table><thead><tr>{headers}</tr></thead><tbody>{body}</tbody></table></div>'


def chooser(lang, text, details, homepage):
    materials = dict(zip(PRODUCTS, text['products']))
    choices = []
    groups = []
    for label, (key, (image, matches)) in zip(text['uses'], USES.items()):
        group = f'label-selection-results-{key}'
        choices.append(
            f'<a class="selection-use selection-use--{key}" href="#{group}" data-use-choice="{key}">'
            f'{photo(image)}<span>{escape(label)}<b aria-hidden="true">↗</b></span></a>'
        )
        title = text['results'].format(use=label, count=len(matches))
        cards = ''.join(product_card(lang, m, materials[m], details, text, label) for m in matches)
        comparison = ''
        toggle = ''
        if len(matches) > 1:
            table_id = f'label-selection-compare-{key}'
            expand = escape(text['compare'].format(count=len(matches)))
            close = escape(text['closeCompare'])
            toggle = (
                f'<button type="button" class="selection-secondary" data-selection-compare aria-controls="{table_id}" '
                f'aria-expanded="false" hidden><span>{expand}</span><span hidden>{close}</span></button>'
            )
            comparison = compare_table(table_id, text['compareHeaders'], (materials[m] for m in matches))
        groups.append(
            f'<section id="{group}" class="selection-group" data-use-group="{key}">'
            f'<div class="selection-results-head"><h3>{escape(title)}</h3>{toggle}</div>'
            f'<div class="selection-materials">{cards}</div>{comparison}</section>'
        )
    catalog = (CATALOG[lang] if homepage else '') + '#product-finder'
    all_materials = action(catalog, text['all'], 'selection-all', '↗')
    woodfree = action(WOODFREE[lang] + '#compare', text['woodfree'], 'selection-wood', '↗')
    legacy_anchor = '<span id="materials" class="selection-legacy-anchor"></span>' if homepage else ''
    return (
        '<section id="select-by-use" class="wrap label-selection" data-label-selection aria-labelledby="label-selection-title">'
        f'{legacy_anchor}<div class="selection-heading"><div><h2 id="label-selection-title">{escape(text["title"])}</h2>'
        f'<p>{escape(text["hint"])}</p></div>{all_materials}</div><div class="selection-uses">{"".join(choices)}</div>'
        f'<p class="selection-announcement" role="status"></p>{"".join(groups)}'
        '<section class="selection-request" data-selection-request aria-labelledby="selection-request-title" hidden>'
        f'<div class="selection-request-heading"><div><h3 id="selection-request-title">{escape(text["sampleTitle"])}</h3>'
        f'<p>{escape(text["sampleLead"])}</p></div>'
        f'<button type="button" class="selection-secondary" data-selection-close>{escape(text["close"])}</button></div>'
        f'<dl><dt>{escape(text["sampleChosen"])}</dt><dd data-selection-material></dd></dl>'
        f'<a class="selection-primary" href="{escape(sample_path(lang))}" data-selection-form>'
        f'{escape(text["sampleOpen"])} <span aria-hidden="true">↗</span></a></section>'
        f'<div class="selection-extra">{woodfree}</div></section>'
    )


def update_hero(found, text, lang, homepage, include_chooser):
    body = found[2]
    if homepage:
        headline = '<br>'.join(escape(line) for line in text['headline'])
        body = re.sub(r'<h1>.*?</h1><p>.*?</p>', f'<h1>{headline}</h1><p>{escape(text["lead"])}</p>',
                      body, count=1, flags=re.S)
        buttons = (
            action('#select-by-use', text['find'], 'button purchase-quote', '↓')
            + action(CATALOG[lang] + '#product-finder', text['catalog'], 'button purchase-secondary', '↗')
        )
        body = re.sub(r'(<div class="hero-actions">).*?</div>', lambda match: match[1] + buttons + '</div>',
                      body, count=1, flags=re.S)
        return found[1].replace('">', ' selection-home-hero">') + body
    buttons = action('#product-finder', text['catalogSearch'], 'selection-secondary', '↓')
    if include_chooser:
        buttons = action('#select-by-use', text['find'], 'selection-primary', '↓') + buttons
    return found[1] + body.replace('</div><figure', f'<div class="selection-catalog-actions">{buttons}</div></div><figure', 1)


def add_label_selection(dist):
    copies = json.loads((SOURCE / 'label-selection-copy.json').read_text(encoding='utf-8'))
    for asset in ('label-selection.css', 'label-selection.js'):
        copyfile(SOURCE / asset, dist / asset)
    for lang, catalog_route in CATALOG.items():
        text = copies['es' if lang == 'es-419' else lang]
        catalog = file_for(dist, catalog_route)
        catalog_html = catalog.read_text(encoding='utf-8')
        details = {material: fields[1] for material, fields in product_data(catalog_html).items()}
        if lang in ROUTES:
            details.update({key: ROUTES[lang][key] for key in ('thermal', 'coated')})
        for path, homepage in [(catalog, False)] + ([(file_for(dist, HOMES[lang]), True)] if lang in HOMES else []):
            include_chooser = homepage or lang not in HOMES
            html = path.read_text(encoding='utf-8')
            if homepage:
                html, removed = HOME_BLOCKS.subn('', html, count=2)
                if removed != 2:
                    raise ValueError(f'Missing homepage material sections: {path}')
            panel = chooser(lang, text, details, homepage) if include_chooser else ''
            html, changed = HERO.subn(
                lambda found: update_hero(found, text, lang, homepage, include_chooser) + panel, html, count=1,
            )
            if changed != 1:
                raise ValueError(f'Missing homepage or catalogue banner: {path}')
            path.write_text(html.replace('</head>', ASSETS + '</head>', 1), encoding='utf-8')
