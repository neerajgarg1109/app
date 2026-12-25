#!/usr/bin/env python3
"""Add distinct products found in issuer directories and fee schedules.

Run from any directory. Existing catalogue records are never overwritten.
"""
import json
import re
from pathlib import Path
from add_missing_issuer_cards_2026_12_02 import make_card, slug
from catalog_benefits_2026_12_25 import REWARDS, LOUNGES

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "backend/cards_catalog.json"
BATCH = "issuer-coverage-2026-12-25"
AXIS = "https://www.axis.bank.in/cards/credit-card/"
AXIS_KFS = "https://www.axis.bank.in/docs/default-source/default-document-library/sosc-credit-cards.pdf"
HDFC = "https://www.hdfc.bank.in/"
SBI = "https://www.sbicard.com/en/personal/credit-cards/"
SBI_MITC = "https://www.sbicard.com/en/most-important-terms-and-conditions.page"
RBL = "https://www.rbl.bank.in/personal-banking/cards/credit-cards/"
IDFC = "https://www.idfcfirst.bank.in/credit-card/"
KOTAK = "https://www.kotak.bank.in/en/personal-banking/cards/credit-cards/"
BOB = "https://www.bobcard.co.in/credit-card-types/"
DCB = "https://www.dcb.bank.in/personal/cards/secured-card/"
JK = "https://www.jkb.bank.in/transactions/services/credit-cards"

# name, issuer URL, renewal fee, first-year fee, benefit, categories, network,
# secured, eligibility, additional source, fee waiver, joining fee qualification
PRODUCTS = []

def add(issuer, name, url, annual, first, benefit, tags, network="Issuer-selected variant",
        secured=False, eligibility=None, evidence=None, waiver=None, joining_note=None):
    PRODUCTS.append(dict(issuer=issuer, name=name, url=url, annual=annual, first=first,
                         benefit=benefit, tags=tags.split(), network=network, secured=secured,
                         eligibility=eligibility, evidence=evidence, waiver=waiver,
                         joining_note=joining_note))

def axis(name, path, annual, first, benefit, tags, network="Issuer-selected variant", **kwargs):
    add("Axis Bank", name, AXIS + path, annual, first, benefit, tags, network,
        evidence=AXIS_KFS, **kwargs)

axis("Axis Bank SUPERMONEY RuPay Credit Card", "supermoney-credit-card", 0, 0,
     "Cashback on eligible super.money UPI payments and other eligible purchases", "cashback upi", "RuPay",
     joining_note="No joining fee")
axis("Axis Bank Cashback Credit Card", "cashback-credit-card", 1000, 1000,
     "Tiered cashback on eligible online purchases and cashback on eligible offline and travel spends", "cashback online travel",
     waiver="₹4,00,000 eligible annual spend")
axis("Axis Bank Pride Platinum Credit Card", "pride-platinum-credit-card", 250, 0,
     "Pride privileges and eligible fuel surcharge waivers", "rewards fuel", waiver="Check issuer terms for the spend waiver",
     eligibility="For eligible Indian Defence Forces and Government of India personnel.",
     joining_note="No joining fee; first year annual fee is nil")
axis("Axis Bank Pride Signature Credit Card", "pride-signature-credit-card", 500, 0,
     "Pride privileges and eligible lounge access", "travel lounge rewards", "Visa Signature",
     waiver="₹40,000 eligible annual spend",
     eligibility="For eligible Indian Defence Forces and Government of India personnel.", joining_note="No joining fee; first year annual fee is nil")
axis("Axis Bank Reserve Credit Card", "reserve-credit-card", 50000, 50000,
     "Premium travel privileges and Priority Pass membership", "travel lounge premium",
     waiver="₹35,00,000 eligible annual spend")
add("Axis Bank", "IKEA Family Credit Card by Axis Bank",
    "https://www.axis.bank.in/cards/credit-card",
    0, 0, "EDGE points on eligible IKEA India and dining purchases", "rewards shopping dining", "Mastercard",
    evidence="https://www.axis.bank.in/docs/default-source/default-document-library/ikea-family-credit-card-by-axis-bank-tnc.pdf")
