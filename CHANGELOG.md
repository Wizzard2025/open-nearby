# Changelog

## 1.10.0 — 2026-12-20

The site can now be found through Google and Bing.

- New crawlable pages: a landing page in Russian (`/ru/`) and English (`/en/`), and a page for each of 64 Israeli cities in all three languages (`/c/<city>/`, `/ru/c/<city>/`, `/en/c/<city>/`), e.g. «what is open in Kiryat Yam». Each states how many supermarkets, pharmacies, petrol stations, bakeries, cafés and restaurants the map holds in that city, lists examples, and opens the map at that city in the page's language. They do not claim what is open now: the map answers that.
- `sitemap.xml` (every page with its language alternates) and `robots.txt`; the pages and the sitemap are built by `tools/seo.py` on every deploy, so counts follow the nightly data.
- The home page gets a canonical address, `hreflang` links to the three languages, structured data (schema.org WebApplication) and a text fallback with city links for crawlers that do not run scripts.
- `/?lang=ru|en|he` opens the app in that language (landing pages use it); an unknown value is ignored.
- `googleca3a458bfdbb1d53.html`: the file Google Search Console asks for to confirm that the site belongs to its owner (it is served at the site root as is), and the same confirmation as a `google-site-verification` meta tag on the home page.
- How to register the site with Google Search Console and Bing Webmaster Tools: `docs/seo.md`.

## 1.9.3 — 2026-12-19

A nicer «How to read the map» window; one wording for the support button.

- The window is redesigned: a coloured header with the map icon, one card per topic (colours, sources, how to help), a highlighted support card, and the «Got it» button fixed at the bottom. It opens with a short animation (not with reduced-motion), and scrolls inside on small screens.
- The support button in this window now reads the same as the one under the list: «תמיכה ביוצרים» / «Поддержать создателей» / «Support the creators» (it was «לתרומה» / «Пожертвовать» / «Donate»).
- The text above it says where the money goes: servers, expanding the services and buying paid services.

## 1.9.2 — 2026-12-19

The support button is now «Support the creators».

- The PayBox button at the bottom of the list and its section in the «How to read the map» window are renamed: «Поддержать создателей» / «תמיכה ביוצרים» / «Support the creators». The link is unchanged.

## 1.9.1 — 2026-12-18

The staff edit form keeps what is stored and what is typed; a button to support the project.

- Fix: the staff edit form in a place's card now reads the place's stored staff edit from the server before it can be filled in. Before, a form opened where staff edits had not been loaded (the map zoomed out further than street level) started from the shop's own details, and saving it erased the stored name, phone, website or kashrut mark. The form shows its fields greyed out for that moment; if the server cannot be reached it does not open.
- Fix: what staff type in the edit form is no longer reset when the list redraws (every minute, or when places load); the cursor stays where it was.
- A «Support development» button (Hebrew «תמיכה בפיתוח», Russian «Поддержать разработку») at the bottom of the list, and a «Support the project» section with a «Donate» button in the «How to read the map» window. Both open the project's PayBox collection in a new tab; the money goes to the servers and further development.

## 1.9.0 — 2026-12-18

Staff set opening hours by picking days and times, for many places at once.

- Staff pick hours instead of typing them: for each day «open» with from–to times, «closed» or «24 hours», an optional break, «copy to the next day», and ready-made weeks (Sun–Thu 8–20 + Fri 8–14, 24/7, every day like Sunday, Mon–Thu like Sunday). A time «to» earlier than «from» means open past midnight. The app writes the OpenStreetMap hours line itself and shows it. The picker opens from the hours field of the staff edit form; existing hours are read into it when they fit (not hours tied to sunset, seasons, months, dates or holidays, or with comments — those get a warning, so their exceptions are not lost on save).
- An «Hours dashboard» for staff (account menu): every place in the visible part of the map, with «only without hours», category and name search. Set hours for one place, or tick several (or all shown) and give them the same hours in one go, with a progress count. Tapping a name shows the place on the map, switching the category filter if needed. The list follows places loaded after it opens. Other staff edits of a place (name, phone, kashrut…) are read from the server and kept, also for areas not opened before; a visitor's hours fix that would still show over the hours staff chose is removed.
- Fix: hours tied to sunset (for example «24/6», which closes for Shabbat) used a fixed 18:00 sunset. They now use the real sunset at the place: on Friday such places close up to about 1½ hours earlier in winter and up to 2 hours later in summer than the app showed before, as they really do.

## 1.8.1 — 2026-12-18

Staff mark places from anywhere; messages follow the language.

