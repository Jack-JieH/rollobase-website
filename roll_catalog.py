"""Publish the same model register for all localisations after legacy templates run."""
import csv
import json
import re
from collections import defaultdict
from html import escape, unescape
from pathlib import Path
from urllib.parse import parse_qs, urlsplit, urlencode

from guide_faq import publish_faq
from label_selection import HOMES, WOODFREE
from one_page import COMPANY, LANDING, FAMILIES, build_landings, company_and_guide_links
from news_library import (CATALOG, REQUEST, CODES, COLD, article_path, file_for,
                          alternatives, news_picker)

ROOT = Path(__file__).parent
COPY = json.loads((ROOT / 'roll-copy.json').read_text(encoding='utf8'))
GROUPS = defaultdict(list)
with (ROOT / 'roll-specs.tsv').open(encoding='utf8') as source:
    for row in csv.DictReader(source, delimiter='\t'):
        GROUPS[row['category']].append(row)

PHOTOS = dict(zip(GROUPS, ('jumbo-thermal', 'jumbo-bopp', 'jumbo-synthetic', 'jumbo-coated',
                           'paper-roll-detail', 'jumbo-thermal', 'catalog-jumbo-rolls',
                           'release-liner', 'paper-roll-detail')))
ALIASES = {'woodfree': 'writing', 'synthetic-paper': 'film', 'bopp': 'film',
           'release-paper': 'glassine'}
RETIRED = {'color-coated', 'color-thermal', 'pet', 'pe'}
LD = r'<script type="application/ld\+json">(.+?)</script>'


def photo(group):
    name = PHOTOS[group]
    return '/photos/' + name + ('.jpg' if name == 'paper-roll-detail' else '.webp')


def sample(lang, group, model=''):
    query = {'material': group, 'mode': 'sample'}
    if model:
        query['option'] = model
    return REQUEST[lang] + '?' + escape(urlencode(query))


def dimension(value):
    return '<bdi dir="ltr">' + re.sub(r'(?<=\d)/(?=\d)', ' / ', value).replace('g/m²', ' g/m²').replace('µm', ' µm') + '</bdi>'


def specs(t, r):
    result = {}
    if r['model']:
        result['model'] = '<bdi>' + r['model'] + '</bdi>'
    if r['adhesive']:
        result['face'] = t[r['face']] + ' ' + dimension(r['basis'])
        result['adhesive'] = t[r['adhesive']]
        result['liner'] = ('CCK' if r['liner'] == 'cck' else t[r['liner']]) + ' ' + dimension(r['backing'] + 'g/m²')
    else:
        result['colour'] = t[r['face']]
        result['weight'] = dimension(r['basis'])
    result['width'] = dimension(r['width'] + ' mm')
    result['use'] = t[r['use']]
    return result


def overview(group):
    rows = GROUPS[group]
    def values(key):
        return '/'.join(sorted(set(v for r in rows for v in re.findall(r'\d+', r[key])), key=int))
    return dimension(values('basis') + ('µm' if 'µm' in rows[0]['basis'] else 'g/m²')) + ' · ' + dimension(values('width') + ' mm')


def cards(lang, paths, search=True):
    t = COPY[lang]
    blocks = {}
    for group, rows in GROUPS.items():
        matches = []
        for r in rows:
            fields = ' · '.join(specs(t, r).values())
            target = paths[group][lang] + '#' + (r['model'] or 'specs')
            matches.append(f'<li><a href="{target}">{fields}</a></li>')
        results = '<ul hidden>' + ''.join(matches) + '</ul>' if search else ''
        blocks[group] = f'''<article class="roll-card" data-roll="{group}">
<a class="roll-link" href="{paths[group][lang]}"><img src="{photo(group)}" alt="" loading="lazy">
<div><h3>{t[group]} <span>↗</span></h3><p>{overview(group)}</p>
<strong>{t['spec']} ({len(rows)})</strong></div></a>{results}</article>'''
    return ''.join(
        f'<section class="roll-family" id="{key}" tabindex="-1"><h2>{escape(t[key])}</h2>'
        f'<div class="roll-grid">{"".join(blocks[g] for g in members)}</div></section>'
        for key, members in FAMILIES.items())


