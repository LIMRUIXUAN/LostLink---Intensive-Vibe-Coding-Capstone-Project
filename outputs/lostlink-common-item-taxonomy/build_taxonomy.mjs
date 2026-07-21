import fs from "node:fs/promises";
import path from "node:path";
import { SpreadsheetFile, Workbook } from "@oai/artifact-tool";

const outputDir = process.cwd();
const workbook = Workbook.create();

const navy = "#112B5C";
const blue = "#1F6FEB";
const paleBlue = "#EAF3FF";
const green = "#0B7A5A";
const paleGreen = "#EAF7F0";
const yellow = "#F6B80F";
const paleYellow = "#FFF7D9";
const red = "#B42318";
const paleRed = "#FDECEC";
const line = "#D6E2F1";
const slate = "#405B7A";

const sources = {
  tfl: "https://content.tfl.gov.uk/10-most-common-items-processed-at-lpo.pdf",
  utsa: "https://www.utsa.edu/publicsafety/community-resources/community-services/lost-and-found.html",
  american: "https://www.american.edu/student-affairs/mgsc/lost-and-found.cfm",
  psu: "https://guru.psu.edu/procedures/AD2001",
  usd: "https://www.sandiego.edu/safety/lost-and-found-services.php",
  cornell: "https://cupolice.cornell.edu/support/lost-and-found/",
  apple: "https://support.apple.com/en-us/104978",
  telegram: "https://core.telegram.org/bots/api",
  telegramFaq: "https://core.telegram.org/bots/faq",
  whatsapp: "https://whatsapp.github.io/WhatsApp-Nodejs-SDK/api-reference/webhooks/start/",
  googleLens: "https://support.google.com/websearch/answer/1325808",
  customSearch: "https://developers.google.com/custom-search/v1/overview",
};

