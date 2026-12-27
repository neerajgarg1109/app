"""Shared FindMyBest.cards wordmark for generated public pages."""
import html


CSS = '''.public-brand{display:inline-flex;align-items:center;gap:9px;color:#111318;font:800 22px/1.2 -apple-system,BlinkMacSystemFont,"Segoe UI",Inter,system-ui,sans-serif;letter-spacing:-.7px;text-decoration:none;white-space:nowrap}.public-brand-mark{position:relative;display:block;width:32px;height:32px;flex:0 0 32px;border-radius:12px;background:linear-gradient(140deg,#6d5dfc,#4638cc 58%,#12b8aa);box-shadow:0 1px 3px #1113181a}.public-brand-mark>span{position:absolute;top:7px;left:6px;width:13px;height:10px;border-radius:4px;background:linear-gradient(120deg,#ffd166,#ff8f70);box-shadow:inset 0 0 0 1px #ffffff66}.public-brand-cards{color:#0862d0;font-weight:700}.public-brand-divider{width:1px;height:22px;margin-inline:4px;background:#dfe3eb}.public-brand-section{color:#626873;font:500 12px/1.2 -apple-system,BlinkMacSystemFont,"Segoe UI",Inter,system-ui,sans-serif;letter-spacing:.04em}@media(max-width:600px){.public-brand{font-size:19px;gap:7px}.public-brand-mark{width:29px;height:29px;flex-basis:29px}.public-brand-mark>span{top:6px;left:6px}.public-brand-section{font-size:11px}}'''


def render_brand(origin, section=None):
    suffix = ''
    if section:
        suffix = f'<span class="public-brand-divider" aria-hidden="true"></span><span class="public-brand-section">{html.escape(section)}</span>'
    return (f'<a class="public-brand" href="{html.escape(origin, quote=True)}/" '
            'aria-label="FindMyBest.cards home">'
            '<span class="public-brand-mark" aria-hidden="true"><span></span></span>'
            '<span><span>FindMyBest</span><span class="public-brand-cards">.cards</span></span>'
            f'{suffix}</a>')
