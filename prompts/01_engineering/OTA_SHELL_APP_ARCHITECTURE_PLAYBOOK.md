# OTA-SHELL APP ARCHITECTURE — AGENT PLAYBOOK

<!-- RELIABILITY-CHUNKING-HEADER -->
> **Mandatory Execution Standard — Reliability & Chunking**
> Always follow the two standalone originals alongside this file: `../00_core/AGENT_FAILURE_AVOIDANCE_PLAYBOOK.md` and `../00_core/chunking mechanism.md`.
> 1. **Checklist first:** turn every explicit and implied requirement into an atomic checklist before acting.
> 2. **Evidence over memory:** never assume, fabricate, or claim a check/read/test passed without real tool proof.
> 3. **Chunked execution (R-D-C-X):** **R**ead relevant rules & inputs for the chunk → **D**o it completely (no stubs) → **C**heck manually & mechanically → **X**ross-check dependencies; advance only after verification passes.
> 4. **Whole-work review & honest receipt:** review the full result end-to-end; report files opened/skipped, commands run, diff scope, and any open gaps before declaring done.
<!-- /RELIABILITY-CHUNKING-HEADER -->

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

## 8. REFERENCE FILES (copy exactly; these were run and tested)

### 8.1 `brand.json`

```json
{
  "name": "My App",
  "appId": "com.example.myapp",
  "version": { "name": "1.0.0", "code": 1 },
  "app": {
    "origin": "https://my-app-mobile-production.up.railway.app"
  },
  "logo": {
    "viewBox": "0 0 24 24",
    "path": "M12 2 L22 22 L2 22 Z"
  },
  "palette": {
    "light": { "write-up": "#FFFFFF", "ink": "#0A0A0A", "muted": "#5C5C5C" },
    "dark":  { "write-up": "#0A0A0A", "ink": "#F2F2F2", "muted": "#B8B8B8" }
  }
}
```

### 8.2 `package.json`

```json
{
  "name": "my-app",
  "version": "1.0.0",
  "private": true,
  "engines": {
    "node": ">=20"
  },
  "scripts": {
    "build:web": "node web/build.js",
    "build:mobile": "node mobile/scripts/build.js",
    "start": "node mobile/server.js",
    "test": "node --test mobile/tests/server.test.js mobile/tests/build.test.js",
    "test:boot": "python3 mobile/tests/boot_harness.py",
    "cap:sync": "cd mobile && npx cap sync android"
  },
  "dependencies": {
    "@capacitor/core": "8.5.0"
  },
  "devDependencies": {
    "@capacitor/cli": "8.5.0",
    "@capacitor/android": "8.5.0"
  }
}
```

### 8.3 `mobile/scripts/resolve-origin.js`

```js
"use strict";
/* ONE rule for "which server does this build talk to", in ONE file, so a build can never
   silently ship without an address (original repo incident G-110: an empty origin was baked
   into the installer and every phone showed "check your internet connection").

   Precedence (first non-empty wins):
     MOBILE_PUBLIC_ORIGIN > PUBLIC_MOBILE_ORIGIN > MOBILE_WEB_ORIGIN
     > RAILWAY_PUBLIC_DOMAIN > brand.json app.origin

   Rules enforced:
     - result is an ORIGIN only (scheme + host [+ port]); no path, query or fragment
     - https only, except http://localhost[:port] which is allowed for local development
     - an unusable value is a BUILD FAILURE, never a silent default */
const fs = require("node:fs");
const path = require("node:path");

const BRAND_FILE = path.join(__dirname, "..", "..", "brand.json");

function brandOrigin() {
  const brand = JSON.parse(fs.readFileSync(BRAND_FILE, "utf8"));
  const value = brand.app && brand.app.origin;
  if (!value) throw new Error("brand.json must carry app.origin - it is the floor of the precedence list");
  return value;
}

function normalise(value, label) {
  const who = label || "origin";
  let raw = String(value == null ? "" : value).trim();
  if (!raw) return "";
  if (!/^https?:\/\//i.test(raw)) raw = "https://" + raw;
  let parsed;
  try { parsed = new URL(raw); }
  catch (e) { throw new Error(who + " is not a URL: " + JSON.stringify(value)); }
  if (!parsed.hostname) throw new Error(who + " has no host: " + JSON.stringify(value));
  const rest = parsed.pathname + parsed.search + parsed.hash;
  if (rest !== "" && rest !== "/") {
    throw new Error(who + " must be an origin with no path, query or fragment, got " + JSON.stringify(value));
  }
  if (parsed.protocol === "http:" && parsed.hostname !== "localhost") {
    throw new Error(who + " must be https (http://localhost is allowed for development), got " + JSON.stringify(value));
  }
  if (parsed.protocol !== "https:" && parsed.protocol !== "http:") {
    throw new Error(who + " must be an http(s) origin, got " + JSON.stringify(value));
  }
  return parsed.origin;
}

function resolveOrigin(env) {
  env = env || process.env;
  const keys = ["MOBILE_PUBLIC_ORIGIN", "PUBLIC_MOBILE_ORIGIN", "MOBILE_WEB_ORIGIN"];
  for (let i = 0; i < keys.length; i++) {
    const hit = normalise(env[keys[i]], keys[i]);
    if (hit) return hit;
  }
  const railway = normalise(env.RAILWAY_PUBLIC_DOMAIN, "RAILWAY_PUBLIC_DOMAIN");
  if (railway) return railway;
  return normalise(brandOrigin(), "brand app.origin");
}

module.exports = { resolveOrigin, normalise };
```

### 8.4 `mobile/scripts/build.js`

Builds the UI, produces both artifacts, injects the `window.__RS_*` tag into **both**, refuses a UI that needs the network to paint, generates `capacitor.config.json` and `meta.json`.

