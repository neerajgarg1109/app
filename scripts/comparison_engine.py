"""Build-time comparison content; only the bounded spending scenario is interactive."""
import json
import hashlib
import re
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from html import escape
from pathlib import Path
from urllib.parse import quote, urlencode
from financial_copy import fee_copy, explicit_fee_tax, time_tag
from priority_comparisons import CATEGORY_NOTES

DATA = Path(__file__).with_name('data')
TOP_COMPARISONS = json.loads((DATA / 'top_comparisons.json').read_text())
PRIORITY = {row['slug']: row for row in TOP_COMPARISONS}
MITC = json.loads((DATA / 'comparison_mitc.json').read_text()) if (DATA / 'comparison_mitc.json').exists() else {}
YEAR = date.today().year
CATEGORIES = {'online': 'Eligible non-Tata online retail', 'croma-online': 'Eligible online Croma purchase', 'upi': 'UPI / QR', 'dining': 'Eligible dining', 'groceries': 'Eligible groceries', 'travel': 'Eligible travel', 'utilities': 'Eligible non-UPI utility payments'}
RULES = {
    'sbi-cashback-sbi': {'online': [.05, 2000], 'croma-online': [.05, 2000], 'upi': [0, 0], 'utilities': [0, 0]},
    'hdfc-tata-neu-infinity': {'online': [.015, None], 'croma-online': [.05, 30000], 'dining': [.015, None], 'groceries': [.015, 2000], 'travel': [.015, None], 'utilities': [.015, 2000]},
    'hdfc-millennia-credit-card': {'online': [.05, 1000]},
    'icici-amazon-pay-credit-card': {'online': [.01, None]},
    'axis-flipkart-axisbank-credit-card': {'online': [.05, 4000, 3]},
    'hsbc-live-plus': {'dining': [.10, 1200]},
    'axis-airtel-axis-bank-credit-card': {'online': [.01, None], 'utilities': [.10, 0]},
    'hdfc-swiggy-hdfc-bank-credit-card': {'dining': [.10, 1500], 'online': [.05, 1500]},
    'hdfc-swiggy-ornge-hdfc-bank-credit-card': {'dining': [.05, 1500], 'online': [.05, 1500]},
}
ASSUMPTIONS = {
    'hdfc-tata-neu-infinity': 'Online, dining and travel use the 1.5% base NeuCoin rate on eligible non-Tata retail purchases. Groceries and non-UPI utilities use 1.5% with a ₹2,000 monthly cap each. The Croma scenario assumes an eligible non-EMI Croma purchase and applies 5% NeuCoins. The calculator shows NeuCoins at their ₹1 eligible Tata redemption value, not as cash. Merchant eligibility, per-transaction round-down and the announced manual-claim/expiry rules can change realized value; selected NeuPass promotions are excluded. UPI is not modelled because it depends on the RuPay variant and UPI ID.',
    'hdfc-millennia-credit-card': 'Online scenario means listed 5% merchants only. CashPoints valued at ₹1 for statement redemption; redemption fee, minimum balance and timing are excluded.',
    'icici-amazon-pay-credit-card': 'Online scenario means eligible non-Amazon purchases earning 1%. Rewards are Amazon Pay balance valued at ₹1 per unit, not bank cash. Prime/Amazon 5% is a different basket.',
    'axis-flipkart-axisbank-credit-card': 'Online scenario means eligible Flipkart/Cleartrip purchases only, not all online merchants; ₹4,000 quarterly cap is applied to three equal months.',
    'hsbc-live-plus': 'Dining/grocery scenario means eligible accelerated purchases only; ₹1,200 monthly shared cap. No other accelerated purchases are assumed.',
    'axis-airtel-axis-bank-credit-card': 'Utility scenario assumes no 1% base-category purchases, so the current base-linked utility cap is zero. Partner-wallet benefits are excluded; online means eligible base-category purchases.',
    'hdfc-swiggy-hdfc-bank-credit-card': 'Dining scenario means eligible Swiggy orders of at least ₹249 each, not all dining/groceries. Online means eligible 5% merchant categories. Check which original/Ornge/BLCK variant you are offered.',
    'hdfc-swiggy-ornge-hdfc-bank-credit-card': 'Dining scenario means eligible Swiggy orders of at least ₹249 each; online means eligible 5% categories. Both share one ₹1,500 cycle cap; this model uses one category only.',
    'sbi-cashback-sbi': 'Eligible online purchases only; ₹2,000 per statement online cap. UPI network and excluded utility categories do not earn cashback in this model.',
}
MODEL_SOURCES = {
    'hdfc-tata-neu-infinity': [('Tata Neu Infinity reward terms', 'https://www.hdfc.bank.in/content/dam/hdfcbankpws/in/en/personal-banking/discover-products/cards/credit-cards/tata-neu-infinity-credit-card/pdf/tata_neu_infinity_card_tnc.pdf')],
    'sbi-cashback-sbi': [('SBI Cashback reward terms', 'https://www.sbicard.com/sbi-card-en/assets/docs/pdf/cashback-revised.pdf')],
    'hdfc-millennia-credit-card': [('Millennia reward terms', 'https://www.hdfc.bank.in/content/dam/hdfcbankpws/in/en/personal-banking/discover-products/cards/credit-cards/millennia-credit-card/pdf/terms-and-conditions.pdf')],
    'axis-airtel-axis-bank-credit-card': [('Airtel Axis Bank benefit terms', 'https://www.axis.bank.in/docs/default-source/default-document-library/terms-and-conditions-for-airtel-cbcc-cvp.pdf')],
    'axis-axis-bank-magnus-credit-card': [
        ('MAGNUS accelerated rewards terms (current)', 'https://www.axis.bank.in/docs/default-source/default-document-library/credit-cards/terms-and-conditions-for-accelerated-35-edge-reward-points.pdf'),
        ('MAGNUS changes effective 1 January 2027', 'https://www.axis.bank.in/docs/default-source/default-document-library/terms-and-conditions-for-revision-of-magnus-credit-card.pdf'),
        ('MAGNUS domestic lounge access terms', 'https://www.axis.bank.in/docs/default-source/default-document-library/axis-bank-airport-lounge-access-program.pdf'),
    ],
    'au-zenith-plus-credit-card': [
        ('AU announcement: Zenith+ zero forex markup (10 Dec 2026)', 'https://www.au.bank.in/about-us/media-centre'),
        ('AU press release: Zenith+ zero forex markup effective 1 Dec 2026 (PDF)', 'https://www.au.bank.in/pdfs/press-release/2026/Press-Release-AU-Small-Finance-Bank-Enhances-Travel-Benefits-for-Credit-Cardholders-Introduces-Zero-Forex-Markup-on-Zenith+-Metal-Card-and-Year-End-Booking-Offers.pdf'),
    ],
}
ISSUER_RULE_UPDATES = {
    'SBI Card': {
        'text': ('Effective 1 December 2026, SBI Card applies a 1% fee to each transportation transaction above ₹30,000 (MCC 4111, 4784, 4131). '
                 'If total fuel transactions in a billing cycle exceed ₹50,000 (MCC 5172, 5541, 5542, 5983), a 1% fee applies to total fuel spend. '
                 'See SBI Card’s notice and MITC for the exact calculation and applicability.'),
        'source': ('SBI Card notice and MITC for transportation and fuel fees effective 1 Dec 2026',
                   'https://www.sbicard.com/en/customer-notices.page'),
    },
}


