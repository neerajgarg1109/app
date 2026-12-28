"""Phase 3 SEO helpers: unique card-economics/sibling diffs and 2026-2027 rule-change report."""
from collections import Counter
import html
from urllib.parse import quote

from financial_copy import explicit_fee_tax, time_tag

REPORT_SLUG = "india-credit-card-changes-2026-2027"
REPORT_TITLE = "Indian credit card changes report: Nov 2026 – Jul 2027"
REPORT_SEO_TITLE = "India Credit Card Changes (2026–2027)"
REPORT_DESC = (
    "Dated tracker of 12 verified Indian credit card fee hikes, devaluations "
    "and launches across HDFC, Axis, ICICI, SBI and RBL with official sources."
)


def _inr(amount):
    rounded = round(float(amount))
    sign = "−" if rounded < 0 else ""
    digits = str(abs(rounded))
    if len(digits) > 3:
        head, tail = digits[:-3], digits[-3:]
        groups = []
        while head:
            groups.insert(0, head[-2:])
            head = head[:-2]
        digits = ",".join(groups) + "," + tail
    return f"{sign}₹{digits}"


def _issuer_rank_text(card, same_issuer):
    known = [c for c in same_issuer if c.get("annualFeeAmount") is not None]
    amt = card.get("annualFeeAmount")
    total_cards = len(same_issuer)
    if amt is None or not known:
        return f"1 of {total_cards} tracked {card['issuer']} cards (fee unverified)"
    lower = sum(1 for c in known if c["annualFeeAmount"] < amt)
    equal = sum(1 for c in known if c["annualFeeAmount"] == amt)
    rank = lower + 1
    if rank == 1:
        pos = f"tied lowest fee" if equal > 1 else "lowest annual fee"
    elif lower + equal == len(known):
        pos = f"tied highest fee" if equal > 1 else "highest annual fee"
    else:
        suffix = "th" if 11 <= rank % 100 <= 13 else {1: "st", 2: "nd", 3: "rd"}.get(rank % 10, "th")
        pos = f"{rank}{suffix} lowest fee"
    return f"{pos} among {len(known)} fee-verified {card['issuer']} cards ({total_cards} tracked)"


def _closest_sibling(card, all_cards):
    fee = card.get("annualFeeAmount")
    same_issuer = [c for c in all_cards if c["id"] != card["id"] and c["issuer"] == card["issuer"] and c.get("active", True)]
    pool = same_issuer if same_issuer else [c for c in all_cards if c["id"] != card["id"] and c.get("active", True)]
    if not pool:
        return None
    card_tags = set(card.get("bestFor") or [])
    card_reward = (card.get("rewardLine") or "").strip().casefold()

    def score(cand):
        cand_fee = cand.get("annualFeeAmount")
        fee_gap = abs((cand_fee or 0) - (fee or 0)) if (cand_fee is not None and fee is not None) else 999999
        same_reward = (cand.get("rewardLine") or "").strip().casefold() == card_reward
        shared_tags = len(card_tags & set(cand.get("bestFor") or []))
        return (
            not cand.get("applicationsOpen", True),
            same_reward,
            fee_gap,
            -shared_tags,
            -len(cand.get("sourceUrls") or []),
            cand["id"],
        )

    return min(pool, key=score)


def _fee_delta_line(label, this_amt, other_amt, other_name):
    if this_amt is None or other_amt is None:
        return None
    if this_amt == other_amt:
        return f"{label}: same listed amount as {other_name} ({_inr(this_amt)} before GST)" if this_amt else f"{label}: ₹0 on both cards"
    diff = abs(this_amt - other_amt)
    direction = "less" if this_amt < other_amt else "more"
    return f"{label}: {_inr(diff)} {direction} before GST ({_inr(diff * 1.18)} incl. 18% GST) than {other_name}"


