# Wallet Passes: Apple Wallet & Google Wallet — Deep Engineering Research

**Compiled:** 2026-12-11 · Sources at end · Scope: **general** (reusable for any project) with an applied section for Wssalny.
**Who this is for:** founders/engineers deciding whether to ship "Add to Wallet" experiences — loyalty, tickets, membership, coupons, IDs — without forcing an app install.

---

## 0. Executive summary (read this first)

| Question | Answer |
| --- | --- |
| What are we talking about? | **Pass/credential files that live in the phone's built-in wallet** (Apple Wallet on iPhone/iPad/Watch/Mac; Google Wallet on Android). Not payment cards — *passes* (loyalty, tickets, membership). |
| Does the user need an app? | **No.** Add via QR scan, link, email attachment, or NFC bump. This is the killer property — the wallet is the distribution channel. |
| Does it cost per pass? | **No.** Apple charges nothing per pass; Google charges nothing per pass. Apple requires the **Apple Developer Program — US$99/year** (for the signing certificate). Google requires a **business-profile issuer account, free**. |
| Is it hard? | Apple: moderate (signing infrastructure + a web service protocol). Google: easy-moderate (REST resources + JWT). Both are well-trodden with mature libraries. |
| Can the pass update itself? | **Yes.** Apple: push → device polls your web service. Google: you PATCH the object via REST → next sync shows it. |
| Can a pass hold a 30-second rotating QR offline? | **No.** Rotation requires near-real-time refresh; wallets update on push/open, not every 30s. Passes are for *stable-ish credentials* (ID, status, balance, long-lived rotating QR with server grace). Design accordingly (§15). |
| iOS or Android first? | If your audience is Egypt: Android share is large, but iPhone users skew premium and are loyal-app candidates. Build **both from day one** — Google is ~2–4h easier than Apple; Apple unlocks the Watch and the lock-screen "always there" habit. |
| Build or buy? | Prototype free with open source (§9). At <1k passes this year, build in-house. Only use paid pass platforms if you want a designer GUI and zero infra. |
| Should Wssalny do it now? | **Not before the Paymob round trip and launch.** Candidate for Phase 2+ (§16). |

**One-paragraph version.** A "wallet pass" is a cryptographically signed credential that the phone's built-in wallet renders natively. Apple's is a signed ZIP (`.pkpass`) produced by *your* server with a certificate Apple issues to you. Google's is a REST resource (`class` + `object`) referenced by a signed "Save to Google Wallet" URL. Users add them by tapping a link/QR — **no app download, no account, no store review** beyond your issuer verification. Both update after install, surface on lock screen near a geofence or time, render their own QR, and work offline. They are the strongest "no-app app" primitive on mobile today, and both ecosystems actively court loyalty/ticketing/membership use cases — including in Egypt (see §12).

---

## 1. Mental model — what this technology actually is

### 1.1 Three layers, disambiguated

1. **Apple Pay / Google Pay (payments)** — the thing you pay with. Requires bank/card-network partnerships; **not** for merchant-issued credentials. Do not confuse with:
2. **Wallet passes (credentials)** — what this document covers. Merchant-issued, render-only, barcode/NFC display + a few data fields. **No monetary value inherent** (unless the pass *is* a stored-value gift card, and even then the value lives in *your* backend, not the pass).
3. **Your backend** — source of truth. Pass = signed snapshot + pointer back to you. Nothing on the pass is trusted; it is display-only + a barcode to scan.

### 1.2 Why people use them (why it works)

- **Zero install friction.** Scan a QR on a poster/receipt → pass is in the phone. Conversion >> app install.
- **Permanent real estate.** The wallet icon sits on the home screen and the pass sits on the lock screen at the right time/place.
- **Always scannable.** Built-in barcode rendering; no camera permission, no app running — works from the lock screen (Apple: double-click side button + authenticate; Google similar gesture).
- **Updateable.** Balance/points/seat/status changes flow to the installed pass; users don't "re-install" anything.
- **Offline.** Pass data is cached on-device; passes render with no network.

### 1.3 Where wallets surface passes

- Lock screen notifications (geofence entry/exit, time relevance, or explicit update message) — the single strongest engagement lever.
- Wallet app itself (list/detail).
- Search (Spotlight on iOS indexes passes), Siri suggestions.
- Watch: passes sync automatically to paired Apple Watch / Wear OS.
- Auto-surfacing near a **location** (up to 10 locations per pass) and around a **time window** (`relevantDate` for Apple; `suppressTimeZoneAdjustment` etc. for Google equivalents).

---

## 2. Apple Wallet (PassKit) — how it works

### 2.1 The `.pkpass` file

A `.pkpass` is a **ZIP** with a fixed content contract (MIME `application/vnd.apple.pkpass`):

```
manifest.json   → { "pass.json": "<sha1>", "icon.png": "<sha1>", ... }   (SHA-1 of every other file)
signature       → PKCS#7 **detached** signature over manifest.json bytes,
                  signed with your Pass Type ID leaf certificate, including the Apple WWDR intermediate
pass.json       → the pass definition (UTF-8)
*.png           → icon (required), logo, strip, background, thumbnail (type-dependent)
*.lproj/pass.strings → optional localizations (UTF-16 if any non-ASCII!)
```

iOS verification chain (what Wallet checks at add time):
1. Parse ZIP → manifest + signature.
2. Verify PKCS#7 signature over manifest bytes.
3. Chain: leaf → bundled WWDR intermediate → Apple Root CA; check expiry/revocation.
4. Re-hash every file; must match manifest.
5. `passTypeIdentifier` == leaf cert UID; `teamIdentifier` == cert OU.

Sign it wrong (bad WWDR, expired cert, hash mismatch) and Wallet silently refuses: user sees "pass cannot be opened/added". This is the #1 Apple-side support issue; build a CI assertion for it (§9, §10.5).

### 2.2 Pass types (`pass.json` `pass` style keys — pick exactly one)