```js
#!/usr/bin/env node
/* Produces the TWO artifacts of this architecture from ONE UI build:
     mobile/www/index.html      = the BOOT PAGE   -> goes INSIDE the APK (rarely changes)
     mobile/dist/www/index.html = the APP (UI)    -> served by server.js as the OTA bundle
   plus mobile/capacitor.config.json and mobile/dist/meta.json.

   HARD RULE: the app HTML must NEVER be written into mobile/www/. If it were, the GUI would
   be frozen inside the APK and OTA would be pointless. */
"use strict";
const fs = require("node:fs");
const path = require("node:path");
const { spawnSync } = require("node:child_process");
const { resolveOrigin } = require("./resolve-origin.js");

const ROOT = path.resolve(__dirname, "..", "..");
const HERE = path.resolve(__dirname, "..");
const BRAND = JSON.parse(fs.readFileSync(path.join(ROOT, "brand.json"), "utf8"));

/* 1. Build the UI (your own command) - must yield web/dist/index.html */
const r = spawnSync("npm", ["run", "build:web"], { cwd: ROOT, stdio: "inherit" });
if (r.status !== 0) process.exit(r.status || 1);
const webHtml = path.join(ROOT, "web", "dist", "index.html");
if (!fs.existsSync(webHtml)) { console.error("FAIL: web/dist/index.html was not produced"); process.exit(1); }

/* 2. Fresh output folders */
const www = path.join(HERE, "www");
const dist = path.join(HERE, "dist");
fs.rmSync(www, { recursive: true, force: true });
fs.rmSync(dist, { recursive: true, force: true });
fs.mkdirSync(www, { recursive: true });
fs.mkdirSync(path.join(dist, "www"), { recursive: true });

/* 3. Values baked into both artifacts */
const origin = resolveOrigin();
const appId = (process.env.MOBILE_APP_ID || BRAND.appId || "").trim();
if (!appId) { console.error("FAIL: no appId (brand.json appId or MOBILE_APP_ID)"); process.exit(1); }
const tag = "<script>window.__RS_PUBLIC_ORIGIN=" + JSON.stringify(origin) +
  ";window.__RS_SURFACE=\"mobile\";window.__RS_APP_ID=" + JSON.stringify(appId) + ";</script>";

/* 4. Boot page = offline.html + brand colours + name + logo + the tag */
let boot = fs.readFileSync(path.join(HERE, "offline.html"), "utf8");
for (const marker of ["/*__PALETTE__*/", "__APP_NAME__", "__LOGO_SVG__"]) {
  if (!boot.includes(marker)) throw new Error("offline.html: marker missing: " + marker);
}
const P = BRAND.palette;
if (!P || !P.light || !P.dark) throw new Error("brand.json has no palette{light,dark}");
const layer = (p) => "--bg:" + p.write-up + ";--ink:" + p.ink + ";--muted:" + p.muted + ";";
const paletteCss = ":root{" + layer(P.light) + "}" +
  "@media (prefers-color-scheme: dark){:root{" + layer(P.dark) + "}}";
const logoSvg = "<svg viewBox=\"" + BRAND.logo.viewBox + "\" xmlns=\"http://www.w3.org/2000/svg\">" +
  "<path fill=\"currentColor\" fill-rule=\"evenodd\" d=\"" + BRAND.logo.path + "\"/></svg>";
boot = boot.split("/*__PALETTE__*/").join(paletteCss)
           .split("__APP_NAME__").join(BRAND.name)
           .split("__LOGO_SVG__").join(logoSvg);
/* the tag must be BEFORE the boot script, so it goes at the end of <head> */
boot = boot.replace("</head>", () => tag + "</head>");
fs.writeFileSync(path.join(www, "index.html"), boot);
fs.writeFileSync(path.join(www, "offline.html"), boot);

/* 5. App (OTA) = the UI + the same tag, right after <head> */
let appHtml = fs.readFileSync(webHtml, "utf8");
const TAG_ASSIGNED = /window\.__RS_PUBLIC_ORIGIN\s*=/;
if (!TAG_ASSIGNED.test(appHtml)) {
  appHtml = /<head[^>]*>/i.test(appHtml)
    ? appHtml.replace(/<head[^>]*>/i, (m) => m + tag)
    : tag + appHtml;
}
/* Test the ASSIGNMENT, not a mention of the name (original incident G-115). */
if (!TAG_ASSIGNED.test(appHtml)) {
  console.error("FAIL: the OTA bundle has no mobile tag - the app would boot with no API origin");
  process.exit(1);
}

/* 6. The app must be able to paint with NO network */
const RENDER_BLOCKING = [
  /url\(\s*["']?https?:\/\//i,
  /<link[^>]+rel=["']?stylesheet["']?[^>]+href=["']?https?:/i,
  /<script[^>]+src=["']?https?:/i,
];
const leaks = RENDER_BLOCKING.filter((re) => re.test(appHtml));
if (leaks.length) {
  console.error("FAIL: the OTA bundle reaches a third-party origin before it can paint: " + leaks.join(", "));
  console.error("      inline the asset (data: URI / inline <style> / inline <script>).");
  process.exit(1);
}
fs.writeFileSync(path.join(dist, "www", "index.html"), appHtml);

/* 7. Capacitor config - generated, never hand-edited */
const cfg = {
  appId: appId,
  appName: BRAND.name,
  webDir: "www",
  android: { allowMixedContent: false },
  server: {
    cleartext: false,
    androidScheme: "https",
    hostname: "localhost",
    allowNavigation: [origin.replace(/^https?:\/\//, "")],
  },
  plugins: {},
};
/* NOTE: server.url is deliberately NOT set (local-first: the WebView starts from the file in
   www/, so an offline phone shows our boot page, not Android's error page). */
const cfgText = JSON.stringify(cfg, null, 2) + "\n";
fs.writeFileSync(path.join(HERE, "capacitor.config.json"), cfgText);
fs.writeFileSync(path.join(dist, "capacitor.config.json"), cfgText);

/* 8. meta.json (informational; the OTA lever is the sha256 of the app file) */
fs.writeFileSync(path.join(dist, "meta.json"), JSON.stringify({
  appId: appId,
  appName: BRAND.name,
  versionName: BRAND.version.name,
  versionCode: BRAND.version.code,
  builtAt: new Date().toISOString(),
}, null, 2) + "\n");

console.log("mobile: boot " + boot.length + " bytes -> www/ (live " + origin + ")" +
  " | app " + appHtml.length + " bytes -> dist/www/ (OTA, versionCode " + BRAND.version.code + ")");
```

### 8.5 `mobile/offline.html` — the boot page

Colour/name/logo markers (`/*__PALETTE__*/`, `__APP_NAME__`, `__LOGO_SVG__`) are replaced by `build.js`. Do **not** put app styles or screens in this file.

```html
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>__APP_NAME__</title>
<style>
/* This page is baked INTO the APK and runs before any network request is possible.
   It is NOT the app. It only: shows a splash, asks the server for the current UI, verifies it,
   caches it, and mounts it. Colours are injected by scripts/build.js from brand.json at the
   marker below - never type a colour here. */
:root{
  --s4:16px; --s5:20px; --s6:24px; --tap:44px; --r:14px;
  --ease:cubic-bezier(.2,.7,.3,1);
  --brand-font:ui-sans-serif,system-ui,sans-serif;
}
/*__PALETTE__*/
html,body{height:100%;margin:0;background:var(--bg);color:var(--ink);
  font:400 15px/1.5 var(--brand-font)}
.splash,.offline{position:fixed;inset:0;display:flex;flex-direction:column;align-items:center;
  justify-content:center;gap:var(--s4);padding:var(--s6);text-align:center;
  padding-top:env(safe-area-inset-top,0px)}
.offline{display:none}
.logo{width:92px;height:92px;animation:b 1.1s var(--ease) infinite;color:var(--ink)}
.logo svg{width:100%;height:100%}
.name{font-size:22px;font-weight:750}
.status{font-size:13px;color:var(--muted);min-height:1.5em}
.why{font-size:13px;color:var(--muted);min-height:1.4em;margin:0;overflow-wrap:anywhere}
h1{margin:0;font-size:18px;font-weight:750}
p{margin:0;max-width:28ch;color:var(--muted)}
.btn{min-height:var(--tap);padding:0 var(--s5);border:0;border-radius:var(--r);
  font:650 15px/1 inherit;background:var(--ink);color:var(--bg);cursor:pointer}
@keyframes b{0%,100%{transform:translateY(0)}50%{transform:translateY(-14px)}}
@media (prefers-reduced-motion:reduce){.logo{animation:none}}
</style>
</head>
<body>
<div class="splash" id="splash">
  <div class="logo" aria-hidden="true">__LOGO_SVG__</div>
  <div class="name">__APP_NAME__</div>
  <div class="status" id="status"></div>
</div>
<div class="offline" id="offline" role="alert">
  <h1>Check your internet connection</h1>
  <p class="why" id="why"></p>
  <p>We need a connection to load the app.</p>
  <button type="button" class="btn" id="retry">Retry</button>
</div>
<script>
(function () {
  /* Injected by scripts/build.js, in a <script> placed before this one. */
  var origin = (window.__RS_PUBLIC_ORIGIN || "").replace(/\/$/, "");
  var appId = window.__RS_APP_ID || "";

  var splash = document.getElementById("splash");
  var off = document.getElementById("offline");
  var statusEl = document.getElementById("status");
  var whyEl = document.getElementById("why");
  var retryEl = document.getElementById("retry");
  var trying = false;

  /* localStorage keys. The app inside the bundle must never use the "rs.ota." prefix. */
  var KEY_BUNDLE = "rs.ota.bundle.v1";
  var KEY_SHA = "rs.ota.sha.v1";
  var KEY_VER = "rs.ota.ver.v1";

  function setStatus(msg) {
    if (statusEl) statusEl.textContent = msg || "";
    if (whyEl) whyEl.textContent = msg || "";
  }
  function showOffline() { splash.style.display = "none"; off.style.display = "flex"; }
  function showSplash() { splash.style.display = "flex"; off.style.display = "none"; }
  function setBusy(is) {
    trying = is;
    retryEl.disabled = is;
    retryEl.textContent = is ? "Retrying..." : "Retry";
  }

  function getCached() {
    try {
      var html = localStorage.getItem(KEY_BUNDLE);
      var sha = localStorage.getItem(KEY_SHA);
      var ver = Number(localStorage.getItem(KEY_VER)) || 0;
      if (html && html.length > 500 && sha) return { html: html, sha: sha, ver: ver };
    } catch (e) { /* storage unavailable */ }
    return null;
  }

  function saveBundle(html, sha, ver) {
    try {
      localStorage.setItem(KEY_BUNDLE, html);
      localStorage.setItem(KEY_SHA, sha);
      localStorage.setItem(KEY_VER, String(ver || 0));
    } catch (e) {
      console.warn("[ota] could not save bundle", e);
    }
  }

  /* Replace this whole document with the downloaded app. */
  function mountBundle(html) {
    try {
      document.open("text/html", "replace");
      document.write(html);
      document.close();
    } catch (e) {
      console.error("[ota] mount failed", e);
      document.documentElement.innerHTML = html;
    }
  }

  async function computeSha256(str) {
    if (typeof crypto !== "undefined" && crypto.subtle) {
      var buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(str));
      return Array.from(new Uint8Array(buf))
        .map(function (b) { return b.toString(16).padStart(2, "0"); }).join("");
    }
    return null; /* no crypto: the check is skipped, never faked */
  }

  /* Only x-rs-app-id: the update routes are public, so nothing here needs a CORS preflight
     beyond this one header. */
  function bootHeaders() { return { "x-rs-app-id": appId }; }

  async function fetchWithTimeout(url, opts, ms) {
    var controller = typeof AbortController !== "undefined" ? new AbortController() : null;
    var timer = null;
    var p = fetch(url, Object.assign({}, opts, { signal: controller ? controller.signal : undefined }));
    var timeout = new Promise(function (_, reject) {
      timer = setTimeout(function () {
        if (controller) controller.abort();
        reject(new Error("TIMEOUT"));
      }, ms);
    });
    return Promise.race([p, timeout]).finally(function () { clearTimeout(timer); });
  }

  async function boot() {
    showSplash();
    var cached = getCached();

    if (!origin) {
      if (cached) return mountBundle(cached.html);
      setStatus("This build was not given a server address. Reinstall the current installer.");
      return showOffline();
    }
    setStatus("Connecting to " + origin.replace(/^https?:\/\//, "") + "...");

    try {
      /* Step 1 - ask what the current UI is (2.5 s budget). */
      var res = await fetchWithTimeout(origin + "/v1/mobile/update",
        { headers: bootHeaders(), cache: "no-store" }, 2500);
      if (!res.ok) {
        if (cached) return mountBundle(cached.html);
        return showOffline();
      }
      var meta = await res.json();
      if (!meta || !meta.ok || !meta.sha256) {
        if (cached) return mountBundle(cached.html);
        return showOffline();
      }

      /* Step 2 - same fingerprint as what we already have: no download. */
      if (cached && cached.sha === meta.sha256) return mountBundle(cached.html);

      /* Step 3 - download the new UI (8 s budget). */
      setStatus("Updating...");
      var bRes = await fetchWithTimeout(origin + "/v1/mobile/bundle",
        { headers: bootHeaders(), cache: "no-store" }, 8000);
      if (!bRes.ok) {
        if (cached) return mountBundle(cached.html);
        return showOffline();
      }
      var html = await bRes.text();

      /* Step 4 - verify the fingerprint before trusting the bytes. */
      var computed = await computeSha256(html);
      if (computed && computed.toLowerCase() !== String(meta.sha256).toLowerCase()) {
        console.warn("[ota] sha256 mismatch: expected " + meta.sha256 + ", got " + computed);
        if (cached) return mountBundle(cached.html);
        return showOffline();
      }

      /* Step 5 - remember it, then run it. */
      saveBundle(html, meta.sha256, meta.versionCode);
      return mountBundle(html);
    } catch (err) {
      console.warn("[ota] boot error:", err);
      if (cached) return mountBundle(cached.html);
      var host = origin.replace(/^https?:\/\//, "");
      setStatus(err && err.message === "TIMEOUT"
        ? host + " did not answer in time. Check the connection and try again."
        : host + " could not be reached from this device.");
      showOffline();
    } finally {
      setBusy(false);
    }
  }

  retryEl.addEventListener("click", function () {
    if (trying) return;
    setBusy(true);
    showSplash();
    boot();
  });
  boot();
})();
</script>
</body>
</html>
```

