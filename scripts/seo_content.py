"""Decision-focused content and crawlable research paths for public pages."""
from html import escape
from financial_copy import fee_copy
from urllib.parse import quote

CSS = '.card-facts{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:16px;margin:0}.card-facts dt{font-weight:700;color:#111318}.card-facts dd{margin:4px 0 0;color:#3c424d;overflow-wrap:anywhere}.product-image{display:block;width:240px;max-width:100%;height:180px;object-fit:contain;margin:16px auto}.research-links{display:flex;flex-wrap:wrap;gap:8px 20px}.table-scroll{overflow-x:auto}.table-scroll table{min-width:540px}table{border-collapse:collapse;width:100%}th,td{text-align:left;vertical-align:top;border-bottom:1px solid #dfe3eb;padding:12px 14px}'

TOPICS = {
    'cashback': ('best-cashback-credit-cards-india', 'Choosing a cashback card', [
        ('Where do you actually spend?', 'Separate purchases that qualify for accelerated cashback from excluded bills and other purchases. A headline rate is useful only for spending that earns it.'),
        ('Will you hit a cap?', 'Compare a normal month with a large-purchase month. Read whether the limit applies separately to online and offline purchases, to each merchant, or to the entire statement.'),
        ('How is the reward paid?', 'Check whether rewards become statement credit, partner balance or points. Do not treat a restricted redemption currency as cash in your bank account.')],
        'Hypothetical example: ₹10,000 of eligible monthly purchases at 2% produces ₹200 before caps. If the monthly cap were ₹150, the usable reward would be ₹150. These are illustrative inputs, not an offer from a listed card.'),
    'lifetime-free': ('best-lifetime-free-credit-cards-india', 'Checking a lifetime-free offer', [
        ('Is the waiver permanent?', 'Distinguish nil standard membership fees from a first-year promotion or a renewal fee waived after spending. Confirm the fee plan shown in your own application.'),
        ('Does the format change the fee?', 'Virtual, physical and companion versions can have different charges. Read both the joining and renewal fee fields instead of relying on a free label.'),
        ('Which other charges remain?', 'No membership fee does not describe every possible charge. Review the issuer schedule for borrowing, cash withdrawals, foreign-currency transactions and reward redemption.')],
        'Comparison exercise: write down the joining fee, renewal fee, any spend condition and the exact card variant for each option. If avoiding membership fees is your priority, remove conditional offers before comparing rewards.'),
    'travel': ('best-travel-credit-cards-india', 'Choosing rewards you can use on a trip', [
        ('Where can you redeem?', 'Compare airline-specific miles, hotel points and flexible travel rewards against routes and hotels you normally book. A larger points balance need not mean a cheaper trip.'),
        ('What does lounge access require?', 'Check the eligible programme, spending qualification, visit limits, guest rules and add-on terms. A membership and a complimentary visit are different benefits.'),
        ('What costs come with international use?', 'Read the issuer forex markup and the network conversion terms separately. Decide whether you can use the travel privileges often enough to justify the membership fee.')],
        'Comparison exercise: choose one trip you are likely to take. Check whether each reward currency can book it, what redemption restrictions apply and which benefits you would actually use. Exclude advertised perks you would not otherwise buy.'),
    'fuel': ('best-fuel-credit-cards-india', 'Comparing fuel rewards at your usual outlet', [
        ('Which petrol stations qualify?', 'Start with your normal fuel brand and payment method. Verify whether accelerated rewards apply to that outlet and how the issuer identifies eligible fuel transactions.'),
        ('Are rewards and surcharge relief separate?', 'Read the transaction-size limits and monthly ceilings for each benefit. A surcharge waiver is not the same thing as reward points credited on the purchase.'),
        ('Can you use the redemption?', 'Check point value and the eligible redemption channel before comparing headline reward percentages. Include the membership fee in your own annual calculation.')],
        'Comparison exercise: use a normal month’s fuel purchases, including the number and size of fills. Apply each eligible reward cap and surcharge-waiver limit separately, then compare the result after membership fees.'),
    'rupay-upi': ('best-rupay-upi-credit-cards-india', 'Checking a RuPay card for merchant UPI', [
        ('Is this exact card UPI-enabled?', 'Check the issuing bank, supported app and card variant. Do not infer that every network variant or every payment type has the same eligibility.'),
        ('Which purchases earn rewards?', 'Read the merchant-payment exclusions, minimum spends and reward caps for the UPI route. An online-card reward rate need not apply to scan-and-pay transactions.'),
        ('Is a paid plan part of the offer?', 'Separate the base card programme from optional app subscriptions, temporary merchant offers and paid reward tiers. Compare the costs of the version you would use.')],
        'Comparison exercise: list your regular merchant UPI payments, then remove any categories excluded by the card. Apply the base reward rules before considering an optional paid plan or a temporary offer.'),
    'beginner': ('best-first-credit-cards-india', 'Choosing a manageable first card', [
        ('Do you need a deposit-backed route?', 'Compare a secured card’s deposit commitment with its membership fees. Keep the deposit requirement separate from the fee: the money is security, not a reward.'),
        ('Are the rules understandable?', 'Choose a fee and reward structure you can track using normal purchases. Do not increase spending just to reach a fee waiver or welcome-benefit milestone.'),
        ('Can you confirm the access route?', 'Issuer approval remains separate from this shortlist. Check whether a product requires an existing account, an invitation, a partner app or a fixed deposit.')],
        'Comparison exercise: shortlist cards using spending you already expect, the amount you can set aside for a deposit if needed, and the membership fee you can justify. Leave out benefits whose conditions you do not expect to meet.'),
}


