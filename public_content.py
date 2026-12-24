"""Remove research references while preserving required equipment photo credit."""

from html import escape, unescape
from pathlib import Path
import re
from shutil import copyfile
from urllib.parse import urlsplit


PHOTOS = {
    '/hero-rolls.webp': ('/photos/jumbo-color-thermal.webp', 880, 660),
    '/photos/press-detail.jpg': ('/photos/label-applicator.webp', 880, 660),
    '/photos/use-parcel.jpg': ('/photos/jumbo-thermal.webp', 880, 660),
    # Tara Winstead, Pexels License (no attribution required).
    # https://www.pexels.com/photo/a-plastic-tube-squeezable-bottle-with-flip-top-cap-6690250/
    '/photos/squeeze-detail.jpg': ('/photos/squeezable-bottles.jpg', 900, 600),
}
PHOTO_ALT = {
    'es-419': ('Bobinas de papel térmico de colores', 'Etiquetadora de mesa', 'Bobina de papel térmico directo', 'Envases plásticos flexibles'),
    'en': ('Coloured direct thermal paper rolls', 'Tabletop label applicator', 'Direct thermal paper jumbo roll', 'Squeezable plastic bottles'),
    'zh-Hant': ('彩色熱感紙母卷', '桌上型貼標機', '直熱感紙母卷', '可擠壓塑膠瓶'),
    'zh-Hans': ('彩色热敏纸母卷', '台式贴标机', '直热敏纸母卷', '可挤压塑料瓶'),
    'ru': ('Рулоны цветной термобумаги', 'Настольный аппликатор этикеток', 'Рулон термобумаги для прямой печати', 'Сжимаемые пластиковые флаконы'),
    'ja': ('カラー感熱紙の原反', '卓上ラベル貼付機', 'ダイレクト感熱紙の原反', '押し出して使うプラスチック容器'),
    'pt-PT': ('Bobines de papel térmico colorido', 'Etiquetadora de bancada', 'Bobine-mãe de papel térmico direto', 'Frascos de plástico flexíveis'),
    'ko': ('컬러 감열지 원단 롤', '탁상형 라벨 부착기', '직접 감열지 점보롤', '눌러 쓰는 플라스틱 용기'),
    'ur-PK': ('رنگین حرارتی کاغذ کے رول', 'میز پر رکھی جانے والی لیبل مشین', 'براہ راست حرارتی کاغذ کا جمبو رول', 'دب جانے والی پلاسٹک کی بوتلیں'),
    'it': ('Bobine di carta termica colorata', 'Applicatore di etichette da banco', 'Bobina madre di carta termica diretta', 'Flaconi di plastica comprimibili'),
    'de': ('Rollen aus farbigem Thermopapier', 'Tischgerät zum Etikettieren', 'Jumborolle aus Thermodirektpapier', 'Flexible Kunststoffflaschen'),
}
AUDIENCE = (
    ('impresores de etiquetas, convertidores y distribuidores de materiales', 'impresores y convertidores de etiquetas'),
    ('impresores, convertidores y distribuidores', 'impresores y convertidores'),
    ('convertidores y distribuidores.', 'convertidores.'),
    (' y si actúa como fabricante o distribuidor', ''),
    ('label printers, converters and material distributors', 'label printers and converters'),
    ('printers, converters and distributors', 'printers and converters'),
    ('label converters and distributors.', 'label converters.'),
    (', payment beneficiary and manufacturer/distributor role', ' and payment beneficiary'),
    ('impressores de etiquetas, transformadores e distribuidores', 'impressores e transformadores de etiquetas'),
    ('impressores, transformadores e distribuidores', 'impressores e transformadores'),
    ('transformadores e distribuidores.', 'transformadores.'),
    (' e se o fornecedor é fabricante ou distribuidor', ''),
    ('標籤印刷廠、加工廠與材料經銷商', '標籤印刷廠與加工廠'),
    ('標籤印刷廠、加工廠與經銷商', '標籤印刷廠與加工廠'),
    ('標籤加工廠與經銷商', '標籤加工廠'),
    ('、加工廠及經銷商', '與加工廠'),
    ('及製造商／經銷商角色', ''),
    ('标签印刷厂、加工厂和材料经销商', '标签印刷厂与加工厂'),
    ('标签印刷厂、加工厂和经销商', '标签印刷厂与加工厂'),
    ('标签印刷厂、加工厂与经销商', '标签印刷厂与加工厂'),
    ('标签加工厂与经销商', '标签加工厂'),
    ('、加工厂及经销商', '与加工厂'),
    ('及制造商／经销商角色', ''),
    ('типографий, изготовителей этикеток и дистрибьюторов материалов', 'типографий и изготовителей этикеток'),
    ('типографий, переработчиков и дистрибьюторов', 'типографий и переработчиков'),
    ('производителей и дистрибьюторов этикеток', 'производителей этикеток'),
    ('типографиям, переработчикам и дистрибьюторам', 'типографиям и переработчикам'),
    ('ラベル印刷会社、加工会社、材料販売会社向け', 'ラベル印刷会社と加工会社向け'),
    ('印刷会社・加工会社・材料販売会社向け', '印刷会社・加工会社向け'),
)

