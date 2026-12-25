"""Issuer-sourced decision notes for the seven priority comparisons."""
from html import escape

REVIEWED = '2026-12-25'
REGALIA = 'https://www.hdfc.bank.in/content/dam/hdfcbankpws/in/en/personal-banking/discover-products/cards/credit-cards/regalia-gold-credit-card/pdfs/regalia-gold-travel-edge-tnc.pdf'
BOB = 'https://www.bobcard.co.in/credit-card-types/eterna'
YES = 'https://www.yesbank.in/content/published/api/v1.1/assets/CONT07A77C257C7A4BDD85DB97E51D2B5B8F/native/yesbank_key_fact_statement.pdf?channelToken=21f7ccfa2fc3401091938f541a6f8f2a&download=false'
YES_CHART = 'https://www.yesbank.in/content/published/api/v1.1/assets/CONT4EAD59EF49CE4B8EADB3234B1D9AF541/native/yesbank_credit_card_reserv_value_chart_nov23.pdf?channelToken=21f7ccfa2fc3401091938f541a6f8f2a&download=false'
CUB = 'https://www.sbicard.com/sbi-card-en/assets/docs/pdf/banking-ekit/banking-tnc-face/City%20Union%20Bank%20PRIME%20-%20T%26C%20Booklet.pdf'
KARNATAKA = 'https://www.sbicard.com/sbi-card-en/assets/docs/pdf/banking-tnc/karnataka-prime-tnc.pdf'
ELITE = 'https://www.sbicard.com/sbi-card-en/assets/docs/pdf/personal/credit-cards/lifestyle/sbi-card-elite/elite-terms-and-conditions-2016.pdf'
UCO = 'https://www.sbicard.com/sbi-card-en/assets/docs/pdf/banking-tnc/uco-elite-tnc.pdf'
TEJAS = 'https://www.au.bank.in/personal-banking/credit-cards/tejas-credit-card'
SUPERELITE = 'https://www.axis.bank.in/cards/credit-card/flipkart-axis-bank-super-elite-credit-card'
ATLAS = 'https://www.axis.bank.in/cards/credit-card/axis-bank-atlas-credit-card'
ATLAS_REWARDS = 'https://www.axis.bank.in/cards/credit-card/axis-bank-atlas-credit-card/rewards-benefits'
INFINIA = 'https://www.hdfc.bank.in/credit-cards/infinia-credit-card'
MAGNUS = 'https://www.axis.bank.in/cards/credit-card/axis-bank-magnus-credit-card'
MAGNUS_UPDATE = 'https://www.axis.bank.in/docs/default-source/default-document-library/terms-and-conditions-for-revision-of-magnus-credit-card.pdf'