### 8.6 `mobile/server.js` — OTA + enrolment + proxy

```js
/* The "mobile" service = the APP API (not a website). Zero npm dependencies.

   Routes
     GET  /healthz                 public   liveness (+ backend reachability)
     GET  /                        public   JSON 403 (this is not a website)
     GET  /v1/mobile/update        public   {ok, versionCode, versionName, sha256, bytes}
     GET  /v1/mobile/bundle        public   the UI file itself (text/html)
     POST /v1/mobile/enroll        public   {deviceId, appId} -> short-lived device token
     GET  /v1/config               token    client-safe runtime config (edit freely)
     *    /v1/*                    token    proxied to the backend at API_INTERNAL_URL
                                            (the "/v1" prefix is STRIPPED before proxying)

   The update routes are public ON PURPOSE: an updater cannot be asked for a credential it
   could not keep (a bundle is public text, an APK is a zip anyone can open).
   The device token proves "this request came from a client this service enrolled" - it is
   attestation, NEVER user authentication. Real auth stays in the backend (Bearer token). */
"use strict";
const http = require("node:http");
const https = require("node:https");
const fs = require("node:fs");
const path = require("node:path");
const crypto = require("node:crypto");

const APP_ID = (process.env.MOBILE_APP_ID || "com.example.myapp").trim();

/* Where the OTA artifact lives. MOBILE_BUNDLE_DIR exists so tests can point at a private
   folder (the builder deletes dist/ at start, which races with tests sharing it). */
const BUNDLE_DIR = (process.env.MOBILE_BUNDLE_DIR || "").trim();
const DIST = BUNDLE_DIR ? path.join(BUNDLE_DIR, "index.html") : path.join(__dirname, "dist", "www", "index.html");
const META = BUNDLE_DIR ? path.join(BUNDLE_DIR, "..", "meta.json") : path.join(__dirname, "dist", "meta.json");

/* Device-token signing key. >= 32 chars or it is ignored and an ephemeral key is used
   (tokens then die on restart and do not span instances - enrolment keeps working, so a
   misconfiguration can never lock every install out). */
const KEY_MIN = 32;
const KEY_GIVEN = (process.env.MOBILE_DEVICE_TOKEN_KEY || "").trim();
if (KEY_GIVEN && KEY_GIVEN.length < KEY_MIN) {
  console.error("[mobile] MOBILE_DEVICE_TOKEN_KEY is " + KEY_GIVEN.length + " chars; need >= " + KEY_MIN + ". Using an ephemeral key.");
}
const KEY_SOURCE = KEY_GIVEN.length >= KEY_MIN ? "configured" : "ephemeral";
const ACTIVE_KEY = KEY_GIVEN.length >= KEY_MIN ? KEY_GIVEN : crypto.randomBytes(32).toString("hex");
const TOKEN_TTL_MS = Number(process.env.MOBILE_DEVICE_TOKEN_TTL_MS || 24 * 60 * 60 * 1000);
const ENROLL_MIN_INTERVAL_MS = Number(process.env.MOBILE_ENROLL_INTERVAL_MS || 60 * 1000);

/* Backend (optional). Unset => /v1/* answers 503 API_NOT_CONFIGURED, never a crash. */
const RAW = (process.env.API_INTERNAL_URL || "").trim().replace(/\/$/, "");
let API_URL = null;
if (RAW) {
  try { new URL(RAW); API_URL = RAW; }
  catch (e) { console.error("[mobile] invalid API_INTERNAL_URL (treated as unset): " + RAW); }
}

function json(res, status, body) {
  if (res.headersSent) return;
  res.writeHead(status, { "content-type": "application/json", "x-content-type-options": "nosniff" });
  res.end(JSON.stringify(body));
}

/* ---------- device token: d1.<base64url payload>.<hex hmac> ---------- */
function sign(payload) {
  return crypto.createHmac("sha256", ACTIVE_KEY).update(payload).digest("hex");
}
function b64url(buf) {
  return Buffer.from(buf).toString("base64").replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}
function unb64url(text) {
  const b64 = String(text).replace(/-/g, "+").replace(/_/g, "/");
  return Buffer.from(b64 + "=".repeat((4 - (b64.length % 4)) % 4), "base64");
}
function issueDeviceToken(deviceId) {
  const exp = Date.now() + TOKEN_TTL_MS;
  const payload = b64url(JSON.stringify({ d: deviceId, a: APP_ID, e: exp }));
  return { token: "d1." + payload + "." + sign(payload), expiresAt: exp };
}
function deviceToken(req) {
  const raw = String((req.headers && req.headers["x-rs-device-token"]) || "");
  const m = /^d1\.([A-Za-z0-9_-]+)\.([0-9a-f]{64})$/.exec(raw);
  if (!m) return { ok: false, status: 401, code: "DEVICE_TOKEN_MISSING" };
  try {
    const expected = Buffer.from(sign(m[1]), "hex");
    const given = Buffer.from(m[2], "hex");
    if (expected.length !== given.length || !crypto.timingSafeEqual(expected, given)) throw new Error("sig");
    const body = JSON.parse(unb64url(m[1]).toString("utf8"));
    if (body.a !== APP_ID) return { ok: false, status: 401, code: "DEVICE_TOKEN_APP_MISMATCH" };
    if (!Number.isFinite(body.e) || Date.now() > body.e) return { ok: false, status: 401, code: "DEVICE_TOKEN_EXPIRED" };
    return { ok: true, deviceId: String(body.d || "") };
  } catch (e) {
    return { ok: false, status: 401, code: "DEVICE_TOKEN_INVALID" };
  }
}

/* one enrolment per device per interval (in memory; single-process service) */
const lastEnroll = new Map();
function enrollAllowed(deviceId, now) {
  const last = lastEnroll.get(deviceId);
  if (last !== undefined && now - last < ENROLL_MIN_INTERVAL_MS) return false;
  lastEnroll.set(deviceId, now);
  if (lastEnroll.size > 20000) lastEnroll.clear();
  return true;
}

function readJsonBody(req, limit) {
  limit = limit || 16384;
  return new Promise((resolve, reject) => {
    let size = 0;
    const chunks = [];
    req.on("data", (c) => {
      size += c.length;
      if (size > limit) { reject(new Error("BODY_TOO_LARGE")); req.destroy(); return; }
      chunks.push(c);
    });
    req.on("end", () => {
      try { resolve(chunks.length ? JSON.parse(Buffer.concat(chunks).toString("utf8")) : {}); }
      catch (e) { reject(new Error("BAD_JSON")); }
    });
    req.on("error", reject);
  });
}

/* ---------- the OTA artifact ---------- */
let cache = null; /* {mtimeMs, meta} - recomputed only when the file changes */
function bundleMeta() {
  if (!fs.existsSync(DIST)) return null; /* NO fallback to the boot page: that would loop */
  const stat = fs.statSync(DIST);
  if (cache && cache.mtimeMs === stat.mtimeMs && cache.size === stat.size) return cache.meta;
  const buf = fs.readFileSync(DIST);
  const sha256 = crypto.createHash("sha256").update(buf).digest("hex");
  let versionCode = 0, versionName = "0.0.0";
  try {
    if (fs.existsSync(META)) {
      const m = JSON.parse(fs.readFileSync(META, "utf8"));
      versionCode = Number(m.versionCode) || 0;
      versionName = String(m.versionName || versionName);
    }
  } catch (e) { /* meta is optional */ }
  const meta = { bytes: buf.length, sha256, versionCode, versionName, buf };
  cache = { mtimeMs: stat.mtimeMs, size: stat.size, meta };
  return meta;
}

/* ---------- CORS: the WebView origin is https://localhost (Capacitor) ---------- */
const OTA_PATHS = new Set(["/healthz", "/health", "/v1/mobile/update", "/v1/mobile/bundle"]);
const APP_ORIGIN = /^(?:https?:\/\/localhost|capacitor:\/\/localhost)(?::\d+)?$/;
function appCors(req, res) {
  const origin = String(req.headers.origin || "");
  if (!APP_ORIGIN.test(origin)) return;
  res.setHeader("access-control-allow-origin", origin);
  res.setHeader("vary", "Origin");
}

function apiHealth(timeoutMs) {
  return new Promise((resolve) => {
    if (!API_URL) return resolve("unconfigured");
    const lib = API_URL.startsWith("https:") ? https : http;
    const req = lib.get(API_URL + "/healthz", (r) => { resolve(r.statusCode === 200 ? "up" : "down"); r.resume(); });
    req.setTimeout(timeoutMs || 1500, () => { req.destroy(); resolve("unreachable"); });
    req.on("error", () => resolve("unreachable"));
  });
}

function proxy(req, res) {
  if (!API_URL) return json(res, 503, { ok: false, code: "API_NOT_CONFIGURED" });
  let upstream;
  try { upstream = new URL(API_URL + req.url.replace(/^\/v1/, "")); }
  catch (e) { return json(res, 502, { ok: false, code: "BAD_GATEWAY" }); }
  const headers = Object.assign({}, req.headers, { host: upstream.host });
  delete headers["x-rs-device-token"]; /* the backend never sees our attestation header */
  delete headers["x-rs-app-id"];
  const lib = upstream.protocol === "https:" ? https : http;
  const fwd = lib.request({
    hostname: upstream.hostname,
    port: upstream.port || (upstream.protocol === "https:" ? 443 : 80),
    path: upstream.pathname + upstream.search,
    method: req.method,
    headers: headers,
    timeout: 10000,
  }, (r) => {
    /* we already set our own allow-origin; two of them is a hard browser failure */
    const out = Object.assign({}, r.headers);
    for (const h of ["access-control-allow-origin", "access-control-allow-credentials",
      "access-control-allow-methods", "access-control-allow-headers"]) delete out[h];
    res.writeHead(r.statusCode || 502, out);
    r.pipe(res);
  });
  fwd.on("timeout", () => { fwd.destroy(); json(res, 504, { ok: false, code: "API_TIMEOUT" }); });
  fwd.on("error", () => json(res, 502, { ok: false, code: "BAD_GATEWAY" }));
  req.on("error", () => fwd.destroy());
  req.pipe(fwd);
}

async function handler(req, res) {
  const url = (req.url || "/").split("?")[0];
  appCors(req, res);

  if (req.method === "OPTIONS" && (OTA_PATHS.has(url) || url.startsWith("/v1/"))) {
    res.writeHead(204, {
      "access-control-allow-methods": "GET, POST, PATCH, PUT, DELETE, OPTIONS",
      "access-control-allow-headers": "authorization, content-type, x-rs-app-id, x-rs-device-token",
      "access-control-max-age": "600",
      "content-length": "0",
    });
    return res.end();
  }
  if (url === "/healthz" || url === "/health") {
    return json(res, 200, { ok: true, service: "mobile", kind: "app-api", api: await apiHealth() });
  }
  if (url === "/" || url === "/index.html") return json(res, 403, { ok: false, code: "NOT_A_WEBSITE" });

  if (url === "/v1/mobile/update" || url === "/v1/mobile/bundle") {
    const m = bundleMeta();
    if (!m) return json(res, 503, { ok: false, code: "BUNDLE_MISSING" });
    if (url === "/v1/mobile/update") {
      return json(res, 200, { ok: true, versionCode: m.versionCode, versionName: m.versionName, sha256: m.sha256, bytes: m.bytes });
    }
    res.writeHead(200, {
      "content-type": "text/html; charset=utf-8",
      "cache-control": "no-store",
      "x-content-type-options": "nosniff",
      "x-rs-sha256": m.sha256,
      "x-rs-version-code": String(m.versionCode),
    });
    return res.end(m.buf);
  }

  if (url === "/v1/mobile/enroll") {
    if (req.method !== "POST") return json(res, 405, { ok: false, code: "METHOD_NOT_ALLOWED" });
    let body;
    try { body = await readJsonBody(req); }
    catch (e) { return json(res, 400, { ok: false, code: String(e.message || "BAD_JSON") }); }
    const deviceId = String(body.deviceId || "").trim();
    if (!/^[A-Za-z0-9_-]{16,64}$/.test(deviceId)) return json(res, 400, { ok: false, code: "BAD_DEVICE_ID" });
    const appId = String(body.appId || APP_ID).trim();
    if (appId !== APP_ID) return json(res, 403, { ok: false, code: "APP_UNPROVEN" });
    if (!enrollAllowed(deviceId, Date.now())) return json(res, 429, { ok: false, code: "ENROLL_THROTTLED" });
    const t = issueDeviceToken(deviceId);
    return json(res, 200, { ok: true, token: t.token, tokenType: "rs-device", expiresAt: t.expiresAt, key: KEY_SOURCE });
  }

  /* everything below needs a valid device token */
  const proof = deviceToken(req);
  if (!proof.ok) return json(res, proof.status, { ok: false, code: proof.code });

  if (url === "/v1/config") {
    /* Runtime config the backend/ops can change WITHOUT shipping anything. Add flags here. */
    return json(res, 200, { platform: "mobile", surface: "mobile", flags: {} });
  }
  if (url.startsWith("/v1/")) return proxy(req, res);
  return json(res, 404, { ok: false, code: "NOT_FOUND" });
}

if (require.main === module) {
  const port = Number(process.env.PORT || 3000);
  http.createServer((req, res) => {
    handler(req, res).catch((e) => { console.error("[mobile] handler error", e); json(res, 500, { ok: false, code: "INTERNAL" }); });
  }).listen(port, "0.0.0.0", () => {
    process.stderr.write("mobile app-api on :" + port + " (backend proxy: " + (API_URL || "DISABLED") + ")\n");
  });
}

module.exports = { handler, issueDeviceToken, deviceToken, APP_ID, TOKEN_TTL_MS };
```

