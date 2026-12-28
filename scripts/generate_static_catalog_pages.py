#!/usr/bin/env python3
"""Generate crawlable GitHub Pages entry documents for public catalog routes."""
import html
import csv
from financial_copy import fee_copy, explicit_fee_tax, human_date, time_tag
import json
import os
import re
import shutil
import subprocess
import sys
from functools import lru_cache
from collections import Counter
from pathlib import Path
from urllib.parse import quote
from urllib.request import urlopen
from public_fonts import font_links
from public_brand import CSS as BRAND_CSS, render_brand
from homepage_copy import render_homepage_copy
from comparison_engine import money, TOP_COMPARISONS, generateComparisonSeoMeta, render_comparison_page, comparison_excerpt, valid_comparison_route
from comparison_editorial import render_comparison
from card_phase3 import build_card_economics_section, build_rule_change_report_post
from priority_comparisons import review_for, render_priority_comparison
from guide_blog import render_index as render_blog_index, render_article as render_blog_article, render_news_archive, news_items
from public_navigation import CSS as MAIN_NAV_CSS, asset_url, directory_controls, render_public_assets, render_topbar
from public_footer import CSS as FOOTER_CSS, render_footer
from seo_content import CASHBACK_CHECKS, cashback_spending_examples
from seo_content import CSS as SEO_CSS, fallback_card_face, product_facts, product_research, category_research, choosing_section, cashback_card_comparison, lifetime_free_examples, premium_fee_examples, fuel_card_comparison, shortlist_matches

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from restricted_access import restricted_access
from cards_seed import card_economics_profile
BUILD = Path(os.environ.get("CARDIQ_BUILD_DIR", ROOT / "frontend" / "build"))
CATEGORIES = json.loads((ROOT / "frontend" / "src" / "data" / "cardCategories.json").read_text())
ISSUER_SUPPORT = json.loads((ROOT / "frontend" / "src" / "data" / "issuerSupport.json").read_text())
DEFAULT_ORIGIN = json.loads((ROOT / "frontend" / "package.json").read_text())["homepage"]
ORIGIN = os.environ.get("CARDIQ_PUBLIC_ORIGIN", DEFAULT_ORIGIN).rstrip("/")
SOCIAL_X_URL = "https://x.com/findMyBestCards"
ORG_SCHEMA = {"@type": "Organization", "@id": f"{ORIGIN}/#organization", "name": "FindMyBest.cards", "url": f"{ORIGIN}/", "logo": {"@type": "ImageObject", "url": f"{ORIGIN}/apple-touch-icon.png", "width": 180, "height": 180}, "email": "hi@findmybest.cards", "description": "Independent Indian credit card research built from around two decades of hands-on credit card experience, linked issuer MITCs and transparent fee math.", "sameAs": [SOCIAL_X_URL], "contactPoint": {"@type": "ContactPoint", "contactType": "editorial feedback", "email": "hi@findmybest.cards"}}


def load_cards():
    catalog_url = os.environ.get("CARDIQ_CATALOG_API_URL")
    if catalog_url:
        try:
            with urlopen(catalog_url, timeout=30) as response:
                cards = json.load(response)
            if not isinstance(cards, list) or not cards:
                raise RuntimeError("The configured FindMyBest.cards catalog API returned no cards")
            return cards, catalog_url
        except Exception as error:
            print(f"Live catalog unavailable ({error}); using the repository fallback.", file=sys.stderr)
    path = ROOT / "backend" / "cards_catalog.json"
    return json.loads(path.read_text()), str(path.relative_to(ROOT))


CARDS, CATALOG_SOURCE = load_cards()
BUILD.mkdir(parents=True, exist_ok=True)
for asset in ("public-footer.js", "public-ui.css", "public-ui.js"):
    shutil.copyfile(ROOT / "scripts/templates" / asset, BUILD / asset)
shutil.copyfile(ROOT / "frontend/src/utils/cardNavigationSearch.js", BUILD / "card-navigation-search.js")
(BUILD / "card-search-index.json").write_text(json.dumps([
    {key: card[key] for key in ("id", "name", "issuer")} for card in CARDS
], ensure_ascii=False, separators=(",", ":")) + "\n")
INDEXNOW_KEY = (ROOT / "scripts/data/indexnow-key.txt").read_text().strip()
if not re.fullmatch(r"[A-Fa-f0-9-]{8,128}", INDEXNOW_KEY):
    raise ValueError("IndexNow key must be 8–128 hexadecimal characters or dashes")


def slug(value):
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")


def compact_copy(value, limit):
    """Keep snippets readable and within a known character budget."""
    text = re.sub(r"\s+", " ", str(value or "")).strip()
    if len(text) <= limit:
        return text
    if limit <= 1:
        return text[:limit]
    clipped = text[:limit - 1]
    if " " in clipped:
        clipped = clipped.rsplit(" ", 1)[0]
    return clipped.rstrip(" ,;:-") + "…"


_DANGLING_WORDS = {
    "and", "or", "the", "a", "an", "of", "for", "to", "in", "on", "with", "per",
    "by", "from", "as", "is", "at", "next", "up", "after", "before", "following",
    "plus", "this", "that", "into", "its", "their", "your", "all", "both", "under",
    "above", "over", "between", "when", "if", "not", "no", "also", "then",
}


def clean_clause(value, limit):
    """Trim copy at a sentence, clause, or word boundary with no ellipsis."""
    text = re.sub(r"\s+", " ", str(value or "")).strip()
    if len(text) <= limit:
        return text.rstrip(" ,;:-.")
    window = text[:limit]
    for sep, min_ratio in ((". ", 0.4), ("; ", 0.45), (", ", 0.5)):
        idx = window.rfind(sep)
        if idx >= int(limit * min_ratio):
            return window[:idx].rstrip(" ,;:-.")
    clipped = window.rsplit(" ", 1)[0] if " " in window else window
    words = clipped.split(" ")
    while len(words) > 3 and words[-1].lower().strip(".,;:-") in _DANGLING_WORDS:
        words.pop()
    return " ".join(words).rstrip(" ,;:-–—+.")


def fit_description(value, limit=160):
    """Return a clean complete-ending meta description within limit without ellipsis."""
    text = re.sub(r"\s+", " ", str(value or "")).strip()
    if not text:
        return ""
    if len(text) <= limit:
        return text
    clause = clean_clause(text, limit - 1)
    return clause if clause.endswith((".", "!", "?")) else clause + "."


def card_meta_description(card):
    """Build a short, distinct search snippet from the card's own fee and earn fields."""
    name = str(card.get("name") or "Indian credit card").strip()
    annual_fee = str(card.get("annualFee") or "not listed")
    fee_base = annual_fee.split("(", 1)[0].strip()
    fee = clean_clause(fee_base or annual_fee, 34)
    prefix = f"{name}: "
    suffix = f". Annual fee {fee}."
    reward_budget = max(24, 158 - len(prefix) - len(suffix))
    reward = clean_clause(card.get("rewardLine") or "see listed benefits", reward_budget)
    desc = fit_description(prefix + reward + suffix, 160)
    if len(desc) < 105:
        extra = " Compare exclusions, waiver spend and issuer terms."
        if len(desc) + len(extra) <= 160:
            desc += extra
        elif len(desc) + len(" Check exclusions and caps.") <= 160:
            desc += " Check exclusions and caps."
    return desc


def card_editorial_summary(card):
    """Replace generic copy with a card-specific summary grounded in recorded terms."""
    editorial = card.get("editorial") or {}
    summary = str(editorial.get("summary") or "").strip()
    if not re.search(r"\bis a paid card focused on\b", summary, re.I):
        return summary or f'{card["name"]}: {card.get("rewardLine", "Card terms are not fully listed.")}'

    reward = str(card.get("rewardLine") or "reward details are not listed")
    annual_fee = str(card.get("annualFee") or "not listed")
    highlights = [str(line).strip() for line in card.get("highlights", []) if str(line).strip()]
    standout = next((
        line for line in highlights
        if re.search(r"cap|exclu|threshold|waiv|not earn|limit|condition|MCC|lounge|markup|expire|redemption", line, re.I)
        and line.casefold() not in reward.casefold()
    ), "Check the issuer's current category, exclusion and redemption terms.")
    fee_statement = "There is no annual fee in the catalogue record." if annual_fee.casefold().startswith("no annual fee") else f"The catalogue lists an annual fee of {annual_fee}."
    return (
        f'{card["name"]} lists {reward} for eligible transactions. {fee_statement} '
        f'{standout} Check the linked issuer terms for eligible spend, caps and redemption rules before applying.'
    )


def reverse_comparison_slug(value):
    parts = value.split("-vs-") if isinstance(value, str) else []
    return f"{parts[1]}-vs-{parts[0]}" if len(parts) == 2 else None


def social_links(title, canonical, share_note="Send these sourced details to someone comparing cards."):
    clean = title if "findmybest.cards" in title.lower() else f"{title} — FindMyBest.cards"
    text = quote(clean, safe="")
    url = quote(canonical, safe="")
    return f'''<section class="share"><h2>Share this page</h2><p>{html.escape(share_note)}</p><div class="share-links">
<a href="https://wa.me/?text={text}%20{url}" target="_blank" rel="noopener noreferrer">WhatsApp</a>
<a href="https://twitter.com/intent/tweet?text={text}&amp;url={url}" target="_blank" rel="noopener noreferrer">X</a>
<a href="https://www.facebook.com/sharer/sharer.php?u={url}" target="_blank" rel="noopener noreferrer">Facebook</a>
<button type="button" data-copy-link="{html.escape(canonical, quote=True)}" aria-live="polite">Copy link</button>
<input hidden readonly aria-label="Page link to copy" value="{html.escape(canonical, quote=True)}">
</div></section>'''