def shortlist_matches(card, category_id):
    """Use positive product attributes; a reward exclusion is not a benefit."""
    tags = set(card.get('bestFor') or [])
    if category_id == 'cashback':
        return 'cashback' in tags
    if category_id == 'fuel':
        return 'fuel' in tags
    if category_id == 'travel':
        return bool(tags & {'travel', 'flights'})
    if category_id == 'rupay-upi':
        return 'rupay' in card.get('network', '').lower() and 'upi' in tags
    if category_id == 'beginner':
        return card.get('secured') is True or card.get('creditReq') in {'new', 'fair'}
    if category_id == 'lifetime-free':
        fees = f'{card.get("annualFee", "")} {card.get("joiningFee", "")}'.lower()
        return (card.get('annualFeeAmount') == 0 and card.get('joiningFeeAmount') == 0
                and card.get('lifetimeFree') is not False
                and not any(word in fees for word in ('waiv', 'offer', 'first-year', 'first year', 'current', 'physical')))
    return True


def choosing_section(category_id):
    topic = TOPICS.get(category_id)
    if not topic:
        return ''
    _, title, questions, example = topic
    items = ''.join(f'<h3>{escape(q)}</h3><p>{escape(a)}</p>' for q, a in questions)
    return f'<section aria-label="Choosing criteria"><h2>{escape(title)}</h2>{items}<h3>A practical comparison</h3><p>{escape(example)}</p></section>'


# Only used in the cashback guide. The full catalogue retains each issuer's rate summary.
CASHBACK_CHECKS = {
    'sbi-cashback-sbi': 'Review online purchases outside partner lists first. Remove excluded bills and count the remaining purchases by statement cycle.',
    'hdfc-millennia-credit-card': 'Group eligible non-EMI orders by settlement month. Allow for the statement redemption fee before counting CashPoints as savings.',
    'axis-axis-bank-ace-credit-card': 'Check whether you use Google Pay on Android for bills. Deduct the cashback already earned on those bills from the shared limit for food and rides.',
    'axis-airtel-axis-bank-credit-card': 'Start with the cashback you earn on ordinary purchases. It determines how much you can earn on Airtel and utility bills.',
    'sbi-flipkart-sbi-card': 'Separate Myntra orders from Flipkart and Cleartrip bookings. Compare the cap on each group with your largest shopping month.',
    'axis-flipkart-axisbank-credit-card': 'Check which purchases qualify under each merchant limit. Compare the two Flipkart cards using the same order history and return dates.',
    'axis-google-pay-flex-axis-bank-credit-card': 'Compare the reward for your Google One membership status and normal spending level. Include any subscription cost you would take on just for the benefit.',
    'sbi-phonepe-sbi-card-purple': 'Separate in-app payments from other online orders. Multiply the points by the value of the redemption you would actually use.',
    'sbi-phonepe-sbi-card-select-black': 'Compare the extra points over Purple on the same PhonePe transactions. Their usable rupee value needs to cover any additional fee.',
    'axis-samsung-axis-bank-signature-credit-card': 'Check the exact device, seller and payment plan against the offer. Recalculate next year’s value without the one-off device purchase.',
    'au-altura-credit-card': 'Check how your usual grocery store is classified. Two shops selling the same products can have different merchant codes.',
    'au-altura-plus-credit-card': 'Separate in-store card payments from online orders. Apply the offline cashback cap before adding any value for other rewards.',
}