const taxonomyRows = [
  ["CAT-01", "Mobile phone", "iPhone, Android phone, feature phone", "RESTRICTED", "Ask finder to use the handover code and take two clear item photos. Do not share the screen or lock-screen message.", "Staff compares unlock/access proof, model, case/marking, and in-person ID. Optional redacted Find My/Lost Mode evidence.", "Category, visible color, case shape, broad location, time window", "Phone number, IMEI, serial, lock-screen content, exact Find My location", "Two staff-selected photos", sources.american, "High-value electronic. Route to HEP/Campus Security."],
  ["CAT-02", "Laptop / computer", "Laptop, Chromebook, MacBook, handheld computer", "RESTRICTED", "Handover promptly; never ask finder to open files or power it on for proof.", "Staff checks make/model, external case, asset tag, and in-person identity. Manual serial comparison only if policy allows.", "Category, visible brand shape, color/material, broad location, time", "Files, login screen, serial number, MAC address, account details", "Two staff-selected photos", sources.american, "High-value electronic. Use security storage."],
  ["CAT-03", "Tablet / e-reader", "iPad, Android tablet, Kindle", "RESTRICTED", "Use handover code; do not ask finder to unlock the device.", "Staff compares physical case/marking and, if needed, manual unlock proof.", "Category, form factor, visible color, broad location, time", "Passcode, account data, serial/IMEI, screen content", "Two staff-selected photos", sources.american, "Treat as restricted electronic."],
  ["CAT-04", "Earbuds / headphones", "Wireless buds, charging case, over-ear headphones", "RESTRICTED", "Photograph both the item and case if present; hand over together.", "Staff checks distinctive case mark/fit and optional connection-history evidence without copying the log.", "Category, color, case shape, visible condition, location/time", "Bluetooth MAC, device name, connection history screenshot, serial", "Two staff-selected photos", sources.utsa, "Common campus item; private proof is usually needed."],
  ["CAT-05", "Smartwatch / fitness tracker", "Apple Watch, Galaxy Watch, Fitbit", "RESTRICTED", "Do not charge, pair, or reset. Handover as found.", "Staff checks strap, case, visible mark, and manual pairing/account evidence if needed.", "Category, band color/material, case shape, location/time", "Health data, account, serial, pairing code, GPS", "Two staff-selected photos", sources.psu, "Device may contain sensitive personal data."],
  ["CAT-06", "Camera / action camera", "DSLR, mirrorless camera, action camera", "RESTRICTED", "Hand over with lens/case together; do not browse photos.", "Staff checks body/lens/case and manual serial comparison if authorised.", "Category, visible brand/model, color, lens shape, location/time", "Memory-card images, serial, owner photos", "Two staff-selected photos", sources.tfl, "Do not inspect personal media for matching."],
  ["CAT-07", "USB / external storage", "USB drive, external SSD, memory card", "RESTRICTED", "Place in secure envelope; do not plug into a computer.", "Staff verifies physical marking or packaging only.", "Category, color, capacity label if visible, location/time", "File contents, device identifiers, account data", "Two staff-selected photos", sources.utsa, "Treat digital contents as private and potentially unsafe."],
  ["CAT-08", "Charger / power accessory", "Phone charger, laptop charger, adapter, cable", "LOW_RISK", "Report broad type and hand over with visible adapter/cable pieces.", "Staff checks distinctive markings or compatible-device proof if needed.", "Type, connector shape, color, brand, location/time", "Serial number, purchase record, contact details", "Two staff-selected photos", sources.utsa, "Low value unless bundled with a device."],
  ["CAT-09", "Wallet / purse", "Wallet, purse, card holder, money pouch", "RESTRICTED", "Do not open or photograph contents. Handover immediately.", "Staff checks ID and ownership privately; use a non-leading question about a hidden feature.", "Broad item type, outer color/material, broad location/time", "Card numbers, cash amount, ID details, photographs of contents", "Outer-only photos; staff approval", sources.tfl, "Immediate restricted route."],
  ["CAT-10", "Bank / travel / access card", "Debit card, credit card, transit card, gift card", "RESTRICTED", "Do not publish any number or image. Handover immediately.", "Staff follows card issuer/campus policy and verifies identity in person.", "Card type only, broad location/time", "Card number, CVV, expiry, card photo, account name", "No Lens", sources.tfl, "May be returned to issuer or campus card office."],
  ["CAT-11", "Student ID / access credential", "Student card, staff card, dorm access card, key fob", "RESTRICTED", "Handover to HEP/Security or ID office; do not post the name/photo.", "Staff follows campus card-office procedure and checks in-person identity.", "Credential category, campus zone, time", "Name, ID number, photo, barcode, NFC data", "No Lens", sources.psu, "High identity and access risk."],
  ["CAT-12", "Government ID / passport", "MyKad, passport, driver licence", "RESTRICTED", "Handover immediately to authorised office/security; do not photograph.", "Staff follows legal/campus procedure for secure return or transfer.", "Document category, broad location/time only", "Document number, name, address, face photo, nationality", "No Lens", sources.psu, "Do not list publicly."],
  ["CAT-13", "Keys / access fob", "House keys, car key, campus key, keyring", "RESTRICTED", "Handover promptly; keep any attached tag hidden.", "Staff checks non-leading description, keyring/cover, and ID. Campus keys go to lock/key office.", "Key type, keyring color, broad location/time", "Address, room number, car plate, key code, tag text", "Two staff-selected photos with tags covered", sources.tfl, "Security-sensitive. Never name the building/room in public."],
  ["CAT-14", "Backpack / bag", "Backpack, tote, handbag, laptop bag", "RESTRICTED", "Keep closed. Do not photograph contents; hand over as a single item.", "Staff checks exterior and conducts any contents handling under policy.", "Bag type, outer color/material, visible brand, location/time", "Contents, documents, labels, name tags, keys/cards inside", "Outer-only photos; staff approval", sources.utsa, "Contents may change its risk class."],
  ["CAT-15", "Jewellery / watch", "Ring, bracelet, necklace, analog watch", "RESTRICTED", "Handover promptly in secure packaging; do not value it publicly.", "Staff asks non-leading description of engraving/marking and checks ID.", "Item type, metal color, broad visible design, location/time", "Engraving text, appraisal, purchase receipt, value", "Two staff-selected photos", sources.utsa, "High-value item; storage log required."],
  ["CAT-16", "Eyeglasses / sunglasses", "Prescription glasses, sunglasses, case", "LOW_RISK", "Report style and case if present; hand over cleanly.", "Staff compares case, prescription/brand details supplied privately, if needed.", "Frame color/style, case color, location/time", "Prescription details, owner name on case", "Two staff-selected photos", sources.tfl, "Common low-risk category."],
  ["CAT-17", "Umbrella", "Foldable, long umbrella, branded umbrella", "LOW_RISK", "Report broad color/style; hand over if dry and safe to store.", "Staff checks handle, pattern, cover, or unique mark.", "Color, pattern, handle type, location/time", "Owner contact details or exact private mark before claim", "Two staff-selected photos", sources.tfl, "Common transport/campus item."],
  ["CAT-18", "Water bottle / clean container", "Reusable bottle, thermos, lunch container", "LOW_RISK", "Accept only if empty, clean, and sanitary under campus policy.", "Staff checks stickers, cap type, unique marking.", "Color, material, lid type, stickers, location/time", "Health information, unclean contents", "Two staff-selected photos", sources.usd, "Discard if dirty/unsafe per local policy."],
  ["CAT-19", "Clothing / jacket", "Jacket, hoodie, hat, scarf", "LOW_RISK", "Accept only if clean and safe to store; report size/color/type.", "Staff checks size, label, pattern, unique visible mark.", "Type, color, material, size range, location/time", "Name label, personal correspondence in pockets", "Two staff-selected photos", sources.tfl, "Items with private contents become restricted."],
  ["CAT-20", "Notebook / folder / papers", "Notebook, lecture notes, folder, diary", "RESTRICTED", "Keep closed if it may contain private notes; hand over to staff.", "Staff checks exterior, course label, or non-leading private detail.", "Broad type, cover color, exterior pattern, location/time", "Notes, names, grades, private writing, photographs of pages", "Outer-only photos; staff approval", sources.psu, "Risk depends on visible/private content."],
  ["CAT-21", "Book / textbook", "Textbook, library book, novel", "LOW_RISK", "Report title/category only; hand over to library/office as policy requires.", "Staff checks cover/edition and owner mark privately.", "Genre/course, cover color, edition shape, location/time", "Borrower record, annotations with personal data", "Two staff-selected photos", sources.stetson ?? sources.cornell, "Library books may have a separate return route."],
  ["CAT-22", "Stationery / art material", "Pen case, calculator, art tools", "LOW_RISK", "Bundle related pieces where possible; use a broad description.", "Staff checks color/brand/set contents without revealing all items.", "Type, color, set/container, location/time", "Personal notes or owner contact information", "Two staff-selected photos", sources.psu, "Low value unless bundled."],
  ["CAT-23", "Bicycle / scooter / skateboard", "Bicycle, e-scooter, skateboard", "RESTRICTED", "Use designated security storage; do not ask finder to transport unsafely.", "Staff checks frame markings, key/lock proof, purchase evidence, and local policy.", "Vehicle type, color, broad style, campus zone/time", "Serial, exact lock code, home address, GPS history", "Two staff-selected photos", sources.vanguard ?? sources.utsa, "Large-item storage and police/security policy may apply."],
  ["CAT-24", "Sports / musical equipment", "Racket, ball bag, instrument, instrument case", "LOW_RISK", "Report broad type; move to approved storage if safe.", "Staff checks case, color, distinctive external marking.", "Type, color, case shape, location/time", "Engraving, serial, private rehearsal material", "Two staff-selected photos", sources.tfl, "Upgrade to restricted if high value or personally identified."],
  ["CAT-25", "Medication / medical device", "Prescription medicine, inhaler, medical aid", "ESCALATION", "Do not store in ordinary lost and found. Contact Campus Security/health service now.", "Staff follows health/safety policy; no ownership matching workflow.", "No normal matching fields", "Medication name, prescription, health information, owner identity", "No Lens", sources.usd, "Do not accept into normal workflow."],
  ["CAT-26", "Weapon / hazardous / suspicious item", "Weapon, chemical, unknown package, illegal substance", "ESCALATION", "Do not touch or transport. Contact Campus Security/emergency route immediately.", "Security-only incident procedure; no LostLink release or matching.", "No normal matching fields", "Photos for general users, identity guesses, public location details", "No Lens", sources.usd, "Stop normal lost-and-found flow."],
  ["CAT-27", "Food / hygiene / soiled item", "Food, cosmetics, used hygiene item, dirty clothing", "EXCLUDE", "Do not accept into ordinary inventory unless campus policy specifically says otherwise.", "No claim workflow unless a local policy creates an exception.", "No normal matching fields", "Personal/health information, photos of unsafe contents", "No Lens", sources.usd, "Sanitation and storage risk."],
];

