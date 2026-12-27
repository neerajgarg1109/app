"""Shared FindMyBest.cards wordmark for generated public pages."""
import html


def brand_mark_svg(grad_id='fmb-hdr-grad'):
    return (
        f'<svg viewBox="0 0 64 64" width="32" height="32" aria-hidden="true">'
        f'<defs><linearGradient id="{grad_id}" x1="0" y1="0" x2="1" y2="1">'
        f'<stop stop-color="#0a74f0"/><stop offset="1" stop-color="#064fa8"/>'
        f'</linearGradient></defs>'
        f'<rect width="64" height="64" rx="18" fill="url(#{grad_id})"/>'
        f'<rect x="15" y="16" width="32" height="22" rx="5" fill="#fff" fill-opacity=".34" transform="rotate(-7 31 27)"/>'
        f'<rect x="15" y="24" width="34" height="24" rx="5.5" fill="#fff"/>'
        f'<rect x="21" y="30" width="9" height="6.5" rx="2" fill="#0862d0"/>'
        f'<rect x="21" y="40" width="16" height="2.6" rx="1.3" fill="#0862d0" fill-opacity=".28"/>'
        f'</svg>'
    )


CSS = '''.public-brand{display:inline-flex;align-items:center;gap:8px;color:#111318;font:700 21px/1.2 -apple-system,BlinkMacSystemFont,"Segoe UI",Inter,system-ui,sans-serif;letter-spacing:-.6px;text-decoration:none;white-space:nowrap}.public-brand-mark{display:block;width:32px;height:32px;flex:0 0 32px;filter:drop-shadow(0 1px 2px #1113181a)}.public-brand-mark svg{display:block;width:100%;height:100%}.public-brand-cards{color:#0862d0;font-weight:600}.public-brand-divider{width:1px;height:22px;margin-inline:4px;background:#dfe3eb}.public-brand-section{color:#626873;font:500 12px/1.2 -apple-system,BlinkMacSystemFont,"Segoe UI",Inter,system-ui,sans-serif;letter-spacing:.04em}@media(max-width:600px){.public-brand{font-size:19px;gap:7px}.public-brand-mark{width:29px;height:29px;flex-basis:29px}.public-brand-section{font-size:11px}}'''


def render_brand(origin, section=None):
    suffix = ''
    if section:
        suffix = f'<span class="public-brand-divider" aria-hidden="true"></span><span class="public-brand-section">{html.escape(section)}</span>'
    return (f'<a class="public-brand" href="{html.escape(origin, quote=True)}/" '
            'aria-label="FindMyBest.cards home">'
            f'<span class="public-brand-mark" aria-hidden="true">{brand_mark_svg("fmb-hdr-grad")}</span>'
            '<span><span>FindMyBest</span><span class="public-brand-cards">.cards</span></span>'
            f'{suffix}</a>')
