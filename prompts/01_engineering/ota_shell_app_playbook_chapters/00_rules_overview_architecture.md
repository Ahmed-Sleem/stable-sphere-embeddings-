# OTA-SHELL APP ARCHITECTURE — AGENT PLAYBOOK

**What this file is:** a complete, step-by-step instruction set for building a mobile app that
(1) installs once as a tiny native shell, (2) downloads its **entire GUI** from your server every
time it opens, and (3) talks to a live backend — so you change the app for **all users instantly**
by deploying to the server, with **no store update and no reinstall**.

**Source of the design:** the repo `https://github.com/Ahmed-Sleem/ride-share` (folder `apps/mobile`).
This playbook was written by reading that repo, then **re-implementing the architecture as a small
generic template and running it** (build, 17 automated tests, a real-browser test of the
boot/update/offline/tamper behaviour, and 8 deliberate break-tests). Section 18 says exactly what was and was not verified.

**Who reads this file:** an AI coding agent. Therefore: every rule is explicit, every file is given in
full, every step has a check that tells you if it worked. Do not improvise. Do not "improve".
Do not skip a phase. If something is not covered here, STOP and ask the owner.

---

## 0. RULES FOR THE AGENT (read first, obey always)

1. **Follow the phases in section 11 in order.** Do not start phase N+1 until phase N's exit check passes.
2. **Copy the reference files in section 8 exactly**, then change only the values listed in section 7.
3. **NEVER put the app's UI into the APK.** The APK contains only the *boot page* (`mobile/www/index.html`).
   The UI goes only to `mobile/dist/www/index.html`, which the server serves. (Section 3.)
4. **NEVER set `server.url` in `capacitor.config.json`.** The app must start from a local file, so an offline phone shows *our* page, not Android's error page.
5. **NEVER put a secret in code, in the UI bundle, or in the APK.** Secrets live only in environment variables of the server. The bundle is public text; the APK is a zip anyone can open.
6. **The UI must be ONE self-contained HTML file** that can paint with no network (section 9).
7. **Every check must be seen failing once** for the right reason before you trust it (section 12.3).
8. **Do not rename** the `window.__RS_*` globals, the `/v1/mobile/*` routes, or the `rs.ota.*` storage keys. The boot page, server, build script and tests all depend on them.
9. **When a decision is not in this file, stop and ask the owner** with 2–4 concrete options. Never decide alone.
10. **Report honestly.** If a step could not be run (e.g. no Android SDK on this machine), say "NOT RUN" — never say "done".

---

## 1. THE IDEA IN PLAIN WORDS

A normal app = the GUI is **inside** the installed file. To change a button, you publish a new version and every user must update.

This architecture splits the app in three:

| Part | Where it lives | How often it changes | How users get changes |
|---|---|---|---|
| **Native shell** (APK) — icon, permissions, WebView, a tiny *boot page* | on the phone | rarely (months) | reinstall / store update |
| **The GUI** (one HTML file: screens, styles, logic) | on **your server**, cached on the phone | as often as you like | **automatically at next app open** |
| **The backend** (API + database) | on your server | as often as you like | immediately (it's online) |

On every launch the shell asks the server: *"what is the current GUI fingerprint?"* If it differs from
the cached one, it downloads the new GUI (one file), verifies it, saves it, and runs it. If the phone is
offline, it runs the cached GUI. If it has never downloaded anything and is offline, it shows an
"offline" card with a Retry button.

**Result:** you deploy → every phone shows the new GUI the next time the app is opened.

---

## 2. ARCHITECTURE DIAGRAM

```
 ┌───────────────────────────── PHONE ─────────────────────────────┐
 │  Installed APK  (Capacitor Android shell)                       │
 │  ┌───────────────────────────────────────────────────────────┐  │
 │  │ WebView, origin https://localhost                         │  │
 │  │   starts from  www/index.html  = BOOT PAGE (inside APK)   │  │
 │  │   boot page:  1 GET  /v1/mobile/update   -> {sha256,...}  │  │
 │  │               2 same sha as cache?  -> run cache          │  │
 │  │               3 GET  /v1/mobile/bundle   -> the GUI file  │  │
 │  │               4 verify sha256, save in localStorage       │  │
 │  │               5 document.write(GUI)  => the GUI runs      │  │
 │  │   the GUI then calls  /v1/*  (enroll once, then data)     │  │
 │  └───────────────────────────────────────────────────────────┘  │
 └──────────────────────────────┬──────────────────────────────────┘
                                │ HTTPS
 ┌──────────────────────────────▼──────────────────────────────────┐
 │  "mobile" service  (mobile/server.js — Node, zero dependencies) │
 │    GET  /v1/mobile/update   public   fingerprint of current GUI │
 │    GET  /v1/mobile/bundle   public   the GUI file               │
 │    POST /v1/mobile/enroll   public   gives a 24h device token   │
 │    GET  /v1/config          token    runtime config / flags     │
 │    *    /v1/*               token    proxied to the backend     │
 └──────────────────────────────┬──────────────────────────────────┘
                                │ private network (strips "/v1")
 ┌──────────────────────────────▼──────────────────────────────────┐
 │  Backend API (any language/framework) + database                │
 │  Real user authentication lives HERE (Bearer tokens).           │
 └─────────────────────────────────────────────────────────────────┘
```

### The three services (what to deploy)

| Service | Purpose | Required? |
|---|---|---|
| **mobile** | serves the GUI (OTA) + enrols devices + proxies `/v1/*` | **Yes** — this is the heart |
| **backend** | your business logic and database | Yes for data apps. If the app has no backend, the mobile service alone works (proxy answers 503, never crashes) |
| **web** (optional) | the same GUI for browsers | No. Optional extra |

---

## 3. THE TWO ARTIFACTS (the most important concept)

One UI build produces **two different files**. Mixing them up breaks the whole design.

| | **Boot page** | **App (GUI bundle)** |
|---|---|---|
| Source | `mobile/offline.html` (+ brand values) | `web/dist/index.html` (your UI build) |
| Output path | `mobile/www/index.html` (and `offline.html`) | `mobile/dist/www/index.html` |
| Goes into | **the APK** (Capacitor `webDir`) | **the server** (served at `/v1/mobile/bundle`) |
| Contains | splash, offline card, update logic | all screens, styles, logic |
| Size | ~8 KB | whatever your UI is (reference app: 1.3 MB) |
| Changes | almost never | every deploy |

`mobile/scripts/build.js` creates both, and a test asserts the app is never written into `www/`.

---

## 4. EXACT RUNTIME FLOW (what the boot page does, step by step)

Time budgets: step 1 has **2.5 s**, step 3 has **8 s**.

```
launch
 └─ show splash
 └─ read cache from localStorage (rs.ota.bundle.v1 / rs.ota.sha.v1 / rs.ota.ver.v1)
 └─ origin missing?  → cache ? run cache : offline card ("not given a server address")
 └─ 1. GET {origin}/v1/mobile/update   (2.5 s timeout, cache: no-store)
 │      fails / not ok / no sha256   → cache ? run cache : offline card
 └─ 2. cached sha == server sha?     → run cache            (NO download)
 └─ 3. GET {origin}/v1/mobile/bundle   (8 s timeout)
 │      fails                        → cache ? run cache : offline card
 └─ 4. sha256(downloaded text) == advertised sha?
 │      mismatch                     → cache ? run cache : offline card   (bad bytes are never run)
 └─ 5. save {html, sha, versionCode} to localStorage → document.open/write/close  => GUI runs
 any exception/timeout              → cache ? run cache : offline card with reason
```

Decision table (this is what the tests prove):

| Network | Cache | Result |
|---|---|---|
| ok, server has new UI | any | downloads, verifies, caches, **runs new UI** |
| ok, same UI | yes | runs cache, no download |
| down | yes | runs cached UI |
| down | **no** (first install) | offline card + reason + Retry |
| ok, but downloaded bytes ≠ advertised sha | yes | runs cache |
| ok, but downloaded bytes ≠ advertised sha | no | offline card |

**Key facts (verified in the code and by test):**
- The update lever is the **SHA-256 of the served UI file**. Any changed byte ⇒ new fingerprint ⇒ phones update. `versionCode` in `meta.json` is only informational (stored, never compared).
- The comparison is **"different"**, not "newer". Therefore **rollback is automatic**: redeploy the old UI and phones go back to it at next launch.
- The very first launch ever **needs network** (nothing cached yet).
- The update happens **during the launch** (the splash shows "Updating…"), not in the background.

---

## 5. WHAT TRAVELS OVER THE AIR vs WHAT NEEDS A NEW APK

| Change | Over the air (deploy only)? |
|---|---|
| Any screen, layout, text, colour, font, illustration, animation | ✅ yes |
| Any client logic / JavaScript | ✅ yes |
| Any backend / API / database change | ✅ yes (live) |
| Feature flags, runtime config (`/v1/config`) | ✅ yes |
| Calling a native plugin **that is already in the APK** | ✅ yes |
| App icon, app name, splash colour, status-bar colour | ❌ new APK |
| Android permissions (location, camera, notifications…) | ❌ new APK |
| Adding/removing a Capacitor plugin (camera, scanner, push…) | ❌ new APK |
| Changing `appId`, `androidScheme`, `hostname` | ❌ new APK (and **do not change them**: the cache and sessions live under that origin) |
| Changing the boot page itself | ❌ new APK |
| Changing the server address baked in the APK | ❌ new APK |

**Design rule that follows:** decide the native capabilities (permissions + plugins) **up front** for the whole family of apps, include them in the first APK, and then everything else is OTA.

---

## 6. REPOSITORY LAYOUT TO CREATE

```
<app>/
├─ brand.json                    ONE source of identity: name, appId, version, palette, logo, server origin
├─ package.json
├─ .gitignore  .env.example
├─ .github/workflows/ci.yml
├─ web/
│   ├─ build.js                  builds the UI -> web/dist/index.html  (ONE self-contained file)
│   └─ src/…                     your UI source
├─ mobile/
│   ├─ offline.html              the BOOT PAGE template
│   ├─ server.js                 OTA + enroll + proxy (zero dependencies)
│   ├─ Dockerfile                for the "mobile" service
│   ├─ scripts/
│   │   ├─ build.js              produces www/ + dist/ + capacitor.config.json
│   │   ├─ resolve-origin.js     which server does this build talk to
│   │   ├─ prepare-android.sh    all native patches, shared by debug+release
│   │   ├─ apply-android-manifest.sh
│   │   ├─ apply-android-version.sh
│   │   └─ make-apk.sh
│   └─ tests/
│       ├─ server.test.js  build.test.js  boot_harness.py
└─ backend/                      your API (or an existing one) — not part of this playbook
```

Generated, **never committed** (see `.gitignore`): `web/dist/`, `mobile/www/`, `mobile/dist/`, `mobile/android/`, `*.apk`, keystores.
`mobile/capacitor.config.json` is generated by the build too (it is regenerated every build; commit it or not, but never hand-edit it).

---

## 7. THE VALUES YOU CHANGE PER APP (everything else stays identical)

Fill this table **first**, from the owner's request. If any value is unknown, ask the owner.

| Value | Where it is set | Example | Notes |
|---|---|---|---|
| App display name | `brand.json` → `name` | `Fresh Market` | shown on splash, Android app name |
| App id | `brand.json` → `appId` | `com.acme.freshmarket` | reverse-domain, lowercase, **permanent** |
| Version name / code | `brand.json` → `version` | `1.0.0` / `1` | `code` must be an integer ≥ 1; raise it for every new APK |
| Server origin (floor) | `brand.json` → `app.origin` | `https://fresh-market-mobile-production.up.railway.app` | the **mobile service's** public URL. https only. No path |
| Palette light/dark | `brand.json` → `palette` | `write-up`, `ink`, `muted` | used by the boot page so splash matches the GUI |
| Logo | `brand.json` → `logo.viewBox`, `logo.path` | SVG path data | one-colour mark, drawn with `currentColor` |
| Android permissions | `mobile/scripts/apply-android-manifest.sh` → `PERMS` | `android.permission.CAMERA` | only what the app truly needs |
| Native plugins | `package.json` | `@capacitor/geolocation` | each needs matching permissions |
| Backend URL (private) | env `API_INTERNAL_URL` on the mobile service | `http://backend.railway.internal:3000` | empty = no backend |
| Device-token key | env `MOBILE_DEVICE_TOKEN_KEY` on the mobile service | 64 random hex chars | **≥ 32 chars** or it is ignored |
| App id (server side) | env `MOBILE_APP_ID` | same as `appId` | must match |
| Public origin at build time | GitHub Actions **variable** `MOBILE_PUBLIC_ORIGIN` | same as `app.origin` | so CI builds the APK with the right address |

Origin precedence used by the build (first non-empty wins):
`MOBILE_PUBLIC_ORIGIN` > `PUBLIC_MOBILE_ORIGIN` > `MOBILE_WEB_ORIGIN` > `RAILWAY_PUBLIC_DOMAIN` > `brand.json app.origin`.
An unusable origin **fails the build** — by design (see Pitfall P1).

---