const evidenceRows = [
  ["Apple Find My / Lost Mode screenshot", "Staff-only corroboration", "Capture only with owner consent; redact shown phone number and exact map location where practical.", "Compare to physical item and claim answer. Never use as sole proof.", "Encrypted evidence store; retention per campus policy.", "Lens, online research, matching, finder/public UI", sources.apple],
  ["Bluetooth connection history", "Staff-only corroboration", "Owner may show the screen in person; record a staff attestation rather than copying raw logs when possible.", "Compare device type/case and other non-leading proof.", "Do not retain raw logs unless policy requires it.", "Lens, research, matching, public listing", "https://arxiv.org/abs/2005.08208"],
  ["Serial / IMEI / device identifier", "Manual staff comparison", "Collect only if needed for a restricted device and local policy permits it.", "Staff compares physically; do not use as an AI or score input.", "Encrypted and access-logged; shortest approved retention.", "Agent prompts, Lens, research, public/finder UI", sources.cornell],
  ["Phone / email contact", "Staff contact record", "Collect separately from item descriptions. Use only for staff notifications.", "No ownership inference.", "Encrypted contact record with documented retention.", "Matching, research, external search, finder UI", sources.apple],
  ["ID / card / passport", "Restricted custody evidence", "Do not photograph or transcribe in a public report. Route to staff/security immediately.", "In-person identity and policy route.", "Follow institutional/legal retention and transfer policy.", "Lens, research, public matching", sources.psu],
  ["Two found-item photos", "Lens eligibility input", "Staff selects two distinct exterior photos after physical custody or according to approved privacy policy.", "Confirm photos represent the same item and show no private screen/content.", "Private attachment store only; delete task copies after use.", "Public pages, raw group messages, owner proof", sources.googleLens],
];

