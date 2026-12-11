"""Publish the reviewed Spanish and European Portuguese search copy."""
from html import escape
import json
import re

from design_update import replace_once
from japanese import SCHEMA

REVIEWED = '2026-11-29'
SPANISH_PAPER_LINKS = (
    ('/papel-termico-directo', 'Papel térmico directo autoadherible para códigos de barras'),
    ('/papel-semibrillante', 'Papel autoadherible semibrillante en bobina madre'),
    ('/papel-no-estucado#compare', 'Papel autoadhesivo sin estucar A–D'),
)
LINK_INTROS = {
    '/': 'Elija el papel según el método de impresión y la superficie donde se aplicará la etiqueta.',
    '/materiales-autoadhesivos-bobinas-madre': 'Compare bobinas madre sin imprimir para envíos, embalajes secos y etiquetas de papel no estucado.',
    '/pelicula-bopp': 'Si la aplicación admite papel, compare estas opciones según el método de impresión y las condiciones de uso.',
}
HEADINGS = {
    '/papel-semibrillante': 'Papel autoadherible semibrillante en bobina madre',
    '/papel-no-estucado': 'Papel autoadhesivo sin estucar A–D en bobina madre',
    '/pt/index.htm': 'Bobines-mãe de materiais autoadesivos',
    '/pt/bobines-mae-autoadesivas.htm': 'Catálogo de bobines-mãe autoadesivas para etiquetas',
}
LEADS = {
    '/papel-termico-directo': (
        'Papel térmico directo autoadherible en bobina madre sin imprimir para fabricar etiquetas de envío, '
        'códigos de barras y etiquetas de balanza. La impresión térmica directa no requiere cinta (ribbon). '
        'Compare los grados Eco y Top según el roce, la humedad y el tiempo de uso.'
    ),
    '/papel-semibrillante': (
        'El papel autoadherible semibrillante se suministra en bobina madre sin imprimir para fabricar '
        'etiquetas a color para cajas y frascos. En catálogos también figura como papel autoadhesivo '
        'semibrillante o, en México, papel couché semibrillante. Confirme el gramaje y el acabado con una muestra.'
    ),
    '/papel-no-estucado': (
        'El papel autoadhesivo sin estucar se suministra en bobina madre sin imprimir para fabricar etiquetas. '
        'En la comparación A–D puede revisar el gramaje del papel frontal, del adhesivo termofusible y del '
        'respaldo de papel glassine, y elegir una combinación para solicitar una muestra.'
    ),
    '/pt/index.htm': (
        'A RolloBase fornece bobines-mãe de materiais autoadesivos sem impressão para o fabrico de etiquetas. '
        'A gama inclui papel térmico direto, papel de meio brilho e películas de BOPP, PE e PET. '
        'Escolha o material consoante o processo de impressão e a superfície de aplicação.'
    ),
    '/pt/bobines-mae-autoadesivas.htm': (
        'A RolloBase fabrica e fornece bobines-mãe autoadesivas para etiquetas, destinadas a impressores, '
        'transformadores e distribuidores. Compare papel térmico direto, papel de meio brilho, papel autoadesivo '
        'não revestido A–D, películas e suportes antiaderentes para impressão e transformação.'
    ),
    '/pt/papel-semibrilhante.htm': (
        'Papel autoadesivo semibrilhante, também conhecido como papel de meio brilho, em bobine-mãe sem impressão. '
        'O seu revestimento liso favorece grafismos finos em etiquetas para frascos e caixas de retalho.'
    ),
}
LEAD_LINKS = {
    '/papel-no-estucado': (('comparación A–D', '/papel-no-estucado#compare'),),
    '/pt/bobines-mae-autoadesivas.htm': (
        ('papel térmico direto', '/pt/papel-termico-direto.htm'),
        ('papel de meio brilho', '/pt/papel-semibrilhante.htm'),
        ('papel autoadesivo não revestido A–D', '/pt/papel-nao-revestido.htm#compare'),
        ('suportes antiaderentes', '/pt/papel-antiaderente.htm'),
    ),
}
LINK_LABELS = {
    '/papel-semibrillante': (
        ('/papel-no-estucado#compare', 'Comparación A–D', 'Comparación A–D de papel autoadhesivo sin estucar'),
    ),
    '/pt/index.htm': (
        ('/pt/bobines-mae-autoadesivas.htm', 'Catálogo de materiais', 'Catálogo de bobines-mãe autoadesivas'),
    ),
}
DESCRIPTIONS = {
    '/papel-termico-directo': (
        'Papel térmico directo autoadherible en bobina madre sin imprimir para etiquetas de envío, códigos de '
        'barras y balanzas. Compare Eco y Top y solicite una muestra.'
    ),
    '/papel-semibrillante': (
        'Papel autoadherible semibrillante en bobina madre sin imprimir para etiquetas a color de cajas y '
        'frascos. Confirme gramaje, acabado y adhesivo con una muestra.'
    ),
    '/pt/index.htm': (
        'Bobines-mãe de materiais autoadesivos sem impressão para etiquetas. Compare papel térmico direto, '
        'papel de meio brilho e películas de BOPP, PE e PET. Peça uma amostra.'
    ),
    '/pt/bobines-mae-autoadesivas.htm': (
        'Catálogo de bobines-mãe autoadesivas sem impressão para etiquetas. Compare papel térmico direto, '
        'papel de meio brilho, papel não revestido A–D e películas.'
    ),
}
COMPARISON_TEXT = {
    '/papel-no-estucado': (
        '<p><strong>Opción B · 60/20/50 g/m².</strong> Frontal de papel sin estucar de 60 g/m², adhesivo '
        'termofusible de 20 g/m² y respaldo de papel glassine de 50 g/m².</p>'
        '<p>Para evaluar el gramaje del adhesivo, pruebe A y B con el frontal de 60 g/m², o C y D con el '
        'frontal de 70 g/m². Mantenga el mismo envase, la presión, la temperatura y el tiempo de reposo. '
        'Confirme que la formulación del adhesivo sea la misma dentro de cada par.</p>'
    ),
    '/pt/papel-nao-revestido.htm': (
        '<p><strong>Opção B · 60/20/50 g/m².</strong> Material frontal de papel não revestido de 60 g/m², '
        'adesivo termofusível de 20 g/m² e suporte de papel glassine de 50 g/m².</p>'
        '<p>Para avaliar a gramagem do adesivo, ensaie A e B com frontal de 60 g/m² ou C e D com frontal '
        'de 70 g/m². Mantenha a embalagem, a pressão, a temperatura e o tempo de repouso. Confirme que '
        'a formulação do adesivo é a mesma em cada par.</p>'
    ),
}


