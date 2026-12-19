# The "No App Store" App Playbook

<!-- RELIABILITY-CHUNKING-HEADER -->
> **Mandatory Execution Standard — Reliability & Chunking**
> Always follow the two standalone originals alongside this file: `../00_core/AGENT_FAILURE_AVOIDANCE_PLAYBOOK.md` and `../00_core/chunking mechanism.md`.
> 1. **Checklist first:** turn every explicit and implied requirement into an atomic checklist before acting.
> 2. **Evidence over memory:** never assume, fabricate, or claim a check/read/test passed without real tool proof.
> 3. **Chunked execution (R-D-C-X):** **R**ead relevant rules & inputs for the chunk → **D**o it completely (no stubs) → **C**heck manually & mechanically → **X**ross-check dependencies; advance only after verification passes.
> 4. **Whole-work review & honest receipt:** review the full result end-to-end; report files opened/skipped, commands run, diff scope, and any open gaps before declaring done.
<!-- /RELIABILITY-CHUNKING-HEADER -->

**How to ship a real, native-feeling, offline-first app without the App Store or Google Play — and keep it that way.**

_This playbook generalizes everything learned building & hardening Wssalny (`wssalny.com`,
an offline-first PWA). Every section is take-it-to-your-next-project applicable. Worked
examples reference the Wssalny codebase (a Cloudflare Worker + static single-file app +
IndexedDB), but the patterns work for Netlify/Vercel/S3/nginx hosts too._

_Companion document: `PASSKEY_WEBAUTHN_PLAYBOOK.md` (passwordless sign-in)._

---

## Table of contents

