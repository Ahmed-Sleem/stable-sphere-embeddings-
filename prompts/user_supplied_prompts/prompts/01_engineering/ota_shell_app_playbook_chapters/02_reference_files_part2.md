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