MODEL_FINGERPRINTS = json.loads((DATA / 'comparison_model_fingerprints.json').read_text())
MODEL_FIELDS = ['network','rewardLine','highlights','exclusions','rewardRedemption','annualFee','annualFeeAmount','joiningFee','joiningFeeAmount','verifiedOn']


def rules_for(card):
    signature = hashlib.sha256(json.dumps({k:card.get(k) for k in MODEL_FIELDS},sort_keys=True,ensure_ascii=False).encode()).hexdigest()
    return RULES.get(card['id'], {}) if MODEL_FINGERPRINTS.get(card['id']) == signature else {}


def money(value):
    rounded = f'{Decimal(str(value)).quantize(Decimal(".01"), rounding=ROUND_HALF_UP):.2f}'
    whole, fraction = rounded.split('.')
    sign = '-' if whole.startswith('-') else ''
    whole = whole.lstrip('-')
    groups = [whole[-3:]]
    whole = whole[:-3]
    while whole:
        groups.insert(0, whole[-2:])
        whole = whole[:-2]
    return '₹' + sign + ','.join(groups) + '.' + fraction


def waiver(card):
    # Use the existing catalogue's sourced waiver parser, never guess from the fee tier.
    from cards_seed import card_economics_profile
    return card_economics_profile(card)['feeWaiverThreshold']


def short_name(card):
    aliases = {'sbi-cashback-sbi': 'SBI Cashback', 'hdfc-millennia-credit-card': 'HDFC Millennia', 'hdfc-tata-neu-infinity': 'Tata Neu Infinity', 'hdfc-tata-neu-plus': 'Tata Neu Plus', 'icici-amazon-pay-credit-card': 'Amazon Pay ICICI', 'axis-flipkart-axisbank-credit-card': 'Flipkart Axis'}
    name = aliases.get(card['id'], re.sub(r'\b(Credit Card|Bank Credit Card)\b', '', card['name']).strip())
    return name


def comparison_excerpt(left, right):
    """Use maintained issuer attributes, without inferring LTF from a zero fee alone."""
    facts = []
    for card in (left, right):
        fee = card.get('annualFeeAmount')
        fee_text = 'annual fee not verified' if fee is None else ('no annual fee' if fee == 0 else money(fee).removesuffix('.00') + ' + 18% GST annual fee')
        if fee == 0 and 'lifetime' in str(card.get('annualFee', '')).lower():
            fee_text += ' (lifetime-free offer; check eligibility)'
        facts.append(f"{short_name(card)}: {fee_text}")
    # Keep a real pair-specific benefit, rather than a common editorial template.
    detail = next((str(c.get('forexMarkup')) for c in (left, right) if c.get('forexMarkup')), '')
    if detail:
        source = next(c for c in (left, right) if c.get('forexMarkup'))
        facts.append(f"{short_name(source)} forex: {detail}")
    elif left.get('rewardLine'):
        facts.append(f"{short_name(left)} rewards: {left['rewardLine']}")
    return '. '.join(facts).rstrip('.') + '.'


def _trim_words(value, limit):
    text = re.sub(r'\s+', ' ', str(value or '')).strip()
    if len(text) <= limit:
        return text
    clipped = text[:limit].rsplit(' ', 1)[0] if ' ' in text[:limit] else text[:limit]
    return clipped.rstrip(' ,;:-+')


