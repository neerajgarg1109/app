"""Render shared minimal homepage copy before the React application loads."""
import json
from html import escape
from pathlib import Path
from urllib.parse import quote
from financial_copy import time_tag
from public_footer import render_footer, CSS
from public_navigation import render_navigation, render_header, CSS as NAV_CSS
from public_brand import CSS as BRAND_CSS

ROOT = Path(__file__).resolve().parents[1]
COPY = json.loads((ROOT / 'frontend/src/data/homeCopy.json').read_text())
NEWS = json.loads((ROOT / 'frontend/src/data/cardNews.json').read_text())
HOME_CSS = (ROOT / 'frontend/src/components/Landing.css').read_text()


def _recent_news(statuses, limit=2):
    items = [item for item in NEWS if item.get('active') and item.get('status') in statuses]
    items.sort(key=lambda item: item.get('verifiedOn') or '', reverse=True)
    return items[:limit]


def _render_news_panel(panel_id, title, subtitle, items, origin):
    if not items:
        return ''
    esc = escape
    rows = ''.join(
        f'<li class="hm-news-item">'
        f'<a href="{origin}/guides/news/{quote(item["id"])}/">{esc(item.get("headline") or item.get("cardName", ""))}</a>'
        f'<div class="hm-news-meta"><span>{esc(item.get("statusLabel", ""))}</span>'
        + (f'<span>Checked {time_tag(item["verifiedOn"])}</span>' if item.get('verifiedOn') else '')
        + '</div></li>'
        for item in items
    )
    return (
        f'<div class="hm-news-panel" aria-labelledby="{panel_id}">'
        f'<h3 id="{panel_id}">{esc(title)}</h3>'
        f'<p class="hm-news-sub">{esc(subtitle)}</p>'
        f'<ul class="hm-news-list">{rows}</ul></div>'
    )


def render_homepage_copy(cards, origin, discovery_html=''):
    del cards  # Kept for backwards compatibility with callers.
    esc = escape
    tiles = ''.join(
        f'<a class="hm-tile" href="{origin}{esc(item["href"])}">'
        f'<b>{esc(item["title"])}</b>'
        f'<span>{esc(item["text"])}</span>'
        f'<em>{esc(item["cta"])} ›</em>'
        f'</a>'
        for item in COPY['categories']
    )
    tools = ''.join(
        f'<a class="hm-tool" href="{origin}{esc(item["href"])}">'
        f'<b>{esc(item["title"])}</b>'
        f'<span>{esc(item["text"])}</span>'
        f'</a>'
        for item in COPY['tools']
    )
    comparisons = ''.join(
        f'<a href="{origin}{esc(item["href"])}">{esc(item["label"])}</a>'
        for item in COPY['comparisons']
    )
    methodology_links = ''.join(
        f'<a href="{origin}{esc(item["href"])}">{esc(item["label"])} ›</a>'
        for item in COPY['methodologyLinks']
    )
    launches_panel = _render_news_panel(
        'home-launches-title', 'New launches', 'Recently announced Indian cards.',
        _recent_news({'announcement'}, 2), origin,
    )
    updates_panel = _render_news_panel(
        'home-updates-title', 'News & rule updates', 'Fee hikes, reward shifts and devaluations.',
        _recent_news({'effective', 'upcoming'}, 2), origin,
    )
    news_section = (
        f'<section class="hm-soft" aria-labelledby="home-news-title">'
        f'<h2 id="home-news-title">Latest launches &amp; rule updates.</h2>'
        f'<div class="hm-news-grid">{launches_panel}{updates_panel}</div>'
        f'<div class="hm-cta">'
        f'<a href="{origin}/guides/news/">See all news &amp; updates ›</a>'
        f'<a href="{origin}/guides/india-credit-card-changes-2026-2027/">2026–2027 changes report ›</a>'
        f'</div></section>'
    ) if (launches_panel or updates_panel) else ''
    return (
        f'<style>{CSS}{BRAND_CSS}{NAV_CSS}{HOME_CSS}</style>'
        f'<div class="hm-shell">'
        f'{render_header(origin)}'
        f'{render_navigation(origin, origin + "/")}'
        f'<main class="home-minimal">'
        f'<section class="hm-first">'
        f'<h1>{esc(COPY["headline"])}</h1>'
        f'<p class="hm-sub">{esc(COPY["subheadline"])}</p>'
        f'<div class="hm-cta">'
        f'<a class="hm-pill" href="{origin}{esc(COPY["primaryCtaHref"])}">{esc(COPY["primaryCta"])}</a>'
        f'<a href="{origin}{esc(COPY["secondaryCtaHref"])}">{esc(COPY["secondaryCta"])} ›</a>'
        f'</div>'
        f'<div class="hm-tools" aria-label="{esc(COPY["toolsHeading"])}">'
        f'<p class="hm-tools-label">{esc(COPY["toolsHeading"])}</p>'
        f'<div class="hm-tools-grid">{tools}</div>'
        f'</div>'
        f'</section>'
        f'<section class="hm-soft" aria-labelledby="home-categories-title">'
        f'<h2 id="home-categories-title">{esc(COPY["categoriesHeading"])}</h2>'
        f'<div class="hm-grid">{tiles}</div>'
        f'<div class="hm-cta"><a href="{origin}{esc(COPY["categoriesMoreHref"])}">{esc(COPY["categoriesMoreLabel"])} ›</a></div>'
        f'</section>'
        f'<section aria-labelledby="home-comparisons-title">'
        f'<h2 id="home-comparisons-title">{esc(COPY["comparisonsHeading"])}</h2>'
        f'<div class="hm-list">{comparisons}</div>'
        f'<div class="hm-cta"><a href="{origin}{esc(COPY["comparisonsMoreHref"])}">{esc(COPY["comparisonsMoreLabel"])} ›</a></div>'
        f'</section>'
        f'{news_section}'
        f'<section aria-labelledby="home-methodology-title">'
        f'<h2 id="home-methodology-title">{esc(COPY["methodologyHeading"])}</h2>'
        f'<p class="hm-sub">{esc(COPY["methodologyText"])}</p>'
        f'<div class="hm-cta">{methodology_links}</div>'
        f'</section>'
        f'{discovery_html}'
        f'</main>'
        f'{render_footer(origin)}'
        f'</div>'
    )
