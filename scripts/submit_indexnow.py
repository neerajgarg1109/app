#!/usr/bin/env python3
"""Submit the currently deployed sitemap URLs to IndexNow."""
import argparse
import json
from urllib.parse import urlparse
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET


def submit(origin, key, *, open_url=urlopen):
    origin = origin.rstrip("/")
    parsed_origin = urlparse(origin)
    if parsed_origin.scheme != "https" or not parsed_origin.netloc:
        raise ValueError("IndexNow origin must be an absolute HTTPS origin")
    if not key or any(char not in "0123456789abcdefABCDEF-" for char in key) or not 8 <= len(key) <= 128:
        raise ValueError("IndexNow key must be 8–128 hexadecimal characters or dashes")

    with open_url(f"{origin}/sitemap.xml", timeout=30) as response:
        sitemap = ET.fromstring(response.read())
    urls = [node.text or "" for node in sitemap.findall("{*}url/{*}loc")]
    if not urls:
        raise ValueError("Deployed sitemap contains no URLs")
    for url in urls:
        parsed = urlparse(url)
        if parsed.scheme != "https" or parsed.netloc != parsed_origin.netloc:
            raise ValueError(f"Sitemap URL is outside the configured host: {url}")
    if len(urls) > 10_000:
        raise ValueError("IndexNow accepts at most 10,000 URLs per submission")

    payload = json.dumps({
        "host": parsed_origin.netloc,
        "key": key,
        "keyLocation": f"{origin}/{key}.txt",
        "urlList": urls,
    }).encode("utf-8")
    request = Request(
        "https://api.indexnow.org/indexnow",
        data=payload,
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    with open_url(request, timeout=30) as response:
        status = response.status
        body = response.read().decode("utf-8", errors="replace")
    if status not in (200, 202):
        raise RuntimeError(f"IndexNow returned HTTP {status}: {body}")
    print(f"IndexNow accepted {len(urls)} deployed sitemap URLs (HTTP {status}).")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--origin", default="https://findmybest.cards")
    parser.add_argument("--key", required=True)
    args = parser.parse_args()
    submit(args.origin, args.key)