def top_verdict_summary(cardA, cardB, monthly=30000):
    """Build an honest above-the-fold summary: net rupee gap when modeled, fee gap otherwise."""
    shared = [key for key in CATEGORIES if rules_for(cardA).get(key) and rules_for(cardB).get(key)]
    a_name, b_name = short_name(cardA), short_name(cardB)
    if shared:
        cat = shared[0]
        res_a = estimate(cardA, monthly=monthly, category=cat, year='renewal')
        res_b = estimate(cardB, monthly=monthly, category=cat, year='renewal')
        if res_a['net'] is not None and res_b['net'] is not None:
            cat_label = 'online spend' if cat == 'online' else CATEGORIES[cat].lower()
            net_a = money(res_a['net']).removesuffix('.00')
            net_b = money(res_b['net']).removesuffix('.00')
            diff = round(res_a['net'] - res_b['net'], 2)
            if diff == 0:
                lead_html = f'At ₹{monthly:,}/month {escape(cat_label)}, <strong>{escape(a_name)} and {escape(b_name)} tie</strong> at {escape(net_a)}/year net after renewal fee and 18% GST.'
                meta_text = f'At ₹{monthly:,}/month {cat_label}, {a_name} and {b_name} tie at {net_a}/yr after fees & 18% GST. Compare caps, exclusions & sources.'
            else:
                winner, loser, w_net, l_net = (a_name, b_name, net_a, net_b) if diff > 0 else (b_name, a_name, net_b, net_a)
                gap = money(abs(diff)).removesuffix('.00')
                lead_html = f'At ₹{monthly:,}/month {escape(cat_label)}, <strong>{escape(winner)} comes out {escape(gap)}/year ahead</strong> of {escape(loser)} ({escape(w_net)} vs {escape(l_net)} net after renewal fee &amp; 18% GST).'
                meta_text = f'At ₹{monthly:,}/month {cat_label}, {winner} leads {loser} by {gap}/yr after fees & 18% GST ({w_net} vs {l_net}). Compare caps & exclusions.'
            note_html = '<span class="comparison-tldr-note">Modeled renewal-year estimate on eligible spend only; merchant exclusions and caps apply.</span>'
            return {
                'html': f'<p class="comparison-tldr" role="note">{lead_html}{note_html}</p>',
                'meta': meta_text if len(meta_text) <= 160 else None,
            }
    fee_a, fee_b = cardA.get('annualFeeAmount'), cardB.get('annualFeeAmount')
    if fee_a is not None and fee_b is not None:
        gst_a = money(Decimal(str(fee_a)) * Decimal('1.18')).removesuffix('.00')
        gst_b = money(Decimal(str(fee_b)) * Decimal('1.18')).removesuffix('.00')
        if fee_a == fee_b:
            fee_txt = f'Both list <strong>{escape(gst_a)}/year</strong> incl. 18% GST before waivers'
        else:
            higher, lower = (a_name, b_name) if fee_a > fee_b else (b_name, a_name)
            gap = money(abs(Decimal(str(fee_a)) - Decimal(str(fee_b))) * Decimal('1.18')).removesuffix('.00')
            fee_txt = f'<strong>{escape(higher)} costs {escape(gap)}/year more</strong> than {escape(lower)} incl. 18% GST ({escape(gst_a)} vs {escape(gst_b)} before waivers)'
        return {
            'html': (
                f'<p class="comparison-tldr" role="note">Annual fee snapshot: {fee_txt}.'
                '<span class="comparison-tldr-note">Rewards use different point or mile currencies, so compare redemption fit and waiver spend below.</span></p>'
            ),
            'meta': None,
        }
    return {'html': '', 'meta': None}


def generateComparisonSeoMeta(cardA, cardB, customOverride=None, origin='https://findmybest.cards'):
    priority = next((p for p in TOP_COMPARISONS if {p['cardA'], p['cardB']} == {cardA['id'], cardB['id']}), {})
    custom = {**priority, **(customOverride or {})}
    a, b = short_name(cardA), short_name(cardB)
    slug = custom.get('slug', f'{cardA["id"]}-vs-{cardB["id"]}')
    suffix = "Fees, waiver rules and rewards"
    title = custom.get('title') or f'{a} vs {b}: {suffix}'
    if not custom.get('title') and len(title) > 60:
        shorter = f'{a} vs {b}: Fees & Rewards'
        if len(shorter) <= 60:
            title = shorter
        else:
            title = f'{a} vs {b}'
            if len(title) > 60:
                a_t = _trim_words(a, 27)
                b_t = _trim_words(b, 27)
                title = f'{a_t} vs {b_t}'
                if len(title) > 60:
                    title = f'{_trim_words(a, 25)} vs {_trim_words(b, 25)}'
    elif len(title) > 60:
        # Maintained custom titles can age past the snippet budget too. Keep the
        # matchup and intent while dropping its redundant fee formula.
        title = f'{a} vs {b}: fees & rewards'
        if len(title) > 60:
            title = f'{a} vs {b}'
    tldr = top_verdict_summary(cardA, cardB)
    desc = tldr['meta'] or f'Compare {a} and {b}: joining and renewal fees, rewards, waiver spend and exclusions with issuer sources.'
    if len(desc) > 160:
        desc = f'Compare {a} and {b}: fees, rewards, waiver spend and exclusions.'
    if len(desc) > 160:
        desc = f'Compare {a} vs {b}: fees, rewards and exclusions.'
    if len(desc) > 160:
        desc = f'Compare {_trim_words(a, 46)} vs {_trim_words(b, 46)}: fees, rewards and exclusions.'
    return {'title': title, 'metaDescription': desc, 'h1': custom.get('h1', f'{a} vs {b}: fees, rewards and conditions'), 'canonicalUrl': f'{origin.rstrip("/")}/compare/{slug}/', 'slug': slug}


def valid_comparison_route(route_slug, card_a_id, card_b_id, cards_by_id):
    """Return whether a generated route is a safe path for two known, distinct cards."""
    if not isinstance(route_slug, str) or not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', route_slug, re.IGNORECASE):
        return False
    if route_slug.count('-vs-') != 1:
        return False
    if not isinstance(card_a_id, str) or not isinstance(card_b_id, str) or card_a_id == card_b_id:
        return False
    return card_a_id in cards_by_id and card_b_id in cards_by_id


