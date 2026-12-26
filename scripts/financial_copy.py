"""Presentation-only fee wording; spending thresholds and rewards are never taxed."""
import re


def explicit_fee_tax(text):
    text = str(text)
    text = re.sub(r'(₹[\d,]+(?:\.\d+)?)\s*(?:before GST|pre-GST|\+\s*GST)', r'\1 + 18% GST', text, flags=re.I)

    def add_gst_when_fee_is_exclusive(match):
        suffix = text[match.end():]
        sentence = re.split(r'[.;]', suffix, maxsplit=1)[0]
        if re.search(r'\b(?:including|inclusive of|incl\.?)\s+(?:18%\s*)?GST\b|\bGST[- ]?(?:inclusive|included)\b|\+\s*applicable\s+taxes\b', sentence, re.I):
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
