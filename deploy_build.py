"""Build the multilingual site using the URL assigned by its host."""
import os
import json
from pathlib import Path
import runpy
from shutil import copyfile, rmtree
from urllib.parse import urlsplit
from zipfile import ZipFile

origin = os.environ.get('SITE_ORIGIN') or os.environ.get('RENDER_EXTERNAL_URL')
if not origin:
    raise SystemExit('Set SITE_ORIGIN or build inside Render with RENDER_EXTERNAL_URL.')
parts = urlsplit(origin)
if parts.scheme != 'https' or not parts.netloc or parts.path not in ('','/') or parts.query or parts.fragment or parts.username:
    raise SystemExit('The site origin must be an HTTPS origin without a path or credentials.')
os.environ['SITE_ORIGIN'] = origin.rstrip('/')
root = Path(__file__).parent
dist = root/'dist'
# dist contains generated files only. Start clean so renamed and removed pages
# cannot survive a rebuild, shadowing a permanent redirect.
if dist.exists():
    rmtree(dist)
dist.mkdir()
photos = json.loads((root/'site-photos.json').read_text(encoding='utf-8'))['photos']
photo_files = {'photos/' + photo['file'] for key, photo in photos.items() if key != 'pack'}
(dist/'photos').mkdir(exist_ok=True)
with ZipFile(root/'site-assets.zip') as assets:
    expected = {'style.css','hero-rolls.webp'} | photo_files
    if set(assets.namelist()) != expected:
        raise SystemExit('The site asset bundle does not match the expected files.')
    for name in expected:
        (dist/name).write_bytes(assets.read(name))
(dist/'labelstock.webp').unlink(missing_ok=True)
copyfile(root/'buyer.js', dist/'buyer.js')
runpy.run_path(str(root/'build.py'),run_name='__main__')
if os.environ['SITE_ORIGIN'] == 'https://rollobase-materials.onrender.com':
    # Google Search Console checks this public tag on the canonical homepage.
    homepage = dist/'index.html'
    verification = '<meta name="google-site-verification" content="BxAOcnRNOY8abPEE5USKcO1PO-CD7UU5JoSyb8Jwb-I">'
    homepage.write_text(homepage.read_text(encoding='utf-8').replace('</head>', verification + '</head>', 1), encoding='utf-8')
from catalog_expansion import apply
apply(dist, os.environ['SITE_ORIGIN'])
from catalog_layout import apply_catalog_layout
apply_catalog_layout(dist)
from news import apply_news
apply_news(dist, os.environ['SITE_ORIGIN'])
from unified_layout import apply_unified_layout
apply_unified_layout(dist)
from professional_update import apply_professional_update
apply_professional_update(dist)
from japanese import add_japanese
add_japanese(dist, os.environ['SITE_ORIGIN'])
from priority_locales import add_priority_locales
priority_count = add_priority_locales(dist, os.environ['SITE_ORIGIN'])
from publish_paths import publish_pages
page_count = publish_pages(dist, os.environ['SITE_ORIGIN']) + priority_count
from portuguese import add_portuguese
page_count += add_portuguese(dist, os.environ['SITE_ORIGIN'])
from search_discovery import apply_search_discovery, update_buyer_page_dates
apply_search_discovery(dist, os.environ['SITE_ORIGIN'])
from news_library import apply_news_library
page_count += apply_news_library(dist, os.environ['SITE_ORIGIN'])
from brand_layout import apply_brand_layout
apply_brand_layout(dist)
from material_solution_pages import add_solution_pages
page_count += add_solution_pages(dist, os.environ['SITE_ORIGIN'])
from company_featured import add_company_featured
add_company_featured(dist)
from public_content import clean_public_content, publish_image_licenses
clean_public_content(dist, os.environ['SITE_ORIGIN'])
from label_selection import add_label_selection, add_mobile_sample_actions
add_label_selection(dist)
from one_page import add_one_page
add_one_page(dist)
add_mobile_sample_actions(dist)
update_buyer_page_dates(dist, os.environ['SITE_ORIGIN'])
page_count += publish_image_licenses(dist)
from roll_catalog import publish
page_count += publish(dist, os.environ["SITE_ORIGIN"])
# Apply the shared theme after all localized styles, including guide and credit pages.
copyfile(root/'light-layout.css', dist/'light-layout.css')
theme = '<link rel="stylesheet" href="/light-layout.css?v=3">'
for page in dist.rglob('*.htm'):
    markup = page.read_text(encoding='utf-8')
    if '<main' in markup:
        page.write_text(markup.replace('</head>', theme + '</head>', 1), encoding='utf-8')

print('Built', page_count, 'pages for', os.environ['SITE_ORIGIN'])