def estimate(card, monthly=20000, category='online', year='renewal'):
    rule = rules_for(card).get(category)
    threshold = waiver(card)
    fee = card.get('joiningFeeAmount') if year == 'first' else card.get('annualFeeAmount')
    # A renewal waiver cannot be applied to a first-year joining fee.
    waived = year == 'renewal' and threshold is not None and monthly * 12 >= threshold
    charged = None if fee is None else Decimal(str(0 if waived else fee)) * Decimal('1.18')
    gross = None
    if rule:
        rate, cap, *period = rule
        months = period[0] if period else 1
        gross = Decimal(str(monthly)) * months * Decimal(str(rate))
        if cap is not None: gross = min(gross, Decimal(str(cap)))
        gross *= Decimal(12) / months
    return {'gross': float(gross) if gross is not None else None, 'fee': float(charged) if charged is not None else None, 'net': float(gross - charged) if gross is not None and charged is not None else None, 'waived': waived}


def go_link(card, pair, placement, origin):
    return f'{origin}/go/{card["id"]}/?{urlencode({"subid": placement, "pair": pair})}'


def cta(card, pair, placement, origin, label=None):
    from restricted_access import restricted_access
    access = restricted_access(card)
    if access and access["accessType"] == "invite-only":
        return f'<a class="cta cta--secondary" href="{origin}/cards/{quote(card["id"])}/">How invitations work</a>'
    if not card.get('active', True) or not card.get('applicationsOpen', True):
        return '<p>Applications are not confirmed open for this card. Check the issuer.</p>'
    return f'<a class="cta" href="{escape(go_link(card,pair,placement,origin), quote=True)}" rel="sponsored nofollow noopener" target="_blank">{escape(label or "Apply for " + short_name(card))} →</a>'


def artwork(card):
    if not card.get('imageUrl'): return '<p class="muted">Official artwork unavailable</p>'
    return f'<img class="product-image" src="{escape(card["imageUrl"],quote=True)}" alt="{escape(card["name"],quote=True)} card" width="240" height="180" decoding="async">'


def evidence(card):
    return ' '.join(str(v) for v in [card.get('rewardLine',''), *(card.get('highlights') or []), *(card.get('exclusions') or []), *(card.get('loungeBenefits') or []), card.get('forexMarkup',''), card.get('termsNote','')])


UNVERIFIED_SENTINEL = 'Not verified in the maintained record. Check the linked issuer terms.'


def known_text(card, terms, fallback=UNVERIFIED_SENTINEL):
    lines = [card.get('rewardLine',''), *(card.get('highlights') or []), *(card.get('exclusions') or []), *(card.get('loungeBenefits') or []), card.get('forexMarkup','')]
    found = list(dict.fromkeys(line.strip() for line in lines if line and str(line).strip() and any(re.search(r'\b' + re.escape(t), line.lower()) for t in terms)))
    if terms == ['utilit','telecom'] or terms in (['insurance'], ['fuel','rent'], ['gold purchases','jewellery','jewelry'], ['education','school']):
        exclusions = [line for line in found if re.search(r'no cashback|exclud|no reward|do not earn', line, re.I)]
        if exclusions:
            return max(exclusions, key=lambda line: (len(set(re.findall(r'[a-z]+', line.lower()))), len(line)))
    # Drop shorter lines already contained verbatim inside a longer matched line.
    deduped = [line for i, line in enumerate(found) if not any(i != j and line.casefold() in other.casefold() and (len(other) > len(line) or j < i) for j, other in enumerate(found))]
    return ' '.join(deduped) or fallback


def pdf_links(card):
    links = [("Issuer card terms document" if '.pdf' in url.lower() else "Official card page", url)
             for url in card.get('sourceUrls', []) if not url.lower().split('?')[0].endswith('.json')]
    issuer_mitc = MITC.get(card['issuer'], {})
    if issuer_mitc.get('url'):
        source_label = "Issuer MITC (fees and general conditions)" if '.pdf' in issuer_mitc['url'].lower() else "Issuer MITC and terms index"
        links.append((source_label, issuer_mitc['url']))
    links.extend(MODEL_SOURCES.get(card['id'], []))
    issuer_update = ISSUER_RULE_UPDATES.get(card['issuer'])
    if issuer_update:
        links.append(issuer_update['source'])
    deduplicated = []
    seen = set()
    for label, url in links:
        if url not in seen:
            deduplicated.append((label, url))
            seen.add(url)
    if not deduplicated:
        return 'Direct issuer source not verified.'
    return ' '.join(f'<a href="{escape(url, quote=True)}" rel="noopener" target="_blank">{escape(label)}</a>' for label, url in deduplicated)


def fee_comparison(left, right):
    """Show known membership costs when reward currencies cannot be compared."""
    rows = []
    for label, field in (("Joining fee", "joiningFeeAmount"), ("Renewal before waivers", "annualFeeAmount")):
        amounts = [card.get(field) for card in (left, right)]
        costs = [money(cost * 1.18) if cost is not None else "Check issuer terms" for cost in amounts]
        if None in amounts:
            difference = "Fee unavailable"
        elif amounts[0] == amounts[1]:
            difference = "Same listed cost"
        else:
            lower = left if amounts[0] < amounts[1] else right
            difference = f'{short_name(lower)} costs {money(abs(amounts[0] - amounts[1]) * 1.18)} less'
        rows.append(f'<tr><th scope="row">{label}</th><td>{costs[0]}</td><td>{costs[1]}</td><td>{escape(difference)}</td></tr>')
    details = []
    for card in (left, right):
        threshold = waiver(card)
        if threshold:
            terms = f'{money(threshold)} of eligible spending a year averages {money(threshold / 12)} a month. Check the qualifying transactions before counting the waiver.'
        else:
            terms = fee_copy(card)
        details.append(f'<li><strong>{escape(short_name(card))}</strong> · {escape(terms)}<br>{escape(card.get("rewardLine") or "")}</li>')
    return f'''<section id="spending" class="comparison-block"><h2>How much more would you pay?</h2>
<div class="table-scroll"><table><caption>Full membership costs including 18% GST when charged</caption>
<thead><tr><th scope="col">Cost</th><th scope="col">{escape(short_name(left))}</th><th scope="col">{escape(short_name(right))}</th><th scope="col">Difference</th></tr></thead>
<tbody>{"".join(rows)}</tbody></table></div>
<h3>Renewal terms and rewards</h3><ul>{"".join(details)}</ul>
<p>Compare the fee difference with the extra benefits you would use. The two reward programmes lack a verified cash value for the same purchase, so this table compares fees only.</p></section>'''


