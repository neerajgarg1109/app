"""Presentation-only fee wording; spending thresholds and rewards are never taxed."""
from datetime import date
from html import escape
import re


def human_date(value):
    """Format ISO YYYY-MM-DD dates consistently as '25 Dec 2026'."""
    text = str(value or "").strip()
    if not text:
        return "date unavailable"
    try:
        parsed = date.fromisoformat(text[:10])
        return f"{parsed.day} {parsed.strftime('%b %Y')}"
    except ValueError:
        return text


def time_tag(value):
    """Wrap ISO YYYY-MM-DD dates in semantic <time datetime='...'> markup."""
    text = str(value or "").strip()
    if not text:
        return "date unavailable"
    try:
        iso = date.fromisoformat(text[:10]).isoformat()
        return f'<time datetime="{iso}">{escape(human_date(iso))}</time>'
    except ValueError:
        return escape(text)


def explicit_fee_tax(text):
    text = str(text)
    text = re.sub(r'\+\s*applicable\s+taxes\b', '+ 18% GST', text, flags=re.I)
    text = re.sub(r'(₹[\d,]+(?:\.\d+)?)\s*(?:before GST|pre-GST|\+\s*GST)', r'\1 + 18% GST', text, flags=re.I)

    def add_gst_when_fee_is_exclusive(match):
        prefix = re.split(r'[.;]', text[:match.start()])[-1]
        suffix = text[match.end():]
        sentence = re.split(r'[.;]', suffix, maxsplit=1)[0]
        if re.search(r'\b(?:including|inclusive of|incl\.?)\s+(?:18%\s*)?GST\b|\bGST[- ]?(?:inclusive|included)\b|\+\s*18%\s*GST\b', sentence, re.I):
            return match.group(1)
        if re.match(r'\s+annually\b', suffix, re.I) and re.search(r'\b(?:capped|cashback|discount|voucher|waiver|rebate|refund|earn|reward|save|limit|spend|spends|up\s+to)\b', prefix, re.I) and not re.search(r'\b(?:charging|charges?|fee|fees|cost|costs|levy)\b', prefix, re.I):
            return match.group(1)
        return f'{match.group(1)} + 18% GST'

    text = re.sub(
        r'(₹[\d,]+(?:\.\d+)?)(?![\d,.])(?=\s+(?:annually|annual fee|joining fee|renewal fee|fee\b))',
        add_gst_when_fee_is_exclusive,
        text,
        flags=re.I,
    )
    text = re.sub(r'(\+ 18% GST(?:\s+(?:annually|annual fee|joining fee|renewal fee))?)\s+(?:before GST|plus GST)', r'\1', text, flags=re.I)
    return text


def fee_copy(card, field='annualFee'):
    text = explicit_fee_tax(card.get(field, 'Confirm the fee with the issuer'))
    amount = card.get(field + 'Amount')
    if amount and not re.search(r'(?:18% GST|incl(?:uding|usive|\.)?[^.]{0,12}GST|\+\s*applicable\s+taxes\b)', text, re.I):
        # Only annotate the first fee value; later rupee amounts can be spend thresholds.
        text = re.sub(r'₹[\d,]+(?:\.\d+)?', lambda m: m[0] + ' + 18% GST', text, count=1)
        if '18% GST' not in text:
            text = f'₹{amount:,} + 18% GST · {text}'
    return text
