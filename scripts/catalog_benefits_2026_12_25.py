"""Issuer-published terms checked on 25 December 2026.

Only record a quota or rate when the exact variant is identified in the source.
These terms do not authorize a rupee-value estimate.
"""

AXIS = "https://www.axis.bank.in/cards/credit-card/"
HDFC = "https://www.hdfc.bank.in/"
RBL = "https://www.rbl.bank.in/personal-banking/cards/credit-cards/"
CUB = "https://cityunionbank.bank.in/filemanager/Apr26/CSK_SRHRewards_Features.pdf"
JKB = "https://www.jkb.bank.in/transactions/services/credit-cards"
BOB = "https://www.bobcard.co.in/credit-card-types/"
BOB_TNC = "https://media.bobcard.co.in/media/0h5cim12/features-and-rewards-important-terms-conditions-11112026.pdf"
SBI = "https://www.sbicard.com/en/personal/credit-cards/"
KOTAK = "https://www.kotak.bank.in/en/personal-banking/cards/credit-cards/"

REWARDS = {
    "Axis Bank Pride Platinum Credit Card": (
        "Earn 4 EDGE REWARD points per ₹200 on eligible spending. Fuel transactions do not earn points.",
        AXIS + "pride-platinum-credit-card"),
    "Axis Bank Pride Signature Credit Card": (
        "Earn 8 EDGE REWARD points per ₹200 on eligible spending. Check issuer exclusions.",
        AXIS + "pride-signature-credit-card"),
    "Axis Bank Reserve Credit Card": (
        "Earn 15 EDGE REWARD points per ₹200 on eligible domestic spending. International spending earns 30 per ₹200 up to the credit limit per calendar month, then 15 per ₹200.",
        "https://www.axis.bank.in/docs/default-source/default-document-library/credit-cards/tncs-reserve-13th-may.pdf"),
    "Axis Bank MAGNUS for Burgundy Credit Card": (
        "Through 31 December 2026, eligible spending earns 12 EDGE REWARD points per ₹200 up to ₹1.5 lakh monthly and 35 per ₹200 above that within issuer limits. From 1 January 2027, the accelerated rate becomes 24 per ₹200 with a 40,000-point monthly cap and other limits.",
        "https://www.axis.bank.in/docs/default-source/default-document-library/terms-and-conditions-for-revision-of-magnus-burgundy-credit-card.pdf"),
    "Miles & More Axis Bank World Select Credit Card": (
        "Earn 6 Miles & More award miles per ₹200 on eligible spending. Miles have programme-specific redemption rules.",
        AXIS + "miles-more-credit-card"),
    "Axis Bank SUPERMONEY RuPay Credit Card": (
        "3% on eligible super.money app UPI purchases, capped at cashback from other eligible spending in the same statement cycle. Other eligible spending earns 1%.",
        AXIS + "supermoney-credit-card"),
    "Axis Bank Cashback Credit Card": (
        "Eligible online spending earns 2% on the first ₹5,000, 5% on the next ₹35,000 and 7% above ₹40,000, capped at ₹4,000 per statement. Eligible offline and travel spending earns 0.75%. Utility cashback is 0.5%, capped at ₹100 per statement.",
        AXIS + "cashback-credit-card"),
    "IndianOil Easy Axis Bank Credit Card": (
        "Axis lists 4% value back on eligible IndianOil fuel purchases. Check the issuer's current cap and eligibility terms.",
        "https://www.axis.bank.in/cards/credit-card?category=Fuel"),
    "HDFC Bank PIXEL TIMES Rush Credit Card": (
        "Up to 10X points on selected brand packs. Eligible base and UPI transactions earn 2 points per ₹200, with a 500-point UPI cap. Check pack and SmartBuy limits.",
        HDFC + "hindi/content/dam/hdfcbankpws/in/en/pdf/pixel-times-card-faq-updated.pdf"),
    "HDFC Bank PIXEL TIMES Move Credit Card": (
        "Up to 5X points on selected brand packs. Eligible base and UPI transactions earn 2 points per ₹200, with a 500-point UPI cap. Check pack and SmartBuy limits.",
        HDFC + "hindi/content/dam/hdfcbankpws/in/en/pdf/pixel-times-card-faq-updated.pdf"),
    "HDFC Bank BizBlack Metal Edition Credit Card": (
        "Core earn is 5 points per ₹150 on eligible spending and 4 per ₹200 on income tax and GST. Qualifying business spending above ₹50,000 per statement can earn 5X, capped at 7,500 points per cycle.",
        HDFC + "business-credit-cards/biz-black-credit-card"),
    "HDFC Bank BizFirst Credit Card": (
        "HDFC lists 3% in CashPoints on eligible EMI spending, capped at 1,000 per month, and 2% on eligible utilities, electronics, SmartPay and PayZapp, capped at 500 per month. Other eligible spending earns 1%, capped at 500 per month. Redemption value depends on the chosen option.",
        HDFC + "business-credit-cards/biz-first-credit-card"),
    "HDFC Bank BizPower Credit Card": (
        "Earn 5 points per ₹200 on eligible business spending. Accelerated rates and exclusions depend on the transaction category.",
        HDFC + "business-credit-cards/biz-power-credit-card"),
    "HDFC Bank BizGrow Credit Card": (
        "Earn 2 CashPoints per ₹150 on eligible business spending. Check the bank's category and milestone conditions.",
        HDFC + "business-credit-cards/biz-grow-credit-card"),
    "HDFC Bank UPI RuPay Biz Credit Card": (
        "HDFC lists 3% in CashPoints on eligible groceries, supermarkets, dining and PayZapp transactions, 2% on utilities and 1% on other eligible spending. One CashPoint is worth ₹0.25 as statement credit. PayZapp's 3% ends on 1 January 2027 and is replaced by pharmacy spending.",
        HDFC + "business-credit-cards/hdfc-bank-upi-rupay-biz-credit-card"),
    "RBL Bank Nova Credit Card": (
        "Earn 4 points per ₹200 on eligible purchases, or 12 per ₹200 on flight, hotel and e-gift purchases through the Nova portal. RBL lists ₹1 per point for its specified redemption options.",
        "https://webassets.rbl.bank.in/document/credit-cards/tnc-nova-credit-card.pdf"),
    "RBL Bank Insignia Preferred Banking Credit Card": (
        "Earn 5 points per ₹100 on eligible domestic transactions and 10 per ₹100 on eligible international transactions.",
        RBL + "insignia-preferred-banking-credit-card"),
    "RBL Bank DMI Finance Credit Card": (
        "Earn 2 points per ₹100 online and 1 per ₹100 in-store on eligible purchases, capped at 500 points per billing cycle.",
        RBL + "dmi-finance-credit-card"),
    "RBL Bank Paisabazaar Duet Credit Card": (
        "Earn 1% cashback on eligible retail and online purchases of at least ₹100, capped at ₹500 per calendar month.",
        RBL + "rbl-bank-paisabazaar-duet-credit-card"),
    "RBL Bank Paisabazaar Duet Plus Credit Card": (
        "Earn 2.5% cashback on eligible travel and dining, capped at ₹200 per month, and 1% on other eligible purchases, capped at ₹300 per month.",
        RBL + "rbl-bank-paisabazaar-duet-plus-credit-card"),
    "RBL Bank Movies and More Credit Card": (
        "Earn 10 points per ₹100 at BookMyShow, Pizza Hut and KFC, 20 per ₹100 on eligible Wednesday dining, and 1 per ₹100 on other eligible purchases.",
        RBL + "rbl-bank-movies-and-more-credit-card"),
    "RBL Bank Blockbuster Credit Card": (
        "Earn 2 points per ₹100 on eligible purchases and 20 per ₹100 on weekend dining, capped at 2,000 accelerated points per billing cycle.",
        RBL + "rbl-bank-blockbuster-credit-card"),
    "RBL Bank Binge Credit Card": (
        "Earn 1 point per ₹100 on eligible purchases and 12 per ₹100 on eligible online spending, capped at 800 points per month. Online category exclusions apply.",
        RBL + "binge-credit-card"),
    "RBL Bank MyFirst Credit Card": (
        "Earn 1 point per ₹400 on regular eligible purchases and 8 per ₹400 on eligible education and bill payments.",
        "https://webassets.rbl.bank.in/document/Credit%20Cards/platinumchoiceguide.pdf"),
    "RBL Bank EasySaver Credit Card": (
        "Earn 1 point per ₹400 on regular eligible purchases and 8 per ₹400 on eligible education and bill payments.",
        "https://webassets.rbl.bank.in/document/Credit%20Cards/platinumchoiceguide.pdf"),
    "IDFC FIRST Business Multiplier Credit Card": (
        "Domestic eligible spending earns 10 points per ₹200 up to ₹1 lakh per statement, then 5 per ₹200. The issuer lists ₹0.25 per point, subject to its redemption and exclusion rules.",
        "https://www.idfcfirst.bank.in/content/dam/idfcfirstbank/pdf/credit-card/Business-Multiplier-Product-Guide.pdf"),
    "Kotak NRI Royale Signature Credit Card": (
        "Earn 1 point per ₹200 in India and 2 per ₹200 outside India on eligible spending.",
        KOTAK + "nri-royale-signature-card.html"),
    "Kotak Biz Credit Card": (
        "Earn 4 points per ₹100 in specified travel, advertising, supermarket and lodging categories, and 1 per ₹100 on other eligible spending.",
        KOTAK + "biz-credit-card.html"),
    "KVB SBI Card ELITE": (
        "Earn 2 points per ₹100 on eligible spending. Fuel and other exclusions apply.",
        "https://www.sbicard.com/sbi-card-en/assets/docs/pdf/banking-tnc/kvb-elite-tnc.pdf"),
    "Indian Army Yoddha BOBCARD": (
        "Earn 5 points per ₹100 on eligible utility spending, capped at 1,000 points per statement, and 1 per ₹100 on other eligible spending. Fuel does not earn points.",
        BOB + "indian-army-yoddha"),
}