def finder(lang, paths):
    t = COPY[lang]
    choices = ''.join(f'<option value="{t[key]}">{t[key]}</option>' for key in dict.fromkeys(
        r['use'] for rows in GROUPS.values() for r in rows))
    return f'''<section class="wrap roll-index" id="select-by-use">
<aside class="sidebar">{category_menu(lang, paths, CATALOG[lang])}</aside><div id="product-finder">
<h2>{t['catalog']}</h2>
<div class="roll-tools" hidden><label>{t['search']}<input type="search" placeholder="WD7060, BOPP, 75 µm"></label>
<label>{t['use']}<select><option value="">—</option>{choices}</select></label>
<button type="button">{t['reset']}</button><output aria-live="polite">55 / 55</output></div>
<p class="roll-empty" hidden>{t['none']}</p>
{cards(lang, paths)}</div></section>'''


def detail(lang, paths, group):
    t = COPY[lang]
    rows = GROUPS[group]
    intro = escape(t['thermalUses']) if group == 'thermal' else overview(group)
    cols = specs(t, rows[0])
    head = ''.join(f'<th scope="col">{t[key]}</th>' for key in cols)
    body = []
    for r in rows:
        model = r['model']
        cells = ''.join(f'<td><span>{t[key]}</span><div>{val}</div></td>' for key, val in specs(t, r).items())
        identifier = f' id="{model}"' if model else ''
        body.append(f'''<tr{identifier}>{cells}<td><a class="button" href="{sample(lang, group, model)}"
 aria-label="{t['sample']} · {model or t[group]}">{t['sample']}</a></td></tr>''')
    return f'''<main class="site-main roll-detail">
<a class="roll-back" href="{CATALOG[lang]}#product-finder">← {t['catalog']}</a>
<div class="roll-head"><div><h1>{t[group]}</h1><p>{intro}</p></div><img src="{photo(group)}" alt=""></div>
<table id="specs" class="roll-table"><caption>{t['spec']} ({len(rows)})</caption>
<thead><tr>{head}<th scope="col">{t['sample']}</th></tr></thead>
<tbody>{''.join(body)}</tbody></table></main>'''


def metadata(html, title, description, url, image, items=None):
    html = re.sub('<title>.*?</title>', '<title>' + title + '</title>', html, flags=re.S)
    for name, value in [('title', title), ('description', description), ('url', url), ('image', image)]:
        html = re.sub(r'(<meta (?:name|property)="(?:og:|twitter:)?' + name + r'" content=")[^"]*"', lambda m: m[1] + value + '"', html)
    html = re.sub(r'<link rel="canonical"[^>]*>', f'<link rel="canonical" href="{url}">', html)
    html = re.sub(LD, '', html, flags=re.S)
    data = {'@context': 'https://schema.org', '@type': 'CollectionPage' if items else 'WebPage',
            'name': title, 'url': url, 'description': description, 'image': image}
    if items:
        data['mainEntity'] = {'@type': 'ItemList', 'numberOfItems': len(items), 'itemListElement': [
            {'@type': 'ListItem', 'position': i, 'name': name, 'url': link}
            for i, (name, link) in enumerate(items, 1)]}
    block = '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False) + '</script>'
    return html.replace('</head>', block + '</head>')


