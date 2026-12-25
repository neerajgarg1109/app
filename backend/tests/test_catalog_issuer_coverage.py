"""Regression checks for the December issuer-directory review."""
import json
from pathlib import Path
from urllib.parse import urlparse

from cards_seed import _advertised_lounge_visits, _fee_waiver_threshold, recommend_cards

ROOT = Path(__file__).resolve().parents[2]
CARDS = json.loads((ROOT / "backend/cards_catalog.json").read_text())
BATCH = [c for c in CARDS if c.get("catalogBatch") == "issuer-coverage-2026-12-25"]


def test_reviewed_products_are_distinct_and_sourced():
    assert len(BATCH) == 76
    assert len({c["id"] for c in CARDS}) == len(CARDS)
    assert {c["issuer"] for c in BATCH} == {
        "Axis Bank", "HDFC Bank", "SBI Card", "RBL Bank", "IDFC FIRST Bank",
        "Kotak Mahindra Bank", "BOBCARD", "DCB Bank", "Jammu and Kashmir Bank", "City Union Bank",
    }
    for card in BATCH:
        assert card["applyUrl"] in card["sourceUrls"]
        assert all(urlparse(url).scheme == "https" for url in card["sourceUrls"])
        assert card["annualFeeAmount"] >= 0 and card["joiningFeeAmount"] >= 0
        assert card["verifiedOn"] == "2026-12-25"
        assert card["editorial"]["summary"] and card["highlights"]


def test_reviewed_variants_and_exclusions():
    by_name = {c["name"]: c for c in CARDS}
    supermoney = by_name["Axis Bank SUPERMONEY RuPay Credit Card"]
    assert supermoney["annualFeeAmount"] == supermoney["joiningFeeAmount"] == 0
    assert any("super.money" in h for h in supermoney["highlights"])
    assert by_name["DCB Niyo Credit Card"]["secured"]
    assert by_name["CUB Kavach Credit Card"]["secured"]
    assert by_name["CUB CSK Mastercard World Credit Card"]["annualFeeAmount"] == 4000
    assert by_name["CUB CSK Mastercard World Credit Card"]["joiningFeeAmount"] == 0
    assert by_name["RBL Bank Lumière Metal Credit Card"]["recommendationEligible"] is False
    assert "Axis Bank AURA Credit Card" not in by_name
    assert "SBI Card ELITE Advantage" not in by_name
    assert "RBL Bank Popcorn Credit Card" not in by_name


def test_generated_landing_counts_match_catalog():
    stats = json.loads((ROOT / "frontend/src/data/catalogStats.json").read_text())
    assert stats == {"cards": len(CARDS), "issuers": len({c["issuer"] for c in CARDS})}


def test_new_waivers_and_restricted_access_flow_to_recommendations():
    by_name = {c["name"]: c for c in BATCH}
    assert _fee_waiver_threshold(by_name["Axis Bank Cashback Credit Card"]) == 400000
    assert _fee_waiver_threshold(by_name["Axis Bank Reserve Credit Card"]) == 3500000
    assert _fee_waiver_threshold(by_name["Axis Bank Pride Platinum Credit Card"]) is None
    assert _fee_waiver_threshold(by_name["Indian Navy Varunah BOBCARD"]) is None
    for name in ("Axis Bank OLYMPUS Credit Card", "IndianOil Easy Axis Bank Credit Card", "Flipkart Secured Axis Bank Credit Card"):
        assert by_name[name]["applicationsOpen"] is None
    results = recommend_cards({"goal": "travel", "loungeVisits": "20", "monthlySpend": "50000"}, BATCH)
    assert all(r["card"]["recommendationEligible"] for r in results)
    assert all(result["valueEstimate"] is None for result in results)


def test_new_terms_are_sourced_and_unknowns_are_not_estimated():
    for card in BATCH:
        assert card["rewardCalculationNote"]
        reward = card.get("verifiedRewardTerms")
        if reward:
            assert reward["source"] in card["sourceUrls"]
            assert reward["summary"] == card["rewardLine"]
        else:
            assert "could not be confirmed" in card["rewardLine"]
        lounge = card.get("verifiedLoungeTerms")
        if lounge:
            assert all(source in card["sourceUrls"] for source in lounge["sources"])
            assert card["loungeBenefits"]
        else:
            assert not card.get("loungeBenefits")
            assert "lounge" not in card["bestFor"]
    discontinued = [c for c in BATCH if c["name"] in ("Etihad Guest SBI Card", "Etihad Guest SBI Premier Card")]
    assert len(discontinued) == 2
    assert all(c["applicationsOpen"] is False and c["recommendationEligible"] is False for c in discontinued)


def test_lounge_counts_do_not_treat_spend_thresholds_as_visits():
    assert _advertised_lounge_visits({"highlights": ["Lounge access requires ₹10,000 spend in the previous 3 months."]}) == 0
    assert _advertised_lounge_visits({"highlights": ["2 domestic lounge visits per quarter require ₹50,000 spend."]}) == 8
    assert _advertised_lounge_visits({"highlights": ["Up to 8 domestic lounge visits yearly, maximum 2 per quarter."]}) == 8
    assert _advertised_lounge_visits({"highlights": ["Four domestic and four international lounge visits per quarter."]}) == 16


def test_new_partner_and_conditional_reward_metadata():
    by_name = {c["name"]: c for c in BATCH}
    assert by_name["Axis Bank SUPERMONEY RuPay Credit Card"]["coBrandPartner"] == "super.money"
    assert by_name["DCB Niyo Credit Card"]["coBrandPartner"] == "Niyo"
    assert by_name["Axis Bank SUPERMONEY RuPay Credit Card"]["rewardCalculationNote"]
