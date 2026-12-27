"""Shared public menu for generated pages, sourced from the app's menu data."""
import hashlib
import html
import json
from pathlib import Path
from urllib.parse import urlparse
from public_brand import render_brand

ROOT = Path(__file__).resolve().parents[1]
ITEMS = json.loads((ROOT / 'frontend/src/data/mainNavigation.json').read_text())
MENUS = json.loads((ROOT / 'frontend/src/data/navigationMenus.json').read_text())
STATIC_DESTINATIONS = {'/cards': '/catalog/', '/cards?mode=compare': '/compare/', '/calculator': '/calculator/', '/updates': '/guides/new-credit-cards/', '/restricted-cards': '/guides/invite-only-credit-cards/'}
CSS = (ROOT / 'frontend/src/components/CustomerNav.css').read_text()

_ASSET_FILES = {
    'public-ui.css': ROOT / 'scripts/templates/public-ui.css',
    'public-ui.js': ROOT / 'scripts/templates/public-ui.js',
    'card-navigation-search.js': ROOT / 'frontend/src/utils/cardNavigationSearch.js',
}


def asset_url(origin, name):
    path = _ASSET_FILES[name]
    digest = hashlib.sha256(path.read_bytes()).hexdigest()[:10]
    return f'{origin}/{name}?v={digest}'


def render_public_assets(origin):
    return (
        f'<link rel="stylesheet" href="{html.escape(asset_url(origin, "public-ui.css"), quote=True)}">'
        f'<script defer src="{html.escape(asset_url(origin, "card-navigation-search.js"), quote=True)}"></script>'
        f'<script defer src="{html.escape(asset_url(origin, "public-ui.js"), quote=True)}"></script>'
    )


SEARCH_ICON = '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 5 5"/></svg>'
MENU_ICON = '<svg class="icon-menu" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M4 9h16M4 15h16"/></svg><svg class="icon-close" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M6 6l12 12M18 6 6 18"/></svg>'


def _abs(origin, href):
    return origin + href if href.startswith('/') else href


def _active_key(canonical):
    path = urlparse(canonical).path
    if path.startswith('/quiz'):
        return '/quiz/'
    if path.startswith('/compare'):
        return '/compare/'
    if path.startswith(('/calculator', '/reward-calculator', '/mcc-checker', '/wallet-picker', '/lounge-checker')):
        return '/calculator/'
    if path.startswith('/lounges'):
        return '/lounges/'
    if path.startswith(('/guides', '/updates', '/restricted-cards')):
        return '/guides/'
    if path.startswith(('/cards', '/catalog', '/issuers', '/categories')):
        return '/catalog/'
    return None


def render_menu_toggle():
    return f'<button type="button" class="header-menu-toggle" data-public-menu hidden aria-label="Main menu" aria-expanded="false" aria-controls="site-main-navigation">{MENU_ICON}</button>'


def render_search(origin):
    esc_origin = html.escape(origin, quote=True)
    quick_links = ''.join(
        f'<li><a href="{html.escape(_abs(origin, link["href"]), quote=True)}"><span aria-hidden="true">→</span> {html.escape(link["label"])}</a></li>'
        for link in MENUS.get('searchQuickLinks', [])
    )
    return f'''<div class="header-search" data-public-search data-card-search-index="{esc_origin}/card-search-index.json">
<button type="button" class="header-search-toggle" aria-label="Search cards and issuers" aria-expanded="false" aria-controls="nav-search-curtain">{SEARCH_ICON}</button>
<div class="nav-curtain nav-search-curtain" id="nav-search-curtain" hidden>
<div class="nav-curtain-inner nav-search-curtain-inner">
<div class="nav-search-bar">
<form id="header-search-field" class="header-search-field" role="search">{SEARCH_ICON}
<input id="nav-card-query" type="search" aria-label="Search cards or issuers" placeholder="Search cards or issuers" autocomplete="off" aria-controls="nav-card-search" aria-expanded="false"></form>
<button type="button" class="nav-curtain-close" data-search-close aria-label="Close search">×</button>
</div>
<div class="nav-search-panel" id="nav-card-search" hidden>
<p class="nav-search-status" role="status">Enter a card or issuer name.</p>
<div class="nav-search-results"></div>
<button type="button" class="nav-search-retry" hidden>Retry search</button>
<div class="nav-search-quicklinks"><p class="nav-curtain-heading">Quick Links</p><ul>{quick_links}</ul></div>
<p class="nav-search-browse"><a href="{esc_origin}/catalog/#card-list">Browse all cards</a> · <a href="{esc_origin}/catalog/#issuers">Browse issuers</a></p>
</div>
</div>
</div>
<a class="header-search-fallback" href="{esc_origin}/catalog/">Browse cards</a></div>'''


