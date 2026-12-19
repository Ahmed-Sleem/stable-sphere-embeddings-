## 13. DAY-TO-DAY OPERATIONS

### 13.1 Ship a GUI change (the normal case — 95% of work)
1. Edit `web/src/**`.
2. `npm run build:mobile && npm test` locally.
3. Commit, push to `main`.
4. The host rebuilds the **mobile** image → new sha. Users get it at their next app open.
5. Verify: `curl https://<origin>/v1/mobile/update` — the `sha256` changed.

### 13.2 Ship a backend change
Deploy the backend. Nothing else. The app already talks to it live. If the API contract changed, ship the matching GUI change in the same push (old cached GUIs keep working until they update, so keep the old contract alive for a short overlap).

### 13.3 Roll back a bad GUI
`git revert <bad commit>` → push → redeploy. The sha changes back; phones take the old UI at next launch (comparison is "different", not "newer").
For an emergency, you can instead put a kill-switch flag in `/v1/config` that the GUI reads at startup.

### 13.4 Ship a new APK (rare)
Needed only for things in the section-5 "❌" rows. Raise `brand.json → version.code` (integer, +1) and `version.name`, push, let CI build, distribute. Debug APKs cannot be upgraded in place (Pitfall P7) — use a release keystore before real users exist.

### 13.5 Rotate the device-token key
Change `MOBILE_DEVICE_TOKEN_KEY`, redeploy. Existing tokens fail with `DEVICE_TOKEN_INVALID`; the client auto re-enrols once and retries. Users notice nothing.

---

## 14. HOW TO REUSE THIS FOR MANY APPS / USE CASES

### 14.1 Same recipe, new app (the default)
1. Copy the whole template repo. 2. Fill section 7. 3. Replace `web/src`. 4. Run phases 3–9.
Every app gets its own `appId`, its own `mobile` service, its own `brand.json`.

### 14.2 Variants

| Use case | What to change |
|---|---|
| **No backend** (content app, catalogue, static tool) | Leave `API_INTERNAL_URL` empty. Put content in the bundle or serve it from `/v1/config` |
| **Backend with login** (marketplace, booking, social) | Set `API_INTERNAL_URL`. Backend does real auth; GUI keeps tokens in localStorage under your own prefix |
| **Internal / staff tool** | Same. Add IP allow-lists or SSO at the **backend**; keep distribution via private APK link |
| **White-label / many tenants** | One repo, many `brand.<tenant>.json` files; the build takes `BRAND_FILE=<path>`; one `mobile` service + APK **per tenant** (each has its own `appId`/origin) |
| **Native features** (GPS, camera, QR scan, push) | Add the Capacitor plugin(s) in `package.json`, permissions in `apply-android-manifest.sh`, a wrapper in the UI's `Platform` module. This is an APK change — do it once, early |
| **Server-controlled behaviour** (A/B, kill switch, maintenance banner, forced "please update the APK" screen) | Add fields to `/v1/config`; GUI reads them at startup |
| **Several apps behind one OTA server** *(extension, not in the original; not tested)* | Route by app: `/v1/mobile/<appId>/update` and `/bundle` serving `dist/<appId>/index.html`; boot page builds the URL from `__RS_APP_ID` |
| **iPhone** | Capacitor supports iOS the same way (`npx cap add ios`, needs a Mac + Apple developer account). The boot page and GUI are unchanged. **App Store rules about downloading app UI were not researched here** — check Apple's current guidelines before relying on this for the store |
| **Google Play** | Same caution: signing + policy review are the owner's task (`release` build with keystore secrets) |

### 14.3 Naming
Keep the technical names (`__RS_*`, `rs.ota.*`, `x-rs-*`, `/v1/mobile/*`) identical in every app. A fleet of apps with identical plumbing is the point; the brand lives in `brand.json`.

---

## 15. TROUBLESHOOTING TABLE