def cashback_spending_examples(origin):
    """Guide-specific decisions from published issuer terms, independent of the catalogue grid."""
    return f'''<section aria-labelledby="cashback-spending">
<p><time datetime="2026-12-22">Updated 22 December 2026</time> · Based on the linked SBI Card, HDFC Bank and Axis Bank terms.</p>
<nav class="page-jumps" aria-label="Cashback guide sections"><a href="#cashback-spending">Online shopping</a><a href="#bill-payments">Bills and recharges</a><a href="#cashback-card-example">Annual costs</a><a href="#card-list">Shortlist</a></nav>
<h2 id="cashback-spending">Where does your ₹10,000 go?</h2>
<p>If all ₹10,000 goes to eligible Millennia partners, both cards earn ₹500 in value before fees. Move half the orders to other eligible online stores and Millennia’s value falls to ₹300. CASHBACK SBI still earns ₹500.</p>
<div class="table-scroll"><table><caption>Same ₹10,000 budget, different merchants</caption>
<thead><tr><th scope="col">Orders in one period</th><th scope="col">CASHBACK SBI</th><th scope="col">HDFC Millennia</th></tr></thead><tbody>
<tr><th scope="row">All at Millennia partners</th><td>₹500</td><td>500 CashPoints</td></tr>
<tr><th scope="row">₹5,000 at partners and ₹5,000 elsewhere</th><td>₹500</td><td>250 + 50 = 300 CashPoints</td></tr>
<tr><th scope="row">All at other eligible online stores</th><td>₹500</td><td>100 CashPoints</td></tr>
</tbody></table></div>
<p>We applied SBI’s 5% online rate and Millennia’s 5% partner and 1% other-spend rates to eligible non-EMI purchases. The table excludes fees and refunds. They assume all orders settle in a single SBI statement cycle and one HDFC calendar month. A purchase late in the month may settle in the next one.</p>
<p><strong>What reaches your statement?</strong> HDFC values one CashPoint at ₹1 for statement credit, requires a balance of at least 500 CashPoints and lists a ₹50 redemption fee. Starting from zero, the mixed basket earns 300 points in one month. Two such months give you 600 points, worth ₹550 after one redemption fee, or ₹541 if 18% GST applies to that fee.</p>
<p>Check the <a href="https://www.sbicard.com/sbi-card-en/assets/docs/pdf/cashback-revised.pdf">SBI online and offline caps</a> and <a href="https://www.hdfc.bank.in/malayalam/content/dam/hdfcbankpws/in/en/personal-banking/discover-products/cards/credit-cards/millennia-credit-card/pdf/millennia-tnc-20th-jul26.pdf">HDFC’s merchant list and CashPoints terms (PDF)</a>. Then <a href="{origin}/compare/sbi-cashback-vs-hdfc-millennia/">compare SBI Cashback and Millennia side by side</a>.</p>
<h2 id="bill-payments">How to choose a card for bills and recharges</h2>
<h3>Google Pay bills on Android plus food delivery</h3>
<p>With Axis ACE, ₹8,000 of eligible Google Pay bills earns ₹400 at 5%. Another ₹4,000 on eligible Swiggy orders would earn ₹160 at 4%. The two rewards share a ₹500 statement cap, so only ₹100 of the order reward fits. That leaves <strong>₹500 on ₹12,000</strong> before card fees. The bill rate requires Google Pay on Android. See <a href="https://www.axis.bank.in/docs/default-source/default-document-library/axis-bank-ace-credit-card-tncs.pdf">Axis Bank’s ACE terms</a>.</p>
<h3>Airtel bills paid through the Airtel Thanks app</h3>
<p>On Airtel Axis, ₹5,000 of eligible everyday spending earns ₹50 in base cashback at 1%. An eligible ₹1,000 Airtel bill would earn ₹250 at 25%, but the bill reward is limited to twice that statement month’s base cashback. You get ₹100 on the bill and ₹50 on everyday spending, or <strong>₹150 in total</strong> before fees. With no base cashback, that same bill earns ₹0. See <a href="https://www.axis.bank.in/docs/default-source/default-document-library/credit-cards/terms-and-conditions-for-cashback-for-airtel-axis-bank-credit-card.pdf">the Airtel Axis cashback rules</a>.</p>
<p>Use the purchases you already make when you <a href="{origin}/calculator/">estimate annual value after fees</a>. If a payment earns points, <a href="{origin}/reward-calculator/">check its redemption value in rupees</a> before comparing it with cash.</p>
</section>'''