for team in ("CSK", "SRH"):
    for tier, base, extra in (
        ("RuPay Platinum", "2 points per ₹150 on UPI and 1 per ₹150 on other eligible transactions",
         "2X on apparel, department stores and food delivery"),
        ("Mastercard Platinum", "1 point per ₹125 on eligible spending",
         "2X on apparel, dining, department stores and food"),
        ("Mastercard World", "1 point per ₹100 on eligible spending",
         "2X on travel, flights and hotels"),
    ):
        value = {"RuPay Platinum": "₹0.50", "Mastercard Platinum": "₹0.75", "Mastercard World": "₹1"}[tier]
        REWARDS[f"CUB {team} {tier} Credit Card"] = (
            f"{base}. {extra} and 3X on eligible {team} merchandise and match tickets. The issuer lists {value} per point for the stated redemption options.", CUB)

for name, summary in {
    "J&K Bank Eminent Credit Card": "1 point per ₹100 on eligible base spending and 3 per ₹100 on specified travel, apparel, dining and electronics purchases.",
    "J&K Bank Platinum Privilege Credit Card": "1 point per ₹100 on eligible monthly spending up to ₹15,000, then 2 per ₹100 on the incremental amount.",
    "J&K Bank Platinum Credit Card": "1 point per ₹100 on eligible spending, with 2X on specified categories including pharmacy and medical purchases.",
}.items():
    REWARDS[name] = (summary, JKB)