add("Axis Bank", "Axis Bank MAGNUS for Burgundy Credit Card",
    "https://www.axis.bank.in/cards/credit-card/axis-bank-magnus-credit-card",
    30000, 30000, "Accelerated EDGE rewards and travel privileges for eligible Burgundy customers",
    "travel lounge premium rewards", eligibility="Requires a qualifying Burgundy banking relationship; issuer terms apply.",
    evidence="https://www.axis.bank.in/docs/default-source/default-document-library/credit-card-tnc/terms-and-conditions-for-magnus-burgundy-credit-card.pdf", waiver="₹30,00,000 eligible annual spend")
add("Axis Bank", "Axis Bank Burgundy Private The One Card", "https://www.axis.bank.in/burgundy-private", 100000, 100000,
    "Discretionary premium privileges for Burgundy Private clients", "travel premium rewards",
    eligibility="Invitation only for qualifying Burgundy Private clients. Fees may be waived at the stated relationship value.", evidence=AXIS_KFS)

add("Axis Bank", "Axis Bank PRIMUS Credit Card", "https://www.axis.bank.in/cards/credit-card",
    300000, 500000, "Invitation-only premium travel and lifestyle privileges", "travel premium rewards",
    eligibility="Invitation only for select Axis Bank customers.", evidence=AXIS_KFS)
add("Axis Bank", "Axis Bank OLYMPUS Credit Card", "https://www.axis.bank.in/cards/credit-card",
    20000, 20000, "Premium travel benefits and Priority Pass membership", "travel lounge premium",
    eligibility="Issuer-selected premium card; confirm current access with Axis Bank.",
    evidence="https://www.axis.bank.in/docs/default-source/ld/olympus-terms-and-conditions.pdf")
add("Axis Bank", "Miles & More Axis Bank World Select Credit Card", AXIS + "miles-more-credit-card",
    4500, 10000, "Award miles and eligible lounge access through Miles & More", "travel airline lounge rewards",
    evidence=AXIS_KFS, joining_note="₹10,000 + applicable taxes")
add("Axis Bank", "IndianOil Easy Axis Bank Credit Card", "https://www.axis.bank.in/cards/credit-card",
    500, 500, "Secured credit card with IndianOil co-brand benefits", "secured fuel credit-building",
    secured=True, eligibility="Requires a qualifying fixed deposit; confirm current issuance with Axis Bank.", evidence=AXIS_KFS)
add("Axis Bank", "Flipkart Secured Axis Bank Credit Card", "https://www.axis.bank.in/cards/credit-card",
    500, 500, "Secured credit card with Flipkart co-brand benefits", "secured shopping credit-building",
    secured=True, eligibility="Requires a qualifying fixed deposit; confirm current issuance with Axis Bank.", evidence=AXIS_KFS)

def hdfc(name, path, annual, first, benefit, tags, **kwargs):
    add("HDFC Bank", name, HDFC + path, annual, first, benefit, tags, **kwargs)

for tier, fee in [("Rush", 1000), ("Move", 500)]:
    hdfc("HDFC Bank PIXEL TIMES " + tier + " Credit Card", "credit-cards/pixel-times-credit-card",
         fee, fee, "Accelerated rewards at selected entertainment and lifestyle brands", "rewards online entertainment",
         evidence="https://www.hdfc.bank.in/credit-cards/pixel-times-credit-card")
for name, path, fee, benefit in [
    ("BizBlack Metal Edition", "biz-black-credit-card", 10000, "Business spending rewards on eligible categories"),
    ("BizFirst", "biz-first-credit-card", 500, "CashPoints on eligible business expenses"),
    ("BizGrow", "biz-grow-credit-card", 500, "Business expense rewards and eligible fuel benefits"),
    ("BizPower", "biz-power-credit-card", 2500, "Rewards on eligible business payments"),
    ("UPI RuPay Biz", "hdfc-bank-upi-rupay-biz-credit-card", 99, "CashPoints on eligible business UPI payments"),
]:
    hdfc("HDFC Bank " + name + " Credit Card", "business-credit-cards/" + path, fee, fee,
         benefit, "business rewards upi" if "UPI" in name else "business rewards",
         network="RuPay" if "UPI" in name else "Issuer-selected variant",
         eligibility="For eligible business applicants; documentation and issuer criteria apply.",
         joining_note="₹99 + applicable taxes (published festive offer; check current offer)" if fee == 99 else None,
         waiver="₹25,000 eligible annual spend under the published offer" if fee == 99 else None)