def cashback_card_comparison(origin):
    """Show a sourced, reproducible example for two different cashback designs."""
    return f'''<section aria-labelledby="cashback-card-example">
<h2 id="cashback-card-example">SBI Cashback vs HDFC Millennia after caps and fees</h2>
<p>These cards both advertise a 5% rate, but the eligible purchases differ. SBI applies 5% to eligible online purchases. Millennia applies 5% to non-EMI purchases at its named partner merchants. The same shopping basket can therefore earn different amounts.</p>
<div class="table-scroll"><table><caption>Illustrative cashback before annual fees and redemption charges</caption><thead><tr><th scope="col">Eligible spend in the applicable cycle</th><th scope="col">CASHBACK SBI Card</th><th scope="col">HDFC Millennia</th></tr></thead><tbody>
<tr><th scope="row">₹20,000 in eligible online or partner purchases</th><td>₹1,000 at 5%, below the ₹2,000 online statement-cycle cap</td><td>₹1,000 at 5%, reaching the ₹1,000 partner-merchant cap per cycle (calendar month)</td></tr>
<tr><th scope="row">₹50,000 in eligible online or partner purchases</th><td>₹2,000 after the ₹2,000 online statement-cycle cap</td><td>₹1,000 after the ₹1,000 partner-merchant cap per cycle (calendar month)</td></tr>
<tr><th scope="row">₹20,000 in eligible everyday purchases outside the accelerated category</th><td>₹200 on offline point-of-sale spend at 1%; online eligibility is assessed under SBI’s online rules</td><td>₹200 at 1% on other eligible spend, subject to its separate ₹1,000 cycle cap</td></tr>
</tbody></table></div>
<p><strong>Annual fee context:</strong> SBI lists a ₹999 annual fee and a ₹2 lakh eligible-spend renewal waiver. HDFC lists a ₹1,000 annual fee and a ₹1 lakh renewal waiver. GST applies to fees. Waiver-eligible spending and reward-eligible spending follow issuer terms.</p>
<h3>Worked renewal-year result at two monthly spend levels</h3>
<p>Assume the same amount is spent in every month, all purchases qualify for the accelerated rate, the transactions settle within one SBI statement cycle and one HDFC calendar month, and that spend also counts toward each issuer's waiver threshold. The HDFC column assumes the full basket is at its ten named online merchants. The figures deduct applicable annual fees and 18% GST. HDFC redemption charges are shown separately in the shopping example above.</p>
<div class="table-scroll"><table><caption>Illustrative annual value after renewal fee and GST</caption><thead><tr><th scope="col">Eligible monthly basket</th><th scope="col">CASHBACK SBI Card</th><th scope="col">HDFC Millennia</th></tr></thead><tbody>
<tr><th scope="row">₹10,000/month (₹1.2 lakh/year)</th><td>₹6,000 gross cashback − ₹1,178.82 renewal fee with GST = <strong>₹4,821.18</strong>. The ₹2 lakh waiver threshold is not reached.</td><td>₹6,000 gross CashPoints value − ₹0 renewal fee after the ₹1 lakh spend waiver = <strong>₹6,000</strong> before redemption charges.</td></tr>
<tr><th scope="row">₹20,000/month (₹2.4 lakh/year)</th><td>₹12,000 gross cashback − ₹0 renewal fee after the ₹2 lakh spend waiver = <strong>₹12,000</strong>.</td><td>₹12,000 gross CashPoints value, subject to the ₹1,000 monthly cap, − ₹0 renewal fee after the ₹1 lakh spend waiver = <strong>₹12,000</strong> before redemption charges.</td></tr>
</tbody></table></div>
<p><strong>Important differences:</strong> SBI excludes categories including utilities, insurance, fuel, rent, wallets, education, jewellery and railways. Millennia’s 5% rate is limited to ten named online merchants, and its other-spend rate excludes fuel, EMI, wallet, rent and government transactions. HDFC awards CashPoints. Statement cashback redemption has a minimum balance and a fee, so the table shows gross earned value before redemption charges. The examples assume every purchase is eligible, settles in the relevant cycle and is within its category cap.</p>
<p>Review the <a href="{origin}/cards/sbi-cashback-sbi/">CASHBACK SBI Card fee and exclusions</a> and the <a href="{origin}/cards/hdfc-millennia-credit-card/">HDFC Millennia reward and redemption rules</a> before applying. The issuer documents control if a public offer or card variant differs.</p>
<ul class="research-links"><li><a href="https://www.sbicard.com/sbi-card-en/assets/docs/pdf/cashback-revised.pdf">SBI Card’s revised cashback terms</a></li><li><a href="https://www.sbicard.com/sbi-card-en/assets/docs/pdf/kfs/key-fact-statement.pdf">SBI Card’s October 2026 Key Fact Statement for fees</a></li><li><a href="https://www.hdfc.bank.in/malayalam/content/dam/hdfcbankpws/in/en/personal-banking/discover-products/cards/credit-cards/millennia-credit-card/pdf/millennia-tnc-20th-jul26.pdf">HDFC Bank Millennia’s July 2026 reward terms</a></li><li><a href="https://www.hdfc.bank.in/credit-cards/millennia-credit-card">HDFC Bank’s current Millennia fee and redemption details</a></li></ul>
</section>'''