def form_controls(html, t):
    html = re.sub(r'<label hidden>[^<]*<input name="bopp_container"[^>]*></label>', '', html)
    def choices(m):
        field, first = m.groups()
        if field == 'material':
            options = ''.join(f'<optgroup label="{escape(t[key])}">' +
                              ''.join(f'<option value="{g}">{t[g]}</option>' for g in members) +
                              '</optgroup>' for key, members in FAMILIES.items())
            label = t['catalog']
        else:
            options = ''.join(f'<option data-group="{g}" value="{r["model"]}">{r["model"]}</option>'
                              for g, rows in GROUPS.items() for r in rows if r['model'])
            label = t['model']
        return f'<label>{label}<select name="{field}">{first}{options}</select></label>'
    html = re.sub(r'<label[^>]*>[^<]*<select name="bopp_[^"]+"[^>]*>.*?</select></label>', '', html, flags=re.S)
    return re.sub(r'<label[^>]*>[^<]*<select name="(material|option)"[^>]*>(<option[^>]*>.*?</option>).*?</select></label>', choices, html, flags=re.S)


def category_menu(lang, paths, current):
    t = COPY[lang]
    blocks = []
    for key, members in FAMILIES.items():
        children = ''.join(f'<a href="{paths[g][lang]}"' +
                           (' aria-current="page"' if paths[g][lang] == current else '') +
                           f'>{escape(t[g])}</a>' for g in members)
        blocks.append(f'<div class="category-links"><a class="family-title" '
                      f'href="{CATALOG[lang]}#{key}">{escape(t[key])}</a>{children}</div>')
    return f'''<details class="category-menu family-tree" open>
<summary>{t['catalog']}<span aria-hidden="true">⌄</span></summary>
{''.join(blocks)}</details>'''


def update_links(html, lang, paths, redirects):
    t = COPY[lang]
    def link(m):
        before, href, after, content = m.groups()
        u = urlsplit(unescape(href))
        if u.netloc:
            return m[0]
        if u.path in redirects:
            href = redirects[u.path]
            content = next((t[g] for g, urls in paths.items() if href == urls[lang]), t['catalog'])
            before, after = '<a ', '>'
        elif u.path in REQUEST.values() and u.query:
            params = {k: v[0] for k, v in parse_qs(u.query).items() if k in ('material', 'mode', 'option')}
            old = params.get('material')
            if old in RETIRED:
                return ''
            if old in ALIASES:
                params['material'] = ALIASES[old]
                if old == 'bopp':
                    params['option'] = 'HP2356'
            if params.get('option') in ('A', 'B', 'C', 'D'):
                del params['option']
            href = REQUEST[lang] + '?' + escape(urlencode(params))
        elif 'class="home-material-card"' in before and u.path in [paths[g][lang] for g in GROUPS]:
            g = next(k for k in GROUPS if paths[k][lang] == u.path)
            content = re.sub(r'<h3>.*?</h3>', '<h3>'+t[g]+'</h3>', content)
        elif u.path in WOODFREE.values() and (u.fragment or 'A–D' in content):
            return f'<a href="{paths["writing"][lang]}">{t["writing"]} · HB7078 / HB2900</a>'
        elif u.path in (paths[g][lang] for g in paths) and u.fragment and u.fragment != 'specs' and not re.fullmatch('[A-Z]{2}[0-9]+X?', u.fragment):
            href = u.path
        return before + 'href="' + href + '"' + after + content + '</a>'
    return re.sub(r'(<a\b[^>]*?\s)href="([^"]*)"([^>]*>)(.*?)</a>', link, html, flags=re.S)

def routes(dist):
    paths = {g: {} for g in GROUPS}
    redirects = {}
    for lang, route in CATALOG.items():
        catalog = file_for(dist, route).read_text()
        old = {}
        for card in re.findall(r'<article class="finder-card\b.*?</article>', catalog, re.S):
            links = re.findall('href="([^"]+)"', card.split('class="finder-actions">')[-1])
            for href in links:
                key = parse_qs(urlsplit(unescape(href)).query).get('material', [''])[0]
                if key:
                    old[key] = links[0].split('#')[0]
        for g in paths:
            paths[g][lang] = f'/materials/{CODES[lang]}/{g}.htm'
        for g in ('thermal', 'coated'):
            paths[g][lang] = old[g]
        paths['writing'][lang] = WOODFREE[lang]
        if lang in HOMES:
            paths['film'][lang] = old['bopp']
            paths['glassine'][lang] = old['release-paper']
            for g in RETIRED:
                redirects[old[g]] = route
            redirects[old['synthetic-paper']] = paths['film'][lang]
        for slug, group in [(COLD,'film'), ('bopp-vs-pe','film'), ('woodfree-a-d','writing'), ('glassine-vs-pet-liners','glassine')]:
            redirects[article_path(lang, slug)] = paths[group][lang]
    return paths, redirects