def build_card_economics_section(card, all_cards, origin, comparisons_for_card, waiver_fn, slug_fn):
    """Render concise, unique issuer-relative economics and numeric delta vs closest sibling."""
    del slug_fn  # Preserved for caller compatibility.
    esc = html.escape
    same_issuer = [c for c in all_cards if c["issuer"] == card["issuer"] and c.get("active", True)]
    fee = card.get("annualFeeAmount")
    waiver = waiver_fn(card)
    monthly_fee_eq = f"{_inr(fee * 1.18 / 12)}/month in usable benefits" if fee else "₹0/month recurring fee"
    rank_text = _issuer_rank_text(card, same_issuer)

    facts = [
        ("Issuer fee standing", rank_text),
        ("Monthly fee hurdle (incl. 18% GST)", monthly_fee_eq),
    ]
    if waiver:
        facts.append((
            "Renewal waiver pace",
            f"{_inr(waiver)}/year ({_inr(waiver / 4)}/quarter · ~{_inr(waiver / 12)}/month eligible spend)",
        ))
    if card.get("forexMarkup"):
        facts.append(("Forex markup", explicit_fee_tax(card["forexMarkup"])))
    if card.get("network"):
        facts.append(("Card network", str(card["network"])))

    facts_html = "".join(
        f'<div><dt>{esc(label)}</dt><dd>{esc(val)}</dd></div>'
        for label, val in facts
    )

    sibling = _closest_sibling(card, all_cards)
    sibling_html = ""
    if sibling:
        sib_waiver = waiver_fn(sibling)
        pair_match = next(
            (cmp_slug for cmp_slug, left_id, right_id in comparisons_for_card if sibling["id"] in (left_id, right_id)),
            None,
        )
        pair_link = (
            f' · <a href="{origin}/compare/{quote(pair_match)}/">Full side-by-side comparison →</a>'
            if pair_match else ""
        )
        sib_short = sibling.get("shortName") or sibling["name"]
        deltas = []
        annual_delta = _fee_delta_line("Annual fee", fee, sibling.get("annualFeeAmount"), sib_short)
        if annual_delta:
            deltas.append(annual_delta)
        joining_delta = _fee_delta_line("Joining fee", card.get("joiningFeeAmount"), sibling.get("joiningFeeAmount"), sib_short)
        if joining_delta:
            deltas.append(joining_delta)
        if waiver is not None and sib_waiver is not None:
            if waiver == sib_waiver:
                deltas.append(f"Renewal waiver threshold: same ({_inr(waiver)}/year)")
            else:
                wdiff = abs(waiver - sib_waiver)
                wdir = "lower" if waiver < sib_waiver else "higher"
                deltas.append(f"Renewal waiver threshold: {_inr(wdiff)}/year {wdir} than {sib_short}")
        elif waiver is not None:
            deltas.append(f"Renewal waiver: {_inr(waiver)}/year listed (not verified on {sib_short})")
        elif sib_waiver is not None:
            deltas.append(f"Renewal waiver: not verified here ({_inr(sib_waiver)}/year on {sib_short})")
        relation = f"closest {esc(card['issuer'])} sibling" if sibling["issuer"] == card["issuer"] else "closest fee-tier peer"
        delta_list = "".join(f"<li>{esc(line)}</li>" for line in deltas)
        sibling_html = (
            f'<h3>Closest alternative: <a href="{origin}/cards/{quote(sibling["id"])}/">{esc(sib_short)}</a> ({relation})</h3>'
            f'{f"<ul>{delta_list}</ul>" if delta_list else ""}'
            f'<p><a href="{origin}/cards/{quote(sibling["id"])}/">Compare rewards &amp; terms on {esc(sib_short)}</a>{pair_link}</p>'
        )

    return (
        f'<section class="card" aria-labelledby="economics-snapshot-title">'
        f'<h2 id="economics-snapshot-title">Fee standing &amp; closest alternative</h2>'
        f'<dl class="card-facts">{facts_html}</dl>'
        f'{sibling_html}</section>'
    )


