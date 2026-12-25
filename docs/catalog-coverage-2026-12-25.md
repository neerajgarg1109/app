# Issuer catalog review, 25 December 2026

The review compared the existing catalog with issuer card directories, product
pages and published fee schedules. It added 76 distinct products or fee tiers
across ten issuers, bringing the catalog to 398 cards and 31 issuers. The
catalog records contain the issuer links and verification date.

## Coverage

| Issuer | Additions |
| --- | --- |
| Axis Bank | SUPERMONEY, Cashback, Pride Platinum and Signature, Reserve, IKEA Family, Magnus for Burgundy, Burgundy Private The One, PRIMUS, OLYMPUS, Miles & More World Select, IndianOil Easy and Flipkart Secured |
| HDFC Bank | PIXEL TIMES Rush and Move, BizBlack, BizFirst, BizGrow, BizPower, UPI RuPay Biz, Shoppers Stop and Shoppers Stop Black |
| SBI Card | Etihad Guest and Premier, KVB Elite and PSB Elite |
| RBL Bank | Lumière, Nova, iGlobe, DMI Finance, Paisabazaar Duet and Duet Plus, Insignia Preferred Banking, Movies and More, Blockbuster, Binge, MyFirst and EasySaver |
| IDFC FIRST Bank | Business Max, Business Multiplier and Business |
| Kotak Mahindra Bank | PVR INOX, Biz and NRI Royale Signature |
| BOBCARD | EMPOWER, Pragati, Nainital Renaissance, ICAI Exclusive, ICSI Diamond, CMA One, five defence cards, PM SVANidhi and two Ujjivan cards |
| DCB Bank | PayLess Platinum and Select, Niyo, ZET and novio |
| Jammu and Kashmir Bank | Eminent, Platinum Privilege and Platinum |
| City Union Bank | Dhi, CSK and SRH tiers, Kavach and SASTRA alumni tiers |

Restricted products remain marked with their eligibility conditions and are
excluded from general recommendations. First-year-free tiers show the joining
fee separately from the renewal fee. Promotional fees can change.

## Decisions and limits

- Axis AURA states that it is no longer available. Samsung Axis Infinite states
  that applications are closed. RBL MoneyTap, MoneyTap Black, Titanium Delight,
  Fun+ and MoCash also state that new applications have stopped. These were
  excluded.
- RBL Popcorn announces a transition of existing cards. It was excluded pending
  confirmation of the replacement and current issuance status.
- Several legacy SBI links redirect to existing catalog products or the
  general card directory. The redirects were checked and were not treated as
  new products.
- HDFC legacy pages and other issuer fee schedules can retain cards for
  existing holders. An old page alone was not treated as proof of new issuance.
- Standard Chartered Priority Visa Infinite appeared in its directory, but its
  relationship-specific pricing could not be established confidently. The
  record was deferred. Availability and fee changes require ongoing review.
- This is a review of publicly accessible issuer material, not a guarantee of
  every card available through private, branch or partner-only channels.

Run `python3 scripts/add_verified_catalog_gaps_2026_12_25.py` to reproduce the
batch. Run `node frontend/scripts/syncCatalog.js` to refresh the public
catalog and landing-page counts before building.

## Downstream impact review

- The recommendation engine and wallet suggestions exclude restricted or
  unconfirmed cards. Existing holders can still add restricted cards to their
  own wallet for comparison.
- The three Axis records with unconfirmed issuance show “Check issuer
  availability” in directories and do not generate application calls to action.
- The 25 explicit annual-spend waiver thresholds are recognised by the value
  and wallet calculators. Unspecified or separate joining and annual waiver
  conditions are not converted into a single threshold.
- Issuer-published earning terms are recorded only where the exact variant was
  confirmed. Other cards show that reward terms remain unconfirmed.
- The new batch does not generate monetary reward or lounge estimates. The
  reward calculator, wallet and annual-value calculator withhold estimates
  because the model cannot reliably represent issuer caps, tiers and gates.
- Published lounge allowances are linked to their issuer sources. The lounge
  checker evaluates a spend gate only when its amount and window are confirmed.
  Unconfirmed quotas and access modes remain subject to issuer verification.
- SBI discontinued the two Etihad cards and migrated existing holders to its
  Miles programme. Their historical pages remain available and are excluded
  from new-card recommendations and application links.
- Partner names feed the co-branded and fintech directories. The new batch
  does not use the legacy lounge-value illustration.
- The generated sitemap, canonical pages, navigation search and comparison
  calculator were checked in a local production build. Search rankings and live
  deployment status cannot be established from these checks.