def lifetime_free_examples(origin):
    """Contrast free membership fees with optional or spend-gated benefits."""
    return f'''<section aria-labelledby="lifetime-free-examples">
<h2 id="lifetime-free-examples">Lifetime-free fees do not make every benefit unconditional</h2>
<p>These examples illustrate three different fee structures. They are not a ranking, and issuer approval, card variant and current terms still matter.</p>
<div class="table-scroll"><table><caption>Examples of what “lifetime free” covers—and what to check</caption><thead><tr><th scope="col">Card</th><th scope="col">Joining and annual fee</th><th scope="col">Condition to check</th></tr></thead><tbody>
<tr><th scope="row"><a href="{origin}/cards/au-lit-credit-card/">AU LIT</a></th><td>Nil for the base card</td><td>Optional benefit features cost extra, generally run for 90 days and may auto-renew until disabled.</td></tr>
<tr><th scope="row"><a href="{origin}/cards/axis-scapia-axis-bank-credit-card/">Scapia Axis Bank</a></th><td>Zero joining and annual fee</td><td>Domestic lounge access unlocks only after ₹20,000 monthly spend; check the current qualifying-spend terms.</td></tr>
<tr><th scope="row"><a href="{origin}/cards/axis-lic-axis-bank-rupay-credit-card/">LIC Axis Bank RuPay</a></th><td>Nil joining and annual fee</td><td>Rewards differ by transaction type, and UPI, fuel and other eligibility rules remain relevant.</td></tr>
</tbody></table></div>
<p>Compare the base fee separately from optional subscriptions, reward redemption charges and spend gates. For each application, confirm the exact variant and fee schedule shown by the issuer.</p>
<ul class="research-links"><li><a href="https://www.au.bank.in/te/campaign/lit-product-guide.pdf">AU Bank’s November 2026 LIT product guide</a></li><li><a href="https://www.au.bank.in/pdf/credit-card/Schedule-of-Charges-CC.pdf">AU Bank’s December 2026 fee schedule</a></li><li><a href="https://www.axis.bank.in/cards/credit-card/scapia-axis-bank-credit-card">Axis Bank’s Scapia fees and lounge criteria</a></li><li><a href="https://www.axis.bank.in/cards/credit-card/lic-axis-bank-rupay-credit-card">Axis Bank’s LIC RuPay fees and rewards</a></li></ul>
</section>'''