| Type | Use for | Notes |
| --- | --- | --- |
| `storeCard` | Loyalty/membership/gift cards | Most common for "shops & clubs". Supports the wide strip hero image and card-style field layout. |
| `coupon` | One-off offers / promo | Event/promo oriented; shows discount prominently. |
| `eventTicket` | Events, cinema, concerts, festivals | Renders seat/section/row fields prominently; for air/rail/ferry use `boardingPass` instead. |
| `boardingPass` | Air/rail/ferry/transit | Airline-grade; requires relevant (seat/gate/duration) fields; Apple is stricter here. |
| `generic` | Anything else (ID, membership, ticket to non-event, facility access) | Most flexibility for experiments. |
| `transitPass` | Transit agencies | Special; partnered agencies mostly. |

**Membership/loyalty for shops, gyms, clinics, schools → `storeCard`.** School/credential/membership that doesn't fit a card layout → `generic`.

### 2.3 `pass.json` — the fields that matter

```jsonc
{
  "formatVersion": 1,
  "passTypeIdentifier": "pass.com.example.loyalty",   // reverse-DNS; from your cert
  "serialNumber": "CARD-000123",                       // unique per pass INSTANCE; your handle for updates
  "teamIdentifier": "A1B2C3D4E5",                      // your Apple Team ID
  "organizationName": "Example Co",
  "description": "Example loyalty card",               // accessibility text
  "logoText": "Example",                               // shown next to logo (or omit if logo has wordmark)
  "foregroundColor": "rgb(255, 255, 255)",
  "backgroundColor": "rgb(11, 15, 13)",                // Wssalny ink — contrast matters
  "labelColor": "rgb(0, 214, 120)",                    // Wssalny green — labels only, AA contrast
  "relevantDate": "2026-12-08T09:00:00+02:00",         // surface on lock screen near this time
  "locations": [ { "latitude": 30.0444, "longitude": 31.2357, "relevantText": "Downtown branch" } ],
  "webServiceURL": "https://passes.example.com/passkit/",  // your web service (§2.5)
  "authenticationToken": "a-very-long-random-string",  // per-pass secret you mint
  "barcodes": [ {                                       // array = fallback chain; render first supported
    "format": "PKBarcodeFormatQR",                      // QR | PDF417 | Aztec | Code128
    "message": "example-member-000123",
    "messageEncoding": "iso-8859-1",
    "altText": "000123"
  } ],
  "storeCard": {
    "headerFields":  [ { "key": "balance", "label": "Points", "value": 1250, "currencyCode": "EGP" } ],
    "primaryFields": [ { "key": "holder",  "label": "Member", "value": "Ahmed" } ],
    "secondaryFields":[ { "key": "tier",   "label": "Tier",   "value": "Gold" } ],
    "auxiliaryFields":[ { "key": "since",  "label": "Since",  "value": "2024" } ],
    "backFields":    [ { "key": "terms",  "label": "Terms",  "value": "..." } ]
  }
}
```

Field caps (design to these, they are real): you get **~3 fields per row** across header/primary/secondary/auxiliary rows; long text wraps/clips; numeric alignment depends on locale. `changeMessage` on any field controls the text shown when that field changes on an update (e.g. `"changeMessage": "Balance: %@ pts"`).

### 2.4 Images & design constraints

| Slot | Purpose | Guidance (verify exact sizes in the Wallet Developer Guide) |
| --- | --- | --- |
| `icon.png` (29/58/87 px) | Lock screen + list icon | **Required.** Square, opaque, legible at 29px. |
| `logo.png` (≤160×50 @1x, wider allowed) | Wordmark next to logoText | Prefer pure vector-like flat PNG; white/transparent per bg. |
| `strip.png` (~375×123 @1x) | Hero art across card | storeCard/eventTicket only; big brand moment. |
| `background.png` (180×220) | Full-card bg | Subtle; text contrast drives legibility — test on device. |
| `thumbnail.png` (90×90) | Square accent | generic/eventTicket. |
| Color profile | sRGB | No embedded profiles; PNG, no interlacing surprises. |

Design rule: **design at 1x, export @1x/@2x/@3x**, never upscale. Keep the bundle **≪ 1 MB** (small, fast downloads matter on shop Wi-Fi). Use `passkit-visual-designer` (§9) to preview.

### 2.5 The web service protocol (updates & registration)

If `webServiceURL` + `authenticationToken` are present, Wallet calls **your** server (HTTPS only, paths relative to the URL):

| Endpoint | Purpose |
| --- | --- |
| `POST /v1/devices/{deviceLibraryIdentifier}/registrations/{passTypeIdentifier}/{serialNumber}` | Device registers for updates; body carries its APNs push token. |
| `GET /v1/devices/{dli}/registrations/{ptid}?passesUpdatedSince={tag}` | Ask which of a device's passes changed since a tag. |
| `GET /v1/passes/{ptid}/{serialNumber}` | Fetch the latest `.pkpass` (auth via `Authorization: ApplePass <authenticationToken>`). |
| `DELETE /v1/devices/{dli}/registrations/{ptid}/{serialNumber}` | Device unregisters (pass deleted on device). |
| `POST /v1/log` | Device telemetry/errors (optional but invaluable for debugging). |

Update flow: your backend bumps `lastModified` on change → sends **APNs** push with topic = your Pass Type ID (empty payload, `content-available` semantics) → device wakes, calls the registrations list, fetches changed passes via the GET above, replaces them in place. **Update latency is seconds-to-minutes, not guaranteed instant. Never rely on it for sub-minute freshness** (sound familiar? §15).

### 2.6 Delivery channels (Apple)

- **Web page / "Add to Apple Wallet" button**: serving `application/vnd.apple.pkpass` opens the add sheet on iOS Safari. Use Apple's official button artwork & guidelines ("Add to Apple Wallet" exact asset, no recoloring, correct aspect).
- **Email / Messages**: `.pkpass` attachment → tap → add sheet. MIME detection does the magic.
- **App**: `PKAddPassesViewController` (native) — for companion apps only; **the whole point is not needing one**.
- **QR on physical media**: scan → open URL on phone → add sheet. The canonical poster/sticker/receipt flow.
- **NFC**: only with Apple's explicit NFC entitlement approval (transit/student/car keys) — **not self-serve.**
- **Apple Watch**: free via pairing; design Watch-first for boarding-style passes.

