# FindMyBest.cards usability audit, 22 December 2026

## Scope

The baseline was the published main branch at `59dfd46`. The browser sweep covered all 534 sitemap URLs, the issuer help and alerts pages, and ten dated catalogue checks. It rendered each of those 546 routes at 320 and 1,280 pixels wide in Chromium. The checks included document width, JavaScript exceptions, loaded images, keyboard access to wide tables and embedded tool widths.

A second pass captured 37 representative routes at 375 and 1,280 pixels, including client-side pages, invalid links and error states. Automated accessibility checks ran on 29 of the mobile views. The browser used a local production build, local card data and simulated service responses. External scripts were blocked. No application, subscription or real customer data was submitted.

## What changed

| Area | Observed difficulty | Change |
| --- | --- | --- |
| Home and questionnaire | The primary finder link opened the calculator. A persistent second button covered content. | Start the questionnaire from the main button, make resuming explicit, and keep the lower action in the document flow. Move focus to each new question. |
| Navigation | Tools could be off-screen on narrow displays. Some screens lacked a reliable keyboard shortcut to the main content. | Keep the two main discovery links visible, group tools under an expandable menu, and support Escape, visible focus and skip links. |
| Catalogue, issuers and categories | The first catalogue result was several screens below the heading. Long lists lacked a quick way to find a name. | Move card search and fee or name sorting ahead of the grid. Use native expandable category and issuer lists, direct section links and a reset action. |
| Card reviews | Fees, exclusions and sources were hard to relocate. The mobile Apply action duplicated the visible in-page action. | Group artwork with the title, add shortcuts to fees, rewards, verdict and sources, and show the mobile action once the inline action scrolls out of view. |
| Comparisons | The pair directory was hard to search and offered no obvious way to choose other cards. | Offer searchable editorial pairs and a separate picker for two or three cards. Keep comparison headers in view and provide a keyboard scroll target. |
| Journal and news | The news archive ran a script for a missing guide-search field. | Give news its own searchable list and keep topic controls on the guide library. Label links to original issuer notices. |
| Calculators, wallet, lounges, merchant lookup and issuer support | Two reference tables widened the whole screen. Forms had inconsistent labels, validation and feedback. | Confine wide tables to their own regions, make scrolling discoverable, improve input and error states and place issuer search before the full contact list. |
| Shared results, invitations and missing routes | Invalid data or an unknown route could leave the visitor on a broken or empty screen. | Provide understandable recovery paths. Use the generated catalogue if a card detail response has the wrong shape or ID. |

## Measurements

| Check | Before | After |
| --- | ---: | ---: |
| First catalogue card, pixels below the top at 375 px | 5,665 | 621 |
| Whole-page horizontal overflow across 1,092 renders | 2 | 0 |
| Renders with a wide table lacking a keyboard focus target | 469 | 0 |
| Renders with uncaught script errors in the full sweep | 2 | 0 |
| Mobile sample views with automated accessibility findings, out of 29 | 5 | 0 |

At 320 pixels the wallet and lounge pages were wider than the viewport by 105 and 45 pixels respectively. Wide data tables can still scroll inside their labelled regions. Decorative cover elements extend beyond their clipped containers in some articles. The catalogue's collapsed issuer and category lists contain text links which are exposed when expanded.

## Search safeguards

The same 534 sitemap addresses were retained. A comparison of 1,031 HTML files checked titles, descriptions, canonicals, robots directives, heading counts and structured data against the baseline. The comparison retained 24,143 distinct internal source and destination pairs, ignoring in-page fragments and self links. The site audit reported no orphan sitemap targets, warnings or errors. The product and comparison directories keep their regular links in the initial HTML, including when scripts are disabled.

## Follow-up checks

1. Open the finder from the homepage, return to the homepage and confirm a saved questionnaire can be resumed.
2. Search for “SBI Cashback”, sort by fee, reset, then follow the issuer shortcut. Check an empty search result and restore all 322 cards.
3. Open a card page at phone width. Check its fee section, jump to sources, tab to a wide table and use the arrow keys. Test copying a link with clipboard access denied.
4. Find a published pair, then select two different cards in the interactive picker. Confirm the comparison loads with live data and when the detail request fails.
5. With JavaScript disabled, check all 322 catalogue entries, all 117 published pairs and the category links.

Automated scans cannot establish full accessibility conformance. Physical devices, assistive technology, real issuer applications and returning visitor behaviour require separate observation. Search placement and click-through changes should be evaluated in Search Console after recrawling.