def premium_fee_examples(origin):
    """Surface the different fee and reward mechanics behind premium-card labels."""
    return f'''<section aria-labelledby="premium-fee-examples">
<h2 id="premium-fee-examples">Compare premium fees with the spending needed to use the benefits</h2>
<p>These three cards use different fee and reward structures. Compare them against spending you already expect, and value only the benefits you will actually use.</p>
<div class="table-scroll"><table><caption>Selected premium-card fee and reward mechanics</caption><thead><tr><th scope="col">Card</th><th scope="col">Annual fee and fee-waiver rule</th><th scope="col">Decision point</th></tr></thead><tbody>
<tr><th scope="row"><a href="{origin}/cards/hdfc-infinia-credit-card/">HDFC Bank INFINIA Metal Edition</a></th><td>₹12,500 plus GST; renewal fee waiver at ₹10 lakh eligible annual spend</td><td>Invitation-only. Base earn is 5 Reward Points per ₹150; redemption value varies by channel, including ₹1 per point on flights and hotels and up to ₹0.30 for statement cashback.</td></tr>
<tr><th scope="row"><a href="{origin}/cards/hdfc-diners-club-black-metal-edition-credit-card/">HDFC Bank Diners Club Black Metal Edition</a></th><td>₹10,000 plus GST; renewal fee waiver at ₹8 lakh spend in 12 months</td><td>10,000 bonus Reward Points require ₹4 lakh spend in a calendar quarter; flight and hotel reward redemption is limited to 70% of booking value.</td></tr>
<tr><th scope="row"><a href="{origin}/cards/axis-axis-bank-atlas-credit-card/">Axis Bank ATLAS</a></th><td>₹5,000 plus GST; tier progression depends on annual spend</td><td>Silver, Gold and Platinum tiers use ₹3 lakh, ₹7.5 lakh and ₹15 lakh anniversary-year spend milestones; 1 EDGE Mile is stated as ₹1 by Axis.</td></tr>
</tbody></table></div>
<p>Fees shown exclude GST. Lounge access, accelerated rewards, milestone points and redemption restrictions have separate terms. The linked card pages collect the current issuer sources and explain the trade-offs.</p>
<ul class="research-links"><li><a href="https://www.hdfc.bank.in/credit-cards/infinia-credit-card">HDFC Bank INFINIA fees and redemption values</a></li><li><a href="https://www.hdfc.bank.in/credit-cards/diners-club-black-metal-edition-credit-card">HDFC Bank Diners Black Metal fees and milestone rules</a></li><li><a href="https://www.axis.bank.in/cards/credit-card/axis-bank-atlas-credit-card">Axis Bank ATLAS fees and tier benefits</a></li></ul>
</section>'''


def fuel_card_comparison(origin):
    """Quantify fuel-point caps and the Octane fee premium using SBI Card terms."""
    return f'''<section aria-labelledby="bpcl-card-example">
<h2 id="bpcl-card-example">BPCL SBI Card vs Octane: compare the cap, not only the headline rate</h2>
<p>Both cards reward BPCL fuel purchases, but the higher Octane rate is capped. SBI Card states that 4 Reward Points equal ₹1 and publishes these billing-cycle limits:</p>
<div class="table-scroll"><table><caption>BPCL fuel rewards and annual fees from SBI Card</caption><thead><tr><th scope="col">Card</th><th scope="col">Fuel reward rate and cycle cap</th><th scope="col">Maximum fuel-point value per billing cycle</th><th scope="col">Annual fee and renewal waiver</th></tr></thead><tbody>
<tr><th scope="row"><a href="{origin}/cards/sbi-bpcl/">BPCL SBI Card</a></th><td>13 points per ₹100 at BPCL; 1,300-point cap</td><td>₹325, before any eligible surcharge waiver</td><td>₹499 + GST; renewal fee reversed at ₹1 lakh annual spend</td></tr>
<tr><th scope="row"><a href="{origin}/cards/sbi-bpcl-octane/">BPCL SBI Card OCTANE</a></th><td>25 points per ₹100 at BPCL; 2,500-point cap</td><td>₹625, before any eligible surcharge waiver</td><td>₹1,499 + GST; renewal fee reversed at ₹2 lakh annual spend</td></tr>
</tbody></table></div>
<p><strong>Illustrative fee check:</strong> If total annual qualifying spend stays below ₹1 lakh so neither renewal waiver applies, Octane’s listed fee is ₹1,180 higher after 18% GST. When both cards reach their fuel-point cap in the same billing cycle, Octane earns ₹300 more point value. Four such cycles—about ₹10,000 in eligible BPCL fuel each cycle—produce ₹1,200 incremental point value, roughly equal to that unwaived fee difference. This excludes other-card rewards, surcharge relief, joining offers and Octane’s ₹2,000 voucher at ₹3 lakh annual spend. If either fee waiver applies, recalculate using your actual annual spend.
</p>
<p>Both cards separately advertise a 1% BPCL fuel-surcharge waiver on POS transactions up to ₹4,000, capped at ₹100 per billing cycle. It is not part of the ₹325/₹625 point values above. The Octane rate is useful only for BPCL purchases identified as eligible by SBI Card; non-BPCL fuel does not receive the same accelerated points.</p>
<p><strong>Separate SBI-wide fee:</strong> From 1 December 2026, SBI Card states that a 1% fee applies to total fuel transactions when aggregate fuel spending identified under MCCs 5172, 5541, 5542 and 5983 exceeds ₹50,000 in a billing cycle. This is separate from the BPCL surcharge-waiver terms above.</p>
<ul class="research-links"><li><a href="https://www.sbicard.com/en/personal/credit-cards/bpcl-sbi-card.html">SBI Card BPCL rewards, cap and fees</a></li><li><a href="https://www.sbicard.com/en/personal/credit-cards/bpcl-sbi-card-octane.html">SBI Card OCTANE rewards, cap and fees</a></li><li><a href="https://www.sbicard.com/sbi-card-en/assets/docs/pdf/kfs/key-fact-statement.pdf">SBI Card October 2026 Key Fact Statement</a></li><li><a href="https://www.sbicard.com/en/most-important-terms-and-conditions.page">SBI Card current MITC and fuel transaction fee</a></li></ul>
</section>'''


