"""Presentation for the static FindMyBest.cards journal; issuer facts stay in the generator."""
import html
import json
import math
import re
from financial_copy import explicit_fee_tax
from datetime import date
from pathlib import Path
from public_fonts import font_links
from public_brand import CSS as BRAND_CSS
from public_navigation import CSS as MAIN_NAV_CSS, directory_controls, render_public_assets, render_topbar
from public_footer import CSS as FOOTER_CSS, render_footer

TEMPLATES = Path(__file__).with_name('templates')


def escape(value):
    return html.escape(str(value), quote=True)


def minutes(body):
    return max(1, math.ceil(len(re.sub('<[^>]+>', ' ', body).split()) / 200))


_DANGLING = {'and', 'or', 'the', 'a', 'an', 'of', 'for', 'to', 'in', 'on', 'with', 'per', 'by', 'from', 'as', 'is', 'at', 'next', 'up', 'after', 'before', 'following', 'plus', 'this', 'that', 'into', 'its', 'their', 'your', 'all', 'both', 'under', 'above', 'over', 'between', 'when', 'if', 'not', 'no'}


def concise_description(value, limit=160):
    text = re.sub(r'\s+', ' ', str(value or '')).strip()
    if len(text) <= limit:
        return text
    window = text[:limit - 1]
    for sep, min_ratio in (('. ', 0.45), ('; ', 0.5), (', ', 0.55)):
        idx = window.rfind(sep)
        if idx >= int(limit * min_ratio):
            return window[:idx].rstrip(' ,;:-.') + '.'
    clipped = window.rsplit(' ', 1)[0] if ' ' in window else window
    words = clipped.split(' ')
    while len(words) > 3 and words[-1].lower().strip('.,;:-') in _DANGLING:
        words.pop()
    return ' '.join(words).rstrip(' ,;:-–—+.') + '.'


def cover(post):
    artwork = post.get('artwork', [])
    if not artwork:
        return ''
    images = ''.join(f'<img src="{escape(item["url"])}" alt="{escape(item["name"])} card" width="240" height="152" loading="lazy" decoding="async">' for item in artwork)
    return f'<div class="cover cover--artwork">{images}</div>'


