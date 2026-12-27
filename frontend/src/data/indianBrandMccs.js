// Indicative, commonly reported MCC mappings for major Indian apps, merchants
// and shop types. Merchants can switch payment gateways or acquire under
// different entities by city/flow — always scan the live QR before paying.
// Every code referenced here exists in indianMccCodes.js.

export const INDIAN_BRAND_MCCS = [
  // Food delivery, dining, cafés & QSR
  { name: "Swiggy", aliases: "swiggy food delivery khana instamart dineout", codes: ["5812", "5814"], altNote: "Swiggy Instamart often settles under grocery (5411); Dineout varies by restaurant." },
  { name: "Zomato", aliases: "zomato food delivery khana gold dining", codes: ["5812", "5814"], altNote: "Zomato Dining / Gold may vary by partner restaurant MCC." },
  { name: "McDonald's India", aliases: "mcdonalds mcd burger fast food qsr", codes: ["5814"], altNote: "Mall food courts sometimes route under a shared host MCC." },
  { name: "Domino's Pizza", aliases: "dominos pizza fast food delivery", codes: ["5814", "5812"], altNote: "Online app orders typically classify as fast food or restaurant." },
  { name: "Pizza Hut / KFC", aliases: "pizza hut kfc fast food chicken qsr", codes: ["5814", "5812"], altNote: "Airport and mall outlets may settle under a different merchant entity." },
  { name: "Burger King / Subway", aliases: "burger king subway sandwich fast food", codes: ["5814"], altNote: "Usually fast food (5814); airport kiosks can differ." },
  { name: "Starbucks / CCD", aliases: "starbucks cafe coffee day ccd chai coffee", codes: ["5814", "5812"], altNote: "Mall or airport outlets sometimes use host MCCs." },
  { name: "Third Wave / Blue Tokai", aliases: "third wave blue tokai coffee cafe chai", codes: ["5814", "5812"], altNote: "Roastery bean subscriptions online may differ from café POS." },
  { name: "Chaayos / Chai Point", aliases: "chaayos chai point tea snacks cafe", codes: ["5814", "5812"], altNote: "Commonly reported as fast food or restaurant." },
  { name: "Barbeque Nation / Haldiram's", aliases: "barbeque nation haldiram bikanervala restaurant dining sweets", codes: ["5812", "5441"], altNote: "Packaged sweets counters may use confectionery (5441) or food store (5499)." },
  { name: "Theobroma / Monginis", aliases: "theobroma monginis bakery cake pastry dessert", codes: ["5462", "5814"], altNote: "Standalone bakeries often use 5462; café seating can use 5812/5814." },
  { name: "Dineout / EazyDiner", aliases: "dineout eazydiner restaurant table dining", codes: ["5812"], altNote: "Verify whether the bill runs through the restaurant or aggregator gateway." },

  // Grocery, quick commerce, kirana & daily staples
  { name: "Blinkit", aliases: "blinkit grofers quick commerce grocery kirana ration", codes: ["5411", "5499"], altNote: "Usually routes as grocery; verify per city dark-store entity." },
  { name: "Zepto", aliases: "zepto quick commerce grocery kirana ration", codes: ["5411", "5499"], altNote: "Usually routes as grocery or miscellaneous food." },
  { name: "BigBasket / BBNow", aliases: "bigbasket bbnow tata grocery ration", codes: ["5411"], altNote: "Online grocery entity; gift-card or wallet loads may differ." },
  { name: "Swiggy Instamart", aliases: "instamart swiggy quick commerce grocery kirana", codes: ["5411", "5499"], altNote: "May settle separately from Swiggy food delivery (5812)." },
  { name: "DMart / DMart Ready", aliases: "dmart avenue supermart grocery ration supermarket", codes: ["5411", "5311"], altNote: "Stores typically use grocery (5411) or department store (5311)." },
  { name: "Reliance Smart / JioMart", aliases: "reliance smart jiomart fresh grocery supermarket ration", codes: ["5411", "5311"], altNote: "JioMart non-food electronics/fashion flows can settle under retail MCCs." },
  { name: "More / Spencer's / Star Bazaar", aliases: "more supermarket spencers star bazaar grocery", codes: ["5411", "5311"], altNote: "Hypermarkets sometimes acquire as department store (5311)." },
  { name: "Nature's Basket / Ratnadeep", aliases: "natures basket ratnadeep grocery gourmet food", codes: ["5411", "5499"], altNote: "Typically standard grocery; confirm on QR before large baskets." },
  { name: "Licious / FreshToHome", aliases: "licious freshtohome meat chicken fish seafood", codes: ["5422", "5499"], altNote: "Fresh meat/fish apps often classify as 5422 or miscellaneous food." },
  { name: "Country Delight / MilkBasket", aliases: "country delight milkbasket doodh dairy milk morning", codes: ["5451", "5411"], altNote: "Wallet top-ups inside milk apps can trigger wallet MCCs on some flows." },
  { name: "Metro Cash & Carry", aliases: "metro wholesale club bulk grocery kirana", codes: ["5300", "5411"], altNote: "Wholesale clubs may be treated differently from retail supermarkets." },

  // E-commerce, department stores & fashion
  { name: "Amazon India", aliases: "amazon shopping prime online ecommerce", codes: ["5964", "5399"], altNote: "Amazon Pay wallet loads use 6540 and bills use 4900/4814." },
  { name: "Flipkart", aliases: "flipkart shopping online ecommerce minutes", codes: ["5311", "5399"], altNote: "Flipkart Minutes/Grocery, EMI or travel bookings can settle under other MCCs." },
  { name: "Meesho", aliases: "meesho shopping online budget fashion kapde", codes: ["5399", "5651"], altNote: "Commonly reported as general merchandise or apparel." },
  { name: "Myntra", aliases: "myntra fashion apparel clothing kapde shoes", codes: ["5651", "5691"], altNote: "Apparel retail; gift-voucher aggregators settle separately." },
  { name: "Ajio", aliases: "ajio reliance fashion apparel kapde", codes: ["5651", "5691"], altNote: "Fashion retail; Reliance entity may vary by checkout." },
  { name: "Tata CLiQ", aliases: "tata cliq luxury fashion shopping online", codes: ["5311", "5651"], altNote: "Electronics or luxury orders may use category-specific MCCs." },
  { name: "Westside / Trent / Zudio", aliases: "westside zudio trent fashion apparel kapde", codes: ["5651", "5691", "5311"], altNote: "Often apparel or department store; varies by store terminal." },
  { name: "Shoppers Stop / Lifestyle", aliases: "shoppers stop lifestyle department store mall kapde", codes: ["5311", "5651"], altNote: "Department-store MCCs often earn accelerated points on lifestyle cards." },
  { name: "Pantaloons / Max Fashion", aliases: "pantaloons max fashion clothing apparel kapde", codes: ["5651", "5691"], altNote: "Check co-brand terms if paying inside a mall." },
  { name: "H&M / Zara / Uniqlo", aliases: "h&m zara uniqlo fashion apparel kapde", codes: ["5651", "5691"], altNote: "Usually family or men's/women's clothing stores." },
  { name: "Nike / Adidas / Puma", aliases: "nike adidas puma shoes footwear sports", codes: ["5661", "5941"], altNote: "Shoe-led stores use 5661; sports gear outlets often use 5941." },
  { name: "Decathlon", aliases: "decathlon sports fitness cycling shoes", codes: ["5941"], altNote: "Sporting goods store MCC (5941)." },
  { name: "FirstCry / Hopscotch", aliases: "firstcry hopscotch baby kids toys clothing", codes: ["5651", "5945"], altNote: "Online orders may route as apparel or hobby/toy shop." },
  { name: "IKEA / Pepperfry / Home Centre", aliases: "ikea pepperfry home centre furniture hardware", codes: ["5200", "5399"], altNote: "Large home-supply purchases may route differently on online vs POS." },

  // Beauty, wellness & personal care
  { name: "Nykaa", aliases: "nykaa beauty cosmetics makeup skincare fashion", codes: ["5977"], altNote: "Cosmetics & personal care; Nykaa Fashion may use apparel (5651)." },
  { name: "Purplle / Tira / Sephora", aliases: "purplle tira sephora beauty cosmetics makeup", codes: ["5977"], altNote: "Typically cosmetics stores (5977)." },
  { name: "Urban Company", aliases: "urban company uc salon cleaning plumbing repair", codes: ["7299", "7230", "1711"], altNote: "MCC can vary by booked service (beauty, cleaning, or home repair)." },
  { name: "Lakmé Salon / Looks", aliases: "lakme looks salon haircut barber parlour", codes: ["7230"], altNote: "Beauty and barber services typically use 7230." },
  { name: "Tumbledry / UClean", aliases: "tumbledry uclean laundry dry cleaning dhobi", codes: ["7210"], altNote: "Laundry and garment cleaning services." },

  // Electronics, software, books & lifestyle
  { name: "Croma / Reliance Digital", aliases: "croma reliance digital electronics laptop phone tv", codes: ["5732"], altNote: "Electronics stores; online EMI checkouts can use bank gateway descriptors." },
  { name: "Vijay Sales", aliases: "vijay sales electronics appliances tv ac fridge", codes: ["5732"], altNote: "Electronics and appliance retail." },
  { name: "Apple Store / Imagine / Unicorn", aliases: "apple imagine unicorn iphone macbook electronics", codes: ["5732", "5045"], altNote: "Online Apple Store vs authorised resellers can differ slightly." },
  { name: "Samsung / OnePlus / Mi Store", aliases: "samsung oneplus mi xiaomi phone electronics", codes: ["5732", "4812"], altNote: "Phone-focused outlets occasionally acquire as telecom equipment (4812)." },
  { name: "Google Play / App Store", aliases: "google play apple app store software subscription", codes: ["5734", "5735"], altNote: "International billing may trigger forex markup or DCC." },
  { name: "Microsoft / Adobe / SaaS", aliases: "microsoft adobe notion chatgpt software saas cloud", codes: ["5734", "5045", "4816"], altNote: "Overseas SaaS charges often attract foreign-currency markup + GST." },
  { name: "Crossword / Amazon Kindle", aliases: "crossword bookstore books stationery kitabe", codes: ["5942", "5111"], altNote: "Bookstores commonly use 5942; stationery shops use 5111." },
  { name: "Archies / Ferns N Petals (FNP)", aliases: "archies fnp ferns n petals gift cake flowers", codes: ["5947", "5462"], altNote: "Gift/novelty shops use 5947; cake orders may settle under bakery (5462)." },
  { name: "Hamleys / Toy stores", aliases: "hamleys toys games hobby", codes: ["5945"], altNote: "Hobby, toy and game shops." },
  { name: "Lenskart", aliases: "lenskart eyewear glasses specs optical", codes: ["5399", "8099"], altNote: "Check QR directly; optical chains split across retail and medical MCCs." },

  // Jewellery & watches
  { name: "Tanishq", aliases: "tanishq tata jewellery gold sona diamond", codes: ["5944"], altNote: "Gold & jewellery are excluded from rewards on many Indian cards." },
  { name: "Kalyan / Malabar / Joyalukkas", aliases: "kalyan malabar joyalukkas jewellery gold sona silver", codes: ["5944"], altNote: "Most issuers exclude 5944 from accelerated rewards and milestones." },
  { name: "CaratLane / BlueStone", aliases: "caratlane bluestone jewellery gold diamond online", codes: ["5944"], altNote: "Online jewellery purchases also commonly settle under 5944." },
  { name: "Titan / Helios / Ethos", aliases: "titan helios ethos watch ghadi luxury", codes: ["5944"], altNote: "Watch stores share MCC 5944 with jewellery — check exclusions first." },

  // Fuel, LPG, auto & parking
  { name: "IndianOil (IOCL)", aliases: "iocl indianoil petrol diesel fuel pump", codes: ["5541", "5542"], altNote: "Fuel MCCs typically carry surcharge rules and reward caps." },
  { name: "HPCL", aliases: "hpcl hindustan petroleum petrol diesel fuel pump", codes: ["5541", "5542"], altNote: "Check HPCL co-brand partner terms for reward eligibility." },
  { name: "BPCL", aliases: "bpcl bharat petroleum petrol diesel fuel pump", codes: ["5541", "5542"], altNote: "LPG / wholesale outlets may route as 5983 or 5172." },
  { name: "Nayara / Shell / Jio-bp", aliases: "nayara shell jio-bp essar petrol diesel fuel pump", codes: ["5541", "5542"], altNote: "Co-brand fuel rewards usually exclude competing pump brands." },
  { name: "Indane / HP Gas / Bharatgas", aliases: "indane hp gas bharatgas lpg cylinder booking", codes: ["5983", "4900"], altNote: "App bookings via BBPS often settle as utilities (4900) instead of 5983." },
  { name: "Mahanagar / IGL / Adani Gas", aliases: "mgl igl adani piped gas png cng bill", codes: ["4900", "5541"], altNote: "Piped gas bills route as utilities (4900); CNG stations often use 5541." },
  { name: "FASTag / Tolls (NHAI)", aliases: "fastag toll nhai highway paytm fastag", codes: ["4784"], altNote: "Some issuers cap rewards or charge fees on high transport spends." },
  { name: "Park+ / Mall Parking", aliases: "park+ parking garage mall valet", codes: ["7523"], altNote: "Check app wallet top-up vs direct parking checkout." },
  { name: "Cars24 / Spinny / Car Dealers", aliases: "cars24 spinny maruti hyundai tata car gadi dealer", codes: ["5511", "5571"], altNote: "Car/bike bookings sometimes incur merchant card convenience fees." },
  { name: "GoMechanic / Service Centres", aliases: "gomechanic service center car repair tyre bike", codes: ["7538", "5533"], altNote: "Auto parts retailers use 5533; workshops use 7538." },

  // Travel, flights, trains, buses, cabs & hotels
  { name: "IRCTC", aliases: "irctc train railway ticket rail", codes: ["4112"], altNote: "Holiday/flight packages can route as travel agency (4722)." },
  { name: "ConfirmTkt / ixigo Trains", aliases: "confirmtkt ixigo train railway ticket", codes: ["4112", "4722"], altNote: "Aggregators may classify as travel agency (4722) instead of rail." },
  { name: "IndiGo / Air India", aliases: "indigo air india akasa spicejet flight airline ticket", codes: ["4511"], altNote: "Direct airline billing; aggregator checkouts often use 4722." },
  { name: "Emirates / Singapore Airlines", aliases: "emirates singapore airlines lufthansa british airways international flight", codes: ["4511", "3025", "3075"], altNote: "International airlines carry carrier-specific MCCs or 4511." },
  { name: "MakeMyTrip / Goibibo", aliases: "makemytrip mmt goibibo travel booking flight hotel", codes: ["4722"], altNote: "Direct airline/hotel checkouts usually carry 4511 or 7011." },
  { name: "Cleartrip / EaseMyTrip / Yatra", aliases: "cleartrip easemytrip yatra travel flight hotel booking", codes: ["4722"], altNote: "Check whether hotel/flight promos depend on travel-agency MCC." },
  { name: "RedBus / AbhiBus", aliases: "redbus abhibus bus ticket volvo sleeper", codes: ["4131", "4722"], altNote: "Online bus portals may use either 4131 (bus lines) or 4722." },
  { name: "Uber / Ola / BluSmart", aliases: "uber ola blusmart cab taxi ride auto", codes: ["4121"], altNote: "Wallet top-ups inside cab apps may route differently." },
  { name: "Rapido / Namma Yatri", aliases: "rapido namma yatri auto bike taxi cab", codes: ["4121", "4111"], altNote: "Check live QR on direct driver UPI — personal QRs often omit MCC." },
  { name: "Delhi / Mumbai / Bengaluru Metro", aliases: "dmrc delhi metro mumbai bengaluru bmrcl ncmc local train", codes: ["4111"], altNote: "NCMC wallet loads can occasionally behave like transit or stored value." },
  { name: "Taj / Marriott / ITC / Hilton", aliases: "taj marriott itc hilton hyatt hotel resort stay", codes: ["7011"], altNote: "In-house restaurants may still post under hotel MCC (7011)." },
  { name: "OYO / Treebo / Airbnb", aliases: "oyo treebo airbnb hotel stay villa booking", codes: ["7011", "4722"], altNote: "OTAs/marketplaces occasionally route as travel agency (4722)." },
  { name: "Duty-Free / Airport Shops", aliases: "duty free airport terminal lounge spa", codes: ["4582", "5921"], altNote: "Airport liquor or retail stores vary widely by terminal concessionaire." },

  // Telecom, broadband, DTH & utility bills
  { name: "Airtel", aliases: "airtel mobile recharge broadband xstream dth telecom", codes: ["4814", "4899"], altNote: "Often grouped under telecom/utility caps or exclusions." },
  { name: "Jio / JioFiber", aliases: "jio reliance jiofiber mobile recharge broadband telecom", codes: ["4814", "4816"], altNote: "Check issuer utility/telecom cap before paying annual packs." },
  { name: "Vi (Vodafone Idea) / BSNL", aliases: "vi vodafone idea bsnl mobile recharge telecom", codes: ["4814"], altNote: "Prepaid recharges on bill apps often map to 4814 or 4900." },
  { name: "ACT Fibernet / Hathway / Excitel", aliases: "act fibernet hathway excitel broadband wifi internet", codes: ["4816", "4814"], altNote: "ISP bills frequently share utility/telecom caps." },
  { name: "Tata Play / Dish TV / Sun Direct", aliases: "tata play dishtv sun direct dth cable tv", codes: ["4899", "4900"], altNote: "DTH recharges via BBPS may report as utilities (4900)." },
  { name: "Electricity Boards (BESCOM / MSEDCL)", aliases: "electricity bijli power bill bbps bescom msedcl tneb cesc", codes: ["4900"], altNote: "Commonly excluded or capped above monthly thresholds." },
  { name: "Tata Power / Adani Electricity", aliases: "tata power adani electricity bijli bill bbps", codes: ["4900"], altNote: "Third-party bill apps may also add convenience fees." },
  { name: "Water / Sanitation Boards", aliases: "water paani jal board municipal utility bill", codes: ["4900", "9399"], altNote: "Municipal portals sometimes use government services (9399)." },

  // Rent, wallets, insurance, investments & taxes
  { name: "NoBroker / Rent portals", aliases: "nobroker rent kiraya housing redgiraffe landlord", codes: ["6513"], altNote: "Typically incurs a 1%–1.5% issuer rent fee and zero rewards." },
  { name: "CRED Rent / Education", aliases: "cred rent kiraya education tuition fee bill", codes: ["6513", "8299"], altNote: "Expect portal fees plus possible issuer rent/education surcharges." },
  { name: "Paytm / PhonePe Wallet Load", aliases: "paytm phonepe wallet load prepaid topup", codes: ["6540"], altNote: "Wallet loads are widely excluded and may incur issuer fees." },
  { name: "Amazon Pay / MobiKwik Wallet", aliases: "amazon pay mobikwik wallet load gift card prepaid", codes: ["6540"], altNote: "Buying Amazon Pay gift cards directly can sometimes differ from 6540." },
  { name: "LIC / Insurance Premiums", aliases: "lic insurance bima premium policy health term", codes: ["6300", "5960"], altNote: "Many cards exclude or cap insurance reward points." },
  { name: "HDFC Life / ICICI Pru / Policybazaar", aliases: "hdfc life icici prudential policybazaar acko insurance bima", codes: ["6300", "5960"], altNote: "Insurance aggregators typically pass 6300 or direct-marketing 5960." },
  { name: "Income Tax / GST Portal", aliases: "income tax gst tin nsdl government challan", codes: ["9311"], altNote: "Tax payments usually earn no rewards and may carry gateway charges." },
  { name: "Passport / Parivahan / Traffic Challan", aliases: "passport parivahan rto challan fine govt sarkari", codes: ["9399", "9222"], altNote: "Government fees and fines are excluded on almost every credit card." },
  { name: "India Post", aliases: "india post speed post postal stamp", codes: ["9402"], altNote: "Government postal services." },
  { name: "Zerodha / Groww (Brokers)", aliases: "zerodha groww upstox stock broker securities", codes: ["6211"], altNote: "Credit cards are generally blocked/unsupported for securities funding." },

  // Healthcare, pharmacy, diagnostics & pets
  { name: "Apollo Pharmacy", aliases: "apollo pharmacy dawai medicine chemist medical store", codes: ["5912"], altNote: "Apollo Hospitals and Clinics usually carry 8062 or 8011." },
  { name: "PharmEasy / Tata 1mg / Netmeds", aliases: "pharmeasy 1mg netmeds medicine dawai pharmacy lab", codes: ["5912", "8099"], altNote: "Lab-test orders can classify under medical services (8099)." },
  { name: "MedPlus / Wellness Forever", aliases: "medplus wellness forever pharmacy chemist dawai medical", codes: ["5912"], altNote: "Typically drug store/pharmacy (5912)." },
  { name: "Max / Fortis / Manipal Hospitals", aliases: "max fortis manipal narayana hospital clinic doctor", codes: ["8062", "8011"], altNote: "In-hospital pharmacies sometimes use the hospital MCC (8062)." },
  { name: "Practo / Dr Lal PathLabs", aliases: "practo lal pathlabs thyrocare doctor dentist lab diagnostic", codes: ["8011", "8021", "8099"], altNote: "Consultation vs diagnostic tests use separate medical MCCs." },
  { name: "Clove Dental / Dentists", aliases: "clove dental dentist teeth", codes: ["8021"], altNote: "Dental clinics classify as 8021." },
  { name: "Heads Up For Tails / Vet Clinics", aliases: "huft heads up for tails pet vet dog cat clinic", codes: ["0742", "5399"], altNote: "Vet clinics use 0742; pet-supply retail stores vary by acquirer." },

  // Education, schools & coaching
  { name: "School / College Fees", aliases: "school college university tuition fee education padhai", codes: ["8211", "8220", "8299"], altNote: "Direct POS payments may avoid third-party portal education fees." },
  { name: "UpGrad / Coursera / Unacademy", aliases: "upgrad coursera unacademy allen byjus coaching online course", codes: ["8241", "8299"], altNote: "Overseas course sites (e.g. Coursera USD) can add forex markup." },
];