### 2.7 Apple limits & gotchas (hard-won, current)

- **Certificate lifecycle**: Pass Type ID cert expires (≈1 yr); renew via Apple Developer portal; WWDR intermediate changed generations before — re-download matching intermediate if signing suddenly fails. **Calendar the renewal.**
- **$99/yr is non-negotiable**; company enrollment needs D-U-N-S.
- **One Pass Type ID = one signing cert**; you can issue unlimited passes under it. Use separate IDs per product family (e.g. `pass.com.co.loyalty`, `pass.com.co.coupon`) if revocation blast-radius or branding differs.
- **`serialNumber` uniqueness per pass type**; updates keep same serial → in-place update, no delete/re-add needed.
- **No interactivity** in pass UI (no buttons, no network calls, no JS). Back fields are static text + `webServiceURL`/links.
- **Update freshness** is poll-based; pushes can be coalesced; user can force-fetch via pull-to-refresh in Wallet. **Do not design 30s rotation for Wallet.**
- **No aggregated analytics from Apple.** You log your own web service hits (register/fetch) to count adds/opens — it's the only meter.
- **Localization**: `ar.lproj` etc. with UTF-16 `pass.strings` for non-ASCII — easy to get silently wrong.
- **iOS 27 (Sep 2026) adds consumer "Create a Pass"** (a native "turn any barcode into a pass" flow; reported in WalletWallet's 2026-05 reference and Apple's iOS 27 notes) — irrelevant to signed issuer passes, but expect some user confusion ("why does my screenshot pass exist?"). Verify behavior on a real iOS 27 device before writing support copy.
- **Brand/trademark**: use official button + don't imply Apple endorsement; Wallet passes may not misrepresent identity/authorization.

---

## 3. Google Wallet (Android) — how it works

### 3.1 Architecture: resources, not files

Google Wallet has **no file format to sign**. You define JSON resources via the Google Wallet REST API and hand users a signed JWT link. Wallet fetches data from Google's servers.

```
Class  (template, shared)   loyaltyClass | genericClass | giftCardClass | offerClass | eventTicketClass | flightClass | transitClass
Object (instance, per user) loyaltyObject | genericObject | …
```

- **Class = program definition** (branding, issuer, points label, T&Cs, Smart Tap settings). Create once via REST or the console. Update class → all passes in it pick up the change on next sync.
- **Object = one cardholder's pass** (account id, name, points balance, barcode value, state, validity). One class → many objects.
- Generic class/object put visuals (logo, heroImage, hexBackgroundColor) on the **object** itself; typed passes (loyalty/offer/ticket/…) put branding on the **class**.

API base: `https://walletobjects.googleapis.com/walletobjects/v1/` (paths e.g. `genericObject`, `genericObject/{id}`, `genericObject:addMessage`). Auth: OAuth2 service account (REST) or SHA-1 of your Android signing cert (SDK).

### 3.2 Issuer account & the two modes (the thing that surprises everyone)

| Mode | Who can save passes | When |
| --- | --- | --- |
| **Demo Mode** (default at creation) | Only Google accounts with **Admin/Developer** role on your issuer account + explicitly added **test accounts**. Passes are prefixed **"[TEST ONLY]"**. | Before Google approves you. Perfect for dev/QA. |
| **Publishing access** | **Anyone.** "[TEST ONLY]" prefix disappears. | After you request it and Google reviews you: complete **Business Profile** (legal business info + payments profile), create **≥1 Passes Class**, have pass screenshots ready → request via console → Google team review (community-reported in days, officially "notify when approved"; the support docs describe the prerequisites precisely). |

Practical path: create issuer account → build one class + one object → issue to yourself as test account → request publishing access → iterate. **You do NOT pay anything.** Google's friction is *business verification*, not money. (Contrast: Apple's friction is money.)

### 3.3 The "Add to Google Wallet" button & JWT

```text
https://pay.google.com/gp/v/save/<SIGNED_JWT>
```

Unsigned claims → sign with service account key (RS256) → append → button links to it. Required claims:

| Claim | Value |
| --- | --- |
| `iss` | service account email (NOT your personal Gmail) |
| `aud` | `"google"` (literal) |
| `typ` | `"savetowallet"` (literal) |
| `iat` | unix seconds |
| `origins` | allow-list of domains hosting the button (**required** or the save flow breaks / X-Frame-Options errors) |
| `payload` | `{ genericObjects: [ {...} ] }` or `{ genericClasses:[…], genericObjects:[…] }` (inline class+object works for demos; production: pre-create class, reference by id) |

UX parity with Apple is achieved by pairing the two buttons and **degrading to a plain code** for third platforms (Huawei/Samsung/other phones) — gift-card vendors converge on this pattern (see shopappy case in sources).

### 3.4 Updates, states, engagement messages

- **Update**: `PUT/PATCH walletobjects.googleapis.com/walletobjects/v1/<objectType>/{objectId}` with the changed fields → Wallet syncs "next time the user opens Wallet" (near-instant in practice). No APNs analog needed; Google handles delivery.
- **States**: object `state`: `ACTIVE` | `EXPIRED` | `INACTIVE`. Archived/`DELETED` semantics exist; removal on-device is best-effort (user can also swipe-delete; re-tapping your button re-links the same object — no duplicates).
- **Engagement messages**: `:addMessage` endpoint displays a text card on the pass ("2× points this weekend") — an Apple analog is field `changeMessage` (shows on update) — use these sparingly; they render in the wallet detail view.
- **Geofencing**: `locations` on the object/class surface the pass on lock screen near coordinates (radius system-managed).
- **Smart Tap (NFC)**: passes of several types can carry NFC (`smartTapRedemptionValues`) — requires NFC-capable terminals/POS (common in Japan/US, rare in Egypt today) **and possibly Google approval**. For Egypt: barcode-first.

### 3.5 Pass types — pick the closest fit

