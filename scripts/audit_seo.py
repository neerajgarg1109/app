#!/usr/bin/env python3
"""Read-only audit of every sitemap URL in a generated FindMyBest.cards build."""
import argparse
from collections import Counter
from html.parser import HTMLParser
import json
from pathlib import Path
from urllib.parse import urlparse, unquote, urljoin
import xml.etree.ElementTree as ET


class Page(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.title = ''
        self.in_title = False
        self.canonicals = []
        self.description = []
        self.robots = []
        self.headings = 0
        self.links = []
        self.schemas = []
        self.json_text = None
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'title': self.in_title = True
        if tag == 'h1': self.headings += 1
        if tag == 'link' and a.get('rel') == 'canonical': self.canonicals.append(a.get('href'))
        if tag == 'meta' and a.get('name') == 'description': self.description.append(a.get('content', ''))
        if tag == 'meta' and a.get('name', '').lower() == 'robots': self.robots.append(a.get('content', ''))
        if tag == 'a' and a.get('href'): self.links.append(a['href'])
        if tag == 'script' and a.get('type') == 'application/ld+json': self.json_text = ''

    def handle_data(self, data):
        if self.in_title: self.title += data
        if self.json_text is not None: self.json_text += data

    def handle_endtag(self, tag):
        if tag == 'title': self.in_title = False
        if tag == 'script' and self.json_text is not None:
            self.schemas.append(json.loads(self.json_text))
            self.json_text = None


def audit(build):
    urls = [node.text for node in ET.parse(build / 'sitemap.xml').findall('{*}url/{*}loc')]
    if not urls:
        return {'sitemap_urls_checked': 0, 'orphan_urls': [], 'errors': ['Sitemap contains no URLs'], 'warnings': []}
    origin = urlparse(urls[0]).netloc
    errors, warnings, titles, descriptions = [], [], [], []
    linked_urls = set()
    # Check the inventory independently. A sitemap can be perfectly valid
    # even when a selection bug has suppressed most of the catalog.
    inventory = build / 'catalog-manifest.json'
    noindex_urls = set()
    if inventory.is_file():
        manifest = json.loads(inventory.read_text())
        root = manifest['origin'].rstrip('/')
        noindex_urls = set(manifest.get('noindex_urls') or [])
        expected = {f'{root}/cards/{card_id}/' for card_id in manifest['card_ids']}
        expected.update(manifest['comparison_urls'])
        for section in ('categories', 'issuers', 'guides'):
            expected.update(f'{root}/{p.parent.relative_to(build).as_posix()}/'
                            for p in (build / section).rglob('index.html'))
        for url in sorted(expected.difference(urls, noindex_urls)):
            errors.append(f'Maintained page missing from sitemap: {url}')
    def local_path(url):
        path = unquote(urlparse(url).path).lstrip('/')
        target = build / path
        return target / 'index.html' if not Path(path).suffix else target
    for url in urls:
        parsed_url = urlparse(url)
        if parsed_url.scheme != 'https' or parsed_url.netloc != origin or parsed_url.query or parsed_url.fragment or not parsed_url.path.endswith('/'):
            errors.append(f'Invalid sitemap URL format: {url}')
        target = local_path(url)
        if not target.is_file():
            errors.append(f'Missing sitemap target: {url}')
            continue
        try:
            page = Page(target.read_text())
        except (ValueError, OSError) as e:
            errors.append(f'Invalid document or JSON-LD: {url}: {e}')
            continue
        if page.canonicals != [url]: errors.append(f'Canonical mismatch: {url}')
        if any('noindex' in directive.lower() for directive in page.robots): errors.append(f'Noindex sitemap target: {url}')
        if not page.title: errors.append(f'Missing title: {url}')
        if len(page.description) != 1 or not page.description[0]: errors.append(f'Missing/duplicate description: {url}')
        if page.headings != 1: errors.append(f'Expected one H1: {url}, found {page.headings}')
        if not page.schemas: errors.append(f'Missing structured data: {url}')
        if len(page.title) > 67: warnings.append(f'Long title ({len(page.title)} characters): {url}')
        titles.append(page.title)
        descriptions.extend(page.description)
        for link in page.links:
            resolved = urljoin(url, link).split('#', 1)[0].split('?', 1)[0]
            if resolved != url:
                linked_urls.add(resolved)
            parsed = urlparse(link)
            if parsed.scheme in ('mailto', 'tel') or parsed.netloc not in ('', origin): continue
            local_url = urljoin(url, link).split('#', 1)[0].split('?', 1)[0]
            local_target = local_path(local_url)
            if not local_target.is_file(): errors.append(f'Broken internal link in {url}: {link}')
    # Check targets outside the sitemap once, independent of traversal order.
    # Application hand-offs, utility pages, and explicitly pruned clones/thin
    # pages declared in catalog-manifest.json can legitimately be noindex.
    for url in sorted(linked_urls.difference(urls)):
        parsed = urlparse(url)
        if parsed.netloc != origin or not parsed.path.startswith(('/cards/', '/categories/', '/issuers/', '/guides/', '/compare/')):
            continue
        target = local_path(url)
        if target.name == 'index.html' and target.is_file():
            if url in noindex_urls:
                try:
                    target_page = Page(target.read_text())
                except (ValueError, OSError) as e:
                    errors.append(f'Invalid noindex document: {url}: {e}')
                    continue
                if not any('noindex' in directive.lower() for directive in target_page.robots):
                    errors.append(f'Expected noindex on declared pruned page: {url}')
                continue
            errors.append(f'Internal research link outside canonical sitemap: {url}')
    for label, values in [('title', titles), ('description', descriptions), ('sitemap URL', urls)]:
        for value, count in Counter(values).items():
            if count > 1: errors.append(f'Duplicate {label} ({count}): {value}')
    orphan_urls = sorted(set(urls) - linked_urls)
    errors.extend(f'No crawlable internal link to sitemap page: {url}' for url in orphan_urls)
    return {'sitemap_urls_checked': len(urls), 'orphan_urls': orphan_urls, 'errors': sorted(set(errors)), 'warnings': warnings}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build', type=Path, default=Path('frontend/build'))
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    result = audit(args.build)
    output = json.dumps(result, indent=2) + '\n'
    if args.output: args.output.write_text(output)
    print(output)
    raise SystemExit(bool(result['errors']))
