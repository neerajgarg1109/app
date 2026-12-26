"""Catalog and migration regression tests; integration uses a disposable local DB."""
import asyncio
import importlib
import hashlib
import json
import os
import re
import uuid
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from itertools import product
from pathlib import Path
from urllib.parse import urlparse

import httpx
import pytest
from motor.motor_asyncio import AsyncIOMotorClient

from cards_seed import CARDS, CATALOG_QUERY, DEMO_IDS, RECOMMENDABLE_QUERY, recommend_cards, seed_cards
from restricted_access import restricted_access

ROOT = Path(__file__).resolve().parents[2]


def database_client_for_tests(mongo_url):
    if os.environ.get("CARDIQ_TEST_IN_MEMORY", "false").lower() in {"1", "true", "yes"}:
        from mongomock_motor import AsyncMongoMockClient
        return AsyncMongoMockClient(), True
    return AsyncIOMotorClient(mongo_url, serverSelectionTimeoutMS=5000), False


def test_every_restricted_catalog_card_has_one_shared_access_classification():
    restricted = [card for card in CARDS if card.get("recommendationEligible") is False]
    assert restricted
    classifications = [restricted_access(card) for card in restricted]
    assert all(item and item["accessExplanation"] for item in classifications)
    assert {item["accessType"] for item in classifications} <= {"invite-only", "existing-relationship", "segment-restricted", "partner-channel", "issuer-discretion"}


def available_cards():
    return [c for c in CARDS if c.get("active") is not False
            and c.get("applicationsOpen") is not False
            and c.get("recommendationEligible") is not False]


def profile(**overrides):
    return dict(goal="travel", usage="flights", priority="lounge", fee="premium",
                spend="high", creditRoute="regular", **overrides)


def test_site_content_upgrade_replaces_legacy_match_copy_without_losing_links():
    server = importlib.import_module("server")
    legacy = {
        "footer_groups": [{
            "title": "Tools",
            "links": [
                {"label": "Find my card match", "url": "/"},
                {"label": "Annual value calculator", "url": "/calculator"},
            ],
        }],
        "featured_cards": [],
    }
    upgraded = server._upgrade_site_content(legacy)
    assert upgraded["schema_version"] == server.SITE_CONTENT_VERSION
    assert upgraded["footer_groups"][0]["links"] == [
        {"label": "Find my best card", "url": "/"},
        {"label": "Annual value calculator", "url": "/calculator"},
        {"label": "Reward & Transfer Calculator", "url": "/reward-calculator"},
    ]
    assert server.DEFAULT_FOOTER_GROUPS[1]["links"][2] == {
        "label": "Reward & Transfer Calculator", "url": "/reward-calculator"
    }


def test_public_card_uses_only_live_partner_links_and_hides_campaign_metadata():
    server = importlib.import_module("server")
    official_url = "https://issuer.example/card"
    partner_url = "https://partner.example/apply"
    card = {
        "id": "partner-link-test",
        "applyUrl": official_url,
        "applyUrlOverride": partner_url,
        "applyPartner": "Example Partner",
        "applyCampaignId": "launch-2026",
        "applyTrackingId": "cardiq-card-page",
        "expectedPayout": 1250,
        "applyLinkUpdatedAt": datetime.now(timezone.utc),
    }

    live = server._card_for_client(dict(card, applyLinkStatus="live"))
    assert live["applyUrl"] == partner_url
    assert live["officialApplyUrl"] == official_url
    assert live["applicationLinkType"] == "partner"
    assert live["affiliateDisclosureRequired"] is True
    assert not ({"applyPartner", "applyCampaignId", "applyTrackingId", "expectedPayout", "applyLinkUpdatedAt"} & live.keys())

    for status in ("testing", "paused"):
        public = server._card_for_client(dict(card, applyLinkStatus=status))
        assert public["applyUrl"] == official_url
        assert public["applicationLinkType"] == "official"
        assert public["affiliateDisclosureRequired"] is False


def test_partner_link_configuration_validates_state_and_commercial_metadata():
    server = importlib.import_module("server")
    with pytest.raises(server.HTTPException, match="status must be testing, live or paused"):
        server._apply_link_update(server.ApplyLinkIn(apply_url="https://partner.example/apply", status="draft"))
    with pytest.raises(server.HTTPException, match="Partner name is required"):
        server._apply_link_update(server.ApplyLinkIn(apply_url="https://partner.example/apply", status="live"))
    with pytest.raises(server.HTTPException, match="Expected payout cannot be negative"):
        server._apply_link_update(server.ApplyLinkIn(
            apply_url="https://partner.example/apply", partner_name="Network", status="live", expected_payout=-1,
        ))

    testing = server._apply_link_update(server.ApplyLinkIn(
        apply_url=" https://partner.example/apply ", campaign_id=" launch ", tracking_id=" result ",
        status="testing", expected_payout=750,
    ))["$set"]
    assert testing["applyUrlOverride"] == "https://partner.example/apply"
    assert testing["applyPartner"] is None
    assert testing["applyCampaignId"] == "launch"
    assert testing["applyTrackingId"] == "result"
    assert testing["applyLinkStatus"] == "testing"
    assert testing["expectedPayout"] == 750
    assert testing["applyLinkUpdatedAt"].tzinfo is not None

    reset = server._apply_link_update(server.ApplyLinkIn(apply_url=None))
    assert set(reset["$unset"]) == {
        "applyUrlOverride", "applyPartner", "applyCampaignId", "applyTrackingId",
        "applyLinkStatus", "expectedPayout", "applyLinkUpdatedAt",
    }


def test_saved_results_refresh_changed_card_facts_and_value_estimates(monkeypatch):
    server = importlib.import_module("server")
    original = deepcopy(CARDS[0])
    changed = deepcopy(original)
    changed.update({
        "name": f"{original['name']} Updated", "annualFee": "₹9,999 + GST",
        "annualFeeAmount": 9999, "rewardLine": "Updated rewards proposition",
    })

    class Cursor:
        async def to_list(self, _limit):
            return [changed]

    class CardsCollection:
        def find(self, *_args, **_kwargs):
            return Cursor()

    class FakeDb:
        cards = CardsCollection()

    monkeypatch.setattr(server, "db", FakeDb())
    prior = recommend_cards(profile(), [original])[0]
    refreshed = asyncio.run(server.scored_result({"answers": profile(), "scored": [prior]}))[0]
    assert refreshed["card"]["name"].endswith(" Updated")
    assert refreshed["card"]["annualFeeAmount"] == 9999
    assert refreshed["card"]["rewardLine"] == "Updated rewards proposition"
    assert refreshed["valueEstimate"] != prior["valueEstimate"]


