"""Publish the priority products and sample request in additional languages."""
import csv
from html import escape, unescape
import json
from pathlib import Path
import re
from shutil import copyfile

from japanese import ALTERNATE, PICKER, SCHEMA, page_slug
from localization import LocalizedPage
from seo_update import LATAM_SEARCH_REVIEW_DATE, replace_once
from unified_layout import LANGUAGE_DISMISS, language_flag

ROOT = Path(__file__).parent
DATE = LATAM_SEARCH_REVIEW_DATE
SOURCE_ROUTES = {
    "catalog": "self-adhesive-labelstock-jumbo-rolls",
    "thermal": "direct-thermal-paper",
    "coated": "semi-gloss-coated-paper",
    "woodfree": "uncoated-woodfree",
    "request": "quote-sample",
}
LOCALES = {
    "pt-PT": ("pt", "pt", "PT", "Português (Portugal)", (
        "bobines-mae-autoadesivas", "papel-termico-direto", "papel-semibrilhante",
        "papel-nao-revestido", "amostras-orcamentos",
    )),
    "ko": ("ko", "kr", "KO", "한국어", (
        "labelstock-jumbo-rolls", "direct-thermal-paper", "semi-gloss-paper",
        "uncoated-paper", "sample-request",
    )),
    "ur-PK": ("ur", "pk", "UR", "اردو (پاکستان)", (
        "labelstock-jumbo-rolls", "direct-thermal-paper", "semi-gloss-paper",
        "uncoated-paper", "sample-request",
    )),
    "it": ("it", "it", "IT", "Italiano", (
        "bobine-madri-autoadesive", "carta-termica-diretta", "carta-semilucida",
        "carta-non-patinata", "campioni-preventivi",
    )),
    "de": ("de", "de", "DE", "Deutsch", (
        "etiketten-haftmaterial-jumborollen", "thermodirektpapier", "halbglanz-haftpapier",
        "ungestrichenes-haftpapier", "muster-angebot",
    )),
}
ROUTES = {
    lang: {key: f"/{folder}/{slug}.htm" for key, slug in zip(SOURCE_ROUTES, slugs)}
    for lang, (folder, _, _, _, slugs) in LOCALES.items()
}
LANGUAGE_LABELS = {
    "es": ("es", "Español"), "en": ("us", "English"),
    "zh-Hant": ("tw", "繁體中文"), "zh-Hans": ("cn", "简体中文"),
    "ru": ("ru", "Русский"), "ja": ("jp", "日本語"),
    **{lang: (region, label) for lang, (_, region, _, label, _) in LOCALES.items()},
}
OTHER_MATERIALS = (
    ("bopp", "bopp-film", "Polypropylene (BOPP)", "jumbo-bopp.webp"),
    ("pe", "pe-film", "Polyethylene (PE)", "squeeze-detail.jpg"),
    ("pet", "pet-film", "Polyester (PET)", "jumbo-pet.webp"),
    ("color-thermal", "color-thermal-en", "Coloured direct thermal paper", "jumbo-color-thermal.webp"),
    ("color-coated", "color-coated-en", "Coloured coated paper", "jumbo-color-coated.webp"),
    ("synthetic-paper", "synthetic-paper-en", "Self-adhesive synthetic paper", "jumbo-synthetic.webp"),
    ("release-paper", "release-paper-en", "Release paper", "release-liner.webp"),
)
PRODUCT_PHOTOS = {
    "thermal": "jumbo-thermal.webp", "coated": "jumbo-coated.webp", "woodfree": "paper-roll-detail.jpg",
}


def read_copy(filename, key):
    with (ROOT / filename).open(encoding="utf-8", newline="") as data:
        rows = csv.DictReader(data, delimiter="\t")
        copy = {lang: {} for lang in rows.fieldnames if lang != key}
        for row in rows:
            if None in row or not all(row.values()):
                raise ValueError(f"Incomplete localized copy: {filename}, {row.get(key)}")
            for lang, strings in copy.items():
                strings[row[key]] = row[lang]
    return copy


def language_option(lang, href, active=None):
    region, label = LANGUAGE_LABELS[lang]
    current = ' aria-current="page"' if lang == active else ""
    return (
        f'<a href="{escape(href, quote=True)}" lang="{lang}" hreflang="{lang}" '
        f'aria-label="{escape(label, quote=True)}"{current}>{language_flag(region)}'
        f'<bdi>{escape(label)}</bdi></a>'
    )