| Type | Use for |
| --- | --- |
| `Generic` | **Memberships, IDs, badges, anything custom.** Most flexibility; header/subheader + `textModulesData` + `linksModuleData` + `infoModuleData` (image+text modules). |
| `Loyalty` | Points/tier cards; structured `loyaltyPoints {label, balance {int}}` + `rewardsTier`. |
| `Gift card` | Stored value (value lives in YOUR backend). |
| `Offer` | Coupons/promo (`discountType`…). |
| `Event ticket` | Events; fields like section/row/seat. |
| `Flight` / `Transit` | Travel; partnered programs mostly. |

Generic guidance: if a human can't categorize your pass in 2 seconds, use Generic + great design rather than forcing Loyalty semantics.

### 3.6 Google limits & gotchas

- **Business verification is the wall.** Individual hobbyist without any business face online (site, name, contact) may stall in review; prepare website + privacy policy + terms + logo + support email **before** requesting publishing access (same kit you already needed for Paymob/XPay onboarding — reuse it).
- **"[TEST ONLY]" prefix** until approved — embarrassing in a launch screenshot; request access early.
- **Object/class ID format**: `<issuerId>.<suffix>`; suffix `[a-zA-Z0-9._-]{1,64}`; store your ids; **you cannot rename** later.
- **Re-save dedupe**: same user + same object = no duplicate (good); users can remove passes — handle `UNLINK`/re-add gracefully (re-tap re-links, object persists).
- **Barcode**: you provide `barcode {type (QR_CODE, AZTEC, PDF_417, CODE_128), value}` — Wallet renders it. Aztec renders smallest/cleanest on small screens; QR is universally scan-friendly.
- **Max sizes**: heroImage 1032×336 recommended; logos ≤…; barcode values ≤ 255 chars recommended (some scanners choke > ~700 bits); text fields truncate (~60 chars/line visually).
- **No console analytics worth the name**: instrument your own `/save` handler + object fetch logic; Google shows save counts loosely for Offers only.
- **Availability**: see §12. Egypt is now inside the rollout.

---

## 4. Head-to-head — Apple Wallet vs Google Wallet

| Dimension | Apple Wallet (PassKit) | Google Wallet (Passes API) |
| --- | --- | --- |
| Issuer prerequisite | Apple Developer Program **$99/yr** + Pass Type ID cert | Business Profile on Google Pay & Wallet console + review (free) |
| Machine auth | You hold signing cert + WWDR intermediate | Service account JSON key (REST) / SHA-1 (SDK) |
| Pass definition | `pass.json` + images → signed `.pkpass` ZIP | JSON pass resources (class + object) in Google's cloud |
| Signature & verification | PKCS#7 detached; Apple verifies chain at add time | JWT-signed save link; Google validates RS256 |
| MIME/delivery | `application/vnd.apple.pkpass` → Safari opens add sheet | `https://pay.google.com/gp/v/save/{jwt}` → Wallet saves |
| Offline rendering | ✅ native | ✅ native |
| Add from email/QR/link | ✅ (MIME) | ✅ (save URL) |
| Update model | APNs → device polls your web service | You PATCH object; syncs on open |
| Update latency | sec–min (best effort) | near-instant on next sync |
| Delete/revoke | `voided: true` flag → pass shows voided | `state: EXPIRED/INACTIVE` → shows expired |
| Barcode formats | QR, PDF417, Aztec, Code128 | QR, PDF417, Aztec, Code128 |
| NFC | Apple entitlement (restricted) | Smart Tap (terminal + approval) |
| Lock-screen surfacing | `locations[]` (≤10), `relevantDate` | `locations[]`, `validTimeInterval`/`smartTap…` |
| Engagement messages | field `changeMessage` | `:addMessage` (text cards) |
| Watch/Wear support | ✅ auto sync | ✅ auto sync |
| Analytics | none (your web service logs) | thin (your API logs) |
| Pass size | ≪1 MB target, ~10 MB cap | resource size limits generous; image URLs hosted by you |
| Cost per pass | $0 | $0 |
| Approval gate | money + crypto hygiene | business review (days) |
| Maturity of docs/tooling | excellent; many libraries | good; official samples + growing SDKs |

**Trade verdict:** Apple costs money and is more ceremonial; Google costs paperwork and is friendlier to iterate. **Ship both behind one internal abstraction** (§10.1) so your backend issues passes, not files.

---

## 5. The distribution UX — where the magic happens