def test_saved_results_drop_newly_unavailable_cards_when_an_alternative_exists(monkeypatch):
    server = importlib.import_module("server")
    unavailable = deepcopy(CARDS[0])
    unavailable["applicationsOpen"] = False
    alternative = next(deepcopy(card) for card in CARDS[1:] if card.get("applicationsOpen") is not False and card.get("recommendationEligible") is not False)

    class Cursor:
        async def to_list(self, _limit):
            return [unavailable, alternative]

    class CardsCollection:
        def find(self, *_args, **_kwargs):
            return Cursor()

    class FakeDb:
        cards = CardsCollection()

    monkeypatch.setattr(server, "db", FakeDb())
    snapshots = recommend_cards(profile(), [CARDS[0], alternative], include_unavailable=True)
    refreshed = asyncio.run(server.scored_result({"answers": profile(), "scored": snapshots}))
    assert refreshed
    assert unavailable["id"] not in {item["card"]["id"] for item in refreshed}


def test_catalog_has_sourced_unique_real_cards():
    assert CARDS and len(CARDS) == len({c["id"] for c in CARDS})
    card_ids = {card["id"] for card in CARDS}
    for card in CARDS:
        assert card["id"] not in DEMO_IDS
        assert card["feeType"] in {"free", "worth", "premium"}
        assert card["minSpend"] in {"low", "mid", "high", "vhigh"}
        assert card["creditReq"] in {"new", "fair", "good", "excellent"}
        assert len(card["palette"]) == 2 and card["accent"].startswith("#")
        assert card["annualFeeAmount"] >= 0 and card["joiningFeeAmount"] >= 0
        assert card["highlights"] and card["rewardLine"] and card["verifiedOn"]
        if card.get("recommendationEligible") is False:
            assert card["eligibilityNote"] and card["applicationsOpen"] in (True, None, False)
            if card["applicationsOpen"] is False:
                assert "discontinued" in card["eligibilityNote"].lower()
            if card["applicationsOpen"] is None:
                assert "confirm current" in card["eligibilityNote"].lower()
        assert card["ratingBasis"] and 0 <= card["rating"] <= 5
        editorial = card.get("editorial") or {}
        assert editorial.get("summary") and editorial.get("verdict")
        assert editorial.get("idealFor") and editorial.get("strengths") and editorial.get("tradeoffs")
        assert all(set(item) == {"id", "name", "reason"} and item["id"] in card_ids and item["id"] != card["id"] for item in editorial.get("alternatives", []))
        assert not re.search(r"guaranteed|approval odds|will be approved", json.dumps(editorial), re.I)
        assert card["applyUrl"] in card["sourceUrls"]
        for source in card["sourceUrls"]:
            parsed = urlparse(source)
            assert parsed.scheme == "https" and parsed.hostname
            assert parsed.hostname not in {"example.com", "www.example.com"}
            assert parsed.username is None


def test_jupiter_edge_variants_keep_distinct_network_facts_and_artwork():
    cards = {card['id']: card for card in CARDS}
    rupay = cards['csb-jupiter-edge-rupay']
    mastercard = cards['csb-jupiter-edge-plus-mastercard']
    assert rupay['network'] == 'RuPay' and 'original Edge' in rupay['highlights'][0]
    assert mastercard['network'] == 'Mastercard'
    assert '₹999' in mastercard['joiningFee'] and mastercard['annualFeeAmount'] == 0
    assert 'zero forex' in mastercard['highlights'][1].lower()
    assert rupay['imageUrl'] != mastercard['imageUrl']
    assert rupay['imageSourceUrl'].endswith('rupay-switch-cvp.lottie')
    assert 'mc-card.webp' in mastercard['imageSourceUrl']
    provenance = {item['id']: item for item in json.loads((ROOT / 'docs/catalog-artwork-sources.json').read_text())}
    for card in (rupay, mastercard):
        item = provenance[card['id']]
        asset = ROOT / 'frontend/public' / card['imageUrl'].lstrip('/')
        assert asset.is_file()
        assert hashlib.sha256(asset.read_bytes()).hexdigest() == item['sha256']


def test_card_fact_edits_require_editorial_confirmation():
    server = importlib.import_module("server")
    existing = deepcopy(CARDS[0])
    payload = {key: value for key, value in existing.items() if key in server.AdminCardIn.model_fields}
    payload["rewardLine"] = "A materially changed rewards proposition"
    with pytest.raises(server.HTTPException, match="Review the editorial"):
        server._admin_card_doc(server.AdminCardIn(**payload), existing["id"], existing)
    payload["editorialReviewed"] = True
    updated = server._admin_card_doc(server.AdminCardIn(**payload), existing["id"], existing)
    assert updated["rewardLine"] == "A materially changed rewards proposition"


def test_scoring_excludes_paused_and_archived_cards():
    archived = dict(CARDS[0], id="archived-test", active=False)
    scored = recommend_cards(profile(), CARDS + [archived])
    assert len(scored) == len(available_cards())
    assert all(s["card"]["applicationsOpen"] and s["card"]["active"] for s in scored)
    assert all(35 <= s["confidence"] <= 99 for s in scored)
    assert [s["score"] for s in scored] == sorted([s["score"] for s in scored], reverse=True)


def test_every_valid_quiz_combination_returns_a_recommendation():
    choices = {
        "goal": ("travel", "shopping", "fuel", "cashback"),
        "spend": ("low", "mid", "high", "vhigh"),
        "fee": ("free", "worth", "premium"),
        "usage": ("online", "dining", "fuel", "flights"),
        "priority": ("lounge", "rewards", "forex", "cashback"),
        "creditRoute": ("regular", "secured", "either"),
    }
    keys = tuple(choices)
    for values in product(*(choices[key] for key in keys)):
        answers = dict(zip(keys, values))
        assert recommend_cards(answers, CARDS), answers


def test_international_travel_reason_does_not_invent_low_forex():
    atlas = next(c for c in CARDS if c["id"] == "axis-axis-bank-atlas-credit-card")
    # Historical/shared results can still contain the retired international answer.
    reasons = recommend_cards(profile(international="often"), [atlas])[0]["reasons"]
    assert "Travel rewards suit your overseas purchases" in reasons
    assert not any("forex" in reason.lower() for reason in reasons)


def test_secured_options_and_free_fee_profiles():
    answers = profile()
    answers.update(creditRoute="secured", fee="free", priority="forex", usage="online", spend="low")
    top = recommend_cards(answers, CARDS)[0]["card"]
    assert top["secured"] and top["creditReq"] == "new"
    assert top["feeType"] == "free"
    assert any("fixed deposit" in h.lower() for h in top["highlights"])