def page(title, description, canonical, destination, body, image_url=None, structured_data=None, head_extra="", include_affiliate=True, share_note="Send these sourced details to someone comparing cards."):
    next_label = {
        f"{ORIGIN}/compare/": "Browse card comparisons",
        f"{ORIGIN}/catalog/": "Browse all cards",
        f"{ORIGIN}/methodology/": "Read our methodology",
        f"{ORIGIN}/calculator/": "Calculate annual card value",
        f"{ORIGIN}/guides/": "Read credit card guides",
        f"{ORIGIN}/guides/news/": "Read issuer news and rule updates",
        f"{ORIGIN}/guides/close-credit-card-india/": "Read the card closure guide",
        f"{ORIGIN}/guides/invite-only-credit-cards/": "Read the invite-only card guide",
        f"{ORIGIN}/compare/sbi-cashback-vs-hdfc-millennia/": "Compare SBI Cashback and HDFC Millennia",
        f"{ORIGIN}/categories/travel/": "Explore travel cards",
        f"{ORIGIN}/": "Go to FindMyBest.cards",
    }.get(destination, "Explore related cards")
    if destination == canonical:
        destination, next_label = f"{ORIGIN}/catalog/", "Browse all cards"
    description = fit_description(description, 160)
    og_image = image_url or f"{ORIGIN}/og-default.png"
    if og_image.startswith("/"):
        og_image = ORIGIN + og_image
    dims = '<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">' if og_image.endswith("/og-default.png") else ""
    image_meta = f'<meta property="og:image" content="{html.escape(og_image, quote=True)}">{dims}<meta name="twitter:card" content="summary_large_image"><meta name="twitter:image" content="{html.escape(og_image, quote=True)}">'
    schema = structured_data or {"@context": "https://schema.org", "@type": "WebPage", "name": title, "description": description, "url": canonical, "inLanguage": "en-IN", "publisher": ORG_SCHEMA}
    schema_nodes = schema.get("@graph", [schema]) if isinstance(schema, dict) else []
    for node in schema_nodes:
        node_types = node.get("@type", [])
        if isinstance(node_types, str):
            node_types = [node_types]
        if set(node_types).intersection({"WebPage", "CollectionPage", "Article", "NewsArticle", "BlogPosting", "FinancialProduct", "CreditCard"}):
            node["description"] = description
    if isinstance(schema, dict) and canonical != f"{ORIGIN}/":
        has_crumb = any(
            node.get("@type") == "BreadcrumbList" or (isinstance(node.get("@type"), list) and "BreadcrumbList" in node.get("@type"))
            for node in schema_nodes
        )
        if not has_crumb:
            crumb_label = re.sub(r"\s*\|\s*FindMyBest(?:\.cards)?$", "", title).strip()
            path_part = canonical.removeprefix(ORIGIN)
            if path_part.startswith("/issuers/") or path_part.startswith("/categories/"):
                items = [("Home", f"{ORIGIN}/"), ("Credit cards", f"{ORIGIN}/catalog/"), (crumb_label, canonical)]
            elif path_part.startswith("/updates/") and path_part != "/updates/":
                items = [("Home", f"{ORIGIN}/"), ("Catalogue updates", f"{ORIGIN}/updates/"), (crumb_label, canonical)]
            else:
                items = [("Home", f"{ORIGIN}/"), (crumb_label, canonical)]
            crumb = {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": i, "name": n, "item": u} for i, (n, u) in enumerate(items, 1)]}
            if "@graph" in schema:
                schema = {**schema, "@graph": [*schema["@graph"], crumb]}
            else:
                base_node = {k: v for k, v in schema.items() if k != "@context"}
                schema = {"@context": "https://schema.org", "@graph": [base_node, crumb]}
    schema_markup = json.dumps(schema, ensure_ascii=False).replace("<", "\\u003c")
    affiliate_script = '''<script type="text/javascript">var cId = '334577';(function(d, t){var s = document.createElement('script');s.type = 'text/javascript';s.async = true;s.src = (document.location.protocol == 'https:' ? 'https://cdn0.cuelinks.com/js/' : 'http://cdn0.cuelinks.com/js/') + 'cuelinksv2.js';document.getElementsByTagName('body')[0].appendChild(s);})();</script>''' if include_affiliate else ""
    return f'''<!doctype html><html lang="en-IN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="mitgo-verification" content="afed6872-2cee-4593-b36a-278c25c18a21" />
    <meta name="cuelinks-verification" content="VERIFY-CL-XDN19F2J">
<link rel="icon" href="{ORIGIN}/favicon.ico" sizes="any"><link rel="icon" type="image/svg+xml" href="{ORIGIN}/favicon.svg"><link rel="icon" type="image/png" sizes="48x48" href="{ORIGIN}/favicon-48.png"><link rel="apple-touch-icon" sizes="180x180" href="{ORIGIN}/apple-touch-icon.png">
{font_links()}{head_extra}
<title>{html.escape(title)}</title><meta name="description" content="{html.escape(description, quote=True)}">
<link rel="canonical" href="{html.escape(canonical, quote=True)}">
<link rel="alternate" hreflang="en-IN" href="{html.escape(canonical, quote=True)}"><link rel="alternate" hreflang="x-default" href="{html.escape(canonical, quote=True)}">
<meta property="og:title" content="{html.escape(title, quote=True)}"><meta property="og:description" content="{html.escape(description, quote=True)}"><meta property="og:url" content="{html.escape(canonical, quote=True)}"><meta property="og:type" content="website"><meta property="og:site_name" content="FindMyBest.cards">{image_meta}<script type="application/ld+json">{schema_markup}</script>
<style>body{{margin:0;background:#f3f5f9;color:#111318;font:16px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",Inter,system-ui,sans-serif;-webkit-font-smoothing:antialiased}}main,footer{{max-width:980px;margin:auto;padding:24px}}a{{color:#0862d0}}.nav-action{{border:1px solid #d5dbe6;border-radius:999px;background:#fff;color:#111318;padding:8px 14px;font:600 14px -apple-system,BlinkMacSystemFont,"Segoe UI",Inter,system-ui,sans-serif;text-decoration:none;cursor:pointer}}.nav-action:hover{{border-color:#0862d0;color:#0862d0}}h1{{font-size:clamp(2rem,4.5vw,3rem);line-height:1.08;letter-spacing:-.035em;font-weight:700;color:#111318}}h2{{letter-spacing:-.025em;color:#111318}}.cta{{display:inline-block;background:#0862d0;color:#fff;text-decoration:none;padding:12px 22px;border-radius:999px;font-weight:600;transition:filter .16s ease}}.cta:hover{{filter:brightness(.93);text-decoration:none}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:16px}}.card,.share{{background:#fff;border:1px solid #e5e8ef;border-radius:24px;padding:24px;box-shadow:0 2px 12px -6px rgba(17,19,24,.06)}}.share{{margin-top:28px}}.share-links{{display:flex;flex-wrap:wrap;gap:8px}}.share-links a,.share-links button{{border:1px solid #d5dbe6;border-radius:999px;background:#fff;color:#0862d0;padding:9px 16px;font:600 14px -apple-system,BlinkMacSystemFont,"Segoe UI",Inter,system-ui,sans-serif;text-decoration:none;cursor:pointer}}.share-links a:hover,.share-links button:hover{{border-color:#0862d0;background:#f3f5f9;text-decoration:none}}.muted{{color:#626873}}li{{margin:7px 0}}@media(max-width:600px){{h1{{font-size:2rem}}.card,.share{{padding:18px;border-radius:20px}}}}{BRAND_CSS}{MAIN_NAV_CSS}{SEO_CSS}{FOOTER_CSS}</style>
{render_public_assets(ORIGIN)}</head>
<body><a class="skip-link" href="#main">Skip to content</a>{render_topbar(ORIGIN, canonical)}<main id="main" tabindex="-1">{body}{social_links(title, canonical, share_note)}<p><a class="cta" href="{html.escape(destination, quote=True)}">{next_label}</a></p><p class="page-jumps"><a href="#main">Back to top ↑</a></p></main>{render_footer(ORIGIN)}{affiliate_script}</body></html>'''


def write(relative, contents):
    target = BUILD / relative / "index.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(contents)


def clean_generated_routes():
    """Remove stale generated routes while preserving CRA assets such as card images."""
    shutil.rmtree(BUILD / "categories", ignore_errors=True)
    shutil.rmtree(BUILD / "issuers", ignore_errors=True)
    shutil.rmtree(BUILD / "quiz", ignore_errors=True)
    shutil.rmtree(BUILD / "calculator", ignore_errors=True)
    shutil.rmtree(BUILD / "reward-calculator", ignore_errors=True)
    shutil.rmtree(BUILD / "mcc-checker", ignore_errors=True)
    shutil.rmtree(BUILD / "wallet-picker", ignore_errors=True)
    shutil.rmtree(BUILD / "lounge-checker", ignore_errors=True)
    shutil.rmtree(BUILD / "alerts", ignore_errors=True)
    shutil.rmtree(BUILD / "help" / "issuers", ignore_errors=True)
    shutil.rmtree(BUILD / "compare", ignore_errors=True)
    shutil.rmtree(BUILD / "updates", ignore_errors=True)
    shutil.rmtree(BUILD / "lounges", ignore_errors=True)
    shutil.rmtree(BUILD / "restricted-cards", ignore_errors=True)
    shutil.rmtree(BUILD / "guides", ignore_errors=True)
    shutil.rmtree(BUILD / "about", ignore_errors=True)
    cards_directory = BUILD / "cards"
    if cards_directory.exists():
        for child in cards_directory.iterdir():
            if child.is_dir():
                shutil.rmtree(child)


def category_title(category):
    label = category['label']
    return label if label.lower().endswith('credit cards') else label + ' credit cards'


def has_current_lounge(card):
    details = ' '.join([*(card.get('loungeBenefits') or []), *[line for line in card.get('highlights', []) if 'lounge' in line.lower()]])
    return bool(card.get('active', True) and card.get('applicationsOpen', True) and 'lounge' in details.lower() and not re.search(r'discontinued|no lounge|not eligible|none', details, re.I))


@lru_cache(maxsize=1)
def category_card_ids():
    """Evaluate the browser's category rules once for this build's catalogue."""
    node = os.environ.get("CARDIQ_NODE_BIN") or shutil.which("node")
    if not node:
        raise RuntimeError("Node.js is required to generate card categories")
    matches = subprocess.run(
        [node, str(ROOT / "scripts" / "generate_category_matches.js")],
        input=json.dumps(CARDS), text=True, stdout=subprocess.PIPE, check=True, cwd=ROOT,
    )
    return {key: set(ids) for key, ids in json.loads(matches.stdout).items()}


def category_match(card, definition):
    return card["id"] in category_card_ids()[definition["id"]]


def card_artwork(card, *, placeholder=False):
    image = card.get("imageUrl")
    if not image:
        return f'<div class="product-image--empty" aria-hidden="true">{fallback_card_face(card, compact=True)}</div>' if placeholder else ''
    return f'<img class="product-image" src="{html.escape(image, quote=True)}" alt="{html.escape(card["name"], quote=True)} card" width="240" height="180" loading="lazy" decoding="async">'


def listing_action(card, source):
    if public_card_application(card):
        return (f'<a class="cta" href="{ORIGIN}/go/{quote(card["id"])}/?subid=list_card&amp;source={quote(source)}" '
                'rel="sponsored nofollow noopener" target="_blank">Apply now →</a>')
    access = restricted_access(card)
    label = ("Check issuer availability" if card.get("applicationsOpen", True) is None else
             access["accessLabel"] if access and card.get("applicationsOpen", True) else "Applications closed")
    return f'<span>{html.escape(label)}</span>'


def card_links(cards, source, *, notes=None, placeholder="e.g. SBI Cashback", show_issuer=True, initial_limit=0, tags=None, badges=None, filters=None, compact=False):
    notes = notes or {}
    tags = tags or {}
    badges = badges or {}
    label = "Search by card or issuer" if show_issuer else "Search cards"
    controls = directory_controls(label, placeholder, sortable=True) if len(cards) >= 6 else ""
    if controls and filters:
        chips = "".join(
            f'<button type="button" data-dir-filter="{html.escape(fid, quote=True)}" aria-pressed="{"true" if fid == "all" else "false"}">{html.escape(flabel)}</button>'
            for fid, flabel in filters
        )
        filter_bar = f'<div class="directory-filter-chips" role="group" aria-label="Filter cards" data-dir-filters hidden>{chips}</div>'
        controls = controls.replace('<div class="directory-info">', filter_bar + '<div class="directory-info">', 1)
    limit_attr = f' data-initial-limit="{initial_limit}"' if initial_limit and len(cards) > initial_limit else ""
    grid_cls = "grid directory-cards directory-cards--compact" if compact else "grid directory-cards"
    note_cls = ' class="card-note"' if compact else ''
    fee_cls = ' class="card-fee-line"' if compact else ''
    def render_badges(cid):
        items = badges.get(cid) or []
        if not items:
            return ''
        spans = ''.join(f'<span class="card-badge{" card-badge--" + tone if tone else ""}">{html.escape(text)}</span>' for text, tone in items)
        return f'<div class="card-badges">{spans}</div>'
    return f'<section id="card-list" data-directory="cards"{limit_attr}>{controls}<div class="{grid_cls}">' + "".join(
        f'<article class="card" data-fee="{card["annualFeeAmount"] if card.get("annualFeeAmount") is not None else ""}" '
        + (f'data-tags="{html.escape(" ".join(tags.get(card["id"], ())), quote=True)}" ' if tags else '')
        + f'data-search="{html.escape(card["name"] + " " + card["issuer"], quote=True)}">{card_artwork(card, placeholder=True)}<h2><a href="{ORIGIN}/cards/{html.escape(card["id"])}/">{html.escape(card["name"])}</a></h2>'
        + (f'<p class="muted">{html.escape(card["issuer"])}</p>' if show_issuer else '')
        + render_badges(card["id"])
        + f'<p{note_cls}>{html.escape(explicit_fee_tax(notes.get(card["id"], card.get("rewardLine", ""))))}</p>'
        f'<p{fee_cls}><strong>Annual fee:</strong> {html.escape(fee_copy(card))}</p>'
        f'<p><a href="{ORIGIN}/cards/{html.escape(card["id"])}/">View details</a> '
        + listing_action(card, source) + '</p></article>'
        for card in cards
    ) + "</div></section>"


def public_card_application(card):
    access = restricted_access(card)
    return (card.get('active', True) and card.get('applicationsOpen', True)
            and bool(card.get('applyUrl')) and not (access and access['accessType'] == 'invite-only'))


def card_application_cta(card, placement):
    if public_card_application(card):
        name = html.escape(card.get('shortName') or card['name'])
        return f'<a class="cta" href="{ORIGIN}/go/{quote(card["id"])}/?subid={placement}&amp;source={quote(card["id"])}" rel="sponsored nofollow noopener" target="_blank">Apply for {name} →</a>'
    access = restricted_access(card)
    if access and access["accessType"] == "invite-only":
        return f'<a class="cta cta--secondary" href="{ORIGIN}/guides/invite-only-credit-cards/">How invitations work</a>'
    return f'<a class="cta cta--secondary" href="{ORIGIN}/issuers/{slug(card["issuer"])}/">See other cards from {html.escape(card["issuer"])}</a>'


def matching_comparisons(card):
    links = ''.join(f'<li><a href="{ORIGIN}/compare/{comparison_slug}/">{html.escape(cards_by_id[left]["name"])} vs {html.escape(cards_by_id[right]["name"])}</a></li>' for comparison_slug,left,right in card_comparisons[card['id']])
    return f'<h3>Top related comparisons</h3><ul>{links}</ul>' if links else f'<h3>Top related comparisons</h3><p>No maintained head-to-head comparison is published for this card yet. <a href="{ORIGIN}/compare/">Browse card comparisons</a>.</p>'


def discovery_links(cards, *, comparisons=TOP_COMPARISONS[:4], card_limit=4, exclude_id=None, card_heading="Popular cards to explore"):
    """Render a compact, contextual link block for the highest-value routes."""
    comparison_html = ''.join(
        f'<li><a href="{ORIGIN}/compare/{row["slug"]}/">{html.escape(cards_by_id[row["cardA"]]["name"])} vs {html.escape(cards_by_id[row["cardB"]]["name"])}</a></li>'
        for row in comparisons if row['cardA'] in cards_by_id and row['cardB'] in cards_by_id
    )
    selected = [card for card in cards if card['id'] != exclude_id][:card_limit]
    card_html = ''.join(
        f'<li><a href="{ORIGIN}/cards/{html.escape(card["id"])}/">{html.escape(card["name"])}</a></li>'
        for card in selected
    )
    comparisons_section = f'<h2>Top related comparisons</h2><ul>{comparison_html}</ul>' if comparisons else ''
    return (f'<section class="discovery-links">{comparisons_section}'
            f'<h2>{html.escape(card_heading)}</h2><ul>{card_html}</ul></section>')


def topic_cluster_links(*, card_limit=3, comparison_limit=3, include_guides=True):
    """Connect high-intent hubs through stable, descriptive canonical routes."""
    clusters = [
        ("Cashback cards", {"cashback"}, "cashback", "/categories/cashback/"),
        ("Travel and lounge cards", {"travel", "lounge", "forex"}, "travel", "/categories/travel/"),
        ("Shopping and UPI cards", {"shopping", "online", "upi", "grocery"}, "shopping and UPI", "/categories/online-shopping/"),
    ]
    priority_cards = {card_id for row in TOP_COMPARISONS for card_id in (row["cardA"], row["cardB"])}
    sections = []
    for label, tags, anchor, hub in clusters:
        matches = [card for card in CARDS if card.get("active", True)
                   and set(card.get("bestFor") or []).intersection(tags)]
        matches.sort(key=lambda card: (
            not card.get("applicationsOpen", True),
            card["id"] not in priority_cards,
            -len(card.get("sourceUrls") or []),
            -len(card.get("highlights") or []),
            card["id"],
        ))
        links = "".join(
            f'<li><a href="{ORIGIN}/cards/{quote(card["id"])}/">{html.escape(card.get("shortName") or card["name"])}: fees, rewards and key conditions</a></li>'
            for card in matches[:card_limit]
        )
        sections.append(f'<section><h3>{label}</h3><p><a href="{ORIGIN}{hub}">Explore the {anchor} card hub</a></p><ul>{links}</ul></section>')
    comparison_links = "".join(
        f'<li><a href="{ORIGIN}/compare/{quote(row["slug"])}/">Compare {html.escape(cards_by_id[row["cardA"]].get("shortName") or cards_by_id[row["cardA"]]["name"])} with {html.escape(cards_by_id[row["cardB"]].get("shortName") or cards_by_id[row["cardB"]]["name"])}: fees and rewards</a></li>'
        for row in TOP_COMPARISONS[:comparison_limit]
        if row["cardA"] in cards_by_id and row["cardB"] in cards_by_id
    )
    sections.append(f'<section><h3>Card-vs-card comparisons</h3><p><a href="{ORIGIN}/compare/">Browse the comparison hub by card pair</a></p><ul>{comparison_links}</ul></section>')
    sections.append(f'<section><h3>Fees, rewards and merchant tools</h3><ul><li><a href="{ORIGIN}/calculator/">Estimate annual card value after renewal fees and 18% GST</a></li><li><a href="{ORIGIN}/reward-calculator/">Compare points, cashback and transfer values</a></li><li><a href="{ORIGIN}/mcc-checker/">Scan a UPI QR or look up an Indian merchant category code</a></li><li><a href="{ORIGIN}/wallet-picker/">Find the best card in your wallet for a purchase</a></li><li><a href="{ORIGIN}/lounge-checker/">Check lounge access and spend criteria by card</a></li></ul></section>')
    if include_guides:
        sections.append(f'<section><h3>Issuer changes and research</h3><ul><li><a href="{ORIGIN}/guides/news/">Read verified card news and rule updates</a></li><li><a href="{ORIGIN}/methodology/">See how card facts and reward values are researched</a></li></ul></section>')
    return '<section class="topic-clusters" aria-label="Explore credit card topics"><h2>Explore card topics</h2><div class="grid">' + ''.join(sections) + '</div></section>'


def editorial_trust_links():
    return (f'<aside class="editorial-trust"><p>Fees and reward estimates use dated catalogue records and linked issuer terms. Points and miles are not treated as cash without a documented redemption value; net value includes applicable annual fee and 18% GST.</p>'
            f'<p><a href="{ORIGIN}/about/">About FindMyBest.cards</a> · <a href="{ORIGIN}/methodology/">Read our sourcing and value methodology</a> · <a href="mailto:hi@findmybest.cards">Send a correction to the editorial team</a></p></aside>')


def card_context_links(card, peers, exclude_ids=()):
    skip = set(exclude_ids) | {card["id"]}
    distinct = [peer for peer in peers if peer["id"] not in skip]
    peer_html = "".join(
        f'<li><a href="{ORIGIN}/cards/{quote(peer["id"])}/">Consider {html.escape(peer.get("shortName") or peer["name"])} as an alternative</a></li>'
        for peer in distinct[:4]
    )
    similar_block = f'<h3>Similar cards to consider</h3><ul>{peer_html}</ul>' if peer_html else ''
    return f'''<section class="card-topic-links" aria-label="Related card research"><h2>Compare alternatives and estimate value</h2>
<p><a href="{ORIGIN}/compare/">Explore maintained head-to-head comparisons for fees and rewards</a></p>
{similar_block}
<p><a href="{ORIGIN}/calculator/?card={quote(card["id"])}">Estimate {html.escape(card.get("shortName") or card["name"])} value after fees</a> · <a href="{ORIGIN}/reward-calculator/">Compare points and transfer values</a></p>
{editorial_trust_links()}</section>'''


verdict_counts = Counter((card.get("editorial") or {}).get("verdict") for card in CARDS)


def card_verdict(card):
    verdict = card["editorial"]["verdict"]
    if verdict_counts[verdict] == 1:
        return verdict
    # Partner variants often share the same earn rate. Show the actual access
    # route or cap alongside the fee, where it affects the decision.
    access = restricted_access(card)
    condition = access["accessExplanation"] if access else next(iter(card.get("highlights") or []), card["rewardLine"])
    if card.get("secured"):
        return (f'For {card["name"]}, compare the deposit commitment with the cost of keeping the card. '
                f'The renewal terms are {fee_copy(card)}. {condition}')
    return (f'{card["name"]} has these renewal terms — {fee_copy(card)}. '
            f'{condition} Compare the value of {card["rewardLine"]} with what you already earn.')


def editorial_analysis(card):
    stored = card.get("editorial") or {}
    if stored.get("summary") and stored.get("verdict"):
        summary = card_editorial_summary(card)
        list_html = lambda items: "".join(f"<li>{html.escape(item)}</li>" for item in items)
        alternatives = "".join(
            f'<li><a href="{ORIGIN}/cards/{html.escape(item["id"])}/">{html.escape(item["name"])}</a> — {html.escape(item["reason"])}</li>'
            for item in stored.get("alternatives", [])
        )
        alternatives_section = matching_comparisons(card) + (f'<h3>Other cards to consider</h3><ul>{alternatives}</ul>' if alternatives else '')
        strength_items = list(dict.fromkeys(stored.get("strengths", [])))
        strength_set = {s.strip().casefold() for s in strength_items}
        raw_tradeoffs = list(dict.fromkeys(stored.get("tradeoffs", [])))
        tradeoff_items = [t for t in raw_tradeoffs if t.strip().casefold() not in strength_set] or raw_tradeoffs
        return (
            f'<section><h2>FindMyBest.cards editorial view</h2><h3>Our take</h3><p>{html.escape(explicit_fee_tax(summary))}</p>'
            f'<div class="grid"><div class="card"><h3>Who it suits</h3><ul>{list_html(stored.get("idealFor", []))}</ul></div>'
            f'<div class="card"><h3>Key strengths</h3><ul>{list_html(strength_items)}</ul></div></div>'
            f'<h3>Trade-offs to understand</h3><ul>{list_html(tradeoff_items)}</ul>'
            f'<h3>FindMyBest.cards verdict</h3><p>{html.escape(explicit_fee_tax(card_verdict(card)))}</p><p>{card_application_cta(card, "card_page_verdict")}</p>{alternatives_section}'
            '<p class="muted">This FindMyBest.cards editorial assessment is maintained separately from issuer facts and commercial links. FindMyBest.cards may earn a commission from some applications. Verify current terms before applying.</p></section>'
        )
    labels = {"cashback": "cashback", "shopping": "shopping", "online": "online purchases", "travel": "travel", "dining": "dining", "lounge": "airport lounge access", "rewards": "reward points", "forex": "international spending", "fuel": "fuel", "grocery": "groceries", "upi": "UPI payments", "secured": "building credit"}
    interests = [labels.get(tag, tag.replace("-", " ")) for tag in (card.get("bestFor") or [])[:3]]
    audience = (", ".join(interests[:-1]) + " and " + interests[-1]) if len(interests) > 1 else (interests[0] if interests else "its published reward proposition")
    fee = card.get("annualFeeAmount") or 0
    if card.get("secured"):
        verdict = f'{card["name"]} is primarily worth considering for building credit through a secured or fixed-deposit-backed card.'
    elif fee == 0:
        verdict = f'{card["name"]} is a practical option for people who prioritise {audience}. Its no-annual-fee structure lowers the cost of keeping it long term.'
    elif fee >= 5000:
        verdict = f'{card["name"]} is a practical option for people who prioritise {audience}. The premium fee makes sense only if you will consistently use its higher-value benefits.'
    else:
        verdict = f'{card["name"]} is a practical option for people who prioritise {audience}. The decision should come down to whether your expected rewards comfortably exceed the annual fee.'
    limitation = next((item for item in card.get("highlights", []) if re.search(r"cap|exclu|limit|markup|not cash|condition|eligible", item, re.I)), None)
    good_fit = [f"Your priorities include {audience}.", "The benefits you will actually use are worth more to you than the annual fee." if fee else "You want to avoid an annual membership charge."]
    think_twice = [limitation] if limitation else []
    if fee:
        think_twice.append("You would not use the card enough to offset its annual fee and applicable GST.")
    if not think_twice:
        think_twice.append("Most of your spending falls outside the card's eligible reward categories.")
    list_html = lambda items: "".join(f"<li>{html.escape(item)}</li>" for item in items)
    return f'<section><h2>FindMyBest.cards editorial view</h2><h3>FindMyBest.cards verdict</h3><p>{html.escape(verdict)}</p><p>{card_application_cta(card, "card_page_verdict")}</p>{matching_comparisons(card)}<div class="grid"><div class="card"><h3>A good fit when</h3><ul>{list_html(good_fit)}</ul></div><div class="card"><h3>Think twice when</h3><ul>{list_html(think_twice[:2])}</ul></div></div><p class="muted">This analysis is derived from the sourced fees, rewards and conditions on this page. It is not approval advice or a paid ranking.</p></section>'


def indian_spend_analysis(card):
    """Render fee-aware, source-bounded spend scenarios without assigning cash value to points."""
    economics = card_economics_profile(card)
    is_infinia = card.get("id") == "hdfc-infinia-credit-card"
    is_diners_black_metal = card.get("id") == "hdfc-diners-club-black-metal-edition-credit-card"
    is_sbi_elite = card.get("id") == "sbi-elite"
    bpcl_profile = {
        "sbi-bpcl": {"points_per_100": 13, "cap": 1300, "other_category_rate": 5, "other_category_cap": 5000},
        "sbi-bpcl-octane": {"points_per_100": 25, "cap": 2500, "other_category_rate": 10, "other_category_cap": 7500},
    }.get(card.get("id"))
    fee = card.get("annualFeeAmount")
    fee_with_tax = round(fee * 1.18) if fee is not None else None
    waiver = economics.get("feeWaiverThreshold")
    tags = set(card.get("bestFor") or [])
    category_labels = {
        "online": "online shopping", "shopping": "online and retail shopping",
        "cashback": "eligible cashback categories", "upi": "eligible UPI / RuPay payments",
        "grocery": "groceries", "dining": "dining and food delivery",
        "travel": "flights, hotels and travel", "lounge": "airport lounge use",
        "fuel": "fuel", "rewards": "issuer reward points", "forex": "international spending",
        "secured": "building credit with a secured card",
    }
    priorities = list(dict.fromkeys(category_labels.get(tag, tag.replace("-", " ")) for tag in (card.get("bestFor") or [])))
    priority_copy = ", ".join(priorities[:3]) or "the card's documented benefits"
    if fee is None:
        annual_cost = "Annual fee is not verified in the maintained record; use the issuer's current offer."
    elif fee == 0:
        annual_cost = "The listed annual fee is ₹0; verify whether the offer is lifetime-free and check other charges."
    else:
        annual_cost = f"The listed renewal fee is ₹{fee:,} plus 18% GST (about ₹{fee_with_tax:,} total)."
        if waiver:
            annual_cost += f" The record lists a renewal-fee waiver at ₹{waiver:,} eligible annual spend; waiver-eligible spend may differ from reward-eligible spend."

    get_it = f"Consider it when your normal spending is concentrated in {priority_copy} and the rewards or benefits you personally redeem justify the cost. {annual_cost}"
    exclusions = list(dict.fromkeys([*(card.get("exclusions") or []), *(card.get("highlights") or [])]))
    caution = next((line for line in exclusions if re.search(r"fuel|\brent(?:al)?\b|wallet|government|utility|utilities|insurance|MCC|exclud|\bcap|limit", line, re.I)), None)
    skip_it = "Skip or compare alternatives when most of your spend falls outside the listed reward categories, or when you would pay the fee without using enough benefits to recover it."
    if caution:
        skip_it += " " + caution

    monthly_spend = 10000
    annual_spend = monthly_spend * 12
    fee_number = fee_with_tax or 0
    if bpcl_profile:
        points_per_cycle = min((monthly_spend // 100) * bpcl_profile["points_per_100"], bpcl_profile["cap"])
        point_value_per_cycle = points_per_cycle // 4
        annual_point_value = point_value_per_cycle * 12
        annual_surcharge_relief = 100 * 12
        scenarios = [
            f'<tr><th scope="row">One billing cycle at ₹10,000 eligible BPCL fuel spend</th><td>{points_per_cycle:,} points = ₹{point_value_per_cycle} point value; surcharge relief up to ₹100</td><td>Up to ₹{point_value_per_cycle + 100} total value before membership fee</td></tr>',
            f'<tr><th scope="row">Twelve billing cycles at the same cap</th><td>₹{annual_point_value:,} point value; surcharge relief up to ₹{annual_surcharge_relief:,}</td><td>Up to ₹{annual_point_value + annual_surcharge_relief:,} gross value before membership fee and any separate fee</td></tr>',
        ]
        scenario_intro = (f'At 4 Reward Points = ₹1, ₹10,000 in eligible BPCL fuel spend reaches this card’s {bpcl_profile["cap"]:,}-point cycle cap. The annual row assumes the cap is reached in all 12 billing cycles and the full surcharge waiver is usable each cycle; actual value depends on eligible BPCL merchant coding, transaction size and redemption.')
        scenario_caption = "BPCL fuel reward cap and possible surcharge relief"
        scenario_headers = "<th scope=\"col\">Spend example</th><th scope=\"col\">Rewards and surcharge relief</th><th scope=\"col\">Illustrative gross value</th>"
    elif is_infinia:
        points = (annual_spend // 150) * 5
        def rupee_delta(amount):
            amount = round(amount)
            return ("−₹" if amount < 0 else "₹") + f"{abs(amount):,}"
        scenarios = [
            f'<tr><th scope="row">Flights and hotels at ₹1 per point</th><td>About {points:,} points · ₹{points:,} gross</td><td>{rupee_delta(points - fee_number)} after annual fee and GST</td></tr>',
            f'<tr><th scope="row">Products and vouchers at up to ₹0.50 per point</th><td>About {points:,} points · up to ₹{points * 0.5:,.0f} gross</td><td>At most {rupee_delta(points * 0.5 - fee_number)} after annual fee and GST</td></tr>',
            f'<tr><th scope="row">Statement cashback at ₹0.30 per point</th><td>About {points:,} points · ₹{points * 0.3:,.0f} gross</td><td>{rupee_delta(points * 0.3 - fee_number)} after annual fee and GST</td></tr>',
        ]
        scenario_intro = ("Worked example: ₹10,000 monthly (₹1,20,000 yearly) in eligible retail spending. At 5 Reward Points per ₹150, that is about 4,000 base points before transaction-level rounding, exclusions and caps. This table values only those base points and excludes SmartBuy accelerators, welcome benefits and lounge value.")
        scenario_caption = "Illustrative Infinia base-point value on ₹1,20,000 eligible annual spend"
        scenario_headers = "<th scope=\"col\">Redemption route</th><th scope=\"col\">Gross annual value</th><th scope=\"col\">Net after ₹14,750 annual fee + GST</th>"
    elif is_diners_black_metal:
        scenarios = [
            '<tr><th scope="row">₹2 lakh in each of four calendar quarters</th><td>₹8 lakh annual spend may waive the renewal fee; no quarter reaches the ₹4 lakh milestone</td><td>0 quarterly milestone points; base earn is not included</td></tr>',
            '<tr><th scope="row">₹4 lakh in two calendar quarters</th><td>₹8 lakh annual spend may waive the renewal fee; 20,000 quarterly bonus points</td><td>Up to ₹20,000 at ₹1 per point on eligible travel bookings; base earn excluded</td></tr>',
            '<tr><th scope="row">₹4 lakh in each of four calendar quarters</th><td>₹16 lakh annual spend; 40,000 quarterly bonus points</td><td>Up to ₹40,000 at ₹1 per point on eligible travel bookings; base earn excluded</td></tr>',
        ]
        scenario_intro = ("The card awards 10,000 bonus Reward Points for each calendar quarter in which qualifying spend reaches ₹4 lakh. The ₹8 lakh renewal-fee waiver is measured over 12 months, so annual spend distribution matters. These rows count milestone points only, assume the full 1:1 travel redemption value, and exclude base rewards and non-cash benefits.")
        scenario_caption = "Diners Black Metal quarterly milestones versus annual fee waiver"
        scenario_headers = "<th scope=\"col\">Spend timing</th><th scope=\"col\">Milestone and fee effect</th><th scope=\"col\">Illustrative travel value</th>"
    elif is_sbi_elite:
        monthly_points = (monthly_spend // 100) * 10
        annual_points = monthly_points * 12
        annual_points_value = annual_points // 4
        fee_exact = fee * 1.18
        one_redemption_fee = 99 * 1.18
        net_after_fee = annual_points_value - fee_exact - one_redemption_fee
        net_label = ("−₹" if net_after_fee < 0 else "₹") + f"{abs(net_after_fee):,.2f}"
        scenarios = [
            f'<tr><th scope="row">₹10,000 monthly on eligible dining, grocery and departmental-store spend</th><td>{monthly_points:,} points monthly · {annual_points:,} annual points · ₹{annual_points_value:,} gross statement value</td><td>{net_label} after ₹{fee_exact:,.2f} annual fee with GST and one ₹99 + GST statement-redemption fee; excludes milestones and other benefits</td></tr>',
            '<tr><th scope="row">₹3 lakh eligible annual spend</th><td>10,000 milestone points · ₹2,500 gross at 4 points = ₹1</td><td>First published spend milestone; base rewards are excluded</td></tr>',
            '<tr><th scope="row">₹5 lakh eligible annual spend</th><td>35,000 cumulative milestone points · ₹8,750 gross</td><td>Milestones at ₹3 lakh, ₹4 lakh and ₹5 lakh; base rewards are excluded</td></tr>',
            '<tr><th scope="row">₹8 lakh eligible annual spend</th><td>50,000 cumulative milestone points · ₹12,500 gross</td><td>All four published milestones reached; base rewards are excluded</td></tr>',
            '<tr><th scope="row">₹10 lakh eligible annual spend</th><td>50,000 milestone points · ₹12,500 gross, plus renewal-fee reversal eligibility</td><td>Issuer lists ₹4,999 renewal-fee reversal at this threshold; base rewards and the value of other benefits are excluded</td></tr>',
        ]
        scenario_intro = (f"For the ₹10,000 monthly category example, SBI's 5X rate works out to 10 points per ₹100, or {monthly_points:,} points a month. The 10,000-point monthly cap does not bind in this example. Points are valued at ₹0.25 only through SBI's 4-points-per-₹1 statement-credit route. One statement-credit redemption also carries ₹99 plus tax. Milestones below are issuer-published and require qualifying annual spend.")
        scenario_caption = "SBI Card ELITE category rewards, milestones and fee reversal"
        scenario_headers = "<th scope=\"col\">Eligible spend example</th><th scope=\"col\">Published points and illustrative value</th><th scope=\"col\">Fee-aware interpretation</th>"
    else:
        # Compare the cost the holder actually has to recover. Do not
        # manufacture a return rate when the redemption value is unknown.
        costs = []
        for label, field in (("Joining", "joiningFee"), ("Renewal", "annualFee")):
            amount = card.get(field + "Amount")
            hurdle = money(amount * 1.18) if amount is not None else "Check the issuer's offer"
            costs.append(f'<tr><th scope="row">{label}</th><td>{html.escape(fee_copy(card, field))}</td><td>{hurdle}</td></tr>')
        limit = ""
        if waiver:
            limit = (f'<p>The renewal waiver starts at a stated {money(waiver)} of eligible annual spending. '
                     f'That averages {money(waiver / 12)} a month. Check which transactions count toward the waiver.</p>')
        elif fee:
            limit = f'<p>When the full renewal fee applies, you need an average of {money(fee * 1.18 / 12)} in usable benefits per month to cover it.</p>'
        elif fee == 0:
            limit = '<p>With no listed annual fee to recover, compare the reward restrictions, joining terms and any optional paid benefits.</p>'
        redemption = html.escape(card.get("rewardRedemption") or "")
        redemption_html = f"<p>{redemption}</p>" if redemption else ""
        conditions = list(dict.fromkeys(exclusions + (card.get("loungeBenefits") or [])))
        condition_list = "".join(f"<li>{html.escape(line)}</li>" for line in conditions if line != card.get("rewardLine"))
        calculator_links = (
            f'<p>{html.escape(card["rewardCalculationNote"])}</p>'
            if card.get("catalogBatch") == "issuer-coverage-2026-12-25" else
            f'<p><a href="{ORIGIN}/reward-calculator/?card={quote(card["id"])}">Check rewards for a purchase</a> · <a href="{ORIGIN}/calculator/?card={quote(card["id"])}">Compare annual costs with your spending</a></p>'
        )
        return f'''<section class="card-decision"><h2>What you earn on {html.escape(card["name"])}</h2>
<p>{html.escape(card.get("rewardLine") or "Check the issuer’s reward terms.")}</p>{redemption_html}
<h3>What it costs to keep the card</h3>
<div class="table-scroll"><table><caption>Membership fees before any waiver</caption><thead><tr><th scope="col">When charged</th><th scope="col">Listed terms</th><th scope="col">Full cost including 18% GST</th></tr></thead><tbody>{"".join(costs)}</tbody></table></div>
{limit}<h3>Reward limits and conditions</h3><ul>{condition_list}</ul>
{calculator_links}</section>'''

    bucket_rows = []
    for label in ("Online shopping", "UPI / groceries", "Dining / food delivery", "Flights / hotels"):
        if bpcl_profile:
            if label == "UPI / groceries":
                treatment = f'Eligible grocery, dining, movie and department-store transactions earn {bpcl_profile["other_category_rate"]} points per ₹100, capped at {bpcl_profile["other_category_cap"]:,} points monthly; check MCC and channel.'
            elif label == "Dining / food delivery":
                treatment = f'Eligible dining earns {bpcl_profile["other_category_rate"]} points per ₹100, shared with grocery, movies and department stores under a {bpcl_profile["other_category_cap"]:,}-point monthly cap.'
            elif label == "Flights / hotels":
                treatment = "Flights and hotels are not the accelerated fuel category; eligible other retail earns 1 point per ₹100. Do not count travel spend at the BPCL fuel rate."
            else:
                treatment = "Eligible other retail earns 1 point per ₹100; no accelerated online-shopping rate is stated."
        elif is_sbi_elite:
            if label == "UPI / groceries":
                treatment = "Eligible grocery spend earns 5X Reward Points (10 points per ₹100 before the monthly cap); UPI itself is not a blanket bonus category. Verify merchant category and transaction eligibility."
            elif label == "Dining / food delivery":
                treatment = "Eligible dining earns 5X Reward Points (10 points per ₹100) up to the issuer's 10,000-point monthly cap; food delivery is eligible only when the transaction qualifies under SBI Card terms."
            elif label == "Flights / hotels":
                treatment = "SBI lists 2 Reward Points per ₹100 on other eligible purchases, except fuel. Points are not cash at face value and this is not the 5X dining/grocery rate."
            else:
                treatment = "No separate online-shopping accelerator is listed here; SBI lists 2 Reward Points per ₹100 on other eligible purchases, except fuel. Check transaction exclusions."
        elif is_infinia:
            if label == "Flights / hotels":
                treatment = "Base earn is 5 Reward Points per ₹150; eligible SmartBuy travel may earn accelerated points. Points redeem at ₹1 each on flights/hotels, subject to a 70% booking-value limit and other terms."
            elif label == "UPI / groceries":
                treatment = "Eligible retail purchases earn base points; grocery rewards are capped at 2,000 points per calendar month. Do not assume this card is eligible for every RuPay UPI route."
            elif label == "Dining / food delivery":
                treatment = "Eligible retail purchases earn 5 Reward Points per ₹150; accelerated SmartBuy rewards apply only to eligible bookings and merchants."
            else:
                treatment = "Eligible retail purchases earn 5 Reward Points per ₹150; SmartBuy accelerators and merchant exclusions apply."
        elif is_diners_black_metal:
            if label == "Flights / hotels":
                treatment = "Up to 10X Reward Points via eligible SmartBuy bookings; points redeem at ₹1 each on flights/hotels, up to 70% of booking value."
            elif label == "Dining / food delivery":
                treatment = "2X Reward Points apply to eligible weekend dining at participating restaurants; ordinary dining is not automatically accelerated."
            else:
                treatment = "Base and accelerated points depend on eligible transaction channel, merchant and current issuer terms; quarterly milestone spend is tracked separately."
        bucket_rows.append(f"<tr><th scope=\"row\">{label}</th><td>₹10,000 monthly (₹1,20,000 annually)</td><td>{html.escape(treatment)}</td></tr>")
    exclusion_lines = [line for line in exclusions if re.search(r"utility|utilities|\brent(?:al)?\b|MCC 4900|MCC 6513", line, re.I)]
    utility_text = ("No 5X utility or rent category is listed for this card. Confirm base reward eligibility, transaction exclusions and any applicable fee in SBI Card's current terms."
                    if is_sbi_elite else
                    "Eligible utility rewards are capped at 2,000 points per calendar month; rent earns no points. Check the transaction MCC and current HDFC MITC."
                    if is_infinia or is_diners_black_metal else
                    " ".join(exclusion_lines) or "Utility and rent treatment is not confirmed in the structured record. Check the issuer's MITC and merchant MCC before counting this spend.")
    bucket_rows.append(f"<tr><th scope=\"row\">Utilities / rent</th><td>₹10,000 monthly (₹1,20,000 annually)</td><td>{html.escape(utility_text)}</td></tr>")

    watchouts = ([
        "5X dining, grocery and departmental-store points are capped at 10,000 points per month; after reaching the cap, the cardholder agreement says 2 points per ₹100 continue to accrue.",
        "Milestone bonuses are 10,000 points at ₹3 lakh and ₹4 lakh, then 15,000 points at ₹5 lakh and ₹8 lakh eligible annual spend. The ₹10 lakh threshold is separate and reverses the renewal fee.",
        "SBI values 4 Reward Points at ₹1 for statement credit, but statement-credit redemption carries a ₹99 fee plus tax. Do not value points at face value.",
        "Domestic lounge access is listed as 2 visits per quarter. The 6 complimentary Priority Pass visits are only for the member at lounges outside India, capped at 2 per quarter. Domestic Priority Pass visits and guests are chargeable.",
        "SBI's current MITC lists a 1% fee on transportation transactions above ₹30,000 and on total fuel spend above ₹50,000 in a billing cycle, effective 1 December 2026.",
    ] if is_sbi_elite else [
        "BPCL fuel points are capped at 1,300 per billing cycle; 4 points equal ₹1. The separate 1% surcharge waiver applies only to eligible BPCL POS transactions up to ₹4,000 and is capped at ₹100 per cycle.",
        "From 1 December 2026, SBI Card states a separate 1% fee applies to total fuel transactions when aggregate fuel spends under MCCs 5172, 5541, 5542 and 5983 exceed ₹50,000 in a billing cycle.",
        "Renewal fee is ₹499 + GST and the fee-reversal threshold is ₹1 lakh annual spend; check the issuer's definition of qualifying spend.",
    ] if card.get("id") == "sbi-bpcl" else [
        "BPCL fuel points are capped at 2,500 per billing cycle; 4 points equal ₹1. The separate 1% surcharge waiver applies only to eligible BPCL POS transactions up to ₹4,000 and is capped at ₹100 per cycle.",
        "From 1 December 2026, SBI Card states a separate 1% fee applies to total fuel transactions when aggregate fuel spends under MCCs 5172, 5541, 5542 and 5983 exceed ₹50,000 in a billing cycle.",
        "Renewal fee is ₹1,499 + GST and the fee-reversal threshold is ₹2 lakh annual spend; Octane also advertises a ₹2,000 voucher at ₹3 lakh annual spend.",
    ] if bpcl_profile else [
        "Grocery rewards are capped at 2,000 points per month; utility and telecom rewards are each capped at 2,000 points per calendar month.",
        "Insurance rewards are capped at 10,000 points per month. Rent, government transactions, wallet loads and EMI transactions do not earn points under the linked MITC.",
        "Flights and hotels can use points for up to 70% of booking value; travel and hotel point redemption is capped at 1,50,000 points per calendar month.",
        "Renewal fee waiver requires ₹10 lakh eligible spend in the year before renewal; the card is offered by invitation only.",
    ] if is_infinia else [
        "10,000 bonus Reward Points require ₹4 lakh qualifying spend within a calendar quarter; ₹8 lakh for the annual waiver does not mean a quarter milestone was met.",
        "Grocery rewards are capped at 2,000 points per month and insurance rewards at 5,000 per month under the linked HDFC MITC.",
        "Rent and government transactions, wallet loads, EMI conversions and skill-based gaming do not earn points under applicable HDFC terms.",
        "Flights and hotels can use points for up to 70% of booking value; redemption is capped at 75,000 points per calendar month.",
    ] if is_diners_black_metal else [line for line in exclusions if re.search(r"cap|limit|lounge|MCC|exclude|minimum|waiv|threshold|not earn", line, re.I)])
    watchouts.extend([] if is_infinia or is_diners_black_metal or bpcl_profile or is_sbi_elite else card.get("loungeBenefits") or [])
    watchouts = list(dict.fromkeys(watchouts))[:5]
    if not watchouts:
        watchouts = ["No structured cap, lounge threshold or MCC exclusion was found in this record. Treat missing details as unverified and check the linked issuer terms."]
    watchout_html = "".join(f"<li>{html.escape(line)}</li>" for line in watchouts)
    updated = html.escape(card.get("verifiedOn") or "date not supplied")
    calculator = f'{ORIGIN}/calculator/?card={quote(card["id"])}'
    if any(tag in tags for tag in ("rewards", "travel", "forex")) and not any(tag in tags for tag in ("cashback", "online")):
        calculator = f'{ORIGIN}/reward-calculator/?card={quote(card["id"])}'
    official_sources = (f'<ul class="research-links"><li><a href="https://www.sbicard.com/en/personal/credit-cards/sbi-card-elite.html">SBI Card ELITE official rewards, fee and milestone terms</a></li><li><a href="https://www.sbicard.com/en/cardholder-agreement.page">SBI Cardholder Agreement: 5X monthly cap and redemption fee</a></li><li><a href="https://www.sbicard.com/en/most-important-terms-and-conditions.page">SBI Card current MITC and fees</a></li><li><a href="https://www.sbicard.com/en/faq/complimentary-priority-pass-membership.page">SBI Card Priority Pass visit rules</a></li></ul>' if is_sbi_elite else
                       f'<ul class="research-links"><li><a href="https://www.sbicard.com/en/personal/credit-cards/{"bpcl-sbi-card-octane" if card.get("id") == "sbi-bpcl-octane" else "bpcl-sbi-card"}.html">SBI Card official BPCL rewards and fee terms</a></li><li><a href="https://www.sbicard.com/en/most-important-terms-and-conditions.page">SBI Card current MITC, including the December 2026 fuel-spend fee</a></li></ul>' if bpcl_profile else
                       f'<ul class="research-links"><li><a href="https://www.hdfc.bank.in/credit-cards/infinia-credit-card">HDFC Bank INFINIA reward, fee and redemption details</a></li><li><a href="https://www.hdfc.bank.in/content/dam/hdfcbankpws/in/en/personal-banking/discover-products/cards/credit-cards/personal-mitc/mitc-in-english.pdf">HDFC Bank personal MITC (English, PDF)</a></li></ul>' if is_infinia else
                       f'<ul class="research-links"><li><a href="https://www.hdfc.bank.in/credit-cards/diners-club-black-metal-edition-credit-card">HDFC Bank Diners Black Metal fees and milestone terms</a></li><li><a href="https://www.hdfc.bank.in/content/dam/hdfcbankpws/in/en/personal-banking/discover-products/cards/credit-cards/personal-mitc/mitc-in-english.pdf">HDFC Bank personal MITC (English, PDF)</a></li></ul>' if is_diners_black_metal else "")
    return f'''<section class="card-decision" aria-labelledby="card-decision-title"><h2 id="card-decision-title">Who should get it—and who should skip it?</h2>
<div class="grid"><article class="card"><h3>Consider it if</h3><p>{html.escape(get_it)}</p></article><article class="card"><h3>Skip or compare if</h3><p>{html.escape(skip_it)}</p></article></div>
<h3>Indian spend math: annual value after fees</h3><p>{scenario_intro}</p>
<div class="table-scroll" role="region" aria-label="Illustrative annual spend and net value" tabindex="0"><table><caption>{scenario_caption}</caption><thead><tr>{scenario_headers}</tr></thead><tbody>{''.join(scenarios)}</tbody></table></div>
<h4>Spend buckets to check against the actual terms</h4><div class="table-scroll" role="region" aria-label="Spend bucket examples" tabindex="0"><table><thead><tr><th scope="col">Indian spend bucket</th><th scope="col">Example spend</th><th scope="col">What the record supports</th></tr></thead><tbody>{''.join(bucket_rows)}</tbody></table></div>
<p>{html.escape(annual_cost)} Break-even is the rupee value you need to redeem, not a claim that the card earns that value.</p>
<h3>Key MITC watchouts, caps and access conditions</h3><ul>{watchout_html}</ul>{official_sources}
<p class="muted">Card record last checked {updated}. A checked date does not mean every issuer clause was re-audited on that date.</p>
<p><a href="{calculator}">Estimate this card's annual value using your spending</a> · <a href="{ORIGIN}/reward-calculator/">Compare reward and transfer values</a></p></section>'''


if os.environ.get("CARDIQ_PRESERVE_GENERATED") != "true":
    clean_generated_routes()
cards_by_id = {card["id"]: card for card in CARDS}
category_counts = {category['id']: sum(category_match(card, category) for card in CARDS) for category in CATEGORIES}

# Only publish comparisons that both cards' maintained editorial records recommend.
# This prevents the SEO layer from manufacturing arbitrary or thin pairings.
directed_alternatives = {
    (card["id"], alternative["id"])
    for card in CARDS
    for alternative in (card.get("editorial") or {}).get("alternatives", [])
    if alternative.get("id") in cards_by_id
}
approved_comparison_pairs = sorted({
    tuple(sorted((left, right)))
    for left, right in directed_alternatives
    if left != right and (right, left) in directed_alternatives
})
if approved_comparison_pairs:
    node = os.environ.get("CARDIQ_NODE_BIN") or shutil.which("node")
    if node:
        generated = subprocess.run(
            [node, str(ROOT / "scripts" / "generate_comparison_routes.js")],
            input=json.dumps(approved_comparison_pairs),
            text=True,
            capture_output=True,
            check=True,
            cwd=ROOT,
        )
        comparison_pairs = json.loads(generated.stdout)
    else:
        # This mirrors utils/comparisons.js, allowing static publishing in
        # minimal build environments that do not include a Node.js runtime.
        comparison_pairs = []
        for pair in approved_comparison_pairs:
            unique_slugs = list(dict.fromkeys(pair))
            for index, card_a in enumerate(unique_slugs):
                for card_b in unique_slugs[index + 1:]:
                    comparison_pairs.append({
                        "cardA": card_a,
                        "cardB": card_b,
                        "pairSlug": f"{card_a}-vs-{card_b}",
                    })
else:
    comparison_pairs = []
priority_by_pair = {frozenset((row['cardA'], row['cardB'])): row for row in TOP_COMPARISONS}
card_comparisons = {card['id']: [] for card in CARDS}
seen_comparisons = set()
for comparison_slug, left_id, right_id in (
    [(row['slug'], row['cardA'], row['cardB']) for row in TOP_COMPARISONS]
    + [(row['pairSlug'], row['cardA'], row['cardB']) for row in comparison_pairs]
):
    primary = priority_by_pair.get(frozenset((left_id, right_id)))
    comparison_slug = primary['slug'] if primary else comparison_slug
    if comparison_slug in seen_comparisons:
        continue
    seen_comparisons.add(comparison_slug)
    for card_id in (left_id, right_id):
        card_comparisons[card_id].append((comparison_slug, left_id, right_id))

for card in CARDS:
    name, issuer = card["name"], card["issuer"]
    editorial = card.get("editorial") or {}
    description = ("Review HDFC Infinia’s ₹12,500 + GST fee, ₹10 lakh waiver, 5 points per ₹150, redemption values, caps and invitation-only access."
                   if card.get("id") == "hdfc-infinia-credit-card" else
                   "Compare HDFC Diners Black Metal’s ₹10,000 + GST fee, ₹8 lakh waiver, ₹4 lakh quarterly milestone, travel redemption cap and lounge terms."
                   if card.get("id") == "hdfc-diners-club-black-metal-edition-credit-card" else
                   "SBI Card ELITE review: 5X dining, grocery and department-store points (10,000/month cap), ₹4,999 + 18% GST, spend milestones and lounge-access terms."
                   if card.get("id") == "sbi-elite" else
                   card_meta_description(card))
    description = fit_description(explicit_fee_tax(description), 160)
    route = f'{ORIGIN}/compare/'
    human_sources = [url for url in card.get("sourceUrls", []) if not url.lower().split("?")[0].endswith(".json")]
    sources = "".join(
        f'<li><a href="{html.escape(url, quote=True)}">Issuer source ({"PDF" if ".pdf" in url.lower() else "official page"}): {html.escape(url.split("/")[2])}</a></li>'
        for url in human_sources
    )
    image_url = f'{ORIGIN}{card["imageUrl"]}' if card.get("imageUrl", "").startswith("/") else card.get("imageUrl")
    canonical = f'{ORIGIN}/cards/{card["id"]}/'
    actions = f'<div class="card-page-actions">{card_application_cta(card, "card_page_hero")} <a href="{ORIGIN}/calculator/?card={quote(card["id"])}">Calculate my ₹ value</a></div>'
    artwork, fee_box = product_facts(card, restricted_access(card), actions)
    jumps = ('<nav class="page-jumps" aria-label="On this card page"><a href="#fees-title">Fees</a>'
             '<a href="#rewards">Rewards</a><a href="#verdict">Verdict</a><a href="#sources">Sources</a></nav>')
    checked_label = time_tag(card.get("verifiedOn"))
    breadcrumb = f'<nav class="card-breadcrumb" aria-label="Breadcrumb"><a href="{ORIGIN}/catalog/">Credit cards</a> / <a href="{ORIGIN}/issuers/{slug(issuer)}/">{html.escape(issuer)}</a></nav>'
    economics_box = build_card_economics_section(
        card, CARDS, ORIGIN, card_comparisons[card["id"]],
        lambda c: card_economics_profile(c).get("feeWaiverThreshold"), slug,
    )
    body = f'''{breadcrumb}<div class="card-intro"><h1>{html.escape(name)}</h1>{artwork}</div>
<p class="card-checked">{html.escape(issuer)} · Checked {checked_label} against linked issuer or partner sources.</p>
{jumps}{fee_box}{economics_box}
<div id="rewards">{indian_spend_analysis(card)}</div>
<div id="verdict">{editorial_analysis(card)}</div>
<div id="sources"><h2>Issuer and partner sources</h2><ul>{sources}</ul></div>'''
    if public_card_application(card):
        body += f'<aside class="card-page-sticky" aria-label="Card application">{card_application_cta(card, "card_page_sticky")}</aside>'
    excl_blob = " ".join(card.get("exclusions") or []).lower()
    related_categories = [
        category for category in CATEGORIES
        if category_match(card, category) and category_counts[category['id']] >= 3
        and not (category['id'] == 'insurance' and re.search(r'no cashback.*insurance|exclud.*insurance|insurance.*not earn', excl_blob))
    ]
    body += product_research(card, related_categories, ORIGIN, slug(issuer))
    card_fee = card.get("annualFeeAmount") if card.get("annualFeeAmount") is not None else 0
    card_tags = set(card.get("bestFor") or [])
    def peer_rank(candidate):
        cand_fee = candidate.get("annualFeeAmount") if candidate.get("annualFeeAmount") is not None else 0
        diff = abs(cand_fee - card_fee)
        tier_bucket = 0 if (card_fee == cand_fee or (card_fee >= 5000 and cand_fee >= 5000) or (0 < card_fee < 5000 and 0 < cand_fee < 5000 and diff <= 1500)) else (1 if diff <= 3000 else 2)
        shared = len(card_tags.intersection(candidate.get("bestFor") or []))
        return (not candidate.get("applicationsOpen", True), tier_bucket, -shared, diff, -len(candidate.get("sourceUrls") or []), candidate["id"])
    popular_in_category = [candidate for candidate in CARDS if candidate['id'] != card['id']
                           and related_categories and category_match(candidate, related_categories[0])]
    if len(popular_in_category) < 12:
        popular_in_category.extend(candidate for candidate in CARDS
                                   if candidate['id'] != card['id'] and candidate not in popular_in_category
                                   and card_tags.intersection(candidate.get('bestFor') or []))
    if len(popular_in_category) < 12:
        popular_in_category.extend(candidate for candidate in CARDS
                                   if candidate['id'] != card['id'] and candidate not in popular_in_category)
    popular_in_category.sort(key=peer_rank)
    body += discovery_links(popular_in_category, comparisons=[], card_limit=8,
                            card_heading="Popular cards in this category")
    body += card_context_links(card, popular_in_category, exclude_ids={p["id"] for p in popular_in_category[:8]})
    # Keep the editorial verdict visible in the page content. The card schema
    # uses FinancialProduct, which is not an eligible parent for Google's
    # Review rich result, so do not emit a nested Review node here.
    fee_specification = (
        f'Joining fee: {fee_copy(card, "joiningFee")}; '
        f'Annual fee: {fee_copy(card)}'
    )
    schema = {"@context": "https://schema.org", "@graph": [
        {"@type": "WebPage", "name": f"{name} review", "description": description, "url": canonical, "inLanguage": "en-IN", "dateModified": card.get("verifiedOn")},
        {"@type": ["CreditCard", "FinancialProduct"], "name": name, "brand": {"@type": "BankOrCreditUnion", "name": issuer}, "provider": {"@type": "Organization", "name": issuer}, "areaServed": "IN", "feesAndCommissionsSpecification": fee_specification, "description": description, "url": canonical, **({"image": image_url} if image_url else {})},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Credit cards", "item": f"{ORIGIN}/catalog/"},
            {"@type": "ListItem", "position": 2, "name": issuer, "item": f"{ORIGIN}/issuers/{slug(issuer)}/"},
            {"@type": "ListItem", "position": 3, "name": name, "item": canonical},
        ]},
    ]}
    concise_name = re.sub(r"\s+Credit Card$", "", name, flags=re.I).strip()
    default_card_title = f"{concise_name} | FindMyBest.cards"
    if len(default_card_title) <= 45:
        card_label = concise_name if "card" in concise_name.lower() or len(f"{concise_name} Card: Fees & Rewards | FindMyBest.cards") > 60 else f"{concise_name} Card"
        candidate = f"{card_label}: Fees & Rewards | FindMyBest.cards"
        if len(candidate) <= 60:
            default_card_title = candidate
        elif len(f"{concise_name}: Fees & Rewards | FindMyBest.cards") <= 60:
            default_card_title = f"{concise_name}: Fees & Rewards | FindMyBest.cards"
        elif len(f"{concise_name}: Fees & Terms | FindMyBest.cards") <= 60:
            default_card_title = f"{concise_name}: Fees & Terms | FindMyBest.cards"
    elif len(default_card_title) > 60:
        default_card_title = f"{concise_name} | FindMyBest"
    card_title = (
        "HDFC Infinia Credit Card: Fees & Benefits | FindMyBest.cards"
        if card.get("id") == "hdfc-infinia-credit-card" else
        "HDFC Diners Club Black Metal Credit Card | FindMyBest.cards"
        if card.get("id") == "hdfc-diners-club-black-metal-edition-credit-card" else
        "SBI Card ELITE: Fees & Lounge Access | FindMyBest.cards"
        if card.get("id") == "sbi-elite" else
        default_card_title
    )
    write(Path("cards") / card["id"], page(card_title, description, canonical, route, body, image_url=image_url, structured_data=schema, head_extra='<style>.card-page-actions{display:flex;flex-wrap:wrap;align-items:center;gap:16px;margin-top:18px}.card-page-sticky{display:none}@media(max-width:640px){body{padding-bottom:110px}.card-page-sticky{display:block;position:fixed;bottom:0;left:0;right:0;z-index:30;padding:12px 16px calc(12px + env(safe-area-inset-bottom));background:#fff;box-shadow:0 -3px 15px rgba(17,19,24,.1);border-top:1px solid #e5e8ef}.card-page-sticky a{display:block;text-align:center}}</style>'))

issuers = sorted({card["issuer"] for card in CARDS})
closure_issuers = {slug(item["issuer"]) for item in ISSUER_SUPPORT}
for issuer in issuers:
    matches = [card for card in CARDS if card["issuer"] == issuer]
    count = len(matches)
    description = f"Compare {count} {issuer} credit cards—annual fees with 18% GST, reward caps, exclusions and official issuer terms on FindMyBest.cards."
    destination = f'{ORIGIN}/compare/'
    matches.sort(key=lambda card: (card.get("annualFeeAmount") is None, card.get("annualFeeAmount") or 0, card["name"]))
    issuer_slug = slug(issuer)
    closure_link = (f' · <a href="{ORIGIN}/guides/close-{issuer_slug}-credit-card/">How to close a {html.escape(issuer)} card</a>'
                    if issuer_slug in closure_issuers else '')
    issuer_placeholder = f"e.g. {matches[0].get('shortName') or matches[0]['name']}" if matches else "Search cards"
    summary_table = ""
    jump_html = ""
    if count >= 4:
        fee_rows = "".join(
            f'<tr><th scope="row"><a href="{ORIGIN}/cards/{card["id"]}/">{html.escape(card["name"])}</a></th>'
            f'<td>{html.escape(fee_copy(card, "joiningFee"))}</td><td>{html.escape(fee_copy(card))}</td>'
            f'<td><a href="{html.escape(card["sourceUrls"][0], quote=True)}">{time_tag(card.get("verifiedOn")) if card.get("verifiedOn") else "Issuer terms"}</a></td></tr>'
            for card in matches if card.get("sourceUrls")
        )
        jump_html = '<div class="page-jumps"><a href="#card-list">Jump to card details ↓</a></div>'
        summary_table = (
            '<div class="table-scroll"><table><caption>Membership costs in order of listed annual fee, before spend waivers</caption>'
            '<thead><tr><th scope="col">Card</th><th scope="col">Joining fee</th><th scope="col">Renewal terms</th><th scope="col">Source checked</th></tr></thead>'
            f'<tbody>{fee_rows}</tbody></table></div>'
        )
    open_count = sum(1 for card in matches if card.get("active", True) and card.get("applicationsOpen", True) and not restricted_access(card))
    known_fees = sorted(card["annualFeeAmount"] for card in matches if card.get("annualFeeAmount") is not None)
    if not known_fees:
        fee_range = "Check issuer terms"
    elif known_fees[0] == known_fees[-1]:
        fee_range = "₹0 (no annual fee)" if known_fees[0] == 0 else f"₹{known_fees[0]:,} + 18% GST"
    else:
        low = "₹0" if known_fees[0] == 0 else f"₹{known_fees[0]:,}"
        fee_range = f"{low} – ₹{known_fees[-1]:,} + 18% GST"
    issuer_cats = [cat for cat in CATEGORIES if category_counts[cat["id"]] >= 3 and any(category_match(card, cat) for card in matches)][:5]
    issuer_cat_links = " · ".join(f'<a href="{ORIGIN}/categories/{cat["id"]}/">{html.escape(cat["label"])}</a>' for cat in issuer_cats)
    issuer_cat_line = f'<p>Categories covered: {issuer_cat_links}.</p>' if issuer_cat_links else ''
    issuer_latest = max((card.get("verifiedOn") or "" for card in matches), default="")
    issuer_check_line = f'<dt>Latest source check</dt><dd>{time_tag(issuer_latest)}</dd>' if issuer_latest else ''
    issuer_snapshot = (
        '<section class="card" aria-label="Issuer summary"><dl class="card-facts">'
        f'<div><dt>Cards tracked</dt><dd>{count} ({open_count} open for general applications)</dd></div>'
        f'<div><dt>Annual fee range</dt><dd>{html.escape(fee_range)}</dd></div>'
        f'{f"<div>{issuer_check_line}</div>" if issuer_check_line else ""}'
        '</dl></section>'
    )
    issuer_note = (
        '<section class="card" aria-label="About American Express India cards"><h2>Choosing an American Express card in India</h2>'
        '<p>American Express issues a compact, Membership Rewards–focused portfolio in India across three commonly compared tiers: SmartEarn (₹495 + 18% GST, waived at ₹40,000 annual spend) for online partner multipliers, Membership Rewards (₹4,500 + 18% GST, waived at ₹1.5 lakh) for monthly 4 × ₹1,500 bonus points, and Platinum Travel (₹5,000 + 18% GST) for annual spend milestones and domestic lounge visits.</p>'
        '<p>Before relying on any Amex card as your sole everyday card, check merchant acceptance at offline stores you frequent, confirm category exclusions such as fuel, utilities and insurance, and review current transfer partner ratios against your travel goals.</p></section>'
        if issuer_slug == "american-express-india" else ""
    )
    issuer_tools = f'{issuer_note}<p class="muted">Compare options side by side in the <a href="{ORIGIN}/compare/">card comparison hub</a>, check annual net value in the <a href="{ORIGIN}/calculator/">value calculator</a>, verify merchant codes in the <a href="{ORIGIN}/mcc-checker/">MCC &amp; QR checker</a>, or review official support channels on <a href="{ORIGIN}/help/issuers/">issuer contacts &amp; closure help</a>.</p>'
    body = f'''<nav class="card-breadcrumb" aria-label="Breadcrumb"><a href="{ORIGIN}/catalog/">Credit cards</a> / {html.escape(issuer)}</nav>
<h1>{html.escape(issuer)} credit cards</h1>
<p>We track {count} {"card" if count == 1 else "cards"} from {html.escape(issuer)}. Follow a review date to check the issuer’s terms for that exact variant.{closure_link}</p>
{issuer_snapshot}{issuer_cat_line}{jump_html}{summary_table}
{card_links(matches, "issuers-" + issuer_slug, placeholder=issuer_placeholder, show_issuer=False, initial_limit=24)}{issuer_tools}'''
    write(Path("issuers") / issuer_slug, page(f"{issuer} credit cards | FindMyBest.cards", description, f'{ORIGIN}/issuers/{issuer_slug}/', destination, body))

GUIDE_FOR_CATEGORY = {
    "cashback": ("best-cashback-credit-cards-india", "Best cashback credit cards in India"),
    "lifetime-free": ("best-lifetime-free-credit-cards-india", "Best lifetime-free credit cards in India"),
    "travel": ("best-travel-credit-cards-india", "Best travel credit cards in India"),
    "fuel": ("best-fuel-credit-cards-india", "Best fuel credit cards in India"),
    "rupay-upi": ("best-rupay-upi-credit-cards-india", "Best RuPay credit cards for UPI in India"),
    "beginner": ("best-first-credit-cards-india", "Best first credit cards in India"),
}
published_categories = []
for category in CATEGORIES:
    matches = [card for card in CARDS if category_match(card, category)]
    if len(matches) < 3:
        continue
    published_categories.append(category)
    description = ("Compare Indian premium credit cards by annual fee, waiver spend, travel rewards and lounge benefits, including HDFC Infinia, Diners Black Metal and Axis Atlas."
                   if category["id"] == "premium" else category["description"])
    destination = f'{ORIGIN}/compare/'
    examples = premium_fee_examples(ORIGIN) if category["id"] == "premium" else ""
    cat_placeholder = f"e.g. {matches[0].get('shortName') or matches[0]['name']}" if matches else "e.g. SBI Cashback"
    latest_check = max((card.get("verifiedOn") or "" for card in matches), default="")
    checked_meta = f' · Latest source check {time_tag(latest_check)}' if latest_check else ''
    intent_callout = ""
    if category["id"] in GUIDE_FOR_CATEGORY:
        g_slug, g_label = GUIDE_FOR_CATEGORY[category["id"]]
        intent_callout = f'<p>Looking for a curated shortlist and worked rupee math first? Read <a href="{ORIGIN}/guides/{g_slug}/">{html.escape(g_label)}</a>.</p>'
        cat_h1 = f'All {category_title(category)} in India'
        cat_page_title = f'All {category_title(category)} in India: List | FindMyBest'
        if len(cat_page_title) > 60:
            cat_page_title = f'All {category_title(category)} in India | FindMyBest'
    elif category["id"] == "domestic-lounge":
        intent_callout = (f'<div class="lounge-hero-actions" style="justify-content:flex-start;margin-bottom:14px">'
                          f'<a class="cta" href="{ORIGIN}/lounge-checker/">Check if your card qualifies →</a>'
                          f'<a class="cta cta--secondary" href="{ORIGIN}/lounges/">← All lounge cards</a></div>')
        cat_h1 = "Domestic airport lounge credit cards"
        cat_page_title = "Domestic airport lounge cards | FindMyBest.cards"
    else:
        cat_h1 = f'{category_title(category)} in India'
        cat_page_title = f'{category_title(category)} in India | FindMyBest.cards'
        if len(cat_page_title) > 60:
            cat_page_title = f'{category_title(category)} in India | FindMyBest'
    related_cat_map = {
        "cashback": ("online-shopping", "grocery", "utilities", "fintech", "rupay-upi"),
        "lifetime-free": ("beginner", "student", "secured", "rupay-upi", "fintech"),
        "travel": ("airline", "hotel", "railway", "low-forex", "domestic-lounge"),
        "fuel": ("railway", "co-branded", "utilities", "low-fee", "cashback"),
        "rewards": ("co-branded", "hotel", "insurance", "education", "premium"),
        "beginner": ("student", "secured", "lifetime-free", "fintech", "rupay-upi"),
        "utilities": ("rent", "insurance", "education", "cashback", "rupay-upi"),
        "premium": ("super-premium", "hotel", "airline", "international-lounge", "low-forex"),
        "rupay-upi": ("fintech", "cashback", "lifetime-free", "grocery", "co-branded"),
        "online-shopping": ("cashback", "co-branded", "fintech", "entertainment", "dining"),
        "domestic-lounge": ("international-lounge", "travel", "railway", "airline", "hotel"),
        "low-forex": ("travel", "airline", "hotel", "international-lounge", "secured"),
        "dining": ("entertainment", "cashback", "grocery", "rewards", "travel"),
        "health-wellness": ("insurance", "utilities", "grocery", "cashback"),
        "secured": ("student", "beginner", "lifetime-free", "low-forex"),
        "co-branded": ("airline", "hotel", "railway", "fintech", "online-shopping"),
        "education": ("utilities", "rent", "insurance", "student"),
        "rent": ("utilities", "insurance", "education", "rewards"),
        "insurance": ("utilities", "rent", "education", "health-wellness"),
        "railway": ("travel", "fuel", "co-branded", "domestic-lounge"),
        "grocery": ("cashback", "dining", "utilities", "rupay-upi"),
        "hotel": ("airline", "travel", "premium", "co-branded"),
        "student": ("beginner", "secured", "lifetime-free", "education"),
        "fintech": ("rupay-upi", "co-branded", "cashback", "beginner"),
    }
    cat_by_id = {c["id"]: c for c in CATEGORIES}
    published_ids = {c["id"] for c in CATEGORIES if any(category_match(card, c) for card in CARDS)}
    rel_links = [f'<a href="{ORIGIN}/categories/{cid}/">{html.escape(category_title(cat_by_id[cid]))}</a>' for cid in related_cat_map.get(category["id"], ()) if cid in cat_by_id and cid in published_ids and cid != category["id"]]
    rel_html = f'<p class="muted"><strong>Related categories:</strong> {" · ".join(rel_links)}</p>' if rel_links else ""
    extra_guide_note = ""
    if category["id"] == "rupay-upi":
        extra_guide_note = f'<p class="muted"><strong>Upcoming change:</strong> <a href="{ORIGIN}/guides/news/hdfc-upi-rupay-cashpoints-jan-2027/">HDFC UPI RuPay CashPoints change effective 1 Jan 2027</a> · <a href="{ORIGIN}/guides/best-rupay-upi-credit-cards-india/">RuPay UPI guide</a></p>'
    elif category["id"] in ("fintech", "student", "secured"):
        extra_guide_note = f'<p class="muted"><strong>Popular guides:</strong> <a href="{ORIGIN}/guides/best-first-credit-cards-india/">Best first credit cards</a> · <a href="{ORIGIN}/guides/best-rupay-upi-credit-cards-india/">Best RuPay UPI cards</a></p>'
    elif category["id"] in ("premium", "super-premium"):
        extra_guide_note = f'<p class="muted"><strong>Access guide:</strong> <a href="{ORIGIN}/restricted-cards/">Invite-only card directory</a> · <a href="{ORIGIN}/guides/invite-only-credit-cards/">How invite-only cards work</a></p>'
    cat_tools_line = f'<p class="muted">Spot excluded merchant categories with the <a href="{ORIGIN}/mcc-checker/">MCC &amp; QR checker</a>, check lounge eligibility in the <a href="{ORIGIN}/lounge-checker/">lounge checker</a>, or track recent issuer revisions on <a href="{ORIGIN}/guides/news/">card news &amp; updates</a>.</p>{rel_html}{extra_guide_note}'
    crumb_parent = f'<a href="{ORIGIN}/lounges/">Airport lounge cards</a> / Domestic' if category["id"] == "domestic-lounge" else f'<a href="{ORIGIN}/catalog/">Credit cards</a> / {html.escape(category_title(category))}'
    body = (f'<nav class="card-breadcrumb" aria-label="Breadcrumb">{crumb_parent}</nav>'
            f'<h1>{html.escape(cat_h1)}</h1><p>{html.escape(description)}</p>{intent_callout}'
            f'<div class="page-jumps"><a href="#card-list">See {len(matches)} matching cards ↓</a></div>'
            f'{category_research(category["id"], ORIGIN)}{examples}'
            f'<p class="muted">Details checked against issuer or official partner sources{checked_meta}.</p>'
            f'{card_links(matches, "categories-" + category["id"], placeholder=cat_placeholder, initial_limit=24)}{cat_tools_line}')
    cat_schema = None
    if category["id"] == "domestic-lounge":
        cat_schema = {"@context": "https://schema.org", "@graph": [
            {"@type": "WebPage", "name": cat_page_title, "description": description, "url": f'{ORIGIN}/categories/{category["id"]}/', "inLanguage": "en-IN", "publisher": ORG_SCHEMA},
            {"@type": "ItemList", "name": cat_h1, "numberOfItems": len(matches), "itemListElement": [
                {"@type": "ListItem", "position": i, "name": c["name"], "url": f'{ORIGIN}/cards/{c["id"]}/'}
                for i, c in enumerate(matches[:30], 1)
            ]},
        ]}
    write(Path("categories") / category["id"], page(cat_page_title, description, f'{ORIGIN}/categories/{category["id"]}/', destination, body, structured_data=cat_schema))

comparison_links = []
comparison_posts = []
priority_by_pair = {frozenset((row['cardA'], row['cardB'])): row for row in TOP_COMPARISONS}
comparison_routes = [(row['pairSlug'], row['cardA'], row['cardB'], None) for row in comparison_pairs]
for row in comparison_pairs:
    preferred = priority_by_pair.get(frozenset((row['cardA'], row['cardB'])))
    canonical_slug = preferred['slug'] if preferred else row['pairSlug']
    reverse_slug = reverse_comparison_slug(row['pairSlug'])
    if reverse_slug and reverse_slug != canonical_slug:
        fallback = {'slug': canonical_slug, 'cardA': row['cardA'], 'cardB': row['cardB']}
        comparison_routes.append((reverse_slug, row['cardA'], row['cardB'], preferred or fallback))
comparison_routes += [(row['slug'], row['cardA'], row['cardB'], row) for row in TOP_COMPARISONS]
comparison_routes += [(alias, row['cardA'], row['cardB'], row) for row in TOP_COMPARISONS for alias in row.get('aliases', [])]
for row in TOP_COMPARISONS:
    aliases = [
        f"{row['cardA']}-vs-{row['cardB']}",
        f"{row['cardB']}-vs-{row['cardA']}",
        reverse_comparison_slug(row['slug']),
        *(row.get('aliases', [])),
        *(reverse_comparison_slug(alias) for alias in row.get('aliases', [])),
    ]
    comparison_routes += [(alias, row['cardA'], row['cardB'], row) for alias in dict.fromkeys(aliases) if alias and alias != row['slug']]
comparison_canonicals = []
pruned_comparison_urls = set()
# White-label partner and affinity skins whose fees, rewards and key perks
# mirror an indexed canonical base card in the same issuer family.
CLONE_CARD_IDS = frozenset({
    # SBI Card PRIME partner bank variants (canonical: sbi-prime)
    "sbi-bom-sbi-card-prime",
    "sbi-uco-bank-sbi-card-prime",
    "sbi-psb-sbi-card-prime",
    "sbi-city-union-bank-sbi-card-prime",
    "sbi-karnataka-bank-sbi-card-prime",
    "sbi-south-indian-bank-sbi-card-prime",
    # SBI Card SimplySAVE partner bank variants (canonical: sbi-simplysave)
    "sbi-bom-simplysave-sbi-card",
    "sbi-uco-bank-simplysave-sbi-card",
    "sbi-psb-simplysave-sbi-card",
    "sbi-city-union-bank-simplysave-sbi-card",
    "sbi-karnataka-bank-simplysave-sbi-card",
    "sbi-south-indian-bank-simplysave-sbi-card",
    # SBI Card ELITE & Doctor's partner variants (canonicals: sbi-elite, sbi-doctors-sbi-card)
    "sbi-uco-bank-sbi-card-elite",
    "sbi-card-kvb-sbi-card-elite",
    "sbi-doctors-ima-sbi-card",
    # BOBCARD identical-terms affinity/partner variants
    # (canonicals: bobcard-icai-exclusive-bobcard, bobcard-vikram-bobcard,
    #  bobcard-indian-coast-guard-rakshamah-bobcard, bobcard-pragati-bobcard)
    "bobcard-icsi-diamond-bobcard",
    "bobcard-cma-one-bobcard",
    "bobcard-ujjivan-sfb-platinum-bobcard",
    "bobcard-assam-rifles-the-sentinel-bobcard",
    "bobcard-ujjivan-sfb-elite-bobcard",
    "bobcard-nainital-bank-renaissance-bobcard",
    # City Union Bank SRH team skins mirror CSK twins with identical fees, rewards & network
    "city-union-bank-cub-srh-mastercard-world-credit-card",
    "city-union-bank-cub-srh-mastercard-platinum-credit-card",
    "city-union-bank-cub-srh-rupay-platinum-credit-card",
})
UNCONFIRMED_CARD_IDS = frozenset(
    card["id"]
    for card in CARDS
    if card.get("active", True)
    and (
        "not been confirmed" in (card.get("rewardCalculationNote") or "").lower()
        or "could not be confirmed" in (card.get("rewardLine") or "").lower()
    )
)
PRUNED_CARD_IDS = CLONE_CARD_IDS | UNCONFIRMED_CARD_IDS
# Issuers with only 1–2 cards and under ~200 rendered words stay browsable via
# catalog and card links but opt out of indexing until issuer depth grows.
THIN_ISSUER_SLUGS = frozenset({
    "indian-bank",
    "utkarsh-small-finance-bank",
    "csb-bank",
    "karur-vysya-bank",
})
priority_card_ids = {card_id for row in TOP_COMPARISONS for card_id in (row["cardA"], row["cardB"])}
assert not (PRUNED_CARD_IDS & priority_card_ids), f"Refusing to prune TOP_COMPARISONS card: {PRUNED_CARD_IDS & priority_card_ids}"

comparison_styles = (ROOT / 'scripts/templates/comparison.css').read_text()
shutil.copyfile(ROOT / 'scripts/templates/comparison-calculator.js', BUILD / 'comparison-calculator.js')
seen_comparison_routes = set()
for route_slug, left_id, right_id, custom in comparison_routes:
    if not valid_comparison_route(route_slug, left_id, right_id, cards_by_id):
        print(f"Skipping malformed or unknown comparison route: {route_slug!r}", file=sys.stderr)
        continue
    if route_slug in seen_comparison_routes:
        continue
    seen_comparison_routes.add(route_slug)
    primary = custom or priority_by_pair.get(frozenset((left_id, right_id)))
    left, right = (cards_by_id[primary['cardA']], cards_by_id[primary['cardB']]) if primary else (cards_by_id[left_id], cards_by_id[right_id])
    meta = generateComparisonSeoMeta(left, right, primary or {'slug': route_slug}, ORIGIN)
    if route_slug == 'hdfc-regalia-gold-vs-axis-atlas':
        meta['title'] = 'HDFC Regalia Gold vs Axis Atlas: Fees & Travel Rewards | FindMyBest.cards'
        meta['h1'] = 'HDFC Regalia Gold vs Axis Atlas: Compare Fees and Travel Rewards'
        meta['metaDescription'] = 'Compare HDFC Regalia Gold and Axis Atlas in this card-order-specific guide to annual fees, travel rewards, lounge access and transfer conditions.'
    elif route_slug == 'airtel-axis-vs-swiggy-hdfc':
        meta['title'] = 'Airtel Axis vs HDFC Swiggy: Cashback & Monthly Caps | FindMyBest.cards'
        meta['h1'] = 'Airtel Axis vs HDFC Swiggy: Compare Cashback and Caps'
        meta['metaDescription'] = 'Compare Airtel Axis and HDFC Swiggy in this card-order-specific guide to eligible cashback categories, monthly caps and annual fees.'
    canonical = meta['canonicalUrl']
    destination = f'{ORIGIN}/compare/'
    extra = render_comparison(f'{left_id}-vs-{right_id}', left, right)
    review = review_for(left, right)
    display_custom = {**(primary or {}), 'note': review[1]['summary']} if review else primary
    if route_slug != meta['slug']:
        stub_description = compact_copy(meta['metaDescription'], 160)
        stub_graph = [
            {'@type': 'WebPage', '@id': canonical, 'url': canonical, 'name': meta['title'], 'description': stub_description, 'isPartOf': {'@id': ORIGIN + '/#website'}},
            *[{'@type': 'FinancialProduct', '@id': f'{ORIGIN}/cards/{c["id"]}/#product', 'name': c['name'], 'brand': {'@type': 'Organization', 'name': c['issuer']}, 'feesAndCommissionsSpecification': fee_copy(c), 'url': f'{ORIGIN}/cards/{c["id"]}/'} for c in (left, right)],
        ]
        stub_schema = json.dumps({'@context': 'https://schema.org', '@graph': stub_graph}, ensure_ascii=False).replace('<', '\\u003c')
        thumbs = ''.join(
            f'<img src="{html.escape(c["imageUrl"], quote=True)}" alt="{html.escape(c["name"], quote=True)}" width="120" height="76" loading="eager" decoding="async">'
            for c in (left, right) if c.get('imageUrl')
        )
        thumb_row = f'<div class="thumbs">{thumbs}</div>' if thumbs else ''
        alias_html = (
            f'<!doctype html><html lang="en-IN"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<meta name="robots" content="noindex, follow">'
            f'{font_links()}'
            f'<title>{html.escape(meta["title"])}</title>'
            f'<meta name="description" content="{html.escape(stub_description, quote=True)}">'
            f'<link rel="canonical" href="{html.escape(canonical, quote=True)}">'
            f'<meta property="og:url" content="{html.escape(canonical, quote=True)}">'
            f'<script type="application/ld+json">{stub_schema}</script>'
            f'<style>body{{margin:0;min-height:100vh;display:grid;place-items:center;padding:24px;background:#f3f5f9;color:#111318;font:16px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",Inter,system-ui,sans-serif}}'
            f'main{{max-width:540px;width:100%;background:#fff;border:1px solid #e5e8ef;border-radius:24px;padding:32px;text-align:center}}'
            f'.thumbs{{display:flex;justify-content:center;gap:14px;margin-bottom:20px}}.thumbs img{{width:120px;height:76px;object-fit:contain}}'
            f'h1{{margin:0 0 10px;font-size:24px;line-height:1.2;letter-spacing:-.025em}}p{{margin:0 0 22px;color:#626873}}'
            f'.cta{{display:inline-block;background:#0862d0;color:#fff;text-decoration:none;padding:12px 22px;border-radius:999px;font-weight:600}}'
            f'.back{{display:inline-block;margin-top:16px;color:#0862d0;font-size:14px;text-decoration:none}}</style></head>'
            f'<body><main>{thumb_row}<h1>{html.escape(left["name"])} vs {html.escape(right["name"])}</h1>'
            f'<p>This comparison lives at a single preferred address so fees and terms stay in one place.</p>'
            f'<a class="cta" href="{html.escape(canonical, quote=True)}">Open the canonical comparison →</a>'
            f'<br><a class="back" href="{ORIGIN}/compare/">← Browse all comparisons</a></main></body></html>'
        )
        write(Path('compare') / route_slug, alias_html)
        continue
    body, schema = render_comparison_page(left, right, meta, CARDS, display_custom, extra,
                                          render_priority_comparison(left, right))
    head = f'<style>{comparison_styles}</style>'
    if 'data-comparison-calculator' in body:
        head += f'<script defer src="{ORIGIN}/comparison-calculator.js"></script>'
    write(Path('compare') / route_slug, page(meta['title'], meta['metaDescription'], canonical, destination, body, structured_data=schema, head_extra=head))
    comparison_canonicals.append(canonical)
    if left['id'] in PRUNED_CARD_IDS or right['id'] in PRUNED_CARD_IDS:
        pruned_comparison_urls.add(canonical)
    comparison_posts.append({'slug':route_slug,'title':f'{left["name"]} vs {right["name"]}','description':comparison_excerpt(left, right),'priorityRank':next((i for i,row in enumerate(TOP_COMPARISONS) if row['slug']==route_slug),None),'url':canonical,'destination':destination,'body':body,'category':'Card comparisons','verifiedOn':max(left.get('verifiedOn') or '', right.get('verifiedOn') or '') or None,'artwork':[{'url':card['imageUrl'],'name':card['name']} for card in (left,right) if card.get('imageUrl')]})
    comparison_links.append(f'<li><a href="{canonical}">{html.escape(left["name"])} vs {html.escape(right["name"])}</a></li>')

priority_order = {row['slug']: i for i, row in enumerate(TOP_COMPARISONS)}
comparison_posts.sort(key=lambda post: (0, priority_order[post['slug']]) if post['slug'] in priority_order else (1, post['slug']))
comparison_links = [f'<li><a href="{post["url"]}">{html.escape(post["title"])}</a></li>' for post in comparison_posts]

compare_latest = max((post.get('verifiedOn') or '' for post in comparison_posts), default='')
compare_checked = f' · Latest source check {time_tag(compare_latest)}' if compare_latest else ''
compare_description = f"Browse {len(comparison_canonicals)} maintained Indian credit card comparisons with fees, reward scenarios, exclusions and issuer sources."
compare_body = f'<h1>Indian credit card comparisons</h1><p>{html.escape(compare_description)}</p><p class="muted">Priority matchups and maintained editorial pairings{compare_checked}. Estimates do not guarantee approval or savings.</p><button hidden type="button" class="cta" data-compare-cards>Choose 2 or 3 cards to compare →</button><section class="pair-directory" data-directory="comparisons" data-initial-limit="24">{directory_controls("Search comparisons", "e.g. SBI Cashback or Millennia")}<ul>{"".join(comparison_links)}</ul></section>{topic_cluster_links(card_limit=3, comparison_limit=8)}{discovery_links(CARDS, comparisons=TOP_COMPARISONS[:8], card_limit=4)}{editorial_trust_links()}'
write(Path('compare'), page('Compare Indian credit cards side by side | FindMyBest.cards',compare_description,f'{ORIGIN}/compare/',f'{ORIGIN}/compare/sbi-cashback-vs-hdfc-millennia/',compare_body))

# Static-host bridge: the backend makes the authoritative destination decision and records placement.
api_origin = os.environ.get('CARDIQ_API_ORIGIN', 'https://api.findmybest.cards').rstrip('/')
for card in CARDS:
    endpoint = f'{api_origin}/api/go/{card["id"]}'
    script_target = json.dumps(endpoint).replace('<','\\u003c')
    go_canonical = f'{ORIGIN}/go/{card["id"]}/'
    go_title = f'Continue to {card["name"]} | FindMyBest.cards'
    go_description = f'Continue from FindMyBest.cards to the official {card["name"]} application page.'
    issuer_label = html.escape(card.get('issuer') or 'the issuer')
    card_back = f'{ORIGIN}/cards/{quote(card["id"])}/'
    write(Path('go') / card['id'], f'<!doctype html><html lang="en-IN"><head><meta charset="utf-8"><meta name="robots" content="noindex, nofollow"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(go_title)}</title><meta name="description" content="{html.escape(go_description, quote=True)}"><link rel="canonical" href="{html.escape(go_canonical, quote=True)}"><style>body{{margin:0;min-height:100vh;display:grid;place-items:center;padding:24px;background:#f3f5f9;color:#111318;font:16px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",Inter,system-ui,sans-serif}}main{{max-width:460px;width:100%;background:#fff;border:1px solid #e5e8ef;border-radius:24px;padding:32px;text-align:center}}h1{{margin:0 0 8px;font-size:22px;letter-spacing:-.02em}}p{{margin:0 0 20px;color:#626873;font-size:14px}}.cta{{display:inline-block;background:#0862d0;color:#fff;text-decoration:none;padding:12px 22px;border-radius:999px;font-weight:600}}.back{{display:inline-block;margin-top:14px;color:#0862d0;font-size:14px;text-decoration:none}}</style></head><body><main><h1>Redirecting to {issuer_label}…</h1><p>Opening {html.escape(card["name"])}. The issuer decides eligibility and approval. FindMyBest.cards may earn a commission through a partner link.</p><a class="cta" href="{html.escape(endpoint,quote=True)}" rel="sponsored nofollow noopener">Continue to {issuer_label}</a><br><a class="back" href="{html.escape(card_back, quote=True)}">← Back to card details</a><script>location.replace({script_target}+location.search)</script><noscript><p>Use the button above to continue. Placement tracking is unavailable without JavaScript.</p></noscript></main></body></html>')

# A verification history is useful and accurate; it must not be presented as a launch date.
verification_dates = sorted({card.get("verifiedOn") for card in CARDS if card.get("verifiedOn")}, reverse=True)
update_links = []
for verified_on in verification_dates:
    matches = [card for card in CARDS if card.get("verifiedOn") == verified_on]
    date_label = human_date(verified_on)
    description = f"See {len(matches)} Indian credit card records whose issuer or official-partner details FindMyBest.cards checked on {date_label}."
    rows_html = "".join(
        f'<tr><th scope="row"><a href="{ORIGIN}/cards/{quote(card["id"])}/">{html.escape(card["name"])}</a></th>'
        f'<td>{html.escape(card["issuer"])}</td><td>{html.escape(fee_copy(card))}</td>'
        f'<td>{listing_action(card, "updates-" + verified_on)}</td></tr>'
        for card in matches
    )
    table_html = (
        '<div class="table-scroll"><table><caption>Catalogue records checked on this date</caption>'
        '<thead><tr><th scope="col">Card</th><th scope="col">Issuer</th><th scope="col">Annual fee</th><th scope="col">Status</th></tr></thead>'
        f'<tbody>{rows_html}</tbody></table></div>'
    )
    body = f'<nav class="card-breadcrumb" aria-label="Breadcrumb"><a href="{ORIGIN}/updates/">Catalogue updates</a> / {html.escape(date_label)}</nav><h1>Card details checked on {time_tag(verified_on)}</h1><p>{html.escape(description)}</p><p class="muted">This is a verification date, not necessarily a product launch or benefit-change date.</p>{table_html}'
    write(Path("updates") / verified_on, page(f"Credit card catalogue checks: {date_label} | FindMyBest.cards", description, f"{ORIGIN}/updates/{verified_on}/", f"{ORIGIN}/guides/news/", body))
    examples = " · ".join(
        f'<a href="{ORIGIN}/cards/{quote(card["id"])}/">{html.escape(card.get("shortName") or card["name"])}</a>'
        for card in matches[:2]
    ) or "—"
    update_links.append(f'<tr><th scope="row"><a href="{ORIGIN}/updates/{verified_on}/">{time_tag(verified_on)}</a></th><td>{len(matches)}</td><td>{examples}</td></tr>')
updates_description = "Browse dated Indian credit-card source checks by review date, with direct links to card records and issuer terms."
updates_body = f'''<h1>FindMyBest.cards catalogue source-check history</h1>
<p>{html.escape(updates_description)}</p>
<p>This log records when a card detail was checked against its linked issuer or official partner source. It does not mean a product launched or a benefit changed on that date. A more recent date also does not guarantee that terms remain unchanged today.</p>
<h2>Browse card records by source-check date</h2>
<div class="table-scroll"><table><caption>Catalogue records grouped by the date their linked sources were checked</caption><thead><tr><th scope="col">Source-check date</th><th scope="col">Records</th><th scope="col">Example card pages</th></tr></thead><tbody>{"".join(update_links)}</tbody></table></div>
<h2>How to use this history</h2><ol><li>Open a dated group to see the card records checked during that review.</li><li>Open an individual card page to read listed benefits, exclusions and direct issuer or partner source links.</li><li>Confirm the terms on the issuer page before applying. The issuer’s current terms control if a source or catalogue record has changed.</li></ol>
<p>For announced launches and benefit changes, use the <a href="{ORIGIN}/guides/news/">sourced credit-card news archive</a>. For the research process and downloadable source-linked data, read the <a href="{ORIGIN}/methodology/">FindMyBest.cards methodology</a>.</p>'''
write(Path("updates"), page("Indian credit card catalogue updates | FindMyBest.cards", updates_description, f"{ORIGIN}/updates/", f"{ORIGIN}/guides/news/", updates_body))

def _lounge_text(card):
    return " ".join([*(card.get("loungeBenefits") or []), *[line for line in card.get("highlights", []) if "lounge" in line.lower()]])


def _lounge_note(card):
    candidates = [*(card.get("loungeBenefits") or []), *[line for line in card.get("highlights", []) if "lounge" in line.lower()]]
    for line in candidates:
        clean = re.sub(r"\s+", " ", re.sub(r";\s*$", "", re.sub(r"\.;", ".", str(line)))).strip()
        if "lounge" in clean.lower():
            if len(clean) > 155:
                clean = clean[:152].rsplit(" ", 1)[0].rstrip(",;:") + "…"
            return clean
    return card.get("rewardLine", "")


def _lounge_tags(card):
    txt = _lounge_text(card).lower()
    cleaned = re.sub(r"(?:does not|doesn.t|no)\s+(?:include|offer|have)?\s*(?:free|complimentary)?\s*(?:overseas|international)[^.;]*", "", txt)
    has_i = ("does not include free overseas" not in txt) and any(k in cleaned for k in ("international", "overseas", "outside india", "global lounge", "priority pass"))
    has_d = "domestic" in txt or "india" in txt or not has_i
    tags = []
    if has_d:
        tags.append("domestic")
    if has_i:
        tags.append("international")
    if card.get("annualFeeAmount") == 0 or "lifetime free" in str(card.get("feeType", "")).lower():
        tags.append("ltf")
    if "spend" in txt and "no spend" not in txt:
        tags.append("spend")
    return tags


def _lounge_badges(tags):
    items = []
    if "domestic" in tags and "international" in tags:
        items.append(("Domestic & Intl", ""))
    elif "international" in tags:
        items.append(("International", ""))
    elif "domestic" in tags:
        items.append(("Domestic", "neutral"))
    if "ltf" in tags:
        items.append(("Lifetime free", "neutral"))
    elif "spend" in tags:
        items.append(("Min. spend", "amber"))
    return items


lounge_cards = [card for card in CARDS if has_current_lounge(card)]
lounge_tags_map = {card["id"]: _lounge_tags(card) for card in lounge_cards}
lounge_notes_map = {card["id"]: _lounge_note(card) for card in lounge_cards}
lounge_badges_map = {card["id"]: _lounge_badges(lounge_tags_map[card["id"]]) for card in lounge_cards}
lounge_filters = [
    ("all", f"All ({len(lounge_cards)})"),
    ("domestic", f"Domestic ({sum(1 for t in lounge_tags_map.values() if 'domestic' in t)})"),
    ("international", f"International ({sum(1 for t in lounge_tags_map.values() if 'international' in t)})"),
    ("ltf", f"Lifetime free ({sum(1 for t in lounge_tags_map.values() if 'ltf' in t)})"),
    ("spend", f"Min. spend ({sum(1 for t in lounge_tags_map.values() if 'spend' in t)})"),
]
lounge_description = f"Compare {len(lounge_cards)} Indian credit cards with domestic or international airport lounge access, visit caps and spend requirements."
lounge_body = f'''<section class="tool-hero">
<h1>Airport lounge credit cards in India</h1>
<p class="tool-hero-sub">{len(lounge_cards)} Indian credit cards with domestic or international airport lounge access.</p>
<div class="lounge-hero-actions">
<a class="cta" href="{ORIGIN}/lounge-checker/">Check if your card qualifies →</a>
</div>
<p class="tool-privacy-line">Access depends on airport, terminal, network, spend thresholds and quarterly limits — confirm issuer terms before travelling.</p>
</section>
{card_links(lounge_cards, "lounges", notes=lounge_notes_map, placeholder="e.g. HDFC Regalia Gold", initial_limit=24, tags=lounge_tags_map, badges=lounge_badges_map, filters=lounge_filters, compact=True)}'''
lounge_title = "Airport Lounge Credit Cards in India | FindMyBest.cards"
lounge_schema = {"@context": "https://schema.org", "@graph": [
    {"@type": "WebPage", "name": lounge_title, "description": lounge_description, "url": f"{ORIGIN}/lounges/", "inLanguage": "en-IN", "publisher": ORG_SCHEMA},
    {"@type": "ItemList", "name": "Airport lounge credit cards in India", "numberOfItems": len(lounge_cards), "itemListElement": [
        {"@type": "ListItem", "position": i, "name": c["name"], "url": f'{ORIGIN}/cards/{c["id"]}/'}
        for i, c in enumerate(lounge_cards[:30], 1)
    ]},
]}
write(Path("lounges"), page(lounge_title, lounge_description, f"{ORIGIN}/lounges/", f"{ORIGIN}/categories/travel/", lounge_body, structured_data=lounge_schema))

restricted_cards = [(card, access) for card in CARDS
                    if (access := restricted_access(card)) and access["accessType"] == "invite-only"]
restricted_rows = "".join(
    f'<tr><th scope="row"><a href="{ORIGIN}/cards/{html.escape(card["id"])}/">{html.escape(card["name"])}</a></th>'
    f'<td>{html.escape(card["issuer"])}</td><td>{html.escape(access["accessLabel"])}</td>'
    f'<td>{html.escape(fee_copy(card))}</td><td>{time_tag(card.get("verifiedOn"))}</td></tr>'
    for card, access in restricted_cards
)
restricted_description = f"Directory of {len(restricted_cards)} invitation-only Indian credit cards with issuer-confirmed access rules, annual fees plus 18% GST and checked dates."
restricted_body = f'''<h1>Invite-only credit card directory (India)</h1><p>{html.escape(restricted_description)}</p>
<p>Not sure how invitation, relationship and partner routes differ? Read <a href="{ORIGIN}/guides/invite-only-credit-cards/">how invite-only credit cards work in India</a>.</p>
<p class="muted">These cards are excluded from the FindMyBest.cards general quiz because access cannot be assumed. An invitation, relationship or listed customer segment does not guarantee approval; the issuing bank decides eligibility.</p>
<div class="table-scroll"><table><caption>Invitation-only cards tracked in the catalogue</caption><thead><tr><th scope="col">Card</th><th scope="col">Issuer</th><th scope="col">Access route</th><th scope="col">Annual fee</th><th scope="col">Checked</th></tr></thead><tbody>{restricted_rows}</tbody></table></div>'''
write(Path("restricted-cards"), page("Invite-only card directory in India | FindMyBest.cards", restricted_description, f"{ORIGIN}/restricted-cards/", f"{ORIGIN}/guides/invite-only-credit-cards/", restricted_body))

guides = [
    ("new-credit-cards", "New credit cards and benefit changes in India", "Track Indian card announcements and issuer changes, with availability status, checked dates and links to original notices.", f"{ORIGIN}/guides/news/", "Use the issuer’s live application page for availability and the original notice for exact terms and effective dates."),
    ("invite-only-credit-cards", "How invite-only credit cards work in India", "Learn how invitation-only, relationship-based and partner-channel access differs, and what to verify before pursuing a card offer.", f"{ORIGIN}/restricted-cards/", "Ask the issuer to confirm the access route, product variant, fees and eligibility before relying on an invitation or partner offer."),
    ("close-credit-card-india", "How to close a credit card in India", "Learn the RBI closure timeline, delay penalty, steps to make a written request and how to escalate if your issuer does not close the account.", f"{ORIGIN}/guides/", "Pay or transfer outstanding balances, redeem rewards that may expire, use the issuer’s official closure channel and retain the closure acknowledgement. Never share an OTP, PIN or CVV with a caller."),
]
guide_posts = []
for guide_slug, guide_title, guide_description, destination, guidance in guides:
    canonical = f"{ORIGIN}/guides/{guide_slug}/"
    if guide_slug == "new-credit-cards":
        active_news = news_items()
        launch_items = [item for item in active_news if item.get("status") == "announcement"]
        change_items = [item for item in active_news if item.get("status") in {"upcoming", "effective"}]
        launch_rows = "".join(
            f'<tr><th scope="row"><a href="{ORIGIN}/guides/news/{quote(item["id"])}/">{html.escape(item["cardName"])}</a></th><td>{html.escape(item["statusLabel"])}</td><td>Checked {html.escape(item["verifiedOn"])}</td><td><a href="{html.escape(item["sourceUrl"], quote=True)}" target="_blank" rel="noopener noreferrer">{html.escape(item["sourceLabel"])} source</a></td></tr>'
            for item in launch_items[:6]
        ) or '<tr><td colspan="4">No active launch announcements are listed. Check the news archive for current notices.</td></tr>'
        change_links = "".join(
            f'<li><a href="{ORIGIN}/guides/news/{quote(item["id"])}/">{html.escape(item["headline"])}</a> — {html.escape(item["statusLabel"])}; checked {html.escape(item["verifiedOn"])}.</li>'
            for item in change_items[:5]
        )
        guide_body = f'''<h1>{html.escape(guide_title)}</h1><p>{html.escape(guide_description)}</p>
<p>A card announcement, an open application and a limited-time offer are different things. This guide separates issuer-confirmed product information from changes to cards customers already hold.</p>
<h2>Announced cards and access status</h2><p>Rows below come from the active, source-linked news records. “Invitation only” or a limited offer does not mean every applicant can apply or receive the advertised terms.</p>
<div class="table-scroll"><table><caption>Selected credit-card announcements and source status</caption><thead><tr><th scope="col">Card or product</th><th scope="col">Availability note</th><th scope="col">Source checked</th><th scope="col">Primary source</th></tr></thead><tbody>{launch_rows}</tbody></table></div>
<h2>Changes to existing cards</h2><p>These notices describe fee or benefit changes, rather than new products:</p><ul>{change_links}</ul>
<h2>Six checks before applying</h2><ol><li>Confirm applications are open on the issuer’s own site and that the variant matches the announcement.</li><li>Read the joining and renewal fee, GST and any fee-waiver spend requirement.</li><li>Check reward categories, transaction exclusions, caps and redemption value.</li><li>Separate a limited-period offer from ongoing card benefits and note the offer end date.</li><li>Check whether access is public, invitation-based, partner-channel or restricted to a customer segment.</li><li>Save the issuer’s terms and verify their effective date before deciding.</li></ol>
<p>FindMyBest.cards labels when a source was checked separately from when a change takes effect. Browse the <a href="{ORIGIN}/guides/news/">full issuer news archive</a>, compare <a href="{ORIGIN}/catalog/">sourced card details</a>, and read the <a href="{ORIGIN}/methodology/">research and correction policy</a>. Issuer terms remain authoritative.</p>'''
    elif guide_slug == "invite-only-credit-cards":
        access_labels = {
            "invite-only": ("Invitation-based", "The issuer or app presents an invitation to an eligible customer. Confirm it is genuine and applies to the exact variant."),
            "existing-relationship": ("Existing relationship", "The offer may be for current customers or cardholders. Ask whether it is a new application, upgrade or supplementary-card route."),
            "issuer-discretion": ("Issuer-selected access", "The issuer decides which customers can access the product. A catalogue listing alone does not establish personal eligibility."),
            "partner-channel": ("Partner or branch channel", "Applications may be handled by a partner bank, branch or named channel. Confirm the issuer, servicing route and current availability."),
            "segment-restricted": ("Customer-segment requirement", "A profession or service category may be required. The issuer verifies evidence and determines eligibility."),
        }
        access_records = [(card, restricted_access(card)) for card in CARDS if card.get("active", True) and restricted_access(card)]
        access_rows = []
        for kind, (label, explanation) in access_labels.items():
            matches = [(card, access) for card, access in access_records if access["accessType"] == kind]
            if not matches:
                continue
            examples = " · ".join(
                f'<a href="{ORIGIN}/cards/{quote(card["id"])}/">{html.escape(card.get("shortName") or card["name"])}</a>'
                for card, _ in matches[:2]
            )
            access_rows.append(f'<tr><th scope="row">{label}</th><td>{len(matches)} records</td><td>{explanation} Examples: {examples}</td></tr>')
        guide_body = f'''<h1>{html.escape(guide_title)}</h1><p>{html.escape(guide_description)}</p>
<p>“Invite-only” is one access route, not a synonym for every card that is hard to obtain. The table uses issuer or partner availability notes. These labels support research; only the issuer can confirm a person’s eligibility.</p>
<h2>How access routes differ</h2><div class="table-scroll"><table><caption>Access descriptions in the current catalogue records</caption><thead><tr><th scope="col">Route</th><th scope="col">Records</th><th scope="col">What to verify</th></tr></thead><tbody>{"".join(access_rows)}</tbody></table></div>
<h2>Questions to ask the issuer</h2><ul><li>Is this a new application, upgrade, supplementary card or invitation tied to my account?</li><li>Which exact variant, network, joining fee and annual fee apply?</li><li>What evidence is needed for a profession, relationship or partner-channel condition?</li><li>Do rewards, lounge access or welcome benefits differ for this route?</li><li>Where are the current terms and official application or acceptance page?</li></ul>
<p>An invitation does not guarantee approval or a particular credit limit. Do not pay an intermediary or share an OTP, PIN or CVV to obtain an offer. Browse the <a href="{ORIGIN}/restricted-cards/">restricted-access card directory</a> and check each card’s source links.</p>
<p class="muted">Access labels come from catalogue availability notes and may lag issuer changes. Ask the issuer to confirm the current route. FindMyBest.cards does not assess individual eligibility.</p>'''
    else:
        guide_body = f'<h1>{html.escape(guide_title)}</h1><p>{html.escape(guide_description)}</p><h2>What to do next</h2><p>{html.escape(guidance)}</p><p class="muted">Issuer terms and official service channels remain authoritative. FindMyBest.cards does not provide approval or legal advice.</p>'
    topic = "Card updates" if guide_slug == "new-credit-cards" else "Access & eligibility" if guide_slug == "invite-only-credit-cards" else "Card management"
    verified_on = (
        max((item["verifiedOn"] for item in active_news if item.get("verifiedOn")), default=None)
        if guide_slug == "new-credit-cards"
        else (max((card.get("verifiedOn") or "" for card, _ in access_records), default="") or None)
        if guide_slug == "invite-only-credit-cards"
        else (max((item.get("checkedOn") or "" for item in ISSUER_SUPPORT), default="") or None)
    )
    guide_posts.append({"slug": guide_slug, "title": guide_title, "description": guide_description, "url": canonical, "destination": destination, "body": guide_body, "category": topic, "verifiedOn": verified_on})

# High-intent editorial guides are generated from the same catalogue records as card pages.
# This keeps fees, card availability and card links synchronized when the catalogue changes.
category_by_id = {item["id"]: item for item in CATEGORIES}
editorial_guides = [
    ("best-cashback-credit-cards-india", "Best cashback credit cards in India", "cashback", "See how the same ₹10,000 shopping budget earns different rewards, and how Axis caps cashback on bills."),
    ("best-lifetime-free-credit-cards-india", "Best lifetime-free credit cards in India", "lifetime-free", "A zero annual fee lowers the cost of keeping a card, but rewards, exclusions and application eligibility still differ."),
    ("best-travel-credit-cards-india", "Best travel credit cards in India", "travel", "Compare airline and hotel rewards, lounge conditions, foreign-currency costs, redemption choices and annual fees."),
    ("best-fuel-credit-cards-india", "Best fuel credit cards in India", "fuel", "Compare eligible fuel outlets, reward caps, surcharge-waiver conditions and the spending needed to recover the annual fee."),
    ("best-rupay-upi-credit-cards-india", "Best RuPay credit cards for UPI in India", "rupay-upi", "Check UPI eligibility, merchant restrictions, reward exclusions, caps and the issuing bank behind each RuPay card."),
    ("best-first-credit-cards-india", "Best first credit cards in India", "beginner", "Compare straightforward fees, secured alternatives and documented benefits without treating a shortlist as an approval promise."),
]
for guide_slug, guide_title, category_id, guidance in editorial_guides:
    definition = category_by_id[category_id]
    matches = [card for card in CARDS if card.get("active", True) and card.get("applicationsOpen", True) and not restricted_access(card) and category_match(card, definition) and shortlist_matches(card, category_id)]
    examples = {
        "cashback": ("sbi-cashback-sbi", "hdfc-millennia-credit-card", "axis-axis-bank-ace-credit-card", "axis-airtel-axis-bank-credit-card"),
        "lifetime-free": ("au-lit-credit-card", "axis-scapia-axis-bank-credit-card", "axis-lic-axis-bank-rupay-credit-card"),
        "fuel": ("sbi-bpcl", "sbi-bpcl-octane"),
    }.get(category_id, ())
    matches.sort(key=lambda card: (
        examples.index(card["id"]) if card["id"] in examples else len(examples),
        -len(card.get("sourceUrls") or []), -len(card.get("highlights") or []), card["name"],
    ))
    shortlist = matches[:12]
    description = ("Compare cashback credit cards in India for online orders, Google Pay and Airtel bills. See what SBI, HDFC Millennia and Axis pay after caps and fees."
                   if category_id == "cashback" else
                   "Compare zero-fee cards with paid add-ons and spend-gated perks. Check AU LIT, Scapia Axis and LIC Axis fees and conditions."
                   if category_id == "lifetime-free" else
                   "Compare BPCL SBI Card and Octane fuel caps, surcharge relief and renewal fees, with a worked rupee break-even example."
                   if category_id == "fuel" else
                   f"Sourced FindMyBest.cards shortlist of {len(shortlist)} {category_title(definition).lower()} in India, with fees, benefits and important trade-offs to verify.")
    canonical = f"{ORIGIN}/guides/{guide_slug}/"
    destination = f"{ORIGIN}/categories/{category_id}/"
    is_cashback = category_id == "cashback"
    opening = cashback_spending_examples(ORIGIN) if is_cashback else f'<h2>How to choose</h2><p>{html.escape(guidance)}</p>'
    shortlist_heading = "<h2>What to check for each shortlisted card</h2>" if is_cashback else ""
    shortlist_cards = card_links(shortlist, guide_slug, notes=CASHBACK_CHECKS if is_cashback else None)
    full_cat_count = sum(1 for card in CARDS if category_match(card, definition))
    body = f'''<h1>{html.escape(guide_title)}</h1><p>{html.escape(description)}</p>
<p>Want to filter every tracked card in this category? <a href="{destination}">Browse all {full_cat_count} {html.escape(category_title(definition).lower())} →</a></p>
{opening}
{choosing_section(category_id)}
{cashback_card_comparison(ORIGIN) if is_cashback else ""}
{lifetime_free_examples(ORIGIN) if category_id == "lifetime-free" else ""}
{fuel_card_comparison(ORIGIN) if category_id == "fuel" else ""}
<p class="muted">This is an editorial shortlist, not a personalised recommendation or approval ranking. Cards in the worked examples appear first. Other cards are ordered by the number of sources and details available, not from best to worst. No issuer can pay to improve its position.</p>
{shortlist_heading}{shortlist_cards}<h2>Check before applying</h2><ul><li>Confirm the current fee, waiver threshold and applicable GST.</li><li>Check reward caps, excluded transactions and redemption value.</li><li>Open the card page to review dated issuer sources and FindMyBest.cards trade-offs.</li></ul>'''
    schema = {"@context": "https://schema.org", "@graph": [
        {"@type": "Article", "headline": guide_title, "description": description, "url": canonical, "inLanguage": "en-IN"},
        {"@type": "ItemList", "name": guide_title, "itemListElement": [
            {"@type": "ListItem", "position": index, "url": f'{ORIGIN}/cards/{card["id"]}/', "name": card["name"]}
            for index, card in enumerate(shortlist, 1)
        ]},
    ]}
    guide_verified_on = max(([card.get("verifiedOn") or "" for card in shortlist] + (["2026-12-22"] if is_cashback else [])), default="") or None
    guide_published_on = "2026-12-22" if is_cashback else guide_verified_on
    if is_cashback and guide_verified_on:
        schema["@graph"][0]["dateModified"] = max("2026-12-22", guide_verified_on)
        schema["@graph"][0]["datePublished"] = "2026-12-22"
    guide_posts.append({"slug": guide_slug, "title": guide_title, "description": guidance, "standfirst": description, "url": canonical, "destination": destination, "body": body, "category": "Choosing a card", "publishedOn": guide_published_on, "verifiedOn": guide_verified_on, "schema": schema, "artwork": [{"url": card["imageUrl"], "name": card["name"]} for card in shortlist if card.get("imageUrl")][:2]})

# Only publish issuer-specific closure pages where an official channel has been reviewed.
for support in ISSUER_SUPPORT:
    issuer = support["issuer"]
    product_name = issuer if issuer.lower().endswith("card") else f"{issuer} credit card"
    guide_slug = f'close-{slug(issuer)}-credit-card'
    canonical = f"{ORIGIN}/guides/{guide_slug}/"
    description = f"How to close {product_name} using official support and closure guidance checked by FindMyBest.cards on {support['checkedOn']}."
    phone = f'<li><strong>Customer care:</strong> <a href="tel:{html.escape(support["phone"].replace(" ", ""), quote=True)}">{html.escape(support["phone"])}</a></li>' if support.get("phone") else ""
    email = f'<li><strong>Email:</strong> <a href="mailto:{html.escape(support["email"], quote=True)}">{html.escape(support["email"])}</a></li>' if support.get("email") else ""
    closure = f'<li><a href="{html.escape(support["closureUrl"], quote=True)}">Official {html.escape(issuer)} closure guidance</a></li>' if support.get("closureUrl") else ""
    additional_sources = "".join(
        f'<li><a href="{html.escape(source["url"], quote=True)}">{html.escape(source["label"])}</a></li>'
        for source in support.get("additionalSources", [])
    )
    closure_steps = "".join(f'<li>{html.escape(step)}</li>' for step in support.get("procedure", []))
    closure_watchouts = "".join(f'<li>{html.escape(note)}</li>' for note in support.get("watchouts", []))
    body = f'''<h1>How to close {html.escape(product_name)}</h1><p>{html.escape(description)}</p>
<section aria-labelledby="issuer-closure-route"><h2 id="issuer-closure-route">{html.escape(issuer)} closure route</h2><ol>{closure_steps}</ol>
<h3>Official contact channels</h3><ul>{phone}{email}<li><a href="{html.escape(support['supportUrl'], quote=True)}">Official customer support from {html.escape(issuer)}</a></li>{closure}</ul></section>
<section aria-labelledby="issuer-closure-watchouts"><h2 id="issuer-closure-watchouts">Before and after you submit the request</h2><ul>{closure_watchouts}</ul></section>
<h2>Preparation checklist</h2><ul><li>Check billed and unbilled balances, pending instalments and any linked loan before requesting closure.</li><li>Redeem rewards you intend to use and move recurring payments or auto-debits to another card.</li><li>Save recent statements, the request reference and the issuer’s final closure acknowledgement.</li></ul>
<h2>Official sources and verification</h2><ul>{additional_sources}<li><a href="{html.escape(support['supportUrl'], quote=True)}">{html.escape(issuer)} support and current contact details</a></li></ul>
<p class="muted">Details checked {time_tag(support['checkedOn'])}. Issuer terms control and can change. Confirm the route and any card-specific fees or reward effects with the issuer before relying on this guide.</p>
<p class="muted">Blocking a card and closing its credit account are different actions. Never share a PIN, CVV or OTP with anyone contacting you.</p>'''
    guide_posts.append({"slug": guide_slug, "title": f"How to close {product_name}", "description": description, "url": canonical, "destination": f"{ORIGIN}/guides/close-credit-card-india/", "body": body, "category": "Card management", "verifiedOn": support.get("checkedOn") or None})

guide_posts.append(build_rule_change_report_post(news_items(), CARDS, ORIGIN, slug))
for post in guide_posts:
    write(Path("guides") / post["slug"], render_blog_article(post, guide_posts, ORIGIN, social_links(post["title"], post["url"])))
write(Path("guides"), render_blog_index(guide_posts + comparison_posts, ORIGIN, social_links("FindMyBest.cards Journal", f"{ORIGIN}/guides/")))
news_archive_html, news_posts = render_news_archive(ORIGIN, social_links("Credit card news and rule updates", f"{ORIGIN}/guides/news/"))
write(Path("guides") / "news", news_archive_html)
for news_post in news_posts:
    write(Path("guides") / "news" / news_post["slug"], render_blog_article(news_post, news_posts, ORIGIN, social_links(news_post["title"], news_post["url"])))

category_links = "".join(f'<li><a href="{ORIGIN}/categories/{category["id"]}/">{html.escape(category_title(category))}</a></li>' for category in published_categories)
issuer_links = "".join(f'<li><a href="{ORIGIN}/issuers/{slug(issuer)}/">{html.escape(issuer)} credit cards</a></li>' for issuer in issuers)
catalog_latest = max((card.get("verifiedOn") or "" for card in CARDS), default="")
catalog_checked = f'<p class="muted">Latest source check {time_tag(catalog_latest)} · {len(CARDS)} Indian credit cards indexed.</p>' if catalog_latest else ''
catalog_body = f'''<h1>Explore Indian credit cards</h1><p>Browse the sourced FindMyBest.cards catalogue by use case or issuer. Each card page brings together fees, rewards, important limitations, source links and a transparent editorial view.</p>
{catalog_checked}
<div class="browse-groups">
<details id="categories"><summary>Browse by category</summary><ul class="directory-choices">{category_links}</ul></details>
<details id="issuers"><summary>Browse by issuer</summary><ul class="directory-choices">{issuer_links}</ul></details>
</div>
<h2 class="all-cards-title">All cards</h2>{card_links(CARDS, "catalog", initial_limit=24)}
<div class="page-jumps"><a href="#card-list">Back to search ↑</a></div>
<p><a class="cta" href="{ORIGIN}/calculator/">Estimate annual card value</a></p>
<p><a href="{ORIGIN}/compare/">Head-to-head comparisons</a> · <a href="{ORIGIN}/updates/">Catalogue updates</a> · <a href="{ORIGIN}/lounges/">Airport lounge cards</a> · <a href="{ORIGIN}/restricted-cards/">Restricted-access cards</a> · <a href="{ORIGIN}/guides/">Credit card guides</a></p>
<p class="muted">Specialty categories: <a href="{ORIGIN}/categories/co-branded/">Co-branded</a> · <a href="{ORIGIN}/categories/fintech/">Fintech</a> · <a href="{ORIGIN}/categories/insurance/">Insurance</a> · <a href="{ORIGIN}/categories/railway/">Railway</a> · <a href="{ORIGIN}/categories/rent/">Rent</a> · <a href="{ORIGIN}/categories/student/">Student</a></p>
{topic_cluster_links(card_limit=4, comparison_limit=6)}
{discovery_links(CARDS, comparisons=TOP_COMPARISONS[:8], card_limit=4)}
'''
catalog_description = f"Browse {len(CARDS)} Indian credit cards by category and issuer, with sourced fees, benefits, limitations and editorial guidance."
catalog_body += editorial_trust_links()
write(Path("catalog"), page("Indian credit card catalogue | FindMyBest.cards", catalog_description, f"{ORIGIN}/catalog/", f"{ORIGIN}/compare/", catalog_body))

methodology_body = '''<h1>How FindMyBest.cards researches and ranks credit cards</h1>
<p>FindMyBest.cards helps Indian customers compare credit cards and understand the trade-offs before visiting an issuer. We may earn revenue when a customer continues to an application, but payment does not improve a card’s match score or editorial treatment.</p>
<h2>Sources and updates</h2><p>Fees, rewards, caps, exclusions and availability are documented from issuing-bank pages, key-fact statements, terms, and official co-brand partner pages. Every card shows its source links and the date its details were checked. Issuer terms remain authoritative.</p>
<h2>Editorial analysis</h2><p>FindMyBest.cards maintains a structured editorial assessment for every card: our take, who it suits, key strengths, trade-offs, verdict and useful alternatives. Editors review this layer when material card facts change. It does not use customer contact information, represent approval odds or replace financial advice.</p>
<h2>Recommendations and revenue</h2><p>Quiz matches use customer-selected priorities and catalogue attributes. Issuers cannot pay to increase a match score. Application approval, credit limits and final product terms are decided by the issuing bank.</p>
<h2>Corrections</h2><p>Benefits can change. Customers should verify the linked issuer terms before applying and can <a href="mailto:hi@findmybest.cards">email our editorial team</a> to report outdated information. Read more on our <a href="{ORIGIN}/about/">About page</a>, <a href="{ORIGIN}/privacy/">Privacy policy</a>, <a href="{ORIGIN}/terms/">Terms of use</a>, or follow updates on <a href="{SOCIAL_X_URL}" target="_blank" rel="noopener noreferrer me">X (@findMyBestCards)</a>.</p>
<h2>Recent research &amp; corrections log</h2>
<div class="table-scroll"><table><caption>Selected factual and methodology updates recorded in version control</caption><thead><tr><th scope="col">Date</th><th scope="col">Update</th></tr></thead><tbody>
<tr><td><time datetime="2026-12-28">28 Dec 2026</time></td><td>Published BOBCARD’s official 5 Jan 2027 revision notice (₹99 + GST cashback redemption fee, 2,000-point minimum, ₹100/₹150 round-down earn logic, 1%–3.5% + GST DCC fee, no EMI points, ₹8L Eterna milestone, higher replacement fees), updated Eterna/HPCL Energie/Prime, re-verified 7 top-searched stale cards (Times Black, IRCTC Platinum, IndianOil RBL XTRA incl. 1 Dec 2026 exclusions, Rubyx, Google Pay Flex, Emeralde, IDFC FIRST Power+), and replaced formulaic verdicts on 25 top-impression cards.</td></tr>
<tr><td><time datetime="2026-12-28">28 Dec 2026</time></td><td>Corrected AU Zenith+ to note that international spends earn no reward points alongside 0% forex markup effective 1 Dec 2026 (verified against AU Bank’s 24 Dec 2026 announcement), replaced 3 regional HDFC PDF URLs (Malayalam, Kannada, Hindi) with canonical English PDFs, re-verified SBI Card Google Pay Flex Pay-in-EMI terms (10.25%–25% p.a.), made 27 guide/comparison/tool titles evergreen ahead of 2027, expanded short category/issuer/news meta descriptions, and added contextual related-category links.</td></tr>
<tr><td><time datetime="2026-12-27">27 Dec 2026</time></td><td>Removed an erroneous “+ 18% GST” suffix from the ₹10,000 annual Samsung cashback cap on Samsung Axis Bank Signature, and flagged the live joining-fee discrepancy on IndusInd Bank Platinum RuPay (MITC lists ₹10,000; product page markets lifetime free).</td></tr>
<tr><td><time datetime="2026-12-27">27 Dec 2026</time></td><td>Replaced the HDFC /telugu/ Swiggy MITC link on Infinia &amp; Diners Club Black Metal with HDFC’s canonical English personal MITC PDF, pruned 3 exact City Union Bank SRH affinity clones (noindex, follow), tightened homepage/ELITE/2026–2027 report titles to ≤ 60 chars, enriched the Amex India issuer hub, cross-linked 6 specialty categories, and converted 17 heavy card images to WebP.</td></tr>
<tr><td><time datetime="2026-12-27">27 Dec 2026</time></td><td>Expanded indicative Indian MCC lookup to 106 apps/merchants and 10 everyday shop types with Hinglish aliases, and replaced templated verdicts on 40 top-searched card pages with card-specific fee, cap and trade-off takeaways.</td></tr>
<tr><td><time datetime="2026-12-27">27 Dec 2026</time></td><td>Re-verified 9 more major-issuer records against official pages, KFS PDFs and press releases: AU Zenith+ (0% forex markup &amp; Taj Epicure Preferred at ₹12L effective 1 Dec 2026), AU Zenith (3.49% forex effective 1 Oct 2026), Axis Bank HORIZON, Axis Bank SELECT, IndianOil Axis Bank (₹5,000/mo fuel cap &amp; ₹3.5L fee waiver), IDFC FIRST Select &amp; Classic (0% forex markup), Kotak White, and Kotak White Reserve.</td></tr>
<tr><td><time datetime="2026-12-27">27 Dec 2026</time></td><td>Re-verified SBI Card PRIME (quarterly lounge caps: max 2 domestic &amp; 2 international/qtr), AU Vetta (3.49% forex, 100 RP/txn utility cap, ₹50,000/qtr domestic lounge gate, 2 railway lounge visits/qtr), Amex SmartEarn, and Amex Membership Rewards against official issuer pages.</td></tr>
<tr><td><time datetime="2026-12-27">27 Dec 2026</time></td><td>Added indicative Indian brand/shop-type MCC tables, Top-25 lounge spend matrix, above-the-fold rupee verdicts on modeled comparisons, <code>/privacy/</code>, <code>/terms/</code>, and pruned duplicate bank-partner clones &amp; unconfirmed stubs from search indexing (<code>noindex, follow</code>).</td></tr>
<tr><td><time datetime="2026-12-27">27 Dec 2026</time></td><td>Replaced technical “cliff-fee” watchout labels with plain-English surcharge/limit wording and imported 19 verified official card faces.</td></tr>
<tr><td><time datetime="2026-12-25">25 Dec 2026</time></td><td>Added verified issuer-coverage card batch and withheld unconfirmed reward estimates instead of inferring rates.</td></tr>
<tr><td><time datetime="2026-12-20">20 Dec 2026</time></td><td>Refreshed 44 flagship card records, published the Nov 2026 – Jul 2027 Indian rule-change report, and updated AU Zenith+ zero-forex notice (10 Dec 2026 announcement).</td></tr>
<tr><td><time datetime="2026-12-16">16 Dec 2026</time></td><td>Re-verified HDFC Infinia Metal, HDFC Diners Club Black Metal, SBI Card ELITE, SBI BPCL, and SBI BPCL Octane against issuer MITCs and Dec 2026 fuel/transport fee notices.</td></tr>
<tr><td><time datetime="2026-12-12">12 Dec 2026</time></td><td>Updated 21 records including Axis Bank MAGNUS lounge/reward rules ahead of the 1 Jan 2027 revision, HDFC Tata Neu Infinity/Plus, and HDFC Regalia Gold.</td></tr>
</tbody></table></div>
<p class="muted">Methodology reviewed <time datetime="2026-12-27">27 December 2026</time>.</p>'''
methodology_body = methodology_body.replace("{ORIGIN}", ORIGIN).replace("{SOCIAL_X_URL}", SOCIAL_X_URL)
write(Path("methodology"), page("FindMyBest.cards editorial methodology and disclosures", "Learn how FindMyBest.cards sources card facts, generates editorial analysis, ranks recommendations and separates issuer revenue from match scores.", f"{ORIGIN}/methodology/", f"{ORIGIN}/catalog/", methodology_body))

about_body = f'''<h1>About FindMyBest.cards</h1>
<p>FindMyBest.cards is an independent Indian credit card research site built to make fees, reward caps, exclusions and lounge rules clear before you apply.</p>
<h2>Built from two decades of hands-on experience</h2>
<p>Our founder has around two decades of hands-on experience using credit cards in India—navigating fee waivers, reward-point redemptions, milestone rules, merchant category codes, airport lounge access criteria and issuer policy changes in everyday spending. FindMyBest.cards turns that practical perspective into structured comparisons and free client-side tools you can check directly against bank documents.</p>
<h2>How our research stays grounded</h2>
<ul>
<li><strong>Issuer-sourced facts:</strong> Every card page tracks fees, caps, exclusions and dated check notes linked to official bank pages or MITC documents.</li>
<li><strong>Explicit fee math:</strong> Membership fees are shown with applicable 18% GST, and points or miles are never treated as cash without a documented redemption route.</li>
<li><strong>Independent rankings:</strong> Issuers cannot pay to improve quiz match scores, comparison verdicts or tool results. Partner commissions help keep the site free and are disclosed on our <a href="{ORIGIN}/methodology/">methodology page</a>.</li>
<li><strong>Privacy-first tools:</strong> Quiz answers, QR scans in the MCC checker, saved wallets and lounge spend checks run in your browser with no login required.</li>
</ul>
<h2>Follow &amp; contact</h2>
<p>Follow card updates and rule changes on <a href="{SOCIAL_X_URL}" target="_blank" rel="noopener noreferrer me">X (@findMyBestCards)</a>, or email <a href="mailto:hi@findmybest.cards">hi@findmybest.cards</a> with corrections, outdated terms or feedback.</p>
<p class="muted">About page published <time datetime="2026-12-27">27 December 2026</time>. Issuer terms always control.</p>'''
about_schema = {"@context": "https://schema.org", "@graph": [{"@type": "AboutPage", "@id": f"{ORIGIN}/about/", "url": f"{ORIGIN}/about/", "name": "About FindMyBest.cards", "description": "Meet FindMyBest.cards: independent Indian credit card research built from nearly two decades of hands-on card experience, linked issuer MITCs and clear fees.", "inLanguage": "en-IN", "datePublished": "2026-12-27", "dateModified": "2026-12-27", "mainEntity": {"@id": f"{ORIGIN}/#organization"}}, ORG_SCHEMA]}
write(Path("about"), page("About FindMyBest.cards | Independent Indian Card Research", "Meet FindMyBest.cards: independent Indian credit card research built from nearly two decades of hands-on card experience, linked issuer MITCs and clear fees.", f"{ORIGIN}/about/", f"{ORIGIN}/methodology/", about_body, structured_data=about_schema, include_affiliate=False))

privacy_body = f'''<nav class="card-breadcrumb" aria-label="Breadcrumb"><a href="{ORIGIN}/">Home</a> / Privacy policy</nav>
<h1>Privacy policy</h1>
<p>FindMyBest.cards is designed so you can research credit cards and use every calculator or checker without creating an account or sharing your phone number or email.</p>
<h2>What stays on your device</h2>
<ul>
<li><strong>MCC &amp; QR Checker:</strong> Uploaded QR images and live camera frames are decoded inside your browser and are not uploaded to our servers.</li>
<li><strong>Saved wallet, lounge checks &amp; quiz progress:</strong> Cards you save to My Wallet, spend figures entered in the Lounge Checker, and in-progress quiz answers are stored locally in your browser’s <code>localStorage</code>. You can clear them anytime by clearing site data.</li>
<li><strong>No required sign-in:</strong> Browsing cards, reading comparisons, and running calculators never require registration.</li>
</ul>
<h2>What we process when you visit or contact us</h2>
<ul>
<li><strong>Standard server logs:</strong> Our hosting and CDN providers receive standard request metadata (such as IP address, browser type, requested URL, and timestamp) to serve pages reliably and protect against abuse.</li>
<li><strong>Email correspondence:</strong> If you email <a href="mailto:hi@findmybest.cards">hi@findmybest.cards</a> with a correction or question, we use your address only to reply and maintain card records. We do not sell or rent contact lists.</li>
<li><strong>External &amp; partner links:</strong> Outbound issuer or partner application links route through <code>/go/</code> (excluded from search indexing) and take you to third-party sites governed by their own privacy policies and terms.</li>
</ul>
<h2>Your choices &amp; updates</h2>
<p>You can block cookies or clear local browser storage at any time without breaking core research pages. Read our <a href="{ORIGIN}/terms/">terms of use</a> or <a href="{ORIGIN}/methodology/">editorial methodology</a> for how data and disclosures work. Questions about privacy can be sent to <a href="mailto:hi@findmybest.cards">hi@findmybest.cards</a>.</p>
<p class="muted">Privacy policy published <time datetime="2026-12-27">27 December 2026</time>.</p>'''
privacy_schema = {"@context": "https://schema.org", "@graph": [
    {"@type": "WebPage", "@id": f"{ORIGIN}/privacy/", "url": f"{ORIGIN}/privacy/", "name": "Privacy Policy | FindMyBest.cards", "description": "Read how FindMyBest.cards handles privacy: on-device QR scans, browser-stored wallets and quiz answers, no required logins, and minimal logs.", "inLanguage": "en-IN", "datePublished": "2026-12-27", "dateModified": "2026-12-27", "isPartOf": {"@id": f"{ORIGIN}/#website"}},
    {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": "Home", "item": f"{ORIGIN}/"}, {"@type": "ListItem", "position": 2, "name": "Privacy policy", "item": f"{ORIGIN}/privacy/"}]},
    ORG_SCHEMA,
]}
write(Path("privacy"), page("Privacy Policy | FindMyBest.cards", "Read how FindMyBest.cards handles privacy: on-device QR scans, browser-stored wallets and quiz answers, no required logins, and minimal logs.", f"{ORIGIN}/privacy/", f"{ORIGIN}/methodology/", privacy_body, structured_data=privacy_schema, include_affiliate=False))

terms_body = f'''<nav class="card-breadcrumb" aria-label="Breadcrumb"><a href="{ORIGIN}/">Home</a> / Terms of use</nav>
<h1>Terms of use</h1>
<p>By using FindMyBest.cards, you agree to these straightforward terms covering our independent Indian credit card research, tools, and outbound links.</p>
<h2>Informational research only</h2>
<p>FindMyBest.cards provides independent credit card comparisons, guides, and client-side calculators for general information. Nothing on this site is personal financial, legal, credit, or tax advice.</p>
<h2>Issuer terms always control</h2>
<p>Card fees (displayed with applicable 18% GST where noted), waiver thresholds, reward rates, monthly caps, MCC exclusions, lounge access spend criteria, and eligibility rules can change at any time. Always confirm live terms in the issuing bank’s MITC or official product page before applying or spending. Final credit approval and limits are decided solely by the issuing bank.</p>
<h2>Calculators &amp; estimates</h2>
<p>Outputs from the Value Calculator, Reward &amp; Transfer Calculator, My Wallet Picker, Lounge Checker, MCC &amp; QR Checker, and Card Finder Quiz are estimates derived from dated catalogue records and the inputs you enter. They do not guarantee rewards, lounge entry, surcharge waivers, or approval odds.</p>
<h2>Affiliate disclosure</h2>
<p>Some outbound links on FindMyBest.cards are partner links from which we may earn a commission at no extra cost to you. Compensation does not buy higher quiz match scores, better comparison verdicts, or preferred rankings. See our <a href="{ORIGIN}/methodology/">methodology and disclosures</a> for details.</p>
<h2>Trademarks, open data &amp; corrections</h2>
<ul>
<li>Card names, images, and trademarks belong to their respective banks and co-brand partners.</li>
<li>Our downloadable Indian MCC reference dataset (<code>/indian-mcc-codes.json</code>) is published under CC BY 4.0 with attribution to FindMyBest.cards.</li>
<li>Spotted an outdated fee or broken link? Email <a href="mailto:hi@findmybest.cards">hi@findmybest.cards</a> and we will review it promptly.</li>
</ul>
<p class="muted">Terms of use published <time datetime="2026-12-27">27 December 2026</time>. Also see our <a href="{ORIGIN}/privacy/">privacy policy</a>.</p>'''
terms_schema = {"@context": "https://schema.org", "@graph": [
    {"@type": "WebPage", "@id": f"{ORIGIN}/terms/", "url": f"{ORIGIN}/terms/", "name": "Terms of Use | FindMyBest.cards", "description": "Terms of use for FindMyBest.cards: independent credit card research, informational calculators, issuer-authoritative terms, and affiliate disclosures.", "inLanguage": "en-IN", "datePublished": "2026-12-27", "dateModified": "2026-12-27", "isPartOf": {"@id": f"{ORIGIN}/#website"}},
    {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": "Home", "item": f"{ORIGIN}/"}, {"@type": "ListItem", "position": 2, "name": "Terms of use", "item": f"{ORIGIN}/terms/"}]},
    ORG_SCHEMA,
]}
write(Path("terms"), page("Terms of Use | FindMyBest.cards", "Terms of use for FindMyBest.cards: independent credit card research, informational calculators, issuer-authoritative terms, and affiliate disclosures.", f"{ORIGIN}/terms/", f"{ORIGIN}/methodology/", terms_body, structured_data=terms_schema, include_affiliate=False))

def embedded_tool(route, title, initial_height):
    # Allow native scrolling until the same-origin React app is ready. Track
    # layout changes as results, validation messages and issuer filters change.
    camera = ' allow="camera"' if route == 'mcc-checker' else ''
    return f'''<style>
.tool-frame{{display:block;width:100%;height:{initial_height}px;border:0;border-radius:0;background:transparent}}
</style>
<script>
function fitToolFrame(frame){{
  const doc = frame.contentDocument;
  const root = doc && doc.getElementById('root');
  if (!root) return;
  doc.documentElement.classList.add('embedded-tool');
  const resize = () => {{
    const height = Math.ceil(Math.max(root.scrollHeight || 0, root.getBoundingClientRect().height || 0));
    if (height > 0) frame.style.height = (height + 8) + 'px';
  }};
  resize();
  [250, 800, 1600].forEach(ms => setTimeout(resize, ms));
  if (window.ResizeObserver) new ResizeObserver(resize).observe(root);
}}
</script>
<iframe class="tool-frame" title="{html.escape(title, quote=True)}"{camera} src="{ORIGIN}/#/{route}?embedded=1" loading="eager" onload="fitToolFrame(this)"></iframe>'''


calculator_body = f'''<h1>Credit card value calculator for India</h1>
<p>Estimate annual rewards after annual fees using your monthly spending. No login required.</p>
<section class="card" aria-label="Card value calculator">
{embedded_tool("calculator", "FindMyBest.cards credit card value calculator", 760)}
</section>
<section aria-labelledby="annual-value-method"><h2 id="annual-value-method">How to estimate annual card value</h2>
<p>Start with spending you already expect. Group it by category, estimate the eligible reward value for each group, and account for category caps and exclusions. Compare the result with the renewal fee. The live calculator uses broad reward ranges and lists fee-waiver matches, but does not include joining fees, GST on fees or interest in its estimate.</p>
<p><strong>Illustrative formula:</strong> monthly eligible spend × 12 × effective reward value, minus the annual fee and applicable 18% GST. This example is a separate rupee-value illustration, not an estimate for a named card.</p>
<div class="table-scroll"><table><caption>Illustrative 2% effective reward value with a ₹1,000 annual fee</caption><thead><tr><th scope="col">Eligible monthly spend</th><th scope="col">Eligible annual spend</th><th scope="col">Gross annual value at 2%</th><th scope="col">Fee plus 18% GST</th><th scope="col">Illustrative net value</th></tr></thead><tbody>
<tr><th scope="row">₹10,000</th><td>₹1,20,000</td><td>₹2,400</td><td>₹1,180</td><td>₹1,220</td></tr>
<tr><th scope="row">₹25,000</th><td>₹3,00,000</td><td>₹6,000</td><td>₹1,180</td><td>₹4,820</td></tr>
</tbody></table></div>
<p>At an uncapped 2% effective return, ₹1,180 in annual cost breaks even at about ₹4,917 of eligible monthly spend. Real results can be lower when some categories are excluded, rewards are capped, points redeem below their assumed value, or a waiver threshold is not reached. A fee waiver can change the calculation.</p>
<h3>What to enter</h3><p>Use your approximate monthly online, dining, travel, fuel, utility, international and other spending, plus expected lounge visits and your fee preference. Do not increase spending just to reach a waiver or reward milestone.</p></section>
<p class="muted">Reward caps, category exclusions and redemption terms are issuer-specific. Confirm them in the current card terms before applying. <a href="{ORIGIN}/methodology/">Read how FindMyBest.cards researches card value</a>.</p>
<p><a href="{ORIGIN}/wallet-picker/">Pick a card from your wallet for one purchase</a> · <a href="{ORIGIN}/reward-calculator/">Compare points and transfer redemptions</a> · <a href="{ORIGIN}/lounge-checker/">Check lounge access spend criteria</a></p>'''
calculator_schema = {"@context": "https://schema.org", "@type": "WebApplication", "name": "FindMyBest.cards Credit Card Value Calculator", "url": f"{ORIGIN}/calculator/", "description": "Estimate and compare annual credit card rewards after fees using your monthly spending across common Indian purchase categories.", "applicationCategory": "FinanceApplication", "operatingSystem": "Any", "browserRequirements": "Requires JavaScript to run the interactive card value calculator.", "offers": {"@type": "Offer", "price": "0", "priceCurrency": "INR"}, "publisher": ORG_SCHEMA}
write(Path("calculator"), page("Indian credit card value calculator | FindMyBest.cards", "Estimate and compare annual credit card rewards after fees using your monthly spending across common Indian purchase categories.", f"{ORIGIN}/calculator/", f"{ORIGIN}/calculator/", calculator_body, structured_data=calculator_schema, include_affiliate=False))

reward_calculator_body = f'''<h1>Reward &amp; transfer partner calculator</h1>
<p>Compare estimated transaction rewards for cards you already hold, including illustrative airline and hotel transfer valuations.</p>
<section class="card" aria-label="Reward and transfer partner calculator">
{embedded_tool("reward-calculator", "Reward and transfer partner calculator", 760)}
</section>
<section aria-labelledby="reward-value-method"><h2 id="reward-value-method">How point-redemption estimates work</h2>
<p>Select up to ten cards, choose a transaction category and amount, then compare available redemption types. The tool uses catalogue earning rules when they are recorded and shows cashback directly. For points, its illustrative values are ₹0.80 per point for an airline or hotel transfer, ₹0.25 for statement credit and ₹0.40 for a voucher. These are comparison assumptions, not guaranteed cash or transfer values.</p>
<div class="table-scroll"><table><caption>Example only: a hypothetical card earns 4 points per ₹100</caption><thead><tr><th scope="col">Example purchase</th><th scope="col">Illustrative points earned</th><th scope="col">Transfer at ₹0.80/point</th><th scope="col">Statement credit at ₹0.25/point</th><th scope="col">Voucher at ₹0.40/point</th></tr></thead><tbody>
<tr><th scope="row">₹10,000 eligible purchase</th><td>400 points</td><td>₹320</td><td>₹100</td><td>₹160</td></tr>
</tbody></table></div>
<p>Actual value depends on the card’s earning rate, merchant category, caps, exclusions, transfer partner availability, redemption minimums and any fees. If catalogue terms are unclear, the calculator leaves the estimate unavailable rather than assuming a rate. For cashback cards, it displays cashback directly instead of converting it into points.</p>
<h3>Compare like with like</h3><p>Use the same purchase amount and category for each selected card. Treat airline or hotel transfer values as illustrative until you confirm the partner ratio, award availability and fees for your intended booking.</p></section>
<p class="muted">No single point value applies to every card or redemption. Check the issuer’s current reward terms before spending. <a href="{ORIGIN}/methodology/">Read how FindMyBest.cards values rewards</a>.</p>
<p><a href="{ORIGIN}/wallet-picker/">Compare cards saved in your wallet</a> · <a href="{ORIGIN}/calculator/">Estimate annual card value after fees</a> · <a href="{ORIGIN}/mcc-checker/">Check merchant categories and QR payloads</a></p>'''
reward_calculator_schema = {"@context": "https://schema.org", "@type": "WebApplication", "name": "FindMyBest.cards Reward & Transfer Calculator", "url": f"{ORIGIN}/reward-calculator/", "description": "Compare estimated points, cashback and airline or hotel transfer values for a transaction on cards you already hold.", "applicationCategory": "FinanceApplication", "operatingSystem": "Any", "browserRequirements": "Requires JavaScript to run the interactive reward and transfer calculator.", "offers": {"@type": "Offer", "price": "0", "priceCurrency": "INR"}, "publisher": ORG_SCHEMA}
write(Path("reward-calculator"), page("Credit card rewards & transfer calculator | FindMyBest.cards", "Compare estimated points, cashback and airline or hotel transfer values for a transaction on cards you already hold.", f"{ORIGIN}/reward-calculator/", f"{ORIGIN}/reward-calculator/", reward_calculator_body, structured_data=reward_calculator_schema, include_affiliate=False))

TOP_INDIAN_MCC_CODES = [
    "5411", "5499", "5462", "5812", "5814", "5813", "5541", "5542", "5172", "5983",
    "4900", "4814", "4816", "4899", "6300", "5960", "6513", "9311", "9399", "9222",
    "6540", "6011", "6012", "6051", "6211", "5944", "8211", "8220", "8299", "4111",
    "4112", "4121", "4131", "4784", "4511", "4722", "7011", "5311", "5732", "5912",
]
_node_bin = os.environ.get("CARDIQ_NODE_BIN") or shutil.which("node")
_mcc_uri = (ROOT / "frontend/src/data/indianMccCodes.js").as_uri()
_mcc_dump = subprocess.run(
    [_node_bin, "--input-type=module", "-e", f"import {{ INDIAN_MCC_CODES }} from '{_mcc_uri}'; console.log(JSON.stringify(INDIAN_MCC_CODES));"],
    text=True, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=True, cwd=ROOT,
)
_mcc_all = json.loads(_mcc_dump.stdout)
(BUILD / "indian-mcc-codes.json").write_text(json.dumps({
    "name": "FindMyBest.cards Indian Credit Card & UPI MCC Reference",
    "updatedOn": "2026-12-11",
    "attributionUrl": f"{ORIGIN}/mcc-checker/",
    "license": "CC BY 4.0 (attribution to FindMyBest.cards)",
    "disclaimer": "Indicative merchant category codes following ISO 18245 / Visa Merchant Data Standards Manual references. Reward eligibility, caps and surcharges depend on issuer terms and settlement routing.",
    "count": len(_mcc_all),
    "codes": _mcc_all,
}, ensure_ascii=False, indent=2) + "\n")
_mcc_by_code = {item["code"]: item for item in _mcc_all}
_top_mcc_rows = "".join(
    f'<tr data-mcc-risk="{html.escape(_mcc_by_code[code]["risk"], quote=True)}" data-mcc-bucket="{html.escape(_mcc_by_code[code]["bucket"], quote=True)}">'
    f'<th scope="row"><code>{html.escape(_mcc_by_code[code]["code"])}</code></th>'
    f'<td class="mcc-name-cell">{html.escape(_mcc_by_code[code]["name"])}</td>'
    f'<td class="mcc-bucket-cell">{html.escape(_mcc_by_code[code]["bucket"])}</td>'
    f'<td class="mcc-status-cell"><span class="mcc-pill mcc-pill--{"standard" if _mcc_by_code[code]["risk"] == "standard" else "watchout"}">{html.escape(_mcc_by_code[code]["riskLabel"])}</span></td></tr>'
    for code in TOP_INDIAN_MCC_CODES if code in _mcc_by_code
)
_brand_uri = (ROOT / "frontend/src/data/indianBrandMccs.js").as_uri()
_brand_dump = subprocess.run(
    [_node_bin, "--input-type=module", "-e", f"import {{ INDIAN_BRAND_MCCS, INDIAN_SHOP_TYPES }} from '{_brand_uri}'; console.log(JSON.stringify({{ brands: INDIAN_BRAND_MCCS, shopTypes: INDIAN_SHOP_TYPES }}));"],
    text=True, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=True, cwd=ROOT,
)
_brand_data = json.loads(_brand_dump.stdout)
_brand_rows = "".join(
    f'<tr><th scope="row">{html.escape(b["name"])}</th>'
    f'<td>{" ".join(f"<code>{html.escape(code)}</code>" for code in b["codes"])}</td>'
    f'<td>{html.escape(b["altNote"])}</td></tr>'
    for b in _brand_data["brands"]
)
_shop_rows = "".join(
    f'<tr><th scope="row">{html.escape(s["shopType"])}</th>'
    f'<td>{" ".join(f"<code>{html.escape(code)}</code>" for code in s["codes"])}</td>'
    f'<td>{html.escape(s["guidance"])}</td></tr>'
    for s in _brand_data["shopTypes"]
)
mcc_checker_body = f'''<section class="tool-hero">
<h1>Indian MCC &amp; QR Code Checker</h1>
<p class="tool-hero-sub">Scan a static UPI or BharatQR code, or look up any merchant category code.</p>
<p class="tool-privacy-line">100% on-device · Nothing is uploaded to any server</p>
</section>
<section class="card" aria-label="MCC and QR code checker">{embedded_tool("mcc-checker", "On-device Indian MCC and QR Code Checker", 380)}</section>
<section class="mcc-ref-card" aria-labelledby="top-mcc-heading" data-mcc-directory>
<div class="mcc-ref-head"><h2 id="top-mcc-heading">Top 40 Indian credit card MCC codes</h2><p class="mcc-ref-count" data-mcc-count>40 codes</p></div>
<p class="mcc-ref-intro">Frequently checked codes that trigger exclusions, reward caps or issuer surcharges in India.</p>
<div class="mcc-filter-chips" role="group" aria-label="Filter MCC codes" hidden>
<button type="button" data-mcc-filter="all" aria-pressed="true">All</button>
<button type="button" data-mcc-filter="watchout" aria-pressed="false">Watchouts</button>
<button type="button" data-mcc-filter="fuel" aria-pressed="false">Fuel</button>
<button type="button" data-mcc-filter="utilities" aria-pressed="false">Utilities</button>
<button type="button" data-mcc-filter="rent" aria-pressed="false">Rent</button>
<button type="button" data-mcc-filter="grocery-dining" aria-pressed="false">Grocery &amp; Dining</button>
<button type="button" data-mcc-filter="edu-tax" aria-pressed="false">Education &amp; Tax</button>
</div>
<div class="mcc-table-wrap"><table class="mcc-ref-table"><caption class="sr-only">40 frequently checked Indian MCC codes and typical card treatment</caption><thead><tr><th scope="col">MCC</th><th scope="col">Merchant category</th><th scope="col">Bucket</th><th scope="col">Typical status</th></tr></thead><tbody>{_top_mcc_rows}</tbody></table></div>
<div class="mcc-ref-actions"><button type="button" class="mcc-show-more" data-mcc-show-more hidden>Show all 40 codes</button><a class="mcc-dataset-link" href="{ORIGIN}/indian-mcc-codes.json">Download open JSON dataset ({len(_mcc_all)} codes) ›</a></div>
<p class="mcc-footnote">*Standard reward eligible means not broadly excluded across most Indian cards; issuer-specific caps, routing and exclusions still apply. Confirm in your card’s MITC.</p>
</section>
<section class="mcc-ref-card" aria-labelledby="shop-types-heading">
<div class="mcc-ref-head"><h2 id="shop-types-heading">Common Indian shop types &amp; typical MCCs</h2></div>
<p class="mcc-ref-intro">Quick reference for everyday offline and online payment types in India—kirana, medical, fuel, bills, rent and school fees.</p>
<div class="mcc-table-wrap"><table class="mcc-ref-table"><caption class="sr-only">Common Indian shop types and typical MCC codes</caption><thead><tr><th scope="col">Shop / spend type</th><th scope="col">Typical MCCs</th><th scope="col">What to watch out for</th></tr></thead><tbody>{_shop_rows}</tbody></table></div>
</section>
<section class="mcc-ref-card" aria-labelledby="brand-mcc-heading">
<div class="mcc-ref-head"><h2 id="brand-mcc-heading">Popular Indian apps &amp; merchants (indicative)</h2><p class="mcc-ref-count">{len(_brand_data["brands"])} brands</p></div>
<p class="mcc-ref-intro">Commonly reported MCCs only—merchants can switch payment gateways or entities by city and checkout flow. Always scan the live QR before making a large payment.</p>
<div class="mcc-table-wrap table-scroll"><table class="mcc-ref-table"><caption class="sr-only">Indicative MCCs commonly reported for popular Indian apps and merchants</caption><thead><tr><th scope="col">App / merchant</th><th scope="col">Reported MCCs</th><th scope="col">Routing note</th></tr></thead><tbody>{_brand_rows}</tbody></table></div>
</section>
<details class="mcc-disclosure"><summary>How to read UPI &amp; BharatQR results</summary><div class="mcc-disclosure-body"><ul>
<li><strong>UPI tags:</strong> Payloads may encode merchant category (<code>mc</code>), payee name (<code>pn</code>), VPA (<code>pa</code>), amount (<code>am</code>) and org ID (<code>orgid</code>).</li>
<li><strong>BharatQR / EMVCo tags:</strong> Tag <code>52</code> carries MCC, tag <code>59</code> merchant name, and tag <code>60</code> city. Dynamic gateway QRs do not encode the final checkout MCC.</li>
<li><strong>Indicative only:</strong> Settlement routing can occasionally differ from the QR label. References follow the <a href="https://usa.visa.com/content/dam/VCOM/download/merchants/visa-merchant-data-standards-manual.pdf">Visa Merchant Data Standards Manual</a>.</li>
</ul></div></details>'''
mcc_schema = {"@context": "https://schema.org", "@type": "WebApplication", "name": "FindMyBest.cards Indian MCC & QR Code Checker", "url": f"{ORIGIN}/mcc-checker/", "description": "Scan UPI and BharatQR codes privately in your browser, or search common Indian merchant category codes by code, merchant or spend category.", "applicationCategory": "FinanceApplication", "operatingSystem": "Any", "browserRequirements": "Requires JavaScript for client-side QR decoding and MCC lookup.", "offers": {"@type": "Offer", "price": "0", "priceCurrency": "INR"}, "publisher": ORG_SCHEMA}
write(Path("mcc-checker"), page("MCC Checker & QR Lookup | FindMyBest.cards", "Scan UPI and BharatQR codes privately in your browser, or search common Indian merchant category codes by code, merchant or spend category.", f"{ORIGIN}/mcc-checker/", f"{ORIGIN}/mcc-checker/", mcc_checker_body, structured_data=mcc_schema, include_affiliate=False, share_note="Share this MCC & QR checker with someone checking card rewards or exclusions."))

wallet_picker_body = f'''<h1>My Wallet: Best Card for This Spend</h1>
<p>Choose cards you already hold, enter a purchase amount and category, and compare illustrative rewards alongside annual fees, reward caps and issuer watchouts. No login or account is needed.</p>
<p class="card"><strong>Private by design:</strong> Your selected cards and spend inputs stay in this browser’s localStorage. Nothing from your wallet is sent to a server. Only the public card catalogue is loaded for card names and terms.</p>
<section class="card" aria-label="My Wallet card picker">{embedded_tool("wallet-picker", "My Wallet best card for this spend picker", 1700)}</section>
<h2>Example: compare a single eligible purchase</h2><p>These sample values are illustrative arithmetic, not offers for a named card. The live picker uses a card’s structured catalogue rate only where one is explicitly recorded.</p>
<div class="table-scroll"><table><thead><tr><th scope="col">Example reward rate</th><th scope="col">Purchase</th><th scope="col">Estimated gross reward</th><th scope="col">What to check</th></tr></thead><tbody><tr><td>5% cashback</td><td>₹5,000 eligible online spend</td><td>₹250</td><td>Issuer MCC exclusions and monthly cap</td></tr><tr><td>2% cashback</td><td>₹5,000 eligible UPI spend</td><td>₹100</td><td>QR merchant type, card eligibility and routing</td></tr><tr><td>10 points per ₹100*</td><td>₹5,000 eligible dining spend</td><td>₹125 at ₹0.25/point</td><td>Redemption value, cap and excluded MCCs</td></tr></tbody></table></div>
<p class="muted">*Point value is an illustrative input, not guaranteed cash value. Net value subtracts the full annual fee plus 18% GST unless catalogue data lists a fee-waiver threshold that the entered annual spend reaches. Surcharges and extra fees are shown as watchouts only when issuer terms specify them.</p>
<p><a href="{ORIGIN}/calculator/">Estimate annual card value</a> · <a href="{ORIGIN}/reward-calculator/">Compare reward points</a> · <a href="{ORIGIN}/mcc-checker/">Check an MCC or QR payload</a> · <a href="{ORIGIN}/lounge-checker/">Check lounge access spend windows and visit rules</a> · <a href="{ORIGIN}/methodology/">Read how card values are researched</a></p>'''
wallet_schema = {"@context": "https://schema.org", "@type": "WebApplication", "name": "FindMyBest.cards My Wallet Card Picker", "url": f"{ORIGIN}/wallet-picker/", "description": "Compare illustrative credit card rewards for a purchase using cards already in your wallet. Wallet selections are stored locally in the browser.", "applicationCategory": "FinanceApplication", "operatingSystem": "Any", "browserRequirements": "Requires JavaScript and local browser storage for wallet persistence.", "offers": {"@type": "Offer", "price": "0", "priceCurrency": "INR"}, "publisher": ORG_SCHEMA}
write(Path("wallet-picker"), page("Best Card for This Spend: My Wallet Picker | FindMyBest.cards", "Choose cards you hold and compare estimated rewards, annual fees, caps and issuer watchouts for a purchase. Your wallet stays in your browser.", f"{ORIGIN}/wallet-picker/", f"{ORIGIN}/wallet-picker/", wallet_picker_body, structured_data=wallet_schema, include_affiliate=False))

TOP_25_LOUNGE_MATRIX = [
    ("hdfc-infinia-credit-card", "HDFC Infinia Metal", "Unlimited (card swipe)", "Unlimited Priority Pass", "Check issuer terms"),
    ("axis-axis-bank-magnus-credit-card", "Axis Bank MAGNUS", "Unlimited (programme limits)", "Unlimited PP (+4 guests/yr)", "₹50,000 / prev. 3 calendar months (new-card waiver)"),
    ("axis-axis-bank-atlas-credit-card", "Axis Bank ATLAS", "Tier-based (Silver–Platinum)", "Check issuer terms", "No domestic spend test listed"),
    ("axis-axis-horizon-credit-card", "Axis Bank HORIZON", "6/qtr (MC) · 8/qtr (Visa)", "2 / calendar quarter", "No domestic spend test listed"),
    ("axis-axis-bank-select-credit-card", "Axis Bank SELECT", "2 / quarter", "Up to 12 / year (PP; ₹3L renewal)", "₹50,000 / prev. 3 calendar months"),
    ("axis-axis-bank-ace-credit-card", "Axis Bank ACE", "4 / calendar year", "Check issuer terms", "₹50,000 / prev. 3 calendar months (new-card waiver)"),
    ("axis-scapia-axis-bank-credit-card", "Scapia Axis Bank", "Included (check quota)", "Check issuer terms", "₹20,000 / month"),
    ("hdfc-tata-neu-infinity", "Tata Neu Infinity HDFC", "8 / year", "4 / year", "₹50,000 / calendar quarter"),
    ("hdfc-tata-neu-plus", "Tata Neu Plus HDFC", "4 / year", "None listed", "₹50,000 / calendar quarter"),
    ("sbi-tata-neu-infinity-sbi-card", "Tata Neu Infinity SBI", "8 / year (2 / quarter)", "4 / year (1 / qtr, PP)", "₹75,000 / prev. calendar quarter"),
    ("sbi-tata-neu-plus-sbi-card", "Tata Neu Plus SBI", "4 / year (1 / quarter)", "None", "₹50,000 / prev. calendar quarter"),
    ("sbi-elite", "SBI Card ELITE", "Up to 8 / year (2 / qtr)", "Up to 6 / year (PP)", "Check issuer terms"),
    ("sbi-prime", "SBI Card PRIME", "Up to 8 / year (max 2 / qtr)", "Up to 4 / year (max 2 / qtr, PP)", "Check issuer terms"),
    ("sbi-indigo-sbi-card-elite", "IndiGo SBI Card ELITE", "Yearly & quarterly limits", "Check issuer terms", "₹1,00,000 / prev. quarter"),
    ("sbi-indigo-sbi-card", "IndiGo SBI Card", "Yearly & quarterly limits", "Check issuer terms", "₹50,000 / prev. quarter"),
    ("icici-emeralde-private-metal-credit-card", "ICICI Emeralde Private Metal", "Check issuer terms", "Unlimited (primary holder)", "Check issuer terms"),
    ("icici-sapphiro-card", "ICICI Bank Sapphiro", "Check issuer quota", "Check issuer terms", "₹75,000 / prev. quarter"),
    ("icici-coral-credit-card", "ICICI Bank Coral", "1 / quarter", "Check issuer terms", "Verify (conflicting ₹35k / ₹75k pages)"),
    ("au-ixigo-au-credit-card", "ixigo AU", "8 / year (2 / quarter)", "1 / year (Priority Pass)", "₹50,000 / prev. calendar quarter"),
    ("au-vetta-credit-card", "AU Vetta", "1 / quarter", "1 / quarter (PP terms)", "₹50,000 / calendar quarter"),
    ("au-zenith-plus-credit-card", "AU Zenith+", "Up to 16 / year (4 / qtr)", "Up to 16 / year (4 / qtr)", "Check issuer terms"),
    ("idfc-wealth", "IDFC FIRST Wealth", "1 / quarter", "1 / quarter", "₹20,000 / current month (next-month access)"),
    ("idfc-select", "IDFC FIRST Select", "1 / quarter", "Check issuer terms", "₹20,000 / prev. calendar month"),
    ("idfc-metal-credit-card-mayura", "IDFC FIRST Mayura", "4 / quarter", "4 / quarter", "₹20,000 / current month (next-month access)"),
    ("amex-platinum-travel-credit-card", "Amex Platinum Travel", "2 / calendar quarter", "PP fee waived (no free visits)", "₹70k Q3 → ₹1,00,000 / qtr (Q4 2026+)"),
]
_top_lounge_rows = "".join(
    f'<tr><th scope="row"><a href="{ORIGIN}/cards/{cid}/">{html.escape(label)}</a></th>'
    f'<td>{html.escape(dom)}</td><td>{html.escape(intl)}</td><td>{html.escape(spend)}</td>'
    f'<td style="white-space:nowrap">{time_tag(cards_by_id[cid].get("verifiedOn")) if cards_by_id.get(cid, {}).get("verifiedOn") else "—"}</td></tr>'
    for cid, label, dom, intl, spend in TOP_25_LOUNGE_MATRIX
    if cid in cards_by_id
)
lounge_checker_body = f'''<p class="card-breadcrumb"><a href="{ORIGIN}/lounges/">← All airport lounge credit cards</a></p>
<h1>Airport lounge eligibility checker</h1>
<p>Check whether your card qualifies for domestic or international lounge visits and how much you need to spend first. Runs completely in your browser using your selected cards or saved wallet.</p>
<p class="card"><strong>Privacy:</strong> Wallet card IDs and lounge spend inputs stay in browser localStorage. Nothing is uploaded. Always confirm eligible lounge terminals and transaction settlement timing before travel.</p>
<section class="card" aria-label="Lounge access checker">{embedded_tool("lounge-checker", "Lounge Access and Spend Criteria Checker", 1450)}</section>
<section class="card" aria-labelledby="top-25-lounge-heading" style="margin-top:24px">
<h2 id="top-25-lounge-heading">Top 25 Indian credit cards: lounge spend matrix</h2>
<p>Published domestic and international visit quotas alongside recorded minimum spend thresholds and windows. Rows marked “Check issuer terms” have unconfirmed or variant-specific criteria—never assume access is unlocked without checking the issuer.</p>
<div class="table-scroll"><table><caption>Airport lounge visit quotas and spend requirements for 25 popular Indian credit cards</caption><thead><tr><th scope="col">Card</th><th scope="col">Domestic</th><th scope="col">International</th><th scope="col">Min. spend &amp; window</th><th scope="col">Checked</th></tr></thead><tbody>{_top_lounge_rows}</tbody></table></div>
<p class="muted">Threshold timing varies (for example, previous calendar quarter vs previous 3 calendar months). Settlement can take up to five working days. Browse all <a href="{ORIGIN}/lounges/">{len(lounge_cards)} airport lounge cards</a> or <a href="{ORIGIN}/categories/domestic-lounge/">domestic lounge cards</a>.</p>
</section>
<h2>How spend eligibility is estimated</h2><p>The checker compares your entered amount only with a matching rule window such as the previous calendar quarter or previous three calendar months. It calculates the exact shortfall where a threshold is verified. Unknown thresholds remain marked for issuer confirmation. A qualifying amount does not guarantee entry: settlement buffers, card-network validation, participating terminal lists, visit caps and guest fees can apply. Always check current issuer terms before travel.</p>
<p>Sources: <a href="https://www.axis.bank.in/docs/default-source/default-document-library/axis-bank-airport-lounge-access-program.pdf">Axis Bank lounge programme terms</a> · <a href="https://www.sbicard.com/en/personal/credit-cards/tata-neu-infinity-sbi-card.html">SBI Tata Neu Infinity card terms</a> · <a href="https://www.sbicard.com/en/personal/sbi-credit-card.page">SBI card terms and benefits</a>.</p>
<p><a href="{ORIGIN}/wallet-picker/">Choose cards from your saved wallet</a> · <a href="{ORIGIN}/calculator/">Estimate annual card value after fees</a> · <a href="{ORIGIN}/reward-calculator/">Compare reward points</a> · <a href="{ORIGIN}/mcc-checker/">Check merchant category codes</a> · <a href="{ORIGIN}/methodology/">Read our research methodology</a></p>'''
lounge_schema = {"@context": "https://schema.org", "@type": "WebApplication", "name": "FindMyBest.cards Lounge Access Checker", "url": f"{ORIGIN}/lounge-checker/", "description": "Compare Indian credit card lounge access rules, spend thresholds, windows and visit quotas using a client-side checker.", "applicationCategory": "FinanceApplication", "operatingSystem": "Any", "browserRequirements": "Requires JavaScript for personalized spend eligibility estimates.", "offers": {"@type": "Offer", "price": "0", "priceCurrency": "INR"}, "publisher": ORG_SCHEMA}
write(Path("lounge-checker"), page("Lounge Access & Spend Checker | FindMyBest.cards", "Check Indian credit card lounge access, spend thresholds, visit quotas and eligibility windows. Your wallet and spend stay in your browser.", f"{ORIGIN}/lounge-checker/", f"{ORIGIN}/lounge-checker/", lounge_checker_body, structured_data=lounge_schema, include_affiliate=False))

alerts_body = f'''<h1>Card change alerts</h1>
<p>Choose whether to receive important FindMyBest.cards card and issuer updates. You can follow all major changes, a specific issuer or a selected card.</p>
<p class="card"><strong>Your choice stays limited to the alert you select.</strong> Alert email is used only for the update subscription you request. Every alert message includes an unsubscribe option. No marketing consent is bundled into this request.</p>
<section class="card" aria-label="Card change alert subscription">{embedded_tool("alerts", "Choose FindMyBest.cards card change alerts", 850)}</section>
<h2>What an alert covers</h2><p>Alerts are intended for material card launches, fee changes, rewards or benefit revisions, caps, exclusions and other issuer notices. Our published news archive records source links and checked dates. The issuer’s current terms remain authoritative.</p>
<p><a href="{ORIGIN}/guides/news/">Review card news and rule updates</a> · <a href="{ORIGIN}/methodology/">Read our research methodology</a></p>'''
write(Path("alerts"), page("Card Change Alerts | FindMyBest.cards", "Subscribe to important Indian credit card and issuer updates for all cards, one issuer or one selected card. Manage the alert you request.", f"{ORIGIN}/alerts/", f"{ORIGIN}/guides/news/", alerts_body, include_affiliate=False))

def issuer_contact_row(item):
    phone = html.escape(item.get("phone", ""))
    email = html.escape(item.get("email", ""))
    phone_link = f'<a href="tel:{phone.replace(" ", "")}">{phone}</a>' if phone else "Not listed"
    email_link = f'<br><a href="mailto:{html.escape(item["email"], quote=True)}">{email}</a>' if email else ""
    support_link = f'<a href="{html.escape(item["supportUrl"], quote=True)}" rel="noopener noreferrer">Official support</a>'
    closure_url = item.get("closureUrl")
    closure_link = f' · <a href="{html.escape(closure_url, quote=True)}" rel="noopener noreferrer">Closure guidance</a>' if closure_url else ""
    checked_on = time_tag(item["checkedOn"]) if item.get("checkedOn") else "Date not listed"
    return f'<tr><th scope="row">{html.escape(item["issuer"])}</th><td>{phone_link}{email_link}</td><td>{support_link}{closure_link}</td><td>{checked_on}</td></tr>'


issuer_contact_rows = "".join(issuer_contact_row(item) for item in ISSUER_SUPPORT)
issuer_help_body = f'''<h1>Indian card issuer contacts and closure help</h1>
<p>Use the issuer’s published support channel for account questions, closure requests and written confirmation. Never share a PIN, CVV or one-time password with a caller or in response to an unsolicited message.</p>
<section class="card" aria-label="Search issuer support and closure channels">{embedded_tool("help/issuers", "Search official Indian card issuer support contacts", 1700)}</section>
<div class="table-scroll"><table><caption>Official issuer contact channels maintained by FindMyBest.cards</caption><thead><tr><th scope="col">Issuer</th><th scope="col">Phone and email</th><th scope="col">Official links</th><th scope="col">Checked</th></tr></thead><tbody>{issuer_contact_rows}</tbody></table></div>
<p>Issuer support channels and closure procedures can change. Confirm current details on the linked issuer page, retain your request reference and ask for written closure confirmation.</p>
<p><a href="{ORIGIN}/guides/close-credit-card-india/">Read the Indian credit card closure guide</a> · <a href="{ORIGIN}/methodology/">See how issuer details are checked</a></p>'''
write(Path("help") / "issuers", page("Card Issuer Contacts & Closure Help | FindMyBest.cards", "Find official Indian credit card issuer contact channels, card closure links, verification dates and a searchable support tool.", f"{ORIGIN}/help/issuers/", f"{ORIGIN}/guides/close-credit-card-india/", issuer_help_body, include_affiliate=False))

quiz_body = f'''<h1>Credit card finder quiz for India</h1>
<p>Answer 6 quick questions to find the Indian credit cards best matched to how you spend. Free, no login required, and no sponsored rankings.</p>
<p class="card"><strong>Private by default:</strong> Your answers match against issuer-sourced catalogue facts. Phone number and email are never required to view your recommendations.</p>
<section class="card" aria-label="Credit card finder quiz">
{embedded_tool("quiz", "FindMyBest.cards 6-question credit card finder quiz", 680)}
</section>
<section aria-labelledby="how-quiz-works"><h2 id="how-quiz-works">How the 6-question match works</h2>
<p>Instead of ranking cards by commission, the finder narrows active, publicly available Indian credit cards using six straightforward inputs:</p>
<div class="table-scroll"><table><caption>Criteria used by the FindMyBest.cards finder</caption><thead><tr><th scope="col">Step</th><th scope="col">Question focus</th><th scope="col">How it shapes your shortlist</th></tr></thead><tbody>
<tr><th scope="row">1</th><td>Primary goal</td><td>Balances travel, shopping and dining, fuel and bills, or everyday cashback.</td></tr>
<tr><th scope="row">2</th><td>Monthly spend band</td><td>Checks whether fees, caps and milestones make sense for your typical spend.</td></tr>
<tr><th scope="row">3</th><td>Annual fee comfort</td><td>Prioritises lifetime-free cards when you prefer ₹0 fees, or paid cards when measurable value justifies them.</td></tr>
<tr><th scope="row">4</th><td>Largest spend category</td><td>Weights earn rates in online shopping, dining and delivery, fuel and utilities, or flights and hotels.</td></tr>
<tr><th scope="row">5</th><td>Must-have benefit</td><td>Breaks ties using airport lounge access, usable reward value, lower forex markup, or simple cashback.</td></tr>
<tr><th scope="row">6</th><td>Application route</td><td>Separates regular credit cards from FD-backed secured options without claiming approval odds.</td></tr>
</tbody></table></div>
<p>Invite-only, paused, or segment-restricted cards are excluded from the general quiz so recommendations stay practical. The issuing bank alone decides final eligibility and approval.</p></section>
<p class="muted">Match scores are editorial estimates based on your answers and our dated catalogue records—never paid placements. <a href="{ORIGIN}/methodology/">Read how FindMyBest.cards ranks cards</a>.</p>
<p><a href="{ORIGIN}/catalog/">Browse all cards</a> · <a href="{ORIGIN}/compare/">Compare cards side by side</a> · <a href="{ORIGIN}/calculator/">Estimate annual card value</a> · <a href="{ORIGIN}/reward-calculator/">Compare reward points</a> · <a href="{ORIGIN}/lounge-checker/">Check lounge access rules</a></p>'''
quiz_schema = {"@context": "https://schema.org", "@type": "WebApplication", "name": "FindMyBest.cards Credit Card Finder Quiz", "url": f"{ORIGIN}/quiz/", "description": "Interactive 6-question quiz to match Indian credit cards by spending habits, fee comfort, rewards, lounge access and application route. No login required.", "applicationCategory": "FinanceApplication", "operatingSystem": "Any", "browserRequirements": "Requires JavaScript to run the interactive card finder quiz.", "offers": {"@type": "Offer", "price": "0", "priceCurrency": "INR"}, "publisher": ORG_SCHEMA}
write(Path("quiz"), page("Credit Card Finder Quiz for India | FindMyBest.cards", "Answer 6 quick questions to find the best Indian credit card for how you spend. Free, no login, no sponsored rankings, and issuer-sourced card terms.", f"{ORIGIN}/quiz/", f"{ORIGIN}/quiz/", quiz_body, structured_data=quiz_schema, include_affiliate=False))

# Publish all maintained canonical research pages while keeping exact partner
# clones, unconfirmed-reward stubs and ultra-thin issuer pages browsable with
# noindex, follow so search crawlers focus on unique, verified pages.
core_paths = (
    "/", "/about/", "/privacy/", "/terms/", "/quiz/", "/catalog/", "/methodology/", "/calculator/", "/reward-calculator/",
    "/mcc-checker/", "/wallet-picker/", "/lounge-checker/", "/compare/",
    "/updates/", "/lounges/", "/restricted-cards/", "/guides/", "/guides/news/",
)
indexed_cards = [card for card in CARDS if card.get("active", True) and card["id"] not in PRUNED_CARD_IDS]
indexed_comparison_urls = [url for url in comparison_canonicals if url not in pruned_comparison_urls]
indexed_issuers = [issuer for issuer in issuers if slug(issuer) not in THIN_ISSUER_SLUGS]
sitemap_urls = [
    *(ORIGIN + path for path in core_paths),
    *(post["url"] for post in guide_posts),
    *(post["url"] for post in news_posts),
    *(f"{ORIGIN}/issuers/{slug(issuer)}/" for issuer in indexed_issuers),
    *(f"{ORIGIN}/categories/{category['id']}/" for category in published_categories),
    *(f"{ORIGIN}/cards/{card['id']}/" for card in indexed_cards),
    *indexed_comparison_urls,
]

# Maintain the existing source-linked export, including the cards used by
# featured comparisons. Adding news or guides cannot evict a card from it.
featured_ids = {
    card_id for row in TOP_COMPARISONS for card_id in (row["cardA"], row["cardB"])
} | {
    "hdfc-infinia-credit-card", "hdfc-diners-club-black-metal-edition-credit-card",
    "sbi-elite", "sbi-bpcl", "sbi-bpcl-octane", "axis-google-pay-flex-axis-bank-credit-card",
}


def dataset_priority(card):
    editorial = card.get("editorial") or {}
    return (
        card["id"] in featured_ids, card.get("applicationsOpen", True) is True,
        bool(editorial.get("summary") and editorial.get("verdict")),
        len(card.get("sourceUrls") or []), len(card.get("highlights") or []),
        str(card.get("verifiedOn") or ""),
    )


dataset_cards = sorted(
    indexed_cards,
    key=dataset_priority, reverse=True,
)[:72]
dataset_fields = [
    "card_id", "card_name", "issuer", "annual_fee_terms", "annual_fee_amount_inr",
    "joining_fee_terms", "reward_summary", "reward_redemption_terms",
    "key_conditions_and_exclusions", "application_status", "availability_note",
    "verified_on", "card_page_url", "official_source_urls",
]
dataset_path = BUILD / "card-terms-data.csv"
with dataset_path.open("w", encoding="utf-8-sig", newline="") as dataset_file:
    writer = csv.DictWriter(dataset_file, fieldnames=dataset_fields)
    writer.writeheader()
    for card in dataset_cards:
        source_urls = [url for url in (card.get("sourceUrls") or []) if str(url).startswith("https://")]
        conditions = [*(card.get("exclusions") or []), *(card.get("highlights") or [])]
        writer.writerow({
            "card_id": card["id"],
            "card_name": card.get("name", ""),
            "issuer": card.get("issuer", ""),
            "annual_fee_terms": card.get("annualFee", ""),
            "annual_fee_amount_inr": card.get("annualFeeAmount", ""),
            "joining_fee_terms": card.get("joiningFee", ""),
            "reward_summary": card.get("rewardLine", ""),
            "reward_redemption_terms": card.get("rewardRedemption", ""),
            "key_conditions_and_exclusions": json.dumps(conditions, ensure_ascii=False),
            "application_status": "open" if card.get("applicationsOpen") is True else "check issuer" if card.get("applicationsOpen") is None else "closed",
            "availability_note": card.get("availabilityNote", ""),
            "verified_on": card.get("verifiedOn", ""),
            "card_page_url": f'{ORIGIN}/cards/{card["id"]}/',
            "official_source_urls": json.dumps(source_urls, ensure_ascii=False),
        })

methodology_path = BUILD / "methodology" / "index.html"
methodology_html = methodology_path.read_text()
dataset_issuer_count = len({card.get("issuer", "") for card in dataset_cards if card.get("issuer")})
dataset_source_urls = {
    url for card in dataset_cards for url in (card.get("sourceUrls") or [])
    if str(url).startswith("https://")
}
dataset_review_dates = sorted(card.get("verifiedOn", "") for card in dataset_cards if card.get("verifiedOn"))
review_range = (
    f'{dataset_review_dates[0]} to {dataset_review_dates[-1]}'
    if dataset_review_dates else "not recorded"
)
dataset_section = (
    f'<section class="card"><h2>Download the flagship card terms dataset</h2>'
    f'<p>This build includes {len(dataset_cards)} selected card records across {dataset_issuer_count} issuers and {len(dataset_source_urls)} distinct official source URLs. '
    f'The row-level verification dates range from {review_range}. The CSV provides fee terms, reward summaries, key conditions, application status, card-page URLs and official source URLs. '
    'It is a dated comparison aid, not a complete cardholder agreement or a statement that every issuer term is current. Issuer terms, caps and eligibility rules control.</p>'
    f'<p><a href="{ORIGIN}/card-terms-data.csv">Download the source-linked card terms CSV</a>. '
    'Check each row’s verification date and linked issuer documents before relying on a figure.</p></section>'
)
if '<h2>Editorial analysis</h2>' not in methodology_html:
    raise RuntimeError("Methodology page is missing its editorial analysis insertion point")
methodology_path.write_text(methodology_html.replace('<h2>Editorial analysis</h2>', dataset_section + '<h2>Editorial analysis</h2>', 1))

cards_latest = max((card.get("verifiedOn") or "" for card in CARDS), default="") or None
lounge_latest = max((card.get("verifiedOn") or "" for card in lounge_cards), default="") or None
restricted_latest = max((card.get("verifiedOn") or "" for card, _ in restricted_cards), default="") or None
news_latest = max((post.get("verifiedOn") or "" for post in news_posts if post.get("verifiedOn")), default="") or None
guides_latest = max((post.get("verifiedOn") or "" for post in guide_posts + comparison_posts if post.get("verifiedOn")), default="") or None
sitemap_lastmod = {
    f"{ORIGIN}/": cards_latest,
    f"{ORIGIN}/quiz/": cards_latest,
    f"{ORIGIN}/catalog/": cards_latest,
    f"{ORIGIN}/about/": "2026-12-27",
    f"{ORIGIN}/privacy/": "2026-12-27",
    f"{ORIGIN}/terms/": "2026-12-27",
    f"{ORIGIN}/methodology/": "2026-12-28",
    f"{ORIGIN}/calculator/": cards_latest,
    f"{ORIGIN}/reward-calculator/": cards_latest,
    f"{ORIGIN}/mcc-checker/": "2026-12-27",
    f"{ORIGIN}/wallet-picker/": cards_latest,
    f"{ORIGIN}/lounge-checker/": max(lounge_latest or "", "2026-12-27"),
    f"{ORIGIN}/compare/": compare_latest or None,
    f"{ORIGIN}/updates/": cards_latest,
    f"{ORIGIN}/lounges/": max(lounge_latest or "", "2026-12-27"),
    f"{ORIGIN}/restricted-cards/": restricted_latest,
    f"{ORIGIN}/guides/": guides_latest,
    f"{ORIGIN}/guides/news/": news_latest,
}
for post in guide_posts:
    sitemap_lastmod[post["url"]] = post.get("verifiedOn")
for post in news_posts:
    sitemap_lastmod[post["url"]] = post.get("verifiedOn")
for issuer in indexed_issuers:
    sitemap_lastmod[f"{ORIGIN}/issuers/{slug(issuer)}/"] = max((card.get("verifiedOn") or "" for card in CARDS if card["issuer"] == issuer), default="") or None
for category in published_categories:
    cat_lm = max((card.get("verifiedOn") or "" for card in CARDS if category_match(card, category)), default="") or ""
    if category["id"] == "domestic-lounge":
        cat_lm = max(cat_lm, "2026-12-27")
    sitemap_lastmod[f"{ORIGIN}/categories/{category['id']}/"] = cat_lm or None
for card in indexed_cards:
    sitemap_lastmod[f"{ORIGIN}/cards/{card['id']}/"] = card.get("verifiedOn")
for post in comparison_posts:
    if post["url"] not in pruned_comparison_urls:
        sitemap_lastmod[post["url"]] = post.get("verifiedOn")
def _sitemap_entry(url):
    lm = str(sitemap_lastmod.get(url) or "")[:10]
    lm_tag = f"<lastmod>{lm}</lastmod>" if re.fullmatch(r"\d{4}-\d{2}-\d{2}", lm) else ""
    return f"  <url><loc>{html.escape(url)}</loc>{lm_tag}</url>"
(BUILD / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(_sitemap_entry(url) for url in sitemap_urls) + "\n</urlset>\n")
(BUILD / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {ORIGIN}/sitemap.xml\n")
(BUILD / "llms.txt").write_text(
    f"# FindMyBest.cards\n\n"
    f"> Independent, source-linked Indian credit card research, fee-adjusted calculators, and on-device tools.\n\n"
    f"All fees are stated alongside applicable 18% GST. Reward caps, exclusions, and eligibility terms link directly to official issuer pages and PDFs.\n\n"
    f"## Key Directories\n"
    f"- [All Credit Cards ({len(indexed_cards)} indexed / {len(CARDS)} tracked across {len(issuers)} issuers)]({ORIGIN}/catalog/)\n"
    f"- [Head-to-Head Comparisons ({len(indexed_comparison_urls)} indexed pairs)]({ORIGIN}/compare/)\n"
    f"- [Airport Lounge Credit Cards ({len(lounge_cards)} cards)]({ORIGIN}/lounges/)\n"
    f"- [Guides & Card News]({ORIGIN}/guides/)\n"
    f"- [Invite-Only & Restricted Cards]({ORIGIN}/guides/invite-only-credit-cards/)\n\n"
    f"## Tools (100% client-side / no login)\n"
    f"- [Indian MCC & QR Code Checker]({ORIGIN}/mcc-checker/)\n"
    f"- [Airport Lounge Eligibility Checker]({ORIGIN}/lounge-checker/)\n"
    f"- [Card Value Calculator]({ORIGIN}/calculator/)\n"
    f"- [Reward Points & Transfer Calculator]({ORIGIN}/reward-calculator/)\n"
    f"- [My Wallet Card Picker]({ORIGIN}/wallet-picker/)\n"
    f"- [Find My Best Card Quiz]({ORIGIN}/quiz/)\n\n"
    f"## Open Data & Methodology\n"
    f"- [Methodology & Disclosures]({ORIGIN}/methodology/)\n"
    f"- [About FindMyBest.cards]({ORIGIN}/about/)\n"
    f"- [Privacy Policy]({ORIGIN}/privacy/)\n"
    f"- [Terms of Use]({ORIGIN}/terms/)\n"
    f"- [Card Terms Dataset (CSV)]({ORIGIN}/card-terms-data.csv)\n"
    f"- [Indian MCC Reference ({len(_mcc_all)} codes, JSON, CC BY 4.0)]({ORIGIN}/indian-mcc-codes.json)\n"
    f"- [Sitemap]({ORIGIN}/sitemap.xml)\n\n"
    f"## Contact\n"
    f"- Editorial & corrections: hi@findmybest.cards\n"
)
homepage = BUILD / "index.html"
home_source = homepage.read_text().replace("%REACT_APP_PUBLIC_APP_URL%", ORIGIN)
home_source = re.sub(r'<noscript><h1>.*?</noscript>', '<noscript>Enable JavaScript for the personalised finder. The research links below work without it.</noscript>', home_source, count=1, flags=re.S)
home_source = re.sub(r'<div id="root">.*?</div><!--cardiq-prerender-end-->', '<div id="root"></div>', home_source, count=1, flags=re.S)
home_source = home_source.replace('<div id="root"></div>', '<div id="root">' + render_homepage_copy(CARDS, ORIGIN) + '</div><!--cardiq-prerender-end-->', 1)
head_scripts = "".join(
    f'<script defer src="{html.escape(asset_url(ORIGIN, script), quote=True)}"></script>'
    for script in ("card-navigation-search.js", "public-ui.js")
    if f'/{script}' not in home_source
)
if head_scripts:
    home_source = home_source.replace("</head>", f"{head_scripts}</head>", 1)
homepage.write_text(home_source)

# Utility screens, dated change logs, inactive products, alternate comparison
# paths, exact white-label clones, unconfirmed-reward cards and ultra-thin
# issuer stubs stay browsable but opt out of search indexing.
excluded_paths = {"/alerts/", "/help/issuers/"}
excluded_paths.update(f"/cards/{card['id']}/" for card in CARDS if not card.get("active", True))
pruned_research_urls = (
    {f"{ORIGIN}/cards/{card_id}/" for card_id in PRUNED_CARD_IDS}
    | {f"{ORIGIN}/issuers/{issuer_slug}/" for issuer_slug in THIN_ISSUER_SLUGS}
    | set(pruned_comparison_urls)
)
excluded_paths.update(url.removeprefix(ORIGIN) for url in pruned_research_urls)
canonical_pairs = set(comparison_canonicals)
for document_path in BUILD.rglob("index.html"):
    relative = document_path.relative_to(BUILD).parent.as_posix()
    route_path = "/" if relative == "." else f"/{relative}/"
    route_url = f"{ORIGIN}{route_path}"
    if route_path.startswith("/go/"):
        continue  # Partner hand-off pages intentionally remain noindex,nofollow.
    alias = route_path.startswith("/compare/") and route_path != "/compare/" and route_url not in canonical_pairs
    log_entry = route_path.startswith("/updates/") and route_path != "/updates/"
    excluded = alias or log_entry or route_path in excluded_paths
    directive = "noindex, follow" if excluded else "index, follow, max-image-preview:large"
    source = document_path.read_text()
    source = re.sub(r'<meta\s+name=["\']robots["\'][^>]*>\s*', "", source, flags=re.I)
    source = source.replace("</head>", f'<meta name="robots" content="{directive}"></head>', 1)
    document_path.write_text(source)

# IndexNow uses a public, host-verification key file at the site root.
(BUILD / f"{INDEXNOW_KEY}.txt").write_text(INDEXNOW_KEY + "\n")
(BUILD / "catalog-manifest.json").write_text(json.dumps({
    "source": CATALOG_SOURCE,
    "origin": ORIGIN,
    "card_ids": [card["id"] for card in indexed_cards],
    "comparison_urls": indexed_comparison_urls,
    "noindex_urls": sorted(pruned_research_urls),
    "priority_comparisons": [row["slug"] for row in TOP_COMPARISONS],
}, indent=2))

print(
    f"Generated {len(CARDS)} card ({len(indexed_cards)} indexed, {len(PRUNED_CARD_IDS)} noindex), "
    f"{len(issuers)} issuer ({len(indexed_issuers)} indexed), {len(published_categories)} category, "
    f"{len(comparison_canonicals)} canonical comparison ({len(indexed_comparison_urls)} indexed) pages; "
    f"sitemap={len(sitemap_urls)} URLs"
)