for name, path, fee in [("Shoppers Stop", "shoppers-stop-credit-card", 299),
                        ("Shoppers Stop Black", "shoppers-stop-black-credit-card", 4500)]:
    hdfc("HDFC Bank " + name + " Credit Card", "credit-cards/" + path, fee, fee,
         "Rewards and shopping benefits at Shoppers Stop", "shopping rewards")

def sbi(name, path, fee, first, benefit, tags, **kwargs):
    add("SBI Card", name, SBI + path, fee, first, benefit, tags, evidence=SBI_MITC, **kwargs)

# Several old SBI .page URLs redirect to cards already in the catalogue.
# Use the issuer's current product pages and names.
sbi("Etihad Guest SBI Card", "etihad-guest-sbi-card.html", 1499, 1499,
    "Etihad Guest miles on eligible purchases", "travel airline rewards")
sbi("Etihad Guest SBI Premier Card", "etihad-guest-sbi-premier-card.html", 4999, 4999,
    "Premium Etihad Guest miles and travel benefits", "travel airline rewards")
sbi("KVB SBI Card ELITE", "karur-vysya-bank-sbi-card-elite.html", 4999, 4999,
    "Premium travel and lifestyle privileges through the Karur Vysya Bank partnership", "travel lounge rewards",
    eligibility="Available through the Karur Vysya Bank and SBI Card partnership.", waiver="₹10,00,000 eligible annual spend")
sbi("PSB SBI Card ELITE", "psb-sbi-card-elite.html", 4999, 4999,
    "Premium rewards and travel privileges through the Punjab and Sind Bank partnership", "travel lounge rewards",
    eligibility="Available through the Punjab and Sind Bank and SBI Card partnership.", waiver="₹10,00,000 eligible annual spend")

def rbl(name, path, fee, benefit, tags, **kwargs):
    add("RBL Bank", "RBL Bank " + name, RBL + path, fee, fee, benefit, tags,
        joining_note="No joining fee" if fee == 0 else f"₹{fee:,} + applicable taxes first-year membership fee",
        **kwargs)

RBL_LAUNCH = "https://webassets.rbl.bank.in/document/press-release/launch-of-exclusive-lumiere-and-nova-credit-cards.pdf"
rbl("Lumière Metal Credit Card", "lumiere-credit-card", 50000,
    "Invitation-only metal card with curated travel and lifestyle privileges", "travel premium rewards",
    eligibility="Invitation only for selected customers.", evidence=RBL_LAUNCH)
rbl("Nova Credit Card", "nova-credit-card", 12500,
    "Travel rewards and eligible airport lounge access", "travel lounge rewards",
    evidence="https://webassets.rbl.bank.in/document/credit-cards/tnc-nova-credit-card.pdf",
    waiver="₹10,00,000 eligible annual spend or qualifying banking relationship")
rbl("iGlobe Credit Card", "iglobe-credit-card", 3000, "Travel and rewards benefits for eligible NRI customers",
    "travel rewards", eligibility="Designed for eligible non-resident Indian customers.")
rbl("DMI Finance Credit Card", "dmi-finance-credit-card", 499, "Rewards on eligible spending through the DMI Finance partnership", "rewards")
rbl("Paisabazaar Duet Credit Card", "rbl-bank-paisabazaar-duet-credit-card", 0,
    "Cashback on eligible online and retail purchases", "cashback online shopping")
rbl("Paisabazaar Duet Plus Credit Card", "rbl-bank-paisabazaar-duet-plus-credit-card", 1499,
    "Cashback and lifestyle benefits on eligible purchases", "cashback shopping", waiver="₹4,00,000 eligible annual spend")
rbl("Insignia Preferred Banking Credit Card", "insignia-preferred-banking-credit-card", 7000,
    "Premium travel and concierge benefits for Preferred Banking customers", "travel premium lounge",
    eligibility="Requires an eligible RBL Preferred Banking relationship.", waiver="₹10,00,000 eligible annual spend or qualifying relationship")
rbl("Movies and More Credit Card", "rbl-bank-movies-and-more-credit-card", 1000,
    "BookMyShow and entertainment benefits", "entertainment rewards", waiver="₹1,50,000 eligible annual spend")
rbl("Blockbuster Credit Card", "rbl-bank-blockbuster-credit-card", 3000,
    "BookMyShow and shopping rewards on eligible purchases", "entertainment shopping rewards")