def test_migration_and_api_round_trip(monkeypatch):
    async def run():
        mongo_url = os.environ.get("CARDIQ_TEST_MONGO_URL", "mongodb://127.0.0.1:27017")
        client, in_memory = database_client_for_tests(mongo_url)
        if not in_memory:
            await client.admin.command("ping")
        name = "cardiq_catalog_test_" + uuid.uuid4().hex
        database = client[name]
        monkeypatch.setenv("MONGO_URL", mongo_url)
        monkeypatch.setenv("DB_NAME", name)
        server = importlib.import_module("server")
        monkeypatch.setattr(server, "db", database)
        monkeypatch.setattr(server, "ADMIN_TOKEN", uuid.uuid4().hex)
        monkeypatch.setattr(server, "ADMIN_VIEWER_TOKEN", "viewer-token")
        monkeypatch.setattr(server, "ADMIN_EDITOR_TOKEN", "editor-token")
        monkeypatch.setattr(server, "ADMIN_PUBLISHER_TOKEN", "publisher-token")
        sent_emails = []
        async def fake_send_email(**message):
            server._assert_safe_email(message["subject"], message["html"])
            sent_emails.append(message)
            return "test-email-id"
        monkeypatch.setattr(server, "send_email", fake_send_email)
        try:
            demo = dict(deepcopy(CARDS[0]), id=DEMO_IDS[0], name="Historical demo", active=True)
            await database.cards.insert_one(dict(demo))
            await seed_cards(database)
            await seed_cards(database)
            assert await database.cards.count_documents(CATALOG_QUERY) == len(CARDS)
            assert await database.cards.count_documents({}) == len(CARDS) + 1
            assert (await database.cards.find_one({"id": demo["id"]}))["active"] is False
            # Seed must preserve user-created records rather than deleting everything else.
            custom = dict(deepcopy(CARDS[0]), id="user-card")
            await database.cards.insert_one(custom)
            await seed_cards(database)
            assert (await database.cards.find_one({"id": "user-card"}))["active"] is True
            await database.cards.delete_one({"id": "user-card"})
            transport = httpx.ASGITransport(app=server.app)
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as api:
                headers = {"X-Admin-Token": server.ADMIN_TOKEN}
                viewer_headers = {"X-Admin-Token": "viewer-token"}
                editor_headers = {"X-Admin-Token": "editor-token"}
                publisher_headers = {"X-Admin-Token": "publisher-token"}
                assert (await api.get("/api/")).json() == {"message": "FindMyBest.cards API"}
                assert (await api.get("/api/admin/cards")).status_code == 401
                assert (await api.get("/api/admin/cards", headers=viewer_headers)).status_code == 200
                admin_catalog = await api.get("/api/admin/cards", headers=headers)
                assert admin_catalog.status_code == 200 and len(admin_catalog.json()["cards"]) == len(CARDS)
                calculator = await api.post("/api/tools/value-calculator", json={
                    "online": 30000, "dining": 8000, "travel": 12000, "fuel": 5000,
                    "utilities": 6000, "international": 2000, "other": 10000, "lounge_visits": 4,
                    "fee_preference": "worth",
                })
                assert calculator.status_code == 200
                calculation = calculator.json()
                assert calculation["monthlySpend"] == 73000 and calculation["annualSpend"] == 876000
                assert len(calculation["results"]) == 10
                assert all(item["valueEstimate"]["isPersonalized"] for item in calculation["results"])
                assert (await api.post("/api/tools/value-calculator", json={})).status_code == 422
                assert (await api.post("/api/tools/value-calculator", json={"online": -1})).status_code == 422
                wallet = await api.post("/api/tools/purchase-optimizer", json={"card_ids": [CARDS[0]["id"], CARDS[1]["id"]], "category": "online", "amount": 12000})
                assert wallet.status_code == 200 and len(wallet.json()["results"]) == 2
                assert wallet.json()["results"][0]["economicsQuality"] in {"limited", "medium", "high"}
                assert (await api.post("/api/tools/purchase-optimizer", json={"card_ids": [], "category": "online", "amount": 100})).status_code == 422
                rewards = await api.post("/api/tools/reward-calculator", json={
                    "card_ids": ["sbi-prime"], "category": "dining", "amount": 10000,
                    "redemption_preference": "transfer_partner",
                })
                assert rewards.status_code == 200
                reward = rewards.json()["results"][0]
                assert reward["points_earned"] == 1000
                assert reward["valuations"] == {"transfer_partner": 800.0, "voucher": 400.0, "statement_credit": 250.0}
                assert reward["effective_value_inr"] == 800.0
                assert server._documented_reward_rate(
                    "2 points per ₹100 domestic and 4 per ₹100 international eligible spend", "international"
                ) is None
                unavailable = await api.post("/api/tools/reward-calculator", json={
                    "card_ids": [CARDS[0]["id"]], "category": "shopping", "amount": 1000,
                })
                assert unavailable.status_code == 200
                assert unavailable.json()["results"][0]["effective_value_inr"] is None
                conditional = await api.post("/api/tools/reward-calculator", json={
                    "card_ids": ["axis-bank-axis-bank-supermoney-rupay-credit-card"], "category": "upi", "amount": 1000,
                })
                assert conditional.status_code == 200
                assert conditional.json()["results"][0]["effective_value_inr"] is None
                assert "cap" in conditional.json()["results"][0]["rationale"]
                assert (await api.post("/api/tools/reward-calculator", json={"card_ids": [], "category": "dining", "amount": 100})).status_code == 422
                assert (await api.post("/api/tools/reward-calculator", json={"card_ids": ["sbi-prime"], "category": "dining", "amount": 0})).status_code == 422
                assert (await api.post("/api/tools/reward-calculator", json={"card_ids": ["missing-card"], "category": "dining", "amount": 100})).status_code == 404
                managed_payload = {
                    "name": "Admin Test Card", "issuer": "Test Bank", "variants": ["Visa", "RuPay"],
                    "network": "Visa", "rewardLine": "Test rewards", "applyUrl": "https://bank.example.org/card",
                    "rewardCurrency": "Test Points", "rewardRedemption": "One point is worth ₹0.50.",
                    "welcomeBenefits": ["1,000 points after eligible first spend"],
                    "milestoneBenefits": ["Voucher on ₹1 lakh annual spend"],
                    "loungeBenefits": ["Two domestic visits each quarter"],
                    "exclusions": ["No rewards on rent"], "forexMarkup": "2% + GST",
                    "fuelBenefits": "1% surcharge waiver", "eligibilityNote": "Issuer approval applies.",
                    "sourceUrls": ["https://bank.example.org/card/terms"],
                }
                created_card = await api.post("/api/admin/cards", json=managed_payload, headers=headers)
                assert created_card.status_code == 201 and created_card.json()["variants"] == ["Visa", "RuPay"]
                assert created_card.json()["welcomeBenefits"] == managed_payload["welcomeBenefits"]
                assert "https://bank.example.org/card/terms" in created_card.json()["sourceUrls"]
                assert (await api.post("/api/admin/cards", json=managed_payload, headers=viewer_headers)).status_code == 403
                managed_id = created_card.json()["id"]
                managed_payload.update({"name": "Edited Admin Test Card", "variants": ["Mastercard"]})
                edited_card = await api.put(f"/api/admin/cards/{managed_id}", json=managed_payload, headers=headers)
                assert edited_card.status_code == 200 and edited_card.json()["name"] == "Edited Admin Test Card"
                assert (await api.post(f"/api/admin/cards/{managed_id}/publish", headers=editor_headers)).status_code == 403
                await seed_cards(database)
                assert (await database.cards.find_one({"id": managed_id}))["draft"]["name"] == "Edited Admin Test Card"
                published_card = await api.post(f"/api/admin/cards/{managed_id}/publish", headers=headers)
                assert published_card.status_code == 200 and published_card.json()["publication_status"] == "published"
                assert (await database.cards.find_one({"id": managed_id}))["name"] == "Edited Admin Test Card"
                managed_payload.update({"name": "Version Two Admin Card"})
                assert (await api.put(f"/api/admin/cards/{managed_id}", json=managed_payload, headers=editor_headers)).status_code == 200
                assert (await api.post(f"/api/admin/cards/{managed_id}/publish", headers=publisher_headers)).status_code == 200
                history = await api.get(f"/api/admin/cards/{managed_id}/history", headers=viewer_headers)
                assert history.status_code == 200 and len(history.json()["versions"]) == 1
                version_id = history.json()["versions"][0]["version_id"]
                rollback = await api.post(f"/api/admin/cards/{managed_id}/rollback/{version_id}", headers=publisher_headers)
                assert rollback.status_code == 200 and rollback.json()["has_draft"] is True
                assert (await api.delete(f"/api/admin/cards/{managed_id}/draft", headers=editor_headers)).status_code == 200
                assert (await api.post(f"/api/admin/cards/{managed_id}/archive", headers=publisher_headers)).json()["publication_status"] == "archived"
                assert (await api.post(f"/api/admin/cards/{managed_id}/restore", headers=publisher_headers)).json()["publication_status"] == "published"
                await database.cards.delete_one({"id": managed_id})
                discard = await api.post("/api/admin/cards", json={**managed_payload, "name": "Discard Me"}, headers=editor_headers)
                discard_id = discard.json()["id"]
                deleted = await api.delete(f"/api/admin/cards/{discard_id}/draft", headers=editor_headers)
                assert deleted.json() == {"deleted": True, "id": discard_id}
                assert (await api.get("/api/admin/cards-export", params={"format": "xml"}, headers=headers)).status_code == 422
                export_json = await api.get("/api/admin/cards-export", headers=viewer_headers)
                assert export_json.status_code == 200 and len(export_json.json()["cards"]) == len(CARDS)
                export_csv = await api.get("/api/admin/cards-export", params={"format": "csv"}, headers=viewer_headers)
                assert export_csv.status_code == 200 and export_csv.text.startswith("id,name,issuer")
                dry_import = await api.post("/api/admin/cards-import", params={"dry_run": "true"}, json=[managed_payload], headers=editor_headers)
                assert dry_import.json()["valid"] is True and dry_import.json()["cards"] == 1
                real_import = await api.post("/api/admin/cards-import", params={"dry_run": "false"}, json=[{**managed_payload, "name": "Imported Card"}], headers=editor_headers)
                assert real_import.json()["created"] == 1
                await database.cards.delete_one({"id": real_import.json()["ids"][0]})
                override_card = CARDS[0]
                invalid = await api.put(
                    f"/api/admin/cards/{override_card['id']}/apply-link",
                    json={"apply_url": "http://unsafe.example.com"}, headers=headers,
                )
                assert invalid.status_code == 422
                custom_apply_url = "https://partner.example.org/apply/cardiq"
                updated = await api.put(
                    f"/api/admin/cards/{override_card['id']}/apply-link",
                    json={"apply_url": custom_apply_url, "partner_name": "Partner Network", "campaign_id": "launch-1", "tracking_id": "track-1", "status": "live", "expected_payout": 1250}, headers=headers,
                )
                assert updated.status_code == 200
                assert updated.json()["effective_apply_url"] == custom_apply_url
                assert updated.json()["partner_name"] == "Partner Network"
                response = await api.get("/api/cards")
                assert response.status_code == 200 and len(response.json()) == len(CARDS)
                public_override = next(c for c in response.json() if c["id"] == override_card["id"])
                assert public_override["applyUrl"] == custom_apply_url
                assert public_override["officialApplyUrl"] == override_card["applyUrl"]
                assert public_override["applicationLinkType"] == "partner"
                assert public_override["affiliateDisclosureRequired"] is True
                restricted_ids = {c["id"] for c in CARDS if c.get("recommendationEligible") is False}
                assert restricted_ids <= {c["id"] for c in response.json()}
                summary_response = await api.get("/api/cards", params={"view": "summary"})
                assert summary_response.status_code == 200 and len(summary_response.json()) == len(CARDS)
                summary_card = next(c for c in summary_response.json() if c["id"] == override_card["id"])
                assert "sourceUrls" not in summary_card and "economicsProfile" not in summary_card
                assert set(summary_card["editorial"]) <= {"summary"}
                assert summary_card["applyUrl"] == custom_apply_url
                assert summary_card["applicationLinkType"] == "partner"
                assert (await api.get("/api/cards", params={"view": "invalid"})).status_code == 422
                restricted_response = await api.get("/api/restricted-cards")
                assert restricted_response.status_code == 200
                restricted_cards = restricted_response.json()["cards"]
                assert restricted_ids <= {c["id"] for c in restricted_cards}
                assert all(c["recommendationExcluded"] is True and c["accessExplanation"] for c in restricted_cards)
                assert {c["accessType"] for c in restricted_cards} <= {"invite-only", "existing-relationship", "segment-restricted", "partner-channel", "issuer-discretion"}
                ids = [CARDS[-1]["id"], CARDS[0]["id"]]
                response = await api.post("/api/cards/compare", json={"ids": ids})
                assert [c["id"] for c in response.json()] == ids
                assert (await api.post("/api/cards/compare", json={"ids": []})).status_code == 400
                assert (await api.get(f"/api/cards/{CARDS[0]['id']}")).status_code == 200
                assert (await api.get("/api/cards/missing-card")).status_code == 404
                assert (await api.post(f"/api/cards/{CARDS[0]['id']}/apply-click", json={"result_id": None})).status_code == 200
                assert await database.apply_events.count_documents({"card_id": CARDS[0]["id"]}) == 1
                click = await database.apply_events.find_one({"card_id": CARDS[0]["id"]})
                assert click["partner_name"] == "Partner Network" and click["campaign_id"] == "launch-1"
                reconciliation = await api.post("/api/admin/reconciliation-import", headers=publisher_headers, json=[{
                    "external_id": "partner-row-001", "status": "paid", "commission": 1250,
                    "card_id": CARDS[0]["id"], "campaign_id": "launch-1", "tracking_id": "track-1",
                }])
                assert reconciliation.json() == {"received": 1, "imported": 1, "matched": 1, "unmatched": 0}
                assert (await database.partner_conversions.find_one({"external_id": "partner-row-001"}))["click_event_id"] == click["event_id"]
                async def fake_destination_check(url):
                    healthy = url != custom_apply_url
                    return {"healthy": healthy, "status_code": 200 if healthy else 503, "final_url": url, "error": None}
                monkeypatch.setattr(server, "_check_destination", fake_destination_check)
                link_check = await api.post("/api/admin/check-apply-links", headers=publisher_headers)
                assert link_check.status_code == 200 and link_check.json()["auto_paused"] == 0
                link_check = await api.post("/api/admin/check-apply-links", headers=publisher_headers)
                assert link_check.json()["auto_paused"] == 1
                assert (await database.cards.find_one({"id": override_card["id"]}))["applyLinkStatus"] == "paused"
                link_health = await api.get("/api/admin/apply-link-health", headers=viewer_headers)
                assert link_health.status_code == 200 and link_health.json()["failed"] == 1
                assert (await api.post("/api/cards/missing-card/apply-click", json={})).status_code == 404
                assert (await api.post(f"/api/cards/{CARDS[0]['id']}/report", json={"issue": "too short"})).status_code == 422
                report = await api.post(f"/api/cards/{CARDS[0]['id']}/report", json={"issue": "The annual fee appears to have changed.", "email": "reporter@example.com"})
                assert report.status_code == 200 and await database.card_reports.count_documents({"card_id": CARDS[0]["id"]}) == 1
                assert (await api.post("/api/cards/missing-card/report", json={"issue": "This is a sufficiently long report."})).status_code == 404
                anonymous = await api.post("/api/quiz/submit", json={"answers": profile()})
                assert anonymous.status_code == 200
                anonymous_id = anonymous.json()["result_id"]
                owner_headers = {"X-Result-Owner-Token": anonymous.json()["owner_token"]}
                anonymous_doc = await database.quiz_results.find_one({"result_id": anonymous_id})
                assert anonymous_doc["lead_id"] is None
                assert (await api.post(f"/api/results/{anonymous_id}/lead", json={
                    "name": "Valid Name", "email": "valid@example.com", "phone": "9876543210", "contact_consent": True
                })).status_code == 403
                assert (await api.post(f"/api/results/{anonymous_id}/lead", headers={"X-Result-Owner-Token": "wrong"}, json={
                    "name": "Valid Name", "email": "valid@example.com", "phone": "9876543210", "contact_consent": True
                })).status_code == 403
                assert (await api.post(f"/api/results/{anonymous_id}/lead", headers=owner_headers, json={
                    "name": "asdf", "email": "valid@example.com", "phone": "9876543210"
                })).status_code == 422
                assert (await api.post(f"/api/results/{anonymous_id}/lead", headers=owner_headers, json={
                    "name": "Valid Name", "email": "not-an-email", "phone": "9876543210"
                })).status_code == 422
                assert (await api.post(f"/api/results/{anonymous_id}/lead", headers=owner_headers, json={
                    "name": "Valid Name", "email": "valid@example.com", "phone": "12345"
                })).status_code == 422
                attached = await api.post(f"/api/results/{anonymous_id}/lead", headers=owner_headers, json={
                    "name": "Optional contact", "email": "optional@example.com",
                    "phone": "+91 98765 43210", "contact_consent": True,
                })
                assert attached.status_code == 200
                anonymous_doc = await database.quiz_results.find_one({"result_id": anonymous_id})
                assert anonymous_doc["lead_id"]
                attached_lead = await database.leads.find_one({"lead_id": anonymous_doc["lead_id"]})
                assert attached_lead["contact_consent"] is True and attached_lead["consent_recorded_at"]
                assert attached_lead["phone"] == "+919876543210"
                assert (await api.post(f"/api/results/{anonymous_id}/email")).status_code == 403
                emailed = await api.post(f"/api/results/{anonymous_id}/email", headers=owner_headers)
                assert emailed.status_code == 200 and "sent_to" not in emailed.json() and "optional@example.com" not in emailed.text
                assert (await database.quiz_results.find_one({"result_id": anonymous_id}))["email_sent"] is True
                assert (await api.post("/api/results/missing/email", headers=owner_headers)).status_code == 404
                no_contact = await api.post("/api/quiz/submit", json={"answers": profile()})
                no_contact_headers = {"X-Result-Owner-Token": no_contact.json()["owner_token"]}
                assert (await api.post(f"/api/results/{no_contact.json()['result_id']}/email", headers=no_contact_headers)).status_code == 404
                response = await api.post("/api/quiz/submit", json={"answers": profile(),
                    "lead": {"name": "Catalog test", "email": "local-test@example.com"}})
                assert response.status_code == 200, response.text
                result = response.json()
                assert len(result["scored"]) == 3
                assert not restricted_ids & {s["card"]["id"] for s in result["scored"]}
                feedback = await api.post("/api/experience-feedback", json={
                    "rating": 4, "feedback": "Clear recommendation and useful trade-offs.",
                    "result_id": result["result_id"], "card_id": result["scored"][0]["card"]["id"],
                })
                assert feedback.status_code == 201
                stored_feedback = await database.experience_feedback.find_one({"result_id": result["result_id"]})
                assert stored_feedback["rating"] == 4 and stored_feedback["feedback"].startswith("Clear recommendation")
                assert (await api.post("/api/experience-feedback", json={"rating": 6})).status_code == 422
                assert (await api.post("/api/experience-feedback", json={"rating": 5, "feedback": "x" * 1501})).status_code == 422
                assert (await api.post("/api/experience-feedback", json={"rating": 5, "card_id": "missing"})).status_code == 404
                assert (await api.post("/api/card-alerts", json={"email": "alerts@example.com", "scope_type": "all", "alert_consent": False})).status_code == 422
                subscribed = await api.post("/api/card-alerts", json={"email": "alerts@example.com", "scope_type": "card", "scope_value": result["scored"][0]["card"]["id"], "alert_consent": True})
                assert subscribed.status_code == 201
                subscription = await database.card_alert_subscriptions.find_one({"email": "alerts@example.com"})
                assert subscription["marketing_consent"] is False and subscription["status"] == "active"
                unsubscribed = await api.post("/api/card-alerts/unsubscribe", json={"token": subscribed.json()["unsubscribeToken"]})
                assert unsubscribed.json() == {"status": "unsubscribed"}
                assert (await api.post("/api/card-alerts/unsubscribe", json={"token": subscribed.json()["unsubscribeToken"]})).status_code == 404
                await api.post("/api/card-alerts", json={"email": "alerts@example.com", "scope_type": "card", "scope_value": result["scored"][0]["card"]["id"], "alert_consent": True})
                alert_card = result["scored"][0]["card"]
                alert_send = await api.post("/api/admin/card-alerts/send", headers=publisher_headers, json={
                    "card_id": alert_card["id"], "title": "Annual fee terms updated",
                    "summary": "The issuer has published updated annual fee terms for this card.",
                    "source_url": alert_card["sourceUrls"][0], "idempotency_key": "fee-update-test-001",
                    "change_type": "fee-change", "effective_date": "2026-11-01",
                })
                assert alert_send.json()["sent"] == 1 and "#/alerts/unsubscribe?token=" in sent_emails[-1]["html"]
                duplicate_alert = await api.post("/api/admin/card-alerts/send", headers=publisher_headers, json={
                    "card_id": alert_card["id"], "title": "Annual fee terms updated",
                    "summary": "The issuer has published updated annual fee terms for this card.",
                    "source_url": alert_card["sourceUrls"][0], "idempotency_key": "fee-update-test-001",
                    "change_type": "fee-change", "effective_date": "2026-11-01",
                })
                assert duplicate_alert.json()["status"] == "already_sent"
                public_updates = await api.get("/api/card-updates")
                fee_change = next(item for item in public_updates.json()["updates"] if item["title"] == "Annual fee terms updated")
                assert fee_change["change_type"] == "fee-change"
                assert "sent" not in fee_change
                scapia_launch = next(item for item in public_updates.json()["updates"] if item["card_id"] == "axis-scapia-axis-bank-credit-card")
                assert scapia_launch["change_type"] == "launch"
                assert scapia_launch["campaign_id"] == "catalogue-launch-axis-scapia-axis-bank-credit-card"
                assert scapia_launch["source_url"].startswith("https://")
                top_id = result["scored"][0]["card"]["id"]
                denied_followup = await api.post(f"/api/cards/{top_id}/review-followup", json={
                    "email": "holder@example.com", "result_id": result["result_id"], "review_consent": False,
                })
                assert denied_followup.status_code == 422
                followup = await api.post(f"/api/cards/{top_id}/review-followup", json={
                    "email": "Holder@Example.com", "result_id": result["result_id"], "review_consent": True,
                })
                assert followup.status_code == 200 and followup.json()["due_in_days"] == 75
                followup_doc = await database.review_followups.find_one({"email": "holder@example.com", "card_id": top_id})
                assert followup_doc["marketing_consent"] is False and followup_doc["review_consent"] is True
                review_token = "single-use-review-token"
                await database.review_followups.update_one({"followup_id": followup_doc["followup_id"]}, {"$set": {
                    "token_hash": hashlib.sha256(review_token.encode()).hexdigest(),
                    "token_expires_at": datetime.now(timezone.utc) + timedelta(days=1),
                }})
                invite = await api.get(f"/api/reviews/invite/{review_token}")
                assert invite.status_code == 200 and invite.json()["card"]["id"] == top_id
                review_payload = {"overall": 5, "rewards": 4, "redemption": 4, "service": 3,
                                  "app_experience": 4, "acceptance": 5, "current_holder": True,
                                  "comments": "Useful card after several months."}
                assert (await api.post(f"/api/reviews/invite/{review_token}", json={**review_payload, "current_holder": False})).status_code == 422
                submitted_review = await api.post(f"/api/reviews/invite/{review_token}", json=review_payload)
                assert submitted_review.status_code == 200
                assert (await api.post(f"/api/reviews/invite/{review_token}", json=review_payload)).status_code == 404
                pending_review = await database.cardholder_reviews.find_one({"followup_id": followup_doc["followup_id"]})
                admin_reviews = await api.get("/api/admin/card-reviews", headers=viewer_headers)
                assert any(item["review_id"] == pending_review["review_id"] for item in admin_reviews.json()["reviews"])
                assert (await api.put(f"/api/admin/card-reviews/{pending_review['review_id']}", json={"status": "approved"}, headers=editor_headers)).status_code == 403
                assert (await api.put(f"/api/admin/card-reviews/{pending_review['review_id']}", json={"status": "invalid"}, headers=publisher_headers)).status_code == 422
                assert (await api.put(f"/api/admin/card-reviews/{pending_review['review_id']}", json={"status": "approved"}, headers=publisher_headers)).status_code == 200
                # Public community ratings stay hidden until the minimum sample is reached.
                base_review = {key: 4 for key in ("overall", "rewards", "redemption", "service", "app_experience", "acceptance")}
                existing_approved = await database.cardholder_reviews.count_documents({"card_id": top_id, "status": "approved"})
                for index in range(existing_approved, 19):
                    await database.cardholder_reviews.insert_one({**base_review, "review_id": f"rating-{index}", "card_id": top_id, "status": "approved"})
                hidden_rating = await api.get(f"/api/cards/{top_id}/community-rating")
                assert hidden_rating.json() == {"published": False, "count": 19, "minimum": 20}
                await database.cardholder_reviews.insert_one({**base_review, "overall": 5, "review_id": "rating-20", "card_id": top_id, "status": "approved"})
                public_rating = await api.get(f"/api/cards/{top_id}/community-rating")
                assert public_rating.json()["published"] is True and public_rating.json()["count"] == 20
                # Due reminders create one-time review links and are never marketing subscriptions.
                await database.review_followups.insert_one({
                    "followup_id": "due-followup", "email": "due@example.com", "card_id": top_id,
                    "due_at": datetime.now(timezone.utc) - timedelta(days=1), "reminder_sent": False,
                    "review_submitted": False, "review_consent": True,
                })
                reminders = await api.post("/api/admin/send-review-reminders", headers=editor_headers)
                assert reminders.json() == {"due": 1, "sent": 1}
                reminder_email = next(message for message in sent_emails if message["to"] == "due@example.com")
                review_link = re.search(r'href="([^"]+)"', reminder_email["html"]).group(1)
                assert review_link.startswith(f"{server.PUBLIC_APP_URL}/#/review/")
                review_token = urlparse(review_link).fragment.removeprefix("/review/")
                assert (await api.get(f"/api/reviews/invite/{review_token}")).status_code == 200
                due_doc = await database.review_followups.find_one({"followup_id": "due-followup"})
                assert due_doc["reminder_sent"] is True and due_doc["token_hash"] and due_doc["token_expires_at"]
                # Current issuer facts must flow through previously shared results and later emails.
                top = result["scored"][0]["card"]
                await database.cards.update_one({"id": top["id"]}, {"$set": {"name": "Updated issuer name"}})
                saved = await api.get("/api/results/" + result["result_id"])
                saved_top = next(s["card"] for s in saved.json()["scored"] if s["card"]["id"] == top["id"])
                assert saved_top["name"] == "Updated issuer name"
                reset = await api.put(
                    f"/api/admin/cards/{override_card['id']}/apply-link",
                    json={"apply_url": None}, headers=headers,
                )
                assert reset.status_code == 200 and reset.json()["custom_apply_url"] is None
                refreshed_card = (await api.get(f"/api/cards/{override_card['id']}")).json()
                assert refreshed_card["applyUrl"] == override_card["applyUrl"]
                doc = await database.quiz_results.find_one({"result_id": result["result_id"]})
                assert next(s["card"] for s in await server.scored_result(doc) if s["card"]["id"] == top["id"])["name"] == "Updated issuer name"
                await database.quiz_results.insert_one({"result_id": "legacy", "answers": profile(), "scored_ids": [demo["id"]]})
                legacy = await api.get("/api/results/legacy")
                assert legacy.status_code == 200
                assert legacy.json()["scored"][0]["card"]["name"] == "Historical demo"
                assert (await api.get("/api/admin/leads")).status_code == 401
                preview = await api.post(f"/api/admin/cards/{CARDS[0]['id']}/recommendation-preview", json={"answers": profile()}, headers=viewer_headers)
                live_recommendable = await database.cards.count_documents(RECOMMENDABLE_QUERY)
                assert preview.status_code == 200 and preview.json()["total"] == live_recommendable
                assert (await api.post("/api/admin/cards/missing/recommendation-preview", json={"answers": profile()}, headers=viewer_headers)).status_code == 404
                status_created = await api.post("/api/status", json={"client_name": "integration-suite"})
                assert status_created.status_code == 200 and status_created.json()["client_name"] == "integration-suite"
                assert any(item["client_name"] == "integration-suite" for item in (await api.get("/api/status")).json())
                partial = await api.post("/api/quiz/partial", json={
                    "name": "Resume User", "email": "resume@example.com", "answers": {"goal": "travel"}, "step": 2, "reminder_consent": True,
                })
                assert partial.status_code == 200
                reminder_result = await api.post("/api/admin/send-reminders", headers=editor_headers)
                assert reminder_result.json()["reminders_sent"] == 1
                assert (await database.partial_sessions.find_one({"email": "resume@example.com"}))["reminder_sent"] is True
                # Catalog growth must not truncate legacy rankings or admin names
                # at the former 100-card cursor limit.
                await database.quiz_results.insert_one({"result_id": "expanded-legacy",
                    "answers": profile(), "scored_ids": [c["id"] for c in CARDS],
                    "recommended_card_id": CARDS[-1]["id"]})
                await database.leads.insert_one({"lead_id": "expanded-lead", "name": "Expanded catalog",
                    "email": "expanded@example.com", "result_id": "expanded-legacy"})
                expanded = await api.get("/api/results/expanded-legacy")
                assert len(expanded.json()["scored"]) == 3
                leads = (await api.get("/api/admin/leads", headers=headers)).json()["leads"]
                assert next(l for l in leads if l["result_id"] == "expanded-legacy")["recommended_card"] == CARDS[-1]["name"]
                for event in ("landing_view", "quiz_started", "result_viewed", "lead_submitted", "apply_clicked"):
                    tracked = await api.post("/api/product-events", json={
                        "event": event, "session_id": "anonymous-session-1234", "result_id": result["result_id"],
                    })
                    assert tracked.status_code == 202
                shared = await api.post("/api/product-events", json={
                    "event": "content_shared", "session_id": "anonymous-session-1234",
                    "card_id": CARDS[0]["id"], "channel": "whatsapp", "page_type": "card",
                })
                assert shared.status_code == 202
                assert await database.product_events.count_documents({
                    "event": "content_shared", "card_id": CARDS[0]["id"], "channel": "whatsapp",
                }) == 1
                assert (await api.post("/api/product-events", json={
                    "event": "content_shared", "session_id": "anonymous-session-1234",
                    "channel": "email", "page_type": "card",
                })).status_code == 422
                assert (await api.post("/api/product-events", json={
                    "event": "content_shared", "session_id": "anonymous-session-1234",
                    "card_id": "not a safe id", "channel": "copy", "page_type": "card",
                })).status_code == 422
                # Events are idempotent for one session/result combination.
                await api.post("/api/product-events", json={
                    "event": "landing_view", "session_id": "anonymous-session-1234", "result_id": result["result_id"],
                })
                assert await database.product_events.count_documents({"session_id": "anonymous-session-1234"}) == 6
                assert (await api.post("/api/product-events", json={
                    "event": "unknown", "session_id": "anonymous-session-1234",
                })).status_code == 422
                csv = await api.get("/api/admin/leads.csv", headers=headers)
                assert csv.status_code == 200 and CARDS[-1]["name"] in csv.text
                insights = await api.get("/api/admin/insights", headers=headers)
                assert insights.status_code == 200 and CARDS[-1]["name"] in insights.text
                assert insights.json()["funnel"] == {event: 1 for event in (
                    "landing_view", "quiz_started", "result_viewed", "lead_submitted", "apply_clicked"
                )}
                assert insights.json()["application_performance"]["partner_clicks"] == 1
                assert insights.json()["application_performance"]["confirmed_revenue"] == 1250
                assert insights.json()["application_performance"]["reconciliation_match_rate"] == 100
        finally:
            await client.drop_database(name)
            client.close()
    asyncio.run(run())


