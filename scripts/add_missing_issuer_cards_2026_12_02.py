#!/usr/bin/env python3
"""Add issuer-verified products missing from the public catalog (2026-12-02)."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "backend" / "cards_catalog.json"
VERIFIED = "2026-12-02"
BATCH = "issuer-directory-expansion-2026-12-02"

# Issuer, display name, official source, annual fee (INR), joining fee (INR),
# reward/benefit summary, tags, network, secured, eligibility limitation.
PRODUCTS = [
    # Standard Chartered's live product page and tariff schedule.
    ("Standard Chartered Bank", "Standard Chartered EaseMyTrip Credit Card", "https://www.sc.bank.in/credit-cards/", 350, 350, "EaseMyTrip travel discounts and rewards on eligible travel bookings", ["travel", "rewards", "lounge"], "Visa", False, None),
    ("Standard Chartered Bank", "Standard Chartered Smart Credit Card", "https://www.sc.bank.in/credit-cards/", 499, 499, "Cashback on eligible online and other purchases", ["cashback", "online"], "Visa", False, None),
    ("Standard Chartered Bank", "Standard Chartered DigiSmart Credit Card", "https://www.sc.bank.in/credit-cards/", 588, 588, "Digital lifestyle offers and benefits on eligible online purchases", ["online", "shopping"], "Visa", False, None),
    ("Standard Chartered Bank", "Standard Chartered Platinum Rewards Credit Card", "https://www.sc.bank.in/credit-cards/", 250, 250, "Reward points on eligible dining, fuel and other purchases", ["rewards", "dining"], "Visa", False, None),
    ("Standard Chartered Bank", "Standard Chartered Manhattan Platinum Credit Card", "https://www.sc.bank.in/credit-cards/", 999, 999, "Cashback on eligible supermarket purchases and reward points", ["cashback", "shopping"], "Mastercard", False, None),
    ("Standard Chartered Bank", "Standard Chartered SuperValue Titanium Credit Card", "https://www.sc.bank.in/credit-cards/", 750, 750, "Cashback on eligible fuel, telephone and utility spends", ["cashback", "fuel", "utilities"], "Visa", False, None),
    ("Standard Chartered Bank", "Standard Chartered Ultimate Credit Card", "https://www.sc.bank.in/credit-cards/", 5000, 5000, "Reward points, duty-free cashback and airport lounge access", ["travel", "lounge", "rewards"], "Visa", False, None),
    ("Standard Chartered Bank", "Standard Chartered Rewards Credit Card", "https://www.sc.bank.in/credit-cards/", 1000, 0, "Reward points on eligible retail spends and quarterly lounge access", ["rewards", "lounge"], "Visa", False, None),
    ("Standard Chartered Bank", "Standard Chartered Beyond Credit Card", "https://www.sc.bank.in/credit-cards/", 25000, 15000, "Premium banking rewards and travel privileges", ["travel", "lounge", "rewards"], "Visa Infinite", False, "Eligibility and pricing depend on Standard Chartered Priority status."),

    # Union Bank's live card portal and April 2026 MITC.
    ("Union Bank of India", "Union Bank Visa Gold Credit Card", "https://www.unionbankofindia.bank.in/en/listing/credit-cards", 350, 0, "Reward points on eligible purchases", ["rewards"], "Visa", False, None),
    ("Union Bank of India", "Union Bank Visa Platinum Credit Card", "https://www.unionbankofindia.bank.in/en/listing/credit-cards", 450, 0, "Reward points and Platinum network benefits", ["rewards", "travel"], "Visa", False, None),
    ("Union Bank of India", "Union Bank Visa Signature Credit Card", "https://www.unionbankofindia.bank.in/en/listing/credit-cards", 1999, 0, "Premium reward and travel privileges", ["travel", "rewards", "lounge"], "Visa Signature", False, None),
    ("Union Bank of India", "Union Bank RuPay Platinum Credit Card", "https://www.unionbankofindia.bank.in/en/listing/credit-cards", 350, 0, "Reward points and eligible RuPay UPI payments", ["rewards", "upi"], "RuPay", False, None),
    ("Union Bank of India", "Union Bank RuPay Select Credit Card", "https://www.unionbankofindia.bank.in/en/listing/credit-cards", 550, 0, "Reward points, lounge access and RuPay privileges", ["travel", "lounge", "rewards", "upi"], "RuPay", False, None),
    ("Union Bank of India", "Union Bank UNICORN RuPay Credit Card", "https://www.unionbankofindia.bank.in/en/listing/credit-cards", 2400, 2400, "Accelerated rewards and premium lifestyle benefits", ["travel", "dining", "rewards"], "RuPay", False, None),
    ("Union Bank of India", "Union Bank NEXTERIA RuPay Credit Card", "https://www.unionbankofindia.bank.in/en/listing/credit-cards", 12499, 12499, "Premium metal card with family lounge privileges", ["travel", "lounge", "premium"], "RuPay", False, None),
    ("Union Bank of India", "Union Bank UNI-CARBON RuPay Credit Card", "https://www.unionbankofindia.bank.in/en/listing/credit-cards", 550, 499, "Fuel savings on eligible HPCL purchases", ["fuel", "rewards", "upi"], "RuPay", False, None),
    ("Union Bank of India", "Union Bank JCB Wellness Credit Card", "https://www.unionbankofindia.bank.in/en/listing/credit-cards", 999, 999, "Wellness, lounge and lifestyle privileges", ["health", "travel", "lounge"], "RuPay JCB", False, None),
    ("Union Bank of India", "Union Bank JCB Health Credit Card", "https://www.unionbankofindia.bank.in/en/listing/credit-cards", 499, 499, "Health and wellness benefits with eligible purchases", ["health", "rewards"], "RuPay JCB", False, None),
    ("Union Bank of India", "Union Bank Divaa Icon RuPay Credit Card", "https://www.unionbankofindia.bank.in/en/details/divaa-credit-card", 1499, 1499, "Women-focused card with lifestyle offers and lounge access", ["shopping", "travel", "lounge"], "RuPay", False, "Women-focused product; confirm eligibility with Union Bank."),

    # Canara's 2026 issuer comparison document lists these retail tiers.
    ("Canara Bank", "Canara Bank RuPay Classic Credit Card", "https://www.canarabank.bank.in/credit-cards", 0, 0, "Entry-level rewards and standard credit-card privileges", ["rewards"], "RuPay", False, None),
    ("Canara Bank", "Canara Bank Gold Credit Card", "https://www.canarabank.bank.in/credit-cards", 0, 0, "Gold-tier card with eligible purchase and travel privileges", ["rewards", "travel"], "Visa / Mastercard", False, None),
    ("Canara Bank", "Canara Bank Platinum Credit Card", "https://www.canarabank.bank.in/credit-cards", 0, 0, "Platinum-tier rewards and network benefits", ["rewards", "travel"], "Visa / Mastercard / RuPay", False, None),
    ("Canara Bank", "Canara Bank RuPay Select Credit Card", "https://www.canarabank.bank.in/pages/Rupay-Select-Credit-Card", 0, 0, "RuPay Select benefits, eligible rewards and lounge access", ["rewards", "travel", "lounge", "upi"], "RuPay", False, None),
    ("Canara Bank", "Canara Bank Mastercard World Credit Card", "https://www.canarabank.bank.in/credit-cards", 0, 0, "World-tier card with eligible travel and purchase privileges", ["travel", "lounge", "rewards"], "Mastercard World", False, None),

    # Equitas MITC lists Tiga, Selfe, PowerMiles and Command variants.
    ("Equitas Small Finance Bank", "Equitas Tiga Credit Card", "https://www.equitasbank.com/", 500, 500, "Everyday credit with merchant offers and eligible rewards", ["rewards", "shopping"], "Issuer-selected variant", False, None),
    ("Equitas Small Finance Bank", "Equitas Selfe Credit Card", "https://www.equitasbank.com/", 1000, 1000, "Credit card for eligible Selfe customers with rewards", ["rewards", "shopping"], "Issuer-selected variant", False, "Application and card access are subject to Equitas customer eligibility."),
    ("Equitas Small Finance Bank", "Equitas PowerMiles Credit Card", "https://www.equitasbank.com/", 5000, 5000, "Travel-oriented card with eligible mileage benefits", ["travel", "airline", "rewards"], "Issuer-selected variant", False, None),
    ("Equitas Small Finance Bank", "Equitas Command Credit Card", "https://www.equitasbank.com/", 1000, 1000, "Rewards and merchant benefits on eligible purchases", ["rewards", "shopping"], "Issuer-selected variant", False, None),

    # KVB's March 2025 MITC lists two retail variants.
    ("Karur Vysya Bank", "KVB Visa Platinum Credit Card", "https://www.kvb.co.in/", 599, 0, "Reward points and Visa Platinum privileges", ["rewards", "shopping"], "Visa Platinum", False, None),
    ("Karur Vysya Bank", "KVB Visa Signature Credit Card", "https://www.kvb.co.in/", 999, 0, "Reward points and Visa Signature privileges", ["rewards", "travel", "lounge"], "Visa Signature", False, None),

    # DBS's current MITC; excludes discontinued Bajaj Finserv SuperCard.
    ("DBS Bank India", "DBS Spark5 Credit Card", "https://www.dbs.bank.in/in/credit-cards/spark.html", 499, 499, "Cash Points and accelerated rewards on eligible spends", ["rewards", "shopping"], "Visa", False, None),
    ("DBS Bank India", "DBS Spark10 Credit Card", "https://www.dbs.bank.in/in/credit-cards/spark.html", 999, 999, "Enhanced Cash Points and lounge privileges on eligible spends", ["rewards", "shopping", "lounge"], "Visa", False, None),
    ("DBS Bank India", "DBS Spark20 Credit Card", "https://www.dbs.bank.in/in/credit-cards/spark.html", 1499, 1499, "Accelerated Cash Points and travel privileges on eligible spends", ["rewards", "travel", "lounge"], "Visa", False, None),
    ("DBS Bank India", "DBS SuperX Credit Card", "https://www.dbs.bank.in/in/credit-cards/", 1499, 0, "Digital rewards and eligible lifestyle offers", ["rewards", "online"], "Visa", False, None),
    ("DBS Bank India", "DBS SuperX Plus Credit Card", "https://www.dbs.bank.in/in/credit-cards/", 2999, 0, "Enhanced digital rewards and eligible lifestyle privileges", ["rewards", "online", "travel"], "Visa", False, None),
    ("DBS Bank India", "DBS Vantage Credit Card", "https://www.dbs.bank.in/in/credit-cards/", 50000, 50000, "Premium travel and lifestyle benefits for eligible affluent customers", ["travel", "lounge", "premium"], "Visa Infinite", False, "Fees and eligibility vary by DBS Treasures relationship tier."),

    # BOI issuer application and MITC list current RuPay/Visa consumer products.
    ("Bank of India", "BOI RuPay Platinum Credit Card", "https://bankofindia.bank.in/credit-card/", 0, 0, "RuPay benefits and rewards on eligible purchases", ["rewards", "upi"], "RuPay", False, None),
    ("Bank of India", "BOI RuPay Bharat Credit Card", "https://bankofindia.bank.in/credit-card/rupay-bharat", 400, 0, "RuPay rewards and eligible domestic travel privileges", ["rewards", "travel", "upi"], "RuPay", False, None),
    ("Bank of India", "BOI RuPay Select Credit Card", "https://bankofindia.bank.in/credit-card/", 800, 0, "RuPay Select lifestyle and travel privileges", ["travel", "lounge", "rewards", "upi"], "RuPay", False, None),
    ("Bank of India", "BOI SwaDhan RuPay Platinum Credit Card", "https://bankofindia.bank.in/credit-card/", 0, 0, "Fixed-deposit-backed RuPay credit card", ["secured", "credit-building", "upi"], "RuPay", True, "Secured card; issuance depends on the bank's deposit and eligibility rules."),
    ("Bank of India", "BOI Visa Gold Credit Card", "https://bankofindia.bank.in/credit-card/", 300, 0, "Visa Gold card with rewards on eligible purchases", ["rewards"], "Visa", False, None),
    ("Bank of India", "BOI Visa Platinum Credit Card", "https://bankofindia.bank.in/credit-card/", 500, 0, "Visa Platinum benefits and rewards on eligible purchases", ["rewards", "travel"], "Visa", False, None),

    # LIC Cards Services is a program manager, not a bank issuer. Add its
    # missing partner products under their actual issuing banks.
    ("IDBI Bank", "LIC IDBI Bank Lumine RuPay Platinum Credit Card", "https://www.liccards.in/", 0, 0, "LIC premium rewards on an IDBI Bank RuPay Platinum card", ["rewards", "upi"], "RuPay Platinum", False, None),
    ("IDBI Bank", "LIC IDBI Bank Eclat RuPay Select Credit Card", "https://www.liccards.in/", 0, 0, "LIC premium rewards with RuPay Select privileges", ["rewards", "travel", "lounge", "upi"], "RuPay Select", False, None),
    ("IDFC FIRST Bank", "LIC IDFC FIRST Classic Credit Card", "https://www.idfcfirst.bank.in/credit-card/lic-classic-credit-card", 0, 0, "Rewards on eligible LIC premium payments and everyday purchases", ["rewards", "shopping"], "Issuer-selected variant", False, None),
]


def slug(value):
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")


def make_card(row):
    issuer, name, url, annual, joining, reward, tags, network, secured, eligibility = row
    issuer_slug = slug(issuer)
    annual_text = "No annual fee" if annual == 0 else f"₹{annual:,} + applicable taxes"
    joining_text = "No joining fee" if joining == 0 else f"₹{joining:,} + applicable taxes"
    palette = {
        "Standard Chartered Bank": ["#005e5e", "#00a5a5"],
        "Union Bank of India": ["#7b1e28", "#cf3037"],
        "Canara Bank": ["#8b1f2f", "#d9a52e"],
        "Equitas Small Finance Bank": ["#6b1c35", "#df4c62"],
        "Karur Vysya Bank": ["#7c2028", "#d59a35"],
        "DBS Bank India": ["#b5121b", "#e84148"],
        "Bank of India": ["#7d1428", "#d6a74a"],
    }.get(issuer, ["#1e3a8a", "#2563eb"])
    audience = ", ".join(tags)
    fee_context = (
        "with no stated annual membership fee" if annual == 0
        else f"with a listed annual fee of ₹{annual:,} before applicable taxes"
    )
    summary = (
        f"{name} is issued by {issuer} {fee_context}. Its published proposition is {reward.lower()}. "
        f"It is most relevant to applicants prioritising {audience}; compare the listed fee against benefits "
        "you will actually use and check issuer eligibility before applying."
    )
    verdict = (
        f"Consider {name} if {audience} match your regular spending and the issuer confirms your eligibility. "
        + ("The no-fee structure keeps the holding cost low, but does not remove transaction exclusions or reward caps."
           if annual == 0 else
           f"The annual fee is worthwhile only when eligible benefits exceed ₹{annual:,} plus applicable taxes for you.")
    )
    item = {
        "id": f"{issuer_slug}-{slug(name)}",
        "name": name,
        "issuer": issuer,
        "tagline": reward,
        "network": network,
        "palette": palette,
        "accent": "#fbbf24",
        "annualFee": annual_text,
        "annualFeeAmount": annual,
        "joiningFee": joining_text,
        "joiningFeeAmount": joining,
        "rewardLine": reward,
        "highlights": [
            reward + "; eligibility, caps, exclusions and redemption conditions apply.",
            "Fees are shown from the issuer's published schedule; check the live application terms before applying.",
            "Approval, card network and benefits remain subject to issuer terms.",
        ],
        "bestFor": tags,
        "feeType": "free" if annual == 0 else ("premium" if annual >= 3000 else "worth"),
        "minSpend": "high" if annual >= 3000 else ("low" if annual <= 500 else "mid"),
        "creditReq": "new" if secured else ("excellent" if annual >= 10000 else "good"),
        "rating": 4.0,
        "ratingBasis": "Neutral FindMyBest.cards editorial baseline, not a customer or issuer rating.",
        "applyUrl": url,
        "sourceUrls": [url],
        "verifiedOn": VERIFIED,
        "applicationsOpen": True,
        "availabilityNote": f"Subject to {issuer} availability, eligibility and approval.",
        "secured": secured,
        "active": True,
        "recommendationEligible": not bool(eligibility),
        "termsNote": "Eligible transactions only; issuer exclusions, caps, redemption values and benefit conditions apply. Confirm current terms before applying.",
        "catalogBatch": BATCH,
        "editorial": {
            "summary": summary,
            "idealFor": [
                f"Applicants whose regular spending is concentrated in {audience}.",
                f"People who can use the published proposition: {reward.lower()}.",
            ],
            "strengths": [
                f"The issuer lists this card for {audience}.",
                f"Its stated proposition is {reward.lower()}.",
            ],
            "tradeoffs": [
                f"The listed annual fee is {annual_text}; applicable taxes and fee waivers affect the real cost.",
                "Reward caps, excluded transactions, redemption value and access conditions need checking in the linked issuer terms.",
            ],
            "verdict": verdict,
            "alternatives": [],
        },
    }
    if eligibility:
        item["eligibilityNote"] = eligibility
    return item


def main():
    cards = json.loads(CATALOG.read_text())
    batch_cards = [make_card(row) for row in PRODUCTS]
    by_id = {card["id"]: card for card in batch_cards}
    existing_ids = {card["id"] for card in cards}
    cards = [by_id.get(card["id"], card) for card in cards]
    cards.extend(card for card in batch_cards if card["id"] not in existing_ids)
    CATALOG.write_text(json.dumps(cards, ensure_ascii=False, indent=2) + "\n")
    print(f"Added or refreshed {len(batch_cards)} cards; catalog now has {len(cards)} cards.")


if __name__ == "__main__":
    main()