const connectorRows = [
  ["Telegram", "School-owned bot in explicitly consented group", "Group notice + consent record before activation", "HTTPS webhook and `X-Telegram-Bot-Api-Secret-Token`; parse official update JSON", "Generic local envelope only; not live", "Build adapter, add test group, validate secret token and media path", `${sources.telegram}\n${sources.telegramFaq}`],
  ["WhatsApp", "School-owned business direct/reporting channel", "Explicit notice/opt-in; group capability must be confirmed", "Meta GET verification challenge + POST `X-Hub-Signature-256`; parse Cloud API payload", "Generic local envelope only; not live", "Create Meta asset, verify permitted scopes, do not use WhatsApp Web scraping", sources.whatsapp],
  ["Facebook", "School-owned Page Messenger", "Consent for the school Page intake", "Meta app/Page token, approved permissions, provider webhook adapter", "Generic local envelope only; not live", "Test only supported Page events; no arbitrary private-group monitoring", "https://developers.facebook.com/docs/messenger-platform/"],
  ["Instagram", "School-owned Professional account messaging", "Consent/notice for the school account intake", "Linked Page, approved permissions, provider webhook adapter", "Generic local envelope only; not live", "Test supported account messages; no arbitrary private group-chat monitoring", "https://developers.facebook.com/docs/messenger-platform/instagram"],
];

