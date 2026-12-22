"""Shared public menu for generated pages, sourced from the app's menu data."""
import html
import json
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
ITEMS = json.loads((ROOT / 'frontend/src/data/mainNavigation.json').read_text())
STATIC_DESTINATIONS = {'/cards': '/catalog/', '/cards?mode=compare': '/compare/', '/calculator': '/calculator/', '/updates': '/guides/new-credit-cards/', '/restricted-cards': '/guides/invite-only-credit-cards/'}
CSS = (ROOT / 'frontend/src/components/CustomerNav.css').read_text()


def render_navigation(origin, canonical, journal=False):
    path = urlparse(canonical).path
    active = (
        '/mcc-checker/' if path.startswith('/mcc-checker') else
        '/wallet-picker/' if path.startswith('/wallet-picker') else
        '/lounge-checker/' if path.startswith('/lounge-checker') else
        '/guides/' if path.startswith(('/guides', '/updates', '/restricted-cards')) else
        '/compare/' if path.startswith('/compare') else
        '/reward-calculator/' if path.startswith('/reward-calculator') else
        '/calculator/' if path.startswith('/calculator') else
        '/lounges/' if path.startswith('/lounges') else
        '/catalog/' if path.startswith(('/cards', '/catalog', '/issuers', '/categories')) else '/'
    )
    links = []
    for item in ITEMS:
        target = item.get('to') or item['href']
        url = origin + ('/' if target == '/' else '/#' + target) if item.get('to') else origin + target
        if target in STATIC_DESTINATIONS:
            url = origin + STATIC_DESTINATIONS[target]
        current = ' aria-current="page"' if target == active else ''
        links.append(f'<a href="{html.escape(url, quote=True)}"{current}>{html.escape(item["label"])}</a>')
    modifier = ' journal-main-navigation' if journal else ''
    return f'''<nav class="main-navigation{modifier}" aria-label="Main navigation"><div class="main-navigation-links">
{"".join(links[:3])}
<button hidden type="button" class="nav-toggle" aria-label="More tools and guides" aria-expanded="false" aria-controls="nav-tools">More</button>
<div class="nav-more-links" id="nav-tools">{"".join(links[3:])}</div></div></nav>'''


def directory_controls(label, placeholder, sortable=False):
    sorting = """<label>Sort by<select>
<option value="">Default order</option><option value="fee">Annual fee, low to high</option>
<option value="name">Card name, A–Z</option></select></label>""" if sortable else ''
    return f"""<div class="directory-controls" hidden>
<div class="directory-fields"><label>{html.escape(label)}<input type="search" placeholder="{html.escape(placeholder, quote=True)}"></label>{sorting}</div>
<div class="directory-info"><span role="status"></span><button type="button">Reset</button></div>
<p class="directory-empty" hidden>No matches. Try a shorter name or reset the search.</p></div>"""
