"""Check boundary-sensitive examples and source disclosure in reviewed articles."""
import unittest
import json
import sys
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'backend'))
from comparison_editorial import earn, examples, render_comparison, FLIPKART, NEU, FOOD, REVIEWS, CHECKED
from priority_comparisons import REVIEWS as PRIORITY_REVIEWS, render_priority_comparison, review_for
from comparison_engine import generateComparisonSeoMeta, render_comparison_page


class ComparisonExamplesTests(unittest.TestCase):
    def test_caps_and_upi_app_difference_change_results(self):
        self.assertEqual([(a,b) for _,a,b in examples(FLIPKART)], [(700,700),(4000,4000),(6000,4000)])
        self.assertEqual([(a,b) for _,a,b in examples(NEU)], [(200,200),(50,200),(500,500)])
        self.assertEqual([(a,b) for _,a,b in examples(FOOD)], [(310,300),(650,1500),(600,400)])
        self.assertEqual(earn(80000, '.05', 4000), Decimal('4000'))
        self.assertEqual(earn(80020, '.05', 4000), Decimal('4000'))

    def test_unreviewed_comparison_does_not_get_generic_example_content(self):
        self.assertEqual(render_comparison('unreviewed', {}, {}), '')

    def test_each_review_discloses_sources_and_excludes_fees_from_gross_examples(self):
        for slug, review in REVIEWS.items():
            source = render_comparison(slug, {'name':'Card A'}, {'name':'Card B'})
            self.assertIn('Sources for this comparison', source)
            self.assertTrue('before fees and taxes' in source or 'before card fees and tax' in source)
            self.assertIn(review.get('checked', CHECKED), source)
            self.assertIn('scope="row"', source)
            for _, url in review['sources']:
                self.assertIn(url.replace('&','&amp;'), source)

    def test_priority_comparisons_use_sources_and_preserve_canonicals(self):
        cards = json.loads((ROOT / 'backend/cards_catalog.json').read_text())
        by_id = {card['id']: card for card in cards}
        self.assertEqual(len(PRIORITY_REVIEWS), 7)
        for (left_id, right_id), review in PRIORITY_REVIEWS.items():
            with self.subTest(pair=(left_id, right_id)):
                left, right = by_id[left_id], by_id[right_id]
                self.assertEqual(review_for(right, left)[1], review)
                section = render_priority_comparison(left, right)
                self.assertIn('id="priority-decision"', section)
                self.assertIn('Worked example', section)
                self.assertIn('Terms reviewed', section)
                for _, url in review['sources']:
                    self.assertIn(url.replace('&', '&amp;'), section)
                meta = generateComparisonSeoMeta(left, right)
                body, _ = render_comparison_page(left, right, meta, cards,
                    {'note': review['summary']}, decision_extra=section)
                self.assertEqual(body.count('id="priority-decision"'), 1)
                self.assertIn(meta['canonicalUrl'].split('/compare/')[1], meta['canonicalUrl'])
        self.assertEqual(render_priority_comparison({'id': 'unknown'}, {'id': 'other'}), '')


if __name__ == '__main__':
    unittest.main()