function setTitle(sheet, range, title, subtitle) {
  sheet.mergeCells(range);
  const cell = sheet.getRange(range);
  cell.values = [[title]];
  cell.format = { fill: navy, font: { bold: true, color: "#FFFFFF", size: 18 }, horizontalAlignment: "left", verticalAlignment: "center" };
  cell.format.rowHeight = 34;
  const endColumn = range.split(":")[1].replace(/\d/g, "");
  sheet.mergeCells(`A2:${endColumn}2`);
  const subRange = sheet.getRange(`A2:${endColumn}2`);
  subRange.values = [[subtitle]];
  subRange.format = { font: { color: slate, italic: true, size: 10 }, wrapText: true };
  subRange.format.rowHeight = 28;
}

function styleHeader(range) {
  range.format = { fill: blue, font: { bold: true, color: "#FFFFFF" }, horizontalAlignment: "center", verticalAlignment: "center", wrapText: true, borders: { preset: "outside", style: "thin", color: line } };
  range.format.rowHeight = 34;
}

function styleData(range) {
  range.format = { wrapText: true, verticalAlignment: "top", font: { color: navy, size: 10 }, borders: { preset: "inside", style: "thin", color: "#E8EFF7" } };
}

function applyRiskFormatting(range) {
  range.conditionalFormats.add("containsText", { text: "RESTRICTED", format: { fill: paleRed, font: { bold: true, color: red } } });
  range.conditionalFormats.add("containsText", { text: "ESCALATION", format: { fill: "#FADBD8", font: { bold: true, color: red } } });
  range.conditionalFormats.add("containsText", { text: "LOW_RISK", format: { fill: paleGreen, font: { bold: true, color: green } } });
  range.conditionalFormats.add("containsText", { text: "EXCLUDE", format: { fill: "#F2F4F7", font: { bold: true, color: slate } } });
}