def shell(title, description, canonical, content, origin, schema, script='', image_url=None, extra_schema=None):
    description = concise_description(description)
    styles = (TEMPLATES / 'guide-blog.css').read_text() + BRAND_CSS + MAIN_NAV_CSS + FOOTER_CSS
    publisher = {'@type': 'Organization', '@id': f'{origin}/#organization', 'name': 'FindMyBest.cards', 'url': f'{origin}/', 'logo': {'@type': 'ImageObject', 'url': f'{origin}/apple-touch-icon.png', 'width': 180, 'height': 180}, 'email': 'hi@findmybest.cards', 'sameAs': ['https://x.com/findMyBestCards'], 'contactPoint': {'@type': 'ContactPoint', 'contactType': 'editorial feedback', 'email': 'hi@findmybest.cards'}}
    if '@graph' in schema:
        if not any(node.get('@type') == 'Organization' and node.get('name') == 'FindMyBest.cards' for node in schema['@graph']):
            schema['@graph'].append(publisher)
    else:
        schema.setdefault('publisher', publisher)
    schema_nodes = schema.get('@graph', [schema])
    for node in schema_nodes:
        node_types = node.get('@type', [])
        if isinstance(node_types, str):
            node_types = [node_types]
        if set(node_types).intersection({'WebPage', 'CollectionPage', 'Article', 'BlogPosting', 'NewsArticle'}):
            node['description'] = description
    schema_json = json.dumps(schema, ensure_ascii=False).replace('<', '\\u003c')
    extra_schema_tag = f'<script type="application/ld+json">{json.dumps(extra_schema, ensure_ascii=False).replace("<", "\\u003c")}</script>' if extra_schema else ''
    nodes = schema.get('@graph', [schema])
    og_type = 'article' if any(node.get('@type') in ('Article', 'BlogPosting', 'NewsArticle') for node in nodes) else 'website'
    og_image = image_url or f'{origin}/og-default.png'
    if og_image.startswith('/'):
        og_image = origin + og_image
    dims = '<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">' if og_image.endswith('/og-default.png') else ''
    return f'''<!doctype html><html lang="en-IN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="mitgo-verification" content="afed6872-2cee-4593-b36a-278c25c18a21" />
    <meta name="cuelinks-verification" content="VERIFY-CL-XDN19F2J">
<link rel="icon" href="{origin}/favicon.ico" sizes="any"><link rel="icon" type="image/svg+xml" href="{origin}/favicon.svg"><link rel="icon" type="image/png" sizes="48x48" href="{origin}/favicon-48.png"><link rel="apple-touch-icon" sizes="180x180" href="{origin}/apple-touch-icon.png">
{font_links()}<title>{escape(title)}</title><meta name="description" content="{escape(description)}"><link rel="canonical" href="{escape(canonical)}">
<link rel="alternate" hreflang="en-IN" href="{escape(canonical)}"><link rel="alternate" hreflang="x-default" href="{escape(canonical)}">
<meta property="og:title" content="{escape(title)}"><meta property="og:description" content="{escape(description)}"><meta property="og:url" content="{escape(canonical)}"><meta property="og:type" content="{og_type}"><meta property="og:site_name" content="FindMyBest.cards"><meta property="og:image" content="{escape(og_image)}">{dims}<meta name="twitter:card" content="summary_large_image"><meta name="twitter:image" content="{escape(og_image)}">
<script type="application/ld+json">{schema_json}</script>{extra_schema_tag}<style>{styles}</style>{render_public_assets(origin)}</head><body>
<a class="skip-link" href="#main">Skip to content</a>
{render_topbar(origin, canonical)}
<main id="main" tabindex="-1">{content}</main>
{render_footer(origin)}{script}<script type="text/javascript">var cId = '334577';(function(d, t){{var s = document.createElement('script');s.type = 'text/javascript';s.async = true;s.src = (document.location.protocol == 'https:' ? 'https://cdn0.cuelinks.com/js/' : 'http://cdn0.cuelinks.com/js/') + 'cuelinksv2.js';document.getElementsByTagName('body')[0].appendChild(s);}}());</script></body></html>'''


def format_checked_date(value):
    if not value:
        return ''
    try:
        parsed = date.fromisoformat(str(value)[:10])
    except ValueError:
        return ''
    return parsed.strftime('%d %b %Y').lstrip('0')


def article_card(post, featured=False):
    category, title, url = (escape(post[key]) for key in ('category', 'title', 'url'))
    read_label = 'Read the comparison' if post['category'] == 'Card comparisons' else 'Read the guide'
    data = f'data-topic="{category}" data-search="{escape(post["title"] + " " + post["description"] + " " + post["category"])}"'
    badge = '<span class="popular-comparison">Popular Comparison</span>' if post.get('priorityRank') is not None else ''
    checked_label = format_checked_date(post.get('verifiedOn'))
    checked_html = f'<time datetime="{escape(str(post["verifiedOn"])[:10])}">Checked {checked_label}</time>' if checked_label else ''
    return f'''<article class="{'featured-post' if featured else 'post-card'}" {data}>
{f'<a class="cover-link" href="{url}" aria-label="Read {title}">{cover(post)}</a>' if cover(post) else ''}
<div class="post-card-content">{badge}<div class="article-meta"><span>{'Editor’s pick · ' if featured else ''}{category}</span><span>{minutes(post['body'])} min read</span>{checked_html}</div>
<h{'2' if featured else '3'}><a href="{url}">{title}</a></h{'2' if featured else '3'}><p>{escape(post['description'])}</p>
<a class="read-link" href="{url}">{read_label} <span aria-hidden="true">↗</span></a></div></article>'''


def news_items():
    news_path = TEMPLATES.parents[1] / 'frontend/src/data/cardNews.json'
    items = [item for item in json.loads(news_path.read_text()) if item.get('active') is True]
    items.sort(key=lambda item: item['verifiedOn'], reverse=True)
    return items