**What each part is for (so you can modify safely):**

| Part | Purpose | May I change it? |
|---|---|---|
| `/v1/mobile/update`, `/v1/mobile/bundle` | the OTA lever. Public on purpose | **No** |
| `appCors` + `OPTIONS` handler | the WebView origin is `https://localhost`, the server is elsewhere ⇒ cross-origin. Without CORS the boot page can never fetch (Pitfall P2) | **No** |
| `/v1/mobile/enroll` + device token | attestation: "this request came from a client we enrolled" | Keep. Tune TTL/interval via env |
| `/v1/config` | runtime config returned to the GUI (feature flags, maps keys that are public by design, kill switches) | **Yes — add your flags** |
| `proxy()` | forwards `/v1/*` to the backend, strips `/v1`, hides device headers, drops duplicate CORS headers | Keep the behaviour |
| `bundleMeta()` | hashes the file (cached by mtime). **No fallback to the boot page** (it would loop) | **No** |

### 8.7 Client API bootstrap (put this in the UI; the sample UI below includes it)

The GUI must: use `window.__RS_PUBLIC_ORIGIN + "/v1"` as the API base; when `window.__RS_SURFACE === "mobile"`, enrol once, send `x-rs-device-token` on every request, and on a `401 DEVICE_TOKEN_*` re-enrol once and retry once. Send the **user's** session as `Authorization: Bearer …` (that is real auth; the device token is not).

