import json
import html
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'backend'))
from comparison_engine import TOP_COMPARISONS, MODEL_SOURCES, ISSUER_RULE_UPDATES, MITC, generateComparisonSeoMeta, estimate, render_comparison_page, known_text, money

CARDS = json.loads((ROOT / 'backend/cards_catalog.json').read_text())
BY_ID = {c['id']:c for c in CARDS}


class ComparisonEngineTests(unittest.TestCase):
    def test_every_approved_comparison_links_each_cards_official_sources(self):
        priority = {frozenset((row['cardA'], row['cardB'])): row for row in TOP_COMPARISONS}
        directed = {
            (card['id'], alternative['id'])
            for card in CARDS
            for alternative in (card.get('editorial') or {}).get('alternatives', [])
            if alternative.get('id') in BY_ID
        }
        pairs = {
            tuple(sorted((left, right)))
            for left, right in directed
            if left != right and (right, left) in directed
        }
        pairs.update(tuple(sorted((row['cardA'], row['cardB']))) for row in TOP_COMPARISONS)
        self.assertGreaterEqual(len(pairs), 100)
        for card_a, card_b in sorted(pairs):
            pair = (card_a, card_b)
            row = priority.get(frozenset(pair)) or {'slug': f'{card_a}-vs-{card_b}'}
            left = BY_ID[row.get('cardA', card_a)]
            right = BY_ID[row.get('cardB', card_b)]
            meta = generateComparisonSeoMeta(left, right, row)
            body, _ = render_comparison_page(left, right, meta, CARDS, row if frozenset(pair) in priority else None)
            for card in (left, right):
                expected = list(card.get('sourceUrls', []))
                issuer_source = MITC.get(card['issuer'], {}).get('url')
                if issuer_source:
                    expected.append(issuer_source)
                expected.extend(url for _, url in MODEL_SOURCES.get(card['id'], []))
                issuer_update = ISSUER_RULE_UPDATES.get(card['issuer'])
                if issuer_update:
                    expected.append(issuer_update['source'][1])
                for url in expected:
                    if url.lower().split('?')[0].endswith('.json'):
                        continue
                    self.assertIn(html.escape(url, quote=True), body, f'{meta["slug"]} omits {url}')

    def test_sbi_comparisons_disclose_december_fuel_and_transport_fee(self):
        sbi = next(card for card in CARDS if card['issuer'] == 'SBI Card')
        other = next(card for card in CARDS if card['issuer'] != 'SBI Card')
        row = {'slug': f'{sbi["id"]}-vs-{other["id"]}'}
        body, _ = render_comparison_page(sbi, other, generateComparisonSeoMeta(sbi, other, row), CARDS)
        self.assertIn('Effective 1 December 2026', body)
        self.assertIn('₹30,000', body)
        self.assertIn('₹50,000', body)
        self.assertIn('https://www.sbicard.com/en/customer-notices.page', body)

    def test_au_zenith_plus_comparisons_do_not_repeat_obsolete_forex_markup(self):
        au = BY_ID['au-zenith-plus-credit-card']
        other = BY_ID['sbi-elite']
        row = {'slug': f'{au["id"]}-vs-{other["id"]}'}
        body, _ = render_comparison_page(au, other, generateComparisonSeoMeta(au, other, row), CARDS)
        self.assertIn('Effective 1 December 2026, zero (0%) forex markup', body)
        self.assertNotIn('0.99% foreign-currency markup', body)
        self.assertNotIn('does not state an effective date', body)
        self.assertIn('https://www.au.bank.in/about-us/media-centre', body)
        self.assertIn('Press-Release-AU-Small-Finance-Bank-Enhances-Travel-Benefits', body)

    def test_magnus_comparison_qualifies_upcoming_reward_and_fee_changes(self):
        row = next(row for row in TOP_COMPARISONS if row['slug'] == 'hdfc-infinia-vs-axis-magnus')
        left, right = BY_ID[row['cardA']], BY_ID[row['cardB']]
        meta = generateComparisonSeoMeta(left, right, row)
        body, _ = render_comparison_page(left, right, meta, CARDS, row)
        self.assertIn('24 EDGE points per ₹200', body)
        self.assertIn('1 January 2027', body)
        self.assertIn('1 July 2027', body)
        self.assertIn('2% foreign-currency transaction fee', body)
        self.assertIn('₹50,000 eligible spend in the previous 3 calendar months', body)

    def test_priority_routes_reference_real_products(self):
        self.assertGreaterEqual(len(TOP_COMPARISONS),20)
        self.assertEqual(len({row['slug'] for row in TOP_COMPARISONS}),len(TOP_COMPARISONS))
        for row in TOP_COMPARISONS:
            a,b=BY_ID[row['cardA']],BY_ID[row['cardB']]
            meta=generateComparisonSeoMeta(a,b,row)
            self.assertEqual(meta['title'],row['title'] if len(row['title']) <= 67 else meta['title'])
            self.assertLessEqual(len(meta['title']), 67)
            self.assertEqual(meta['h1'],row['h1'])
            self.assertEqual(meta['canonicalUrl'],f'https://findmybest.cards/compare/{row["slug"]}/')
            body,schema=render_comparison_page(a,b,meta,CARDS,row)
            self.assertLess(body.index('id="verdict"'),body.index('id="spending"'))
            self.assertLess(body.index('id="spending"'),body.index('id="terms"'))
            both_premium = all((c.get('annualFeeAmount') or 0) >= 5000 for c in (a, b))
            if both_premium:
                self.assertNotIn('id="alternatives"', body)
                self.assertEqual(body.count('subid=fallback_footer_ltf'), 0)
            else:
                self.assertLess(body.index('id="terms"'),body.index('id="alternatives"'))
                self.assertEqual(body.count('subid=fallback_footer_ltf'),2)
            self.assertIn('<table>',body)
            self.assertIn('Insurance premiums',body)
            self.assertEqual(sum(node['@type']=='FinancialProduct' for node in schema['@graph']),2)
            self.assertFalse(any(node['@type']=='FAQPage' for node in schema['@graph']))
            self.assertEqual(body.count('<details><summary>'),4)
            self.assertIn('Frequently asked questions', body)
            self.assertIn('class="comparison-tldr"', body)
            self.assertLess(body.index('class="comparison-tldr"'), body.index('id="verdict"'))
            if row['slug'] == 'sbi-cashback-vs-hdfc-millennia':
                self.assertIn('At ₹30,000/month online spend', meta['metaDescription'])
                self.assertIn('₹6,000/yr', meta['metaDescription'])

    def test_fee_copy_is_explicit_without_taxing_spend_or_rewards(self):
        from financial_copy import fee_copy, explicit_fee_tax
        self.assertEqual(fee_copy({'annualFeeAmount':999,'annualFee':'₹999 + GST (waived at ₹2 lakh spend)'}), '₹999 + 18% GST (waived at ₹2 lakh spend)')
        self.assertEqual(fee_copy({'annualFeeAmount':0,'annualFee':'No annual fee'}), 'No annual fee')
        self.assertEqual(explicit_fee_tax('Earn ₹1,000 cashback on ₹20,000 spend'), 'Earn ₹1,000 cashback on ₹20,000 spend')
        self.assertEqual(explicit_fee_tax('Samsung cashback capped at ₹2,500 monthly and ₹10,000 annually.'), 'Samsung cashback capped at ₹2,500 monthly and ₹10,000 annually.')
        self.assertEqual(explicit_fee_tax('₹999 + 18% GST'), '₹999 + 18% GST')
        self.assertEqual(explicit_fee_tax('₹999 annual fee plus GST'), '₹999 + 18% GST annual fee')
        self.assertEqual(explicit_fee_tax('₹999 annually'), '₹999 + 18% GST annually')
        self.assertEqual(explicit_fee_tax('charging ₹999 annually before GST'), 'charging ₹999 + 18% GST annually')
        self.assertEqual(explicit_fee_tax('₹5,898.82 annual fee including GST'), '₹5,898.82 annual fee including GST')
        self.assertEqual(explicit_fee_tax('₹5,898.82 annual fee inclusive of GST'), '₹5,898.82 annual fee inclusive of GST')
        self.assertEqual(explicit_fee_tax('₹999 annual fee'), '₹999 + 18% GST annual fee')

    def test_legacy_annual_fee_wording_is_normalized_and_idempotent(self):
        from financial_copy import explicit_fee_tax
        for suffix in ('annually', 'annual fee'):
            for tax in ('', ' + 18% GST'):
                with self.subTest(suffix=suffix, tax=tax):
                    source = f'₹5,000{tax} {suffix} before GST'
                    expected = f'₹5,000 + 18% GST {suffix}'
                    self.assertEqual(explicit_fee_tax(source), expected)
                    self.assertEqual(explicit_fee_tax(expected), expected)

    def test_currency_and_evidence_word_boundaries(self):
        self.assertEqual(money(200000), "₹2,00,000.00")
        self.assertEqual(money(-1234.5), "₹-1,234.50")
        self.assertEqual(known_text({"highlights":["Subject to current conditions"]}, ["rent"], "Unknown"), "Unknown")

    def test_calculator_caps_waivers_gst_and_unknowns(self):
        sbi=BY_ID['sbi-cashback-sbi']
        self.assertAlmostEqual(estimate(sbi,10000)['net'],4821.18)
        self.assertEqual(estimate(sbi,40000)['gross'],24000)
        self.assertEqual(estimate(sbi,100000)['gross'],24000)
        self.assertEqual(estimate(sbi,20000)['fee'],0)
        self.assertAlmostEqual(estimate(sbi,20000,year='first')['fee'],1178.82)
        self.assertEqual(estimate(BY_ID['axis-flipkart-axisbank-credit-card'],100000)['gross'],16000)
        self.assertEqual(estimate(BY_ID['hdfc-millennia-credit-card'],100000)['gross'],12000)
        self.assertEqual(estimate(BY_ID['axis-airtel-axis-bank-credit-card'],20000,'utilities')['gross'],0)
        self.assertIsNone(estimate(BY_ID['axis-axis-bank-atlas-credit-card'])['gross'])
        changed={**sbi,'rewardLine':'Updated earn conditions'}
        self.assertIsNone(estimate(changed)['gross'])

    def test_dynamic_titles_are_short_unique_and_have_no_approval_promises(self):
        priority_pairs = {frozenset((row['cardA'], row['cardB'])) for row in TOP_COMPARISONS}
        for a,b in zip(CARDS,CARDS[1:]):
            if frozenset((a['id'],b['id'])) in priority_pairs: continue
            title=generateComparisonSeoMeta(a,b,{'slug':a['id']+'-vs-'+b['id']})['title']
            self.assertLess(len(title),65)
            self.assertNotIn('100% approval', title.lower())


if __name__=='__main__':unittest.main()