def build_rule_change_report_post(news_items, cards, origin, slug_fn):
    """Build an original, data-grounded Q4 2026 - Q1 2027 Indian card rule-change report."""
    esc = html.escape
    active = [item for item in news_items if item.get("active") is True]
    latest_check = max((item.get("verifiedOn") or "" for item in active), default="2026-12-11")
    issuer_card_counts = Counter(card["issuer"] for card in cards if card.get("active", True))
    issuer_news_counts = Counter(item["issuer"] for item in active)
    issuer_latest = {}
    for item in active:
        iss = item["issuer"]
        if item.get("verifiedOn", "") > issuer_latest.get(iss, ""):
            issuer_latest[iss] = item["verifiedOn"]

    def bucket_for(item):
        if item.get("status") == "announcement":
            return "announcements"
        label = (item.get("statusLabel") or "") + " " + (item.get("headline") or "")
        if "2027" in label:
            return "upcoming_2027"
        return "effective_2026"

    groups = {
        "upcoming_2027": ("Upcoming changes taking effect in 2027", [i for i in active if bucket_for(i) == "upcoming_2027"]),
        "effective_2026": ("Changes effective in Nov–Dec 2026", [i for i in active if bucket_for(i) == "effective_2026"]),
        "announcements": ("New card launches & invitations", [i for i in active if bucket_for(i) == "announcements"]),
    }

    def render_table(items, caption):
        rows = "".join(
            f'<tr><th scope="row"><a href="{origin}/guides/news/{quote(item["id"])}/">{esc(item["headline"])}</a>'
            f'<br><span class="muted">{esc(item["cardName"])}</span></th>'
            f'<td>{esc(item["issuer"])}</td>'
            f'<td>{esc(item["statusLabel"])}</td>'
            f'<td>{time_tag(item["verifiedOn"])}</td>'
            f'<td><a href="{esc(item["sourceUrl"])}" target="_blank" rel="noopener noreferrer">{esc(item["sourceLabel"])}</a></td></tr>'
            for item in sorted(items, key=lambda x: x.get("verifiedOn", ""), reverse=True)
        )
        return (
            f'<div class="table-scroll"><table><caption>{esc(caption)}</caption>'
            f'<thead><tr><th scope="col">Change &amp; affected cards</th><th scope="col">Issuer</th>'
            f'<th scope="col">Effective / status</th><th scope="col">Source checked</th>'
            f'<th scope="col">Official notice</th></tr></thead><tbody>{rows}</tbody></table></div>'
        )

    issuer_rows = "".join(
        f'<tr><th scope="row"><a href="{origin}/issuers/{slug_fn(iss)}/">{esc(iss)}</a></th>'
        f'<td>{cnt}</td><td>{issuer_card_counts.get(iss, 0)}</td>'
        f'<td>{time_tag(issuer_latest.get(iss, ""))}</td></tr>'
        for iss, cnt in sorted(issuer_news_counts.items(), key=lambda kv: (-kv[1], kv[0]))
    )

    sections_html = ""
    for key in ("upcoming_2027", "effective_2026", "announcements"):
        heading, items = groups[key]
        if items:
            sections_html += f'<h2>{esc(heading)} ({len(items)})</h2>{render_table(items, heading)}'

    body = (
        f'<h1>{esc(REPORT_TITLE)}</h1>'
        f'<p>A consolidated, source-linked log of all <strong>{len(active)} active Indian credit card notices</strong> tracked in FindMyBest.cards across <strong>{len(issuer_news_counts)} major issuers</strong>, grouped by actual effective window (as of {time_tag("2026-12-27")}).</p>'
        f'<section class="card" aria-label="Report snapshot"><dl class="card-facts">'
        f'<div><dt>Active notices tracked</dt><dd>{len(active)}</dd></div>'
        f'<div><dt>Upcoming in 2027</dt><dd>{len(groups["upcoming_2027"][1])}</dd></div>'
        f'<div><dt>Effective Nov–Dec 2026</dt><dd>{len(groups["effective_2026"][1])}</dd></div>'
        f'<div><dt>New launches / invites</dt><dd>{len(groups["announcements"][1])}</dd></div>'
        f'<div><dt>Latest source check</dt><dd>{time_tag(latest_check)}</dd></div>'
        f'</dl></section>'
        f'{sections_html}'
        f'<h2>Activity by issuer</h2>'
        f'<div class="table-scroll"><table><caption>Active issuer notices compared with tracked catalogue size</caption>'
        f'<thead><tr><th scope="col">Issuer</th><th scope="col">Active notices</th><th scope="col">Cards tracked</th><th scope="col">Latest check</th></tr></thead>'
        f'<tbody>{issuer_rows}</tbody></table></div>'
        f'<h2>Key takeaways for Indian cardholders</h2><ul>'
        f'<li><strong>Phased 2027 fee &amp; transfer resets:</strong> Axis Bank raises annual fees and lowers partner transfer ratios on ATLAS, MAGNUS and MAGNUS for BURGUNDY across 1 Jan, 1 Apr and 1 Jul 2027; HDFC Bank swaps UPI RuPay PayZapp 3% CashPoints to pharmacy from 1 Jan 2027.</li>'
        f'<li><strong>Category &amp; MCC fee triggers matter more than ever:</strong> SBI Card’s 1% fee on transport (&gt;₹30,000/txn) and fuel (&gt;₹50,000/cycle) took effect 1 Dec 2026, while RBL Bank restored utility (MCC 4900) and rent (MCC 6513) rewards and dropped its 1% fee. Check merchant coding before large payments with the <a href="{origin}/mcc-checker/">Indian MCC &amp; QR Checker</a>.</li>'
        f'<li><strong>Manual reward claims &amp; expiries:</strong> HDFC Tata NeuCoins earned from 25 Nov 2026 require manual claiming inside the Tata Neu app within 12 months of statement generation.</li>'
        f'<li><strong>Always verify before renewal:</strong> Use the <a href="{origin}/calculator/">annual value calculator</a> and <a href="{origin}/lounge-checker/">lounge spend checker</a> to check whether your cards still clear their fee + 18% GST after these updates.</li>'
        f'</ul>'
        f'<h2>Open data &amp; citing this report</h2>'
        f'<p>Journalists, researchers and cardholders may cite these dated figures with attribution to <a href="{origin}/guides/{REPORT_SLUG}/">FindMyBest.cards</a>. Download our source-linked flagship <a href="{origin}/card-terms-data.csv">card terms CSV</a> or the open <a href="{origin}/indian-mcc-codes.json">119-code Indian MCC JSON dataset</a>.</p>'
        f'<p class="muted">Notice records reflect official issuer notices checked between {time_tag(min(i["verifiedOn"] for i in active))} and {time_tag(latest_check)}. Issuer terms remain authoritative; report outdated entries to <a href="mailto:hi@findmybest.cards">hi@findmybest.cards</a>.</p>'
    )

    canonical = f"{origin}/guides/{REPORT_SLUG}/"
    schema = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "Article",
                "headline": REPORT_TITLE,
                "description": REPORT_DESC,
                "url": canonical,
                "inLanguage": "en-IN",
                "datePublished": "2026-12-27",
                "dateModified": max("2026-12-27", latest_check),
            },
            {
                "@type": "Dataset",
                "name": "FindMyBest.cards Indian Credit Card Rule Changes Dataset (Nov 2026 – Jul 2027)",
                "description": REPORT_DESC,
                "url": canonical,
                "license": "https://creativecommons.org/licenses/by/4.0/",
                "creator": {"@type": "Organization", "name": "FindMyBest.cards", "url": f"{origin}/", "logo": {"@type": "ImageObject", "url": f"{origin}/apple-touch-icon.png", "width": 180, "height": 180}},
                "temporalCoverage": "2026-11/2027-07",
                "distribution": [
                    {"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": f"{origin}/card-terms-data.csv"},
                    {"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": f"{origin}/indian-mcc-codes.json"},
                ],
            },
        ],
    }
    return {
        "slug": REPORT_SLUG,
        "title": REPORT_TITLE,
        "seoTitle": REPORT_SEO_TITLE,
        "description": REPORT_DESC,
        "standfirst": REPORT_DESC,
        "url": canonical,
        "destination": f"{origin}/guides/news/",
        "body": body,
        "category": "Card research",
        "verifiedOn": latest_check,
        "publishedOn": "2026-12-27",
        "schema": schema,
    }