rbl("Binge Credit Card", "binge-credit-card", 999, "Accelerated rewards on eligible online purchases", "online shopping rewards")
rbl("MyFirst Credit Card", "myfirst-credit-card", 999, "Rewards on eligible education and everyday bill payments", "utilities rewards")
rbl("EasySaver Credit Card", "easysaver-credit-card", 499, "Rewards on eligible everyday purchases and bills", "utilities rewards")

add("IDFC FIRST Bank", "IDFC FIRST Business Max Credit Card", IDFC + "business-max-credit-card", 0, 0,
    "Business payment features with no joining or annual fee", "business rewards",
    eligibility="For eligible business applicants.")
add("IDFC FIRST Bank", "IDFC FIRST Business Multiplier Credit Card", IDFC + "business-multiplier-credit-card",
    1000, 1000, "Rewards on eligible business payments", "business rewards",
    eligibility="For eligible business applicants.", waiver="₹5,00,000 eligible annual spend")
add("IDFC FIRST Bank", "IDFC FIRST Business Credit Card", IDFC + "business-credit-card-sme",
    999, 999, "Flexible expense management and rewards for eligible SMEs", "business rewards",
    eligibility="For eligible business applicants. A discounted joining offer may be available.")

add("Kotak Mahindra Bank", "PVR INOX Kotak Credit Card", KOTAK + "pvr-inox-kotak-credit-card.html",
    499, 0, "Movie tickets and PVR INOX food and beverage discounts", "entertainment shopping",
    joining_note="No joining fee")
add("Kotak Mahindra Bank", "Kotak Biz Credit Card", KOTAK + "biz-credit-card.html", 499, 299,
    "Rewards on eligible business expenses", "business rewards", eligibility="For eligible business applicants.")
add("Kotak Mahindra Bank", "Kotak NRI Royale Signature Credit Card", KOTAK + "nri-royale-signature-card.html",
    1000, 1000, "Rewards on eligible domestic and international spending", "travel rewards",
    "Visa Signature", eligibility="For eligible non-resident Indian customers.", waiver="₹50,000 eligible annual spend")

def bob(name, path, annual, first, benefit, tags, **kwargs):
    add("BOBCARD", name, BOB + path, annual, first, benefit, tags, **kwargs)

bob("BOBCARD EMPOWER", "empower", 500, 0, "Rewards on eligible business expenses", "business rewards",
    waiver="₹50,000 eligible annual spend")
bob("Pragati BOBCARD", "upgb-ggb-brkgb-pragati", 250, 0, "Shopping rewards for eligible partner-bank customers", "shopping rewards",
    eligibility="For eligible customers of the participating regional rural banks.", waiver="₹25,000 eligible annual spend")
bob("Nainital Bank Renaissance BOBCARD", "nainital-bank-renaissance", 250, 0,
    "Shopping rewards for eligible Nainital Bank customers", "shopping rewards",
    eligibility="For eligible Nainital Bank customers.", waiver="₹25,000 eligible annual spend")
bob("ICAI Exclusive BOBCARD", "icai-exclusive-bobcard", 0, 0, "Rewards and milestone benefits for ICAI members", "rewards",
    eligibility="For eligible ICAI members.")
bob("ICSI Diamond BOBCARD", "icsi-diamond", 0, 0, "Rewards and milestone benefits for ICSI members", "rewards",
    eligibility="For eligible ICSI members.")
bob("CMA One BOBCARD", "cma-one", 0, 1, "Rewards for eligible ICMAI professionals", "rewards",
    eligibility="For eligible ICMAI members.")
bob("Indian Army Yoddha BOBCARD", "indian-army-yoddha", 0, 0, "Lifetime-free card for eligible Indian Army personnel", "rewards",
    eligibility="Restricted to eligible Indian Army personnel.")
bob("Vikram BOBCARD", "vikram", 0, 0, "Rewards and privileges for eligible defence personnel", "rewards",
    eligibility="Restricted to eligible defence personnel.")
bob("Indian Navy Varunah BOBCARD", "indian-navy-varunah", 2499, 2499, "Premium privileges for eligible Indian Navy personnel", "rewards travel",
    eligibility="Restricted to eligible Indian Navy personnel.", waiver="Separate joining and annual fee waiver milestones apply")
