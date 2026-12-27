"""The same footer content and styles used by the React app."""
import html
import json
import os
from datetime import datetime
from pathlib import Path
from public_brand import brand_mark_svg

ROOT = Path(__file__).resolve().parents[1]
CONTENT = json.loads((ROOT / 'frontend/src/data/footerContent.json').read_text())
CSS = (ROOT / 'frontend/src/components/CustomerFooter.css').read_text()


def destination(origin, url):
    if url.startswith('https://'):
        return url
    static = {'/quiz': '/quiz/', '/quiz/': '/quiz/', '/cards': '/catalog/', '/cards?mode=compare': '/compare/', '/calculator': '/calculator/', '/reward-calculator': '/reward-calculator/', '/reward-calculator/': '/reward-calculator/', '/mcc-checker': '/mcc-checker/', '/wallet-picker': '/wallet-picker/', '/wallet-optimizer': '/wallet-picker/', '/lounge-checker': '/lounge-checker/', '/lounge-checker/': '/lounge-checker/', '/alerts': '/alerts/', '/help/issuers': '/help/issuers/', '/updates': '/guides/new-credit-cards/', '/restricted-cards': '/guides/invite-only-credit-cards/'}
    if url in static:
        return origin + static[url]
    spa = any(url.startswith(path) for path in ('/alerts', '/help/issuers'))
    return origin + ('/#' + url if spa else url)


def render_footer(origin):
    groups = []
    for index, group in enumerate(CONTENT['groups']):
        links = ''.join(f'<li><a href="{html.escape(destination(origin, link["url"]), quote=True)}">{html.escape(link["label"])}</a></li>' for link in group['links'])
        groups.append(f'<section aria-labelledby="footer-group-{index}"><h2 id="footer-group-{index}">{html.escape(group["title"])}</h2><ul>{links}</ul></section>')
    endpoint = os.environ.get('CARDIQ_SITE_CONTENT_API_URL', 'https://api.findmybest.cards/api/site-content')
    return f'''<section class="editorial-transparency" aria-label="Editorial and financial transparency"><h2>{html.escape(CONTENT['transparency']['heading'])}</h2><p>{html.escape(CONTENT['transparency']['body'])}</p></section><footer class="customer-footer" aria-label="Site footer" data-content-url="{html.escape(endpoint, quote=True)}" data-public-origin="{html.escape(origin, quote=True)}"><div class="customer-footer-inner"><div class="customer-footer-grid"><div class="customer-footer-about"><a href="{origin}/" class="customer-footer-brand" aria-label="FindMyBest.cards home"><span class="customer-footer-mark" aria-hidden="true">{brand_mark_svg("fmb-ftr-grad")}</span><span>FindMyBest<span class="customer-footer-iq">.cards</span></span></a><p>{html.escape(CONTENT['description'])}</p></div>{''.join(groups)}</div><div class="customer-footer-notice">© {datetime.now().year} FindMyBest.cards. {html.escape(CONTENT['notice'])}</div><div class="footer-contact-note"><p>Found an outdated fee or reward cap? For editorial feedback, corrections, or affiliate network correspondence, reach out to our editorial team at <a href="mailto:hi@findmybest.cards">hi@findmybest.cards</a>.</p></div></div></footer><script src="{origin}/public-footer.js" defer></script>'''