| Symptom | Likely cause | Where to look / fix |
|---|---|---|
| Phone shows "Check your internet connection" while online | origin baked wrong/empty, or CORS missing, or server down | the line printed under the title tells the reason. `curl <origin>/v1/mobile/update`. Check `MOBILE_PUBLIC_ORIGIN` at build time; check `appCors` |
| "This build was not given a server address" | APK built without an origin | build must fail before this; check `resolve-origin.js` and CI variable `MOBILE_PUBLIC_ORIGIN` |
| App mounts then every API call fails (`https://localhost/v1/...`) | the `__RS_PUBLIC_ORIGIN` tag is missing in the **served bundle** | `grep __RS_PUBLIC_ORIGIN mobile/dist/www/index.html` must show an **assignment**; the build test checks this |
| New UI deployed but phone shows the old one | the **mobile** service did not redeploy (only the web/backend did), or the UI build did not change bytes, or the phone did not fully restart | `curl /v1/mobile/update` and compare `sha256` with the previous; fully close + reopen the app |
| Every launch re-downloads the UI | `saveBundle` fails (localStorage quota) | bundle too big → H4 |
| "sha256 mismatch" in logs, old UI keeps showing | the served file changed between `/update` and `/bundle` (deploy in flight) or a proxy/CDN rewrote the body (minify, injected scripts) | disable body-rewriting features on the mobile host; retry |
| 401 `DEVICE_TOKEN_*` forever | no enrol, or key differs between instances | set the **same** `MOBILE_DEVICE_TOKEN_KEY` everywhere; check `/v1/mobile/enroll` is reachable |
| 429 `ENROLL_THROTTLED` | client retries enrol in a loop | one enrol per device per minute; fix the client loop |
| APK installs but "App not installed" over an older one | debug key differs per build machine | uninstall first, or switch to a release keystore |
| Location/camera silently never works | permission not in the manifest | `PERMS` in `apply-android-manifest.sh` (new APK) |
| Boot test reports `pending` forever | UI has no `#root`, or UI script crashed on load | open `web/dist/index.html` in a browser; read the console |
| Offline phone shows Android's error page | `server.url` was set in `capacitor.config.json` | remove it; the build never sets it |

---

## 16. PITFALLS THE ORIGINAL AUTHOR ALREADY HIT (do not repeat)

| # | What happened | Rule it produced (already built into the files above) |
|---|---|---|
| P1 | The installer was built in CI without the server address ⇒ empty origin baked ⇒ every phone showed "offline" | `resolve-origin.js`: origin always resolves to a valid https origin **or the build fails** |
| P2 | WebView (`https://localhost`) fetched the server cross-origin; no CORS/preflight ⇒ the boot page could never leave the offline card, and refusals looked like "no network" | `appCors` + `OPTIONS` handling on every `/v1/*` route |
| P3 | The tag injection guard asked "does the bundle mention `__RS_SURFACE`?" — always true — so the tag was never injected and the app dialled `https://localhost` | the guard tests the **assignment** (`window.__RS_PUBLIC_ORIGIN\s*=`) |
| P4 | A client-side secret was "proved" on every request, but the secret was empty in the shipped build | secrets only on the server; the client gets a short-lived **token** by enrolling |
| P5 | Missing CAMERA permission made the scanner answer "denied" silently | declare every permission explicitly in the manifest script; test it |
| P6 | Two test files shared `dist/`, one deleted it mid-run | `MOBILE_BUNDLE_DIR` lets tests use a private folder |
| P7 | Debug APKs are signed with a key regenerated per CI machine ⇒ cannot upgrade in place | use a release keystore (4 secrets) for anything beyond testing |
| P8 | A config block configured a plugin that was never installed and looked like a fix | keep `plugins: {}` unless the plugin is installed and reads that block |
| P9 | Cloud backup would copy the WebView data dir (tokens) | `allowBackup="false"` forced in the manifest |
| P10 | A UI that loaded a font/CSS from a CDN rendered blank offline | build refuses render-blocking external resources |

**A correction to the original docs:** the original `apps/mobile/README.md` says the APK does `location.replace` to the server. **The code does not do that** — it fetches the bundle and `document.write`s it (this playbook follows the code). Likewise comments call `versionCode` "the lever"; in the code the lever is the **sha256 of the file**.

---

## 17. OPTIONAL HARDENING (NOT in the original; none of it is tested here)

