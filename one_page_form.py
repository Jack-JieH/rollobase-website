"""Reuse the published request form on a locale's landing page."""

from html import escape, unescape
import re

from section_photos import REQUEST_PHOTO, photo_banner


REQUEST_LEAD = re.compile(
    r'<section class="brand-banner brand-banner--request[^\"]*"[^>]*>.*?'
    r'<h1>(.*?)</h1>\s*(<p\b[^>]*>.*?</p>)',
    re.S,
)
INQUIRY = re.compile(r'<form id="inquiry"[^>]*>.*?</form>', re.S)
REQUEST_STEPS = re.compile(r'<p class="request-steps"[^>]*>.*?</p>', re.S)
CONTACT_PANEL = re.compile(r'<aside class="contact-panel"[^>]*>.*?</aside>', re.S)
PHONE = re.compile(r'<a href="tel:[^\"]+">.*?</a>', re.S)
CONTACT_LABEL = re.compile(r'\bdata-contact="([^\":：]+)[:：]')


def request_section(request_html, request_href):
    """Return the original localized form, with landing-page heading and phone."""
    lead = REQUEST_LEAD.search(request_html)
    form = INQUIRY.search(request_html)
    if not lead or not form:
        raise ValueError(f'Missing request heading or form at {request_href}')

    steps = REQUEST_STEPS.search(request_html)
    steps_markup = steps[0] if steps else ''
    contact = CONTACT_PANEL.search(request_html)
    if contact:
        contact_markup = contact[0].replace('<h2>', '<h3>', 1).replace('</h2>', '</h3>', 1)
    else:
        phone = PHONE.search(request_html)
        label = CONTACT_LABEL.search(form[0])
        if not phone or not label:
            raise ValueError(f'Missing localized sales phone at {request_href}')
        button = phone[0].replace('<a ', '<a class="button" ', 1)
        contact_markup = f'<aside class="contact-panel"><h3>{escape(unescape(label[1]).strip())}</h3>{button}</aside>'

    heading = f'<h2 id="one-request-title" tabindex="-1">{lead[1]}</h2>{lead[2]}'
    banner = photo_banner('request', heading, REQUEST_PHOTO, lazy=True)
    return (
        '<section id="one-request" class="one-section one-request" aria-labelledby="one-request-title" '
        f'data-request-path="{escape(request_href, quote=True)}">{banner}<div class="wrap">'
        '<div class="one-request-grid">'
        f'<div class="one-request-fields">{steps_markup}{form[0]}</div>{contact_markup}</div></div></section>'
    )