def spending_comparison(left, right, pair, origin):
    # Static profile verdicts use maintained model inputs only. Unknown categories
    # remain explicitly unranked; lounge visits are never assigned a cash value.
    shared_categories = [key for key in CATEGORIES
                         if rules_for(left).get(key) and rules_for(right).get(key)]
    if not shared_categories:
        return fee_comparison(left, right)
    quick_rows = []
    for profile, monthly, category in (
        ('Low spend', 10000, shared_categories[0]),
        ('Mid spend', 30000, shared_categories[0]),
        ('High spend', 75000, shared_categories[0]),
    ):
        a, b = estimate(left, monthly=monthly, category=category), estimate(right, monthly=monthly, category=category)
        if a['net'] is not None and b['net'] is not None:
            if round(a['net'], 2) == round(b['net'], 2):
                quick = 'Tie in this modelled scenario'
            else:
                quick = short_name(left) if a['net'] > b['net'] else short_name(right)
            detail = (f'At ₹{monthly:,}/month in {CATEGORIES.get(category, category)}, estimated net annual value '
                      f'is {money(a["net"])} for {short_name(left)} and {money(b["net"])} for {short_name(right)}, '
                      'after renewal fee and GST, applying only maintained reward rules and caps.')
        else:
            quick = 'No verified rupee winner'
            detail = 'At least one fee or reward input is unknown, so this profile is not ranked.'
        quick_rows.append(f'<tr><th scope="row">{profile}</th><td>{escape(quick)}</td><td>{escape(detail)}</td></tr>')

    lounge_tags = [bool(set(c.get('bestFor') or []).intersection({'travel', 'lounge', 'forex'})) for c in (left, right)]
    if lounge_tags[0] != lounge_tags[1]:
        travel_fit = short_name(left if lounge_tags[0] else right) + ' is more travel-oriented in the recorded card profile; confirm visit caps and any spend threshold.'
    else:
        travel_fit = 'No sole lounge/travel winner is established from category tags alone. Compare the sourced lounge visit limits and qualifying-spend rules below; lounge visits are not assigned a rupee value.'
    quick_rows.append(f'<tr><th scope="row">Lounge / travel</th><td>{escape("Conditional travel fit")}</td><td>{escape(travel_fit)}</td></tr>')
    quick_table = f'''<section class="comparison-block" aria-labelledby="quick-winner-title"><h2 id="quick-winner-title">Quick winner verdict by spend profile</h2>
<p>Static results are scenario-specific. A named winner appears only when both cards have maintained, comparable reward inputs; an unranked row means the available record does not support a fair cash comparison.</p>
<div class="table-scroll" role="region" aria-label="Quick winner verdict by spend profile" tabindex="0"><table><caption>Illustrative renewal-year comparison after annual fee and GST</caption><thead><tr><th scope="col">Spend profile</th><th scope="col">Quick verdict</th><th scope="col">Why / scenario limits</th></tr></thead><tbody>{''.join(quick_rows)}</tbody></table></div></section>'''

    fee_rows = []
    for card in (left, right):
        fee_amount = card.get('annualFeeAmount')
        fee_gst = money(fee_amount * 1.18) if fee_amount is not None else 'not verified'
        threshold_value = waiver(card)
        threshold_text = money(threshold_value) + ' eligible annual spend' if threshold_value is not None else 'not verified / not applicable'
        sample = estimate(card, monthly=20000, category=shared_categories[0])
        net_value = money(sample['net']) if sample['net'] is not None else 'not estimated from maintained inputs'
        assumption = ASSUMPTIONS.get(card['id'], 'Reward rate, cap or redemption value needs issuer-specific inputs; no cash estimate is invented.')
        fee_rows.append(f'<tr><th scope="row">{escape(short_name(card))}</th><td>{escape(fee_gst)}</td><td>{escape(threshold_text)}</td><td>{escape(net_value)}</td><td>{escape(assumption)}</td></tr>')
    break_even = f'''<section class="comparison-block" aria-labelledby="break-even-title"><h2 id="break-even-title">Break-even and fee-waiver math</h2>
<p>Annual fee totals include 18% GST. The {escape(CATEGORIES[shared_categories[0]])} illustration uses ₹20,000 monthly spend and renewal-year waiver rules; it is shown only when the record supports a cash-equivalent calculation. Reward-eligible and waiver-eligible transactions may differ.</p>
<div class="table-scroll" role="region" aria-label="Comparison fee and net value math" tabindex="0"><table><caption>Annual fee hurdle and modelled net value</caption><thead><tr><th scope="col">Card</th><th scope="col">Annual fee + GST</th><th scope="col">Renewal waiver threshold</th><th scope="col">Net at ₹20,000/month</th><th scope="col">Model basis</th></tr></thead><tbody>{''.join(fee_rows)}</tbody></table></div>
<p>Where a cash value is not modelled, calculate your own redemption value from the issuer programme. Do not treat points or miles as rupees at face value.</p></section>'''

    models=[]; outputs=''
    from restricted_access import restricted_access
    for c in (left,right):
        access = restricted_access(c)
        invite_only = bool(access and access["accessType"] == "invite-only")
        apply_open = bool(c.get('active', True) and c.get('applicationsOpen', True)) and not invite_only
        profile={'id':c['id'],'name':short_name(c),'rules':rules_for(c),'annualFee':c.get('annualFeeAmount'),'joiningFee':c.get('joiningFeeAmount'),'waiver':waiver(c),'apply':go_link(c,pair,'calculator_winner_cta',origin) if apply_open else None,'cardUrl':f'{origin}/cards/{quote(c["id"])}/','inviteOnly':invite_only};models.append(profile)
        result=estimate(c, category=shared_categories[0])
        assumption = ASSUMPTIONS.get(c['id'], 'Reward rates, caps or redemption value are not sufficiently structured for an exact rupee estimate. This is not a zero-reward claim.')
        if c['id'] in RULES and not rules_for(c): assumption = 'This card record changed after the calculator model was reviewed. Rewards are not estimated until its inputs are reviewed again.'
        values=lambda k: money(result[k]) if result[k] is not None else 'Not estimated'
        outputs+=f'<article class="card" data-result="{escape(c["id"])}"><h3>{escape(short_name(c))}</h3><dl><dt>Estimated annual rewards (₹ equivalent)</dt><dd data-value="gross">{values("gross")}</dd><dt data-fee-label>Effective cost after spend waiver (including 18% GST)</dt><dd data-value="fee">{values("fee")}</dd><dt>Net annual value</dt><dd data-value="net">{values("net")}</dd></dl><p>{escape(assumption)}</p></article>'
    payload=json.dumps(models,ensure_ascii=False).replace('<','\\u003c')
    calculator=f'''<section id="spending" class="comparison-block" data-comparison-calculator><h2>See what you could keep after fees</h2><p><strong>Start with your usual monthly spend.</strong> Compare eligible rewards after fees and 18% GST before you apply.</p>
<p>Illustration: equal eligible spending in each of 12 months / statement cycles, no refunds and no prior cap usage. Different merchant baskets may apply to each card; read both assumptions. Rewards are cash-equivalent estimates, not profit or guaranteed savings.</p>
<label for="monthly-spend">Monthly spending: <output id="spend-output">₹20,000</output></label><input id="monthly-spend" type="range" min="10000" max="100000" step="1000" value="20000">
<label for="spend-category">Eligible purchase scenario</label><select id="spend-category">{''.join(f'<option value="{key}">{label}</option>' for key,label in CATEGORIES.items() if key in shared_categories)}</select>
<label for="fee-year">Membership year</label><select id="fee-year"><option value="renewal">Renewal year (eligible spend may waive fee)</option><option value="first">First year (joining fee; renewal waiver not applied)</option></select>
<div class="grid">{outputs}</div><div id="calculator-winner" aria-live="polite">Compare the assumptions before choosing; unknown economics are not ranked.</div>
<p>Excludes borrowing interest, redemption charges, extra transaction fees, vouchers, welcome gifts, lounge valuations, FX conversion and paid plans. Selecting Travel / Forex does not assume every travel booking is an overseas transaction. Waiver-eligible spend can differ from reward-eligible spend: this simplified scenario assumes all entered spend counts toward the displayed renewal threshold. Confirm the issuer's exact threshold boundary.</p><noscript><p>The ₹20,000/month example above is available without JavaScript. Enable JavaScript only to change the scenario.</p></noscript><script type="application/json" id="comparison-models">{payload}</script></section>'''
    return quick_table + break_even + calculator