# Each entry specifies the card order used in its example.
REVIEWS = {
    ('bobcard-bobcard-eterna', 'hdfc-regalia-gold-credit-card'): {
        'summary': 'Compare ETERNA’s dining and travel earn with Regalia Gold’s retail base earn and travel redemption options. The points have different redemption rules.',
        'left': 'Consider ETERNA if eligible dining and travel account for a large share of spending. BOBCARD lists accelerated points for these categories.',
        'right': 'Consider Regalia Gold if its travel benefits and redemption options fit your usage. Check the updated base rate and any separate SmartBuy conditions.',
        'example': 'On ₹10,000 of eligible dining, ETERNA’s published 15 points per ₹100 yields 1,500 points. At Regalia Gold’s base 5 per ₹200, the same spend yields 250 points if no accelerated offer applies.',
        'sources': [('BOBCARD ETERNA', BOB), ('HDFC Regalia Gold reward update', REGALIA)],
    },
    ('hdfc-regalia-gold-credit-card', 'yes-bank-yes-bank-reserv'): {
        'summary': 'Regalia Gold’s updated base earn and travel options differ from RESERV’s YES Rewardz shopping tiers. Compare the merchants and redemption paths you actually use.',
        'left': 'Consider Regalia Gold when its travel redemption options fit your plans. HDFC changed base earn to 5 points per ₹200 from 15 May 2026.',
        'right': 'Consider RESERV when eligible online or offline shopping fits the YES Rewardz programme. Check the current card terms and renewal-waiver conditions before relying on a promotion.',
        'example': 'For ₹10,000 in base-eligible retail spending, Regalia Gold’s published base rate gives 250 points. The YES value chart separates online and offline shopping and applies caps. Do not compare the point counts as rupee cashback.',
        'sources': [('HDFC Regalia Gold reward update', REGALIA), ('YES BANK key fact statement', YES), ('YES BANK RESERV illustrative value chart', YES_CHART)],
    },
    ('sbi-city-union-bank-sbi-card-prime', 'sbi-karnataka-bank-sbi-card-prime'): {
        'summary': 'The two SBI PRIME co-brands list the same base and dining, grocery, departmental-store and movie rates in their respective booklets. A higher headline earn is not established between them.',
        'left': 'Check City Union Bank’s card availability and the terms for your offered network. Its booklet lists 2 points per ₹100 base and 10 on the named accelerated categories.',
        'right': 'Check Karnataka Bank’s offer and network separately. Its booklet also lists 2 base and 10 accelerated points per ₹100 for the named categories.',
        'example': 'For ₹2,000 of eligible dining within the applicable cap, both booklets imply 200 points. Merchant classification matters. The utility standing-instruction benefit applies to qualifying older registrations, not new registrations on SBI platforms.',
        'sources': [('City Union Bank SBI PRIME booklet', CUB), ('Karnataka Bank SBI PRIME booklet', KARNATAKA)],
    },
    ('sbi-elite', 'sbi-uco-bank-sbi-card-elite'): {
        'summary': 'SBI ELITE and UCO Bank SBI ELITE have matching published base and dining, grocery and departmental-store rates. Check the exact offered variant and benefits before choosing.',
        'left': 'The SBI ELITE booklet lists 2 points per ₹100 base and 10 on eligible dining, groceries and departmental stores, subject to the monthly accelerated cap.',
        'right': 'The UCO ELITE booklet lists the same rates and a 10,000-point monthly accelerated cap. Check the UCO-specific offer and eligibility separately.',
        'example': 'At 10 points per ₹100, ₹2,000 of eligible dining earns 200 points on either card before caps. Once the accelerated cap is reached, the booklets specify the base rate on eligible spending.',
        'sources': [('SBI ELITE booklet', ELITE), ('UCO Bank SBI ELITE booklet', UCO)],
    },
    ('au-tejas-credit-card', 'axis-flipkart-axis-bank-super-elite-credit-card'): {
        'summary': 'AU Tejas uses AU Rewardz for accelerated portal purchases. Flipkart Axis SuperElite earns SuperCoins tied to Flipkart membership and transaction limits.',
        'left': 'Consider Tejas if you use AU Rewardz for eligible purchases. AU lists 5 points per ₹100 through the portal and 1 per ₹100 on other eligible spending.',
        'right': 'Consider SuperElite for eligible Flipkart purchases. Axis distinguishes Plus and non-Plus additional SuperCoins and caps them per transaction.',
        'example': 'On an eligible ₹1,000 AU Rewardz purchase, the portal rate gives 50 AU points. On a qualifying ₹1,000 Flipkart purchase, Axis lists 120 additional SuperCoins for Plus or 60 for non-Plus, plus base earn where eligible. These are different reward currencies.',
        'sources': [('AU Tejas product terms', TEJAS), ('Axis Flipkart SuperElite product terms', SUPERELITE)],
    },
    ('axis-axis-bank-atlas-credit-card', 'hdfc-regalia-gold-credit-card'): {
        'summary': 'ATLAS rewards specified travel bookings with EDGE Miles. Regalia Gold uses HDFC Reward Points and separate travel redemption rules. Compare eligibility before comparing point totals.',
        'left': 'Consider ATLAS for eligible direct airline, hotel or Travel EDGE bookings. Axis lists 5 EDGE Miles per ₹100 on those channels and 2 on other eligible spends.',
        'right': 'Consider Regalia Gold when its travel redemption and voucher benefits fit. HDFC’s updated base rate is 5 Reward Points per ₹200; accelerated offers have separate rules.',
        'example': 'For ₹10,000 on an eligible direct airline booking, ATLAS’s travel rate yields 500 EDGE Miles. At Regalia Gold’s base rate alone, the same amount yields 250 Reward Points. A separate HDFC accelerated offer could change that result.',
        'sources': [('Axis ATLAS product terms', ATLAS), ('Axis ATLAS rewards', ATLAS_REWARDS), ('HDFC Regalia Gold reward update', REGALIA)],
    },
    ('hdfc-infinia-credit-card', 'axis-axis-bank-magnus-credit-card'): {
        'summary': 'Infinia Metal and Magnus have different earning units and redemption options. Axis has announced changes to Magnus accelerated rewards from 1 January 2027.',
        'left': 'Consider Infinia Metal if its SmartBuy and redemption options fit your spending. HDFC lists 5 points per ₹150 of eligible retail spending and an annual-spend renewal waiver.',
        'right': 'Consider Magnus if its EDGE reward and transfer rules suit you. Axis lists 12 points per ₹200 at the base tier and different accelerated rules from January 2027.',
        'example': 'For ₹15,000 of base-eligible retail spending, Infinia’s 5 per ₹150 gives 500 points and Magnus’s 12 per ₹200 gives 900 points. This excludes accelerated offers and does not compare rupee redemption values.',
        'sources': [('HDFC Infinia Metal product terms', INFINIA), ('Axis Magnus product terms', MAGNUS), ('Axis Magnus changes from January 2027', MAGNUS_UPDATE)],
    },
}

