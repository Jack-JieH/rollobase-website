"""Publish the reviewed Spanish and European Portuguese search copy."""
from html import escape
import json
import re

from design_update import replace_once
from japanese import SCHEMA

REVIEWED = '2026-11-29'
SPANISH_PAPER_LINKS = (
    ('/papel-termico-directo', 'Papel térmico directo autoadherible para códigos de barras'),
    ('/papel-semibrillante', 'Papel autoadhesivo semibrillante para etiquetas a color'),
    ('/papel-no-estucado#compare', 'Papel autoadhesivo sin estucar · Comparación A–D'),
)
LINK_INTROS = {
    '/': 'Elija el papel según el método de impresión y la superficie donde se aplicará la etiqueta.',
    '/materiales-autoadhesivos-bobinas-madre': 'Compare bobinas madre sin imprimir para envíos, embalajes secos y etiquetas de papel no estucado.',
    '/pelicula-bopp': 'Si la aplicación admite papel, compare estas opciones según el método de impresión y las condiciones de uso.',
}
LEADS = {
    '/papel-termico-directo': (
        'Papel térmico directo autoadherible en bobina madre sin imprimir para fabricar etiquetas de envío, '
        'códigos de barras y etiquetas de balanza. La impresión térmica directa no requiere cinta (ribbon). '
        'Compare los grados Eco y Top según el roce, la humedad y el tiempo de uso.'
    ),
    '/papel-semibrillante': (
        'Papel autoadhesivo semibrillante en bobina madre sin imprimir para fabricar etiquetas '
        'a color para cajas y frascos. En México también se conoce como papel autoadherible semibrillante '
        'o papel couché semibrillante. Confirme el acabado y el gramaje antes de pedir una muestra.'
    ),
    '/papel-no-estucado': (
        'Papel autoadhesivo sin estucar en bobina madre sin imprimir para fabricar etiquetas. Compare cuatro '
        'combinaciones de frontal, adhesivo termofusible y respaldo de papel glassine. Elija A, B, C o D '
        'para preparar su solicitud de muestra.'
    ),
    '/pt/index.htm': (
        'Bobines-mãe de papel e película autoadesivos sem impressão, para imprimir, cortar à largura '
        'e fazer o corte e vinco de etiquetas. Escolha o material para a sua aplicação e peça uma amostra '
        'para testar na sua linha.'
    ),
    '/pt/bobines-mae-autoadesivas.htm': (
        'A RolloBase fabrica e fornece bobines-mãe de materiais autoadesivos sem impressão para impressores, '
        'transformadores e distribuidores. Compare papéis, películas e suportes antiaderentes para impressão, '
        'corte longitudinal, corte e vinco e laminação.'
    ),
    '/pt/papel-semibrilhante.htm': (
        'Papel autoadesivo semibrilhante, também conhecido como papel de meio brilho, em bobine-mãe sem impressão. '
        'O seu revestimento liso favorece grafismos finos em etiquetas para frascos e caixas de retalho.'
    ),
}
DESCRIPTIONS = {
    '/papel-termico-directo': (
        'Papel térmico directo autoadherible en bobina madre sin imprimir para etiquetas de envío, códigos de '
        'barras y balanzas. Compare Eco y Top y solicite una muestra.'
    ),
    '/papel-semibrillante': (
        'Papel autoadhesivo semibrillante en bobina madre sin imprimir para etiquetas a color de cajas y '
        'frascos. Confirme gramaje, acabado y adhesivo con una muestra.'
    ),
    '/pt/index.htm': (
        'Bobines-mãe autoadesivas sem impressão para fabricar etiquetas. Compare papel térmico direto, '
        'papel semibrilhante e películas de BOPP, PE e PET, e peça uma amostra.'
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


def update_metadata(html, description):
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
                if description:
                    node['description'] = description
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
        if route in LINK_INTROS:
            links = ''.join(f'<a href="{url}">{escape(label)}</a>' for url, label in SPANISH_PAPER_LINKS)
            section = ('<section class="record-callout" id="papeles-autoadhesivos">'
                       '<h2>Compare los papeles autoadhesivos en bobina madre</h2>'
                       f'<p>{escape(LINK_INTROS[route])}</p><div class="toc">{links}</div></section>')
            html = replace_once(r'(<h1>[^<]*</h1>.*?</section>)', lambda match: match[1] + section, html)
        if route in LEADS:
            html = replace_once(
                r'(<h1>[^<]*</h1>)<p>[^<]*</p>',
                lambda match: match[1] + f'<p>{escape(LEADS[route])}</p>',
                html,
            )
        if route in COMPARISON_TEXT:
            html = replace_once(
                r'(<section id="compare"><h2>[^<]*</h2><p>[^<]*</p>)',
                lambda match: match[1] + COMPARISON_TEXT[route],
                html,
            )
        html = update_metadata(html, DESCRIPTIONS.get(route))
        file.write_text(html, encoding='utf-8')
        xml = replace_once(
            rf'(<loc>{re.escape(origin + route)}</loc><lastmod>)[^<]+',
            lambda match: match[1] + REVIEWED,
            xml,
        )
    sitemap.write_text(xml, encoding='utf-8')
