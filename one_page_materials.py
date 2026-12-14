"""Render compact homepage cards from the published product catalog."""

from html import escape, unescape
import re
from urllib.parse import parse_qs, urlsplit

from site_design import LANG, plain


PRODUCTS = re.compile(r'<section\b[^>]*\bid="product-finder"[^>]*>.*?</section>', re.S)
COMPARISON = re.compile(r'<section\b[^>]*\bid="compare"[^>]*>.*?</section>', re.S)
CARD = re.compile(r'(<article class="finder-card\b[^>]*>)(.*?)</article>', re.S)
MEDIA = re.compile(r'<figure\b[^>]*>.*?</figure>|<img\b[^>]*>', re.S)
TITLE = re.compile(r'<(h[23])>(.*?)</\1>', re.S)
ACTIONS = re.compile(r'<div class="finder-actions">(.*?)</div>', re.S)
LINK = re.compile(r'<a(\b[^>]*\bhref="([^"]+)"[^>]*)>.*?</a>', re.S)

PRODUCT_CODES = (
    'coated', 'thermal', 'bopp', 'pet', 'color-thermal', 'color-coated',
    'synthetic-paper', 'release-paper',
)
CARD_TITLES = {'zh-Hant': {'thermal': '直熱感紙'}}
COPY = {
    'es-419': (
        ('Ver ficha', 'Solicitar muestra', 'Papel sin estucar: opciones A–D para pruebas'),
        ('Etiquetas a color para cajas y envases secos.', 'Guías de envío y etiquetas de báscula sin cinta.',
         'Etiquetas blancas o transparentes para envases rígidos.', 'Etiquetas de identificación de equipos y activos.',
         'Identificación por color de rutas y lotes.', 'Etiquetas de color para promociones y clasificación.',
         'Etiquetas con aspecto de papel y cara de película.', 'Papel soporte para recubrimiento y laminación.'),
    ),
    'en': (
        ('View specs', 'Request sample', 'Uncoated woodfree paper A–D trial specifications'),
        ('Colour labels for dry cartons and packaging.', 'Ribbon-free shipping and scale labels.',
         'White or clear labels for rigid containers.', 'Equipment identification and asset labels.',
         'Colour-coded labels for routes and batches.', 'Colour labels for promotions and sorting.',
         'Paper-like labels with a film face.', 'Release backing for coating and laminating.'),
    ),
    'zh-Hant': (
        ('看規格', '索取樣品', '模造紙 A～D 打樣規格'),
        ('乾燥紙盒與包裝的彩色標籤。', '物流面單與秤重標籤，列印免碳帶。',
         '硬質瓶罐的白色或透明標籤。', '設備銘牌與資產識別標籤。',
         '以底色區分配送路線或批次。', '用於促銷與分類的底色標籤。',
         '適合要有紙張外觀的薄膜標籤。', '用於塗膠及貼合加工的離型底材。'),
    ),
    'zh-Hans': (
        ('看规格', '索取样品', '书写纸 A～D 打样规格'),
        ('用于干燥纸盒和包装的彩色标签。', '物流面单与称重标签，打印无需碳带。',
         '硬质瓶罐的白色或透明标签。', '设备铭牌和资产识别标签。',
         '用底色区分配送路线或批次。', '用于促销和分类的底色标签。',
         '适合需要纸张外观的薄膜标签。', '用于涂胶及复合加工的离型底材。'),
    ),
    'ru': (
        ('Характеристики', 'Запросить образец', 'Немелованная бумага: параметры образцов A–D'),
        ('Цветные этикетки для сухих коробок и упаковки.', 'Этикетки для отправлений и весов без риббона.',
         'Белые и прозрачные этикетки для жёсткой тары.', 'Маркировка оборудования и инвентаря.',
         'Цветовая маркировка маршрутов и партий.', 'Цветные этикетки для акций и сортировки.',
         'Этикетки из плёнки с бумажным видом.', 'Подложка для нанесения клея и ламинирования.'),
    ),
    'ja': (
        ('仕様を見る', 'サンプルを依頼', '上質紙の試作用仕様 A–D'),
        ('乾いた紙箱や包装向けのカラーラベル。', 'リボン不要の配送・計量ラベル。',
         '硬質容器向けの白色・透明ラベル。', '機器識別ラベルや資産管理ラベル。',
         '配送ルートやロットの色分け。', '販促や分類に使う色付きラベル。',
         '紙のような外観を持つフィルムラベル。', '粘着剤の塗工・貼り合わせ用の剥離紙。'),
    ),
    'pt-PT': (
        ('Ver ficha', 'Pedir amostra', 'Papel não revestido: especificações de amostras A–D'),
        ('Etiquetas a cores para caixas e embalagens secas.', 'Etiquetas de expedição e de balança sem fita.',
         'Etiquetas brancas ou transparentes para recipientes rígidos.', 'Etiquetas de identificação de equipamentos e ativos.',
         'Identificação por cor de rotas e lotes.', 'Etiquetas coloridas para promoções e triagem.',
         'Etiquetas de película com aspeto de papel.', 'Suporte siliconizado para revestimento e laminação.'),
    ),
    'ko': (
        ('규격 보기', '샘플 요청', '비코팅지 샘플 규격 A–D'),
        ('건조한 상자와 포장용 컬러 라벨.', '리본 없이 인쇄하는 배송·저울 라벨.',
         '딱딱한 용기용 흰색·투명 라벨.', '설비와 자산을 식별하는 라벨.',
         '배송 경로나 로트를 색으로 구분하는 라벨.', '판촉과 분류에 사용하는 컬러 라벨.',
         '종이 느낌을 내는 필름 라벨.', '점착제 도포와 합지에 쓰는 이형지.'),
    ),
    'ur-PK': (
        ('تفصیلات دیکھیں', 'نمونہ طلب کریں', 'بغیر کوٹنگ والے کاغذ کے A–D نمونوں کی تفصیلات'),
        ('خشک ڈبوں اور پیکنگ کے لیے رنگین لیبل۔', 'ربن کے بغیر ترسیل اور وزن کے لیبل۔',
         'سخت بوتلوں اور ڈبوں کے لیے سفید یا شفاف لیبل۔', 'آلات اور اثاثوں کی شناخت کے لیبل۔',
         'ترسیلی راستوں اور بیچ کی رنگ سے شناخت۔', 'تشہیر اور درجہ بندی کے لیے رنگین لیبل۔',
         'کاغذ جیسی نظر آنے والی فلم کے لیبل۔', 'کوٹنگ اور لیمینیشن کے لیے ریلیز لائنر۔'),
    ),
    'it': (
        ('Vedi scheda', 'Richiedi campione', 'Carta non patinata: specifiche dei campioni A–D'),
        ('Etichette a colori per scatole e imballaggi asciutti.', 'Etichette di spedizione e pesatura senza nastro.',
         'Etichette bianche o trasparenti per contenitori rigidi.', 'Etichette identificative per attrezzature e beni.',
         'Identificazione per colore di tratte e lotti.', 'Etichette colorate per promozioni e classificazione.',
         'Etichette in film dall’aspetto cartaceo.', 'Supporto distaccante per spalmatura e accoppiamento.'),
    ),
    'de': (
        ('Daten ansehen', 'Muster anfragen', 'Ungestrichenes Haftpapier: Musteraufbauten A–D'),
        ('Farbetiketten für trockene Kartons und Verpackungen.', 'Versand- und Waagenetiketten ohne Farbband.',
         'Weiße oder transparente Etiketten für formstabile Behälter.', 'Kennzeichnung von Geräten und Inventar.',
         'Farbcodierte Etiketten für Versandrouten und Chargen.', 'Farbetiketten für Aktionen und Sortierung.',
         'Folienetiketten mit Papieroptik.', 'Trennpapier zum Beschichten und Kaschieren.'),
    ),
}


