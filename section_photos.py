"""Shared background photographs for localized section headings."""

ROLLS_PHOTO = ('catalog-jumbo-rolls.webp', 1920, 640)
FACTORY_PHOTO = ('factory-entrance.webp', 1200, 800)
COATER_PHOTO = ('roll-to-roll-coater-photo.webp', 794, 348)
NEWS_PHOTO = ('news-barcode-quiet-zone.webp', 1000, 560)
REQUEST_PHOTO = ('jumbo-thermal.webp', 880, 660)
SOLUTION_PHOTO = ('color-bottles.jpg', 900, 1350)


def banner_intro(content, photo=None, *, lazy=False):
    media = ''
    if photo:
        file, width, height = photo
        loading = ' loading="lazy"' if lazy else ''
        media = (
            '<figure class="section-banner-backdrop">'
            f'<img src="/photos/{file}" width="{width}" height="{height}" alt=""{loading} decoding="async">'
            '</figure>'
        )
    return (
        '<div class="section-intro wrap">'
        f'<div class="section-intro-copy">{content}</div>{media}</div>'
    )


def photo_banner(kind, content, photo, *, lazy=False):
    intro = banner_intro(content, photo, lazy=lazy)
    return f'<div class="brand-banner brand-banner--{kind} brand-banner--section">{intro}</div>'
