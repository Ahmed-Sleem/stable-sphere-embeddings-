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