bob("Indian Coast Guard Rakshamah BOBCARD", "indian-coast-guard-rakshamah", 0, 0,
    "Card benefits for eligible Indian Coast Guard personnel", "rewards",
    eligibility="Restricted to eligible Indian Coast Guard personnel.")
bob("Assam Rifles The Sentinel BOBCARD", "assam-rifles-the-sentinel", 0, 0,
    "Card benefits for eligible Assam Rifles personnel", "rewards",
    eligibility="Restricted to eligible Assam Rifles personnel.")
bob("PM SVANidhi BOBCARD", "pm-svanidhi", 0, 0, "Rewards on eligible purchases for street vendors under PM SVANidhi", "rewards business",
    eligibility="For eligible street vendors under the PM SVANidhi scheme.")
bob("Ujjivan SFB Elite BOBCARD", "ujjivan-sfb-elite", 0, 0, "Rewards and travel benefits through the Ujjivan partnership", "rewards travel",
    eligibility="For eligible Ujjivan Small Finance Bank customers.")
bob("Ujjivan SFB Platinum BOBCARD", "ujjivan-sfb-platinum", 0, 0, "Rewards through the Ujjivan partnership", "rewards",
    eligibility="For eligible Ujjivan Small Finance Bank customers.")

DCB_KFS = "https://www.dcb.bank.in/api/dcb/assets/2026-02/KFS-for-DCB-Payless-Credit-Card.pdf"
for tier, fee, waiver in [("Platinum", 350, "₹50,000 eligible annual spend"), ("Select", 1000, "₹2,00,000 eligible annual spend")]:
    add("DCB Bank", "DCB PayLess " + tier + " Credit Card", DCB + "dcb-payless-" + tier.lower() + "-card",
        fee, 0, "Fixed-deposit-backed RuPay credit with eligible card privileges", "secured credit-building upi",
        "RuPay " + tier, secured=True, evidence=DCB_KFS, waiver=waiver)
add("DCB Bank", "DCB Niyo Credit Card", DCB + "dcb-niyo-credit-card", 0, 0,
    "Fixed-deposit-backed Visa card with zero forex markup under issuer terms", "secured travel credit-building",
    "Visa", secured=True)
add("DCB Bank", "DCB ZET Credit Card", DCB + "dcb-zet-credit-card", 0, 0,
    "Fixed-deposit-backed RuPay card with eligible UPI payments", "secured upi credit-building", "RuPay Select",
    secured=True, evidence="https://www.dcb.bank.in/api/dcb/assets/2026-02/MITC-for-DCB-ZET-Credit-Card.pdf")
add("DCB Bank", "DCB novio Credit Card", DCB + "dcb-novio-credit-card", 0, 0,
    "Fixed-deposit-backed RuPay credit for eligible UPI payments", "secured upi credit-building", "RuPay",
    secured=True)

add("Jammu and Kashmir Bank", "J&K Bank Eminent Credit Card", JK, 1500, 0,
    "Travel privileges and accelerated rewards on eligible dining, travel and apparel spending", "travel lounge rewards",
    joining_note="No joining fee", waiver="₹3,00,000 eligible annual spend")
add("Jammu and Kashmir Bank", "J&K Bank Platinum Privilege Credit Card", JK, 0, 0,
    "Quarterly milestone vouchers and eligible domestic lounge access", "travel lounge rewards",
    eligibility="Only eligible government MOU employees can access this card.")
add("Jammu and Kashmir Bank", "J&K Bank Platinum Credit Card", JK, 500, 0,
    "Accelerated rewards on eligible online, pharmacy, department store and utility purchases", "online utilities rewards",
    joining_note="No joining fee", waiver="₹1,00,000 eligible annual spend")


CUB = "https://cityunionbank.bank.in/"
CUB_MITC = CUB + "ta-in/filemanager/Oct26/MITC_V6_English.pdf"
add("City Union Bank", "Dhi CUB Credit Card", CUB + "creditcard", 0, 0,
    "Rewards and card privileges on eligible purchases", "rewards",
    "Visa / Mastercard / RuPay", eligibility="Initially offered to eligible existing City Union Bank customers.",
    evidence=CUB + "filemanager/Jun26/DhiCard_MITC.pdf")