def news_section(origin):
    items = news_items()
    cards = []
    # Match the React homepage's editorial selection, falling back to the newest check.
    featured = sorted(items, key=lambda item: (bool(item.get('featured')), item['verifiedOn']), reverse=True)
    for item in featured[:1]:
        checked = date.fromisoformat(item['verifiedOn'])
        label = checked.strftime('%d %B %Y').lstrip('0')
        canonical = f"{origin}/guides/news/{escape(item['id'])}/"
        cards.append(f'''<article class="post-card news-card">
<div class="post-card-content"><div class="article-meta"><span>{escape(item['statusLabel'])}</span><time datetime="{checked.isoformat()}">Verified {label}</time></div><h3><a href="{canonical}">{escape(item['headline'])}</a></h3><p>{escape(item['summary'])}</p><p class="news-caveat">{escape(item['availabilityNote'])}</p><a class="read-link" href="{canonical}">Read the update <span aria-hidden="true">→</span></a></div></article>''')
    if not cards:
        return ''
    return f'''<section class="top-news" aria-labelledby="news-title"><div class="news-heading"><div><h2 id="news-title">Latest issuer update</h2><p>Fee, benefit and rewards changes with links to official sources.</p></div><a class="read-link" href="{origin}/guides/news/">View all updates <span aria-hidden="true">›</span></a></div><div class="article-grid">{''.join(cards)}</div><p class="news-disclosure">Dates show when FindMyBest.cards checked the source. Issuer terms control; check the notice for your specific card. <span>Editorial corrections: <a href="mailto:hi@findmybest.cards">hi@findmybest.cards</a>.</span></p></section>'''