def render_group(template, lang, group, paths, origin):
    t = COPY[lang]
    url = origin + paths[group][lang]
    html = re.sub(r'<main\b.*?</main>', detail(lang, paths, group), template, flags=re.S)
    html = re.sub('<link rel="alternate"[^>]*>', '', html)
    html = html.replace('</head>', alternatives(paths[group], origin) + '</head>')
    html = news_picker(html, paths[group], lang)
    html = re.sub(r'(<a class="contact-sample" href=")[^"]*"', lambda m: m[1] + sample(lang, group) + '"', html)
    items = [(r['model'] or t[group], url + '#' + (r['model'] or 'specs')) for r in GROUPS[group]]
    desc = t[group] + ' · ' + re.sub('<[^>]*>', '', overview(group)) + ' · ' + ', '.join(
        dict.fromkeys(t[r['use']] for r in GROUPS[group]))
    return metadata(html, t[group] + ' | RolloBase', desc, url, origin + photo(group), items)


def publish(dist, origin):
    assert sorted(g for members in FAMILIES.values() for g in members) == sorted(GROUPS)
    assert list(map(len, GROUPS.values())) == [28, 10, 5, 2, 2, 2, 4, 1, 1]
    assert len({r['model'] for rows in GROUPS.values() for r in rows if r['model']}) == 53
    paths, redirects = routes(dist)
    previous = set(dist.rglob('*.htm'))
    for lang in CATALOG:
        template = file_for(dist, paths['coated'][lang]).read_text()
        for g, urls in paths.items():
            target = file_for(dist, urls[lang])
            target.parent.mkdir(exist_ok=True, parents=True)
            target.write_text(render_group(template, lang, g, paths, origin))
    menus = build_landings(dist,origin,paths,COPY,metadata,photo,overview,GROUPS)
    targets = {file_for(dist, k): v for k,v in redirects.items()}
    by_file = {file_for(dist, p):p for p in [*HOMES.values(), *CATALOG.values(), *REQUEST.values(),
                                           *(url for urls in paths.values() for url in urls.values())]}
    sitemap = dist / 'sitemap.xml'
    xml = sitemap.read_text()
    for p in sorted(dist.rglob('*.htm')):
        html = p.read_text()
        match = re.search(r'<html[^>]*? lang="([^"]+)"', html)
        if not match or 'image-licenses' in p.parts:
            continue
        lang = match[1]
        if lang == 'es':
            lang = 'es-419'
        t = COPY[lang]
        if p in targets:
            new = targets[p]
            p.write_text(f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8">'
                         f'<meta name="robots" content="noindex"><link rel="canonical" href="{origin}{new}">'
                         f'<meta http-equiv="refresh" content="0;url={new}"><title>RolloBase</title></head>'
                         f'<body><a href="{new}">{t["catalog"]}</a></body></html>')
            continue
        page = by_file.get(p, '')
        if page == CATALOG[lang]:
            start = html.index('<section id="select-by-use"')
            html = html[:start] + finder(lang, paths) + html[html.index('</main>',start):]
            html = re.sub(r'<div class="selection-catalog-actions">.*?</div>', '', html, flags=re.S)
            banner = re.search(r'<h1[^>]*>(.*?)</h1><p>(.*?)</p>', html, re.S)
            title = banner[1]
            html = html[:banner.start(2)] + t['intro'] + html[banner.end(2):]
            url = origin + ('/' if page == '/index' else page)
            html = metadata(html, title+' | RolloBase',t['intro'],url,origin+'/photos/catalog-jumbo-rolls.webp',
                            [(t[g],origin+paths[g][lang]) for members in FAMILIES.values() for g in members])
            html = re.sub(r'<script [^>]*src="/(?:product-finder|label-selection)\.js[^"]*"></script>', '', html)
            if 'src="/buyer.js' not in html:
                html = html.replace('</head>','<script defer src="/buyer.js"></script></head>')
        html = re.sub(r'<details class="category-menu"[^>]*>.*?</details>(?=<div class="sidebar-contact"|</aside>|<div class="shared-tech")',
                      category_menu(lang,paths,page),html, flags=re.S)
        html = re.sub(r'(<div class="footer-brand"><b>RolloBase</b><p>|<h1 id="company-title">.*?</h1><p>|<section class="brand-banner brand-banner--company[^>]*>.*?</h1><p>).*?</p>',
                      lambda m: m[1]+t['about']+'</p>', html, flags=re.S)
        html = re.sub(r'(<section class="company-story"><p>).*?</p>', lambda m:m[1]+t['intro']+'</p>',html,flags=re.S)
        if 'id="inquiry"' in html:
            html = form_controls(html, t)
        if 'id="materials"' in html:
            html = re.sub(r'<section id="materials">.*?</section>', '<section id="materials"><h2>'+t['catalog']+'</h2>'+cards(lang,paths,False)+'</section>',html,flags=re.S)
        html = re.sub(r'<section id="material-photo-reference">.*?</section>', '', html, flags=re.S)
        html = re.sub(r'<article class="news-card".*?</article>',lambda m: '' if any(f'href="{k}"' in m[0] for k in redirects) else m[0],html,flags=re.S)
        html = update_links(html,lang,paths,redirects)
        html = clean_content(html,lang,paths,page,origin)
        html = company_and_guide_links(html, lang, menus[lang], t)
        html = re.sub(r'src="/buyer.js[^"]*"', 'src="/buyer.js?v=families1"',html)
        html = html.replace('</head>','<link rel="stylesheet" href="/roll-catalog.css?v=families1"><script defer src="/one-page.js?v=families1"></script></head>')
        p.write_text(html)
    publish_faq(dist, paths, GROUPS, COPY, sample)
    xml = re.sub(r'<url><loc>(.*?)</loc>.*?</url>',lambda m:'' if m[1].removeprefix(origin) in redirects else re.sub(
        r'<lastmod>.*?</lastmod>','<lastmod>2026-12-15</lastmod>',m[0]),xml,flags=re.S)
    additions = ''.join(f'<url><loc>{origin}{url}</loc><lastmod>2026-12-15</lastmod></url>'
                        for urls in [*paths.values(),LANDING,COMPANY] for url in urls.values() if f'<loc>{origin}{url}</loc>' not in xml)
    sitemap.write_text(xml.replace('</urlset>',additions+'</urlset>'))
    (dist/'roll-catalog.css').write_bytes((ROOT/'roll-catalog.css').read_bytes())
    for lang in CATALOG:
        for g, urls in paths.items():
            output = file_for(dist,urls[lang]).read_text()
            if output.count('<tbody>') != 1 or output.count('aria-label="'+COPY[lang]['sample']+' · ') != len(GROUPS[g]):
                raise ValueError((lang, g, 'incomplete model range'))
        if file_for(dist,REQUEST[lang]).read_text().count('data-group="') != 53:
            raise ValueError((lang,REQUEST[lang],'incomplete request options'))
        home = file_for(dist,HOMES.get(lang,LANDING[lang])).read_text()
        if home.count('class="rb-slide"') != 3 or home.count('<time datetime=') != 3 or 'id="inquiry"' in home:
            raise ValueError((lang,'invalid homepage'))
        if file_for(dist,CATALOG[lang]).read_text().count('data-roll="') != len(GROUPS):
            raise ValueError((lang,'incomplete catalogue'))
    return len(set(dist.rglob('*.htm'))-previous)