for team, path in [("CSK", "co-branded-creditcard"), ("SRH", "srh-bankingpartner")]:
    for tier, network, fee, waiver in [
        ("RuPay Platinum", "RuPay", 0, None),
        ("Mastercard Platinum", "Mastercard", 1000, "₹3,00,000 eligible annual spend"),
        ("Mastercard World", "Mastercard World", 4000, "₹5,00,000 eligible annual spend"),
    ]:
        add("City Union Bank", f"CUB {team} {tier} Credit Card", CUB + path, fee, 0,
            f"Rewards and {team} cricket co-brand benefits on eligible purchases", "rewards entertainment",
            network, evidence=CUB_MITC, waiver=waiver,
            joining_note="No joining fee; first year free" if fee else "No joining fee")
add("City Union Bank", "CUB Kavach Credit Card", CUB + "cub-kavach-terms-and-conditions", 0, 0,
    "Fixed-deposit-backed credit with eligible RuPay or Mastercard privileges", "secured credit-building",
    "RuPay / Mastercard", secured=True, evidence=CUB_MITC)
for tier, network, fee in [("Platinum", "RuPay / Mastercard", 0), ("RuPay Select", "RuPay Select", 999)]:
    add("City Union Bank", f"CUB SASTRA Alumni {tier} Credit Card", CUB + "creditcard", fee, fee,
        "Co-brand credit benefits for eligible SASTRA University alumni", "rewards",
        network, eligibility="For eligible SASTRA University alumni.", evidence=CUB_MITC,
        waiver="₹2,00,000 eligible annual spend" if fee else None)


PARTNERS = {
    "SUPERMONEY": "super.money", "IKEA Family": "IKEA", "Miles & More": "Miles & More",
    "IndianOil Easy": "IndianOil", "Flipkart Secured": "Flipkart", "Shoppers Stop": "Shoppers Stop",
    "Etihad Guest": "Etihad Guest", "KVB SBI": "Karur Vysya Bank", "PSB SBI": "Punjab and Sind Bank",
    "DMI Finance": "DMI Finance", "Paisabazaar": "Paisabazaar", "Movies and More": "BookMyShow",
    "Blockbuster": "BookMyShow", "PVR INOX": "PVR INOX", "Nainital Bank Renaissance": "Nainital Bank",
    "Ujjivan SFB": "Ujjivan Small Finance Bank", "DCB Niyo": "Niyo", "DCB ZET": "ZET",
    "DCB novio": "novio", "CUB CSK": "Chennai Super Kings", "CUB SRH": "Sunrisers Hyderabad",
    "CUB SASTRA": "SASTRA University",
}


