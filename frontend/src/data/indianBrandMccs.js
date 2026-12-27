// Indicative, commonly reported MCC mappings for major Indian apps, merchants
// and shop types. Merchants can switch payment gateways or acquire under
// different entities by city/flow — always scan the live QR before paying.
// Every code referenced here exists in indianMccCodes.js.

export const INDIAN_BRAND_MCCS = [
  { name: "Swiggy", aliases: "swiggy food delivery instamart", codes: ["5812", "5814"], altNote: "Swiggy Instamart often settles under grocery (5411)." },
  { name: "Zomato", aliases: "zomato food delivery blinkit dining", codes: ["5812", "5814"], altNote: "Gold / dining out may vary by partner restaurant MCC." },
  { name: "Blinkit", aliases: "blinkit grofers quick commerce grocery", codes: ["5411", "5499"], altNote: "Usually routes as grocery; verify per city entity." },
  { name: "Zepto", aliases: "zepto quick commerce grocery", codes: ["5411", "5499"], altNote: "Usually routes as grocery or miscellaneous food." },
  { name: "BigBasket", aliases: "bigbasket bbnow tata grocery", codes: ["5411"], altNote: "Online grocery entity; gift-card wallets may differ." },
  { name: "DMart", aliases: "dmart avenue supermart grocery", codes: ["5411", "5311"], altNote: "Stores typically use grocery (5411) or department store." },
  { name: "Starbucks / CCD", aliases: "starbucks cafe coffee day ccd coffee", codes: ["5814", "5812"], altNote: "Mall or airport outlets sometimes use host MCCs." },
  { name: "Amazon India", aliases: "amazon shopping prime", codes: ["5964", "5399"], altNote: "Amazon Pay wallet loads use 6540 and bills use 4900/4814." },
  { name: "Flipkart", aliases: "flipkart shopping", codes: ["5311", "5399"], altNote: "EMI or grocery flows can settle under separate MCCs." },
  { name: "Myntra", aliases: "myntra fashion apparel clothing", codes: ["5651", "5691"], altNote: "Apparel retail; check gift-voucher aggregators separately." },
  { name: "Ajio", aliases: "ajio reliance fashion apparel", codes: ["5651", "5691"], altNote: "Fashion retail; Reliance entity may vary." },
  { name: "Nykaa", aliases: "nykaa beauty cosmetics", codes: ["5977"], altNote: "Cosmetics and personal care." },
  { name: "Croma / Reliance Digital", aliases: "croma reliance digital electronics laptop phone", codes: ["5732"], altNote: "Electronics stores." },
  { name: "IndianOil (IOCL)", aliases: "iocl indianoil petrol diesel fuel pump", codes: ["5541", "5542"], altNote: "Fuel MCCs typically carry surcharge rules and reward caps." },
  { name: "HPCL", aliases: "hpcl hindustan petroleum petrol diesel fuel", codes: ["5541", "5542"], altNote: "Check HPCL co-brand partner terms for reward eligibility." },
  { name: "BPCL", aliases: "bpcl bharat petroleum petrol diesel fuel", codes: ["5541", "5542"], altNote: "LPG / wholesale outlets may route as 5983 or 5172." },
  { name: "Uber / Ola", aliases: "uber ola cab taxi ride", codes: ["4121"], altNote: "Wallet top-ups inside the app may route differently." },
  { name: "FASTag / Tolls", aliases: "fastag toll nhai highway", codes: ["4784"], altNote: "Some issuers apply caps or transport fees on large spends." },
  { name: "IRCTC", aliases: "irctc train railway ticket", codes: ["4112"], altNote: "Holiday / flight packages can route as travel agency (4722)." },
  { name: "MakeMyTrip / Cleartrip", aliases: "makemytrip mmt cleartrip goibibo travel booking", codes: ["4722"], altNote: "Direct airline checkouts usually carry 4511 instead." },
  { name: "IndiGo / Air India", aliases: "indigo air india flight airline ticket", codes: ["4511"], altNote: "Direct airline billing; aggregator checkouts often use 4722." },
  { name: "Airtel", aliases: "airtel mobile recharge broadband telecom", codes: ["4814"], altNote: "Often grouped with utility caps or exclusions." },
  { name: "Jio", aliases: "jio reliance mobile fiber recharge broadband", codes: ["4814", "4816"], altNote: "Check issuer utility/telecom cap before paying large packs." },
  { name: "Electricity / Gas / Water", aliases: "electricity power gas water bill bbps bescom tatapower", codes: ["4900"], altNote: "Commonly excluded or capped above monthly thresholds." },
  { name: "NoBroker / Rent portals", aliases: "nobroker rent cred rent landlord housing", codes: ["6513"], altNote: "Typically incurs a 1%–1.5% issuer rent fee and zero rewards." },
  { name: "Paytm / PhonePe Wallet Load", aliases: "paytm phonepe amazon pay wallet load prepaid", codes: ["6540"], altNote: "Wallet loads are widely excluded and may incur issuer fees." },
  { name: "LIC / Insurance Premiums", aliases: "lic insurance premium policy health term", codes: ["6300", "5960"], altNote: "Many cards exclude or cap insurance reward points." },
  { name: "School / College Fees", aliases: "school college university tuition fee education", codes: ["8211", "8220", "8299"], altNote: "Third-party fee portals often attract issuer education fees." },
  { name: "Tanishq / Jewellery", aliases: "tanishq kalyan malabar jewellery gold silver", codes: ["5944"], altNote: "Gold & jewellery are excluded from rewards on several cards." },
  { name: "Apollo Pharmacy / PharmEasy", aliases: "apollo pharmacy pharmeasy 1mg medicine chemist", codes: ["5912"], altNote: "Clinic or hospital checkouts usually carry 8011 or 8062." },
];