def review_for(left, right):
    ids = {left['id'], right['id']}
    return next(((pair, review) for pair, review in REVIEWS.items() if set(pair) == ids), None)

def render_priority_comparison(left, right):
    result = review_for(left, right)
    if not result:
        return ''
    pair, review = result
    names = {card['id']: card['name'] for card in (left, right)}
    sources = ''.join(f'<li><a href="{escape(url, quote=True)}">{escape(label)}</a></li>' for label, url in review['sources'])
    return f'''<section class="comparison-block" aria-labelledby="priority-decision">
<h2 id="priority-decision">Which card fits your spending?</h2>
<p>{escape(review['summary'])}</p>
<h3>{escape(names[pair[0]])}</h3><p>{escape(review['left'])}</p>
<h3>{escape(names[pair[1]])}</h3><p>{escape(review['right'])}</p>
<h3>Worked example</h3><p>{escape(review['example'])}</p>
<p>Examples assume eligible transactions, unused caps and no refunds. Fees, taxes and redemption charges are excluded. Points and miles have different redemption rules.</p>
<h3>Issuer sources</h3><ul>{sources}</ul>
<p class="muted">Terms reviewed <time datetime="{REVIEWED}">{REVIEWED}</time>. Check the issuer’s current offer and terms before applying.</p>
</section>'''

# Only categories explicitly covered by the linked issuer documents are populated.
CATEGORY_NOTES = {
    'au-tejas-credit-card': {
        'Utility bills & telecom': 'AU excludes BBPS transactions from points. Other utility payment channels require verification.',
        'Government / NPS / tax payments': 'AU lists government transactions as ineligible for points. Other payment types require verification.',
        'Fuel & rent': 'AU excludes fuel and rent from points. A separate fuel surcharge waiver may apply.',
        'School / education': 'AU lists education transactions as ineligible for points.',
    },
    'yes-bank-yes-bank-reserv': {'Fuel & rent': 'YES BANK’s RESERV value chart excludes fuel from points. Rent eligibility requires verification.'},
    **{card: {'Fuel & rent': 'The SBI booklet excludes petrol-pump and service-station purchases from points. Rent eligibility requires verification.'}
       for card in ('sbi-city-union-bank-sbi-card-prime', 'sbi-karnataka-bank-sbi-card-prime', 'sbi-elite', 'sbi-uco-bank-sbi-card-elite')},
}