const summary = workbook.worksheets.add("Read me");
summary.showGridLines = false;
setTitle(summary, "A1:H1", "LostLink common-item taxonomy", "Source-backed campus lost-property categories, evidence limits, and connector readiness. Prepared 2026-07-21.");
summary.mergeCells("A4:H4");
summary.getRange("A4:H4").values = [["How to use this workbook"]];
summary.getRange("A4:H4").format = { fill: paleBlue, font: { bold: true, color: navy, size: 13 } };
summary.getRange("A5:H7").merge();
summary.getRange("A5:H7").values = [["Use Item taxonomy to configure broad report categories and safe evidence prompts. It does not claim that every campus has the same item frequency. Use Evidence policy to keep device proof staff-only, and Connector readiness to prevent unsupported social-message monitoring. A finder and owner never contact each other directly through this process."]];
summary.getRange("A5:H7").format = { wrapText: true, verticalAlignment: "top", font: { color: slate, size: 11 }, fill: "#F9FCFF", borders: { preset: "outside", style: "thin", color: line } };
summary.getRange("A9:B9").values = [["Safety configuration summary", "Count"]];
styleHeader(summary.getRange("A9:B9"));
summary.getRange("A10:A14").values = [["Categories in taxonomy"], ["Restricted categories"], ["Escalation categories"], ["Low-risk categories"], ["No-Lens categories"]];
summary.getRange("B10:B14").formulas = [["=COUNTA('Item taxonomy'!A6:A32)"], ["=COUNTIF('Item taxonomy'!D6:D32,\"RESTRICTED\")"], ["=COUNTIF('Item taxonomy'!D6:D32,\"ESCALATION\")"], ["=COUNTIF('Item taxonomy'!D6:D32,\"LOW_RISK\")"], ["=COUNTIF('Item taxonomy'!I6:I32,\"No Lens\")"]];
summary.getRange("A10:B14").format = { fill: "#FFFFFF", font: { color: navy }, borders: { preset: "inside", style: "thin", color: line } };
summary.getRange("B10:B14").format.numberFormat = "#,##0";
summary.getRange("D9:H9").merge();
summary.getRange("D9:H9").values = [["Non-negotiable safety rules"]];
summary.getRange("D9:H9").format = { fill: paleYellow, font: { bold: true, color: navy, size: 12 } };
summary.getRange("D10:H14").merge();
summary.getRange("D10:H14").values = [["1. A found report is not custody.\n2. Only staff-confirmed IN_CUSTODY items can appear as owner matches.\n3. Device screenshots, phone numbers, IDs, serials, IMEIs, and exact GPS are staff-only evidence.\n4. A Lens result is descriptive support, never ownership proof. Fields below a measured 95% benchmark stay unknown.\n5. No finder–owner direct contact or private meetup."]];
summary.getRange("D10:H14").format = { fill: "#FFFDF5", font: { color: navy, size: 11 }, wrapText: true, verticalAlignment: "top", borders: { preset: "outside", style: "thin", color: yellow } };
summary.mergeCells("A17:H17");
summary.getRange("A17:H17").values = [["Current implementation note"]];
summary.getRange("A17:H17").format = { fill: paleRed, font: { bold: true, color: red, size: 12 } };
summary.mergeCells("A18:H20");
summary.getRange("A18:H20").values = [["The current LostLink code has custody, matching, claim, release, generic consented-intake, and benchmark-abstention paths. Live provider adapters, encrypted private uploads, task-bound Lens image retrieval, autonomous official-source research, and institutional authentication are not complete. See docs/WORKFLOW_ALIGNMENT_AUDIT.md."]];
summary.getRange("A18:H20").format = { fill: "#FFF9F9", font: { color: slate, size: 10 }, wrapText: true, verticalAlignment: "top", borders: { preset: "outside", style: "thin", color: "#F0B8B5" } };
for (const [column, width] of [["A", 28], ["B", 12], ["C", 3], ["D", 24], ["E", 21], ["F", 21], ["G", 21], ["H", 21]]) summary.getRange(`${column}:${column}`).format.columnWidth = width;

const taxonomy = workbook.worksheets.add("Item taxonomy");
taxonomy.showGridLines = false;
setTitle(taxonomy, "A1:K1", "Item taxonomy and safe matching fields", "Rows are operational categories, not a universal prevalence ranking. URLs support the category treatment.");
const taxonomyHeaders = [["ID", "Item category", "Examples", "Risk / custody", "Finder instruction", "Owner verification (staff-only)", "Safe matching fields", "Never request or expose", "Lens photo rule", "Source URL", "Operational note"]];
taxonomy.getRange("A5:K5").values = taxonomyHeaders;
styleHeader(taxonomy.getRange("A5:K5"));
taxonomy.getRange(`A6:K${5 + taxonomyRows.length}`).values = taxonomyRows;
styleData(taxonomy.getRange(`A6:K${5 + taxonomyRows.length}`));
taxonomy.getRange(`D6:D${5 + taxonomyRows.length}`).format.horizontalAlignment = "center";
applyRiskFormatting(taxonomy.getRange(`D6:D${5 + taxonomyRows.length}`));
taxonomy.getRange(`I6:I${5 + taxonomyRows.length}`).conditionalFormats.add("containsText", { text: "No Lens", format: { fill: "#F2F4F7", font: { color: slate, italic: true } } });
taxonomy.getRange(`A6:A${5 + taxonomyRows.length}`).format.font = { bold: true, color: blue };
taxonomy.getRange(`D6:D${5 + taxonomyRows.length}`).dataValidation = { rule: { type: "list", values: ["LOW_RISK", "RESTRICTED", "ESCALATION", "EXCLUDE"] } };
taxonomy.freezePanes.freezeRows(5);
for (const [column, width] of [["A", 11], ["B", 22], ["C", 29], ["D", 15], ["E", 43], ["F", 45], ["G", 37], ["H", 43], ["I", 27], ["J", 38], ["K", 31]]) taxonomy.getRange(`${column}:${column}`).format.columnWidth = width;
taxonomy.getRange(`A6:K${5 + taxonomyRows.length}`).format.rowHeight = 74;