def test_hdfc_partner_sources_and_reward_currency():
    tata_neu = [c for c in CARDS if c["id"] in {"hdfc-tata-neu-infinity", "hdfc-tata-neu-plus"}]
    assert len(tata_neu) == 2
    assert {c["annualFeeAmount"] for c in tata_neu} == {499, 1499}
    for card in tata_neu:
        assert card["rewardCurrency"] == "NeuCoins"
        assert "cashback" not in card["bestFor"]
        assert card["verificationSourceType"] == "official_co_brand_partner"
        assert card["joiningFeeAmount"] == card["annualFeeAmount"]
        assert "limited-period" in card["joiningFee"]
        assert any("₹50,000" in line for line in card["highlights"])
        assert any(url.startswith("https://www.tataneu.com/") for url in card["sourceUrls"])
        assert urlparse(card["applyUrl"]).hostname == "www.hdfc.bank.in"


def test_restricted_cards_do_not_enter_general_quiz_but_history_is_resolvable():
    restricted = [c for c in CARDS if c.get("recommendationEligible") is False]
    assert restricted
    for goal in ("shopping", "cashback", "travel", "fuel"):
        answers = profile()
        answers.update(goal=goal, fee="free", spend="vhigh", creditRoute="regular")
        assert recommend_cards(answers, restricted) == []
        historic = recommend_cards(answers, restricted, include_unavailable=True)
        assert {s["card"]["id"] for s in historic} == {c["id"] for c in restricted}
    # Older catalog/custom records without the new flag remain recommendable.
    ordinary = dict(CARDS[0])
    ordinary.pop("recommendationEligible", None)
    assert recommend_cards(profile(), [ordinary])[0]["card"]["id"] == ordinary["id"]