- Admins can mark any place open or closed, and report parking, without being near it and without turning on location. Members still have to stand within 300 m of a shop (500 m of a parking spot).
- Admins are no longer stopped by «you marked this place recently» or the hourly limit, so they can correct many places in a row. Members keep both limits.
- Messages above the list (for example «You can only check in near the shop») are now shown in the language you switch to. Before, a message stayed in the language it first appeared in. Shabbat times in that line also follow the language.

## 1.8.0 — 2026-12-15

Clearer colours, and a page that explains them.

- Map colours: closed places are red, places whose hours we do not know are grey, open places stay green and those closing soon orange. Before, closed was pale grey too, so places without hours and closed places looked alike.
- «Hours not listed» is now «No hours info» (Hebrew «אין מידע על שעות»), in the card, the list and its section title.
- A «How to read the map» window: the four colours, what the dashed outline means (approximate hours), where hours come from and how to help (fix hours, report open or closed, mark kashrut and vegetarian). It opens from a small «?» next to «in this part of the map» and from a link at the bottom of the list.

## 1.7.1 — 2026-12-15

Fixes to kosher and vegetarian marks.

- Members' kashrut / vegetarian marks were refused by the database: after saving, the app asked for every column, including the hidden author. It now asks only for the mark's id and time, so marks are saved.
- Staff can confirm a shop's own value against a member's mark (for example «kosher» for a place a member marked «not kosher»): a value chosen in the edit form is kept even when it equals the shop's data.
- A «vegetarian» or «not vegetarian» mark now outweighs a vegan cuisine in the data, so such a place leaves the «Vegan» filter. A vegan cuisine counts as vegetarian.
- The nightly update keeps OpenStreetMap's `diet:vegetarian` and `diet:vegan` tags, so places tagged that way get the marks and appear in the filters after the next update.

## 1.7.0 — 2026-12-15

Kosher and vegetarian places to eat.

- Under «Eat» a second, smaller row of chips appears: «All · Kosher · Vegetarian · Vegan» (vegan places are counted as vegetarian too), with how many places nearby have each mark. It shows only in that category, so the first screen stays the same. With a filter on, a line says how many places are left out for lack of a mark («Only places with a mark: 22 of 493»): most places have no kashrut or vegetarian information yet, and no mark does not mean not kosher.
- The shop card shows the marks: kosher, kosher (meat), kosher (dairy), kosher (pareve), not kosher, vegetarian, vegan. They come from OpenStreetMap (`diet:kosher`, `diet:vegetarian`, `diet:vegan`, a vegetarian or vegan cuisine).
- Members can mark a place to eat from its card («Kosher / vegetarian»): kashrut and vegetarian, each «don't know» by default. Everyone sees the latest mark of each kind. The database takes one mark per place every 30 minutes from a person, within the shared limit of 60 reports an hour (`supabase/migrations/20261215120000_diet.sql`); who made a mark is not public.
- Staff set the same two fields in their edit of a shop; a staff edit wins over members' marks, and the form shows the values already saved, so changing another field keeps them.
- Bank Leumi Ofakim is in the town: the Bank of Israel list puts it 15 km east (right latitude, wrong longitude). A branch whose registry position is more than 5 km from its address is now placed by its address.
- Staff edits: a save or undo made while the map was loading the area is no longer overwritten by that load's older answer.

## 1.6.0 — 2026-11-29

Staff can update any shop, and Bank Leumi branch hours.

- Staff (admins and the superadmin) can edit any shop on the map, not only the ones people added: «Edit» in the shop card changes the name, type, opening hours, phone and website. The change shows to everyone and the card is marked "edited by staff". «Undo edits» (two taps) brings back the shop's own data. Opening hours: the newer of a staff edit and a visitor's fix applies. The database accepts edits from staff only (`supabase/migrations/20261129120000_shop_edits.sql`) and records who made each one; a website must be an http(s) address. The old «Rename» button for added places is replaced by «Edit».
- The shop card shows a «Website» link when the shop has one.
- Add to the home screen: on a phone's first visit, a short window explains in three steps how to put the app's icon on the home screen, for iPhone (Share → Add to Home Screen) or for Android (Chrome menu ⋮ → Install app). When Chrome offers to install the app, an «Install» button does it in one tap. It is shown once per device, and never on a computer or in the installed app.
- Bank Leumi: opening hours of 112 branches from the bank's branch pages (leumi.co.il), placed by the Bank of Israel's list of bank branches; 82 branches that were not on the map are added. Business, VIP and digital branches, satellites ("שלוחת …") and branches that work inside another branch are left out, and so are branches whose page the bank no longer has. A Leumi branch is matched only with a bank on the map, never with an ATM or with another bank whose name contains "לאומי" (such as הבנק הבינלאומי).