### 8.8 `web/build.js` and `web/src/index.html` — minimal reference UI

`web/build.js` (replace its body with your real bundler, **keep the output contract**: one file `web/dist/index.html`):

```js
#!/usr/bin/env node
/* Minimal UI "build": turns web/src/ into ONE self-contained file web/dist/index.html.
   For a real app, replace the body of this file with your own bundler step, but the
   OUTPUT CONTRACT must stay: exactly one file, web/dist/index.html, no external assets
   that the page needs in order to paint. */
"use strict";
const fs = require("node:fs");
const path = require("node:path");

const out = path.join(__dirname, "dist");
fs.mkdirSync(out, { recursive: true });
fs.copyFileSync(path.join(__dirname, "src", "index.html"), path.join(out, "index.html"));
console.log("web: built web/dist/index.html");
```

`web/src/index.html` (the `#root` element is the "did the app mount" signal used by tests — every UI must have it):

```html
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>My App</title>
<style>
  :root { --bg:#fff; --ink:#0a0a0a; }
  @media (prefers-color-scheme: dark) { :root { --bg:#0a0a0a; --ink:#f2f2f2; } }
  html, body { margin:0; background:var(--bg); color:var(--ink); font:16px/1.5 system-ui, sans-serif; }
  #root { padding:24px; padding-top:calc(24px + env(safe-area-inset-top, 0px)); }
</style>
</head>
<body>
<div id="root"></div>
<script>
/* ---- API client: the ONLY place the UI talks to the backend ---- */
const API = {
  base: window.__RS_PUBLIC_ORIGIN
    ? String(window.__RS_PUBLIC_ORIGIN).replace(/\/$/, "") + "/v1"
    : "/v1",
  _tok: "",
  _tokExp: 0,
  deviceId() {
    let id = localStorage.getItem("app.device");
    if (!id) {
      id = "d" + String(crypto.randomUUID()).replace(/-/g, "").slice(0, 31);
      localStorage.setItem("app.device", id);
    }
    return id;
  },
  async enroll() {
    try {
      const res = await fetch(this.base + "/mobile/enroll", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ deviceId: this.deviceId(), appId: window.__RS_APP_ID })
      });
      if (!res.ok) return null;
      const meta = await res.json();
      this._tok = meta.token;
      this._tokExp = Number(meta.expiresAt) || 0;
      return meta;
    } catch (e) { return null; }
  },
  async deviceToken() {
    if (this._tok && Date.now() < this._tokExp - 5 * 60 * 1000) return this._tok;
    const got = await this.enroll();
    return got ? this._tok : "";
  },
  async request(method, path, body, retried) {
    const headers = { "content-type": "application/json" };
    const onDevice = window.__RS_SURFACE === "mobile";
    if (onDevice) {
      const t = await this.deviceToken();
      if (t) headers["x-rs-device-token"] = t;
    }
    const res = await fetch(this.base + path, {
      method,
      headers,
      body: body != null ? JSON.stringify(body) : undefined
    });
    let payload = null;
    try { payload = await res.json(); } catch (e) { /* non-JSON */ }
    if (!res.ok) {
      const code = (payload && payload.code) || "";
      if (onDevice && res.status === 401 && code.indexOf("DEVICE_TOKEN") === 0 && !retried) {
        this._tok = "";
        await this.enroll();
        return this.request(method, path, body, true);
      }
      throw Object.assign(new Error(code || String(res.status)), { status: res.status, payload: payload });
    }
    return payload;
  }
};

/* ---- sample screen ---- */
const root = document.getElementById("root");
root.innerHTML = "<h1>My App</h1><p id='cfg'>loading config…</p>";
API.request("GET", "/config").then(
  function (c) { document.getElementById("cfg").textContent = "config: " + JSON.stringify(c); },
  function (e) { document.getElementById("cfg").textContent = "config unavailable (" + e.message + ")"; }
);
</script>
</body>
</html>
```

### 8.9 Android scripts

`mobile/scripts/prepare-android.sh` — ONE preparation shared by debug and release builds (so they can never diverge):

```bash
#!/usr/bin/env bash
# Shared Android preparation for BOTH installer variants (debug + release).
# Every native patch lives HERE so the two variants can never diverge.
# RS_PREP_DRY=1 prints the ordered steps instead of running them (used by tests).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"

step () {
  echo "prep: $1"
  [ "${RS_PREP_DRY:-0}" = "1" ] && return 0
  shift
  "$@"
}

if [ "${RS_PREP_DRY:-0}" != "1" ] && [ -z "${ANDROID_HOME:-}${ANDROID_SDK_ROOT:-}" ]; then
  echo "FAIL: ANDROID_HOME or ANDROID_SDK_ROOT is required" >&2
  exit 1
fi

# Order matters. build FIRST (cap sync copies mobile/www into the native project).
step "mobile build (boot page + OTA artifact + capacitor.config.json)" npm run build:mobile
step "cap add android (first time only)" bash -c 'cd mobile && [ -d android ] || npx cap add android'
step "cap sync android" bash -c 'cd mobile && npx cap sync android'
step "android manifest: permissions + no app-data backup" bash mobile/scripts/apply-android-manifest.sh
step "versionName/versionCode from brand.json" bash mobile/scripts/apply-android-version.sh

[ "${RS_PREP_DRY:-0}" = "1" ] || echo "prep: done"
```

`mobile/scripts/apply-android-manifest.sh`:

```bash
#!/usr/bin/env bash
# Adds the permissions this app needs and REFUSES app-data backup.
# Edit PERMS for your app. Missing manifest is not an error (fresh checkout has no android/ yet).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
MANIFEST="${1:-$ROOT/mobile/android/app/src/main/AndroidManifest.xml}"
[ -f "$MANIFEST" ] || { echo "apply-android-manifest: no manifest yet ($MANIFEST)"; exit 0; }

# ---- EDIT THIS LIST PER APP (INTERNET is already added by Capacitor's template) ----
PERMS=(
  # android.permission.ACCESS_FINE_LOCATION
  # android.permission.CAMERA
  # android.permission.POST_NOTIFICATIONS
)
for perm in "${PERMS[@]:-}"; do
  [ -z "$perm" ] && continue
  grep -q "$perm" "$MANIFEST" || sed -i "s|</manifest>|    <uses-permission android:name=\"$perm\" />\n</manifest>|" "$MANIFEST"
done

# The WebView data dir holds the session token and the cached UI. Cloud backup would copy it.
if grep -q "android:allowBackup" "$MANIFEST"; then
  sed -i 's/android:allowBackup="[^"]*"/android:allowBackup="false"/' "$MANIFEST"
else
  sed -i 's|<application |<application android:allowBackup="false" |' "$MANIFEST"
fi
grep -q 'android:allowBackup="false"' "$MANIFEST" || { echo "FAIL: could not set allowBackup=false" >&2; exit 1; }
echo "apply-android-manifest: ok ($MANIFEST)"
```

`mobile/scripts/apply-android-version.sh`:

```bash
#!/usr/bin/env bash
# versionName / versionCode come from brand.json ONLY.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
BRAND="$ROOT/brand.json"
GRADLE="${1:-$ROOT/mobile/android/app/build.gradle}"
NAME="$(node -e 'console.log(require(process.argv[1]).version.name)' "$BRAND")"
CODE="$(node -e 'console.log(require(process.argv[1]).version.code)' "$BRAND")"
[ -n "$NAME" ] && [ -n "$CODE" ]
[ -f "$GRADLE" ] || { echo "apply-android-version: no gradle yet ($GRADLE)"; exit 0; }
python3 - "$GRADLE" "$CODE" "$NAME" <<'PY'
import re, sys
path, code, name = sys.argv[1], sys.argv[2], sys.argv[3]
text = open(path, encoding="utf-8").read()
t2 = re.sub(r"versionCode\s+\d+", "versionCode " + code, text, count=1)
t2 = re.sub(r'versionName\s+"[^"]*"', 'versionName "' + name + '"', t2, count=1)
if t2 == text and "versionCode" not in text:
    sys.exit("FAIL: gradle has no versionCode to rewrite")
open(path, "w", encoding="utf-8").write(t2)
print("android versionCode=" + code + " versionName=" + name)
PY
```

