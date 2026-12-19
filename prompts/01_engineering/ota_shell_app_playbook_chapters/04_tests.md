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

