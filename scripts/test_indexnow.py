#!/usr/bin/env python3
import json
import unittest
from urllib.request import Request

from submit_indexnow import submit


class Response:
    def __init__(self, body=b"", status=200):
        self.body = body
        self.status = status

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self):
        return self.body


class IndexNowTests(unittest.TestCase):
    def test_submits_urls_from_the_sitemap_with_key_location(self):
        submitted = {}
        sitemap = b'''<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
          <url><loc>https://findmybest.cards/</loc></url>
          <url><loc>https://findmybest.cards/catalog/</loc></url>
        </urlset>'''

        def fake_open(request, timeout):
            self.assertEqual(timeout, 30)
            if isinstance(request, str):
                self.assertEqual(request, "https://findmybest.cards/sitemap.xml")
                return Response(sitemap)
            self.assertIsInstance(request, Request)
            submitted.update(json.loads(request.data))
            return Response(status=200)

        submit("https://findmybest.cards", "0123456789abcdef", open_url=fake_open)
        self.assertEqual(submitted["host"], "findmybest.cards")
        self.assertEqual(submitted["key"], "0123456789abcdef")
        self.assertEqual(submitted["keyLocation"], "https://findmybest.cards/0123456789abcdef.txt")
        self.assertEqual(submitted["urlList"], ["https://findmybest.cards/", "https://findmybest.cards/catalog/"])

    def test_rejects_urls_outside_the_host(self):
        sitemap = b'''<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
          <url><loc>https://example.com/</loc></url>
        </urlset>'''

        def fake_open(_request, timeout):
            return Response(sitemap)

        with self.assertRaisesRegex(ValueError, "outside the configured host"):
            submit("https://findmybest.cards", "0123456789abcdef", open_url=fake_open)


if __name__ == "__main__":
    unittest.main()