for name, points in {
    "BOBCARD EMPOWER": 1,
    "Pragati BOBCARD": 1,
    "Nainital Bank Renaissance BOBCARD": 1,
    "ICAI Exclusive BOBCARD": 1,
    "ICSI Diamond BOBCARD": 1,
    "CMA One BOBCARD": 1,
    "Vikram BOBCARD": 1,
    "Indian Coast Guard Rakshamah BOBCARD": 2,
    "Assam Rifles The Sentinel BOBCARD": 2,
    "Ujjivan SFB Elite BOBCARD": 2,
    "Ujjivan SFB Platinum BOBCARD": 1,
}.items():
    REWARDS[name] = (
        f"Earn {points} core reward point{'s' if points != 1 else ''} per ₹100 on eligible spending. "
        "Fuel does not earn points. Category accelerators and statement-cycle caps apply where listed by BOBCARD.",
        BOB_TNC,
    )

def lounge(domestic=None, international=None, source=None, note=None):
    def mode(visits):
        return {"eligible": True, "visits": visits, "spend": {"type": "verify"}} if visits else {"eligible": None}
    return {
        "domestic": mode(domestic), "international": mode(international),
        "settlementNote": note or "Confirm current spend, network, access and location conditions with the issuer before travel.",
        "guestNotes": "Guest access and fees depend on issuer terms.",
        "sources": [source], "verifiedOn": "2026-12-25",
    }