## 1.5.0 — 2026-11-22

Shops inside shopping centres.

- BIG Fashion Glilot: all 160 shops, restaurants and cafés from the centre's own directory are on the map, each at its unit, with its floor ("BIG Fashion Glilot, first floor") and the Hebrew and English name. Shops that were already on the map got the floor and moved to their unit; nothing appears twice.
- Opening hours: the centre's official hours (Sun–Thu 9:30–22:00, Fri 9:00–15:00, Sat 10:00–23:00, from the BIG site) apply to its shops, so they show as open (green) or closed. The card says these are the centre's hours and that some shops and cafés may differ, and the status pill is dashed like other approximate hours. Shops with their own known hours keep them: the Super-Pharm branch keeps the chain's hours.
- Search: a magnifier button next to 3D finds a place by name in any language (Hebrew, Russian, English, brand), nearest first, among the places of the map you have loaded. Choosing a result flies there and opens its card.
- No more grey twins next to chain branches: Overture often pins a Shufersal, Super-Pharm, Rami Levy, Victory or Osher Ad branch 60–150 m from the chain's official pin and in another category (Shufersal supermarkets come as "pharmacy"), so a copy without hours stood next to the real branch and looked closed. A place named after a chain within 150 m of one of that chain's official branches is now that branch (108 such copies removed across the country).
- Search results show the same status as the map: a visitor's recent "open" check-in, and the dashed pill for the centre's approximate hours. Opening a result from another category switches the list to "All", so its card is shown.
- Opening hours check across all 3,778 places that have hours: hours given with an open end ("12:00+", 33 places) showed as "No hours listed" once open; they now show "Open · closing time not given". A rule that only says `closed "…"` after the real hours (a mapper's note "closed on Shabbat") closed the place on every day; it is now read as closing the remaining days only. The other places that show as closed are closed by their listed hours. Most places on the map still have no known hours (in central Herzliya 431 of 465): they are shown as "No hours listed", not as closed.
- Good Pharm hours: the chain's 83 branch pages (goodpharm.co.il) are read nightly, with winter or summer hours as the chain lists them, including Saturday-night opening. 54 branches have hours now (five in Herzliya). They are placed at the matching store of the chain's price list, so the branches already on the map get the hours and nothing appears twice. The other 29, mostly in Tel Aviv, are placed by their address in the nightly update. A branch page marked "closed for good" is skipped.
- Bank branches no longer show "open 24/7": when a Bank of Israel ATM record matched the bank branch itself (not a separate ATM point), the round-the-clock hours of an outside-wall ATM were given to the branch. 55 branches had them, among them Discount on Sokolov in Herzliya. ATM hours now go to ATMs only, and those branches show "No hours listed" until their own hours are known.
- Geocoding: a failed request to the address service is no longer saved as "address not found", so the address is looked up again on the next run.
- Chain data fixes: Victory Bat Yam was pinned on the Emek Hefer branch (the chain's site gives both the same pin; a branch whose address is over 2 km from a shared pin is now placed by its address); Rami Levy branches sharing a name (two in Hadera, two in Beit Shemesh, two listed as Or Akiva) had the same id, so only one could be opened — each now has a name-and-street id that does not depend on the order of the chain's page; Super-Pharm's branch list repeated 37 branches across pages, which put 21 ids on the map twice. Each id is now unique.
- `tools/malls.py` turns a centre's indoor-map export into a small facts file (`data/malls/<centre>.json`: names, kind, floor, position, phone, website; no map drawings or logos). The nightly data update merges every file in `data/malls/`, so more centres can be added the same way.
- The shop card shows the centre and floor in the user's language; "the shopping centre's directory" is listed among the sources.

## 1.4.0 — 2026-11-21

Accounts, and moderation by staff.

- Browsing stays open to everyone. Adding shops, fixing hours and reporting open, closed or parking now needs an account. A guest who taps one of these sees why, and the sign-in panel opens.
- New account panel (👤): sign up with a username, email and password, sign in with email and password, «Forgot your password?» sends a reset link. Usernames are 3–20 letters (Hebrew, Russian or English), digits, `_ . -`, and must be unique. Supabase sends one email at sign-up to confirm the address. The old one-time sign-in link is gone.
- Accounts made earlier with the email link choose a username in the same panel.
- Staff roles: admins can rename or delete shops added by people, hide any shop from the map (staff still see it, marked, and can bring it back), reset fixed hours and clear open/closed and parking reports. Removing something takes two taps. The superadmin also sees the staff list and gives or takes admin rights by username.
- The database enforces all of this (row-level security, `supabase/migrations/20261121160000_accounts_roles.sql`). Clients can no longer set the time or author of a report, so a report dated in the future can no longer pin a shop as closed. The "Other shop" type in the add form is accepted by the database again; before, such shops were refused.

## 1.3.0 — 2026-11-21

Easier on phones.

- Adding a shop is a separate, step-by-step mode. A "+" button on the map starts it. Step 1 shows only the map with a pin fixed in the middle: move the map until the pin sits on the shop, then press «Here» (it starts at your location). Step 2 is a compact form under the map, with the pin still visible; it stays above the on-screen keyboard. The pin can be dragged or moved by tapping the map; Esc or × cancels. Before, the hint and the form ended up below the edge of the screen, under the list and the ad.
- First screen: the open count and the city share one line, notices (Shabbat, location) take one line and expand on tap, the ad banner takes one line. On an iPhone SE the first shop is now on screen without scrolling.
- Map buttons no longer slide under the list or into the 3D button.
- While a popup on the map is open (parking, payment) the list slides away on phones and comes back when it closes, so the popup's buttons are never under it. The layers menu no longer opens under the top pill.
- Bigger touch targets: language switch, account and theme buttons, category chips, the list handle, close buttons.
- The form's «Add to the map» button is styled as the main action.
- Close (×) buttons are announced in the current language by screen readers.
- Location on iPhone: the app no longer asks for the location by itself when it opens (only when it was already allowed). A prompt that appears before any tap is easily refused, and Safari then remembers the refusal, so later taps on ➤ failed without asking. Now the question comes when you tap ➤.
- When GPS cannot get a fix in time (often indoors), the app asks once more for the quicker network-based position instead of failing.
- If location access is blocked, the message says how to allow it (on iPhone: the Location Services and Safari website settings) instead of a generic error, and it shows in full even when only the map or a map popup is open (the popup closes so the message is seen). The English text of this message was missing.
- Hebrew place names on the map read right to left again (for example «קריית ים», not «מי תיירק»). The map now loads the right-to-left text plugin (`vendor/mapbox-gl-rtl-text.js`, @mapbox/mapbox-gl-rtl-text 0.3.0).

## 1.2.0 — 2026-11-21

Security and quality release, checked by the new release scan (`tools/sonar/`: local SonarQube + OSV.dev CVE check).

- MapLibre GL 5.24.0 → 5.24.1: fixes an XSS in map attribution sanitising (CVE-2026-85061 / GHSA-jrc7-96c5-q579).
- All scripts and styles from CDNs now carry Subresource Integrity; the GoatCounter script is the pinned `count.v5.js`.
- The vector-tile reader rejects malformed tiles instead of looping for a very long time (tiles come from a third-party server).
- Opening-hours text, map links and imported store addresses no longer use regular expressions that slow down sharply on crafted input.
- Async work (map redraws, background loads, buttons) reports failures instead of leaving unhandled errors.
- Fixed: the shade layer's "sun has set" notice showed the route's wording; the map tooltip decoded "&amp;lt;" twice.
- Accessibility: labels for the add-a-shop fields and the layers menu, text for the ad form before the script loads.
- Build: GitHub Actions pinned to commit SHAs, least-privilege workflow permissions, `duckdb` pinned.

## 1.1.0 — 2026-11-21

- Parking: «Pay for parking» buttons for Pango and Cello in the parking popup. After you report a lot (free, busy or full), the popup reopens with these buttons.
- The button opens the app's page in Google Play or the App Store, where «Open» launches the installed app (or «Install» if it is missing); the note under the buttons says so. The app does not pick the zone for you: check the zone and your plate before paying. No payment data passes through בטוח? פתוח!.
- Map popups now pan into the visible part of the map (between the top bar and the list) and lower the list on phones, so the payment buttons are not hidden under it. On very small screens (iPhone SE size) the full popup before a report is taller than the free map area: the payment buttons show after you report, or when you drag the list down.
- In dark mode the parking popup's notes use the theme colours; the payment popup closes when the parking layer is turned off.
- Version number shown in the footer.

## 1.0.0 — 2026-11-18

- First versioned beta: map and list of open shops, check-ins, parking reports, shade layer, Shabbat and holidays, Hebrew, Russian and English, light and dark themes.
