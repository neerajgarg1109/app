#!/usr/bin/env python3
"""Regression checks for FindMyBest.cards's generated, indexable catalogue pages."""
import csv
import json
import html
from datetime import date
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
import re
import sys
from threading import Thread
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlparse
from urllib.request import HTTPRedirectHandler, build_opener
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from restricted_access import restricted_access
from financial_copy import fee_copy
from comparison_engine import YEAR as COMPARISON_SEO_YEAR, valid_comparison_route
BUILD = Path(os.environ.get("CARDIQ_BUILD_DIR", ROOT / "frontend" / "build"))
MANIFEST = json.loads((BUILD / "catalog-manifest.json").read_text())
CARD_IDS = MANIFEST["card_ids"]
NOINDEX_URLS = set(MANIFEST.get("noindex_urls") or [])
CARDS_BY_ID = {card["id"]: card for card in json.loads((ROOT / "backend" / "cards_catalog.json").read_text())}
ALL_CARD_IDS = [cid for cid, card in CARDS_BY_ID.items() if card.get("active", True)]
ORIGIN = os.environ.get("CARDIQ_PUBLIC_ORIGIN", MANIFEST["origin"]).rstrip("/")


class Document(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.title = ""
        self.in_title = False
        self.in_link = False
        self.meta = {}
        self.canonicals = []
        self.descriptions = []
        self.robots = []
        self.h1 = []
        self.in_h1 = False
        self.links = []
        self.link_texts = []
        self.refresh_targets = []
        self.visible_text = []
        self.jsonld_text = []
        self.in_script = False
        self.in_style = False
        self.in_jsonld = False
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "title":
            self.in_title = True
        if tag == "script":
            self.in_script = True
            self.in_jsonld = attrs.get("type", "").lower() == "application/ld+json"
        if tag == "style":
            self.in_style = True
        if tag == "h1":
            self.in_h1 = True
        if tag == "meta" and attrs.get("name"):
            self.meta[attrs["name"]] = attrs.get("content", "")
            if attrs["name"].lower() == "description":
                self.descriptions.append(attrs.get("content", ""))
            if attrs["name"].lower() == "robots":
                self.robots.append(attrs.get("content", ""))
        if tag == "meta" and attrs.get("http-equiv", "").lower() == "refresh":
            self.refresh_targets.append(attrs.get("content", ""))
        if tag == "link" and attrs.get("rel") == "canonical":
            self.meta["canonical"] = attrs.get("href", "")
            self.canonicals.append(attrs.get("href", ""))
        if tag == "a" and attrs.get("href"):
            self.links.append(attrs["href"])
            self.link_texts.append("")
            self.in_link = True

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        if tag == "script":
            self.in_script = False
            self.in_jsonld = False
        if tag == "style":
            self.in_style = False
        if tag == "h1":
            self.in_h1 = False
        if tag == "a":
            self.in_link = False

    def handle_data(self, data):
        if not self.in_script and not self.in_style:
            self.visible_text.append(data)
        if self.in_jsonld:
            self.jsonld_text.append(data)
        if self.in_title:
            self.title += data
        if self.in_h1:
            self.h1.append(data)
        if self.in_link and self.link_texts:
            self.link_texts[-1] += data


def generated_pages():
    roots = [BUILD / "about", BUILD / "privacy", BUILD / "terms", BUILD / "cards", BUILD / "issuers", BUILD / "categories", BUILD / "catalog", BUILD / "methodology", BUILD / "quiz", BUILD / "calculator", BUILD / "reward-calculator", BUILD / "mcc-checker", BUILD / "wallet-picker", BUILD / "lounge-checker", BUILD / "alerts", BUILD / "help", BUILD / "compare", BUILD / "updates", BUILD / "lounges", BUILD / "restricted-cards", BUILD / "guides"]
    return [path for root in roots for path in root.rglob("index.html")] + [root / "index.html" for root in roots if (root / "index.html").exists()]


class StaticCatalogTests(unittest.TestCase):
    def test_route_only_react_components_are_split_out_of_initial_bundle(self):
        asset_manifest_path = BUILD / "asset-manifest.json"
        self.assertTrue(asset_manifest_path.is_file(), "Production frontend build manifest is missing")
        asset_manifest = json.loads(asset_manifest_path.read_text())
        entrypoint = next(
            (asset for asset in asset_manifest.get("entrypoints", []) if asset.endswith(".js")),
            None,
        )
        self.assertIsNotNone(entrypoint, "Production frontend JS entrypoint is missing")

        entrypoint_path = BUILD / entrypoint
        entrypoint_map = Path(f"{entrypoint_path}.map")
        self.assertTrue(entrypoint_map.is_file(), "Production entrypoint source map is missing")
        initial_sources = json.loads(entrypoint_map.read_text()).get("sources", [])
        chunk_maps = list((BUILD / "static" / "js").glob("*.chunk.js.map"))
        self.assertTrue(chunk_maps, "Expected route-level JavaScript chunks in the production build")
        chunk_sources = [
            source
            for chunk_map in chunk_maps
            for source in json.loads(chunk_map.read_text()).get("sources", [])
        ]

        for component in (
            "Admin.jsx",
            "Result.jsx",
            "SharedResult.jsx",
            "CardExplorer.jsx",
            "WalletPicker.jsx",
            "MccChecker.jsx",
            "LoungeChecker.jsx",
        ):
            with self.subTest(component=component):
                self.assertFalse(
                    any(component in source for source in initial_sources),
                    f"Route-only component is still in the initial JS entrypoint: {component}",
                )
                self.assertTrue(
                    any(component in source for source in chunk_sources),
                    f"Route-only component was not emitted into a deferred chunk: {component}",
                )

    def is_comparison_alias(self, path):
        relative = path.relative_to(BUILD).parent.as_posix()
        route_url = f"{ORIGIN}/{relative}/"
        return relative.startswith("compare/") and Document(path.read_text()).meta.get("canonical") != route_url

    def test_static_page_headers_use_shared_findmybest_brand_mark(self):
        for path in generated_pages():
            if self.is_comparison_alias(path):
                continue
            source = path.read_text()
            self.assertIn('class="public-brand"', source, f"Missing FindMyBest.cards wordmark: {path}")
            self.assertIn('class="public-brand-mark"', source, f"Missing brand icon: {path}")
        homepage = (BUILD / "index.html").read_text()
        self.assertIn("FindMyBest", homepage)
        react_logo = (ROOT / "frontend/src/components/Logo.jsx").read_text()
        self.assertIn("FindMyBest", react_logo)
        self.assertIn("#0a74f0", react_logo)
        self.assertIn("#064fa8", (ROOT / "frontend/public/favicon.svg").read_text())

    def test_generated_public_html_has_no_retired_brand_in_visible_copy_or_schema(self):
        html_files = list(BUILD.rglob("*.html"))
        self.assertTrue(html_files)
        for path in html_files:
            document = Document(path.read_text())
            exposed = " ".join([document.title, *document.visible_text, *document.jsonld_text])
            self.assertNotIn("cardiq", exposed.casefold(), f"Retired brand found in public HTML: {path}")

    def test_every_sitemap_url_resolves_to_unique_indexable_canonical_html(self):
        sitemap_path = BUILD / "sitemap.xml"
        robots_path = BUILD / "robots.txt"
        self.assertTrue(sitemap_path.is_file())
        self.assertTrue(robots_path.is_file())

        robots = robots_path.read_text()
        robots_lines = {line.strip() for line in robots.splitlines()}
        self.assertIn("User-agent: *", robots_lines)
        self.assertIn("Allow: /", robots_lines)
        self.assertIn(f"Sitemap: {ORIGIN}/sitemap.xml", robots_lines)

        xml_root = ET.parse(sitemap_path).getroot()
        sitemap_urls = [node.text or "" for node in xml_root.findall("{*}url/{*}loc")]
        self.assertTrue(sitemap_urls)
        self.assertEqual(len(sitemap_urls), len(set(sitemap_urls)), "Sitemap contains duplicate URLs")

        titles = {}
        for url in sitemap_urls:
            parsed = urlparse(url)
            self.assertEqual(parsed.scheme, "https", url)
            self.assertEqual(parsed.netloc, urlparse(ORIGIN).netloc, url)
            self.assertFalse(parsed.query or parsed.fragment, url)
            relative = unquote(parsed.path).strip("/")
            target = BUILD / relative / "index.html" if relative else BUILD / "index.html"
            self.assertTrue(target.is_file(), f"Sitemap URL has no generated HTML: {url}")

            source = target.read_text()
            document = Document(source)
            self.assertEqual(document.meta.get("canonical"), url, url)
            self.assertEqual(document.robots, ["index, follow, max-image-preview:large"], url)
            self.assertTrue(document.title.strip(), f"Missing title: {url}")
            self.assertLessEqual(len(document.title.strip()), 67, f"Sitemap title exceeds 67 characters ({len(document.title.strip())}): {url}")
            self.assertTrue(document.meta.get("description", "").strip(), f"Missing description: {url}")
            self.assertTrue("".join(document.h1).strip(), f"Missing h1: {url}")
            schema_blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', source, re.S)
            self.assertTrue(schema_blocks, f"Missing structured data: {url}")
            for schema in schema_blocks:
                json.loads(schema)
            self.assertFalse(
                any("noindex" in directive.lower() for directive in document.robots),
                f"Sitemap page is marked noindex: {url}",
            )
            self.assertNotIn('name="robots" content="noindex', source.lower(), url)
            titles.setdefault(document.title.strip(), []).append(url)

        duplicates = {title: urls for title, urls in titles.items() if len(urls) > 1}
        self.assertFalse(duplicates, f"Duplicate sitemap page titles: {duplicates}")

    def test_homepage_and_hubs_link_directly_to_catalogue_and_comparisons(self):
        required = {f"{ORIGIN}/catalog/", f"{ORIGIN}/compare/"}
        for route in ("index.html", "catalog/index.html", "compare/index.html", "guides/index.html"):
            source = (BUILD / route).read_text()
            links = set(Document(source).links)
            self.assertTrue(required.issubset(links), f"{route} must link directly to catalogue and comparisons")

    def test_topic_clusters_and_trust_signals_are_present_on_public_hubs(self):
        sitemap = (BUILD / "sitemap.xml").read_text()
        for route in ("index.html", "catalog/index.html", "compare/index.html", "guides/news/index.html"):
            source = (BUILD / route).read_text()
            if route != "index.html":
                self.assertIn("Explore credit card topics", source, route)
            self.assertIn("cashback", source.lower(), route)
            self.assertIn("travel", source.lower(), route)
            self.assertIn("shopping", source.lower(), route)
            self.assertIn(f'href="{ORIGIN}/calculator/"', source, route)
            self.assertIn(f'href="{ORIGIN}/reward-calculator/"', source, route)
            self.assertIn(f'href="{ORIGIN}/mcc-checker/"', source, route)
            self.assertIn(f'href="{ORIGIN}/wallet-picker/"', source, route)
            self.assertIn(f'href="{ORIGIN}/lounge-checker/"', source, route)
            self.assertIn(f'href="{ORIGIN}/methodology/"', source, route)
        self.assertIn(f"<loc>{ORIGIN}/mcc-checker/</loc>", sitemap)
        self.assertIn(f"<loc>{ORIGIN}/wallet-picker/</loc>", sitemap)
        self.assertIn(f"<loc>{ORIGIN}/lounge-checker/</loc>", sitemap)
        mcc_source = (BUILD / "mcc-checker" / "index.html").read_text()
        self.assertIn(f'<link rel="canonical" href="{ORIGIN}/mcc-checker/">', mcc_source)
        self.assertIn('allow="camera"', mcc_source)
        self.assertIn("Nothing is uploaded to any server", mcc_source)
        self.assertNotIn("cdn0.cuelinks.com", mcc_source)
        spa_shell = (ROOT / "frontend" / "public" / "index.html").read_text()
        self.assertIn("!window.location.hash.toLowerCase().startsWith('#/mcc-checker')", spa_shell)
        self.assertIn("!window.location.hash.toLowerCase().startsWith('#/wallet-picker')", spa_shell)
        self.assertIn("!window.location.hash.toLowerCase().startsWith('#/lounge-checker')", spa_shell)
        self.assertIn("Scan a static UPI or BharatQR code", mcc_source)
        for tool in ("calculator", "reward-calculator", "lounge-checker", "compare", "methodology"):
            self.assertIn(f'href="{ORIGIN}/{tool}/"', mcc_source)

    def test_wallet_picker_static_page_privacy_schema_and_linking(self):
        source = (BUILD / "wallet-picker" / "index.html").read_text()
        document = Document(source)
        self.assertEqual(document.title, "Best Card for This Spend: My Wallet Picker | FindMyBest.cards")
        self.assertLess(len(document.title), 65)
        self.assertTrue(document.meta.get("description"))
        self.assertEqual(document.meta.get("canonical"), f"{ORIGIN}/wallet-picker/")
        self.assertIn("index, follow, max-image-preview:large", document.robots)
        self.assertIn("WebApplication", "".join(document.jsonld_text))
        self.assertTrue(document.h1)
        self.assertIn("localStorage", source)
        self.assertIn("Nothing from your wallet is sent to a server", source)
        self.assertIn("Example reward rate", source)
        self.assertIn("5% cashback", source)
        self.assertIn(f'src="{ORIGIN}/#/wallet-picker?embedded=1"', source)
        for tool in ("calculator", "reward-calculator", "mcc-checker", "methodology"):
            self.assertIn(f'href="{ORIGIN}/{tool}/"', source)
        for route in ("index.html", "calculator/index.html", "reward-calculator/index.html", "mcc-checker/index.html", "guides/news/index.html"):
            linked_source = (BUILD / route).read_text()
            self.assertIn(f'href="{ORIGIN}/wallet-picker/"', linked_source, route)
        self.assertNotIn("cdn0.cuelinks.com", source)

    def test_lounge_checker_static_page_seo_reference_and_internal_links(self):
        source = (BUILD / "lounge-checker" / "index.html").read_text()
        document = Document(source)
        self.assertLess(len(document.title), 65)
        self.assertEqual(document.meta.get("canonical"), f"{ORIGIN}/lounge-checker/")
        self.assertEqual(document.robots, ["index, follow, max-image-preview:large"])
        self.assertTrue(document.meta.get("description"))
        self.assertTrue(document.h1)
        self.assertIn("WebApplication", "".join(document.jsonld_text))
        self.assertIn("previous calendar quarter", source.lower())
        self.assertIn("₹75,000", source)
        self.assertIn("check current issuer terms", source)
        self.assertIn("Nothing is uploaded", source)
        self.assertIn(f'src="{ORIGIN}/#/lounge-checker?embedded=1"', source)
        for route in ("index.html", "wallet-picker/index.html", "calculator/index.html", "reward-calculator/index.html", "mcc-checker/index.html", "guides/news/index.html"):
            linked_source = (BUILD / route).read_text()
            self.assertIn(f'href="{ORIGIN}/lounge-checker/"', linked_source, route)

    def test_flagship_card_pages_link_to_relevant_peers_comparisons_and_tools(self):
        urls = [node.text or "" for node in ET.parse(BUILD / "sitemap.xml").getroot().findall("{*}url/{*}loc")]
        card_urls = [url for url in urls if "/cards/" in url]
        self.assertGreaterEqual(len(card_urls), 70)
        for url in card_urls:
            card_id = url.rstrip("/").split("/")[-1]
            source = (BUILD / "cards" / card_id / "index.html").read_text()
            self.assertIn('class="card-topic-links"', source, card_id)
            self.assertIn("Similar cards to consider", source, card_id)
            self.assertIn(f'href="{ORIGIN}/cards/', source, card_id)
            self.assertIn(f'href="{ORIGIN}/compare/', source, card_id)
            self.assertIn(f'href="{ORIGIN}/calculator/?card={card_id}"', source, card_id)
            self.assertIn(f'href="{ORIGIN}/reward-calculator/"', source, card_id)
            self.assertIn(f'href="{ORIGIN}/methodology/"', source, card_id)

    def test_flagship_comparisons_link_to_both_cards_peers_and_tools(self):
        from comparison_engine import TOP_COMPARISONS
        for row in TOP_COMPARISONS:
            source = (BUILD / "compare" / row["slug"] / "index.html").read_text()
            for card_id in (row["cardA"], row["cardB"]):
                self.assertIn(f'href="{ORIGIN}/cards/{card_id}/"', source, row["slug"])
            self.assertIn("Related comparisons and card research", source, row["slug"])
            self.assertIn(f'href="{ORIGIN}/calculator/?card={row["cardA"]}"', source, row["slug"])
            self.assertIn(f'href="{ORIGIN}/reward-calculator/"', source, row["slug"])
            self.assertIn(f'href="{ORIGIN}/methodology/"', source, row["slug"])
            document = Document(source)
            for schema_text in document.jsonld_text:
                schema = json.loads(schema_text)
                graph = schema.get("@graph", []) if isinstance(schema, dict) else []
                self.assertFalse(any(node.get("@type") == "FAQPage" for node in graph), row["slug"])
            self.assertIn("Frequently asked questions", source, row["slug"])
            self.assertEqual(source.count("<details><summary>"), 4, row["slug"])

    def test_generated_internal_route_links_use_canonical_trailing_slashes(self):
        route_prefixes = ("/cards/", "/compare/", "/guides/", "/catalog", "/calculator", "/reward-calculator", "/mcc-checker", "/wallet-picker", "/lounge-checker", "/categories/", "/lounges/", "/methodology/")
        for path, document in self.documents.items():
            for link in document.links:
                parsed = urlparse(link)
                if parsed.netloc != urlparse(ORIGIN).netloc or not parsed.path.startswith(route_prefixes):
                    continue
                self.assertTrue(parsed.path.endswith("/"), f"Non-canonical internal route link in {path}: {link}")

    def test_every_sitemap_url_is_reachable_from_homepage_within_two_clicks(self):
        sitemap_urls = [
            node.text or ""
            for node in ET.parse(BUILD / "sitemap.xml").getroot().findall("{*}url/{*}loc")
        ]
        sitemap_set = set(sitemap_urls)
        host = urlparse(ORIGIN).netloc
        links_by_url = {}

        for url in sitemap_urls:
            parsed_url = urlparse(url)
            relative = unquote(parsed_url.path).strip("/")
            source_path = BUILD / relative / "index.html" if relative else BUILD / "index.html"
            document = Document(source_path.read_text())
            destinations = set()
            for href in document.links:
                parsed_link = urlparse(href)
                if parsed_link.scheme not in ("", "https") or parsed_link.netloc not in ("", host):
                    continue
                destination = f"{ORIGIN}{parsed_link.path}"
                if destination in sitemap_set:
                    destinations.add(destination)
            links_by_url[url] = destinations

        homepage = f"{ORIGIN}/"
        distances = {homepage: 0}
        queue = [homepage]
        while queue:
            current = queue.pop(0)
            for destination in links_by_url.get(current, set()):
                if destination not in distances:
                    distances[destination] = distances[current] + 1
                    queue.append(destination)

        unreachable = sorted(sitemap_set - set(distances))
        self.assertFalse(unreachable, f"Sitemap pages unreachable from homepage: {unreachable}")
        too_deep = sorted(url for url, depth in distances.items() if depth > 2)
        self.assertFalse(too_deep, f"Sitemap pages more than two internal clicks from homepage: {too_deep}")

    def test_sitemap_covers_the_full_catalog_and_only_preferred_comparisons(self):
        from comparison_engine import TOP_COMPARISONS
        urls = {node.text for node in ET.parse(BUILD / "sitemap.xml").findall("{*}url/{*}loc")}
        for section in ("cards", "categories", "issuers", "guides"):
            expected = {f"{ORIGIN}/{p.parent.relative_to(BUILD).as_posix()}/"
                        for p in (BUILD / section).rglob("index.html")} - NOINDEX_URLS
            self.assertSetEqual(expected, {u for u in urls if u.startswith(f"{ORIGIN}/{section}/")})
        required = {
            f"{ORIGIN}/", f"{ORIGIN}/about/", f"{ORIGIN}/privacy/", f"{ORIGIN}/terms/",
            f"{ORIGIN}/catalog/", f"{ORIGIN}/compare/",
            f"{ORIGIN}/calculator/", f"{ORIGIN}/lounges/",
            f"{ORIGIN}/mcc-checker/",
            f"{ORIGIN}/wallet-picker/",
            f"{ORIGIN}/lounge-checker/",
            f"{ORIGIN}/categories/premium/",
            f"{ORIGIN}/guides/", f"{ORIGIN}/guides/news/",
        }
        self.assertTrue(required.issubset(set(urls)))
        expected_priority_card_routes = {
            f"{ORIGIN}/cards/axis-google-pay-flex-axis-bank-credit-card/",
        }
        self.assertTrue(expected_priority_card_routes.issubset(set(urls)))
        self.assertIn(f"{ORIGIN}/cards/axis-axis-bank-freecharge-plus-credit-card/", urls)
        expected_comparisons = {f"{ORIGIN}/compare/{row['slug']}/" for row in TOP_COMPARISONS}
        actual_comparisons = {url for url in urls if url.startswith(f"{ORIGIN}/compare/") and url != f"{ORIGIN}/compare/"}
        self.assertTrue(expected_comparisons.issubset(actual_comparisons))
        self.assertEqual(actual_comparisons, set(MANIFEST["comparison_urls"]))
        self.assertFalse(any(url.endswith("/compare/") and "-vs-" in url for url in urls))
        card_urls = [url for url in urls if url.startswith(f"{ORIGIN}/cards/")]
        priority_card_ids = {card_id for row in TOP_COMPARISONS for card_id in (row["cardA"], row["cardB"])}
        self.assertTrue(priority_card_ids.issubset({url.rstrip("/").split("/")[-1] for url in card_urls}))
        search_performance_card_ids = {
            "hdfc-infinia-credit-card",
            "hdfc-diners-club-black-metal-edition-credit-card",
            "sbi-elite",
            "sbi-bpcl",
            "sbi-bpcl-octane",
        }
        included_card_ids = {url.rstrip("/").split("/")[-1] for url in card_urls}
        self.assertTrue(search_performance_card_ids.issubset(included_card_ids))
        for url in urls:
            self.assertTrue(url.endswith("/"), url)
            self.assertNotIn("#", url)
            self.assertNotIn("?", url)

    def test_comparison_routes_reject_malformed_or_unknown_parameters(self):
        known = {"sbi-cashback-sbi": {}, "hdfc-millennia-credit-card": {}}
        self.assertTrue(valid_comparison_route("sbi-cashback-sbi-vs-hdfc-millennia", "sbi-cashback-sbi", "hdfc-millennia-credit-card", known))
        self.assertFalse(valid_comparison_route("sbi-cashback-sbi-vs-hdfc-millennia-vs-extra", "sbi-cashback-sbi", "hdfc-millennia-credit-card", known))
        self.assertFalse(valid_comparison_route("../sbi-vs-hdfc", "sbi-cashback-sbi", "hdfc-millennia-credit-card", known))
        self.assertFalse(valid_comparison_route("unknown-vs-hdfc", "missing-card", "hdfc-millennia-credit-card", known))
        self.assertFalse(valid_comparison_route("same-vs-same", "sbi-cashback-sbi", "sbi-cashback-sbi", known))

    def test_reward_calculator_has_its_own_clean_indexable_route(self):
        source = (BUILD / "reward-calculator" / "index.html").read_text()
        document = Document(source)
        self.assertEqual(document.meta["canonical"], ORIGIN + "/reward-calculator/")
        self.assertIn("Reward &amp; Transfer Calculator", source)
        self.assertIn(f'src="{ORIGIN}/#/reward-calculator?embedded=1"', source)
        self.assertNotIn(f'href="{ORIGIN}/#/reward-calculator"', source)
        self.assertIn(ORIGIN + "/reward-calculator/", (BUILD / "sitemap.xml").read_text())
        for phrase in ("How point-redemption estimates work", "Example only", "400 points", "₹320", "₹100", "₹160", "catalogue terms are unclear"):
            self.assertIn(phrase.lower(), source.lower())

    def test_calculator_routes_have_distinct_metadata_and_clean_canonicals(self):
        sitemap = (BUILD / "sitemap.xml").read_text()
        expected = {
            "calculator": ("Indian credit card value calculator | FindMyBest.cards", "Estimate and compare annual credit card rewards after fees using your monthly spending across common Indian purchase categories."),
            "reward-calculator": ("Credit card rewards & transfer calculator | FindMyBest.cards", "Compare estimated points, cashback and airline or hotel transfer values for a transaction on cards you already hold."),
        }
        for route, (title, description) in expected.items():
            url = f"{ORIGIN}/{route}/"
            source = (BUILD / route / "index.html").read_text()
            document = Document(source)
            self.assertEqual(document.title, title)
            self.assertEqual(document.meta.get("description"), description)
            self.assertEqual(document.meta.get("canonical"), url)
            self.assertIn(f'property="og:url" content="{url}"', source)
            self.assertIn(f"<loc>{url}</loc>", sitemap)

    def test_comparison_metadata_matches_canonical_and_structured_data(self):
        for path in (BUILD / "compare").glob("*/index.html"):
            source = path.read_text()
            document = Document(source)
            canonical = document.meta["canonical"]
            self.assertTrue(canonical.startswith(f"{ORIGIN}/compare/"), path)
            self.assertTrue(canonical.endswith("/"), path)
            self.assertTrue(document.title and document.meta.get("description"), path)
            self.assertIn(f'property="og:url" content="{canonical}"', source, path)
            schema = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', source, re.S)[1])
            webpage = next(node for node in schema["@graph"] if node.get("@type") == "WebPage")
            self.assertEqual(webpage["url"], canonical, path)
            self.assertEqual(webpage["name"], document.title, path)
            self.assertEqual(webpage["description"], document.meta["description"], path)
        self.assertGreaterEqual(COMPARISON_SEO_YEAR, 2026)

    def test_legacy_sbi_hdfc_comparison_slug_resolves_to_preferred_canonical(self):
        alias = BUILD / "compare" / "sbi-cashback-sbi-vs-hdfc-millennia" / "index.html"
        self.assertTrue(alias.is_file())
        source = alias.read_text()
        document = Document(source)
        canonical = f"{ORIGIN}/compare/sbi-cashback-vs-hdfc-millennia/"
        self.assertEqual(document.meta["canonical"], canonical)
        self.assertEqual(document.robots, ["noindex, follow"])
        self.assertFalse(document.refresh_targets, "Legacy alias must not add a second client-side redirect")
        target = BUILD / "compare" / "sbi-cashback-vs-hdfc-millennia" / "index.html"
        self.assertTrue(target.is_file())
        self.assertEqual(Document(target.read_text()).meta["canonical"], canonical)
        self.assertNotIn(f"<loc>{ORIGIN}/compare/sbi-cashback-sbi-vs-hdfc-millennia/</loc>", (BUILD / "sitemap.xml").read_text())
        for path in generated_pages():
            if path != alias:
                self.assertNotIn("/compare/sbi-cashback-sbi-vs-hdfc-millennia", path.read_text(), path)

    def test_six_gsc_comparison_urls_have_safe_trailing_slash_targets(self):
        canonicals = {
            "hdfc-infinia-vs-axis-magnus": "hdfc-infinia-vs-axis-magnus",
            "hdfc-regalia-gold-vs-axis-atlas": "axis-atlas-vs-hdfc-regalia-gold",
            "tata-neu-infinity-vs-sbi-cashback": "tata-neu-infinity-vs-sbi-cashback",
            "axis-atlas-vs-amex-platinum-travel": "axis-atlas-vs-amex-platinum-travel",
            "airtel-axis-vs-swiggy-hdfc": "hdfc-swiggy-vs-airtel-axis",
            "sbi-cashback-sbi-vs-hdfc-millennia": "sbi-cashback-vs-hdfc-millennia",
        }
        sitemap = (BUILD / "sitemap.xml").read_text()
        for slug, canonical_slug in canonicals.items():
            with self.subTest(slug=slug):
                path = BUILD / "compare" / slug / "index.html"
                self.assertTrue(path.is_file(), f"Missing static slash-route target: {path}")
                doc = Document(path.read_text())
                canonical_url = f"{ORIGIN}/compare/{canonical_slug}/"
                self.assertEqual(doc.meta.get("canonical"), canonical_url)
                self.assertEqual(doc.canonicals, [canonical_url], f"Expected one canonical on {slug}")
                self.assertFalse(doc.refresh_targets, f"Unexpected client redirect on {slug}")
                if canonical_slug == slug:
                    self.assertEqual(doc.robots, ["index, follow, max-image-preview:large"])
                    self.assertIn(f"<loc>{canonical_url}</loc>", sitemap)
                else:
                    self.assertEqual(doc.robots, ["noindex, follow"])
                    self.assertNotIn(f"<loc>{ORIGIN}/compare/{slug}/</loc>", sitemap)
                    target = BUILD / "compare" / canonical_slug / "index.html"
                    self.assertTrue(target.is_file(), f"Canonical target missing for {slug}: {canonical_url}")
                    self.assertEqual(Document(target.read_text()).meta.get("canonical"), canonical_url)

    def test_six_gsc_comparison_paths_use_one_trailing_slash_redirect_then_return_200(self):
        canonicals = {
            "hdfc-infinia-vs-axis-magnus": "hdfc-infinia-vs-axis-magnus",
            "hdfc-regalia-gold-vs-axis-atlas": "axis-atlas-vs-hdfc-regalia-gold",
            "tata-neu-infinity-vs-sbi-cashback": "tata-neu-infinity-vs-sbi-cashback",
            "axis-atlas-vs-amex-platinum-travel": "axis-atlas-vs-amex-platinum-travel",
            "airtel-axis-vs-swiggy-hdfc": "hdfc-swiggy-vs-airtel-axis",
            "sbi-cashback-sbi-vs-hdfc-millennia": "sbi-cashback-vs-hdfc-millennia",
        }

        class QuietStaticHandler(SimpleHTTPRequestHandler):
            def log_message(self, *_args):
                pass

        class RedirectTrace(HTTPRedirectHandler):
            def __init__(self):
                self.redirects = []

            def redirect_request(self, request, file_pointer, code, message, headers, new_url):
                self.redirects.append((code, request.full_url, new_url))
                return super().redirect_request(request, file_pointer, code, message, headers, new_url)

        handler = partial(QuietStaticHandler, directory=str(BUILD))
        try:
            server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        except PermissionError as error:
            self.skipTest(f"Sandbox does not permit a localhost HTTP test server: {error}")

        with server:
            server_thread = Thread(target=server.serve_forever, daemon=True)
            server_thread.start()
            try:
                local_origin = f"http://127.0.0.1:{server.server_port}"
                for slug, canonical_slug in canonicals.items():
                    with self.subTest(slug=slug):
                        trace = RedirectTrace()
                        response = build_opener(trace).open(
                            f"{local_origin}/compare/{slug}", timeout=5
                        )
                        body = response.read().decode("utf-8")
                        expected_path = f"/compare/{slug}/"
                        self.assertEqual(response.status, 200)
                        self.assertEqual(response.geturl(), f"{local_origin}{expected_path}")
                        self.assertEqual(len(trace.redirects), 1, trace.redirects)
                        self.assertEqual(trace.redirects[0][0], 301)
                        self.assertEqual(trace.redirects[0][2], f"{local_origin}{expected_path}")
                        document = Document(body)
                        self.assertEqual(
                            document.meta.get("canonical"),
                            f"{ORIGIN}/compare/{canonical_slug}/",
                        )
                        self.assertFalse(document.refresh_targets)
            finally:
                server.shutdown()
                server_thread.join(timeout=5)

    def test_airtel_swiggy_alias_uses_exact_catalog_cards_and_preferred_canonical(self):
        alias = BUILD / "compare" / "airtel-axis-vs-swiggy-hdfc" / "index.html"
        self.assertTrue(alias.is_file())
        document = Document(alias.read_text())
        self.assertEqual(document.meta["canonical"], f"{ORIGIN}/compare/hdfc-swiggy-vs-airtel-axis/")
        self.assertEqual(document.robots, ["noindex, follow"])
        self.assertNotIn(f"<loc>{ORIGIN}/compare/airtel-axis-vs-swiggy-hdfc/</loc>", (BUILD / "sitemap.xml").read_text())

    def test_reverse_comparison_slugs_resolve_to_the_maintained_canonical(self):
        aliases = {
            "hdfc-millennia-vs-sbi-cashback": "sbi-cashback-vs-hdfc-millennia",
            "airtel-axis-vs-hdfc-swiggy": "hdfc-swiggy-vs-airtel-axis",
            "axis-airtel-axis-bank-credit-card-vs-hdfc-swiggy-hdfc-bank-credit-card": "hdfc-swiggy-vs-airtel-axis",
            "axis-magnus-vs-hdfc-infinia": "hdfc-infinia-vs-axis-magnus",
            "hdfc-regalia-gold-vs-axis-atlas": "axis-atlas-vs-hdfc-regalia-gold",
            "airtel-axis-vs-swiggy-hdfc": "hdfc-swiggy-vs-airtel-axis",
        }
        sitemap = (BUILD / "sitemap.xml").read_text()
        for alias_slug, canonical_slug in aliases.items():
            alias = BUILD / "compare" / alias_slug / "index.html"
            self.assertTrue(alias.is_file(), alias)
            document = Document(alias.read_text())
            self.assertEqual(document.meta["canonical"], f"{ORIGIN}/compare/{canonical_slug}/", alias)
            self.assertNotIn(f"<loc>{ORIGIN}/compare/{alias_slug}/</loc>", sitemap)

    def test_comparisons_and_catalog_lists_show_available_card_artwork(self):
        pages = list((BUILD / 'compare').glob('*/index.html'))
        self.assertGreater(len(pages), 0)
        for path in pages:
            source = path.read_text()
            schema = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', source, re.S)[1])
            products = [node for node in schema['@graph'] if node.get('@type') == 'FinancialProduct']
            self.assertEqual(len(products), 2)
            for product in products:
                card = CARDS_BY_ID[product['url'].rstrip('/').split('/')[-1]]
                if card.get('imageUrl'):
                    self.assertIn(html.escape(card['imageUrl'], quote=True), source)
        source = (BUILD / 'catalog' / 'index.html').read_text()
        for card in CARDS_BY_ID.values():
            if card.get('imageUrl'):
                self.assertIn(html.escape(card['imageUrl'], quote=True), source)

    def test_brand_fonts_do_not_block_first_render_or_use_css_import_chains(self):
        for path in self.pages + [BUILD / 'index.html']:
            source = path.read_text()
            self.assertNotIn('@import url(', source, path)
            self.assertIn('display=optional', source, path)
            self.assertRegex(source, r'<link[^>]+(?:media="print")[^>]+onload=', path)

    def test_three_reviewed_comparisons_have_examples_and_primary_sources(self):
        from comparison_editorial import REVIEWS
        for slug in REVIEWS:
            alias_source = (BUILD / 'compare' / slug / 'index.html').read_text()
            canonical_slug = Document(alias_source).meta["canonical"].split("/compare/", 1)[1].strip("/")
            source = (BUILD / 'compare' / canonical_slug / 'index.html').read_text()
            self.assertIn('Worked spending examples', source)
            self.assertIn('Sources for this comparison', source)
            self.assertIn('Comparison terms reviewed', source)
            self.assertTrue('before fees and taxes' in source or 'before card fees and tax' in source)

    def test_card_pages_expose_current_fees_access_and_context_without_javascript(self):
        for card_id, card in CARDS_BY_ID.items():
            source = (BUILD / 'cards' / card_id / 'index.html').read_text()
            self.assertIn(html.escape(fee_copy(card, 'joiningFee')), source, card_id)
            self.assertIn(html.escape(fee_copy(card)), source, card_id)
            self.assertIn('Fees and application requirements', source, card_id)
            self.assertIn('Continue your research', source, card_id)
            if card.get('imageUrl'):
                self.assertIn(f'src="{html.escape(card["imageUrl"], quote=True)}"', source, card_id)
            access = restricted_access(card)
            if access:
                self.assertIn(html.escape(access['accessExplanation']), source, card_id)

    def test_decision_guides_add_distinct_questions_and_clear_examples(self):
        for topic in ('cashback', 'lifetime-free', 'travel', 'fuel', 'rupay-upi', 'first'):
            guide_slug = 'best-rupay-upi-credit-cards-india' if topic == 'rupay-upi' else f'best-{topic}-credit-cards-india'
            source = (BUILD / 'guides' / guide_slug / 'index.html').read_text()
            self.assertIn('A practical comparison', source)
            self.assertIn(f'href="{ORIGIN}/methodology/">', source)
        cashback = (BUILD / 'guides/best-cashback-credit-cards-india/index.html').read_text()
        self.assertIn('Hypothetical example', cashback)
        self.assertIn('not an offer from a listed card', cashback)
        self.assertIn('SBI Cashback vs HDFC Millennia', cashback)
        self.assertIn('₹50,000 in eligible online or partner purchases', cashback)
        self.assertIn('₹2,000 after the ₹2,000 online statement-cycle cap', cashback)
        self.assertIn('₹1,000 after the ₹1,000 partner-merchant cap per cycle', cashback)
        self.assertIn('Eligible spend in the applicable cycle', cashback)
        self.assertIn('Worked renewal-year result at two monthly spend levels', cashback)
        self.assertIn('₹4,821.18', cashback)
        self.assertIn('₹6,000</strong> before redemption charges', cashback)
        self.assertIn('₹12,000</strong>', cashback)
        self.assertIn('https://www.sbicard.com/sbi-card-en/assets/docs/pdf/cashback-revised.pdf', cashback)
        self.assertIn('https://www.hdfc.bank.in/content/dam/hdfcbankpws/in/en/personal-banking/discover-products/cards/credit-cards/millennia-credit-card/pdf/millennia-tnc-20th-jul26.pdf', cashback)
        free_html = (BUILD / 'guides/best-lifetime-free-credit-cards-india/index.html').read_text()
        self.assertIn('Lifetime-free fees do not make every benefit unconditional', free_html)
        self.assertIn('Optional benefit features cost extra', free_html)
        self.assertIn('₹20,000 monthly spend', free_html)
        self.assertIn('AU Bank’s November 2026 LIT product guide', free_html)
        self.assertIn('https://www.axis.bank.in/cards/credit-card/lic-axis-bank-rupay-credit-card', free_html)
        self.assertIn('Compare zero-fee cards with paid add-ons and spend-gated perks.', free_html)
        fuel = (BUILD / 'guides/best-fuel-credit-cards-india/index.html').read_text()
        self.assertIn('BPCL SBI Card vs Octane', fuel)
        self.assertIn('₹325, before any eligible surcharge waiver', fuel)
        self.assertIn('₹625, before any eligible surcharge waiver', fuel)
        self.assertIn('₹1,200 incremental point value', fuel)
        self.assertIn('From 1 December 2026', fuel)
        self.assertIn('MCCs 5172, 5541, 5542 and 5983', fuel)
        self.assertIn('https://www.sbicard.com/en/most-important-terms-and-conditions.page', fuel)
        self.assertIn(f'{ORIGIN}/cards/sbi-bpcl/', fuel)
        self.assertIn(f'{ORIGIN}/cards/sbi-bpcl-octane/', fuel)

    def test_cashback_guide_distinguishes_baskets_and_redemption_costs(self):
        source = (BUILD / 'guides/best-cashback-credit-cards-india/index.html').read_text()
        self.assertIn('₹5,000 at partners and ₹5,000 elsewhere', source)
        self.assertIn('250 + 50 = 300 CashPoints', source)
        self.assertIn('₹550 after one redemption fee', source)
        self.assertIn('₹500 on ₹12,000', source)
        self.assertIn('₹150 in total', source)
        self.assertIn('one HDFC calendar month', source)
        for section in ('cashback-spending', 'bill-payments', 'cashback-card-example', 'card-list'):
            self.assertIn(f'href="#{section}"', source)
            self.assertEqual(source.count(f'id="{section}"'), 1)
        for link in ('compare/sbi-cashback-vs-hdfc-millennia', 'calculator', 'reward-calculator'):
            self.assertIn(f'href="{ORIGIN}/{link}/"', source.split('id="card-list"')[0])
        self.assertIn('axis-bank-ace-credit-card-tncs.pdf', source)
        self.assertIn('terms-and-conditions-for-cashback-for-airtel-axis-bank-credit-card.pdf', source)
        # The guide adds a purchase-specific check for each reviewed product.
        from seo_content import CASHBACK_CHECKS
        listings = re.findall(r'<article class="card"[^>]*>.*?</article>', source, re.S)
        self.assertEqual(len(listings), 12)
        for listing in listings:
            card_id = re.search(r'/cards/([^/]+)/', listing).group(1)
            if card_id in CASHBACK_CHECKS:
                self.assertIn(html.escape(CASHBACK_CHECKS[card_id]), listing)
                self.assertNotIn('<p>' + html.escape(CARDS_BY_ID[card_id]['rewardLine']) + '</p>', listing)

    def test_shortlists_require_positive_benefits_and_unconditional_free_fees(self):
        cashback = Document((BUILD / 'guides/best-cashback-credit-cards-india/index.html').read_text())
        for link in cashback.links:
            if f'{ORIGIN}/cards/' in link:
                card_id = link.split('/cards/', 1)[1].strip('/')
                self.assertIn('cashback', CARDS_BY_ID[card_id].get('bestFor', []))
        free = Document((BUILD / 'guides/best-lifetime-free-credit-cards-india/index.html').read_text())
        for link in free.links:
            if f'{ORIGIN}/cards/' in link:
                card = CARDS_BY_ID[link.split('/cards/', 1)[1].strip('/')]
                self.assertEqual(card['joiningFeeAmount'], 0)
                self.assertEqual(card['annualFeeAmount'], 0)
                self.assertNotIn('current', card['annualFee'].lower())

    def test_closure_hub_links_to_every_issuer_without_mixing_editorial_topics(self):
        hub = (BUILD / 'guides/close-credit-card-india/index.html').read_text()
        for phrase in ('seven working days', '₹500 per calendar day', 'netbanking', 'ticket or service-request number', 'Principal Nodal Officer', 'cms.rbi.org.in'):
            self.assertIn(phrase.lower(), hub.lower())
        self.assertIn('RBI Master Direction', hub)
        for path in (BUILD / 'guides').glob('close-*/index.html'):
            if path.parent.name != 'close-credit-card-india':
                self.assertIn(f'{ORIGIN}/guides/{path.parent.name}/', hub)

    def test_conditional_free_new_cards_are_excluded_from_lifetime_free_category(self):
        source = (BUILD / "categories/lifetime-free/index.html").read_text()
        for card_id in ("pnb-kiwi-credit-card", "sbm-niyo-global-credit-card"):
            self.assertNotIn(f'/cards/{card_id}/', source)

    @classmethod
    def setUpClass(cls):
        cls.pages = generated_pages()
        cls.documents = {path: Document(path.read_text()) for path in cls.pages}

    def test_guides_prioritizes_curated_comparisons_and_unique_factual_excerpts(self):
        from comparison_engine import TOP_COMPARISONS, comparison_excerpt
        source = (BUILD / 'guides/index.html').read_text()
        cards = re.findall(r'<article class="post-card" data-topic="Card comparisons".*?</article>', source, re.S)
        priority_count = len(TOP_COMPARISONS)
        self.assertGreater(len(cards), 20)
        for card, priority in zip(cards[:priority_count], TOP_COMPARISONS):
            self.assertIn('/compare/' + priority['slug'] + '/', card)
            self.assertIn('Popular Comparison', card)
        self.assertNotIn('Popular Comparison', ''.join(cards[priority_count:]))
        snippets = []
        for row in TOP_COMPARISONS:
            excerpt = comparison_excerpt(CARDS_BY_ID[row['cardA']], CARDS_BY_ID[row['cardB']])
            self.assertIn(html.escape(excerpt), source)
            self.assertIn('annual fee', excerpt)
            self.assertNotIn('See dated issuer sources and a spending scenario', excerpt)
            snippets.append(excerpt)
        self.assertEqual(len(set(snippets)), priority_count)
        self.assertNotIn('/#/updates', source)
        self.assertNotIn('/#/restricted-cards', source)
        hydration = (BUILD / 'public-footer.js').read_text()
        self.assertIn("'/updates': '/guides/new-credit-cards/'", hydration)
        self.assertIn("'/restricted-cards': '/guides/invite-only-credit-cards/'", hydration)
        self.assertIn("'/wallet-optimizer': '/wallet-picker/'", hydration)
        self.assertIn("'/alerts': '/alerts/'", hydration)
        self.assertIn("'/help/issuers': '/help/issuers/'", hydration)
        self.assertNotIn("path === '/' ||", hydration)

    def test_card_pages_have_tracked_placements_and_complete_matching_comparisons(self):
        from urllib.parse import parse_qs
        comparison_urls = MANIFEST['comparison_urls']
        from comparison_engine import TOP_COMPARISONS
        priority = [ORIGIN + '/compare/' + row['slug'] + '/' for row in TOP_COMPARISONS]
        for card_id in CARD_IDS:
            source = (BUILD / 'cards' / card_id / 'index.html').read_text()
            document = Document(source)
            apply = [link for link in document.links if '/go/' in link]
            if apply:
                placements = [parse_qs(urlparse(link).query) for link in apply]
                self.assertEqual({p['subid'][0] for p in placements}, {'card_page_hero','card_page_verdict','card_page_sticky'})
                self.assertTrue(all(p['source'] == [card_id] for p in placements))
                self.assertEqual(source.count('rel="sponsored nofollow noopener" target="_blank"'), 3)
            else:
                access = restricted_access(CARDS_BY_ID[card_id])
                if access and access['accessType'] == 'invite-only':
                    self.assertIn('How invitations work', source)
                else:
                    self.assertIn('See other cards from', source)
            self.assertIn('/calculator/?card=' + card_id, source)
            matching = []
            for url in comparison_urls:
                path = BUILD / urlparse(url).path.strip('/') / 'index.html'
                graph = re.search(r'<script type="application/ld\+json">(.*?)</script>',path.read_text(),re.S).group(1)
                products = [n for n in json.loads(graph)['@graph'] if n['@type']=='FinancialProduct']
                if any('/cards/' + card_id + '/' in n.get('url','') for n in products): matching.append(url)
            links = [link for link in document.links if link in comparison_urls]
            self.assertEqual(set(links), set(matching), card_id)
            self.assertEqual([link for link in links if link in priority], [link for link in priority if link in matching], card_id)
        sbi = (BUILD / 'cards/sbi-cashback-sbi/index.html').read_text()
        for pair in ('sbi-cashback-vs-hdfc-millennia', 'sbi-cashback-vs-amazon-pay-icici', 'rbl-jalsa-vs-sbi-cashback-sbi'):
            self.assertIn('/compare/' + pair + '/', sbi)

    def test_flagship_card_editorial_verdicts_are_unique_and_rendered_in_static_html(self):
        sitemap_urls = [
            node.text or ""
            for node in ET.parse(BUILD / "sitemap.xml").getroot().findall("{*}url/{*}loc")
        ]
        card_ids = [urlparse(url).path.rstrip("/").split("/")[-1] for url in sitemap_urls if "/cards/" in url]
        verdicts = []
        for card_id in card_ids:
            editorial = CARDS_BY_ID[card_id].get("editorial") or {}
            verdict = editorial.get("verdict", "").strip()
            source = (BUILD / "cards" / card_id / "index.html").read_text()
            rendered = re.search(r'<h3>FindMyBest\.cards verdict</h3><p>(.*?)</p>', source, re.S)
            with self.subTest(card_id=card_id):
                self.assertTrue(verdict, f"Missing editorial verdict for {card_id}")
                self.assertIsNotNone(rendered, f"Verdict not visible in static HTML for {card_id}")
                self.assertIn(html.escape(CARDS_BY_ID[card_id]["name"]), source, card_id)
                verdicts.append(html.unescape(rendered.group(1)).strip().casefold())
        self.assertEqual(len(verdicts), len(set(verdicts)), "Flagship card pages share repeated editorial verdicts")

    def test_generic_flagship_card_summaries_are_replaced_with_structured_details(self):
        sitemap_urls = [
            node.text or ""
            for node in ET.parse(BUILD / "sitemap.xml").getroot().findall("{*}url/{*}loc")
        ]
        targeted_ids = [
            urlparse(url).path.rstrip("/").split("/")[-1]
            for url in sitemap_urls
            if "/cards/" in url
            and re.search(
                r"\bis a paid card focused on\b",
                (CARDS_BY_ID[urlparse(url).path.rstrip("/").split("/")[-1]].get("editorial") or {}).get("summary", ""),
                re.I,
            )
        ]
        self.assertTrue(targeted_ids, "Expected to exercise legacy generic card summaries")
        descriptions = []
        for card_id in targeted_ids:
            card = CARDS_BY_ID[card_id]
            document = Document((BUILD / "cards" / card_id / "index.html").read_text())
            description = document.meta.get("description", "")
            with self.subTest(card_id=card_id):
                self.assertNotRegex(description, r"(?i)is a paid card focused on")
                self.assertLessEqual(len(description), 160)
                self.assertTrue(description.startswith(card["name"] + ": "), description)
                self.assertIn("Annual fee", description)
                self.assertIn(card["rewardLine"], " ".join(document.visible_text))
                self.assertIn(card["annualFee"], " ".join(document.visible_text))
                descriptions.append(description.casefold())
        self.assertEqual(len(descriptions), len(set(descriptions)), "Structured card summaries should remain distinct")

    def test_every_sitemap_description_is_concise_and_distinct(self):
        sitemap_urls = [
            node.text or ""
            for node in ET.parse(BUILD / "sitemap.xml").getroot().findall("{*}url/{*}loc")
        ]
        descriptions = []
        for url in sitemap_urls:
            path = BUILD / urlparse(url).path.strip("/") / "index.html"
            document = Document(path.read_text())
            description = document.meta.get("description", "")
            with self.subTest(url=url):
                self.assertTrue(description)
                self.assertLessEqual(len(description), 160, f"Long description ({len(description)}): {url}")
            descriptions.append(description.casefold())
        self.assertEqual(len(descriptions), len(set(descriptions)), "Sitemap descriptions should be unique")

    def test_bandhan_verdicts_link_to_variant_specific_issuer_evidence(self):
        expected = {
            "bandhan-sparks-credit-card": "Sparks",
            "bandhan-ignite-credit-card": "Ignite",
            "bandhan-flare-credit-card": "Flare",
            "bandhan-lumina-credit-card": "Lumina",
        }
        for card_id, variant in expected.items():
            card = CARDS_BY_ID[card_id]
            detail_url = f"https://creditcards.bandhan.bank.in/card-details/{variant}/"
            verdict = card["editorial"]["verdict"]
            source = (BUILD / "cards" / card_id / "index.html").read_text()
            with self.subTest(card_id=card_id):
                self.assertIn(detail_url, card["sourceUrls"])
                self.assertIn(card["rewardLine"], verdict)
                self.assertIn(f'href="{detail_url}"', source)
                self.assertNotIn("annual fee", verdict.casefold())
                self.assertNotIn("joining fee", verdict.casefold())
                self.assertNotIn("uatnew.bandhanbank.com/sites/default/files/2024-02", source)

    def test_homepage_prerenders_shared_copy_and_every_page_discloses_affiliates(self):
        copy = json.loads((ROOT / 'frontend/src/data/homeCopy.json').read_text())
        footer = json.loads((ROOT / 'frontend/src/data/footerContent.json').read_text())
        source = (BUILD / 'index.html').read_text()
        self.assertIn('<h1>' + html.escape(copy['headline']) + '</h1>', source)
        self.assertIn(html.escape(copy['subheadline']), source)
        self.assertIn(html.escape(copy['primaryCta']), source)
        self.assertIn(html.escape(copy['secondaryCta']), source)
        self.assertIn(html.escape(copy['toolsHeading']), source)
        for item in copy['tools']:
            self.assertIn(html.escape(item['title']), source)
            self.assertIn(f'href="{ORIGIN}{item["href"]}"', source)
        self.assertIn(html.escape(copy['categoriesHeading']), source)
        for item in copy['categories']:
            self.assertIn(html.escape(item['title']), source)
            self.assertIn(f'href="{ORIGIN}{item["href"]}"', source)
        self.assertIn(html.escape(copy['categoriesMoreLabel']), source)
        self.assertIn(f'href="{ORIGIN}{copy["categoriesMoreHref"]}"', source)
        self.assertIn(html.escape(copy['comparisonsHeading']), source)
        for item in copy['comparisons']:
            self.assertIn(html.escape(item['label']), source)
            self.assertIn(f'href="{ORIGIN}{item["href"]}"', source)
        self.assertIn(html.escape(copy['comparisonsMoreLabel']), source)
        self.assertIn(f'href="{ORIGIN}{copy["comparisonsMoreHref"]}"', source)
        self.assertIn(html.escape(copy['methodologyHeading']), source)
        self.assertIn(html.escape(copy['methodologyText']), source)
        for item in copy['methodologyLinks']:
            self.assertIn(html.escape(item['label']), source)
            self.assertIn(f'href="{ORIGIN}{item["href"]}"', source)
        for path in self.pages + [BUILD / 'index.html']:
            if path != BUILD / 'index.html' and self.is_comparison_alias(path):
                continue
            text = path.read_text()
            self.assertIn('<meta name="cuelinks-verification" content="VERIFY-CL-XDN19F2J"', text, path)
            if path not in (
                BUILD / "about" / "index.html",
                BUILD / "privacy" / "index.html",
                BUILD / "terms" / "index.html",
                BUILD / "quiz" / "index.html",
                BUILD / "calculator" / "index.html",
                BUILD / "reward-calculator" / "index.html",
                BUILD / "mcc-checker" / "index.html",
                BUILD / "wallet-picker" / "index.html",
                BUILD / "lounge-checker" / "index.html",
                BUILD / "alerts" / "index.html",
                BUILD / "help" / "issuers" / "index.html",
            ):
                self.assertIn("334577", text, path)
                self.assertIn("cdn0.cuelinks.com/js/", text, path)
                self.assertIn("cuelinksv2.js", text, path)
            else:
                self.assertNotIn("334577", text, path)
                self.assertNotIn("cdn0.cuelinks.com/js/", text, path)
            self.assertIn(html.escape(footer['transparency']['body']), text, path)
            self.assertLess(text.index('Our Editorial &amp; Financial Transparency'), text.index('<footer'), path)
        for path in (BUILD / 'compare').glob('*/index.html'):
            if self.is_comparison_alias(path):
                continue
            text = path.read_text()
            if 'data-comparison-calculator' in text:
                self.assertEqual(text.count('Estimated annual rewards (₹ equivalent)'), 2, path)
            else:
                self.assertIn('Renewal terms and rewards', text, path)
                self.assertNotIn('Estimated annual rewards (₹ equivalent)', text, path)
            self.assertNotIn('100% approval-rate FD cards', text)
            self.assertNotIn('Cash in Pocket', text)

    def test_fee_wording_and_card_intro_are_clean(self):
        for path in self.pages:
            source = path.read_text()
            self.assertNotRegex(source, r'(?i)₹[\d,]+(?: \+ 18% GST)? (?:annually|annual fee) before GST', str(path))
        for card_id in CARD_IDS:
            source = (BUILD / 'cards' / card_id / 'index.html').read_text()
            self.assertNotRegex(source, r'Checked [^<]*</p><p>.*?</p><section><h2>FindMyBest.cards editorial view', card_id)

    def test_six_template_regressions(self):
        catalog = (BUILD / 'catalog/index.html').read_text()
        for label in ('First-Time &amp; Beginner Credit Cards', 'Student Credit Cards', 'Co-Branded Credit Cards', 'Fintech &amp; App-Based Credit Cards', 'Hotel &amp; Stay Credit Cards', 'Grocery &amp; Supermarket Credit Cards', 'Utility Bill Payment Credit Cards', 'Insurance Payment Credit Cards', 'Education &amp; School Fee Credit Cards', 'Rent Payment Credit Cards'):
            self.assertIn(label, catalog)
        lounge = (BUILD / 'lounges/index.html').read_text()
        self.assertNotIn('/cards/axis-airtel-axis-bank-credit-card/', lounge)
        for category in ('domestic-lounge', 'international-lounge'):
            self.assertNotIn('/cards/axis-airtel-axis-bank-credit-card/', (BUILD / 'categories' / category / 'index.html').read_text())
        comparison = (BUILD / 'compare/sbi-cashback-vs-hdfc-millennia/index.html').read_text()
        self.assertNotIn('+ 18% GST annually before GST', comparison)
        for label in ('Utility bills &amp; telecom','Insurance premiums','Fuel &amp; rent','Gold / jewellery','School / education'):
            row = next(r for r in re.findall(r'<tr>.*?</tr>', comparison, re.S) if label in r)
            self.assertNotIn('No cashback on utilities', row)
            self.assertTrue('Cashback excludes' in row or 'Same restriction as' in row, row)
        ace = (BUILD / 'cards/axis-axis-bank-ace-credit-card/index.html').read_text()
        self.assertIn('subid=card_page_hero', ace)
        self.assertIn('/compare/', ace)
        self.assertIn('Our Editorial &amp; Financial Transparency', ace)

    def test_directories_preserve_complete_lists_and_work_without_scripting(self):
        for asset in ('public-ui.js', 'public-ui.css'):
            self.assertTrue((BUILD / asset).stat().st_size > 0)
        for path, directory in (('catalog', 'cards'), ('compare', 'comparisons'), ('guides/news', 'updates')):
            source = (BUILD / path / 'index.html').read_text()
            self.assertIn(f'data-directory="{directory}"', source)
            self.assertIn('<div class="directory-controls" hidden>', source)
            self.assertIn('type="search"', source)
            self.assertIn('role="status"', source)
            self.assertRegex(source, r'/public-ui\.js(?:\?v=[a-f0-9]+)?"')
            self.assertIn('href="#main"', source)
            self.assertIn('id="main" tabindex="-1"', source)
        catalogue = (BUILD / 'catalog/index.html').read_text()
        self.assertEqual(catalogue.count('<article class="card" data-fee='), len(ALL_CARD_IDS))
        self.assertLess(catalogue.index('class="directory-controls"'), catalogue.index('<article class="card"'))
        self.assertIn('<details id="issuers">', catalogue)
        self.assertNotIn("getElementById('guide-search')", (BUILD / 'guides/news/index.html').read_text())
        self.assertIn('data-compare-cards', (BUILD / 'compare/index.html').read_text())

    def test_visible_sections_have_valid_keyboard_jump_destinations(self):
        for path in ('cards/sbi-cashback-sbi', 'compare/sbi-cashback-vs-hdfc-millennia'):
            source = (BUILD / path / 'index.html').read_text()
            jumps = re.search(r'<nav class="page-jumps".*?</nav>', source, re.S)
            self.assertIsNotNone(jumps)
            targets = re.findall(r'href="#([^"]+)"', jumps.group())
            self.assertGreaterEqual(len(targets), 4)
            for target in targets:
                self.assertEqual(source.count(f'id="{target}"'), 1, (path, target))
        for tool in ('wallet-picker', 'lounge-checker'):
            source = (BUILD / tool / 'index.html').read_text()
            self.assertGreater(source.count('<table>'), 0)
            self.assertEqual(source.count('<table>'), source.count('class="table-scroll"'))

    def test_comparison_index_priority_order_and_list_application_links(self):
        from comparison_engine import TOP_COMPARISONS
        from urllib.parse import parse_qs
        source = (BUILD / 'compare/index.html').read_text()
        listings = re.findall(r'<ul>(.*?)</ul>', source, re.S)
        listing = next(block for block in listings if all('/compare/' + row['slug'] + '/' in block for row in TOP_COMPARISONS))
        links = Document(listing).links
        self.assertEqual(links[:len(TOP_COMPARISONS)], [ORIGIN + '/compare/' + row['slug'] + '/' for row in TOP_COMPARISONS])
        for path in self.pages:
            relative = path.relative_to(BUILD).as_posix()
            if not relative.startswith(('catalog/', 'categories/', 'issuers/', 'guides/')):
                continue
            for article in re.findall(r'<article class="card"(?: [^>]*)?>.*?</article>', path.read_text(), re.S):
                if '<strong>Annual fee:</strong>' not in article:
                    continue
                self.assertIn('View details', article, relative)
                if any(label in article for label in ('Applications closed', 'Invitation only', 'Check issuer availability')):
                    self.assertNotIn('/go/', article)
                    continue
                apply = next(link for link in Document(article).links if '/go/' in link)
                query = parse_qs(urlparse(apply).query)
                self.assertEqual(query['subid'], ['list_card'])
                self.assertTrue(query['source'][0])
                self.assertIn('rel="sponsored nofollow noopener" target="_blank"', article)

    def test_every_generated_page_has_the_complete_shared_main_menu(self):
        items = json.loads((ROOT / "frontend/src/data/mainNavigation.json").read_text())
        expected = {
            ORIGIN + ("/" if item["to"] == "/" else "/#" + item["to"]) if item.get("to") else ORIGIN + item["href"]
            for item in items if (item.get("to") or item.get("href")) != "/"
        }
        for path in self.pages:
            relative = path.relative_to(BUILD).parent.as_posix()
            route_url = f"{ORIGIN}/{relative}/"
            if relative.startswith("compare/") and self.documents[path].meta.get("canonical") != route_url:
                self.assertLess(path.stat().st_size, 6000, f"Comparison alias stub too large: {path}")
                continue
            source = path.read_text()
            matches = re.findall(r'<nav[^>]*aria-label="Main navigation"[^>]*>(.*?)</nav>', source, re.S)
            self.assertEqual(len(matches), 1, path)
            nav_links = set(Document(matches[0]).links)
            self.assertTrue(expected.issubset(nav_links), f"{path}: missing {sorted(expected - nav_links)}")
            header = re.search(r'<header[^>]*>(.*?)</header>', source, re.S)
            self.assertIsNotNone(header, path)
            self.assertIn(ORIGIN + "/", Document(header.group(1)).links, path)

    def test_navigation_search_index_links_to_existing_canonical_pages(self):
        index = json.loads((BUILD / 'card-search-index.json').read_text())
        self.assertEqual({card['id'] for card in index}, set(ALL_CARD_IDS))
        self.assertTrue((BUILD / 'card-navigation-search.js').stat().st_size)
        for card in index:
            self.assertEqual(set(card), {'id', 'name', 'issuer'})
            self.assertTrue((BUILD / 'cards' / card['id'] / 'index.html').exists())
            issuer_slug = re.sub(r'[^a-z0-9]+', '-', card['issuer'].lower()).strip('-')
            self.assertTrue((BUILD / 'issuers' / issuer_slug / 'index.html').exists())
        for path in self.pages:
            if self.is_comparison_alias(path):
                continue
            source = path.read_text()
            self.assertIn('class="header-search" data-public-search', source, path)
            self.assertIn('class="header-search-field" role="search"', source, path)
            self.assertLess(source.index('class="header-search"'), source.index('class="main-navigation'), path)
            self.assertIn('class="header-menu-toggle" data-public-menu', source, path)
            self.assertIn('data-card-search-index=', source, path)
            self.assertRegex(source, r'/card-navigation-search\.js(?:\?v=[a-f0-9]+)?"', path)

    def test_every_generated_page_has_the_same_complete_footer(self):
        content = json.loads((ROOT / "frontend/src/data/footerContent.json").read_text())
        from public_footer import destination
        canonical_footer_routes = {
            "/": ORIGIN + "/",
            "/quiz": ORIGIN + "/quiz/",
            "/quiz/": ORIGIN + "/quiz/",
            "/cards": ORIGIN + "/catalog/",
            "/cards?mode=compare": ORIGIN + "/compare/",
            "/calculator": ORIGIN + "/calculator/",
            "/reward-calculator": ORIGIN + "/reward-calculator/",
            "/mcc-checker": ORIGIN + "/mcc-checker/",
            "/wallet-picker": ORIGIN + "/wallet-picker/",
            "/wallet-optimizer": ORIGIN + "/wallet-picker/",
            "/lounge-checker": ORIGIN + "/lounge-checker/",
            "/alerts": ORIGIN + "/alerts/",
            "/help/issuers": ORIGIN + "/help/issuers/",
        }
        for source_route, canonical_url in canonical_footer_routes.items():
            self.assertEqual(destination(ORIGIN, source_route), canonical_url, source_route)
        expected = {ORIGIN + "/", "mailto:hi@findmybest.cards"} | {destination(ORIGIN, link["url"]) for group in content["groups"] for link in group["links"]}
        for path in self.pages:
            if self.is_comparison_alias(path):
                continue
            source = path.read_text()
            footers = re.findall(r'<footer[^>]*aria-label="Site footer"[^>]*>(.*?)</footer>', source, re.S)
            self.assertEqual(len(footers), 1, path)
            self.assertEqual(set(Document(footers[0]).links), expected, path)
            self.assertIn(content["description"], footers[0], path)
            self.assertIn(content["notice"], footers[0], path)
            self.assertIn('.customer-footer .customer-footer-grid', source, path)
            self.assertIn(f'src="{ORIGIN}/public-footer.js"', source, path)
        self.assertTrue((BUILD / "public-footer.js").exists())
        guide_footer = Document((BUILD / 'guides/close-credit-card-india/index.html').read_text())
        links = dict(zip(guide_footer.link_texts, guide_footer.links))
        self.assertEqual(links['Close a card'], ORIGIN + '/guides/close-credit-card-india/')
        self.assertEqual(links['Invite-only cards'], ORIGIN + '/guides/invite-only-credit-cards/')
        self.assertEqual(links['Reward & Transfer Calculator'], ORIGIN + '/reward-calculator/')
        self.assertEqual(links['Lounge access checker'], ORIGIN + '/lounge-checker/')

    def test_every_card_has_substantial_sourced_editorial_content(self):
        pages = list((BUILD / "cards").glob("*/index.html"))
        self.assertEqual({path.parent.name for path in pages}, set(ALL_CARD_IDS))
        for path in pages:
            source = path.read_text()
            self.assertIn("FindMyBest.cards editorial view", source)
            self.assertIn("Our take", source)
            self.assertIn("Who it suits", source)
            self.assertIn("Trade-offs to understand", source)
            self.assertIn("FindMyBest.cards verdict", source)
            self.assertIn("Issuer source", source)
            self.assertIn('application/ld+json', source)
            self.assertIn('BreadcrumbList', source)
            self.assertIn('CreditCard', source)
            self.assertNotIn('\"@type\": \"Product\"', source)
            self.assertNotRegex(source.lower(), r"likely to meet|guaranteed approval|approval odds")

    def test_catalog_sources_and_recent_flagship_reviews(self):
        sitemap_path = BUILD / "sitemap.xml"
        sitemap_urls = [
            node.text
            for node in ET.parse(sitemap_path).getroot().iter()
            if node.tag.endswith("loc") and node.text
        ]
        card_urls = [url for url in sitemap_urls if urlparse(url).path.startswith("/cards/")]
        self.assertEqual(set(card_urls), {f"{ORIGIN}/cards/{card_id}/" for card_id in CARD_IDS})
        for card_id in CARD_IDS:
            card = CARDS_BY_ID[card_id]
            self.assertLessEqual(date.fromisoformat(card["verifiedOn"]), date.today(), card_id)
            self.assertTrue(card["sourceUrls"], card_id)
            for source in card["sourceUrls"]:
                self.assertEqual(urlparse(source).scheme, "https", card_id)
                self.assertTrue(urlparse(source).netloc, card_id)

        with (BUILD / "card-terms-data.csv").open(encoding="utf-8-sig", newline="") as handle:
            rows = list(csv.DictReader(handle))
        rows_by_url = {row["card_page_url"]: row for row in rows}
        today = date.today()
        self.assertEqual(len(rows_by_url), 72)
        for url in rows_by_url:
            with self.subTest(url=url):
                self.assertIn(url, card_urls)
                row = rows_by_url[url]
                checked = date.fromisoformat(row["verified_on"])
                age_days = (today - checked).days
                self.assertGreaterEqual(age_days, 0, f"Review date is in the future: {row['card_id']}")
                self.assertLessEqual(age_days, 60, f"Issuer-source review is stale: {row['card_id']}")

                sources = json.loads(row["official_source_urls"])
                self.assertTrue(sources, f"No issuer source recorded for {row['card_id']}")
                self.assertTrue(
                    all(urlparse(source).scheme == "https" and urlparse(source).netloc for source in sources),
                    f"Every source must be a valid HTTPS URL for {row['card_id']}",
                )

    def test_every_card_has_fee_aware_spend_scenarios_and_mitc_watchouts(self):
        for card_id in CARD_IDS:
            source = (BUILD / "cards" / card_id / "index.html").read_text()
            self.assertNotIn("illustrative effective value", source, card_id)
            if card_id in {"sbi-elite", "sbi-bpcl", "sbi-bpcl-octane", "hdfc-infinia-credit-card", "hdfc-diners-club-black-metal-edition-credit-card"}:
                self.assertIn("Utilities / rent", source)
                self.assertIn("Key MITC watchouts, caps and access conditions", source)
            else:
                self.assertIn(html.escape(CARDS_BY_ID[card_id]["rewardLine"]), source, card_id)
                self.assertIn("Full cost including 18% GST", source)
                self.assertIn("Reward limits and conditions", source)
                if CARDS_BY_ID[card_id].get("catalogBatch") == "issuer-coverage-2026-12-25":
                    self.assertIn(html.escape(CARDS_BY_ID[card_id]["rewardCalculationNote"]), source)
                    self.assertNotIn(f"/reward-calculator/?card={card_id}", source)
                else:
                    self.assertIn(f"/reward-calculator/?card={card_id}", source)
        example = (BUILD / "cards/sbi-cashback-sbi/index.html").read_text()
        self.assertIn("₹1,178.82", example)
        self.assertIn("₹16,666.67", example)

    def test_infinia_page_uses_issuer_reward_values_instead_of_generic_yield_examples(self):
        source = (BUILD / "cards/hdfc-infinia-credit-card/index.html").read_text()
        self.assertEqual(Document(source).title, "HDFC Infinia Credit Card: Fees & Benefits | FindMyBest.cards")
        self.assertIn("about 4,000 base points", source)
        self.assertIn("₹1 per point", source)
        self.assertIn("−₹10,750", source)
        self.assertIn("−₹13,550", source)
        self.assertIn("capped at 2,000 points per calendar month", source)
        self.assertIn("10,000 points per month", source)
        self.assertIn("Rent, government transactions, wallet loads and EMI transactions do not earn points", source)
        self.assertIn("70% booking-value limit", source)
        self.assertIn("https://www.hdfc.bank.in/content/dam/hdfcbankpws/in/en/personal-banking/discover-products/cards/credit-cards/personal-mitc/mitc-in-english.pdf", source)
        self.assertNotIn("1% illustrative effective value", source)

    def test_diners_black_metal_page_explains_quarterly_milestones_vs_annual_waiver(self):
        source = (BUILD / "cards/hdfc-diners-club-black-metal-edition-credit-card/index.html").read_text()
        self.assertEqual(Document(source).title, "HDFC Diners Club Black Metal Credit Card | FindMyBest.cards")
        self.assertIn("10,000 bonus Reward Points for each calendar quarter", source)
        self.assertIn("₹8 lakh renewal-fee waiver is measured over 12 months", source)
        self.assertIn("₹2 lakh in each of four calendar quarters", source)
        self.assertIn("₹4 lakh in two calendar quarters", source)
        self.assertIn("20,000 quarterly bonus points", source)
        self.assertIn("Up to ₹20,000 at ₹1 per point", source)
        self.assertIn("75,000 points per calendar month", source)
        self.assertIn("https://www.hdfc.bank.in/credit-cards/diners-club-black-metal-edition-credit-card", source)
        self.assertIn("₹4 lakh quarterly milestone", source)

    def test_bpcl_card_pages_use_fuel_caps_and_current_sbi_fee_rules(self):
        regular = (BUILD / "cards/sbi-bpcl/index.html").read_text()
        octane = (BUILD / "cards/sbi-bpcl-octane/index.html").read_text()
        for source, points, cap_value, annual_value in ((regular, "1,300 points", "₹325", "₹5,100"), (octane, "2,500 points", "₹625", "₹8,700")):
            self.assertIn("At 4 Reward Points = ₹1", source)
            self.assertIn(points, source)
            self.assertIn(cap_value, source)
            self.assertIn(annual_value, source)
            self.assertIn("From 1 December 2026", source)
            self.assertIn("MCCs 5172, 5541, 5542 and 5983", source)
            self.assertIn("https://www.sbicard.com/en/most-important-terms-and-conditions.page", source)
            self.assertIn('Checked <time datetime="2026-12-16">16 Dec 2026</time> against linked issuer or partner sources', source)
            self.assertIn("Do not count travel spend at the BPCL fuel rate", source)

    def test_sbi_elite_page_uses_current_milestones_caps_and_lounge_limits(self):
        source = (BUILD / "cards/sbi-elite/index.html").read_text()
        elite_document = Document(source)
        self.assertEqual(elite_document.title, "SBI Card ELITE: Fees & Lounge Access | FindMyBest.cards")
        self.assertLessEqual(len(elite_document.title), 67)
        self.assertIn("5X dining, grocery and department-store points", elite_document.meta["description"])
        self.assertIn("lounge-access terms", elite_document.meta["description"])
        self.assertIn("10,000 points monthly", source)
        self.assertIn("₹3 lakh eligible annual spend", source)
        self.assertIn("35,000 cumulative milestone points", source)
        self.assertIn("50,000 cumulative milestone points", source)
        self.assertIn("₹12,500 gross", source)
        self.assertIn("₹5,898.82 annual fee with GST", source)
        self.assertIn("one ₹99 + GST statement-redemption fee", source)
        self.assertIn("2 visits per quarter", source)
        self.assertIn("6 complimentary Priority Pass visits", source)
        self.assertIn("only for the member at lounges outside India", source)
        self.assertIn("https://www.sbicard.com/en/cardholder-agreement.page", source)
        self.assertIn("https://www.sbicard.com/en/most-important-terms-and-conditions.page", source)
        self.assertIn("https://www.sbicard.com/en/faq/complimentary-priority-pass-membership.page", source)
        self.assertIn('Checked <time datetime="2026-12-16">16 Dec 2026</time> against linked issuer or partner sources', source)
        self.assertNotIn("1% illustrative effective value", source)

    def test_every_card_has_financial_product_schema_without_invalid_review_markup(self):
        pages = list((BUILD / "cards").glob("*/index.html"))
        self.assertEqual(len(pages), len(ALL_CARD_IDS))
        for path in pages:
            source = path.read_text()
            schema = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', source, re.S)[1])
            product = next(node for node in schema["@graph"] if "CreditCard" in node.get("@type", []))
            self.assertIn("FinancialProduct", product["@type"], path)
            self.assertEqual(product["brand"]["@type"], "BankOrCreditUnion", path)
            self.assertIn("Joining fee:", product["feesAndCommissionsSpecification"], path)
            self.assertIn("Annual fee:", product["feesAndCommissionsSpecification"], path)
            self.assertNotIn("review", product, path)
            self.assertNotIn('"@type": "Review"', json.dumps(schema), path)
            self.assertIn("FindMyBest.cards verdict", source, path)

    def test_titles_descriptions_and_canonicals_are_unique(self):
        canonical_docs = [doc for path, doc in self.documents.items() if doc.meta["canonical"] == f"{ORIGIN}/{path.parent.relative_to(BUILD).as_posix()}/"]
        titles = [doc.title for doc in canonical_docs]
        descriptions = [doc.meta.get("description") for doc in canonical_docs]
        canonicals = [doc.meta.get("canonical") for doc in canonical_docs]
        self.assertNotIn("", titles + descriptions + canonicals)
        self.assertEqual(len(titles), len(set(titles)))
        self.assertEqual(len(descriptions), len(set(descriptions)))
        self.assertEqual(len(canonicals), len(set(canonicals)))
        self.assertTrue(all(url.startswith(f"{ORIGIN}/") and "#" not in url for url in canonicals))

    def test_catalog_hub_links_to_every_indexable_detail_page(self):
        hub = Document((BUILD / "catalog" / "index.html").read_text())
        expected = {doc.meta["canonical"] for path, doc in self.documents.items() if "/cards/" in doc.meta["canonical"] or "/issuers/" in doc.meta["canonical"] or "/categories/" in doc.meta["canonical"]}
        self.assertTrue(expected.issubset(set(hub.links)))

    def test_every_published_category_contains_multiple_real_choices(self):
        for path in (BUILD / "categories").glob("*/index.html"):
            card_links = {link for link in self.documents[path].links if f"{ORIGIN}/cards/" in link}
            self.assertGreaterEqual(len(card_links), 3, path)

    def test_premium_category_explains_fee_and_reward_tradeoffs_with_issuer_sources(self):
        premium_path = BUILD / "categories/premium/index.html"
        premium = Document(premium_path.read_text())
        content = premium_path.read_text()
        self.assertIn("Compare premium fees with the spending needed to use the benefits", content)
        self.assertIn("₹10 lakh eligible annual spend", content)
        self.assertIn("₹4 lakh spend in a calendar quarter", content)
        self.assertIn("₹7.5 lakh and ₹15 lakh", content)
        self.assertIn("https://www.hdfc.bank.in/credit-cards/infinia-credit-card", premium.links)
        self.assertIn("https://www.hdfc.bank.in/credit-cards/diners-club-black-metal-edition-credit-card", premium.links)
        self.assertIn("https://www.axis.bank.in/cards/credit-card/axis-bank-atlas-credit-card", premium.links)
        self.assertIn(f"{ORIGIN}/cards/hdfc-infinia-credit-card/", premium.links)
        self.assertIn(f"{ORIGIN}/cards/hdfc-diners-club-black-metal-edition-credit-card/", premium.links)

    def test_sitemap_and_robots_cover_generated_pages(self):
        sitemap = (BUILD / "sitemap.xml").read_text()
        locations = re.findall(r"<loc>([^<]+)</loc>", sitemap)
        self.assertEqual(len(locations), len(set(locations)))
        for url in locations:
            path = BUILD / (urlparse(url).path.strip("/") + "/index.html")
            if urlparse(url).path == "/":
                path = BUILD / "index.html"
            self.assertTrue(path.is_file(), f"Sitemap URL has no static HTML target: {url}")
            self.assertEqual(Document(path.read_text()).meta.get("canonical"), url)
        robots = (BUILD / "robots.txt").read_text()
        self.assertIn(f"Sitemap: {ORIGIN}/sitemap.xml", robots)
        self.assertIn("Allow: /", robots)
        sitemap_urls = {node.text or "" for node in ET.parse(BUILD / "sitemap.xml").getroot().findall("{*}url/{*}loc")}
        for path, document in self.documents.items():
            relative = path.relative_to(BUILD).parent.as_posix()
            route_url = f"{ORIGIN}/{relative}/"
            expected = (["index, follow, max-image-preview:large"] if route_url in sitemap_urls else ["noindex, follow"])
            self.assertEqual(document.robots, expected, path)

    def test_outbound_handoff_pages_are_noindex_nofollow_and_absent_from_sitemap(self):
        sitemap_urls = {
            node.text or ""
            for node in ET.parse(BUILD / "sitemap.xml").getroot().findall("{*}url/{*}loc")
        }
        handoff_pages = sorted((BUILD / "go").rglob("index.html"))
        self.assertTrue(handoff_pages, "Expected generated /go/ handoff pages")
        for path in handoff_pages:
            relative = path.relative_to(BUILD).parent.as_posix()
            expected_url = f"{ORIGIN}/{relative}/"
            document = Document(path.read_text())
            self.assertEqual(document.robots, ["noindex, nofollow"], expected_url)
            self.assertEqual(document.canonicals, [expected_url], expected_url)
            self.assertNotIn(expected_url, sitemap_urls, expected_url)
        self.assertFalse(
            any(urlparse(url).path.startswith("/go/") for url in sitemap_urls),
            "Sitemap must not contain outbound handoff URLs",
        )

    def test_phase_one_full_build_indexing_hygiene(self):
        sitemap_path = BUILD / "sitemap.xml"
        robots_text = (BUILD / "robots.txt").read_text()
        sitemap_urls = [node.text or "" for node in ET.parse(sitemap_path).getroot().findall("{*}url/{*}loc")]
        sitemap_set = set(sitemap_urls)
        self.assertIn(f"Sitemap: {ORIGIN}/sitemap.xml", robots_text)
        self.assertIn("Allow: /", robots_text)
        self.assertFalse(re.search(r"^\s*Disallow:\s*\S", robots_text, re.I | re.M), robots_text)

        sitemap_titles, sitemap_descriptions = [], []
        html_files = sorted(BUILD.rglob("*.html"))
        self.assertTrue(html_files)
        alias_paths = set()
        for comparison_path in (BUILD / "compare").glob("*/index.html"):
            comparison_doc = Document(comparison_path.read_text())
            relative = comparison_path.relative_to(BUILD).parent.as_posix()
            route_url = f"{ORIGIN}/{relative}/"
            if comparison_doc.meta.get("canonical") != route_url:
                alias_paths.add(urlparse(route_url).path)

        for path in html_files:
            document = Document(path.read_text())
            relative = path.relative_to(BUILD)
            if relative.as_posix() == "404.html":
                self.assertEqual(document.robots, ["noindex, follow"], "404.html")
                self.assertEqual(document.canonicals, [], "404.html should not declare a canonical")
                continue
            route_path = "/" if relative.as_posix() == "index.html" else f"/{relative.parent.as_posix()}/"
            route_url = f"{ORIGIN}{route_path}"

            # The affiliate hand-off pages are intentionally noindex,nofollow;
            # all other generated documents must use the sitemap boundary.
            if route_path.startswith("/go/"):
                self.assertEqual(document.robots, ["noindex, nofollow"], route_url)
            elif route_url in sitemap_set:
                self.assertEqual(document.robots, ["index, follow, max-image-preview:large"], route_url)
            else:
                self.assertEqual(document.robots, ["noindex, follow"], route_url)

            self.assertEqual(len(document.canonicals), 1, f"Expected one canonical: {route_url}")
            canonical = document.canonicals[0]
            parsed_canonical = urlparse(canonical)
            self.assertEqual(parsed_canonical.scheme, "https", route_url)
            self.assertEqual(parsed_canonical.netloc, urlparse(ORIGIN).netloc, route_url)
            self.assertTrue(parsed_canonical.path.endswith("/"), route_url)
            self.assertFalse(parsed_canonical.query or parsed_canonical.fragment, route_url)
            canonical_relative = unquote(parsed_canonical.path).strip("/")
            canonical_file = BUILD / canonical_relative / "index.html" if canonical_relative else BUILD / "index.html"
            self.assertTrue(canonical_file.is_file(), f"Canonical target is missing: {canonical}")
            if route_url in sitemap_set:
                self.assertEqual(canonical, route_url)
                self.assertEqual(document.robots, ["index, follow, max-image-preview:large"], route_url)
                self.assertTrue(document.title.strip(), route_url)
                self.assertEqual(len(document.descriptions), 1, route_url)
                self.assertTrue(document.descriptions[0].strip(), route_url)
                self.assertTrue("".join(document.h1).strip(), route_url)
                self.assertTrue(document.jsonld_text, f"Missing static JSON-LD: {route_url}")
                for schema_text in document.jsonld_text:
                    json.loads(schema_text)
                sitemap_titles.append(document.title.strip())
                sitemap_descriptions.append(document.descriptions[0].strip())
                self.assertNotIn("noindex", " ".join(document.robots).lower(), route_url)
            if route_path.startswith("/cards/") and route_url not in sitemap_set:
                self.assertEqual(document.robots, ["noindex, follow"], route_url)
            if route_path.startswith("/compare/") and canonical != route_url:
                self.assertEqual(document.robots, ["noindex, follow"], route_url)

            exposed = " ".join([document.title, *document.visible_text, *document.jsonld_text])
            self.assertNotIn("cardiq", exposed.casefold(), f"Retired brand in {route_url}")

            for href in document.links:
                parsed = urlparse(href)
                if parsed.scheme not in ("", "https") or parsed.netloc not in ("", urlparse(ORIGIN).netloc):
                    continue
                path_part = parsed.path
                if not path_part or path_part == "/":
                    continue
                if not path_part.startswith(("/cards/", "/compare/", "/guides/", "/catalog", "/calculator", "/reward-calculator", "/mcc-checker", "/wallet-picker", "/lounge-checker")):
                    continue
                if Path(path_part).suffix:
                    continue
                self.assertTrue(path_part.endswith("/"), f"Internal route link lacks trailing slash in {route_url}: {href}")
                if path_part.startswith("/compare/"):
                    self.assertNotIn(path_part, alias_paths, f"Internal link points to reverse/alias comparison in {route_url}: {href}")

        self.assertEqual(len(sitemap_urls), len(sitemap_set), "Sitemap has duplicate URLs")
        self.assertEqual(len(sitemap_titles), len(set(sitemap_titles)), "Sitemap has duplicate titles")
        self.assertEqual(len(sitemap_descriptions), len(set(sitemap_descriptions)), "Sitemap has duplicate descriptions")

    def test_sitemap_pages_have_distinct_static_content_instead_of_empty_shells(self):
        sitemap_urls = [
            node.text or ""
            for node in ET.parse(BUILD / "sitemap.xml").getroot().findall("{*}url/{*}loc")
        ]
        normalized_bodies = []
        for url in sitemap_urls:
            relative = unquote(urlparse(url).path).strip("/")
            path = BUILD / relative / "index.html" if relative else BUILD / "index.html"
            document = Document(path.read_text())
            words = re.findall(r"[\w₹]+", " ".join(document.visible_text).casefold())
            with self.subTest(url=url):
                self.assertGreaterEqual(
                    len(words),
                    250,
                    f"Sitemap page appears to have an empty or very thin static body: {url}",
                )
                normalized_bodies.append(" ".join(words))
        self.assertEqual(
            len(normalized_bodies),
            len(set(normalized_bodies)),
            "Sitemap contains duplicate visible page bodies",
        )

    def test_indexable_pages_use_static_destinations_for_public_routes(self):
        sitemap_urls = [node.text or "" for node in ET.parse(BUILD / "sitemap.xml").getroot().findall("{*}url/{*}loc")]
        allowed_client_only_routes = set()
        found_hash_routes = set()
        for url in sitemap_urls:
            relative = unquote(urlparse(url).path).strip("/")
            path = BUILD / relative / "index.html" if relative else BUILD / "index.html"
            for href in Document(path.read_text()).links:
                marker = f"{ORIGIN}/#/"
                if not href.startswith(marker):
                    continue
                route = href[len(marker):].split("?", 1)[0].strip("/")
                found_hash_routes.add(route)
                self.assertIn(route, allowed_client_only_routes, f"Use a static canonical link for {href} on {url}")
        self.assertEqual(found_hash_routes, allowed_client_only_routes)

        # React Link elements render anchors too; keep their generated card
        # destinations on the same directory URL shape as static canonicals.
        for source_path in (ROOT / "frontend" / "src").rglob("*.jsx"):
            if source_path.name.endswith(".test.jsx"):
                continue
            source = source_path.read_text()
            attributes = re.finditer(r"\b(?:to|href)\s*=\s*(?:[\"']([^\"']*)[\"']|\{`([^`]*)`\})", source)
            for match in attributes:
                value = match.group(1) if match.group(1) is not None else match.group(2)
                value = value.replace("${process.env.PUBLIC_URL}", "")
                if "/#/" in value:
                    if "/#/cards/" in value:
                        card_route = value.split("/#/cards/", 1)[1].split("?", 1)[0]
                        self.assertTrue(card_route.endswith("/"), f"React card route lacks trailing slash in {source_path}: {value}")
                    continue  # HashRouter state is not a direct public directory URL.
                route = value.split("?", 1)[0].split("#", 1)[0]
                if not route.startswith(("/cards/", "/compare/", "/guides/", "/catalog", "/calculator", "/reward-calculator", "/mcc-checker", "/wallet-picker", "/lounge-checker")):
                    continue
                if Path(route).suffix:
                    continue
                self.assertTrue(route.endswith("/"), f"React internal route lacks trailing slash in {source_path}: {value}")

    def test_alert_and_issuer_tools_have_direct_noindex_static_routes(self):
        route_checks = {
            "alerts": (f"{ORIGIN}/alerts/", f"{ORIGIN}/#/alerts?embedded=1", "Card change alerts"),
            "help/issuers": (f"{ORIGIN}/help/issuers/", f"{ORIGIN}/#/help/issuers?embedded=1", "Indian card issuer contacts and closure help"),
        }
        sitemap = (BUILD / "sitemap.xml").read_text()
        for route, (canonical, iframe, heading) in route_checks.items():
            path = BUILD / route / "index.html"
            self.assertTrue(path.is_file(), f"Missing static client-tool wrapper {route}")
            source = path.read_text()
            document = Document(source)
            self.assertEqual(document.meta.get("canonical"), canonical)
            self.assertEqual(document.robots, ["noindex, follow"])
            self.assertIn(heading.lower(), " ".join(document.visible_text).lower())
            self.assertIn(f'src="{iframe}"', source)
            self.assertNotIn(f"<loc>{canonical}</loc>", sitemap)

    def test_every_sitemap_page_is_reachable_within_two_internal_clicks(self):
        sitemap_urls = [
            node.text or ""
            for node in ET.parse(BUILD / "sitemap.xml").getroot().findall("{*}url/{*}loc")
        ]
        path_to_url = {urlparse(url).path or "/": url for url in sitemap_urls}
        graph = {path: set() for path in path_to_url}

        for source_path in graph:
            relative = source_path.strip("/")
            page_path = BUILD / relative / "index.html" if relative else BUILD / "index.html"
            self.assertTrue(page_path.is_file(), f"Sitemap page is missing: {path_to_url[source_path]}")
            document = Document(page_path.read_text())
            for link in document.links:
                parsed = urlparse(link)
                if parsed.scheme not in ("", "https"):
                    continue
                if parsed.netloc and parsed.netloc.lower() != urlparse(ORIGIN).netloc.lower():
                    continue
                target_path = parsed.path or "/"
                if target_path in path_to_url and target_path != source_path:
                    graph[source_path].add(target_path)

        depths = {"/": 0}
        frontier = ["/"]
        while frontier:
            current = frontier.pop(0)
            for target in graph[current]:
                if target not in depths:
                    depths[target] = depths[current] + 1
                    frontier.append(target)

        unreachable = [path_to_url[path] for path in path_to_url if path not in depths]
        too_deep = [path_to_url[path] for path, depth in depths.items() if depth > 2]
        self.assertFalse(unreachable, f"Sitemap pages cannot be reached from the homepage: {unreachable}")
        self.assertFalse(too_deep, f"Sitemap pages are more than two internal clicks from the homepage: {too_deep}")

    def test_generated_public_pages_have_no_meta_refresh_or_redirect_config(self):
        html_files = [path for path in BUILD.rglob("*.html") if "go" not in path.relative_to(BUILD).parts]
        for path in html_files:
            document = Document(path.read_text())
            self.assertFalse(document.refresh_targets, f"Meta refresh redirect in {path}: {document.refresh_targets}")
        redirect_names = {"_redirects", "vercel.json", "netlify.toml"}
        redirect_files = [path for root in (ROOT, BUILD) for path in root.rglob("*")
                          if path.is_file() and path.name in redirect_names]
        self.assertEqual(redirect_files, [], f"Unreviewed host redirect configuration found: {redirect_files}")

    def test_robots_indexability_boundary_matches_sitemap_exactly(self):
        sitemap_urls = {node.text or "" for node in ET.parse(BUILD / "sitemap.xml").getroot().findall("{*}url/{*}loc")}
        pages = self.pages + [BUILD / "index.html"]
        for path in pages:
            relative = path.relative_to(BUILD).parent.as_posix()
            route_url = f"{ORIGIN}/" if relative == "." else f"{ORIGIN}/{relative}/"
            if route_url in sitemap_urls:
                self.assertEqual(self.documents.get(path, Document(path.read_text())).robots,
                                 ["index, follow, max-image-preview:large"], route_url)
            elif "/go/" not in route_url:
                self.assertEqual(self.documents.get(path, Document(path.read_text())).robots,
                                 ["noindex, follow"], route_url)
        alias = BUILD / "compare" / "hdfc-millennia-vs-sbi-cashback" / "index.html"
        self.assertEqual(Document(alias.read_text()).robots, ["noindex, follow"])
        key = (ROOT / "scripts/data/indexnow-key.txt").read_text().strip()
        key_file = BUILD / f"{key}.txt"
        self.assertEqual(key_file.read_text().strip(), key)

    def test_navigation_data_uses_directory_trailing_slashes(self):
        navigation = json.loads((ROOT / "frontend/src/data/mainNavigation.json").read_text())
        for item in navigation:
            href = item.get("href", "")
            self.assertTrue(href == "/" or href.endswith("/"), item)

    def test_internal_generated_links_use_trailing_slashes_for_directory_pages(self):
        host = urlparse(ORIGIN).netloc
        sitemap_paths = {urlparse(url).path for url in re.findall(r"<loc>([^<]+)</loc>", (BUILD / "sitemap.xml").read_text())}
        for path in self.pages + [BUILD / "index.html"]:
            for href in Document(path.read_text()).links:
                parsed = urlparse(href)
                if parsed.scheme not in ("", "https") or parsed.netloc not in ("", host) or not parsed.path:
                    continue
                target = BUILD / parsed.path.lstrip("/") / "index.html"
                if parsed.path == "/":
                    target = BUILD / "index.html"
                if target.is_file():
                    self.assertTrue(parsed.path == "/" or parsed.path.endswith("/"), f"Missing trailing slash in {path}: {href}")
                if parsed.path in sitemap_paths:
                    self.assertTrue(parsed.path == "/" or parsed.path.endswith("/"), href)

    def test_high_priority_pages_link_to_related_comparisons_and_cards(self):
        for relative in ("catalog/index.html", "compare/index.html"):
            source = (BUILD / relative).read_text()
            block = re.search(r'<section class="discovery-links">(.*?)</section>', source, re.S)
            self.assertIsNotNone(block, relative)
            links = Document(block.group(1)).links
            self.assertGreaterEqual(len(links), 8, relative)
            self.assertLessEqual(len(links), 12, relative)
            self.assertTrue(any("/compare/" in link for link in links), relative)
            self.assertTrue(any("/cards/" in link for link in links), relative)
        for card_id in CARD_IDS:
            source = (BUILD / "cards" / card_id / "index.html").read_text()
            self.assertIn('class="discovery-links"', source, card_id)
            block = re.search(r'<section class="discovery-links">(.*?)</section>', source, re.S)
            self.assertIsNotNone(block, card_id)
            self.assertGreaterEqual(len(Document(block.group(1)).links), 8, card_id)
            self.assertLessEqual(len(Document(block.group(1)).links), 12, card_id)
            self.assertIn("Popular cards in this category", block.group(1), card_id)

    def test_news_archive_and_each_advisory_are_static_sitemap_pages(self):
        sitemap = (BUILD / "sitemap.xml").read_text()
        archive_path = BUILD / "guides" / "news" / "index.html"
        self.assertTrue(archive_path.is_file())
        archive = Document(archive_path.read_text())
        self.assertEqual(archive.meta["canonical"], f"{ORIGIN}/guides/news/")
        self.assertIn(f"<loc>{ORIGIN}/guides/news/</loc>", sitemap)
        for item in json.loads((ROOT / "frontend/src/data/cardNews.json").read_text()):
            if not item.get("active"):
                continue
            path = BUILD / "guides" / "news" / item["id"] / "index.html"
            self.assertTrue(path.is_file(), path)
            document = Document(path.read_text())
            expected = f"{ORIGIN}/guides/news/{item['id']}/"
            self.assertEqual(document.meta["canonical"], expected)
            self.assertIn(f"<loc>{expected}</loc>", sitemap)
            self.assertIn(item["sourceUrl"], path.read_text())

    def test_generated_internal_links_resolve_to_generated_pages(self):
        generated = {document.meta["canonical"] for document in self.documents.values()}
        generated.add(f"{ORIGIN}/")
        for path, document in self.documents.items():
            for link in document.links:
                if link.startswith(f"{ORIGIN}/") and "#" not in link:
                    if urlparse(link).path.startswith('/go/'):
                        target = BUILD / urlparse(link).path.strip('/') / 'index.html'
                        self.assertTrue(target.is_file(), link)
                        self.assertIn('content="noindex, nofollow"', target.read_text())
                    elif urlparse(link).path in ("/card-terms-data.csv", "/indian-mcc-codes.json"):
                        target_name = urlparse(link).path.lstrip("/")
                        self.assertTrue((BUILD / target_name).is_file(), link)
                    else:
                        self.assertIn(link.split("?", 1)[0], generated, f"Broken generated link in {path}: {link}")

    def test_methodology_discloses_sources_automation_and_revenue(self):
        source = (BUILD / "methodology" / "index.html").read_text().lower()
        for disclosure in ("sources and updates", "structured editorial assessment", "earn revenue", "cannot pay to increase"):
            self.assertIn(disclosure, source)

    def test_methodology_publishes_source_linked_flagship_card_dataset(self):
        source = (BUILD / "methodology" / "index.html").read_text()
        self.assertIn(f'href="{ORIGIN}/card-terms-data.csv"', source)
        self.assertIn("row-level verification dates", source)
        self.assertIn("distinct official source URLs", source)
        dataset_path = BUILD / "card-terms-data.csv"
        self.assertTrue(dataset_path.is_file())
        with dataset_path.open(encoding="utf-8-sig", newline="") as dataset_file:
            rows = list(csv.DictReader(dataset_file))
        sitemap = [node.text or "" for node in ET.parse(BUILD / "sitemap.xml").getroot().findall("{*}url/{*}loc")]
        sitemap_cards = {url for url in sitemap if "/cards/" in url}
        self.assertNotIn(f"{ORIGIN}/card-terms-data.csv", sitemap)
        self.assertLessEqual({row["card_page_url"] for row in rows}, sitemap_cards)
        self.assertEqual(len(rows), 72)
        for row in rows:
            self.assertTrue(row["verified_on"], row["card_id"])
            self.assertTrue(row["reward_summary"], row["card_id"])
            self.assertTrue(json.loads(row["official_source_urls"]), row["card_id"])
            self.assertTrue(row["card_page_url"].endswith("/"), row["card_id"])

    def test_calculator_has_indexable_intent_and_honest_limitations(self):
        source = (BUILD / "calculator" / "index.html").read_text().lower()
        for phrase in ("credit card value calculator for india", "annual fees", "reward caps", "no login"):
            self.assertIn(phrase, source)
        for phrase in ("how to estimate annual card value", "illustrative 2% effective reward value", "₹1,220", "₹4,820", "₹1,180", "does not include joining fees, gst on fees or interest"):
            self.assertIn(phrase.lower(), source)
        self.assertIn('title="findmybest.cards credit card value calculator"', source)
        self.assertIn(f'src="{ORIGIN}/#/calculator?embedded=1"', source)
        self.assertNotIn('scrolling="no"', source)
        self.assertIn("resizeobserver", source)
        self.assertIn("root.getboundingclientrect().height", source)
        self.assertIn("height:760px", source)
        self.assertNotIn("math.max(760", source)
        self.assertNotIn(f'href="{ORIGIN}/#/calculator"', source)
        self.assertIn(f'href="{ORIGIN}/calculator/"', source)

    def test_comparisons_are_substantial_editorial_pairs_with_deep_links(self):
        pages = list((BUILD / "compare").glob("*/index.html"))
        self.assertGreaterEqual(len(pages), 50)
        for path in pages:
            if self.is_comparison_alias(path):
                self.assertLess(path.stat().st_size, 6000, path)
                continue
            source = path.read_text()
            self.assertIn("Key decision", source)
            self.assertIn("Renewal fee + GST", source)
            self.assertIn("Joining fee + GST", source)
            self.assertIn("FindMyBest.cards view", source)
            self.assertIn(f'href="{ORIGIN}/compare/"', source)
            self.assertNotIn(f'href="{ORIGIN}/#/cards?compare=', source)
            self.assertIn('"@type": "ItemList"', source)
            self.assertIn("Related comparisons and card research", source, path)
            if "data-comparison-calculator" in source:
                for phrase in ("Quick winner verdict by spend profile", "Low spend", "Mid spend", "High spend", "Break-even and fee-waiver math"):
                    self.assertIn(phrase, source, path)
            else:
                self.assertIn("Full membership costs including 18% GST when charged", source, path)
                self.assertNotIn('id="monthly-spend"', source, path)
                self.assertNotIn("No verified rupee winner", source, path)
            self.assertIn("/calculator/?card=", source, path)
            self.assertIn("/reward-calculator/", source, path)

    def test_updates_distinguish_verification_from_launch_dates(self):
        hub = (BUILD / "updates" / "index.html").read_text().lower()
        for phrase in ("catalogue source-check history", "source-check date", "does not mean a product launched", "sourced credit-card news archive"):
            self.assertIn(phrase, hub)
        self.assertIn("<table", hub)
        self.assertIn(f'href="{ORIGIN}/methodology/"', hub)
        pages = list((BUILD / "updates").glob("*/index.html"))
        self.assertGreaterEqual(len(pages), 1)
        for path in pages:
            source = path.read_text().lower()
            self.assertIn("verification date", source)
            self.assertIn("not necessarily a product launch", source)

    def test_short_guide_pages_now_answer_distinct_reader_questions(self):
        launch = Document((BUILD / "guides/new-credit-cards/index.html").read_text())
        for phrase in ("announced cards and access status", "changes to existing cards", "six checks before applying", "limited-time offer"):
            self.assertIn(phrase, " ".join(launch.visible_text).lower())
        self.assertTrue(any("/guides/news/" in link for link in launch.links))
        self.assertTrue(any(link.startswith("https://") and "=" not in link for link in launch.links))

        access = Document((BUILD / "guides/invite-only-credit-cards/index.html").read_text())
        access_text = " ".join(access.visible_text).lower()
        for phrase in ("how access routes differ", "invitation-based", "existing relationship", "partner or branch channel", "customer-segment requirement", "questions to ask the issuer"):
            self.assertIn(phrase, access_text)
        self.assertIn(f'{ORIGIN}/restricted-cards/', access.links)
        self.assertGreaterEqual(len(access.links), 8)

    def test_lounge_hub_explains_access_limits(self):
        source = (BUILD / "lounges" / "index.html").read_text().lower()
        for phrase in ("airport lounge credit cards", "airport", "terminal", "spend thresholds", "issuer terms"):
            self.assertIn(phrase, source)

    def test_restricted_hub_separates_discovery_from_eligibility(self):
        source = (BUILD / "restricted-cards" / "index.html").read_text().lower()
        for phrase in ("invite-only", "restricted", "excluded from the findmybest.cards general quiz", "does not guarantee approval", "issuing bank decides"):
            self.assertIn(phrase, source)
        self.assertIn(f'href="{ORIGIN}/guides/invite-only-credit-cards/"', source)

    def test_guides_cover_high_intent_discovery_journeys(self):
        pages = list((BUILD / "guides").glob("*/index.html"))
        slugs = {path.parent.name for path in pages}
        expected = {
            "new-credit-cards", "invite-only-credit-cards", "close-credit-card-india",
            "best-cashback-credit-cards-india", "best-lifetime-free-credit-cards-india",
            "best-travel-credit-cards-india", "best-fuel-credit-cards-india",
            "best-rupay-upi-credit-cards-india", "best-first-credit-cards-india",
        }
        self.assertTrue(expected.issubset(slugs))
        combined = " ".join(path.read_text().lower() for path in pages)
        for phrase in ("launch", "invitation-only", "close a credit card", "official closure channel"):
            self.assertIn(phrase, combined)

    def test_every_guide_has_an_explicit_home_link(self):
        pages = [BUILD / "guides" / "index.html", *(BUILD / "guides").glob("*/index.html")]
        self.assertGreater(len(pages), 1)
        for path in pages:
            source = path.read_text()
            self.assertIn(">Home</a>", source, path)
            self.assertIn(f'href="{ORIGIN}/"', source, path)

    def test_journal_lists_editorial_guides_without_closure_articles(self):
        path = BUILD / "guides" / "index.html"
        source = path.read_text()
        schema = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', source, re.S).group(1))
        self.assertEqual(schema["@type"], "Blog")
        expected_guides = {f"{ORIGIN}/guides/{page.parent.name}/" for page in (BUILD / "guides").glob("*/index.html") if not page.parent.name.startswith(("close-", "news"))}
        expected_comparisons = {self.documents[page].meta["canonical"] for page in (BUILD / "compare").glob("*/index.html")}
        self.assertEqual({post["url"] for post in schema["blogPost"]}, expected_guides)
        self.assertTrue((expected_guides | expected_comparisons).issubset(set(self.documents[path].links)))
        self.assertEqual(source.count("<h1>"), 1)
        self.assertIn('Credit card guides', source)
        self.assertIn('aria-label="Search guides"', source)
        self.assertIn('aria-label="Filter guides by topic"', source)
        self.assertIn('aria-live="polite"', source)

    def test_invite_only_page_includes_infinia_and_excludes_relationship_cards(self):
        source = (BUILD / "restricted-cards" / "index.html").read_text()
        self.assertIn('HDFC Bank INFINIA Metal Edition', source)
        self.assertNotIn('HSBC Premier', source)
        self.assertNotIn('Shaurya SBI Card', source)

    def test_article_metadata_identifies_author_publisher_and_page(self):
        for path in (BUILD / "guides").rglob("index.html"):
            if path in (BUILD / "guides" / "index.html", BUILD / "guides" / "news" / "index.html"):
                continue
            source = path.read_text()
            schema = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', source, re.S).group(1))
            articles = [node for node in schema.get("@graph", [schema]) if node.get("@type") == "Article"]
            self.assertTrue(articles, path)
            for node in articles:
                self.assertEqual(node["author"]["url"], f"{ORIGIN}/methodology/")
                self.assertEqual(node["publisher"]["name"], "FindMyBest.cards")
                self.assertEqual(node["mainEntityOfPage"]["@id"], self.documents[path].meta["canonical"])
            self.assertIn('property="og:type" content="article"', source)

    def test_news_archive_links_to_every_advisory_article(self):
        archive = Document((BUILD / "guides" / "news" / "index.html").read_text())
        for item in json.loads((ROOT / "frontend/src/data/cardNews.json").read_text()):
            if not item.get("active"):
                continue
            url = f"{ORIGIN}/guides/news/{item['id']}/"
            self.assertIn(url, archive.links)
            path = BUILD / "guides" / "news" / item["id"] / "index.html"
            source = path.read_text()
            schema = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', source, re.S).group(1))
            self.assertEqual(schema["@type"], "Article")
            self.assertEqual(schema["url"], url)
            self.assertIn(item["sourceUrl"], source)
            for official_source in item.get("officialSources", []):
                self.assertIn(official_source["url"], source)

    def test_newest_launch_notice_is_hdfc_pixel_times(self):
        items = json.loads((ROOT / "frontend/src/data/cardNews.json").read_text())
        newest = max((item for item in items if item.get("active") and item.get("status") == "announcement"), key=lambda item: item["verifiedOn"])
        self.assertEqual(newest["id"], "hdfc-pixel-times-launch-dec-2026")
        self.assertEqual(newest["sourceUrl"], "https://hdfcbank.timespixel.in/")
        self.assertIn("launched PIXEL Times on 9 Dec 2026", newest["summary"])
        self.assertIn("limited-period lifetime-free offer", newest["summary"])

    def test_article_library_is_visible_before_news(self):
        source = (BUILD / "guides" / "index.html").read_text()
        self.assertLess(source.index('class="top-news"'), source.index('id="all-guides"'))
        self.assertLess(source.index('data-topic="Choosing a card"'), source.index('data-topic="Card comparisons"'))
        self.assertIn('id="show-all-comparisons"', source)
        self.assertIn('All articles &amp; guides', source)
        self.assertIn('data-filter="Card comparisons"', source)
        self.assertIn('Read the comparison', source)
        self.assertGreaterEqual(source.count('class="post-card" data-topic='), 8)
        news_block = re.search(r'<section class="top-news".*?</section>', source, re.S).group(0)
        self.assertIn(f'{ORIGIN}/guides/news/', news_block)
        self.assertNotIn('target="_blank"', news_block)

    def test_journal_articles_have_one_heading_and_related_reading(self):
        for path in (BUILD / "guides").glob("*/index.html"):
            if path.parent.name == "news":
                continue
            source = path.read_text()
            self.assertEqual(source.count("<h1>"), 1, path)
            self.assertIn('class="reading-wrap"', source)
            self.assertIn('aria-labelledby="related-title"', source)
            self.assertIn("min read", source)
            expected_crumb = (
                "← Card closure guide"
                if path.parent.name.startswith("close-") and path.parent.name != "close-credit-card-india"
                else "← All guides"
            )
            self.assertIn(expected_crumb, source, path)
        closure_hub = (BUILD / "guides" / "close-credit-card-india" / "index.html").read_text()
        self.assertNotIn("1 min read", closure_hub)
        news_article = (BUILD / "guides" / "news" / "sbi-google-pay-flex-emi-dec-2026" / "index.html").read_text()
        self.assertIn("← All news &amp; updates", news_article)
        self.assertNotIn("<h2>What changed</h2>", news_article)
        alerts_html = (BUILD / "alerts" / "index.html").read_text()
        alerts_nav = re.search(r'<nav[^>]*aria-label="Main navigation".*?</nav>', alerts_html, re.S).group(0)
        self.assertNotIn('aria-current="page"', alerts_nav)
        card_html = (BUILD / "cards" / "sbi-cashback-sbi" / "index.html").read_text()
        self.assertNotIn(".json", card_html.split('id="sources"')[-1].split("</section>")[0])
        self.assertNotIn("FindMyBest.cards%20%E2%80%94%20FindMyBest.cards", card_html)
        compare_hub = (BUILD / "compare" / "index.html").read_text()
        self.assertNotIn("before GST", compare_hub)

    def test_best_card_guides_are_sourced_substantial_and_not_paid_rankings(self):
        pages = list((BUILD / "guides").glob("best-*/index.html"))
        self.assertGreaterEqual(len(pages), 6)
        for path in pages:
            source = path.read_text()
            document = self.documents[path]
            card_links = {link for link in document.links if f"{ORIGIN}/cards/" in link}
            self.assertGreaterEqual(len(card_links), 3, path)
            for link in card_links:
                card_id = link.split("/cards/", 1)[1].strip("/")
                card = CARDS_BY_ID[card_id]
                self.assertTrue(card.get("active", True), card_id)
                self.assertTrue(card.get("applicationsOpen", True), card_id)
                self.assertIsNone(restricted_access(card), card_id)
            self.assertIn("How to choose", source)
            self.assertIn("Check before applying", source)
            self.assertIn("not from best to worst", source)
            self.assertIn("No issuer can pay to improve its position", source)
            self.assertIn('"@type": "ItemList"', source)

    def test_verified_issuers_have_specific_credit_card_closure_guides(self):
        support = json.loads((ROOT / "frontend" / "src" / "data" / "issuerSupport.json").read_text())
        issuer_sections = set()
        for issuer in support:
            slug = "close-" + "-".join(part for part in "".join(char.lower() if char.isalnum() else " " for char in issuer["issuer"]).split()) + "-credit-card"
            source = (BUILD / "guides" / slug / "index.html").read_text().lower()
            self.assertIn(f'{issuer["issuer"].lower()} closure route', source)
            self.assertIn("before and after you submit the request", source)
            self.assertIn("official customer support", source)
            self.assertIn(issuer["supportUrl"].lower(), source)
            self.assertIn("blocking a card and closing its credit account are different actions", source)
            self.assertIn(issuer["checkedOn"].lower(), source)
            for detail in issuer.get("procedure", []) + issuer.get("watchouts", []):
                self.assertIn(html.escape(detail).lower(), source)
            for official_source in issuer.get("additionalSources", []):
                self.assertIn(html.escape(official_source["url"], quote=True).lower(), source)
            issuer_sections.add(" ".join(issuer.get("procedure", []) + issuer.get("watchouts", [])))
        self.assertEqual(len(issuer_sections), len(support), "Issuer closure pages must carry distinct, source-backed details")

    def test_every_public_page_has_social_sharing_for_its_canonical_url(self):
        for path, document in self.documents.items():
            relative = path.relative_to(BUILD).parent.as_posix()
            route_url = f"{ORIGIN}/{relative}/"
            if relative.startswith("compare/") and document.meta.get("canonical") != route_url:
                continue
            source = path.read_text()
            encoded = document.meta["canonical"].replace(":", "%3A").replace("/", "%2F")
            self.assertIn("https://wa.me/", source)
            self.assertIn("https://twitter.com/intent/tweet", source)
            self.assertIn("https://www.facebook.com/sharer/sharer.php", source)
            self.assertIn(encoded, source)

    def test_batch_three_dedupe_and_compact_hubs(self):
        infinia = (BUILD / "cards" / "hdfc-infinia-credit-card" / "index.html").read_text()
        popular_block = re.search(r'<section class="discovery-links">(.*?)</section>', infinia, re.S).group(1)
        similar_block = re.search(r'<h3>Similar cards to consider</h3><ul>(.*?)</ul>', infinia, re.S)
        if similar_block:
            popular_ids = set(re.findall(r'/cards/([^/]+)/', popular_block))
            similar_ids = set(re.findall(r'/cards/([^/]+)/', similar_block.group(1)))
            self.assertFalse(popular_ids & similar_ids, f"Overlapping peers on Infinia: {popular_ids & similar_ids}")
        self.assertIn('class="card-breadcrumb"', infinia)
        self.assertIn('class="card-checked"', infinia)
        sbi_cb = (BUILD / "cards" / "sbi-cashback-sbi" / "index.html").read_text()
        self.assertIn("Issuer source (", sbi_cb)
        self.assertNotIn("/categories/insurance/", sbi_cb.split('id="sources"')[-1].split("discovery-links")[0])
        hdfc_issuer = (BUILD / "issuers" / "hdfc-bank" / "index.html").read_text()
        self.assertNotIn('placeholder="e.g. SBI Cashback"', hdfc_issuer)
        self.assertIn("How to close a HDFC Bank card", hdfc_issuer)
        utkarsh = (BUILD / "issuers" / "utkarsh-small-finance-bank" / "index.html").read_text()
        self.assertNotIn("<table>", utkarsh)
        restricted = (BUILD / "restricted-cards" / "index.html").read_text()
        self.assertIn("<table>", restricted)
        self.assertNotIn("FindMyBest.cards’s", restricted)
        update_log = (BUILD / "updates" / "2026-12-25" / "index.html").read_text()
        self.assertIn("<table>", update_log)
        self.assertIn("25 Dec 2026", update_log)
        catalog_html = (BUILD / "catalog" / "index.html").read_text()
        self.assertIn('data-initial-limit="24"', catalog_html)
        self.assertNotIn("FindMyBest.cards’s", catalog_html)
        travel_html = (BUILD / "categories" / "travel" / "index.html").read_text()
        self.assertNotIn("choosing rewards you can use on a trip guide", travel_html.lower())
        close_hdfc = (BUILD / "guides" / "close-hdfc-bank-credit-card" / "index.html").read_text()
        self.assertEqual(close_hdfc.count("Official HDFC Bank closure guidance"), 1)
        close_hub = (BUILD / "guides" / "close-credit-card-india" / "index.html").read_text()
        related_section = close_hub.split('id="related-title"')[-1]
        self.assertNotIn("close-hdfc-bank-credit-card", related_section)

        infinia_vs_magnus = (BUILD / "compare" / "hdfc-infinia-vs-axis-magnus" / "index.html").read_text()
        self.assertNotIn("Application unsuccessful?", infinia_vs_magnus)
        self.assertIn("cta--secondary", infinia_vs_magnus)
        sbi_vs_mill = (BUILD / "compare" / "sbi-cashback-vs-hdfc-millennia" / "index.html").read_text()
        self.assertIn("Same restriction as", sbi_vs_mill)
        self.assertNotIn("<p></p>", sbi_vs_mill)

    def test_homepage_has_canonical_metadata_and_a_non_javascript_catalogue_path(self):
        source = (BUILD / "index.html").read_text()
        document = Document(source)
        self.assertEqual(document.meta.get("canonical"), f"{ORIGIN}/")
        self.assertIn(f'href="{ORIGIN}/catalog/"', source)


if __name__ == "__main__":
    unittest.main()