| ID | Improvement | Why / how (short) |
|---|---|---|
| H1 | **Signed bundles** | Sign the UI with an Ed25519 private key kept **off** the server (in CI secrets); embed the public key in the boot page; boot page verifies the signature (WebCrypto supports Ed25519 in current browsers — verify the WebView version first). Then even a compromised server can't push code |
| H2 | **Minimum native version gate** | `/update` returns `minNativeVersion`; the GUI/boot page shows "please update the app" if the APK is older than what the new GUI needs |
| H3 | **Keep the previous bundle** | store `rs.ota.prev.*`; if the new GUI crashes on start (heartbeat flag not cleared within N seconds), fall back to the previous one |
| H4 | **Bigger bundles** | move the cache from `localStorage` to IndexedDB, or split assets |
| H5 | **Background update** | run cache immediately, fetch the new one in the background, apply on next launch (faster start, one launch behind) |
| H6 | **Compression / ETag** | gzip/br on the host for faster downloads (check that the host does not rewrite the body) |
| H7 | **Real attestation** | Google Play Integrity in `enroll` instead of "I am our app" |

If the owner asks for any of these, implement it as a separate, tested change after the base passes phases 0–9.

---

## 18. WHAT WAS VERIFIED (be honest about this)

| Item | Status |
|---|---|
| Boot page logic: live, update-on-next-launch, cached-offline, fresh-offline, sha cached equals advertised, tampered download refused | ✅ **Run in headless Chromium — all pass** |
| `server.js` (12 contract tests), `build.js`/`resolve-origin.js` (5 tests), proxy strips `/v1` and device header, forwards Bearer | ✅ **Run — all pass** |
| `ci.yml`, `Dockerfile` | ⚠️ **Not run** (adapted from the original repo's working pipeline) |
| Android scripts (`prepare-android.sh`, manifest/version scripts), real APK build | ⚠️ **Not run here** (no Android SDK on the authoring machine). They follow the original's proven scripts; the first run is your Phase 8 |
| iOS, store policies, localStorage quota on real devices | ❌ **Not tested / not researched** |

If a NOT-run item fails for you, fix it from the original repo's equivalent script (links in 8.9) and tell the owner what changed.

---

## 19. FINAL ACCEPTANCE CHECKLIST (the agent must report each line as PASS / FAIL / NOT RUN)

- [ ] Section 7 table fully filled and shown to the owner
- [ ] `npm run build:mobile` succeeds; last line shows both sizes
- [ ] `mobile/www/index.html` = boot page (has `id="splash"`); app HTML is **only** in `mobile/dist/www/`
- [ ] `capacitor.config.json` has no `server.url`; `allowNavigation` has the server host
- [ ] `npm test` all green
- [ ] `npm run test:boot` prints `boot: ALL PASS`
- [ ] Every mutation in 12.3 was seen failing, then restored
- [ ] Mobile service deployed; the three `curl` checks of Phase 7 pass against the live URL
- [ ] No secret in git (`git grep -n -i "secret\|password\|key"` reviewed); `.env` ignored
- [ ] APK built (or marked NOT RUN with the reason) and installed on a real phone
- [ ] Phase 9 proof done: GUI change reached the phone **without reinstall**
- [ ] Airplane-mode launch opens the cached GUI
- [ ] Owner given: the public origin, how to ship a GUI change (13.1), how to roll back (13.3), what needs a new APK (section 5)

---

## 20. ONE-PARAGRAPH SUMMARY FOR THE AGENT

Build **one self-contained HTML GUI**. Serve it, with its SHA-256, from a tiny **zero-dependency Node
"mobile" service** at `/v1/mobile/update` and `/v1/mobile/bundle`. Ship a **Capacitor Android APK that contains only a boot page**; on every launch that page
asks for the fingerprint, downloads + verifies + caches the GUI if it changed, and mounts it with
`document.write`; offline it runs the cache. The GUI talks to `/v1/*` on the same service, which enrols
devices (HMAC token) and proxies to the real backend. Deploy = update. Never put the GUI, a secret,
or `server.url` into the APK.