The pattern that wins (observed across Starbucks, Dunkin', airlines, gym chains, and gift-card platforms):

```
[ physical touchpoint: receipt / poster / table-tent / SMS / email / QR sticker ]
        │  scan
        ▼
[ your HTTPS page: "Add your Wssalny pass" ]
        │  UA-sniff → two buttons
        ├── iPhone/iPad/Watch ──► .pkpass download → Wallet add sheet
        └── Android ────────────► Save-to-Google-Wallet URL (JWT)
        └── other ─────────────► plain member number + "save to anything" fallback page
```

Rules of the road (both platforms, and Apple/Google brand guidelines):

1. **Official buttons only.** Apple: "Add to Apple Wallet" artwork, unmodified, correct colors. Google: "Add to Google Wallet" artwork. No "Get Pass" creative games.
2. **One primary action** above the fold; instructions below ("Scan with your camera").
3. **No personal data in the barcode** beyond opaque ids (§11 privacy).
4. **Design for the lock screen**: logo readable at arm's length, high contrast, `labelColor` only for labels.
5. **Failure states**: Wallet not installed (rare), cert/account broken → your page must degrade to a web pass (HTML member card + big barcode) — never dead-end.
6. **Deep-linkable**: the add URL must work from SMS/email/QR with no login (that's the whole point).
7. **Post-add**: show "Open Wallet" deep link (`/iOS: itms-apps?… or just "open from lock screen" copy`; Android intent) + optional "Add to home screen" upsell for your PWA.
8. **Track**: count `.pkpass` downloads + save-URL hits + your web-service registrations (Apple) → real "adds" metric without any third party.

Channel notes: **QR** beats links for anything physical; **email/SMS** beats QR for receipts; **in-app PKAddPassesViewController** is for existing-app upsell only; **NFC tap-to-add** exists on Google (Smart Tap) — skip for Egypt now.

---

## 6. Creative patterns — what passes are actually good at

### 6.1 Loyalty & points (the flagship)
- Scan member card at POS → points accrue; pass shows balance live; tier upgrades push `changeMessage`/`addMessage` ("Welcome to Gold 🥇").
- **Starbucks-style** turning the pass into the payment method is NOT possible for mere passes (no stored value movement) — but **gift cards with backend balance** are: pass displays balance, POS decrements, push refreshes. Works fully offline for display; balance freshness best-effort.

### 6.2 Gift cards (stored value, provider-agnostic)
- Pass = visual + barcode; **value lives in your ledger** (or a provider like shopappy/Passkit/WalletWallet). Top-up → push update; scan at POS → redeem via your API or processor. Omnichannel (online/in-store) with one balance — this is the gift-card-platform sweet spot.
- Caution: refund/chargeback balance handling is a ledger problem, not a wallet problem. Keep the pass dumb.

### 6.3 Coupons & offers
- `coupon`/`offer` types; single-use barcodes with server-side redemption (state: used/void); campaign pushes for win-back ("We miss you — 20% off this week" via update message). Expiry via `expirationDate` — pass greys out automatically.

### 6.4 Event tickets & boarding
- One-off QR admission; rotating-QR for high-security venues is NOT safe (see §15) — use short-lived scan windows + server-side nonce redemption instead. Assigned seating renders seat/row/gate in primary fields. Void/reissue flows must handle resend (new barcode, same serial → in-place replace on Apple; object update on Google).

### 6.5 Memberships & credentials (clubs, gyms, clinics, schools, unions, notaries, syndicates)
- `storeCard` for card-like membership; `generic` for credential-like (name, ID, role, validity, photo as `thumbnail`/strip).
- **Strong fit for Egypt**: professional syndicate IDs, university student IDs, club members, clinic files, gym memberships, co-working access — anywhere a visual "I belong" + a scan at the door works. Wallet on lock screen replaces the plastic card.

### 6.6 Transit & access (speculative, heavy lift)
- Apple entitlement + Google Smart Tap + reader hardware. Real-world for transit agencies; for SMBs: barcode-first admission control (gym turnstiles scanning QR is simpler and reader-agnostic).

### 6.7 Loyalty-for-non-retail
- Coffee/bakery stamp cards (punch count as primary field), pharmacy refill reminders (relevantDate for pickup day), pet vaccination cards, car-service mileage, warranty cards, school parent-teacher pass, hotel room keys (barcode door locks), parking sessions, metro season tickets.

### 6.8 What passes are NOT good at
- ❌ Payments (stored-value *movement*), ❌ 30-second rotating security tokens, ❌ rich media/interactivity/animations, ❌ serving as legal ID (except in rare issuer programs), ❌ push-marketing spam (wallets suppress abusive pushes; degradation is real), ❌ silent background data (no telemetry beyond your web service).

---

## 7. Reference UX flows ("add me at the peak moment")

1. **Checkout add** (receipt page, post-purchase): "Get a digital copy of your gift card → Add to Wallet" with two buttons side by side. Measure: add-conversion; this single page is the highest-ROI wallet surface you will ever ship.
2. **In-store poster**: table tent QR → UA-aware page → pass appears on lock screen **for the current visit** (`relevantDate` = now, location = store). Slightly creepy-useful; default this ON with clear setting screen.
3. **Onboarding**: after signup, full-screen "Skip the plastic" interstitial with animated pass→phone mock. One tap → add.
4. **Event entry**: ticket email contains Add-to-Wallet button; at venue, double-click/ gesture → QR scans; staff app shows green/red.
5. **Expiry nudge**: 14 days before expiry → `changeMessage`/`:addMessage` "Your membership expires soon — renew" + renewal link on back field (Apple back fields are tappable links!) / `linksModuleData`.

---

## 8. Industry benchmarks & precedents (as of late 2026)

- **Starbucks** (App only, not open passes — the cautionary tale: their Wallet integration shows value *with* app, not without).
- **Dunkin'/Walgreens/CVS** (US): coupons & loyalty via Apple/Google Wallet via store-card passes.
- **Gift-card platforms** (shopappy, PassKit/PassNinja/Passcreator, WalletWallet): retail-agnostic stored-value passes, QR at POS, reload-and-push — the closest public blueprint to "Wssalny as pass issuer".
- **Airlines** universally ship boarding passes; **event platforms** (Eventbrite, Dice) ship ticket passes with lock-screen surfacing.
- **Museums/zoos/theme parks** (memberships + day tickets), **pharmacies** (refill), **universities** (student ID) — all production precedents of the generic-membership pattern.
- **Apple itself** uses passes for Watch bands, Apple Store pickup, and driver's licenses (US states) — identity-grade issuance is a thing, via tightly controlled programs.

**Design language cue:** passes with strong photography (strip.png) outperform flat brand cards; Arabic wordmarks need `pass.strings` UTF-16 care; keep logo monochrome-white on dark backgrounds.

---

## 9. GitHub & open-source landscape (Dec 2026)

Star counts = live search 2026-12-11; repos identified are actively maintained enough to evaluate. "What to take" = the reusable engine/idea.

### 9.1 Apple `.pkpass` generation — libraries

| Repo | ★ | What it is | Take |
| --- | --- | --- | --- |
| [`alexandercerutti/passkit-generator`](https://github.com/alexandercerutti/passkit-generator) | ~1.28k | Node.js pass generator, npm `passkit-generator` 3.7.1, active (updated today), TS defs | **Primary Apple generator for JS/TS backends.** Passbook-class API; handles signing if you feed certs. |
| [`tschoffelen/php-pkpass`](https://github.com/tschoffelen/php-pkpass) | 984 | PHP `.pkpass` builder | Reference implementation of manifest/signature pipeline; great reading even if you use Node. |
| [`tinovyatkin/pass-js`](https://github.com/tinovyatkin/pass-js) | 742 | Node Apple Wallet pass generator | Secondary Node option; compare API ergonomics with passkit-generator. |
| [`SeineEloquenz/fosswallet`](https://github.com/SeineEloquenz/fosswallet) | 479 | FOSS .pkpass wallet app (Material Design 3) | Not an issuer library — a full open-source *wallet* to study how passes are parsed/verified/rendered on Android. |
| [`tomasmcguinness/dotnet-passbook`](https://github.com/tomasmcguinness/dotnet-passbook) | 347 | .NET (C#) passbook generator (+ 109 ★ validator) | If any teammate is .NET; the sibling validator repo is ideal for CI signature checks. |
| [`devartis/passbook`](https://github.com/devartis/passbook) (Python) | 297 | Python pass generator | Python services. |
| [`chiiya/passes`](https://github.com/chiiya/passes) + [`chiiya/laravel-passes`](https://github.com/chiiya/laravel-passes) | 68 + 37 | PHP + Laravel for **both** iOS & Android passes | Useful dual-platform PHP starting point. |
| [`apple/pass-builder`](https://github.com/apple/pass-builder) | ~101 | **Apple's official** Swift pass builder sample | Ground truth for signing; read the Swift code to understand manifest/signature exactly. |
| [`tutu-wallet/passes-android`](https://github.com/tutu-wallet/passes-android) | 189 | Android pass-handling kernel (Walt wallet) | Android-side reference for parsing/verification/storage — reading for edge cases. |
| [`alexandercerutti/passkit-visual-designer`](https://github.com/alexandercerutti/passkit-visual-designer) | 188 | Open-source visual pass designer (web) | Use to preview passes without iPhones; great for design iteration. |
| [`a2/passcards-swift`](https://github.com/a2/passcards-swift) | 93 | "A simple Apple Wallet server" (Swift) | Compact reference of a whole issuer service, Swift-flavored. |
| [`oscartrevio/passlet`](https://github.com/oscartrevio/passlet) | 16 | Unified Apple + Google pass issuer | Small, but conceptually closest to "one API → both stores". |
| [`dev-family/react-native-wallet-manager`](https://github.com/dev-family/react-native-wallet-manager) | 215 | RN manager: Apple Wallet + Google Wallet add flows (iOS & Android) | If a future RN app ships wallet buttons. |
| [`jolicode/wallet-kit`](https://github.com/jolicode/wallet-kit) | 12 | PHP kit — one fluent API for Apple + Google payloads | Modern PHP dual-wallet modeling. |

### 9.2 Google Wallet — official samples & tooling

| Repo | ★ | What it is | Take |
| --- | --- | --- | --- |
| [`google-wallet/rest-samples`](https://github.com/google-wallet/rest-samples) | ~403 | **Official** Node/Python/Java/C#/PHP/Go samples: create classes, objects, JWT save links, update flows | The canonical starting point — clone, run locally with your issuer creds. |
| [`google-wallet/android-quickstart`](https://github.com/google-wallet/android-quickstart) | ~100s | Official Android quickstart (SDK path) | If shipping an app that saves passes via SDK. |
| npm: no official Google Wallet SDK package | — | verified 2026-12-11 | Use plain REST + JWT signing (e.g. `googleapis` or `jsonwebtoken`/`jose`); keeps you version-independent. |
| `@google-pay/pass-rest-api-repackaged` (community) | niche | mostly unmaintained repackage | **Avoid.** |

### 9.3 Evaluation shortlist (what I'd actually use)

- **Node/TS:** `passkit-generator` + official `rest-samples` patterns + `jose` (RS256) for the Google JWT. This stack is ~80% of a production issuer.
- **PHP:** `php-pkpass` + `google/apiclient`.
- **Python:** `passbook` + `google-auth` + `cryptography`.
- **No-code/low-yes:** passitsu/passlet or a commercial platform (§8) for design + hosting; keep your own backend for business logic regardless.

---

## 10. Implementation architecture (general, production-grade)

### 10.1 Issue pipeline (backend-agnostic)

```
        ┌─────────────────────────────────────────────┐
        │ Your product service (source of truth)       │
        │  - members, balances, tiers, redemptions      │
        └───────┬──────────────────────┬─────────────-─┘
                │                      │
     ┌──────────▼──────────┐ ┌─────────▼─────────────┐
     │ Apple pass service  │ │ Google object service │
     │  .pkpass builder    │ │  REST class/object    │
     │  signing (cert)     │ │  upsert via API       │
     └──────────┬──────────┘ └─────────┬─────────────┘
                │                      │
     ┌──────────▼──────────┐ ┌─────────▼─────────────┐
     │ store .pkpass blob  │ │ cache object JSON     │
     │ (R2/S3/disk) keyed  │ │ (for web preview)     │
     │  by serialNumber    │ │                       │
     └─────────────────────┘ └───────────────────────┘
```

One API surface to product: `POST /wallet/issue {memberId}` → returns signed URLs for both platforms (`/wallet/apple/{token}.pkpass`, `/wallet/google/{jwt}`), records issuance; `POST /wallet/update {memberId}` → regenerates/patches; `POST /wallet/void`. Both sides behind a feature flag.

### 10.2 Apple web service (mandatory for updates; you run it)

Implement the §2.5 endpoints against your DB:

```
devices(deviceLibraryIdentifier, pushToken, platform)
registrations(deviceLibraryIdentifier, passTypeIdentifier, serialNumber, createdAt, lastFetchedAt?)
passes(serialNumber UNIQUE, passTypeIdentifier, authTokenHash, payloadJson, lastModified, voided BOOLEAN)
```

- Hash `authenticationToken` at rest (SHA-256) — treat like a password.
- On change → APNs **empty alert push** with `apns-topic = passTypeIdentifier` (certificate-based or token-based APNs auth; 2026: token-based strongly preferred) → device re-fetches → you serve fresh `.pkpass` with new `lastModified`.
- Log every hit → metrics: registrations (adds), fetches, deletes (unregisters). **This is your only funnel.**

### 10.3 Google sync

- Pre-create **one** class per program; store `classId`.
- Issue = `INSERT object`; re-issue = `GET` → merge → `PUT`; balance change = `PATCH { loyaltyPoints.balance, ... }` or `:addMessage`.
- No service to "receive" sync requests; Google pulls on device open — you just keep resources current.

### 10.4 Storage & keys

- Apple cert: store `.p12`/`.pem` + password in your secret manager (**never git**); WWDR intermediate cached; rotate before expiry.
- Google service account JSON: same treatment. Scope: `https://www.googleapis.com/auth/wallet_object.issuer` (verify current scope name in console).
- Minimize PII on passes: **opaque serial**, name (optional), balance, tier. Never NRIC/phone/national-ID on the barcode or back.

### 10.5 Testing strategy

- CI: build a pass with a fake cert → parse ZIP → verify manifest hashes → verify signature with a pinned root (fail the build otherwise). `signpass`-style tooling or `openssl smime -verify` works headless.
- Golden-file tests for `pass.json` shape; schema validation per pass type.
- Device matrix: physical iPhone (dev cert) + emulator with Google test accounts; both renderers lie differently than the designer.
- Chaos: expired cert, wrong WWDR, revoked serial → ensure UI shows "renewed pass" flow.

---

## 11. Security, privacy & trust

- **Barcode = bearer token.** Anyone who sees it can present it. For paid-admission or spendable-value passes: short redemption windows, one-time nonces server-side, and anomaly alerts. For membership: fine.
- **No PII in the value.** `message` should be an opaque random id; look up member server-side at scan time.
- **Pass forgery risk is low** (signing) but **barcode screenshot forwarding is trivial** — treat passes as "whoever holds the phone", not identity proof. For legal-ish credentials, require photo-on-pass + staff judgement, exactly like plastic cards.
- **Privacy posture**: passes sync via Apple/Google servers inside your control only via your endpoints; minimize what you collect (registrations: device id hashed + push token; store hashed). Declare pass data in your privacy policy (Egypt PDPL applies — name it explicitly).
- **Voided passes stay visible but marked**: use `voided: true` (Apple) / `state: EXPIRED` (Google) instead of deleting data; users keep a historical receipt, you stop redemption.
- **Don't over-push**: abuse of update messages degrades trust and can get your issuer privileges reviewed; keep messages ≤ 1 per meaningful event.

---

## 12. Egypt & MENA — where things stand (Dec 2026)

- **Apple Pay: live in Egypt since 12 Dec 2024** (CBE tokenization; NBE, Banque Misr, CIB, Meeza rails). Apple Wallet on iPhones sold in Egypt is fully functional; PassKit passes add normally.
- **Google Wallet (passes + tap-to-pay): announced for Egypt late 2025/2026 rollout** — Google's own 2026-10-13 Pay & Wallet release notes list Egypt with an asterisk ("live or will soon be live"), alongside Jordan/Pakistan (launched 2026-03-11). Treat **issuer-account availability for an Egyptian business as "verify in console"** before committing launch copy.
- **Bank cards**: Meeza co-badge cards support Wallet tokenization; consumer wallets work — this mostly matters for the payments roadmap (Paymob), not passes.
- **Practical posture for an Egypt-first product**: ship both platforms; Android carries the volume, iPhone the loyalty. If Google's issuer console is closed to you today, you can still ship Apple passes immediately and Android via a waitlist page.
- **Paymob** (payment processor) supports Apple Pay & Google Pay as checkout methods — independent of pass issuance but shares the "wallet" mindshare; mention in comms without conflating the two.

---

## 13. Cost math (annual, side by side)

| Item | Apple | Google |
| --- | --- | --- |
| Account | Developer Program **US$99/yr** (personal or company; company needs D-U-N-S) | **$0** (issuer + Business Profile) |
| Cert infra | $0 (you keep .p12 safe; CI signs) | $0 (service-account JSON) |
| Hosting | your existing backend (Workers/VPS) — effectively $0 marginal | same |
| Per-pass fees | **$0** | **$0** |
| Optional designer/SaaS | $0–$500/yr (§14) | $0–$500/yr |

**Break-even framing:** Apple's $99 is an insurance premium on distribution — cheaper than a single retained loyalty install vs an app.

---

## 14. Build vs buy — pass platforms (2026 pricing snapshot)

| Platform | Model | Rough cost | Notes |
| --- | --- | --- | --- |
| Open source (self-host) | code+infra | **$0–$99/yr** (Apple fee) | Max control; you own the protocol. **Default choice for engineers.** |
| WalletWallet API | API, free tier 1,000 creations/updates per month; Pro $39/mo | $0–$468/yr | Generous free tier; good for SMB. |
| PassKit (passkit.com) | platform + per-pass tiers | **$39.50/mo** (~$474/yr) + 0–250 passes free tier; **requires your own Apple cert** | Full designer + hosting + updates. |
| PassNinja | per template + per-pass/mo | ~$21/mo + ~$0.11/pass/mo | Simple; watch unit costs at scale. |
| WalletPassBuilder | credits | ~$490/yr / 1,000 credits | Prepaid credits model. |
| Passcreator | annual platform | ~$1,180/yr | Enterprise-ish (wallet + broader offer suite). |
| EpassCard | freemium | free ≤20 passes → ~$10/mo; **signs without your Apple account** | Fastest zero-Apple-relationship start; vendor holds signing. |

Decision rule: **prototype open-source free; adopt a platform only if your designer needs a GUI and you refuse to own signing infra**, or you lack iOS signing entirely (EpassCard path). For a product already paying for Cloudflare + Paymob, self-hosting incremental cost is $99/yr + a weekend.

---

## 15. Hard limitations & design traps (read before designing)

1. **No sub-minute freshness.** Both platforms sync passively (push→poll / on-open). Anything needing <1-minute accuracy (live queue tickets with countdowns, rotating 30s sees) **does not belong in Wallet** — put that in the PWA/app.
2. **Rotation/security tokens**: Wallet barcode is static between updates. If you need anti-screenshot ticketing: use event apps/door-scan nonces, not "15-second QR in pass".
3. **Back fields are text + links only** (Apple); `linksModuleData` (Google) is tappable — deep-link to web actions (renew, top-up, redeem), which is the right seam anyway.
4. **Limited field count** (≈3/row; auxiliary truncate): design ruthlessly — 1 hero metric, 2 supporting fields, 1 barcode.
5. **Update storms**: 100k members × naive push = thundering herd on your origin. Batch, jitter APNs sends, and serve `.pkpass` from R2/CDN by serial.
6. **Delete≠Revoke**: users can delete passes; you cannot force re-add; `voided` keeps audit trail but the barcode can still be *seen* — disable redemption server-side on void.
7. **Cross-region sync lag** on Google near launch in new markets (Egypt) — validate on real Egyptian devices/accounts before launch PR.
8. **Brand guideline rejections**: wrong button artwork or coercive copy gets issuer-reviewed; keep artwork official.
9. **Localization debt**: en/ar `pass.strings` must stay in sync with `pass.json` keys; automate generation from your i18n pipeline.
10. **Analytics poverty**: measure adds (downloads + registrations), redemptions (POS scans), and expiry-renew conversions — not opens (unknowable).

---

## 16. Wssalny-applied ideas (Phase 2+, not now)

Applied reading of the research above — to be evaluated **after** launch + Paymob round trip:

1. **"Essential Credits member card"** — `storeCard` pass: member name, credit balance, plan tier, Wssalny logo strip; barcode = opaque id; POS/app scan credits when a customer buys service. Balance push on each top-up.
2. **Gift-card balance pass** — sell EGP-denominated Wssalny gift cards; pass holds balance; retailer scan redeems via your API; reissue balance pushes. (Reuses §14 ledger discipline.)
3. **Provider verification badge** — providers get "Verified by Wssalny" credential pass for on-door display (join-us flyers → scan → pass proves verified status at client sites). Generic pass; strong B2B2C wedge.
4. **Event passes** — community events ("Wssalny community day") tickets with lock-screen surfacing — cheap marketing engine.
5. **Coupon campaigns** — win-back coupons: push "20% off your next service this week" after 60 idle days; measure assisted redemption.
6. **Not now because**: launch focus, single bio-link funnel, Paymob settlement flow, no POS hardware in Egypt for Smart Tap, and no store/catalogue pages to drive scan volume yet (the pass is a distribution amplifier, not a standalone channel).

**Suggested sequencing**: after first live Paymob payment + settlement → 2-week Wallet spike (issue loyalty card from production DB to team devices; measure add-rate via TestFlight of the pass link in-app) → decide.

---

## 17. Step-by-step starter checklist (copy-paste into your project)

### Apple
- [ ] Create App ID + Pass Type ID (portal) + download profile.
- [ ] Issue cert via portal (or Keychain CSR), download WWDR intermediate matching generation.
- [ ] Build a test `.pkpass` locally (passkit-generator) → inspect with `openssl smime` → airdrop to iPhone → add.
- [ ] Stand up web service endpoints (§2.5) with hashed tokens + log drain.
- [ ] Wire change→APNs push; verify update arrives on device.
- [ ] CI assertion: manifest hash + signature verification.
- [ ] Button artwork; landing page (UA-sniffed); email attachment path.
- [ ] Monitoring: cert expiry alert (≤30 days), push error rate, registration count.

### Google
- [ ] Create issuer account (ever-free) → Business Profile complete → privacy policy + T&Cs live.
- [ ] Create **Loyalty or Generic class** via REST/console; screenshot proofs for review.
- [ ] Request **publishing access**; keep reference emails.
- [ ] JWT signer (`jose`/`jsonwebtoken`) with `aud: google`, `typ: savetowallet`, `origins` set.
- [ ] Launch page with official "Add to Google Wallet" button; track save-URL hits.
- [ ] `PATCH` balance flow wired to your ledger; `:addMessage` for campaigns.
- [ ] Test on ≥3 Android devices/accounts in Egypt region; verify not "[TEST ONLY]" after approval.

### Both
- [ ] Privacy policy names pass data handling (PDPL note).
- [ ] Opaque barcode ids; server-side redemption; void path.
- [ ] Fallback: web member card page for non-wallet visitors.
- [ ] Metrics dashboard: issued / added / updated / redeemed / churned-by-delete.

---

## 18. Sources (Dec 2026 snapshot)

- Apple Developer — PassKit docs: "Wallet Developer Guide", `PKPass`, `PKAddPassesViewController`, Pass Type IDs & certs; iOS 27 release notes (consumer Create a Pass).
- WalletWallet — "PKPASS Complete Reference" (2026-05), "Anatomy of an Apple Wallet Pass" (2026-09) — format internals, update protocol.
- Google Developers — "Passes: Classes and Objects", "Working with JWT", "Requesting publishing access", "Setting up a Google Wallet API issuer account", "Google Pay & Wallet release notes" (2026-10-13), "Launch checklist".
- shopappy.com — "Gift cards in mobile wallets" (2026-09-30).
- DEV community — "How to create an Apple Wallet pass" (2026-12).
- Ahram Online (2024-12-22) + follow-ups — Apple Pay live in Egypt (CBE tokenization, NBE/Banque Misr/CIB/Meeza).
- GitHub (live search 2026-12-11) — repo table §9 (star counts as of that date).
- npm registry (2026-12-11) — `passkit-generator@3.7.1`; no official Google Wallet SDK package.
- PassKit / EpassCard / WalletPassBuilder / PassNinja / Passcreator pricing pages & comparison guides (Oct–Nov 2026).
- Wikipedia/niche trackers — Lemon Squeezy shutdown (2027-03-31); Jordan/Pakistan Google Wallet launch (2026-03-11).

## 19. Glossary

- **Pass**: wallet-rendered credential (this document). **Pass Type ID**: Apple's reverse-DNS identifier for a pass family. **WWDR**: Apple Worldwide Developer Relations intermediate cert (signs Pass Type certs). **Manifest**: JSON of file→SHA-1 inside `.pkpass`. **APNs**: Apple Push Notification service. **PKAddPassesViewController**: iOS view controller presenting the add sheet. **Class/Object**: Google's template/instance model. **Issuer ID**: Google's numeric business identifier. **JWT**: signed token carrying the save payload. **Smart Tap**: Google's NFC redemption protocol. **Publishing access**: Google's production blessing (removes "[TEST ONLY]"). **relevantDate**: the moment the pass should surface on the lock screen.