export const INDIAN_SHOP_TYPES = [
  { shopType: "Kirana & grocery stores", codes: ["5411", "5499", "5451", "5462"], guidance: "Small local kiranas and ration shops often register as 5499 (misc food) or 5411 (grocery). Check the QR label before relying on grocery-accelerated cashback." },
  { shopType: "Medical, clinics & pharmacies", codes: ["5912", "8011", "8021", "8062", "8099"], guidance: "Dawai/medical stores commonly use 5912; doctor clinics use 8011, dentists 8021 and hospitals 8062. Most cards treat these as standard retail unless excluded." },
  { shopType: "Fuel stations & LPG gas", codes: ["5541", "5542", "5983", "5172"], guidance: "Petrol/diesel pumps almost never earn base rewards and may trigger a surcharge waiver cap or issuer fee above monthly spend limits (for example, SBI Card’s ₹50,000 cycle rule)." },
  { shopType: "Mobile, broadband & utility bills", codes: ["4814", "4816", "4899", "4900"], guidance: "Bijli/electricity, paani/water, piped gas (4900) and mobile/broadband (4814/4816) frequently face monthly reward caps or convenience fees on bill-pay apps." },
  { shopType: "Rent & property payments", codes: ["6513"], guidance: "House rent (kiraya) usually earns zero rewards and adds both portal convenience fees and bank rent-processing fees (plus 18% GST)." },
  { shopType: "School, college & coaching fees", codes: ["8211", "8220", "8241", "8299"], guidance: "Direct school/college POS checkouts may avoid issuer third-party education fees that portals trigger; verify your card’s MITC." },
  { shopType: "Food delivery, dining & cafés", codes: ["5812", "5814"], guidance: "Restaurants and delivery apps typically route under 5812 or 5814; quick-commerce grocery orders in the same app often settle as 5411." },
  { shopType: "Travel, flights, trains & cabs", codes: ["4511", "4722", "4112", "4121", "4131", "7011"], guidance: "Direct airlines use 4511 and hotels 7011, while OTAs use 4722. Large transport charges can trigger issuer fees on select cards (e.g. SBI Card > ₹30,000/txn on 4111/4131/4784)." },
  { shopType: "Apparel, electronics & jewellery", codes: ["5651", "5691", "5311", "5732", "5944"], guidance: "Clothing (5651/5691), department stores (5311) and electronics (5732) normally earn standard/accelerated rewards; gold & jewellery (5944) are excluded on several cards." },
  { shopType: "Wallet loads, insurance & taxes", codes: ["6540", "6300", "5960", "9311", "9399", "9222"], guidance: "Wallet loads (6540), insurance/bima (6300/5960) and government/tax/challan payments (9311/9399/9222) are the most common reward-exclusion traps." },
];

export function searchBrandMccs(query, limit = 8) {
  const normalized = String(query || "").trim().toLowerCase();
  if (!normalized || /^\d{1,4}$/.test(normalized)) return [];
  const tokens = normalized.split(/\s+/).filter(Boolean);
  return INDIAN_BRAND_MCCS.filter((item) => {
    const haystack = `${item.name} ${item.aliases}`.toLowerCase();
    return tokens.every((tok) => haystack.includes(tok));
  }).slice(0, limit);
}