def action(attrs, label, title):
    attrs = re.sub(r'\saria-label="[^"]*"', '', attrs)
    if 'hreflang="en"' in attrs:
        label += ' (EN)'
    return f'<a{attrs} aria-label="{escape(f"{label} · {title}", quote=True)}">{escape(label)}</a>'


def materials_section(catalog_html):
    found = PRODUCTS.search(catalog_html)
    if not found:
        raise ValueError('The catalog has no product finder section.')
    lang = LANG.search(catalog_html)[1]
    (details_label, sample_label, _), use_lines = COPY[lang]
    uses = dict(zip(PRODUCT_CODES, use_lines))

    def compact(card):
        opening, body = card.groups()
        heading = TITLE.search(body)
        details, sample = LINK.finditer(ACTIONS.search(body)[1])
        sample_url = urlsplit(unescape(sample[2]))
        # Some catalogs link the woodfree card straight to the comparison table.
        if sample_url.fragment == 'compare':
            return ''
        product = parse_qs(sample_url.query)['material'][0]
        if product in ('pe', 'woodfree'):
            return ''
        title = CARD_TITLES.get(lang, {}).get(product, plain(heading[2]))
        photo = MEDIA.match(body)
        return (
            f'{opening}{photo[0] if photo else ""}<h3>{escape(title)}</h3>'
            f'<p class="finder-use">{escape(uses[product])}</p><div class="finder-actions">'
            f'{action(details[1], details_label, title)}'
            f'{action(sample[1], sample_label, title)}</div></article>'
        )

    section = CARD.sub(compact, found[0])
    count = str(len(CARD.findall(section)))
    section = re.sub(r'(<span class="product-count">)\d+', lambda m: m[1] + count, section)
    section = re.sub(
        r'(data-result-status data-format="([^"]+)">)[^<]*',
        lambda m: m[1] + m[2].replace('{count}', count), section,
    )
    section = re.sub(r'<option value="(?:squeeze|a_d)">[^<]*</option>', '', section)
    section = re.sub(r'<p class="finder-intro">[^<]*</p>', '', section)
    return re.sub(r'placeholder="[^"]*60/14/50[^"]*"', 'placeholder="BOPP"', section)


def comparison_section(woodfree_html):
    found = COMPARISON.search(woodfree_html)
    if not found:
        raise ValueError('The uncoated paper page has no A–D comparison section.')
    heading = COPY[LANG.search(woodfree_html)[1]][0][2]
    return re.sub(
        r'(<h2\b[^>]*>).*?(</h2>)',
        lambda title: f'{title[1]}{escape(heading)}{title[2]}',
        found[0], count=1, flags=re.S,
    )