`mobile/scripts/make-apk.sh`:

```bash
#!/usr/bin/env bash
# Debug APK (testers / CI). Requires Node 20+, Java 17+, Android SDK.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"
bash mobile/scripts/prepare-android.sh
[ "${RS_PREP_DRY:-0}" = "1" ] && { echo "gradle: assembleDebug"; exit 0; }
cd mobile/android
chmod +x gradlew
./gradlew --no-daemon assembleDebug
APK="$(find app/build/outputs/apk/debug -name '*.apk' | head -1)"
[ -n "$APK" ] && [ -f "$APK" ]
echo "APK: $ROOT/mobile/android/$APK"
```

**Optional extras the original repo has (copy from it only if the owner wants them):**
adaptive icons from the brand (`apply-android-icons.sh`), dark-mode splash (`apply-android-night-splash.js`), status-bar colours (`apply-android-system-bars.js`), signed release builds (`make-release.sh` + `apply-release-signing.py`).
Base URL: `https://raw.githubusercontent.com/Ahmed-Sleem/ride-share/main/apps/mobile/scripts/<file>`.
If you add one, add its line to `prepare-android.sh` (after `cap sync`) so both variants get it.

### 8.10 `mobile/Dockerfile` (the "mobile" service image; build context = repo root)

```dockerfile
# The "mobile" service (OTA + app API). Build context = repository ROOT.
FROM node:20-alpine AS build
WORKDIR /app
COPY package*.json ./
RUN npm install --no-audit --no-fund
COPY . .
RUN npm run build:mobile

FROM node:20-alpine
RUN apk add --no-cache curl
WORKDIR /app
# server.js has ZERO npm dependencies, so no node_modules at runtime.
COPY --from=build /app/mobile/dist ./mobile/dist
COPY --from=build /app/mobile/server.js ./mobile/server.js
USER node
ENV NODE_ENV=production PORT=3000
EXPOSE 3000
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD curl -fsS "http://localhost:${PORT}/healthz" || exit 1
CMD ["node", "mobile/server.js"]
```

Why it builds the UI inside the image: **the deploy itself produces the new GUI**. Push → host rebuilds the image → `npm run build:mobile` regenerates `mobile/dist/www/index.html` → new SHA → phones update at next launch.

### 8.11 `.gitignore`, `.env.example`

```text
node_modules/
web/dist/
mobile/www/
mobile/dist/
mobile/android/
.env
.env.*
!.env.example
*.jks
*.keystore
*.apk
```

```text
# NAMES ONLY - never commit values.
# --- mobile service (Railway / any host) ---
PORT=3000
MOBILE_APP_ID=com.example.myapp
MOBILE_DEVICE_TOKEN_KEY=          # >= 32 random chars; same value on every instance
API_INTERNAL_URL=                 # e.g. http://backend.railway.internal:3000 (empty = no backend)
# --- build time (also set as a GitHub Actions *variable*) ---
MOBILE_PUBLIC_ORIGIN=             # https://<the mobile service public domain>
```

### 8.12 `.github/workflows/ci.yml`

```yaml
name: CI
on:
  pull_request:
  push:
    branches: [main]

concurrency:
  group: ci-${{ github.ref }}
  cancel-in-progress: true

jobs:
  test:
    name: Build + server/build tests
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: 22 }
      - run: npm install --no-audit --no-fund
      - run: npm run build:mobile
      - run: npm test

  boot:
    name: Boot the installer's first screen (live, update, cached, offline)
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: 22 }
      - uses: actions/setup-python@v5
        with: { python-version: "3.12" }
      - run: npm install --no-audit --no-fund
      - run: pip install playwright && playwright install --with-deps chromium
      - run: npm run test:boot

  apk:
    name: Android installer (debug)
    needs: [test, boot]
    runs-on: ubuntu-latest
    permissions:
      contents: write          # only needed for the release-publish step
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: 22 }
      - uses: actions/setup-java@v4
        with: { distribution: temurin, java-version: "21" }
      - uses: android-actions/setup-android@v3
      - run: npm install --no-audit --no-fund
      - name: Build the debug APK
        env:
          MOBILE_PUBLIC_ORIGIN: ${{ vars.MOBILE_PUBLIC_ORIGIN }}   # GitHub -> Settings -> Variables
        run: bash mobile/scripts/make-apk.sh
      - uses: actions/upload-artifact@v4
        with:
          name: installer-debug-apk
          path: mobile/android/app/build/outputs/apk/debug/*.apk
          if-no-files-found: error
      # OPTIONAL: a public, stable download URL (an artifact needs a GitHub login to fetch)
      - name: Publish the APK to a rolling release
        if: github.event_name == 'push' && github.ref == 'refs/heads/main'
        env:
          GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}
        run: |
          set -euo pipefail
          APK="$(ls mobile/android/app/build/outputs/apk/debug/*.apk | head -1)"
          cp "$APK" app.apk
          TAG=android-debug
          if gh release view "$TAG" >/dev/null 2>&1; then
            gh release edit "$TAG" --notes "Rebuilt from ${{ github.sha }}. The UI updates over the air; this file only changes when the native shell does."
          else
            gh release create "$TAG" --target "${{ github.sha }}" --prerelease --title "Android debug build" --notes "Rolling debug installer."
          fi
          gh release upload "$TAG" app.apk --clobber
```

---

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

## 12. TESTS (mandatory)

### 12.1 What each test file guarantees

| File | Guarantees |
|---|---|
| `mobile/tests/server.test.js` (12 tests) | healthz public; root is JSON 403; **advertised sha == sha of the bytes served**; update+bundle need no credential; **changing the file changes the sha**; CORS only for the app origin (look-alike hosts refused); preflight answered; personal routes need a token; enrol→token works; tampered token refused; enrol throttled + wrong app id refused; no backend ⇒ 503 not crash |
| `mobile/tests/build.test.js` (5 tests) | APK carries the boot page (not the app); both artifacts have an **assigned** origin tag; the bundle can paint offline; `capacitor.config.json` is local-first with no `server.url`; origin rules (https only, no path, localhost allowed) |
| `mobile/tests/boot_harness.py` | the 6 real-screen behaviours: LIVE, SHA, UPDATE, CACHED, **CORRUPT (tampered download is never run)**, FRESH-OFFLINE |

Files to create: `mobile/tests/server.test.js`, `build.test.js`, `boot_harness.py` — contents below.

#### `mobile/tests/server.test.js`