def test_expansion_preserves_existing_92_and_adds_distinct_products():
    # Preserve the original products while allowing audited issuer-term refreshes.
    # The snapshot includes the Dec 20, 2026 verification pass for flagship rows.
    frozen = [
        {key: value for key, value in card.items() if key not in {"imageUrl", "imageSourceUrl", "editorial", "homepagePlacement", "applyUrlOverride", "applyLinkStatus", "applyPartner", "applyCampaignId"}}
        for card in CARDS[:92]
    ]
    encoded = json.dumps(frozen, sort_keys=True, ensure_ascii=False).encode()
    assert hashlib.sha256(encoded).hexdigest() == "db8922d03eb29835dbb9c869e9b9f454e228164463e2caf61651a614b5ffc6b4"
    batch = [c for c in CARDS if c.get("catalogBatch") == "expansion-100-2026-10-09"]
    assert len(batch) == 100
    # A '+' distinguishes actual Plus tiers and must survive name normalization.
    names = ["".join(ch for ch in c["name"].lower().replace("+", "plus") if ch.isalnum()) for c in CARDS]
    assert len(names) == len(set(names))
    official_hosts = {"www.sbicard.com", "www.rbl.bank.in", "www.idfcfirst.bank.in",
                      "www.icici.bank.in", "www.indusind.bank.in", "www.hsbc.bank.in", "www.kotak.bank.in"}
    assert all(urlparse(c["applyUrl"]).hostname in official_hosts for c in batch)