def head_links(alternates):
    return "".join(
        f'<link rel="alternate" hreflang="{lang}" href="{escape(url, quote=True)}">'
        for lang, url in alternates.items()
    )


def add_picker_links(html, destinations):
    options = "".join(language_option(lang, href) for lang, href in destinations.items())
    return replace_once(PICKER.pattern, lambda m: m[0].replace("</div></details>", options + "</div></details>"), html)


def update_seo(html, heading, description):
    title = heading + " | RolloBase"
    html = replace_once(r"<title>[^<]*</title>", f"<title>{escape(title)}</title>", html)
    html = replace_once(r"<h1>[^<]*</h1>", f"<h1>{escape(heading)}</h1>", html)
    for attribute, value in (
        ('name="description"', description),
        ('property="og:title"', title),
        ('property="og:description"', description),
    ):
        pattern = r'<meta ' + attribute + r' content="[^"]*">'
        html = replace_once(pattern, f'<meta {attribute} content="{escape(value, quote=True)}">', html)
    return re.sub(
        r'<time datetime="\d{4}-\d{2}-\d{2}">\d{4}-\d{2}-\d{2}</time>',
        f'<time datetime="{DATE}">{DATE}</time>', html, count=1,
    )


def update_graph(html, title=None, description=None):
    def update(match):
        data = json.loads(match[2])
        for node in data.get("@graph", [data]):
            if node.get("@type") == "WebPage" and title:
                node.update(name=title, description=description, dateModified=DATE)
            if node.get("@type") == "BreadcrumbList" and title:
                node["itemListElement"][-1]["name"] = title.removesuffix(" | RolloBase")
            if node.get("@type") == "WebSite" and isinstance(node.get("inLanguage"), list):
                node["inLanguage"] = list(dict.fromkeys([*node["inLanguage"], *LOCALES]))
        return match[1] + schema_text(data) + match[3]
    return SCHEMA.sub(update, html)


def schema_text(data):
    return json.dumps(data, ensure_ascii=False).replace("</", "<\\/")


class PriorityFragment(LocalizedPage):
    """Translate the existing form and A–D table, keeping fields and values intact."""
    def handle_starttag(self, tag, attrs):
        localized = dict(attrs)
        if localized.get("data-contact"):
            localized["data-contact"] = self.translate("Sales contact") + ": +86 185 8860 0270"
        if localized.get("data-message"):
            localized["data-message"] = self.translate(localized["data-message"])
        if localized.get("title"):
            localized["title"] = self.translate(localized["title"])
        super().handle_starttag(tag, localized.items())


def localize_fragment(html, copy, path, origin, lang):
    def translate(text):
        term = text.strip()
        if term in copy:
            return text.replace(term, copy[term], 1)
        label, separator, option = term.rpartition(" · ")
        if separator and label in copy and option in ("A", "B", "C", "D"):
            return copy[label] + separator + option
        if re.fullmatch(r"[A-D](?: · [0-9/]+ g/m²)?|[0-9]+", term) or not term:
            return text
        raise ValueError(f"Missing {lang} priority translation for {term!r}")

    fragment = PriorityFragment(translate, {"quote-sample": path.lstrip("/")}, origin, lang)
    fragment.feed(html)
    fragment.close()
    return "".join(fragment.out)


def a(href, label, css="", english=False):
    style = f' class="{css}"' if css else ""
    locale = ' hreflang="en"' if english else ""
    return f'<a href="{escape(href, quote=True)}"{style}{locale}>{escape(label)}</a>'


def photo(file, alt):
    return f'<img src="/photos/{file}" alt="{escape(alt, quote=True)}" loading="lazy" decoding="async">'


def sample_url(routes, material):
    return f'{routes["request"]}?material={material}&mode=sample'