```js
"use strict";
/* Contract tests for mobile/server.js. They use a PRIVATE bundle dir so they never race the builder. */
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const http = require("node:http");
const crypto = require("node:crypto");

const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "ota-"));
fs.mkdirSync(path.join(tmp, "www"));
const BUNDLE = "<!doctype html><html><head></head><body><div id='root'></div>" + "x".repeat(600) + "</body></html>";
fs.writeFileSync(path.join(tmp, "www", "index.html"), BUNDLE);
fs.writeFileSync(path.join(tmp, "meta.json"), JSON.stringify({ versionCode: 7, versionName: "1.2.3" }));
process.env.MOBILE_BUNDLE_DIR = path.join(tmp, "www");
process.env.MOBILE_APP_ID = "com.example.myapp";
process.env.MOBILE_ENROLL_INTERVAL_MS = "60000";
const { handler } = require("../server.js");

function call(method, url, headers, body) {
  return new Promise((resolve, reject) => {
    const srv = http.createServer((req, res) => { handler(req, res).catch(reject); });
    srv.listen(0, "127.0.0.1", () => {
      const req = http.request({ hostname: "127.0.0.1", port: srv.address().port, path: url, method, headers: headers || {} }, (r) => {
        const chunks = [];
        r.on("data", (c) => chunks.push(c));
        r.on("end", () => { srv.close(); resolve({ status: r.statusCode, headers: r.headers, body: Buffer.concat(chunks).toString("utf8") }); });
      });
      req.on("error", (e) => { srv.close(); reject(e); });
      if (body) req.write(body);
      req.end();
    });
  });
}
const dev = () => "d" + crypto.randomBytes(12).toString("hex");

test("healthz is public", async () => {
  const r = await call("GET", "/healthz");
  assert.equal(r.status, 200);
  assert.equal(JSON.parse(r.body).kind, "app-api");
});

test("root is not a website", async () => {
  const r = await call("GET", "/");
  assert.equal(r.status, 403);
});

test("update advertises the sha256 of the exact bytes the bundle route serves", async () => {
  const u = JSON.parse((await call("GET", "/v1/mobile/update")).body);
  assert.equal(u.ok, true);
  assert.equal(u.versionCode, 7);
  const b = await call("GET", "/v1/mobile/bundle");
  assert.equal(b.status, 200);
  assert.equal(crypto.createHash("sha256").update(b.body).digest("hex"), u.sha256);
  assert.equal(b.body, BUNDLE);
});

test("update and bundle need NO credential (an updater cannot hold one)", async () => {
  assert.equal((await call("GET", "/v1/mobile/update")).status, 200);
  assert.equal((await call("GET", "/v1/mobile/bundle")).status, 200);
});

test("changing the bundle file changes the advertised sha256 (this is the OTA lever)", async () => {
  const before = JSON.parse((await call("GET", "/v1/mobile/update")).body).sha256;
  await new Promise((r) => setTimeout(r, 20));
  fs.writeFileSync(path.join(tmp, "www", "index.html"), BUNDLE.replace("</body>", "<!--v2--></body>"));
  const after = JSON.parse((await call("GET", "/v1/mobile/update")).body).sha256;
  assert.notEqual(before, after);
  fs.writeFileSync(path.join(tmp, "www", "index.html"), BUNDLE);
});

test("the app origin gets CORS on OTA reads; strangers do not", async () => {
  const ok = await call("GET", "/v1/mobile/update", { origin: "https://localhost" });
  assert.equal(ok.headers["access-control-allow-origin"], "https://localhost");
  const port = await call("GET", "/v1/mobile/update", { origin: "http://localhost:8080" });
  assert.equal(port.headers["access-control-allow-origin"], "http://localhost:8080");
  const evil = await call("GET", "/v1/mobile/update", { origin: "https://evil.example" });
  assert.equal(evil.headers["access-control-allow-origin"], undefined);
  const lookalike = await call("GET", "/v1/mobile/update", { origin: "https://localhost.evil.example" });
  assert.equal(lookalike.headers["access-control-allow-origin"], undefined);
});

test("preflight is answered before any proof is asked for", async () => {
  const r = await call("OPTIONS", "/v1/anything", { origin: "https://localhost", "access-control-request-headers": "x-rs-device-token" });
  assert.equal(r.status, 204);
  assert.match(r.headers["access-control-allow-headers"], /x-rs-device-token/);
});

test("a personal route with no token is refused and says why", async () => {
  const r = await call("GET", "/v1/config");
  assert.equal(r.status, 401);
  assert.equal(JSON.parse(r.body).code, "DEVICE_TOKEN_MISSING");
});

test("enrol -> token opens the personal routes", async () => {
  const e = await call("POST", "/v1/mobile/enroll", { "content-type": "application/json" },
    JSON.stringify({ deviceId: dev(), appId: "com.example.myapp" }));
  assert.equal(e.status, 200);
  const { token } = JSON.parse(e.body);
  const c = await call("GET", "/v1/config", { "x-rs-device-token": token });
  assert.equal(c.status, 200);
});

test("a tampered token is refused", async () => {
  const e = await call("POST", "/v1/mobile/enroll", { "content-type": "application/json" },
    JSON.stringify({ deviceId: dev(), appId: "com.example.myapp" }));
  const { token } = JSON.parse(e.body);
  const bad = token.slice(0, -1) + (token.endsWith("0") ? "1" : "0");
  const c = await call("GET", "/v1/config", { "x-rs-device-token": bad });
  assert.equal(c.status, 401);
  assert.equal(JSON.parse(c.body).code, "DEVICE_TOKEN_INVALID");
});

test("a device cannot enrol in a loop, and a wrong app id is refused", async () => {
  const id = dev();
  const body = JSON.stringify({ deviceId: id, appId: "com.example.myapp" });
  const h = { "content-type": "application/json" };
  assert.equal((await call("POST", "/v1/mobile/enroll", h, body)).status, 200);
  assert.equal((await call("POST", "/v1/mobile/enroll", h, body)).status, 429);
  const wrong = await call("POST", "/v1/mobile/enroll", h, JSON.stringify({ deviceId: dev(), appId: "other.app" }));
  assert.equal(wrong.status, 403);
});

test("with no backend configured, proxied routes answer 503, never crash", async () => {
  const e = await call("POST", "/v1/mobile/enroll", { "content-type": "application/json" },
    JSON.stringify({ deviceId: dev(), appId: "com.example.myapp" }));
  const { token } = JSON.parse(e.body);
  const r = await call("GET", "/v1/things", { "x-rs-device-token": token });
  assert.equal(r.status, 503);
  assert.equal(JSON.parse(r.body).code, "API_NOT_CONFIGURED");
});
```

#### `mobile/tests/build.test.js`

```js
"use strict";
/* Guards for mobile/scripts/build.js. Run AFTER `npm run build:mobile`. */
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { normalise } = require("../scripts/resolve-origin.js");

const MOBILE = path.join(__dirname, "..");
const read = (p) => fs.readFileSync(path.join(MOBILE, p), "utf8");

test("the APK carries the BOOT page, not the app", () => {
  const boot = read("www/index.html");
  assert.ok(boot.includes("/v1/mobile/update") && boot.includes("/v1/mobile/bundle"), "boot page must reach the OTA routes");
  assert.ok(!boot.includes('id="root"') || boot.includes('id="splash"'), "www/index.html must be the splash page");
  assert.ok(boot.includes('id="splash"'), "boot page must have the splash element");
  assert.notEqual(boot, read("dist/www/index.html"), "www/ and dist/www/ must differ");
});

test("both artifacts carry the mobile tag with an ASSIGNED origin", () => {
  for (const f of ["www/index.html", "dist/www/index.html"]) {
    assert.match(read(f), /window\.__RS_PUBLIC_ORIGIN\s*=\s*"https?:\/\/[^"]+"/, f);
    assert.match(read(f), /window\.__RS_APP_ID\s*=\s*"[^"]+"/, f);
  }
  assert.match(read("dist/www/index.html"), /window\.__RS_SURFACE\s*=\s*"mobile"/);
});

test("the OTA bundle can paint with no network", () => {
  const app = read("dist/www/index.html");
  for (const re of [/url\(\s*["']?https?:\/\//i, /<link[^>]+rel=["']?stylesheet["']?[^>]+href=["']?https?:/i, /<script[^>]+src=["']?https?:/i]) {
    assert.ok(!re.test(app), String(re));
  }
});

test("capacitor.config.json is local-first (no server.url) and allows the origin", () => {
  const cfg = JSON.parse(read("capacitor.config.json"));
  assert.equal(cfg.webDir, "www");
  assert.equal(cfg.server.url, undefined, "server.url would make offline show Android's error page");
  assert.equal(cfg.server.cleartext, false);
  assert.ok(cfg.server.allowNavigation.length >= 1);
});

test("origin rules: https only, no path, localhost may be http", () => {
  assert.equal(normalise("my-host.example.com"), "https://my-host.example.com");
  assert.equal(normalise("HTTPS://Host.Test"), "https://host.test");
  assert.equal(normalise("http://localhost:3000"), "http://localhost:3000");
  assert.throws(() => normalise("http://example.com"));
  assert.throws(() => normalise("https://example.com/api"));
  assert.equal(normalise(""), "");
});
```

#### `mobile/tests/boot_harness.py`