def update_metadata(html, description, heading):
    if heading:
        title = f'{heading} | RolloBase'
        html = replace_once(r'<title>[^<]*</title>', f'<title>{escape(title)}</title>', html)
        html = replace_once(
            r'<meta property="og:title" content="[^"]*">',
            f'<meta property="og:title" content="{escape(title)}">',
            html,
        )
    if description:
        for attribute in ('name="description"', 'property="og:description"'):
            html = replace_once(
                rf'<meta {attribute} content="[^"]*">',
                f'<meta {attribute} content="{escape(description, quote=True)}">',
                html,
            )
    html = replace_once(
        r'(<p class="updated">.*?)<time datetime="[^"]*">[^<]*</time>',
        lambda match: f'{match[1]}<time datetime="{REVIEWED}">{REVIEWED}</time>',
        html,
    )

    def update_schema(match):
        data = json.loads(match[2])
        for node in data.get('@graph', [data]):
            if node.get('@type') == 'WebPage':
                node['dateModified'] = REVIEWED
                if heading:
                    node['name'] = title
                if description:
                    node['description'] = description
            if heading and node.get('@type') == 'BreadcrumbList':
                node['itemListElement'][-1]['name'] = heading
        return match[1] + json.dumps(data, ensure_ascii=False).replace('</', '<\\/') + match[3]

    return SCHEMA.sub(update_schema, html)