export const INDIAN_SHOP_TYPES = [
  { shopType: "Kirana & grocery stores", codes: ["5411", "5499", "5451", "5462"], guidance: "Small local kiranas often register as 5499 (misc food) or 5411 (grocery). Check the QR label before relying on grocery-accelerated cashback." },
  { shopType: "Medical, clinics & pharmacies", codes: ["5912", "8011", "8021", "8062", "8099"], guidance: "Pharmacies commonly use 5912; doctor clinics use 8011 and hospitals use 8062. Most cards treat these as standard retail unless excluded." },
  { shopType: "Fuel stations & LPG gas", codes: ["5541", "5542", "5983", "5172"], guidance: "Fuel almost never earns base rewards and may trigger a surcharge waiver cap or issuer fee above monthly spend limits (for example, SBI Card’s ₹50,000 cycle rule)." },
  { shopType: "Mobile, broadband & utility bills", codes: ["4814", "4816", "4899", "4900"], guidance: "Electricity/gas/water (4900) and telecom (4814) frequently face monthly reward caps or convenience fees on card-bill apps." },
  { shopType: "Rent & property payments", codes: ["6513"], guidance: "Usually earns zero rewards and adds both portal convenience fees and bank rent-processing fees (plus 18% GST)." },
  { shopType: "School, college & coaching fees", codes: ["8211", "8220", "8299"], guidance: "Direct school/college POS checkouts may avoid issuer third-party education fees that portals trigger; verify your card’s MITC." },
  { shopType: "Food delivery, dining & cafés", codes: ["5812", "5814"], guidance: "Restaurants and delivery apps typically route under 5812 or 5814; quick-commerce grocery orders in the same app often settle as 5411." },
  { shopType: "Wallet loads, insurance & taxes", codes: ["6540", "6300", "5960", "9311", "9399"], guidance: "Wallet loads (6540), insurance (6300/5960) and government/tax payments (9311/9399) are the most common reward-exclusion traps." },
];

export function searchBrandMccs(query, limit = 6) {
  const normalized = String(query || "").trim().toLowerCase();
  if (!normalized || /^\d{1,4}$/.test(normalized)) return [];
  return INDIAN_BRAND_MCCS.filter((item) =>
    `${item.name} ${item.aliases}`.toLowerCase().includes(normalized)
  ).slice(0, limit);
}
