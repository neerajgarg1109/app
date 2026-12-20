"""Exercise crawl discovery checks against a small disposable generated site."""
import json
import tempfile
import unittest
from pathlib import Path

from audit_seo import audit


class CrawlDiscoveryTests(unittest.TestCase):
    def check_site(self, home_links, *, catalog=False):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            urls = ['https://cardiq.test/', 'https://cardiq.test/research/']
            if catalog:
                root.joinpath('catalog-manifest.json').write_text(json.dumps({
                    'origin': 'https://cardiq.test', 'card_ids': ['sample'],
                    'comparison_urls': ['https://cardiq.test/compare/sample-vs-other/'],
                }))
                card = root / 'cards' / 'sample'
                card.mkdir(parents=True)
                (card / 'index.html').write_text('<meta name="robots" content="noindex, follow">')
            root.joinpath('sitemap.xml').write_text('<urlset>' + ''.join(f'<url><loc>{u}</loc></url>' for u in urls) + '</urlset>')
            for index, url in enumerate(urls):
                target = root / ('research/index.html' if index else 'index.html')
                target.parent.mkdir(exist_ok=True)
                links = home_links if index == 0 else '<a href="/">Home</a><a href="/research/">Self</a>'
                target.write_text(f'<title>Page {index}</title><meta name="description" content="Description {index}"><link rel="canonical" href="{url}"><script type="application/ld+json">{{"@type":"WebPage"}}</script><h1>Page {index}</h1>{links}')
            return audit(root)

    def test_relative_internal_link_makes_research_discoverable(self):
        result = self.check_site('<a href="/research/">Research</a>')
        self.assertEqual(result['errors'], [])
        self.assertEqual(result['orphan_urls'], [])

    def test_sitemap_and_self_link_do_not_replace_an_incoming_link(self):
        result = self.check_site('<a href="/#research">A fragment on this page</a>')
        self.assertEqual(result['orphan_urls'], ['https://cardiq.test/research/'])
        self.assertTrue(any('No crawlable internal link' in error for error in result['errors']))

    def test_removing_a_card_and_pair_cannot_hide_them_from_the_audit(self):
        result = self.check_site('<a href="/research/">Research</a><a href="/cards/sample/">Sample</a>', catalog=True)
        self.assertIn('Maintained page missing from sitemap: https://cardiq.test/cards/sample/', result['errors'])
        self.assertIn('Maintained page missing from sitemap: https://cardiq.test/compare/sample-vs-other/', result['errors'])
        self.assertIn('Internal research link outside canonical sitemap: https://cardiq.test/cards/sample/', result['errors'])


if __name__ == '__main__':
    unittest.main()
