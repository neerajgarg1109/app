"""Render shared minimal homepage copy before the React application loads."""
import json
from html import escape
from pathlib import Path
from public_footer import render_footer, CSS
from public_navigation import render_navigation, render_header, CSS as NAV_CSS
from public_brand import CSS as BRAND_CSS

ROOT = Path(__file__).resolve().parents[1]
COPY = json.loads((ROOT / 'frontend/src/data/homeCopy.json').read_text())
HOME_CSS = (ROOT / 'frontend/src/components/Landing.css').read_text()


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
        f'<section class="hm-soft" aria-labelledby="home-methodology-title">'
        f'<h2 id="home-methodology-title">{esc(COPY["methodologyHeading"])}</h2>'
        f'<p class="hm-sub">{esc(COPY["methodologyText"])}</p>'
        f'<div class="hm-cta">{methodology_links}</div>'
        f'</section>'
        f'{discovery_html}'
        f'</main>'
        f'{render_footer(origin)}'
        f'</div>'
    )