def build(row):
    name = row["name"]
    reward = REWARDS.get(name)
    lounge = LOUNGES.get(name)
    benefit = reward[0] if reward else "Reward rates could not be confirmed in the issuer material reviewed."
    tags = [tag for tag in row["tags"] if tag != "lounge" or lounge]
    item = make_card((row["issuer"], row["name"], row["url"], row["annual"], row["first"],
                      benefit, tags, row["network"], row["secured"], row["eligibility"]))
    item["id"] = slug(row["issuer"]) + "-" + slug(row["name"].replace("+", " plus "))
    item["catalogBatch"] = BATCH
    item["verifiedOn"] = "2026-12-25"
    for partner_name, partner in PARTNERS.items():
        if partner_name in row["name"]:
            item["coBrandPartner"] = partner
            break
    if row["evidence"] and row["evidence"] != row["url"]:
        item["sourceUrls"].append(row["evidence"])
    if row["joining_note"]:
        item["joiningFee"] = row["joining_note"]
    elif row["first"] == row["annual"] and row["first"] > 0:
        item["joiningFee"] = f"₹{row['first']:,} + applicable taxes first-year membership fee"
    item["rewardLine"] = benefit
    item["tagline"] = ("Issuer earning terms available" if reward else "Reward terms awaiting confirmation")
    item["editorial"]["summary"] = (
        f"{name} is issued by {row['issuer']}. "
        + (f"Published earning terms include the following. {benefit} " if reward else
           "The issuer material reviewed did not establish a reward rate. ")
        + "Check the issuer's current fees, eligibility and exclusions before applying."
    )
    item["editorial"]["idealFor"][1] = "People who have checked the issuer's current benefits and eligibility."
    item["editorial"]["strengths"][1] = (
        "Published earning terms are linked in the card sources." if reward else
        "The issuer's product and fee information is linked in the card sources."
    )
    item["rewardCalculationNote"] = (
        "Issuer earning terms are listed above. The calculator cannot reliably model all caps, tiers and redemption rules for this card, so no reward estimate is shown."
        if reward else "Reward terms have not been confirmed for this card, so no reward estimate is shown."
    )
    if reward:
        item["verifiedRewardTerms"] = {"summary": reward[0], "source": reward[1], "verifiedOn": "2026-12-25"}
        item["sourceUrls"].append(reward[1])
        item["highlights"].append(reward[0])
    if lounge:
        item["verifiedLoungeTerms"] = lounge
        item["sourceUrls"].extend(lounge["sources"])
        item["loungeBenefits"] = [
            f"{mode.title()} lounge access · {lounge[mode]['visits']}"
            for mode in ("domestic", "international") if lounge[mode].get("visits")
        ]
        item["highlights"].extend(item["loungeBenefits"])
        item["highlights"].append(lounge["settlementNote"])
    if row["name"] == "Axis Bank SUPERMONEY RuPay Credit Card":
        item["sourceUrls"].append("https://www.axis.bank.in/docs/default-source/default-document-library/credit-cards/axis-bank-supermoney-rupay-credit-card.pdf")
        item["highlights"].extend([
            "3% cashback on eligible super.money UPI purchases. The cap depends on cashback earned on other eligible spends in the same statement cycle.",
            "1% cashback on other eligible UPI and non-UPI purchases.",
            "Transactions below ₹100 and excluded categories do not earn cashback.",
            "No joining or annual fee under the published terms.",
        ])
    if row["name"] == "DCB Niyo Credit Card":
        item["highlights"].append("The issuer lists zero forex markup; network exchange rates apply.")
    if row["waiver"]:
        waiver = row["waiver"]
        if re.match(r"^₹[\d,]+(?:\.\d+)? eligible annual spend\b", waiver):
            item["annualFee"] += f" (waived on {waiver})"
        else:
            item["annualFee"] += f" ({waiver})"
        item["highlights"].append(f"Annual fee waiver: {row['waiver']}; issuer exclusions apply.")
    if row["name"] == "HDFC Bank UPI RuPay Biz Credit Card":
        item["annualFee"] += " (published festive offer; confirm current pricing)"
    if row["eligibility"]:
        item["availabilityNote"] = row["eligibility"]
        if "confirm current" in row["eligibility"].lower():
            item["applicationsOpen"] = None
    if row["secured"]:
        item["highlights"].append("A qualifying fixed deposit is required as collateral.")
    if name in ("Etihad Guest SBI Card", "Etihad Guest SBI Premier Card"):
        note = "SBI Card discontinued this product. Existing cards were migrated to the Miles card programme by 31 March 2026."
        item.update(applicationsOpen=False, recommendationEligible=False, eligibilityNote=note, availabilityNote=note)
        item["sourceUrls"].append("https://www.sbicard.com/en/customer-notices.page")
        item["highlights"].append(note)
        item["editorial"]["summary"] = note
        item["editorial"]["verdict"] = "This historical card is unavailable for new applications."
        item["editorial"]["idealFor"] = ["Existing holders reviewing the migration notice."]
        item["editorial"]["strengths"] = ["The issuer provides a migration notice for existing holders."]
        item["editorial"]["tradeoffs"] = ["New applications are closed. Check the replacement card terms with SBI Card."]
    item["sourceUrls"] = list(dict.fromkeys(item["sourceUrls"]))
    return item


def main():
    cards = json.loads(CATALOG.read_text())
    cards = [c for c in cards if c.get("catalogBatch") != BATCH]
    additions = [build(row) for row in PRODUCTS]
    ids = {c["id"] for c in additions}
    if len(ids) != len(additions):
        raise ValueError("Duplicate IDs in batch")
    existing = {c["id"]: c for c in cards}
    for card_id in ids & existing.keys():
        if existing[card_id].get("catalogBatch") != BATCH:
            raise ValueError(f"Existing unrelated card ID: {card_id}")
    by_id = {c["id"]: c for c in additions}
    cards = [by_id.get(c["id"], c) for c in cards]
    cards.extend(c for c in additions if c["id"] not in existing)
    CATALOG.write_text(json.dumps(cards, ensure_ascii=False, indent=2) + "\n")
    print(f"Processed {len(additions)} products. Catalog contains {len(cards)} cards.")


if __name__ == "__main__":
    main()