def _render_curtain(origin, key):
    columns = MENUS.get('curtains', {}).get(key, [])
    if not columns:
        return ''
    col_html = []
    for col in columns:
        tier = col.get('tier', 'secondary')
        items = ''.join(
            f'<li><a href="{html.escape(_abs(origin, link["href"]), quote=True)}"'
            + (' class="is-muted"' if link.get('muted') else '')
            + f'>{html.escape(link["label"])}</a></li>'
            for link in col['links']
        )
        col_html.append(
            f'<div class="nav-curtain-col nav-curtain-col--{html.escape(tier, quote=True)}">'
            f'<p class="nav-curtain-heading">{html.escape(col["heading"])}</p>'
            f'<ul>{items}</ul></div>'
        )
    return f'<div class="nav-curtain" id="nav-curtain-{html.escape(key, quote=True)}" data-curtain-panel="{html.escape(key, quote=True)}" hidden><div class="nav-curtain-inner">{"".join(col_html)}</div></div>'


def render_quiz_cta(origin):
    cta = MENUS['cta']
    return f'<a class="nav-quiz-cta" href="{html.escape(_abs(origin, cta["href"]), quote=True)}">{html.escape(cta["label"])}</a>'


def render_navigation(origin, canonical, journal=False):
    del journal
    active = _active_key(canonical)
    parts = []
    for item in MENUS['topItems']:
        href = _abs(origin, item['href'])
        current = ' aria-current="page"' if item['href'] == active else ''
        curtain = item.get('curtain')
        if curtain:
            parts.append(
                f'<div class="nav-item" data-nav-group="{html.escape(curtain, quote=True)}">'
                f'<a href="{html.escape(href, quote=True)}" class="nav-top-link" data-curtain-trigger="{html.escape(curtain, quote=True)}" aria-expanded="false" aria-controls="nav-curtain-{html.escape(curtain, quote=True)}"{current}>'
                f'{html.escape(item["label"])}<span class="nav-chevron" aria-hidden="true">›</span></a>'
                f'{_render_curtain(origin, curtain)}</div>'
            )
        else:
            parts.append(
                f'<a href="{html.escape(href, quote=True)}" class="nav-top-link"{current}>{html.escape(item["label"])}</a>'
            )
    cta = MENUS['cta']
    parts.append(
        f'<a href="{html.escape(_abs(origin, cta["href"]), quote=True)}" class="nav-top-link nav-mobile-only-cta"'
        + (' aria-current="page"' if cta['href'] == active else '')
        + f'>{html.escape(cta["label"])}</a>'
    )
    return (
        '<nav id="site-main-navigation" class="main-navigation" aria-label="Main navigation" data-public-navigation>'
        '<div class="nav-mobile-header">'
        '<button type="button" class="nav-mobile-back" data-mobile-back hidden aria-label="Back to main menu">‹ Back</button>'
        '<button type="button" class="nav-mobile-close" data-mobile-close aria-label="Close menu">×</button>'
        '</div>'
        f'<div class="main-navigation-links">{"".join(parts)}</div></nav>'
    )


def render_header(origin, action='', section=None):
    del action
    return f'<header class="public-site-header">{render_brand(origin, section)}{render_search(origin)}{render_quiz_cta(origin)}{render_menu_toggle()}</header>'


def render_topbar(origin, canonical, section=None):
    return (
        '<div class="site-topbar" data-site-topbar>'
        f'<header class="public-site-header">{render_brand(origin, section)}{render_search(origin)}{render_quiz_cta(origin)}{render_menu_toggle()}{render_navigation(origin, canonical)}</header>'
        '</div>'
        '<div class="nav-backdrop" data-nav-backdrop hidden></div>'
    )


def directory_controls(label, placeholder, sortable=False):
    sorting = """<label>Sort by<select>
<option value="">Default order</option><option value="fee">Annual fee, low to high</option>
<option value="name">Card name, A–Z</option></select></label>""" if sortable else ''
    return f"""<div class="directory-controls" hidden>
<div class="directory-fields"><label>{html.escape(label)}<input type="search" placeholder="{html.escape(placeholder, quote=True)}"></label>{sorting}</div>
<div class="directory-info"><span role="status"></span><button type="button">Reset</button></div>
<p class="directory-empty" hidden>No matches. Try a shorter name or reset the search.</p></div>"""