def render_comparison_page(left, right, meta, cards, custom=None, extra='', decision_extra=''):
    custom = custom or {}; pair = meta['slug']; origin = meta['canonicalUrl'].split('/compare/')[0]
    note = explicit_fee_tax(custom.get('note', 'Compare fees, caps and exclusions against your actual eligible spending. A higher headline rate is not a universal winner.'))
    verdicts = custom.get('verdicts')
    if not verdicts:
        verdicts = []
        for c in (left, right):
            fee_line = fee_copy(c)
            bullets = [
                (c.get('editorial') or {}).get('idealFor', ['Your spending matches its documented eligible categories.'])[0],
                f'Its fee offer fits your budget: {fee_line}.',
            ]
            if 'waiv' not in fee_line.lower():
                waiver_amount = waiver(c)
                bullets.append(
                    f'Renewal waiver: {money(waiver_amount).removesuffix(".00")} eligible annual spend.'
                    if waiver_amount is not None else 'Renewal waiver: not verified; do not assume a waiver.'
                )
            verdicts.append(bullets)
    boxes = ''
    for index, card in enumerate((left,right)):
        facts = ''.join(f'<li>{escape(explicit_fee_tax(line))}</li>' for line in verdicts[index])
        boxes += f'<article class="card">{artwork(card)}<h3>Pick {escape(short_name(card))} if:</h3><ul>{facts}</ul><h4>FindMyBest.cards view</h4><p>{escape(explicit_fee_tax((card.get("editorial") or {}).get("summary",card.get("rewardLine",""))))}</p>{cta(card,pair,"verdict_box_card_a" if index==0 else "verdict_box_card_b",origin)}</article>'
    mitc_dates = ', '.join(f'{escape(short_name(c))}: {time_tag(MITC.get(c["issuer"], {}).get("linkCheckedOn")) if MITC.get(c["issuer"], {}).get("linkCheckedOn") else "retrieval not confirmed"}' for c in (left,right))
    dates = ', '.join(f'{escape(short_name(c))}: {time_tag(c.get("verifiedOn")) if c.get("verifiedOn") else "not verified"}' for c in (left,right))
    threshold = next((waiver(c) for c in (left, right) if waiver(c)), None)
    reward_text = ' '.join(str(c.get('rewardLine', '')) for c in (left, right)).lower()
    lead = ('Want cashback you can use without decoding points?' if 'cashback' in reward_text else 'Will these benefits earn back the fee you pay?')
    if threshold and not 'cashback' in reward_text:
        lead = f'Can your usual spending reach the {money(threshold).removesuffix(".00")} annual fee-waiver threshold?'
    verdict_note_html = f'<p>{escape(note)}</p>' if note.strip() != meta['metaDescription'].strip() else ''
    verdict = f'<section id="verdict" class="comparison-block"><h2>10-second FindMyBest.cards verdict</h2><p class="muted">Key decision</p><h3>{escape(lead)}</h3>{verdict_note_html}<div class="grid">{boxes}</div><p class="muted">No sponsored ranking · Issuer record checked: {dates} · MITC link checked: {mitc_dates}. Link checks confirm document availability, not a full clause re-audit.</p></section>'

    spending = spending_comparison(left, right, pair, origin)

    related = [row for row in TOP_COMPARISONS
               if row.get('slug') != pair and ({row.get('cardA'), row.get('cardB')} & {left['id'], right['id']})]
    related_links = ''.join(f'<li><a href="{origin}/compare/{escape(row["slug"])}/">Compare {escape(short_name(next(c for c in cards if c["id"] == row["cardA"]))) if any(c["id"] == row["cardA"] for c in cards) else escape(row["cardA"])} and {escape(short_name(next(c for c in cards if c["id"] == row["cardB"]))) if any(c["id"] == row["cardB"] for c in cards) else escape(row["cardB"])}</a></li>' for row in related[:3])
    if not related_links:
        related_links = f'<li><a href="{origin}/compare/">Browse all maintained Indian credit card comparisons</a></li>'
    research_links = f'''<section class="comparison-block" aria-labelledby="related-research-title"><h2 id="related-research-title">Related comparisons and card research</h2>
<ul><li><a href="{origin}/cards/{escape(left['id'])}/">Read the {escape(short_name(left))} card review and issuer conditions</a></li>
<li><a href="{origin}/cards/{escape(right['id'])}/">Read the {escape(short_name(right))} card review and issuer conditions</a></li>{related_links}</ul>
<p><a href="{origin}/calculator/?card={quote(left['id'])}">Estimate {escape(short_name(left))} annual value</a> · <a href="{origin}/calculator/?card={quote(right['id'])}">Estimate {escape(short_name(right))} annual value</a> · <a href="{origin}/reward-calculator/">Compare points and transfer values</a></p></section>'''
    rows=[('Joining fee + GST',lambda c:f'{fee_copy(c, "joiningFee")} · {money(c["joiningFeeAmount"]*1.18) + " including 18% GST" if c.get("joiningFeeAmount") is not None else "amount not verified"}'),('Renewal fee + GST',lambda c:f'{fee_copy(c)} · {money(c["annualFeeAmount"]*1.18) + " including 18% GST before waiver" if c.get("annualFeeAmount") is not None else "amount not verified"}'),('Annual spend for renewal waiver',lambda c:money(waiver(c)) if waiver(c) is not None else 'Not verified / not applicable; see fee wording.'),('Base and accelerated rewards; caps',lambda c:known_text(c,['cashback','reward','point','cap'])),('Domestic/international lounges and spend conditions',lambda c:known_text(c,['lounge'])),('Forex markup (+ applicable GST)',lambda c:known_text(c,['forex','foreign-currency'])),('Issuer-wide fee notices',lambda c:ISSUER_RULE_UPDATES.get(c['issuer'], {}).get('text', 'No issuer-wide update recorded in this comparison.')),('Annual interest rate',lambda c:c.get('interestDisplay') or ('45% on overdue revolving credit under the linked ICICI MITC; confirm personal terms.' if c['id']=='icici-amazon-pay-credit-card' else 'Not verified; consult the linked issuer MITC and your personal offer.'))]
    for label,terms in [('UPI Scan & Pay',['upi','rupay']),('Utility bills & telecom',['utilit','telecom']),('Insurance premiums',['insurance']),('Government / NPS / tax payments',['government','nps','tax payments']),('Fuel & rent',['fuel','rent']),('Gold / jewellery',['gold purchases','jewellery','jewelry']),('School / education',['education','school'])]:
        rows.append((label,lambda c,terms=terms,label=label:
                     (CATEGORY_NOTES.get(c['id'], {}).get(label) if decision_extra else None) or known_text(c,terms)))
    table_rows = []
    unverified_rows = []
    seen_long = {left['id']: {}, right['id']: {}}
    for label, getter in rows:
        vals = [str(getter(c)).strip() for c in (left, right)]
        if vals[0] == UNVERIFIED_SENTINEL and vals[1] == UNVERIFIED_SENTINEL:
            unverified_rows.append(label)
            continue
        rendered = []
        for c, val in zip((left, right), vals):
            if val != UNVERIFIED_SENTINEL and len(val) > 70:
                prior = seen_long[c['id']].get(val.casefold())
                if prior:
                    val = f'Same restriction as “{prior}” above.'
                else:
                    seen_long[c['id']][val.casefold()] = label
            rendered.append('<td>' + escape(val) + '</td>')
        table_rows.append('<tr><th scope="row">' + escape(label) + '</th>' + ''.join(rendered) + '</tr>')
    table = ''.join(table_rows) + '<tr><th scope="row">Official issuer sources and benefit terms</th>' + ''.join('<td>' + pdf_links(c) + '</td>' for c in (left, right)) + '</tr>'
    unverified_note = (f'<p class="muted"><strong>Not verified for either card</strong> (check the linked issuer terms): {escape(", ".join(unverified_rows))}.</p>' if unverified_rows else '')
    faq_items=[(f'Which is better in 2026: {short_name(left)} or {short_name(right)}?',note),(f'What is the annual fee and waiver spend for {short_name(left)} vs {short_name(right)}?',' '.join(f'{short_name(c)}: {fee_copy(c)}; renewal threshold {money(waiver(c)) if waiver(c) is not None else "not verified / not applicable"}.' for c in (left,right))),(f'Does {short_name(left)} or {short_name(right)} require minimum spend for airport lounge access?',' '.join(f'{short_name(c)}: {known_text(c,["lounge"])}' for c in (left,right))),(f'Which card gives higher cashback on UPI, utilities, and online shopping?','The answer depends on eligible merchants, payment app, caps and reward redemption. Use a modelled scenario only where both cards have verified inputs. Unknown categories are not treated as zero rewards.')]
    faqs=''.join(f'<details><summary>{escape(q)}</summary><p>{escape(a)}</p></details>' for q,a in faq_items)
    exclusions=f'<section id="terms" class="comparison-block"><h2>Hidden exclusions, MITC and devaluation</h2><p>Not verified means unknown, not eligible or excluded. The sourced wording below distinguishes reward exclusions from waiver and lounge rules.</p><div class="table-scroll" role="region" aria-label="Card fees and exclusions" tabindex="0"><table><caption>Fees, reward restrictions and access rules</caption><thead><tr><th scope="col">Condition</th><th scope="col">{escape(left["name"])}</th><th scope="col">{escape(right["name"])}</th></tr></thead><tbody>{table}</tbody></table></div>{unverified_note}{extra}<h2>Frequently asked questions</h2>{faqs}<p class="muted">Last issuer-record check: {dates}. APR varies by customer profile; pay the full statement balance to avoid interest. <a href="{origin}/methodology/">Research and comparison methodology</a>.</p></section>'
    both_premium = all((c.get('annualFeeAmount') or 0) >= 5000 for c in (left, right))
    if both_premium:
        fallback = ''
    else:
        alternatives=[c for c in cards if c['id'] in ['idfc-wow','au-ixigo-au-credit-card'] and c['id'] not in {left['id'],right['id']}]
        if len(alternatives)<2:
            alternatives += [c for c in cards if c['id'] in ['icici-amazon-pay-credit-card', 'csb-jupiter-edge-rupay'] and c['id'] not in {left['id'],right['id']} and c not in alternatives]
        alt_cards = []
        for c in alternatives[:2]:
            fd_note = known_text(c, ["fixed deposit", "fd-backed", "secured"], "")
            fd_html = f'<p>{escape(fd_note)}</p>' if fd_note else ''
            alt_cards.append(f'<article class="card">{artwork(c)}<h3>{escape(c["name"])}</h3><p>{escape(fee_copy(c))}</p><p>{escape(c.get("eligibilityNote") or c.get("availabilityNote") or "Subject to issuer approval.")}</p>{fd_html}{cta(c,pair,"fallback_footer_ltf",origin)}</article>')
        fallback=f'<section id="alternatives" class="comparison-block"><h2>Application unsuccessful? Explore FD-backed and no-annual-fee alternatives</h2><p>Compare the deposit commitment, fees and eligibility. These are not guaranteed offers; KYC, income and issuer conditions still apply.</p><div class="grid">{"".join(alt_cards)}</div></section>'
    sticky=f'<div class="comparison-sticky">{cta(left,pair,"sticky_mobile_bar",origin,short_name(left))}{cta(right,pair,"sticky_mobile_bar",origin,short_name(right))}</div>'
    tldr = top_verdict_summary(left, right)
    meta_lead_html = '' if (tldr['meta'] and meta['metaDescription'] == tldr['meta']) else f'<p>{escape(meta["metaDescription"])}</p>'
    body=f'<nav aria-label="Breadcrumb"><a href="{origin}/">Home</a> / <a href="{origin}/compare/">Compare cards</a></nav><h1>{escape(meta["h1"])}</h1>{tldr["html"]}<nav class="page-jumps" aria-label="In this comparison"><a href="#verdict">Verdict</a><a href="#spending">Costs &amp; spending</a><a href="#terms">Exclusions</a><a href="#related-research-title">Related cards</a></nav>{meta_lead_html}'+verdict+decision_extra+spending+exclusions+fallback+research_links+sticky
    graph=[{'@type':'Organization','@id':origin+'/#organization','name':'FindMyBest.cards','url':origin+'/','logo':{'@type':'ImageObject','url':origin+'/apple-touch-icon.png','width':180,'height':180},'email':'hi@findmybest.cards','sameAs':['https://x.com/findMyBestCards'],'contactPoint':{'@type':'ContactPoint','contactType':'editorial feedback','email':'hi@findmybest.cards'}},{'@type':'WebSite','@id':origin+'/#website','name':'FindMyBest.cards','alternateName':['FindMyBest','findmybest.cards'],'url':origin+'/'},{'@type':'WebPage','@id':meta['canonicalUrl'],'url':meta['canonicalUrl'],'name':meta['title'],'description':meta['metaDescription'],'isPartOf':{'@id':origin+'/#website'}},{'@type':'BreadcrumbList','itemListElement':[{'@type':'ListItem','position':i,'name':name,'item':url} for i,(name,url) in enumerate([('Home',origin+'/'),('Compare Cards',origin+'/compare/'),(short_name(left)+' vs '+short_name(right),meta['canonicalUrl'])],1)]},{'@type':'ItemList','itemListElement':[{'@type':'ListItem','position':i,'name':c['name'],'url':f'{origin}/cards/{c["id"]}/'} for i,c in enumerate((left,right),1)]}]
    for c in (left,right):
        node={'@type':'FinancialProduct','@id':f'{origin}/cards/{c["id"]}/#product','name':c['name'],'brand':{'@type':'Organization','name':c['issuer']},'feesAndCommissionsSpecification':fee_copy(c),'url':f'{origin}/cards/{c["id"]}/'}
        apr = c.get('annualPercentageRate', 45 if c['id'] == 'icici-amazon-pay-credit-card' else None)
        if apr is not None:node['annualPercentageRate']=apr
        graph.append(node)
    return body,{'@context':'https://schema.org','@graph':graph}