def apply_search_discovery(dist, origin):
    sitemap = dist / 'sitemap.xml'
    xml = sitemap.read_text(encoding='utf-8')
    pages = sorted(LINK_INTROS.keys() | LEADS.keys() | COMPARISON_TEXT.keys())
    for route in pages:
        slug = route.strip('/') or 'index'
        file = dist / (slug if route.startswith('/pt/') else f'_pages/{slug}.htm')
        html = file.read_text(encoding='utf-8')
        heading = HEADINGS.get(route)
        if route in LINK_INTROS:
            links = ''.join(f'<a href="{url}">{escape(label)}</a>' for url, label in SPANISH_PAPER_LINKS)
            section = ('<section class="record-callout" id="papeles-autoadhesivos">'
                       '<h2>Compare los papeles autoadhesivos en bobina madre</h2>'
                       f'<p>{escape(LINK_INTROS[route])}</p><div class="toc">{links}</div></section>')
            html = replace_once(r'(<h1>[^<]*</h1>.*?</section>)', lambda match: match[1] + section, html)
        if route in LEADS:
            lead = escape(LEADS[route])
            for label, href in LEAD_LINKS.get(route, ()):
                label = escape(label)
                lead = replace_once(re.escape(label), f'<a href="{escape(href)}">{label}</a>', lead)
            html = replace_once(
                r'(<h1>[^<]*</h1>)<p>[^<]*</p>',
                lambda match: (f'<h1>{escape(heading)}</h1>' if heading else match[1]) + f'<p>{lead}</p>',
                html,
            )
        for href, old_label, new_label in LINK_LABELS.get(route, ()):
            html = replace_once(
                re.escape(f'href="{escape(href)}">{escape(old_label)}</a>'),
                f'href="{escape(href)}">{escape(new_label)}</a>',
                html,
            )
        if route in COMPARISON_TEXT:
            html = replace_once(
                r'(<section id="compare"><h2>[^<]*</h2><p>[^<]*</p>)',
                lambda match: match[1] + COMPARISON_TEXT[route],
                html,
            )
        html = update_metadata(html, DESCRIPTIONS.get(route), heading)
        file.write_text(html, encoding='utf-8')
        xml = replace_once(
            rf'(<loc>{re.escape(origin + route)}</loc><lastmod>)[^<]+',
            lambda match: match[1] + REVIEWED,
            xml,
        )
    sitemap.write_text(xml, encoding='utf-8')


def update_buyer_page_dates(dist, origin):
    """Record the December buyer-content revision across equivalent pages."""
    from urllib.parse import urlsplit
    from japanese import ALTERNATE
    from news_library import file_for

    revision = '2026-12-11'
    urls = set()
    for route in ('/en', '/self-adhesive-labelstock-jumbo-rolls', '/direct-thermal-paper', '/uncoated-woodfree'):
        template = file_for(dist, route).read_text(encoding='utf-8')
        urls.update(url for _, url in ALTERNATE.findall(template))

    def update_webpage(match):
        data = json.loads(match[2])
        for node in data.get('@graph', [data]):
            if node.get('@type') == 'WebPage':
                node['dateModified'] = max(node.get('dateModified', ''), revision)
        return match[1] + json.dumps(data, ensure_ascii=False).replace('</', '<\\/') + match[3]

    sitemap = dist / 'sitemap.xml'
    xml = sitemap.read_text(encoding='utf-8')
    for url in sorted(urls):
        path = urlsplit(url).path
        file = file_for(dist, '/index' if path == '/' else path)
        html = file.read_text(encoding='utf-8')
        html = SCHEMA.sub(update_webpage, html)
        html = re.sub(r'(<p class="updated">[^<]*<time datetime=")([\d-]+)("[^>]*>)[\d-]+',
                      lambda m: m[1] + max(m[2], revision) + m[3] + max(m[2], revision), html)
        file.write_text(html, encoding='utf-8')
        loc = re.escape(f'<loc>{escape(origin + path)}</loc><lastmod>')
        xml = replace_once(rf'({loc})([\d-]+)', lambda m: m[1] + max(m[2], revision), xml)
    sitemap.write_text(xml, encoding='utf-8')