LOUNGES = {
    "Axis Bank Pride Signature Credit Card": lounge("2 visits per calendar quarter",
        source=AXIS + "pride-signature-credit-card"),
    "Axis Bank Reserve Credit Card": lounge("Unlimited at participating domestic lounges",
        "Unlimited Priority Pass visits subject to terms", AXIS + "reserve-credit-card"),
    "Miles & More Axis Bank World Select Credit Card": lounge("8 visits per quarter",
        "4 Priority Pass visits per year", AXIS + "miles-more-credit-card",
        "Axis links eligibility to previous three-calendar-month spending. Confirm the applicable threshold before travel."),
    "HDFC Bank BizBlack Metal Edition Credit Card": lounge("Unlimited for active cardholders",
        "Unlimited for active cardholders", HDFC + "business-credit-cards/biz-black-credit-card",
        "HDFC requires activity in the preceding month. Check the active-card definition and start date."),
    "HDFC Bank BizPower Credit Card": lounge("2 visits per quarter",
        "6 visits per year", HDFC + "business-credit-cards/biz-power-credit-card",
        "Domestic access requires ₹75,000 in the preceding calendar quarter. Verify international conditions separately."),
    "RBL Bank Nova Credit Card": lounge("12 visits per calendar year",
        "12 primary-card visits per calendar year", "https://webassets.rbl.bank.in/document/credit-cards/tnc-nova-credit-card.pdf",
        "Domestic visits can be shared with accompanied guests. International guests have a separate allowance of 4 visits per calendar year."),
    "RBL Bank Insignia Preferred Banking Credit Card": lounge("2 visits per calendar quarter",
        "6 primary-card visits per calendar year", RBL + "insignia-preferred-banking-credit-card"),
    "Kotak NRI Royale Signature Credit Card": lounge("2 visits per quarter",
        source=KOTAK + "nri-royale-signature-card.html"),
    "KVB SBI Card ELITE": lounge("2 visits per quarter", "6 visits per calendar year, maximum 2 per quarter",
        SBI + "karur-vysya-bank-sbi-card-elite.html"),
    "Indian Army Yoddha BOBCARD": lounge("8 visits per year, 2 per quarter",
        source=BOB + "indian-army-yoddha",
        note="The issuer lists a ₹20,000 eligible-spend test in the preceding calendar quarter."),
    "CUB CSK RuPay Platinum Credit Card": lounge("Complimentary access at select lounges",
        source="https://cityunionbank.bank.in/filemanager/Mar26/CUBCSKRuPayPlatinumCreditCard.pdf",
        note="The issuer lists a ₹25,000 quarterly spend condition. The visit quota was not confirmed."),
    "J&K Bank Eminent Credit Card": lounge("2 visits per quarter", "1 visit per half-year", JKB),
    "J&K Bank Platinum Privilege Credit Card": lounge("1 visit per quarter", source=JKB),
    "J&K Bank Platinum Credit Card": lounge("2 visits per year, 1 per half-year", source=JKB),
}

for name, amount in (("HDFC Bank BizPower Credit Card", 75000), ("Indian Army Yoddha BOBCARD", 20000)):
    LOUNGES[name]["domestic"]["spend"] = {
        "type": "required", "amount": amount, "window": "previous_calendar_quarter",
    }

for name, visits, amount in (
    ("ICAI Exclusive BOBCARD", 3, 40000),
    ("ICSI Diamond BOBCARD", 3, 40000),
    ("CMA One BOBCARD", 3, 40000),
    ("Indian Coast Guard Rakshamah BOBCARD", 2, 20000),
    ("Assam Rifles The Sentinel BOBCARD", 2, 20000),
    ("Ujjivan SFB Elite BOBCARD", 2, 25000),
):
    rule = lounge(f"{visits} visits per calendar quarter", source=BOB_TNC,
                  note="BOBCARD uses settled eligible spend. Fresh cards may receive an issuance-quarter waiver under its terms.")
    rule["domestic"]["spend"] = {
        "type": "required", "amount": amount, "window": "previous_calendar_quarter",
    }
    LOUNGES[name] = rule