```python
#!/usr/bin/env python3
"""Boot harness: reads a SCREEN, not a file. Proves the 5 behaviours that matter:
  1 LIVE      first launch with network   -> the app mounts (#root has children)
  2 UPDATE    server UI changed           -> next launch downloads + mounts the NEW ui
  3 CACHED    server down, UI cached      -> the cached app still mounts
  4 FRESH-OFF server down, nothing cached -> the offline card is shown (with a reason)
  5 SHA       the cached sha equals what the server advertised
  6 CORRUPT   server serves bytes that do not match the advertised sha -> they are NEVER run
Requires: pip install playwright && playwright install chromium ; node 20+.
Run from the repo root:  python3 mobile/tests/boot_harness.py
"""
import http.server, json, os, shutil, socket, subprocess, sys, threading, time, urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
MOBILE = ROOT / "mobile"
MOUNT = "#root"        # the element every app UI must contain (the "did it mount" signal)

def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p

def fail(msg):
    print("boot: FAIL - " + msg); sys.exit(1)

api_port, page_port = free_port(), free_port()
origin = f"http://localhost:{api_port}"

# build with the harness origin baked in (http://localhost is the one allowed http origin)
env = dict(os.environ, MOBILE_PUBLIC_ORIGIN=origin)
r = subprocess.run(["npm", "run", "build:mobile"], cwd=ROOT, env=env, capture_output=True, text=True)
if r.returncode: fail("build failed:\n" + r.stdout + r.stderr)

# serve mobile/www (the boot page = what the APK carries) on http://localhost:<page_port>
class Quiet(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k): super().__init__(*a, directory=str(MOBILE / "www"), **k)
    def log_message(self, *a): pass
page_srv = http.server.ThreadingHTTPServer(("127.0.0.1", page_port), Quiet)
threading.Thread(target=page_srv.serve_forever, daemon=True).start()

def start_server():
    p = subprocess.Popen(["node", "mobile/server.js"], cwd=ROOT,
                         env=dict(os.environ, PORT=str(api_port)), stderr=subprocess.DEVNULL)
    for _ in range(50):
        try: urllib.request.urlopen(origin + "/healthz", timeout=0.5); return p
        except Exception: time.sleep(0.1)
    p.kill(); fail("mobile server did not start")

def advertised():
    return json.load(urllib.request.urlopen(origin + "/v1/mobile/update"))

def state(page):
    """app | offline | pending"""
    return page.evaluate("""(sel) => {
      const off = document.getElementById('offline');
      if (off && getComputedStyle(off).display !== 'none') return 'offline';
      const root = document.querySelector(sel);
      return root && root.children.length ? 'app' : 'pending';
    }""", MOUNT)

def wait_state(page, want, secs=15):
    end = time.time() + secs; s = None
    while time.time() < end:
        s = state(page)
        if s == want: return
        time.sleep(0.2)
    fail(f"expected '{want}' but the screen is '{s}'")

URL = f"http://localhost:{page_port}/index.html"
server = start_server()
dist = MOBILE / "dist" / "www" / "index.html"
original = dist.read_text()
try:
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context()           # ONE context = one "installed phone" (shared storage)
        page = ctx.new_page()

        page.goto(URL); wait_state(page, "app")
        print("boot: 1 LIVE        ok - the app mounted")

        sha1 = advertised()["sha256"]
        cached = page.evaluate("localStorage.getItem('rs.ota.sha.v1')")
        if cached != sha1: fail(f"5 SHA cached {cached} != advertised {sha1}")
        print("boot: 5 SHA         ok - cached fingerprint equals the advertised one")

        # ship a new UI: change the file the server serves (what a deploy does)
        dist.write_text(original.replace("<title>My App</title>", "<title>My App v2</title>"))
        time.sleep(0.05)
        page.goto(URL); wait_state(page, "app")
        sha2 = advertised()["sha256"]
        if sha2 == sha1: fail("server sha did not change after the UI changed")
        if page.title() != "My App v2": fail("2 UPDATE the phone is still showing the OLD ui: " + page.title())
        if page.evaluate("localStorage.getItem('rs.ota.sha.v1')") != sha2: fail("2 UPDATE new sha was not cached")
        print("boot: 2 UPDATE      ok - the new UI arrived on the next launch, no reinstall")

        server.kill(); server.wait()
        page.goto(URL); wait_state(page, "app")
        if page.title() != "My App v2": fail("3 CACHED wrong cached UI")
        print("boot: 3 CACHED      ok - server down, the cached UI still runs")

        # 6 CORRUPT: a tampering front on a new port; /bundle gets one extra marker, /update untouched
        tamper_port = free_port()
        class Tamper(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a): pass
            def do_OPTIONS(self):
                self.send_response(204)
                self.send_header("access-control-allow-origin", self.headers.get("origin", "*"))
                self.send_header("access-control-allow-headers", "x-rs-app-id")
                self.end_headers()
            def do_GET(self):
                body = urllib.request.urlopen(origin + self.path).read()
                if self.path.startswith("/v1/mobile/bundle"):
                    body = body.replace(b"</body>", b"<!--TAMPERED--></body>")
                self.send_response(200)
                self.send_header("content-type", "application/json" if "update" in self.path else "text/html; charset=utf-8")
                self.send_header("access-control-allow-origin", self.headers.get("origin", "*"))
                self.end_headers(); self.wfile.write(body)
        server = start_server()   # bring the real server back on api_port
        tsrv = http.server.ThreadingHTTPServer(("127.0.0.1", tamper_port), Tamper)
        threading.Thread(target=tsrv.serve_forever, daemon=True).start()
        # a boot page baked to the tampering front
        tboot = (MOBILE / "www" / "index.html").read_text().replace(origin, f"http://localhost:{tamper_port}")
        (MOBILE / "www" / "tampered.html").write_text(tboot)
        # new UI on the server so the phone WANTS to update (otherwise it just runs its cache)
        dist.write_text(original.replace("<title>My App</title>", "<title>My App v3</title>"))
        time.sleep(0.05)
        tp = ctx.new_page()   # same storage as the "phone": cache holds v2
        tp.goto(f"http://localhost:{page_port}/tampered.html"); wait_state(tp, "app")
        if "TAMPERED" in tp.content(): fail("6 CORRUPT tampered bytes were RUN")
        if tp.title() != "My App v2": fail("6 CORRUPT expected the cached v2, got " + tp.title())
        print("boot: 6 CORRUPT     ok - tampered download refused, cached UI kept")
        tsrv.shutdown()
        server.kill(); server.wait()

        fresh = browser.new_context().new_page()   # empty storage = a first install
        fresh.goto(URL); wait_state(fresh, "offline")
        why = fresh.evaluate("document.getElementById('why').textContent")
        if not why.strip(): fail("4 FRESH-OFF the offline card gave no reason")
        print("boot: 4 FRESH-OFF   ok - offline card shown with a reason: " + why)
        browser.close()
    print("boot: ALL PASS")
finally:
    dist.write_text(original)
    if server.poll() is None: server.kill()
    page_srv.shutdown()
```

### 12.2 Why the boot harness serves the page from `http://localhost:<port>`
Chromium exposes `crypto.subtle` (needed for the SHA check) only in secure contexts, and `http://localhost` counts as one. The server's CORS rule also allows `http://localhost:<port>`. So the harness exercises the real boot path **including CORS**, with no certificates.

### 12.3 Break-it-on-purpose table (do each once, then restore; all 8 were run on the reference and behaved as written)

| # | Mutation | Command to run | Must fail with |
|---|---|---|---|
| 1 | In `mobile/scripts/build.js`, change `fs.writeFileSync(path.join(www, "index.html"), boot);` to write `appHtml` instead of `boot` | `npm run build:mobile && node --test mobile/tests/build.test.js` | `the APK carries the BOOT page, not the app` (+ 2 more) |
| 2 | In `build.js`, disable the **first** `if (!TAG_ASSIGNED.test(appHtml)) {` block (the injection) | `npm run build:mobile` | prints `FAIL: the OTA bundle has no mobile tag` |
| 3 | Add `<script src="https://cdn.example.com/x.js"></script>` inside `web/src/index.html` | `npm run build:mobile` | prints `FAIL: the OTA bundle reaches a third-party origin` |
| 4 | In `server.js`, comment out the line `appCors(req, res);` | `npm test` | `the app origin gets CORS on OTA reads; strangers do not` |
| 5 | In `server.js`, make `/v1/mobile/update` and `/bundle` call `deviceToken(req)` and refuse without one | `npm test` | `update advertises…`, `update and bundle need NO credential…`, `changing the bundle file…` |
| 6 | In `offline.html`, replace the sha comparison `computed.toLowerCase() !== String(meta.sha256).toLowerCase()` with `false` | `npm run test:boot` | `boot: FAIL - 6 CORRUPT tampered bytes were RUN` |
| 7 | `MOBILE_PUBLIC_ORIGIN=http://example.com npm run build:mobile` | same | `must be https` |
| 8 | In `offline.html`'s `catch` block, delete the line `if (cached) return mountBundle(cached.html);` | `npm run test:boot` | `boot: FAIL - expected 'app' but the screen is 'offline'` |

After each: restore the file (`git checkout -- <file>`) and re-run the green command.

### 12.4 The corrupt-download test (already inside `boot_harness.py`, scenario 6)
It starts a tiny "tampering" proxy that returns the real `/update` fingerprint but a **modified** `/bundle`. A phone that already has a cached UI must keep the cached one; a phone with nothing cached must show the offline card. The tampered bytes must never run. Without this scenario, a deleted SHA check goes unnoticed (mutation 6).

---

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