const evidence = workbook.worksheets.add("Evidence policy");
evidence.showGridLines = false;
setTitle(evidence, "A1:G1", "Staff-only device evidence policy", "Do not turn sensitive evidence into an AI prompt, public listing, or automatic ownership decision.");
evidence.getRange("A5:G5").values = [["Evidence type", "Decision class", "Capture rule", "Staff verification", "Retention suggestion", "Prohibited channels", "Source URL"]];
styleHeader(evidence.getRange("A5:G5"));
evidence.getRange(`A6:G${5 + evidenceRows.length}`).values = evidenceRows;
styleData(evidence.getRange(`A6:G${5 + evidenceRows.length}`));
evidence.getRange(`B6:B${5 + evidenceRows.length}`).conditionalFormats.add("containsText", { text: "Staff-only", format: { fill: paleRed, font: { bold: true, color: red } } });
evidence.freezePanes.freezeRows(5);
for (const [column, width] of [["A", 31], ["B", 24], ["C", 47], ["D", 44], ["E", 38], ["F", 42], ["G", 44]]) evidence.getRange(`${column}:${column}`).format.columnWidth = width;
evidence.getRange(`A6:G${5 + evidenceRows.length}`).format.rowHeight = 70;

const connectors = workbook.worksheets.add("Connector readiness");
connectors.showGridLines = false;
setTitle(connectors, "A1:G1", "Connector readiness and official boundaries", "A generic webhook test is not permission to monitor arbitrary groups or deploy a connector.");
connectors.getRange("A5:G5").values = [["Platform", "Approved first use", "Consent boundary", "Official identity / webhook rule", "Current code readiness", "Next required test", "Source URL"]];
styleHeader(connectors.getRange("A5:G5"));
connectors.getRange(`A6:G${5 + connectorRows.length}`).values = connectorRows;
styleData(connectors.getRange(`A6:G${5 + connectorRows.length}`));
connectors.getRange(`E6:E${5 + connectorRows.length}`).conditionalFormats.add("containsText", { text: "not live", format: { fill: paleRed, font: { bold: true, color: red } } });
connectors.freezePanes.freezeRows(5);
for (const [column, width] of [["A", 17], ["B", 35], ["C", 35], ["D", 54], ["E", 28], ["F", 52], ["G", 49]]) connectors.getRange(`${column}:${column}`).format.columnWidth = width;
connectors.getRange(`A6:G${5 + connectorRows.length}`).format.rowHeight = 86;