def test_hdfc_personal_expansion_is_current_and_distinct():
    batch = [c for c in CARDS if c.get("catalogBatch") == "expansion-hdfc-18-2026-10-11"]
    assert len(batch) == 18
    assert all(c["issuer"] == "HDFC Bank" and c["applicationsOpen"] for c in batch)
    assert all(urlparse(c["applyUrl"]).hostname == "www.hdfc.bank.in" for c in batch)
    assert not any("business" in c["name"].lower() for c in batch)


def test_four_bank_personal_expansion_is_sourced_and_excludes_business_cards():
    batch = [c for c in CARDS if c.get("catalogBatch") == "expansion-pnb-bob-idbi-yes-34-2026-10-11"]
    assert len(batch) == 34
    assert {c["issuer"] for c in batch} == {"Punjab National Bank", "BOBCARD", "IDBI Bank", "YES BANK"}
    assert all(c["applicationsOpen"] and c["sourceUrls"] for c in batch)
    assert not any(any(word in c["name"].lower() for word in ("business", "corporate", "enterprise", "svanidhi")) for c in batch)
    expected_hosts = {"creditcard.pnb.bank.in", "www.bobcard.co.in", "www.idbibank.in", "www.yesbank.in"}
    assert all(urlparse(c["applyUrl"]).hostname in expected_hosts for c in batch)