GUIDE_LABELS = {
    'cashback': 'cashback card guide',
    'lifetime-free': 'lifetime-free card guide',
    'travel': 'travel rewards guide',
    'fuel': 'fuel card guide',
    'rupay-upi': 'RuPay UPI card guide',
    'beginner': 'first credit card guide',
}


def category_research(category_id, origin):
    topic = TOPICS.get(category_id)
    if not topic:
        return ''
    questions = ' '.join(q for q, _ in topic[2])
    guide_label = GUIDE_LABELS.get(category_id, topic[1].lower() + ' guide')
    return (f'<section><h2>Compare the details that affect your choice</h2><p>{escape(questions)} '
            'Use the product links below to compare published fees and conditions, then read the guide for a practical decision framework.</p>'
            f'<p><a href="{origin}/guides/{topic[0]}/">Read our {escape(guide_label)}</a> · '
            f'<a href="{origin}/calculator/">Compare value using your own spending</a></p></section>')


ISSUER_THEMES = {
    'HDFC Bank': ('#1e3a5f', '#0d1f36', 'HDFC'),
    'Axis Bank': ('#7d2144', '#451024', 'AXIS'),
    'SBI Card': ('#16549a', '#0b2e59', 'SBI'),
    'ICICI Bank': ('#8a3a1e', '#4e1d0d', 'ICICI'),
    'Kotak Mahindra Bank': ('#9a1f2d', '#54101a', 'KOTAK'),
    'IDFC FIRST Bank': ('#742336', '#42111d', 'IDFC'),
    'BOBCARD': ('#a84414', '#66270a', 'BOB'),
    'RBL Bank': ('#203b73', '#101f40', 'RBL'),
    'YES BANK': ('#184a99', '#0b2859', 'YES'),
    'Standard Chartered Bank': ('#0f5a78', '#073042', 'SC'),
    'American Express': ('#4b5768', '#27303c', 'AMEX'),
    'IndusInd Bank': ('#662144', '#381125', 'INDUS'),
    'HSBC India': ('#8f2222', '#4f1010', 'HSBC'),
    'Federal Bank': ('#184980', '#0c284a', 'FED'),
    'Union Bank of India': ('#1e4682', '#10284c', 'UBI'),
    'DBS Bank India': ('#9c2020', '#541010', 'DBS'),
    'Canara Bank': ('#0f618a', '#08364f', 'CNB'),
    'Bank of India': ('#1d4e89', '#0e2b4e', 'BOI'),
    'DCB Bank': ('#1d3b7a', '#0f2147', 'DCB'),
    'City Union Bank': ('#264b7d', '#132947', 'CUB'),
    'Bandhan Bank': ('#164d73', '#0b2b42', 'BND'),
    'Equitas Small Finance Bank': ('#1f536e', '#102d3d', 'EQS'),
    'IDBI Bank': ('#126152', '#09362e', 'IDBI'),
    'Jammu and Kashmir Bank': ('#165947', '#0b3328', 'JKB'),
    'Karur Vysya Bank': ('#1e6145', '#103626', 'KVB'),
    'Indian Bank': ('#1b4b8a', '#0e2a50', 'IB'),
    'SBM Bank India': ('#28466e', '#15263d', 'SBM'),
    'AU Small Finance Bank': ('#5c2d73', '#321640', 'AU'),
    'Utkarsh Small Finance Bank': ('#235a70', '#123240', 'UTK'),
}