def catalog_body(routes, seo, ui):
    cards = []
    for material, file in PRODUCT_PHOTOS.items():
        title = seo[f"{material}.title"]
        target = routes[material] + ("#compare" if material == "woodfree" else "")
        sample = target if material == "woodfree" else sample_url(routes, material)
        label = ui["Compare options A–D"] if material == "woodfree" else ui["Request a sample"]
        cards.append(
            f'<article class="finder-card">{photo(file, title)}<h3>{escape(title)}</h3>'
            f'<p>{escape(seo[f"{material}.description"])}</p><div class="finder-actions">'
            f'{a(target, ui["View details"])}{a(sample, label)}</div></article>'
        )
    for material, path, name, file in OTHER_MATERIALS:
        label = ui[name]
        cards.append(
            f'<article class="finder-card">{photo(file, label)}<h3>{escape(label)}</h3>'
            f'<div class="finder-actions">{a("/" + path, ui["View details"] + " (EN)", english=True)}'
            f'{a(sample_url(routes, material), ui["Request a sample"])}</div></article>'
        )
    return f'<section class="products"><h2>{escape(ui["Product categories"])}</h2><div class="finder-cards">{"".join(cards)}</div></section>'


def priority_page(lang, key, alternates, seo, ui, templates, origin):
    routes = ROUTES[lang]
    canonical = origin + routes[key]
    name, description = seo[f"{key}.title"], seo[f"{key}.description"]
    title = name + " | RolloBase"
    alternate_options = "".join(language_option(code, href, lang) for code, href in alternates.items() if code != "x-default")
    _, region, code, full_name, _ = LOCALES[lang]
    navigation = "".join(a(routes[target], ui[label]) for target, label in (
        ("catalog", "Product catalog"), ("request", "Request a sample"),
    ))
    categories = "".join(a(routes[material], seo[f"{material}.title"]) for material in PRODUCT_PHOTOS)
    language_label = escape(f'{ui["Language"]} · {full_name}', quote=True)
    header = (
        '<header><div class="topline wrap">'
        f'{a(routes["catalog"], "◎ RolloBase", "brand")}<p>{escape(ui["Sales contact"])} '
        '<a href="tel:+8618588600270"><bdi dir="ltr">+86 185 8860 0270</bdi></a></p>'
        f'<details class="languages language-picker"><summary aria-label="{language_label}">{language_flag(region)}'
        f'<span>{code}</span><span class="language-chevron" aria-hidden="true"></span></summary>'
        f'<div class="language-options">{alternate_options}</div></details></div>'
        f'<div class="nav-band"><nav class="wrap">{navigation}</nav></div></header>'
    )
    sidebar = (
        f'<aside class="sidebar"><details class="category-menu" open><summary>{escape(ui["Product categories"])}</summary>'
        f'{a(routes["catalog"], ui["Product catalog"], "all")}<div class="category-links">{categories}</div>'
        f'{a("/" + SOURCE_ROUTES["catalog"], ui["Materials in English"], english=True)}</details></aside>'
    )
    intro = f'<h1>{escape(name)}</h1><p>{escape(description)}</p>'
    if key == "catalog":
        body = f'<section class="intro">{intro}</section>' + catalog_body(routes, seo, ui)
    elif key == "request":
        form = localize_fragment(templates["form"], ui, routes["request"], origin, lang)
        specs = (
            f'<details class="sample-specs" hidden><summary>{escape(ui["Company and optional specifications"])}</summary>'
            '<div class="fieldgrid"></div></details>'
        )
        send_link = '<a id="send-whatsapp"'
        form = form.replace(send_link, specs + send_link, 1)
        body = f'<section>{intro}{form}</section>'
    else:
        target = "#compare" if key == "woodfree" else sample_url(routes, key)
        label = ui["Compare options A–D"] if key == "woodfree" else ui["Request a sample"]
        body = (
            f'<section class="expanded-product"><div class="product-story"><div>{intro}'
            f'{a(target, label, "button")}</div>{photo(PRODUCT_PHOTOS[key], name)}</div></section>'
        )
        if key == "woodfree":
            body += localize_fragment(templates["comparison"], ui, routes["request"], origin, lang)
        body += f'<section><h2>{escape(ui["Construction and trial"])}</h2><p>{escape(ui[f"{key}.trial"])}</p></section>'

    graph = {"@context": "https://schema.org", "@graph": [
        {"@type": "WebPage", "@id": canonical, "url": canonical, "name": title,
         "description": description, "inLanguage": lang, "dateModified": DATE,
         "isPartOf": {"@id": origin + "/#website"}},
    ]}
    direction = ' dir="rtl"' if lang == "ur-PK" else ""
    contact = localize_fragment(templates["contact"], ui, routes["request"], origin, lang)
    return (
        f'<!doctype html><html lang="{lang}"{direction}><head><meta charset="utf-8">'
        f'<meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(title)}</title>'
        f'<meta name="description" content="{escape(description, quote=True)}">'
        f'<link rel="canonical" href="{canonical}">{head_links(alternates)}'
        f'<meta property="og:type" content="website"><meta property="og:site_name" content="RolloBase">'
        f'<meta property="og:title" content="{escape(title, quote=True)}">'
        f'<meta property="og:description" content="{escape(description, quote=True)}">'
        f'<meta property="og:url" content="{canonical}"><script type="application/ld+json">{schema_text(graph)}</script>'
        '<link rel="stylesheet" href="/style.css"><link rel="stylesheet" href="/catalog-layout.css">'
        '<link rel="stylesheet" href="/unified-layout.css?v=20261128-locales">'
        '<script defer src="/buyer.js"></script></head><body class="unified-site">'
        f'{header}<div class="wrap layout unified-layout">{sidebar}<main class="site-main">{body}</main></div>'
        f'<footer><div class="wrap footer-grid"><b>RolloBase</b>{navigation}'
        '<a href="tel:+8618588600270"><bdi dir="ltr">+86 185 8860 0270</bdi></a></div></footer>'
        "<script>if(matchMedia('(max-width:760px)').matches)document.querySelector('.category-menu').open=false;</script>"
        f'{contact}{LANGUAGE_DISMISS}</body></html>'
    )


