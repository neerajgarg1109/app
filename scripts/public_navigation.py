"""Shared public menu for generated pages, sourced from the app's menu data."""
import html
import json
from pathlib import Path
from urllib.parse import urlparse
from public_brand import render_brand

ROOT = Path(__file__).resolve().parents[1]
ITEMS = json.loads((ROOT / 'frontend/src/data/mainNavigation.json').read_text())
STATIC_DESTINATIONS = {'/cards': '/catalog/', '/cards?mode=compare': '/compare/', '/calculator': '/calculator/', '/updates': '/guides/new-credit-cards/', '/restricted-cards': '/guides/invite-only-credit-cards/'}
CSS = (ROOT / 'frontend/src/components/CustomerNav.css').read_text()

SEARCH_ICON = '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 5 5"/></svg>'
MENU_ICON = '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M3 6h18M3 12h18M3 18h18"/></svg>'


def render_menu_toggle():
    return f'<button type="button" class="header-menu-toggle" data-public-menu hidden aria-label="Main menu" aria-expanded="false" aria-controls="site-main-navigation">{MENU_ICON}</button>'


def render_search(origin):
    origin = html.escape(origin, quote=True)
    return f'''<div class="header-search" data-public-search data-card-search-index="{origin}/card-search-index.json">
<button type="button" class="header-search-toggle" aria-label="Search cards and issuers" aria-expanded="false" aria-controls="header-search-field">{SEARCH_ICON}</button>
<form id="header-search-field" class="header-search-field" role="search">{SEARCH_ICON}
<input id="nav-card-query" type="search" aria-label="Search cards or issuers" placeholder="Search cards or issuers" autocomplete="off" aria-controls="nav-card-search" aria-expanded="false"></form>
<div class="nav-search-panel" id="nav-card-search" hidden>
<p class="nav-search-status" role="status">Enter a card or issuer name.</p>
<div class="nav-search-results"></div>
<button type="button" class="nav-search-retry" hidden>Retry search</button>
<p class="nav-search-browse"><a href="{origin}/catalog/#card-list">Browse all cards</a> · <a href="{origin}/catalog/#issuers">Browse issuers</a></p>
</div>
<a class="header-search-fallback" href="{origin}/catalog/">Browse cards</a></div>'''


def render_header(origin, action='', section=None):
    return f'<header class="public-site-header">{render_brand(origin, section)}{render_search(origin)}{render_menu_toggle()}{action}</header>'


def render_navigation(origin, canonical, journal=False):
    path = urlparse(canonical).path
    active = (
        '/quiz/' if path.startswith('/quiz') else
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
        home_class = ' class="nav-home-link"' if target == '/' else ''
        links.append(f'<a href="{html.escape(url, quote=True)}"{home_class}{current}>{html.escape(item["label"])}</a>')
    modifier = ' journal-main-navigation' if journal else ''
    return f'''<nav id="site-main-navigation" class="main-navigation{modifier}" aria-label="Main navigation" data-public-navigation><div class="main-navigation-links">
{"".join(links[:6])}
<button hidden type="button" class="nav-toggle" aria-label="More tools and guides" aria-expanded="false" aria-controls="nav-tools">More</button>
<div class="nav-more-links" id="nav-tools">{"".join(links[6:])}</div>
</div></nav>'''


def directory_controls(label, placeholder, sortable=False):
    sorting = """<label>Sort by<select>
<option value="">Default order</option><option value="fee">Annual fee, low to high</option>
<option value="name">Card name, A–Z</option></select></label>""" if sortable else ''
    return f"""<div class="directory-controls" hidden>
<div class="directory-fields"><label>{html.escape(label)}<input type="search" placeholder="{html.escape(placeholder, quote=True)}"></label>{sorting}</div>
<div class="directory-info"><span role="status"></span><button type="button">Reset</button></div>
<p class="directory-empty" hidden>No matches. Try a shorter name or reset the search.</p></div>"""