FLAGS = re.I | re.S
ANCHOR = re.compile(r'<a\b[^>]*\bhref="([^"]+)"[^>]*>.*?</a>', FLAGS)
EXTERNAL_REFERENCE = re.compile(
    r'(?P<photo_credit><p class="wrap coater-photo-credit">.*?</p>)|\s*(?:·\s*)?' + ANCHOR.pattern,
    FLAGS,
)
REFERENCE_LIST = re.compile(r'(<h2>[^<]*</h2>\s*)?(<ul class="news-links">.*?</ul>)', FLAGS)
REFERENCE_BLOCK = re.compile(
    r'<div class="source-note">.*?</div>|<p class="(?:refs|technical-reference)">.*?</p>', FLAGS
)
FIGURE = re.compile(r'<figure\b[^>]*>.*?</figure>', FLAGS)
IMG = re.compile(r'<img\b[^>]*\bsrc="([^"]+)"[^>]*>', FLAGS)
CAPTION = re.compile(r'<figcaption\b[^>]*>.*?</figcaption>', FLAGS)
BODY = re.compile(r'(<body\b[^>]*>)(.*?)(</body>)', FLAGS)
LANGUAGE = re.compile(r'<html\b[^>]*\blang="([^"]+)"', FLAGS)


def external_reference(href, origin_host):
    url = urlsplit(unescape(href))
    return url.scheme in ('http', 'https', '') and url.hostname not in (None, origin_host, 'wa.me')


def remove_references(body, origin_host):
    def ref_list(match):
        links = ANCHOR.findall(match[2])
        return '' if links and all(external_reference(link, origin_host) for link in links) else match[0]

    body = REFERENCE_LIST.sub(ref_list, body)
    body = REFERENCE_BLOCK.sub('', body)
    return EXTERNAL_REFERENCE.sub(
        lambda match: match[0] if match['photo_credit'] or not external_reference(match[2], origin_host) else '',
        body,
    )


def update_photos(body, locale):
    alt_by_src = dict(zip(PHOTOS, PHOTO_ALT[locale]))

    def image(match):
        src = match[1]
        if src not in PHOTOS:
            return match[0]
        replacement, width, height = PHOTOS[src]
        img = re.sub(r'\s+(?:src|width|height|alt)="[^"]*"', '', match[0])
        return f'{img[:-1]} src="{replacement}" width="{width}" height="{height}" alt="{escape(alt_by_src[src], quote=True)}">'

    def figure(match):
        img = IMG.search(match[0])
        if not img or img[1] not in PHOTOS:
            return match[0]
        # These intro figures carried a license-only caption for the old file.
        caption = '' if 'class="section-intro-media' in match[0] else f'<figcaption>{escape(alt_by_src[img[1]])}</figcaption>'
        return CAPTION.sub(lambda _: caption, match[0])

    return IMG.sub(image, FIGURE.sub(figure, body))