def fallback_card_face(card, *, compact=False):
    issuer = str(card.get('issuer') or '').strip()
    start, end, monogram = ISSUER_THEMES.get(issuer, ('#333c4d', '#1a202b', ''.join(w[0] for w in issuer.split()[:2]).upper() or 'CB'))
    short_issuer = 'Standard Chartered' if issuer == 'Standard Chartered Bank' else issuer
    for suffix in (' Small Finance Bank', ' Bank of India', ' Mahindra Bank', ' India'):
        if short_issuer.endswith(suffix):
            short_issuer = short_issuer[:-len(suffix)].strip()
            break
    short_issuer = short_issuer or monogram
    name = str(card.get('name') or 'Credit Card').strip()
    title = name[:-11].strip() if name.lower().endswith('credit card') else name
    if issuer and title.lower().startswith(issuer.lower() + ' ') and len(title[len(issuer):].strip()) >= 3:
        title = title[len(issuer):].strip()
    raw_net = str(card.get('network') or '').replace('|', '/').replace(',', '/').replace('+', '/').split('/')[0].strip()
    low_net = raw_net.lower()
    network = next((label for key, label in (('rupay', 'RuPay'), ('visa', 'Visa'), ('mastercard', 'Mastercard'), ('american express', 'Amex'), ('amex', 'Amex'), ('diners', 'Diners'), ('jcb', 'JCB')) if key in low_net), '')
    cls = 'card-face-fallback card-face-fallback--compact' if compact else 'card-face-fallback'
    net_html = f'<span class="card-face-fallback__net">{escape(network)}</span>' if network else ''
    a11y = 'aria-hidden="true"' if compact else f'role="img" aria-label="{escape(name, quote=True)}: illustrative card placeholder"'
    return (
        f'<div class="{cls}" style="--cf-start:{start};--cf-end:{end}" {a11y}>'
        f'<div class="card-face-fallback__top"><span class="card-face-fallback__chip" aria-hidden="true"></span>'
        f'<span class="card-face-fallback__issuer">{escape(short_issuer)}</span></div>'
        f'<div class="card-face-fallback__bottom"><div class="card-face-fallback__meta">'
        f'<span class="card-face-fallback__name">{escape(title)}</span>'
        f'<span class="card-face-fallback__note">Illustrative</span></div>{net_html}</div></div>'
    )


def product_facts(card, access, actions):
    fields = [('Joining fee', fee_copy(card, 'joiningFee')),
              ('Annual / renewal fee', fee_copy(card)),
              ('Card network', card.get('network', 'Confirm with issuer')),
              ('Availability', (access or {}).get('accessExplanation') or card.get('availabilityNote') or 'Subject to issuer availability and approval.')]
    if card.get('secured'):
        fields.append(('Security requirement', 'Fixed deposit or other issuer-specified security required; check deposit and closure conditions.'))
    facts = ''.join(f'<div><dt>{escape(k)}</dt><dd>{escape(str(v))}</dd></div>' for k, v in fields)
    image = card.get('imageUrl')
    artwork = f'<img class="product-image" src="{escape(image, quote=True)}" alt="{escape(card["name"], quote=True)} official product artwork" width="240" height="180" decoding="async">' if image else fallback_card_face(card)
    return artwork, f'<section class="card" aria-labelledby="fees-title"><h2 id="fees-title">Fees and application requirements</h2><dl class="card-facts">{facts}</dl>{actions}<p class="muted">Read the complete fee wording: spend-based waivers and promotional offers have conditions. The issuer’s current application terms take precedence.</p></section>'


def product_research(card, categories, origin, issuer_slug):
    links = [f'<a href="{origin}/issuers/{issuer_slug}/">Compare {escape(card["issuer"])} credit cards</a>']
    for category in categories[:3]:
        label = category['label'] if category['label'].lower().endswith('credit cards') else category['label'] + ' credit cards'
        links.append(f'<a href="{origin}/categories/{quote(category["id"])}/">{escape(label)}</a>')
    links.append(f'<a href="{origin}/methodology/">How FindMyBest.cards researches and compares cards</a>')
    return '<section><h2>Continue your research</h2><div class="research-links">' + ''.join(links) + '</div></section>'