1. [What you actually get — and what you don't](#1-what-you-actually-get)
2. [Architecture overview (the whole picture)](#2-architecture-overview)
3. [Project skeleton & build pipeline](#3-project-skeleton--build-pipeline)
4. [The manifest — every field that matters](#4-the-manifest)
5. [Icons & maskable safe zones](#5-icons--maskable-safe-zones)
6. [Distribution: the "Install app" funnel](#6-distribution-the-install-funnel)
7. [iPhone & Android cheat sheet](#7-iphone--android-cheat-sheet)
8. [Service worker: precache + SHA-256 + navigation SWR](#8-service-worker)
9. [Speed playbook (cache everything sensible)](#9-speed-playbook)
10. [Storage: IndexedDB vs localStorage vs Cookies vs Cache API](#10-storage)
11. [Security essentials](#11-security-essentials)
12. [The installed identity bug — "Install Wssalny" vs "Wssalny"](#12-the-installed-identity-bug)
13. [Updates without a store: SW waiting → banner → Relaunch](#13-updates-without-a-store)
14. [Fails & errors encyclopedia](#14-fails--errors-encyclopedia)
15. [Launch checklist](#15-launch-checklist)
16. [Porting this to your next project](#16-porting-to-your-next-project)

---

## 1. What you actually get

**You get:**
- One codebase, one deploy: a static app + an API (or even just static), live the moment you deploy.
- No review process, no 15–30% store cut, no store policy risk, no "waiting for the build to process".
- Automatic updates (users get the latest version within hours/minutes of a deploy — no user action).
- Offline-first capability (app shell cached, data in IndexedDB) — better offline than most store apps.
- Native-ish: full-screen, own icon, splash screen, no browser chrome, feels like a "real" app.
- Push notifications (Android/Chrome; iOS 16.4+ for installed PWAs).
- A $0-per-month distribution story on Cloudflare Pages/Workers free tiers.

**You don't get (be honest about it):**
- App Store / Play Store discovery, ratings, charts.
- In-app purchases through store billing (use Stripe/Paymob/etc. with your own billing).
- Some exotic APIs (e.g., no Bluetooth background hardware guarantees, no NFC on iOS PWAs).
- Install push notifications on iOS require iOS 16.4+ **and** the app installed to the home screen.
- iOS Safari deletes website data after **7 days of no interaction** for non-installed sites.
  An *installed* PWA is exempt from this eviction — which is one more reason to make installation
  the primary path.
- Deep-linking/link-catching like a store app (limited on iOS).

**Bottom line:** for utility/B2B/family/education tools with direct distribution, PWAs are
legitimately "apps". Don't let anyone tell you otherwise — and don't promise features you can't demo.

---

## 2. Architecture overview

```
Browser (phone/desktop)
├── Static app at /app/            ← single-file HTML/JS/CSS (esbuild bundle inlined)
│   ├── manifest.webmanifest       ← "name", "start_url": "/app/", display standalone
│   ├── sw.js                      ← service worker: precache + SHA-256 verified
│   └── icons/ (any + maskable)
├── Tutorial pages at /install/    ← "how to install" per platform (en + ar/rtl)
│   ├── en/index.html, ar/index.html
│   └── sw.js                      ← tiny passthrough scope worker (installability)
└── Landing site at /              ← marketing; "Install app" CTA → /app/ (desktop) or /install/ (phone)

API at same origin (/v1/*)
└── Dynamic Worker / serverless; NOT cached by the service worker; httpOnly cookie auth
```

Key invariants:

1. **Same origin for app + API.** Cookies stay simple (`SameSite=Strict` works), no CORS, no preflight, works offline for cached assets.
2. **Everything static is precached on first visit.** The service worker downloads the entire app shell once, verifies SHA-256 of every file, and stores it. Repeat opens are paint-fast.
3. **Dynamic data is never precached and never cached by the SW.** `/v1/*` bypasses the SW entirely.
4. **App data lives in IndexedDB** (big, structured) — rendering on boot must not wait for the network.
5. **Auth sessions live in httpOnly cookies** — never in localStorage/JS-readable storage.

---

## 3. Project skeleton & build pipeline

Recommended layout (adapt freely):

```
app/                  # the app (source of truth)
  src/main.js         # entry
  src/styles/*.css
  sw.js               # SOURCE service worker (gets manifest injected at build)
  manifest.webmanifest
  assets/ (icons, fonts, wasm)
site/                 # the landing + install tutorials
  index.html, en/, ar/…
  install/ (en/, ar/, sw.js)
shared/               # design tokens / protocol shared between app & worker
scripts/build-app.mjs # build → dist/
dist/                 # build output (gitignored)
  app/                # → deployed at /app/
  pages/              # combined site bundle (site/ + dist/app/ at /app/)
```

### esbuild single-file recipe (what makes PWAs feel native)

- **Bundle everything** (JS + CSS inlined into ONE html file). One request = zero waterfall.
- **Zero external requests.** Self-host fonts, wasm, everything. CSP `default-src 'self'` then just works.
- **Target ES2022**, minify, `legalComments: "none"`.
- **Inline with `<script type="module">` / plain `<script>`** depending on your output; escape `</script` and `</style` in inlined code (`<\/script`).
- **Inject the precache manifest** into `sw.js` at build time:

```js
// in build script: compute SHA-256 of every precached file, then:
sw = sw.replace(
  "/*__WSSALNY_ASSET_MANIFEST__*/ {}",
  JSON.stringify(Object.fromEntries(hashes))
);
sw = sw.replace("/*__WSSALNY_CACHE_NAME__*/ \"wssalny-app-dev\"", JSON.stringify(cacheName));
```

`cacheName` = short hash of all file hashes → new deploy = new cache name = old cache deleted on activate.

### SHA-256 CSP that matches the single-file build

Because the JS/CSS are inline, the CSP must either allow `'unsafe-inline'` (bad) or **hash the inline blocks**:
`script-src 'sha256-<base64 of inline script>'`. Put the hashes in `_headers` (Cloudflare Pages) or your host's config. This is tedious but it's what makes "no third-party scripts" enforceable — any injected script from an XSS breaks the app loudly instead of running silently.

```
Content-Security-Policy: default-src 'self';
  script-src 'self' 'wasm-unsafe-eval' 'sha256-...';
  style-src  'self' 'sha256-...';
  worker-src 'self' blob:;
  connect-src 'self'; img-src 'self' data: blob:; font-src 'self';
  base-uri 'none'; frame-ancestors 'none';
```

Other headers worth setting:
`X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, `X-Frame-Options: DENY`,
and `Cache-Control: no-cache` for `/app/sw.js` and `index.html`, plus long-lived caching for hashed assets.

---

## 4. The manifest

```json
{
  "id": "/app/",
  "name": "MyApp",
  "short_name": "MyApp",
  "description": "…",
  "lang": "en",
  "dir": "ltr",
  "start_url": "/app/",
  "scope": "/app/",
  "display": "standalone",
  "display_override": ["standalone", "minimal-ui"],
  "background_color": "#FBFCFB",
  "theme_color": "#00D678",
  "categories": ["utilities"],
  "icons": [
    { "src": "./icons/icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any" },
    { "src": "./icons/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any" },
    { "src": "./icons/maskable-192.png", "sizes": "192x192", "type": "image/png", "purpose": "maskable" },
    { "src": "./icons/maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable" }
  ]
}
```

Notes that bite people:

- **`id`** — stable identity of the app. Set it once, never change it.
- **`name`/`short_name`** — this is the **home-screen label** on Android (iOS uses `apple-mobile-web-app-title`).
- **`start_url` + `scope`** — `/app/` for both keeps everything inside your app area; anything outside scope opens in the browser.
- **`display: "standalone"`** — no browser chrome. `display_override` lets Chrome fall back to `minimal-ui` instead of browser if needed.
- **`background_color`** — color of the splash screen while the app loads (set it to your app's background so launch feels instant). `theme_color` — status bar / toolbar tint.
- **Maskable icons are mandatory** on Android; without them your icon gets a white letterbox or a circle crop that chops your logo.

---

## 5. Icons & maskable safe zones

- Provide **any** 192 + 512 and **maskable** 192 + 512, plus an SVG favicon for the browser tab,
  and **`apple-touch-icon.png` (180×180)** for iOS — iOS does NOT read the manifest for the
  home-screen icon; it reads `<link rel="apple-touch-icon">`.
- Maskable = icon drawn inside a **safe zone** of 80% diameter; the launcher crops to circle/squircle. Make the artwork full-bleed background + centered logo.
- Don't reuse one icon for `any` and `maskable` unless the safe zone is respected.
- iOS icon corners are rounded by the OS — don't pre-round (double rounding looks bad).

---

## 6. Distribution: the "Install app" funnel

The single most important lesson from Wssalny:

> **iOS will capture whatever page it is on when the user taps "Add to Home Screen" —
> the title, the icons, everything. If your install happens on a marketing/tutorial page,
> the home-screen entry gets THAT page's identity, not the app's.**

So the funnel must be:

1. **Landing page** → CTA labelled **"Install app"** (never "Open app" — install is the truth).
2. **On a phone in a normal browser → route to a per-platform tutorial page** (`/install/en/`, `/install/ar/`), not into the app.
   - The tutorial page must still carry the app identity (see §12) so the added home-screen entry is correct.
3. **On desktop/laptop → straight into the app** (`/app/`), no friction.
4. **In the app (installed/standalone) → enter normally.**
5. **Special case — guest flows / invite links** (e.g. `/app/#ticket=…`): must stay browser-openable.
   Gate on: `(display-mode: standalone)` OR `navigator.standalone` OR a `#ticket=…` hash OR a device previously flagged as guest.
6. Offer the native install prompt on Android if you wire `beforeinstallprompt` (Wssalny didn't need it once the tutorial was in place — the tutorial is more reliable, works in all locales, and is store-free by design).

### The tutorial page (per platform, per locale)

One page, three steps per platform. Keep it minimal and honest:

- **iPhone (Safari):** Tap the Share button (square + arrow up) → scroll → **Add to Home Screen** → **Add**.
- **Android (Chrome):** Tap **⋮** (top-right) → **Install app** (or "Add to Home screen") → **Install**.
- If the app is already open inside Facebook/Instagram/WhatsApp's in-app browser: tell them to open the page in Safari/Chrome first — install cannot happen from the in-app browser.
- Honest closing note: *"Installs in seconds — no app store, no account needed yet."*
- Tip after first sign-in: *"Close and reopen the app once — that locks the icon and name in for good."* (iOS re-snapshot quirk.)

### Install gate (phone browsers must not enter)

```js
// needs: mobile UA detection + standalone detection. Keep it tiny and honest:
// client-side UX nudge — NOT a security boundary.
const params = new URLSearchParams(location.hash.slice(1));
const isTicketLink = location.hash.startsWith("#ticket=");
const isGuestDevice = localStorage.getItem("wssalny.guest_device") === "1";
const standalone = matchMedia("(display-mode: standalone)").matches
  || matchMedia("(display-mode: fullscreen)").matches
  || matchMedia("(display-mode: minimal-ui)").matches
  || navigator.standalone === true;
if (isMobile(navigator.userAgent) && !standalone && !isTicketLink && !isGuestDevice) {
  location.replace("/install/en/"); // or ar/ based on locale
  throw new Error("redirected to install"); // halt boot
}
```

**Rules for this gate:**
- Do NOT make it a security decision (it's bypassable via dev tools/desktop mode — say so publicly if it matters).
- Never gate guest flows, invite links, or print-outs.
- Always route by locale (`navigator.language` / saved preference), not by URL sniffing.
- Keep the redirect before ANY app boot work (before splash, before state hydrate) so there's no flash of the app.

---

## 7. iPhone & Android cheat sheet

| | iPhone / iPad (Safari) | Android (Chrome) |
|---|---|---|
| Install path | Share → Add to Home Screen (Safari only; NOT Chrome on iOS, NOT Facebook in-app browser) | ⋮ menu → Install app (if install criteria met) |
| Home-screen name source | `<meta name="apple-mobile-web-app-title">` | manifest `short_name` |
| Home-screen icon source | `<link rel="apple-touch-icon">` | manifest icons (`any` + `maskable`) |
| Splash screen | Generated from `background_color` + icon | Same (or custom splash images on Android 12+) |
| Standalone detection | `navigator.standalone` or `matchMedia("(display-mode: standalone)")` | `matchMedia("(display-mode: standalone)")` |
| iOS version notes | `apple-mobile-web-app-capable` deprecated on iOS 17+ (use `mobile-web-app-capable` + apple variant); <16.4 added page launches then auto-redirects into app fine | WebAPK requires: SW with `fetch` handler + manifest + `name` + 192/512 icons over HTTPS |
| Push | iOS 16.4+, installed only | Yes, properly, with Web Push + VAPID |
| Storage eviction | 7-day eviction for non-installed sites; installed PWAs are exempt | Generous; installed more safe |
| Offline | Requires precache (SW). iOS does NOT work offline just because "it's installed" | Same |

**iPadOS 13+ masquerades as Macintosh** — detect with `navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1`.

---

## 8. Service worker

Design goals: **instant repeat opens, never broken, never stale-worse-than-store.**

### 8.1 Choose caching strategies per class of request

```
Navigations (isNavigate):   stale-while-revalidate  ← precached shell returned instantly,
                                                       background fetch updates it for next open
Static subresources:        cache-first + refresh on miss (fonts/wasm/icons — all hashed)
API (/v1/*):                NEVER — bypass the SW entirely
Everything else same-origin: network → cache fallback (with try/catch everywhere)
Cross-origin:               NEVER touch
```

### 8.2 Boot should come from IndexedDB, not the network

The SW gives you the *shell* fast; IndexedDB gives you the *data* fast. Boot flow:

```
boot():
  hydrate profile/state from IndexedDB (ms)
  render() immediately          ← first paint in milliseconds, offline OK
  THEN (background, non-blocking):
    fetch /v1/license + /v1/sync; re-render when they land
```

Never `await` network calls before the first render. If your boot measures "time to interactive"
with the network in the critical path, you don't have a PWA — you have a website with extra steps.

### 8.3 Precache with integrity verification (the "impossible to serve a broken app" build)

```js
self.addEventListener("install", (event) => {
  const urls = Object.keys(ASSET_MANIFEST); // { "./index.html": "sha256hex", "./zxing_reader.wasm": "…" }
  event.waitUntil(
    caches.open(CACHE_NAME).then(async (cache) => {
      for (const url of urls) {
        const res = await fetch(url, { cache: "reload" });
        if (!res.ok) throw new Error(`Precache fetch failed: ${url}`);
        const buf = await res.clone().arrayBuffer();
        const digest = await crypto.subtle.digest("SHA-256", buf);
        const hex = [...new Uint8Array(digest)].map(b => b.toString(16).padStart(2, "0")).join("");
        if (ASSET_MANIFEST[url] && hex !== ASSET_MANIFEST[url])
          throw new Error(`SHA-256 mismatch for ${url}`);
        await cache.put(url, res);
      }
    }).then(() => self.skipWaiting())
  );
});
```

- A **mismatched hash = install fails = old version keeps running.** The app can never brick itself halfway.
- `skipWaiting()` + `clients.claim()` makes updates activate immediately on next navigation.
- **Delete old caches on activate** (`caches.keys()` diff against `CACHE_NAME`).

### 8.4 Navigation handling: SWR with offline fallback

```js
const isNavigate = req.mode === "navigate";
if (isNavigate) {
  const shell = await caches.match("./index.html");      // instant if precached
  if (shell) {
    event.waitUntil(fetch(req).then(r => r?.ok && caches.open(CACHE_NAME)
      .then(c => c.put("./index.html", r))));
    return shell;                                        // stale-while-revalidate
  }
  // cold start: network → cache → friendly offline page (never a rejected respondWith!)
}
```

**Never let `respondWith()` reject.** A rejected promise surfaces as `ERR_FAILED` / a crash page.
Wrap every branch, and always end with a real `Response`.

### 8.5 Update flow: SW waiting → in-app banner → "Relaunch"

On `updatefound`/`waiting`, show a calm in-app banner: **"Update ready — Relaunch"** (accent-colored,
dismissable). The button posts `SKIP_WAITING` to the waiting worker and reloads on `controllerchange`.
This is the closest thing to a store update notification you will ever get — design it gently
(it must never hijack the screen; it's dismissible; it auto-hides).

### 8.6 Lifecycle hygiene

- `CACHE_NAME` carries a hash of the deploy → no manual cache busting, ever.
- If you add a new asset, the build includes it automatically (everything in `dist/app/` is hashed in).
- Test the SW path with the build, not just the dev server — dev servers behave differently.

---

## 9. Speed playbook

Measured techniques from this project (single-file 1.8 MB total app: HTML+JS+CSS+fonts+wasm+icons):

1. **Single-file bundle** — no waterfall of JS chunks; CSS is inline and critical by construction.
2. **Precache everything** — the install is the only time you pay 1.8 MB; every open after is from disk.
3. **SWR navigations** — first paint from disk, refresh in background.
4. **Render from IndexedDB first** — boot shows your last-known state in milliseconds; license/sync refresh in background and re-render when they land.
5. **Self-host fonts** (subset if possible) — external font CDNs kill CSP and add a round trip; Google Fonts is off the table.
6. **Self-host wasm** — scanner decoders, crypto, etc. Patch any hardcoded CDN URLs in vendor libs to `./vendor-disabled/` and load locally.
7. **Brotli/gzip** at the edge (Cloudflare does this automatically).
8. **No jQuery/frameworks unless you need them** — 100 KB of hand-rolled UI beats 300 KB of VDOM for CRUD apps.
9. **Keep the boot path tiny**: no awaited network before first render (see §8.2).
10. **Size budget in CI** (`scripts/size-budget.mjs` pattern): fail the build if `dist/app/index.html` grows past a threshold; keeps you honest.

Target: interactive in under 1s on a mid-range Android over 4G (first visit may cost the 1.8 MB).

---

## 10. Storage

| What | Where | Why |
|---|---|---|
| Session token | **httpOnly cookie** (`Secure; SameSite=Strict; Path=/; Max-Age=…`) | Not readable from JS → XSS can't steal it; SW can't read it either |
| App data (offline) | **IndexedDB** | Structured, big (50+ MB), transactional, survives; used for profile/keys/history |
| App shell / assets | **Cache API** (via SW) | Precached, integrity-verified, versioned by deploy hash |
| Tiny flags / locale / guest-mark | **localStorage** | Synchronous, ~5 KB; fine for `wssalny.locale`, `wssalny.guest_device` |
| Anything secret-ish in JS | **NOWHERE** | If JS can read it, XSS and in-app webviews can too |

Notes:

- `navigator.storage.persist()` — ask for persistent storage; installed PWAs are typically granted.
- **Safari 7-day ITP**: non-installed sites lose storage after 7 days idle. Installed → exempt. Another argument for the install funnel.
- IndexedDB is not encrypted on disk; if you store sensitive content, encrypt at rest (envelope encryption) like `apiWS` does for profiles/tickets, or use the Key Store. It's your data model's job, not the browser's.
- localStorage is synchronous — never put big data or hot-path items in it.

---

## 11. Security essentials

- **HTTPS only** — no exceptions (WebAuthn, SW, secure cookies, install all require it).
- **Strict CSP** (see §3) — no `unsafe-inline` for scripts; hash your inline blocks; `object-src 'none'`, `base-uri 'none'`, `frame-ancestors 'none'`.
- **Trusted Types** if your framework supports it — kills DOM-XSS sink classes.
- **No third-party scripts.** If you add analytics, self-host it. Third-party JS = arbitrary JS execution with your users' sessions.
- **SRI** on anything you can't avoid self-hosting.
- **Auth = httpOnly + Secure + SameSite=Strict session cookie**; rotate on login; invalidate server-side on logout/delete.
- **CSRF**: `SameSite=Strict` + a same-origin API means no CSRF tokens needed in most cases; still validate `Origin`/`Sec-Fetch-Site` server-side for sensitive writes.
- **The service worker bypasses `/v1/*`** — API responses are never cached (no stale invoices, no cached PII sitting in the Cache API).
- **httpOnly cookies are invisible to the SW and to JS** — authentication "just works" in same-origin fetches, but you can never exfiltrate the session from an XSS.
- **Show the gate honestly**: client-side "browsers must install" gates are UX, not security. Say so in the code and the docs.

---

## 12. The installed identity bug — "Install Wssalny" vs "Wssalny"

**Symptom (real, happened):** user added the app from the install tutorial page. The home-screen
entry was named **"Install Wssalny"** with a generic page icon. After first login + app relaunch
it *behaved* like the app, but the name/icon stayed wrong.

**Root cause:** iOS captures the identity of **the page that is open at "Add to Home Screen" time**
(title, favicon/touch icon), regardless of where the page then navigates. The tutorial page
carried the marketing/tutorial identity, not the app's.

**Fix (all four pieces are required):**

1. **Give the tutorial page the app identity:**
   - `<link rel="manifest" href="/app/manifest.webmanifest">` (Android installability + name/short_name + icons)
   - `<link rel="apple-touch-icon" href="/app/icons/apple-touch-icon.png">`
   - `<meta name="mobile-web-app-capable" content="yes">`
   - `<meta name="apple-mobile-web-app-capable" content="yes">`
   - `<meta name="apple-mobile-web-app-status-bar-style" content="default">` (or `black-translucent` if your design handles it)
   - `<meta name="apple-mobile-web-app-title" content="MyApp">` ← **this is the iOS home-screen name**
2. **Register a tiny `/install/sw.js`** (scope `/install/`, zero caching, just `fetch` listener passthrough + `skipWaiting`/`clients.claim`). Android Chrome needs a SW with a `fetch` handler on the *page you're installing from* for the WebAPK install criteria.
3. **Add the tip** to the tutorial: after first sign-in, close and reopen the app once (iOS refreshes the icon snapshot on relaunch; also re-verifies the manifest).
4. **Re-add old icons**: entries added before the fix keep the wrong name/icon. Long-press → Remove App → re-add from the fixed tutorial page.

**Honest caveats:**
- On iOS ≤16.3, the home-screen entry launches the *tutorial page* (which then auto-redirects into the app in standalone mode — fine, one extra bounce on first open ever). iOS 16.4+ launches `start_url` directly.
- Old iOS may still show a stale snapshot if the tutorial changes — version hygiene on the tutorial page helps.
- Android WebAPK identity is fetched at install time from the manifest — wrong manifest = wrong entry; the fix covers this too.

---

## 13. Updates without a store

Store apps update silently. PWAs can too, if you wire it:

1. SW `install` precaches the new shell under a new `CACHE_NAME` (hashed).
2. On `activate`, old caches are deleted; `clients.claim()` picks up open tabs.
3. Meanwhile, `registration.waiting` → your app shows **"Update ready — Relaunch"** banner.
4. The Relaunch button posts `SKIP_WAITING`; on `controllerchange` the page reloads into the new version.

Design the banner to be **one tap, calm, dismissable, and never modal** (it reappears next session).
This is the store's "Update available" badge, minus the user doing nothing.

---

## 14. Fails & errors encyclopedia

Every entry: symptom → cause → fix. **Emphasized = happened on this project.**

### Build / CSP

1. **"Refused to execute inline script" after deploy** — CSP hashes don't match the build output.
   *Fix:* build computes hashes of the exact inline blocks; never hand-edit them; re-run build after any HTML change. Test `curl -I` + open the site.
2. **WASM fails to load** — `connect-src`/`script-src` missing `'wasm-unsafe-eval'`, or wasm fetched from CDN.
   *Fix:* self-host the `.wasm`; `script-src … 'wasm-unsafe-eval'`; serve with `application/wasm`.
3. **SW caches a broken half-deployed file** — precache fetched a partial response.
   *Fix:* SHA-256 verify every precached file at install; mismatch ⇒ install aborts ⇒ previous version keeps running. (§8.3)
4. **`ERR_FAILED` page for users** — `respondWith()` rejected (offline + cold cache).
   *Fix:* every branch returns a `Response`; final fallback is a branded offline page with HTTP 503.
5. **Site suddenly feels slow after update** — navigation handler open-coded `await fetch(req)` before responding (network-first on every open).
   *Fix:* stale-while-revalidate for navigations (§8.4); boot from IndexedDB (§8.2).

### Install / home screen

6. **Home-screen entry named after the tutorial page** — see §12. *Fix: the four required identity pieces on the tutorial page + re-add.*
7. **Android: "Install app" never appears** — missing SW with `fetch` handler on the page, or manifest not linked, or icons not 192/512, or not HTTPS, or `start_url` out of scope.
   *Fix:* dedicated scope SW on `/install/` + manifest link + maskable icons → then verify on a real device; the criteria are binary.
8. **Phone in a normal browser wanders into the app and it looks broken instead of "get the app"** — no install gate; browser chrome wastes space and the experience feels like a website.
   *Fix:* `shouldRedirectToInstall()` gate before boot; honest copy; exceptions for guest links/standalone.
9. **Guest/invite links redirect to install tutorial** — gate didn't exclude `#ticket=…`.
   *Fix:* hash-prefix exemption + `wssalny.guest_device` flag (§6).
10. **iOS opens tutorial page instead of app on launch** — only on ≤16.3; auto-redirect handles it.
    *Fix:* keep the standalone check + redirect at the top of the tutorial page (`if (display-mode standalone) location.replace('/app/')`).
11. **User reports "the app forgets me" on iPhone after a week** — Safari 7-day storage eviction (non-installed site).
    *Fix:* push hard on the install funnel; installed PWAs are exempt.
12. **Icons cropped weird on Android** — no maskable safe zone. *Fix:* full-bleed background + 80% safe zone (§5).
13. **`display-mode` doesn't detect on some iPads** — iPadOS reports Macintosh. *Fix:* `maxTouchPoints > 1` heuristic (§7).

### Updates / runtime

14. **Users stuck on an old version** — no update banner, or `skipWaiting` missing.
    *Fix:* §13 flow + test with a two-deploy smoke run.
15. **Splash screen too long** — full animation forced even for tiny actions.
    *Fix:* delay-until-meaningful grace (e.g. 1000 ms), never for camera/fast actions, hide on work-settle, boot splash gets min-time floor only (500 ms), not a forced 1.85 s cycle.
16. **Double-tap flakiness / double-submit** — no `busy` flag around destructive/async actions.
    *Fix:* disable controls + in-flight promise guard on every mutation; `aria-busy` for a11y.
17. **Timer keeps running when hidden** — `setInterval` in background tabs.
    *Fix:* `document.visibilitychange` gates; pause on hide, resume on show.
18. **QR scanner won't start inside the app** — camera permission blocked because `Permissions-Policy: camera=()` inherited from host, or `getUserMedia` without user gesture.
    *Fix:* `permissions-policy: camera=(self)`; always call from a tap handler.

### Auth (see also `PASSKEY_WEBAUTHN_PLAYBOOK.md`)
19. **Session cookie "not sticking" on iOS** — login works, next request is anonymous.
    *Fix:* detect server-active-but-no-token (`SESSION_NOT_STICKY`) → re-login toast; ensure `SameSite=Strict; Secure; Path=/`, no domain attribute, and that fetch uses `credentials: "include"` same-origin.
20. **User stares at a blank white page** — boot exception swallowed.
    *Fix:* top-level catch in `boot()` renders a fatal card with a reload button; `armFatalAutoReload` self-heals transient failures.

### Cross-browser

21. **Works on Android Chrome, dead on Samsung Internet/WebView** — UA sniffing was too narrow; or SW unsupported in old WebViews.
    *Fix:* feature-detect (`'serviceWorker' in navigator`, `matchMedia("(display-mode: standalone)")`) over UA sniffing wherever possible.
22. **Installable tests pass on desktop but a phone shows the browser UI** — desktop uses different install criteria; always test the real phone.
    *Fix:* real-device checklist: add → relaunch → airplane-mode launch → delete storage → re-add.

---

## 15. Launch checklist

- [ ] HTTPS, HSTS, `http-only` auth cookie, SameSite=Strict.
- [ ] Build pipeline: esbuild → single-file HTML; SHA-256 hashes into `_headers` CSP; size budget enforced.
- [ ] `dist/app/` contains everything: index.html, sw.js, manifest, icons (any+maskable+apple-touch-icon 180), fonts, wasm, favicon.svg.
- [ ] Manifest: `id`, `name`, `short_name`, `start_url`, `scope`, `display: standalone`, `background_color`, `theme_color`, icons.
- [ ] Landing CTA = "Install app"; phone visitors routed to tutorial; desktop straight to app.
- [ ] Tutorial pages: per-locale, per-platform steps, identity metas + manifest link + scope SW, "open in Safari/Chrome first" warning for in-app browsers, "relaunch after first login" tip.
- [ ] Service worker: precache + SHA-256; navigations SWR; `/v1/*` bypassed; offline fallback page; old caches deleted on activate; CACHE_NAME = hash of deploy.
- [ ] Boot renders from IndexedDB before any network await; background license/sync refresh.
- [ ] Update banner wired to SW waiting; Relaunch posts SKIP_WAITING.
- [ ] Install gate: mobile UA + not standalone + not guest/ticket → tutorial; tested by unit tests.
- [ ] Storage: `navigator.storage.persist()` asked on install; sensitive data encrypted at rest or absent.
- [ ] Real-device passes: iPhone Safari add/launch/airplane-mode; Android Chrome add/launch/airplane-mode; uninstall/reinstall; stale-icon check after fix §12.
- [ ] Analytics/privacy: no third-party JS; crash/error reporting is opt-in and self-hosted.
- [ ] SEO unaffected: install pages are `noindex`, app is `noindex`, marketing site is indexable.

---

## 16. Porting to your next project

Copy, then adapt in this order:

1. **Build**: `scripts/build-app.mjs` pattern → hashed precache + inlined CSP + size budget. (§3)
2. **Manifest + icons**: copy the manifest verbatim; swap name/colors/icon paths; generate maskable safely. (§4–5)
3. **SW**: copy the SW from `app/sw.js`; keep the SHA-256 verification, SWR navigations, `/v1/*` bypass, cache-name-from-deploy-hash scheme. (§8)
4. **Tutorial pages**: copy `site/install/{en,ar}`; keep the identity metas + scope SW + the four fixes from §12.
5. **Landing**: CTA funnel per §6; locale-aware routes.
6. **Storage & security**: IndexedDB for data; localStorage for flags; httpOnly cookies for sessions; strict CSP; no third-party scripts. (§10–11)
7. **Gate**: `install-gate.js` pattern + unit tests (mobile matrix, standalone, guest exceptions). (§6, §14.8–9)
8. **Update banner**: SW waiting → banner → relaunch. (§13)
9. **Empty states, fatal card, offline page**: steal the "never a blank screen" pattern from `fatalCardHtml` and the offline fallback HTML in `sw.js`.
10. **Honest UX copy**: every failure names what happened and what to do next; never "Something went wrong".

What NOT to copy blindly:

- **Domain-specific crypto** (family pairing, SAS phrases, guest tickets) — that's Wssalny's protocol, not a general recipe.
- **`start_url: /app/`** — keep the separate `/app/` namespace; it makes scoping/CSP/caching trivially separable from the marketing site.
- **`/install/` tutorial as WebAPK target** — works great; if your product supports `beforeinstallprompt` uniformly you may prefer that instead, but it still needs everything in §12 for iOS.

_If you follow this document top to bottom, your next launch will have: zero store review, instant
updates, offline-first performance, and a home-screen icon with the right name — on the first try._