def render_news_archive(origin, share):
    items = news_items()
    cards = []
    posts = []
    for item in items:
        checked = date.fromisoformat(item['verifiedOn'])
        label = checked.strftime('%d %B %Y').lstrip('0')
        slug = item['id']
        canonical = f'{origin}/guides/news/{slug}/'
        title = item['headline']
        description = item['summary']
        details = item.get('details') or []
        detail_sections = ''.join(f'<section><h2>{escape(detail["heading"])}</h2><p>{escape(detail["body"])}</p></section>' for detail in details)
        official_sources = item.get('officialSources') or [{'label': item['sourceLabel'], 'url': item['sourceUrl']}]
        source_links = ''.join(f'<li><a href="{escape(source["url"])}" target="_blank" rel="noopener noreferrer">{escape(source["label"])}</a></li>' for source in official_sources)
        body = f'''<h1>{escape(title)}</h1><p>{escape(description)}</p>
<p class="muted">{escape(item['availabilityNote'])}</p>
{detail_sections}
<h2>Issuer source</h2><ul>{source_links}</ul>
<p class="muted">Checked <time datetime="{checked.isoformat()}">{label}</time>. Issuer terms control; verify the notice for your card.</p>
<aside class="editorial-trust"><p>We separate the issuer’s effective date from our verification date. Reward and fee comparisons use the documented issuer terms and include applicable 18% GST in fee examples.</p><p><a href="{origin}/about/">About FindMyBest.cards</a> · <a href="{origin}/methodology/">Read our research and reward-value methodology</a> · <a href="mailto:hi@findmybest.cards">Send an editorial correction</a></p></aside>'''
        post = {'slug': slug, 'title': title, 'description': description, 'url': canonical,
                'destination': item['sourceUrl'], 'body': body, 'category': 'Card updates',
                'standfirst': description, 'verifiedOn': checked.isoformat(),
                'schema': {'@context': 'https://schema.org', '@type': 'Article', 'headline': title,
                           'description': description, 'url': canonical,
                           'datePublished': checked.isoformat(), 'dateModified': checked.isoformat(),
                           'image': f'{origin}/og-default.png',
                           'author': {'@type': 'Organization', 'name': 'FindMyBest.cards', 'url': f'{origin}/methodology/', 'email': 'hi@findmybest.cards'},
                           'publisher': {'@type': 'Organization', 'name': 'FindMyBest.cards', 'url': f'{origin}/', 'email': 'hi@findmybest.cards'}}}
        posts.append(post)
        cards.append(f'''<article class="post-card news-card"><div class="post-card-content"><div class="article-meta"><span>{escape(item['statusLabel'])}</span><time datetime="{checked.isoformat()}">Verified {label}</time></div><h2><a href="{canonical}">{escape(title)}</a></h2><p>{escape(description)}</p><a class="read-link" href="{canonical}">Read the update <span aria-hidden="true">→</span></a></div></article>''')
    content = f'''<section class="journal-hero wrap"><nav class="card-breadcrumb" aria-label="Breadcrumb"><a href="{origin}/">Home</a> / <a href="{origin}/guides/">Guides &amp; News</a> / News &amp; updates</nav><h1>Credit card news &amp; rule updates</h1><p class="hero-description">Sourced card launches, upcoming changes and issuer notices, with checked dates and links to the original terms. <a href="{origin}/guides/india-credit-card-changes-2026-2027/">Read the consolidated Nov 2026 – Jul 2027 report &amp; dataset →</a></p></section><div class="wrap journal-content"><section class="article-library" data-directory="updates">{directory_controls("Search news and rule updates", "e.g. lounge access")}<div class="article-grid">{''.join(cards)}</div><p class="news-disclosure">Issuer terms remain authoritative. Dates show when FindMyBest.cards checked a source, not necessarily its effective date. Editorial corrections: <a href="mailto:hi@findmybest.cards">hi@findmybest.cards</a>.</p><section class="topic-clusters" aria-label="Explore credit card topics"><h2>Explore credit card topics</h2><ul><li><a href="{origin}/categories/cashback/">Compare cashback cards by rewards and annual fees</a></li><li><a href="{origin}/categories/travel/">Explore travel cards and lounge benefits</a></li><li><a href="{origin}/categories/online-shopping/">Browse online shopping and co-branded cards</a></li><li><a href="{origin}/compare/">Compare cards side by side</a></li><li><a href="{origin}/calculator/">Estimate annual value after fees and GST</a></li><li><a href="{origin}/reward-calculator/">Compare reward points and transfer values</a></li><li><a href="{origin}/mcc-checker/">Scan a UPI QR or search Indian merchant category codes</a></li><li><a href="{origin}/wallet-picker/">Pick the best card in your wallet for a purchase</a></li><li><a href="{origin}/lounge-checker/">Check lounge access and spend criteria by card</a></li></ul></section><aside class="editorial-trust"><p>We separate the issuer’s effective date from our verification date. Reward and fee comparisons use the documented issuer terms and include applicable 18% GST in fee examples.</p><p><a href="{origin}/about/">About FindMyBest.cards</a> · <a href="{origin}/methodology/">Read our research and reward-value methodology</a> · <a href="mailto:hi@findmybest.cards">Send an editorial correction</a></p></aside></section><div class="index-share">{share}</div></div>'''
    news_crumb = {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': 1, 'name': 'Home', 'item': f'{origin}/'},
        {'@type': 'ListItem', 'position': 2, 'name': 'Guides & News', 'item': f'{origin}/guides/'},
        {'@type': 'ListItem', 'position': 3, 'name': 'News & Updates', 'item': f'{origin}/guides/news/'},
    ]}
    schema = {'@context': 'https://schema.org', '@type': 'CollectionPage', 'name': 'Credit card news & updates | FindMyBest.cards', 'description': 'Sourced Indian credit card announcements and issuer updates.', 'url': f'{origin}/guides/news/', 'hasPart': [{'@type': 'Article', 'headline': p['title'], 'description': p['description'], 'url': p['url']} for p in posts]}
    return shell('Credit card news & updates | FindMyBest.cards', 'Sourced Indian credit card announcements and issuer updates, with verified dates and links to official notices.', f'{origin}/guides/news/', content, origin, schema, extra_schema=news_crumb), posts