def clean_content(html,lang,paths,page,origin):
    t = COPY[lang]
    html = html.replace('選材料與組合','選材料與型號').replace('选材料与组合','选材料与型号')
    html = html.replace('jumbo-color-coated.webp','jumbo-coated.webp').replace('coloured-paper-rolls.webp','catalog-jumbo-rolls.webp')
    # The shared navigation handles opening the tree on viewport changes.
    html = html.replace("<script>if(matchMedia('(max-width:760px)').matches)document.querySelector('.category-menu').open=false;</script>", '')
    for term in ('或 PET 離型膜','或 PET 离型膜',' or PET film',' o la película PET',
                 ' ou a película de PET',' или плёнка PET','またはPETフィルム'):
        html = html.replace(term,'')
    # Keep packaging substrates distinct from available face materials.
    if 'class="application-scenarios"' in html:
        def scenario(m):
            use = re.search(r'\?use=([\w-]+)',m[0])
            if not use:
                return m[0]
            groups = {'logistics':('thermal','WD7060'), 'rigid':('film','HP2356'),
                      'squeeze':('film','MH5730'), 'equipment':('thermal-film','MF9030')}
            g, model = groups[use[1]]
            row = next(r for r in GROUPS[g] if r['model']==model)
            return (f'<article class="application-scenario"><h3>{t[row["use"]]}</h3>'
                    f'<p>{model} · {t[row["face"]]} {dimension(row["basis"])}</p>'
                    f'<p>{t[row["adhesive"]]} · {specs(t,row)["liner"]}</p>'
                    f'<a href="{paths[g][lang]}#{model}">{t["spec"]} →</a></article>')
        html = re.sub(r'<article class="application-scenario">.*?</article>',scenario,html,flags=re.S)
    if 'solution-detail-page' in html and re.search(r'rel="canonical" href="[^"]*/pressure-sensitive-labelstock.htm"',html):
        html = re.sub(r'(<h1[^>]*>[^<]*</h1><p>)[^<]*</p>',lambda m:m[1]+t['intro']+'</p>',html)
    if 'class="company-story"' in html or 'solution-detail-page' in html or page==REQUEST[lang]:
        heading = re.search(r'<h1[^>]*>(.*?)</h1>',html,re.S)
        canonical = re.search(r'<link rel="canonical" href="([^"]+)"',html)
        first = re.search(r'</h1><p>(.*?)</p>',html,re.S)
        if heading and canonical and first:
            html = metadata(html,heading[1]+' | RolloBase',re.sub('<[^>]*>', '', first[1]),
                            canonical[1],origin+'/photos/catalog-jumbo-rolls.webp')
    old = r'(?<![A-Za-z])(?:PET|PE)(?![A-Za-z])|A[～~–—-]D|A 至 D|AからD|A〜D|A bis D|A a D'
    old += r'|(?:透明|白色|white|clear|transparent|blanco|transparente|branco|прозрачн\w*|透明な)\s*BOPP|BOPP\s+(?:blanco|transparente|branco|transparent)'
    html = re.sub(r'<details><summary>.*?</details>',lambda m:'' if re.search(old,m[0]) else m[0],html,flags=re.S)
    html = re.sub(r'<article><h3>[^<]*</h3><p>[^<]*</p></article>',lambda m:'' if re.search(old,m[0]) else m[0],html)
    if 'id="materials"' in html or 'id="ribbons-equipment"' in html:
        def filter_schema(m):
            data = json.loads(m[1])
            for node in data.get('@graph',[]):
                if node.get('@type')=='FAQPage':
                    node['mainEntity'] = [q for q in node['mainEntity'] if not re.search(old,json.dumps(q,ensure_ascii=False))]
            return '<script type="application/ld+json">'+json.dumps(data,ensure_ascii=False)+'</script>'
        html = re.sub(LD,filter_schema,html,flags=re.S)
    return html
