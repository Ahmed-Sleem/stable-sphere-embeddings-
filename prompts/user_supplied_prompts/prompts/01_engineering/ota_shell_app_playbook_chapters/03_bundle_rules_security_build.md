## 9. RULES FOR THE UI BUNDLE (the file that is downloaded)

1. **One file**: `web/dist/index.html`. All CSS, JS, fonts (as `data:` URIs), images (inline SVG or `data:`) inside it.
2. **Must paint with no network.** `build.js` fails the build if the file contains `url(http…)`, `<link rel=stylesheet href=http…>` or `<script src=http…>`. (A phone in a tunnel is the normal case.) Links the user taps (terms, store page) are fine.
3. **Must contain `<div id="root">`** and fill it. Tests use it to decide "the app mounted".
4. **Must not use the `rs.ota.` localStorage prefix.** It belongs to the boot page. Use your own prefix (e.g. `app.`).
5. **Must not contain `</script` inside inline JS strings** (breaks the page). Build fails on it in the original; add the check to your `web/build.js`.
6. **Never read native things directly.** Create ONE wrapper module (the original calls it `Platform`) that talks to `window.Capacitor` plugins, and have screens call only that wrapper. If `window.Capacitor` is absent the wrapper falls back to browser APIs, so the same UI also runs in a normal browser.
7. **Safe areas:** use `env(safe-area-inset-top, 0px)` for the header; support light and dark with `prefers-color-scheme`.
8. **Size:** the reference UI is ~1.3 MB. The cache is `localStorage`, which has a per-origin quota (commonly ~5 MB; **not measured here**). Keep the bundle **under ~2 MB**; if you need more, see Hardening H4.
9. **Design tokens in one place** (colours, spacing, fonts defined once as CSS variables); the boot page palette comes from `brand.json` so splash and GUI never drift.
10. **All data via the API client** (8.7). No mocked successes: if the network fails, show a real error state.

---

## 10. SECURITY MODEL (read; do not weaken)

| Concern | How the design handles it | Honest limit |
|---|---|---|
| Who may download the GUI? | Anyone (public routes). It is non-personal, static, and an updater can't hold a secret | Don't put anything private in the UI. Treat it as public source |
| Who is a real user? | The **backend's** auth (Bearer tokens, OTP, passwords…) | The device token is **not** user auth |
| Is a request from "our app"? | 24-hour HMAC device token from `/v1/mobile/enroll`, signed with a key that exists **only on the server** | A determined attacker can enrol their own client. It filters casual abuse; it is not proof of an untampered app. Real attestation = Play Integrity (a later add-on) |
| Corrupted/tampered download | The boot page checks SHA-256 of the bytes vs the advertised value; mismatch ⇒ cached UI | The advertised hash comes from the **same server**. It protects against corruption, **not** against a compromised server. See H1 |
| Server compromise | — | Whoever controls the mobile service controls the GUI on every phone (it can read session tokens). **Protect the deploy pipeline, the host account and the repo like production keys** |
| Secrets in the APK/bundle | none are baked in | `MOBILE_DEVICE_TOKEN_KEY` only on the server |
| Android cloud backup | `allowBackup=false` is forced by `apply-android-manifest.sh` (the WebView data dir holds tokens + cached UI) | — |
| Cleartext | `cleartext:false`; build refuses non-https origins (except `http://localhost` for dev) | — |

---

## 11. BUILD PROCEDURE — PHASES WITH EXIT CHECKS

> Run commands from the repository root. "Exit check" must pass before continuing.

### Phase 0 — Collect inputs
Fill the table in section 7 with the owner. Decide: does the app need a backend? Which Android permissions/plugins? **Exit check:** every row of section 7 has a value, or the owner said "none".

### Phase 1 — Scaffold
Create the layout in section 6. Copy every file in section 8 verbatim. Edit `brand.json` (section 7). Edit `PERMS` in `apply-android-manifest.sh`. Edit the Dockerfile only if your layout differs.
**Exit check:** `ls` shows every file from section 6; `node -e "require('./brand.json')"` prints nothing and exits 0.

### Phase 2 — Build the UI
Implement the real UI under `web/src`, wire `web/build.js` so it outputs **one** `web/dist/index.html`, following section 9. Keep the API client (8.7) as the only network layer.
**Exit check:** `npm run build:web` creates `web/dist/index.html`; opening it in a browser shows the app (API calls may fail — that is fine at this phase).

### Phase 3 — Build both artifacts
`npm run build:mobile`
**Exit check:** the last line looks like `mobile: boot ~8000 bytes -> www/ (live https://…) | app N bytes -> dist/www/ (OTA, versionCode 1)`. `mobile/www/index.html` contains `id="splash"`. `mobile/dist/www/index.html` contains `window.__RS_PUBLIC_ORIGIN=`. `mobile/capacitor.config.json` has **no** `server.url`.

### Phase 4 — Server tests
`npm test` → **Exit check:** all pass (server contract + build guards).

### Phase 5 — Boot test in a real browser
`pip install playwright && playwright install chromium && npm run test:boot`
**Exit check:** output ends with `boot: ALL PASS` after 6 `ok` lines: `1 LIVE, 5 SHA, 2 UPDATE, 3 CACHED, 6 CORRUPT, 4 FRESH-OFF` (numbers are not in order; that is normal).

### Phase 6 — Break-it-on-purpose (mandatory, section 12.3)
Do each mutation in 12.3, run the named command, see the named failure, restore. **Exit check:** every mutation made a test fail; the tree is restored (`git diff` empty).

### Phase 7 — Deploy the "mobile" service
1. Create a service from `mobile/Dockerfile` (context = repo root). On Railway: new service from the repo, builder = Dockerfile, path `mobile/Dockerfile`.
2. Set variables: `MOBILE_APP_ID`, `MOBILE_DEVICE_TOKEN_KEY` (≥32 random chars), `API_INTERNAL_URL` (if a backend exists), `PORT` if the host does not inject it.
3. Generate a public domain. Put that URL in `brand.json` → `app.origin` **and** in the GitHub variable `MOBILE_PUBLIC_ORIGIN`.
**Exit check (run against the live URL):**
```
curl -s https://<origin>/healthz                    # {"ok":true,"service":"mobile","kind":"app-api","api":"up|unconfigured"}
curl -s https://<origin>/v1/mobile/update           # {"ok":true,"versionCode":…,"sha256":"<64 hex>",…}
curl -s -o /dev/null -w "%{http_code}\n" https://<origin>/    # 403
```

### Phase 8 — Build the APK
Needs Node 20+, Java 17+ (CI uses 21), Android SDK (`ANDROID_HOME`).
`bash mobile/scripts/make-apk.sh` → APK at `mobile/android/app/build/outputs/apk/debug/app-debug.apk`.
Or let CI do it (push to `main`; download the artifact).
**Exit check:** the APK exists; installed on a phone with network, the splash appears, then the GUI.

### Phase 9 — The proof that the architecture works (do on a real phone)
1. Install the APK. Open it → GUI appears.
2. Change visible text in the UI. Commit + push. Wait for the **mobile service** to redeploy.
3. Close the app fully and reopen → splash says "Updating…" → the **new text** appears. **No reinstall.** ← this is the whole point.
4. Turn on airplane mode, reopen → the app still opens (cached GUI).
5. Clear the app's storage, stay offline, open → offline card with a reason + Retry.
**Exit check:** all 5 behaved as written. If step 3 fails, go to section 15.

---