def render_index(posts, origin, share):
    posts = [post for post in posts if post['category'] != 'Card management']
    ordered = sorted(
        posts,
        key=lambda post: (
            (1, post['priorityRank']) if post.get('priorityRank') is not None
            else (2, post['slug']) if post['category'] == 'Card comparisons'
            else (0, post['slug'])
        ),
    )
    guide_only = [post for post in ordered if post['category'] != 'Card comparisons']
    comparison_count = len(ordered) - len(guide_only)
    categories = list(dict.fromkeys(post['category'] for post in ordered))
    filters = '<button type="button" data-filter="all" aria-pressed="true">All articles</button>' + ''.join(f'<button type="button" data-filter="{escape(cat)}" aria-pressed="false">{escape(cat)}</button>' for cat in categories)
    cards = ''.join(article_card(post) for post in ordered)
    description = 'Guides, comparisons and issuer updates for Indian credit cards. Check fees + 18% GST, reward caps and exclusions before you apply.'
    show_more = (
        f'<div class="library-actions" id="comparison-actions" hidden>'
        f'<button type="button" class="show-more-btn" id="show-all-comparisons">Show all {comparison_count} comparisons</button>'
        f'<a class="read-link" href="{origin}/compare/">Open comparison directory <span aria-hidden="true">›</span></a>'
        f'</div>'
        if comparison_count > 6 else ''
    )
    content = f'''<section class="journal-hero wrap"><nav class="card-breadcrumb" aria-label="Breadcrumb"><a href="{origin}/">Home</a> / Guides &amp; News</nav><h1>Credit card guides &amp; news</h1><p class="hero-description">{description}</p></section>
<div class="wrap journal-content">
{news_section(origin)}
<section id="all-guides" class="article-library" aria-labelledby="library-title"><div class="guide-controls"><div class="library-heading"><div><h2 id="library-title">All articles &amp; guides</h2><p id="result-count" class="result-count" role="status" aria-live="polite">{len(posts)} articles to explore</p></div><label class="search-label"><span>Search guides</span><input type="search" id="guide-search" placeholder="Search a topic or issuer…" aria-label="Search guides"></label></div>
<div class="topic-filters" role="group" aria-label="Filter guides by topic">{filters}</div></div>
<div class="article-grid">{cards}</div>{show_more}<div id="no-results" class="empty-state" hidden><h3>No guides found</h3><p>Try another topic or issuer.</p><button type="button" id="reset-search">Show all guides</button></div></section>
<section class="editorial-note"><h2>Useful advice, with the fine print.</h2><p>Our guides connect you to maintained card details and official issuer sources. Shortlists are editorial starting points, not approval promises or paid rankings.</p><a class="read-link" href="{origin}/methodology/">How we research cards <span aria-hidden="true">›</span></a></section><div class="index-share">{share}</div></div>'''
    schema = {'@context': 'https://schema.org', '@type': 'Blog', 'name': 'FindMyBest.cards Journal', 'description': description, 'url': f'{origin}/guides/', 'blogPost': [{'@type': 'BlogPosting', 'headline': p['title'], 'url': p['url'], 'description': p['description']} for p in guide_only]}
    guides_crumb = {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': 1, 'name': 'Home', 'item': f'{origin}/'},
        {'@type': 'ListItem', 'position': 2, 'name': 'Guides & News', 'item': f'{origin}/guides/'},
    ]}
    script = '<script>' + (TEMPLATES / 'guide-blog.js').read_text() + '</script>'
    return shell('Credit Card Guides & News (2026) | FindMyBest.cards', description, f'{origin}/guides/', content, origin, schema, script, extra_schema=guides_crumb)