const sourceSheet = workbook.worksheets.add("Sources");
sourceSheet.showGridLines = false;
setTitle(sourceSheet, "A1:E1", "Research sources", "Official campus, transport, platform, and product-help sources used in this workbook.");
const sourceRows = [
  ["S-01", "Transport for London", "Ten common lost-property categories, including travelcards/wallets, mobile phones, eyewear, cards, umbrellas, keys, rucksacks, purses, and jackets.", sources.tfl, "2026-07-21"],
  ["S-02", "University of Texas at San Antonio Public Safety", "Campus inventory counts for earbuds, electronics, keys, glasses, bags, jewellery, wallets, IDs/cards, chargers, and USB items; in-person claim process.", sources.utsa, "2026-07-21"],
  ["S-03", "American University", "Campus categories and immediate secure transfer of wallets, keys, electronics, and cards.", sources.american, "2026-07-21"],
  ["S-04", "Penn State procedure AD2001", "Special handling for keys, access credentials, wallets/cards/IDs, valuables, electronics, dangerous items, medication, and low-value disposal.", sources.psu, "2026-07-21"],
  ["S-05", "University of San Diego Public Safety", "Accepted items and exclusions such as medication, hazardous material, illegal substances, weapons, food, and dirty/unsafe property.", sources.usd, "2026-07-21"],
  ["S-06", "Cornell University Police", "Lost-property office workflow, in-person identification, and pre-loss recording of make/model/serial.", sources.cornell, "2026-07-21"],
  ["S-07", "Apple Support", "Find My can locate/mark lost devices; its maps and contact details are sensitive support evidence, not a safe matching signal.", sources.apple, "2026-07-21"],
  ["S-08", "Telegram Bot API and FAQ", "Privacy-mode scope, group-admin visibility, and webhook secret-token header.", `${sources.telegram}\n${sources.telegramFaq}`, "2026-07-21"],
  ["S-09", "WhatsApp Business Platform SDK", "Webhook verification challenge and `x-hub-signature-256` validation requirements.", sources.whatsapp, "2026-07-21"],
  ["S-10", "Google Search Help", "Browser/Google Lens image upload and result use; results are descriptive and require staff verification.", sources.googleLens, "2026-07-21"],
  ["S-11", "Google for Developers", "Custom Search JSON API is closed to new customers and existing customers must transition by 2027-01-01.", sources.customSearch, "2026-07-21"],
];
sourceSheet.getRange("A5:E5").values = [["ID", "Publisher", "How it informs this workbook", "Plain-text URL", "Retrieved"]];
styleHeader(sourceSheet.getRange("A5:E5"));
sourceSheet.getRange(`A6:E${5 + sourceRows.length}`).values = sourceRows;
styleData(sourceSheet.getRange(`A6:E${5 + sourceRows.length}`));
sourceSheet.getRange(`E6:E${5 + sourceRows.length}`).format.numberFormat = "yyyy-mm-dd";
sourceSheet.freezePanes.freezeRows(5);
for (const [column, width] of [["A", 11], ["B", 28], ["C", 70], ["D", 74], ["E", 16]]) sourceSheet.getRange(`${column}:${column}`).format.columnWidth = width;
sourceSheet.getRange(`A6:E${5 + sourceRows.length}`).format.rowHeight = 52;

const summaryCheck = await workbook.inspect({ kind: "table", range: "Read me!A1:H20", include: "values,formulas", tableMaxRows: 20, tableMaxCols: 8 });
const taxonomyCheck = await workbook.inspect({ kind: "table", range: "Item taxonomy!A1:K12", include: "values,formulas", tableMaxRows: 12, tableMaxCols: 11 });
const formulaErrors = await workbook.inspect({ kind: "match", searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A", options: { useRegex: true, maxResults: 100 }, summary: "formula error scan" });
console.log(JSON.stringify({ summaryPreview: summaryCheck.ndjson.slice(0, 800), taxonomyPreview: taxonomyCheck.ndjson.slice(0, 800), formulaErrors: formulaErrors.ndjson }));

for (const sheetName of ["Read me", "Item taxonomy", "Evidence policy", "Connector readiness", "Sources"]) {
  const preview = await workbook.render({ sheetName, autoCrop: "all", scale: 1.2, format: "png" });
  await fs.writeFile(path.join(outputDir, `${sheetName.replaceAll(" ", "-").toLowerCase()}.png`), new Uint8Array(await preview.arrayBuffer()));
}

const output = await SpreadsheetFile.exportXlsx(workbook);
await output.save(path.join(outputDir, "lostlink-common-item-taxonomy.xlsx"));