def clean_public_content(dist, origin):
    origin_host = urlsplit(origin).hostname
    copyfile(Path(__file__).with_name('squeezable-bottles.jpg'), dist / 'photos' / 'squeezable-bottles.jpg')
    for path in (*dist.rglob('*.htm'), *dist.rglob('*.html')):
        raw = path.read_text(encoding='utf-8')
        lang = LANGUAGE.search(raw)
        if not lang or not BODY.search(raw):
            continue
        page = BODY.sub(lambda m: m[1] + remove_references(update_photos(m[2], lang[1]), origin_host) + m[3],
                        raw, count=1)
        for before, after in AUDIENCE:
            page = page.replace(before, after)
        if page != raw:
            path.write_text(page, encoding='utf-8')
    for path in dist.rglob('*.css'):
        raw = path.read_text(encoding='utf-8')
        css = raw
        for old, (new, _, _) in PHOTOS.items():
            css = css.replace(old, new)
        if css != raw:
            path.write_text(css, encoding='utf-8')
    for name in PHOTOS:
        (dist / name.lstrip('/')).unlink(missing_ok=True)


IMAGE_LICENSE_LABELS = {
    'es-419': 'Licencias de imágenes', 'en': 'Image licensing', 'zh-Hant': '圖片授權',
    'zh-Hans': '图片授权', 'ru': 'Лицензии на изображения', 'ja': '画像のライセンス',
    'pt-PT': 'Licenças das imagens', 'ko': '이미지 라이선스', 'ur-PK': 'تصاویر کے لائسنس',
    'it': 'Licenze delle immagini', 'de': 'Bildlizenzen',
}
PHOTO_NOTICE = re.compile(r'<p class="wrap (?:coater|rolls)-photo-credit">(.*?)</p>', re.S)


def publish_image_licenses(dist):
    """Move credits from the finished localized footers to linked license pages."""
    directory = dist / 'image-licenses'
    directory.mkdir(exist_ok=True)
    entries = {}
    for page in dist.rglob('*.htm'):
        html = page.read_text(encoding='utf-8')
        footer = re.search(r'<footer\b[^>]*>.*?</footer>', html, re.S)
        if not footer:
            continue
        notices = PHOTO_NOTICE.findall(footer[0])
        if not notices:
            continue
        lang = LANGUAGE.search(html)[1]
        entries.setdefault(lang, {}).update(dict.fromkeys(notices))
        label = escape(IMAGE_LICENSE_LABELS[lang], quote=True)
        link = (
            f'<a class="image-license-link" href="/image-licenses/{lang}.htm" '
            f'aria-label="{label}" title="{label}">'
            '<svg aria-hidden="true" width="17" height="17" viewBox="0 0 24 24" '
            'fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round">'
            '<circle cx="12" cy="12" r="9"/><path d="M12 11v5m0-9v.5"/></svg></a>'
        )
        updated = PHOTO_NOTICE.sub('', footer[0]).replace('</footer>', link + '</footer>', 1)
        page.write_text(html[:footer.start()] + updated + html[footer.end():], encoding='utf-8')

    for lang, notices in entries.items():
        label = IMAGE_LICENSE_LABELS[lang]
        direction = 'rtl' if lang == 'ur-PK' else 'ltr'
        items = ''.join(f'<li>{item}</li>' for item in notices)
        html = (
            f'<!doctype html><html lang="{lang}" dir="{direction}"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{label} | RolloBase</title><meta name="robots" content="noindex,follow">'
            '<style>body{font:1rem/1.65 system-ui,sans-serif;color:#183552;margin:0}'
            'main{max-width:56rem;margin:auto;padding:clamp(1.2rem,5vw,4rem)}'
            'h1{line-height:1.2}li{margin-block:1rem}a{color:#205891}</style></head>'
            f'<body><main><h1>{label}</h1><ul>{items}</ul></main></body></html>'
        )
        (directory / f'{lang}.htm').write_text(html, encoding='utf-8')
    return len(entries)