def render_article(post, posts, origin, share):
    next_label = "Explore in FindMyBest.cards" if post["destination"].startswith(origin + "/") else "Read the original issuer notice"
    body = re.sub(r'^<h1>.*?</h1><p>.*?</p>', '', post['body'], count=1, flags=re.S)
    closing = post['category'] == 'Card management'
    if post['slug'] == 'close-credit-card-india':
        body += '''<h2>RBI’s seven-working-day closure rule</h2>
<p>Under the RBI’s credit-card directions, an issuer must honour a closure request within seven working days, subject to the cardholder paying all dues. If dues remain, the seven-working-day period is counted after excluding the time taken by the cardholder to clear them.</p>
<p>If the issuer misses the deadline, it must pay ₹500 per calendar day of delay until closure, provided there is no outstanding balance in the account. The rule applies to the issuer; keep evidence of when your complete request was received and when any dues were cleared.</p>
<h2>Make a request you can prove</h2>
<ol><li>Pay the full outstanding balance and save the payment confirmation. Redeem rewards that may expire and move recurring payments to another method.</li>
<li>Submit the closure request through an official channel offered by your issuer, such as its helpline, dedicated email, IVR, website, netbanking (internet banking) or mobile app. The RBI says issuers must provide multiple channels and must not insist on post or another method that delays receipt. Use contact details on the issuer’s official website.</li>
<li>Save a copy of the request, delivery confirmation, timestamp, ticket or service-request number, and any reply. A phone call can help you locate the right channel, but do not rely on a call alone; ask for written confirmation.</li>
<li>Ask the issuer to confirm in writing that the card account is closed, the closure date, and that no dues remain. Cut up or securely destroy the physical card only after closure is confirmed.</li></ol>
<h2>If the issuer does not close the card on time</h2>
<p>First follow up through the issuer’s grievance-redressal channel, quoting your ticket number and attaching the request and payment records. If unresolved, escalate to the issuer’s Principal Nodal Officer (PNO) using the contact details published by the issuer.</p>
<p>If the issuer rejects your complaint, gives an unsatisfactory response, or does not respond within 30 days of receiving it, you can lodge a complaint under the RBI Integrated Ombudsman Scheme through the <a href="https://cms.rbi.org.in/" target="_blank" rel="noopener noreferrer">RBI Complaint Management System (CMS)</a>. Include your correspondence, request timestamp, ticket number, payment proof and the issuer’s response (if any). The RBI scheme is cost-free for customers of covered regulated entities.</p>
<p><strong>Official reference:</strong> <a href="https://rbi.org.in/scripts/BS_ViewMasDirections.aspx?id=13155" target="_blank" rel="noopener noreferrer">RBI Master Direction – Credit Card and Debit Card: Issuance and Conduct Directions</a>. Check the current direction and your issuer’s published process before acting.</p>'''
        issuer_guides = [p for p in posts if p['category'] == 'Card management' and p['slug'] != post['slug']]
        body += '<h2>Find your issuer’s closure guide</h2><ul>' + ''.join(
            f'<li><a href="{escape(p["url"])}">{escape(p["title"])}</a></li>' for p in issuer_guides
        ) + '</ul>'
    if closing and post['slug'] != 'close-credit-card-india':
        back_url, back_label = f'{origin}/guides/close-credit-card-india/', '← Card closure guide'
    elif post.get('category') == 'Card updates' and post['slug'] != 'new-credit-cards':
        back_url, back_label = f'{origin}/guides/news/', '← All news &amp; updates'
    else:
        back_url, back_label = f'{origin}/guides/', '← All guides'
    related = [p for p in posts if p['slug'] != post['slug'] and (p['category'] == 'Card management') == closing]
    if post['slug'] == 'close-credit-card-india':
        listed = {p['slug'] for p in posts if p['category'] == 'Card management' and p['slug'] != post['slug']}
        related = [p for p in posts if p['slug'] not in listed and p['slug'] != post['slug']]
    related.sort(key=lambda p: p['category'] != post['category'])
    related_cards = ''.join(article_card(p) for p in related[:3])
    action_label = 'Compare fees. Check exclusions. Choose for your usual spending.' if not closing else 'Check your balance. Follow the issuer’s closure process.'
    checked_date = format_checked_date(post.get('verifiedOn'))
    checked_iso = str(post.get('verifiedOn') or '')[:10]
    checked_html = f'<span>·</span><span>Checked <time datetime="{escape(checked_iso)}">{escape(checked_date)}</time></span>' if checked_date else ''
    content = f'''<div class="reading-wrap"><nav class="card-breadcrumb" aria-label="Breadcrumb"><a href="{origin}/">Home</a> <span aria-hidden="true">/</span> <a href="{back_url}">{back_label}</a></nav><article class="article-card"><header class="article-header"><p class="eyebrow">{escape(post['category'])}</p><h1>{escape(post['title'])}</h1><p class="standfirst">{escape(explicit_fee_tax(post.get('standfirst', post['description'])))}</p><p class="guide-action-label">{escape(action_label)}</p><div class="byline"><span>By <a href="{origin}/about/"><strong>FindMyBest.cards editorial</strong></a></span><span>·</span><span>{minutes(body)} min read</span>{checked_html}</div></header><div class="prose">{body}</div>
<div class="article-next"><p>Ready to put this into practice?</p><a class="nav-cta" href="{escape(post['destination'])}">{next_label} <span aria-hidden="true">→</span></a></div></article><div class="index-share">{share}</div></div>
<section class="wrap related-posts" aria-labelledby="related-title"><h2 id="related-title">More guides to read</h2><div class="article-grid">{related_cards}</div></section>'''
    first_art = (post.get('artwork') or [{}])[0].get('url')
    article_image = (origin + first_art if first_art.startswith('/') else first_art) if first_art else f'{origin}/og-default.png'
    schema = post.get('schema') or {'@context': 'https://schema.org', '@type': 'Article', 'headline': post['title'], 'description': post['description'], 'url': post['url'], 'inLanguage': 'en-IN', 'author': {'@type': 'Organization', 'name': 'FindMyBest.cards', 'url': f'{origin}/about/', 'email': 'hi@findmybest.cards', 'sameAs': ['https://x.com/findMyBestCards']}}
    nodes = schema.get('@graph', [schema])
    for node in nodes:
        if node.get('@type') in ('Article', 'BlogPosting', 'NewsArticle'):
            node.setdefault('author', {'@type': 'Organization', 'name': 'FindMyBest.cards', 'url': f'{origin}/about/', 'sameAs': ['https://x.com/findMyBestCards']})
            node['author']['url'] = f'{origin}/methodology/'
            node.setdefault('publisher', {'@type': 'Organization', '@id': f'{origin}/#organization', 'name': 'FindMyBest.cards', 'url': f'{origin}/', 'logo': {'@type': 'ImageObject', 'url': f'{origin}/apple-touch-icon.png', 'width': 180, 'height': 180}, 'email': 'hi@findmybest.cards', 'sameAs': ['https://x.com/findMyBestCards']})
            node.setdefault('mainEntityOfPage', {'@type': 'WebPage', '@id': post['url']})
            node.setdefault('inLanguage', 'en-IN')
            node.setdefault('image', article_image)
            if re.fullmatch(r'\d{4}-\d{2}-\d{2}', checked_iso):
                node.setdefault('dateModified', checked_iso)
                node.setdefault('datePublished', str(post.get('publishedOn') or checked_iso)[:10])
                if node.get('datePublished') and node.get('dateModified') and node['dateModified'] < node['datePublished']:
                    node['dateModified'] = node['datePublished']
    crumb_items = [
        {'@type': 'ListItem', 'position': 1, 'name': 'Home', 'item': f'{origin}/'},
        {'@type': 'ListItem', 'position': 2, 'name': 'Guides & News', 'item': f'{origin}/guides/'},
    ]
    if closing and post['slug'] != 'close-credit-card-india':
        crumb_items.append({'@type': 'ListItem', 'position': 3, 'name': 'Close a credit card', 'item': f'{origin}/guides/close-credit-card-india/'})
    elif post.get('category') == 'Card updates' and post['slug'] != 'new-credit-cards':
        crumb_items.append({'@type': 'ListItem', 'position': 3, 'name': 'News & Updates', 'item': f'{origin}/guides/news/'})
    crumb_items.append({'@type': 'ListItem', 'position': len(crumb_items) + 1, 'name': post['title'], 'item': post['url']})
    article_crumb = {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': crumb_items}
    title_base = post.get('seoTitle') or post['title']
    if post['slug'].startswith('best-') and '2026' not in title_base and len(f'{title_base} (2026) | FindMyBest.cards') <= 60:
        title_base = f'{title_base} (2026)'
    elif post['slug'].startswith('best-') and '2026' not in title_base and len(f'{title_base} (2026) | FindMyBest') <= 60:
        title_base = f'{title_base} (2026)'
    full_title = f'{title_base} | FindMyBest.cards'
    if len(full_title) > 60:
        full_title = f'{title_base} | FindMyBest'
    if len(full_title) > 60:
        full_title = title_base[:60].rstrip(' :|-—')
    return shell(full_title, post.get('standfirst', post['description']), post['url'], content, origin, schema, image_url=article_image, extra_schema=article_crumb)