def add_priority_locales(dist, origin):
    """Keep existing URLs and add reciprocal alternates only for translated pages."""
    seo, ui = read_copy("priority-seo.tsv", "key"), read_copy("priority-ui.tsv", "source")
    original = {file: file.read_text(encoding="utf-8") for file in dist.glob("*.html")}
    templates = {
        "form": re.search(r'<form id="inquiry".*?</form>', original[dist / "quote-sample.html"], re.S)[0],
        "contact": re.search(r'<div class="contact-icons".*?</div>',
                             original[dist / "quote-sample.html"], re.S)[0],
        "comparison": re.search(r'<section id="compare".*?</section>',
                                original[dist / "uncoated-woodfree.html"], re.S)[0],
    }
    sitemap = dist / "sitemap.xml"
    xml = sitemap.read_text(encoding="utf-8")
    entries = []
    route_keys = {route: key for key, route in SOURCE_ROUTES.items()}
    for file, html in original.items():
        base_alternates = dict(ALTERNATE.findall(html))
        key = route_keys.get(page_slug(base_alternates.get("en", file.stem)))
        destinations = {lang: paths[key or "catalog"] for lang, paths in ROUTES.items()}
        html = add_picker_links(html, destinations)
        html = html.replace('unified-layout.css?v=20261128"', 'unified-layout.css?v=20261128-locales"')
        if key:
            alternates = {lang: origin + path for lang, path in destinations.items()}
            html = html.replace("</head>", head_links(alternates) + "</head>", 1)
            language = re.search(r'<html lang="([^"]+)"', html)[1]
            title, description = None, None
            if language in seo and key != "request":
                heading, description = seo[language][f"{key}.title"], seo[language][f"{key}.description"]
                html = update_seo(html, heading, description)
                title = heading + " | RolloBase"
                canonical = re.search(r'<link rel="canonical" href="([^"]+)"', html)[1]
                xml = replace_once(
                    r'(<loc>' + re.escape(unescape(canonical)) + r'</loc><lastmod>)[^<]+',
                    lambda m: m[1] + DATE, xml,
                )
            html = update_graph(html, title, description)
        file.write_text(html, encoding="utf-8")

    for lang, (folder, region, _, _, _) in LOCALES.items():
        (dist / folder).mkdir()
        copyfile(ROOT / f"flag-{region}.png", dist / "flags" / f"{region}.png")
        for key, route in ROUTES[lang].items():
            english = original[dist / (SOURCE_ROUTES[key] + ".html")]
            alternates = dict(ALTERNATE.findall(english))
            alternates.update({code: origin + paths[key] for code, paths in ROUTES.items()})
            page = priority_page(lang, key, alternates, seo[lang], ui[lang], templates, origin)
            (dist / route.lstrip("/")).write_text(page, encoding="utf-8")
            entries.append(f"<url><loc>{origin}{route}</loc><lastmod>{DATE}</lastmod></url>")
    sitemap.write_text(xml.replace("</urlset>", "".join(entries) + "</urlset>"), encoding="utf-8")
    return len(entries)