def test_fintech_cobrand_expansion_names_the_regulated_issuer():
    batch = [c for c in CARDS if c.get("catalogBatch") == "expansion-fintech-cobrand-10-2026-10-11"]
    assert len(batch) == 10
    assert all(c.get("coBrandPartner") and c["issuer"] != c["coBrandPartner"] for c in batch)
    assert {c["coBrandPartner"] for c in batch} == {"Kredit.Pe", "SalarySe", "Zaggle", "OneCard", "Scapia", "Paisabazaar", "super.money"}
    assert all(c["applicationsOpen"] and c["active"] for c in batch)
    assert not any(any(term in c["name"].lower() for term in ("corporate", "prepaid", "business")) for c in batch)


def test_kotak_personal_expansion_is_current_sourced_and_uses_verified_artwork():
    batch = [c for c in CARDS if c.get("catalogBatch") == "kotak-official-2026-10-17"]
    assert len(batch) == 7
    assert all(c["issuer"] == "Kotak Mahindra Bank" and c["applicationsOpen"] for c in batch)
    assert all(urlparse(c["applyUrl"]).hostname == "www.kotak.bank.in" for c in batch)
    assert not any(any(term in c["name"].lower() for term in ("business", "corporate")) for c in batch)
    artwork = [c for c in batch if c.get("imageUrl")]
    assert len(artwork) == 6
    assert all(c["imageSourceUrl"].startswith("https://www.kotak.bank.in/") for c in artwork)


def test_new_fee_and_currency_edge_cases():
    by_id = {c["id"]: c for c in CARDS}
    unnati = by_id["sbi-sbi-card-unnati"]
    assert unnati["secured"] and unnati["joiningFeeAmount"] == 0
    assert unnati["annualFeeAmount"] == 499 and unnati["feeType"] != "free"
    assert "year five" in unnati["annualFee"]
    cookies = by_id["rbl-cookies"]
    assert cookies["annualFeeAmount"] == 1200 and "per month" in cookies["annualFee"]
    cred = by_id["indusind-CRED-IndusInd-Bank-ruPay-credit-card"]
    assert cred["rewardCurrency"] == "CRED Reward Points" and "cashback" not in cred["bestFor"]
    assert any("₹0.50" in h for h in cred["highlights"])
    for suffix in ("plus", "infinity"):
        neu = by_id[f"sbi-tata-neu-{suffix}-sbi-card"]
        assert neu["rewardCurrency"] == "NeuCoins" and "cashback" not in neu["bestFor"]
