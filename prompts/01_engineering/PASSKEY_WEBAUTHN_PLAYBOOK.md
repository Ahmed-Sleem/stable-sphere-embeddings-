# The Passkey / WebAuthn Playbook

<!-- RELIABILITY-CHUNKING-HEADER -->
> **Mandatory Execution Standard — Reliability & Chunking**
> Always follow the two standalone originals alongside this file: `../00_core/AGENT_FAILURE_AVOIDANCE_PLAYBOOK.md` and `../00_core/chunking mechanism.md`.
> 1. **Checklist first:** turn every explicit and implied requirement into an atomic checklist before acting.
> 2. **Evidence over memory:** never assume, fabricate, or claim a check/read/test passed without real tool proof.
> 3. **Chunked execution (R-D-C-X):** **R**ead relevant rules & inputs for the chunk → **D**o it completely (no stubs) → **C**heck manually & mechanically → **X**ross-check dependencies; advance only after verification passes.
> 4. **Whole-work review & honest receipt:** review the full result end-to-end; report files opened/skipped, commands run, diff scope, and any open gaps before declaring done.
<!-- /RELIABILITY-CHUNKING-HEADER -->

**Passwordless, phishing-resistant sign-in for any web app — built, shipped, and debugged on a real product.**

_Generalized from the Wssalny implementation (Cloudflare Worker + `@simplewebauthn/server` v13 + D1).
Everything here is portable to Node/Express, Next.js, Deno, Bun, or any server that can speak HTTP+JSON.
No secrets, no proprietary keys — this document is all method._

_Companion document: `PWA_NO_APP_STORE_PLAYBOOK.md` (distribution, caching, home-screen install)._

---

## Table of contents

1. [What passkeys prove — and what they don't](#1-what-passkeys-prove)
2. [Prerequisites & ground rules](#2-prerequisites)
3. [The two ceremonies](#3-the-two-ceremonies)
4. [Server recipe with @simplewebauthn/server](#4-server-recipe)
5. [Challenge management (the part everyone gets wrong)](#5-challenge-management)
6. [Data model](#6-data-model)
7. [Anti-enumeration & rate limiting](#7-anti-enumeration--rate-limiting)
8. [Session issuance](#8-session-issuance)
9. [Client-side recipe](#9-client-side-recipe)
10. [Honest UX & error mapping](#10-honest-ux--error-mapping)
11. [iOS / Android / desktop platform notes](#11-platform-notes)
12. [Account lifecycle: recovery, delete, multi-device](#12-account-lifecycle)
13. [Testing without hardware](#13-testing-without-hardware)
14. [Security analysis recap](#14-security-analysis-recap)
15. [Migration lessons: v1 (phone-bound) → v2 (opaque account)](#15-migration-lessons)
16. [Fails & errors encyclopedia](#16-fails--errors-encyclopedia)
17. [Launch checklist](#17-launch-checklist)
18. [Minimal end-to-end skeleton](#18-minimal-end-to-end-skeleton)

---

## 1. What passkeys prove

**Prove:** the person holding the authenticator (this device or the user's cloud-synced keychain) is
the account holder — bound to your **relying-party ID** (your domain). Phishing-resistant: a lookalike
origin cannot mint an assertion your server accepts. No shared secret crosses the wire; nothing to
stuff into a DB breach except public keys.

**Do NOT prove:** *which device*. On iCloud Keychain / Google Password Manager, passkeys sync to every
device on the platform account. So passkeys authenticate the **account**, not the **device**.
Consequences:

- If you need *device binding* (e.g., "only this phone may open the gate"), layer a **per-device keypair**
  underneath — Wssalny does exactly this (Ed25519 device identity + signed pairing ceremony + SAS).
  Passkeys are your account layer; device keys are your device layer. Don't conflate them.
- "Restore on a new phone" / "phone lost" — passkey syncs back via iCloud/Google automatically (good UX).
  Recovery that requires *nothing* beyond the passkey ("log in on a new phone") inherits that trust in the
  platform cloud. Offer a separate recovery path (§12) for "both cloud account AND devices are gone".

**AAL note:** synced passkeys ≈ NIST AAL2. Device-bound (Secure Enclave/TPM/FIDO2 key) can reach AAL3.
Both are phishing-resistant. For consumer family apps, synced is the right default — 80–90% of
installations are Android where Google Password Manager is the passkey store.

---

## 2. Prerequisites

- **HTTPS everywhere** (localhost is exempt for dev). No TLS → no WebAuthn, no exceptions.
- **A registrable domain.** The RP ID must be the origin's effective TLD+1 (or a suffix of it) —
  e.g. `wssalny.com` works for `https://wssalny.com` and `https://app.wssalny.com` if you set RP ID to `wssalny.com`.
- **RP ID is load-bearing forever.** Change your RP ID (e.g., rebrand domains) and **every existing passkey
  becomes useless** — credentials are bound to it at creation. Pick the domain you'll still own in 5 years.
- SimpleWebAuthn v13+ (`@simplewebauthn/server`) or any equivalent library; keep the browser-side tiny
  (no library needed — `navigator.credentials` + base64url helpers).
- Env secrets: `WEBAUTHN_RP_ID`, `WEBAUTHN_RP_NAME`, plus your session-signing secret (e.g. `SESSION_HMAC_SECRET`).
  **.gitignored. Never logged. Never returned in responses.**

---

## 3. The two ceremonies

### 3.1 Registration (create the passkey)

```
POST /v1/auth/v2-register-options { kind }         # or { phone } in legacy designs
  → server: generate challenge (random), build options via generateRegistrationOptions,
    store {challenge, accountId/phone, kind, expires: now+300s}, return (challengeId, options)
client: navigator.credentials.create({ publicKey: toPublicKeyCreationOptions(options) })
  → the user's Face ID / fingerprint / PIN runs; authenticator creates a credential pair
POST /v1/auth/v2-register-verify { challengeId, attestation }
  → server: consume challenge ATOMICALLY (single-use, TTL), verifyRegistrationResponse(...)
  → on success: create account/user row, INSERT passkey row (credential_id, public_key, counter, transports)
  → issue session cookie; return accountId/kind
```

### 3.2 Authentication (unlock with the passkey)

```
POST /v1/auth/v2-login-options { accountId }       # legacy: { phone }
  → server: build allowCredentials from the account's passkeys (EMPTY list if unknown — see §7),
    store challenge, return (challengeId | null, options)
client: navigator.credentials.get({ publicKey: toPublicKeyRequestOptions(options) })
POST /v1/auth/v2-login-verify { challengeId, accountId, assertion }
  → server: consume challenge, look up credential by assertion.id (+ accountId),
    verifyAuthenticationResponse(...), update counter, issue session cookie
```

### 3.3 Challenge facts

- TTL **300 s** (5 min). If the user is slower than that, the ceremony fails honestly with
  `CHALLENGE_INVALID_OR_EXPIRED` and the UI says "that took too long — try again".
- **Single-use, atomic consume.** Never `SELECT then DELETE` as two statements —
  race conditions / replays. Use one statement:
  `DELETE FROM challenges WHERE id=? AND expires_at > ? RETURNING *`
  (or the equivalent `UPDATE … RETURNING` guarded by invite/challenge semantics).

---

## 4. Server recipe

Using `@simplewebauthn/server` v13 — the exact option set that ships in production:

```js
const options = await generateRegistrationOptions({
  rpName,                                // e.g. "Wssalny" (display only)
  rpID,                                  // e.g. "wssalny.com" — MUST match env/WEBAUTHN_RP_ID
  userName: accountId,                   // display name in the authenticator UI — NOT PII
  userID: utf8ToBytes(accountId),        // opaque ≤64 bytes — NOT a phone number in new designs
  attestationType: "none",               // no attestation certs to verify; privacy-positive
  authenticatorSelection: {
    residentKey: "preferred",            // discoverable credential → enables passwordless/usernameless later
    userVerification: "required",        // Face ID / fingerprint / PIN gates the ceremony
  },
});
```

```js
const verification = await verifyRegistrationResponse({
  response: attestation,                 // client-serialized credential
  expectedChallenge: chg.challenge,
  expectedOrigin,                        // string[] — see below
  expectedRPID: rpID,
  requireUserVerification: true,
});
```

```js
const options = await generateAuthenticationOptions({
  rpID,
  allowCredentials: rows.map(r => ({ id: r.credential_id, transports: parse(r.transports) })),
  userVerification: "required",
});
const verification = await verifyAuthenticationResponse({
  response: assertion,
  expectedChallenge: chg.challenge,
  expectedOrigin,
  expectedRPID: rpID,
  credential: { id, publicKey, counter: stored.counter, transports: stored.transports },
  requireUserVerification: true,
});
```

### `expectedOrigin` on a same-origin app+API

```js
const expectedOrigin = [
  ...new Set([reqOrigin, ...getAllowedOrigins(env), `https://${env.WEBAUTHN_RP_ID}`].filter(Boolean)),
];
```

Since your app and API share one origin, always accept the request's own `Origin` header; keep your
configured origins as extras. The browser independently enforces RP ID ↔ origin binding, so this
cannot widen what a credential is bound to — it just avoids false negatives behind proxies/previews.

### Counter handling

```js
await db.prepare("UPDATE passkeys SET counter = ? WHERE id = ?")
  .bind(verification.authenticationInfo?.newCounter ?? stored.counter + 1, stored.pkId)
```

- Store the **new** counter; some authenticators always report 0 (no counter support) — the fallback
  keeps your row monotonic-ish. Never treat counter 0 as proof of cloning (false positive city).
- If you *do* get a lower counter than stored from a synced authenticator, it usually means the same
  credential on multiple devices — synced credentials don't increment reliably. Don't lock users out over it.

### Attestation: just say no

`attestationType: "none"` — you don't want to manage attestation CA stores, and you learn nothing
useful ("it's a phone") beyond what `authenticatorAttachment` + transports tell you. Privacy win,
ops win.

---

## 5. Challenge management

```sql
CREATE TABLE auth_challenges (
  id         TEXT PRIMARY KEY,   -- randomId("chg_")
  challenge  TEXT NOT NULL,
  kind       TEXT NOT NULL,      -- 'register' | 'login' | 'join_coparent'
  account_id TEXT,               -- v2: which account this challenge mints/consumes
  expires_at INTEGER NOT NULL    -- now + 300
);
```

Flow (registration):

1. `generateRegistrationOptions` → challenge is already a base64url string from the library.
2. INSERT challenge row (**don't reuse ids, don't extend TTLs**).
3. Return `{ challengeId, options }` to the client. (`challengeId` is your row key — not secret, but unguessable.)
4. Verify: `DELETE … WHERE id=? AND kind=? AND expires_at > ? RETURNING *` — **atomic, single-use**.
   Then `expectedChallenge` = that row's challenge.

Rules:
- 5-minute TTL, hard.
- Challenge consume failure ⇒ `401 CHALLENGE_INVALID_OR_EXPIRED` — never "close enough".
- **Rate-limit options endpoints** (per phone/account, e.g. 10 per 15 min) — they're cheap but enumerable.
- Clean up expired rows opportunistically (or let them linger; they're inert without the account).

---

## 6. Data model

```sql
-- v1 (legacy): phone-bound
users      (id PK, phone_e164 UNIQUE, family_id, role, …)
passkeys   (id PK, user_id FK, credential_id UNIQUE,
            public_key BLOB/TEXT-base64url, counter INTEGER, transports TEXT /*JSON*/,
            created_at INTEGER)
auth_challenges (…)

-- v2 (current): opaque accounts, kind-first
accounts           (id PK, kind, status, created_at, …)          -- kind: 'parent' | 'child'
passkeys_v2        (id PK, account_id FK, credential_id, public_key, counter, transports, created_at)
v2_signup_challenges / v2_login_challenges (id PK, account_id, challenge, expires_at)
```

Decisions that matter:

- **`public_key` storage** — store exactly what `verification.registrationInfo.credential.publicKey`
  returns (Uint8Array → base64url TEXT is friendlier for JSON/export; D1/SQLite BLOB works too).
  On verify, coerce back: if string → `fromBase64Url`, if ArrayBuffer → `new Uint8Array`.
  This dual-path compiles around drivers returning different types — a real source of "credential not found" bugs.
- **`transports`** round-trip as JSON text; feed back into `allowCredentials`/`credential` — without
  them Chrome/Android picks the wrong transport (hybrid for QR flows instead of internal) and users
  see weird QR popups on their own phone.
- **`credential_id` uniqueness** per account; lookup by `(credential_id, account_id)` for v2 — defense in
  depth even though credential ids are random.
- **`counter`** column NOT NULL default 0.
- **Delete account ⇒ DELETE passkeys_v2 rows** (they're now unusable anywhere, which is what you want
  for "delete my data"). Keep `audit_log` with no PII.

---

## 7. Anti-enumeration & rate limiting

**Goal:** no oracle for "does this account exist?".

Authentication options must behave identically for known and unknown accounts:

```js
const acct = await db.prepare("SELECT id FROM accounts WHERE id = ? AND status='active'").first();
const allowCredentials = [];
if (acct) {
  rows = …passkeys_v2 for acct…; allowCredentials.push(...rows);
}
const options = await generateAuthenticationOptions({ rpID, allowCredentials, userVerification: "required" });
if (acct) { const challengeId = …; INSERT …; return { challengeId, options, accountId: acct.id }; }
return { challengeId: null, options, accountId: body.accountId };   // same shape, no oracle
```

- Unknown account ⇒ **empty `allowCredentials`, `challengeId: null`, same HTTP 200**. The client sees an
  options object; `credentials.get()` will (correctly) fail with `NotAllowedError` — the user experiences
  "sign-in failed", not "account doesn't exist".
- Registration-verify failures: identical `401 PASSKEY_VERIFY_FAILED` regardless of stage.
- Login failures: identical `401 AUTH_FAILED`.
- Rate limit: registration options per account-kind; login options per accountId (e.g. 10 / 5 min);
  challenge verify failures tighten automatically because challenges are single-use.
- Return **uniform errors to the user**; put detail in server logs with the request id (`[wssalny] WebAuthn authentication threw; origin=… rpID=…`) — invaluable for "works on my machine" field reports.

---

## 8. Session issuance

```
Set-Cookie: ws_sess=<opaque>; Path=/; HttpOnly; Secure; SameSite=Strict; Max-Age=2592000
```

- **httpOnly** — JS (and XSS) cannot read it. **Secure** — HTTPS only. **SameSite=Strict** — CSRF-proof
  for same-origin APIs (defense-in-depth: still check `Origin` on mutations).
- Sign the session payload (e.g., HMAC) or make the token opaque+stored server-side. Either works;
  Wssalny uses HMAC-signed opaque payload with `SESSION_HMAC_SECRET`, 30-day TTL.
- **Issue the cookie before committing the account row** (registration): if cookie minting fails
  (missing secret, crypto error), you abort *before* creating an account with no usable credential —
  no half-created users, no stranded rows. (Wssalny v2 does this deliberately.)
- **Logout** = `Max-Age=0` overwrite of the cookie (+ server-side invalidation if you keep a denylist).
- **Delete account** = cascade: revoke devices → delete passkeys → crypto-shred PII columns →
  expire billing → overwrite cookie. Audit without PII.
- **One place issues cookies.** Don't mint sessions in random routes.

Client-side: every fetch uses `credentials: "include"`; if the server says you're active but you have
no session, surface `SESSION_NOT_STICKY` and ask for a fresh sign-in (see §16).

---

## 9. Client-side recipe

No library needed. Two tiny helpers plus option conversion:

```js
// base64url ⇄ ArrayBuffer
export const toBase64Url = (buf) => /* btoa(String.fromCharCode(...new Uint8Array(buf))) */
  btoa(String.fromCharCode(...new Uint8Array(buf))).replaceAll("+","-").replaceAll("/","_").replace(/=+$/,"");
export const fromBase64Url = (s) => {
  const b64 = s.replaceAll("-","+").replaceAll("_","/") + "=".repeat((4 - s.length % 4) % 4);
  return Uint8Array.from(atob(b64), c => c.charCodeAt(0)).buffer;
};
```

```js
// options come from the server with base64url strings; the API wants ArrayBuffers
export const toPublicKeyCreationOptions = (o) => ({ ...o,
  challenge: fromBase64Url(o.challenge),
  user: { ...o.user, id: fromBase64Url(o.user.id) },
  excludeCredentials: (o.excludeCredentials || []).map(c => ({ ...c, id: fromBase64Url(c.id) })),
});
export const toPublicKeyRequestOptions = (o) => ({ ...o,
  challenge: fromBase64Url(o.challenge),
  allowCredentials: (o.allowCredentials || []).map(c => ({ ...c, id: fromBase64Url(c.id) })),
});
```

```js
// serialize for the server (inverse direction)
export const serializeRegistrationCredential = (cred) => ({
  id: cred.id, rawId: toBase64Url(cred.rawId), type: cred.type,
  authenticatorAttachment: cred.authenticatorAttachment,
  clientExtensionResults: cred.getClientExtensionResults?.() || {},
  response: {
    clientDataJSON: toBase64Url(cred.response.clientDataJSON),
    attestationObject: toBase64Url(cred.response.attestationObject),
    transports: cred.response.getTransports?.() || [],
  },
});
export const serializeAuthenticationCredential = (cred) => ({
  id: cred.id, rawId: toBase64Url(cred.rawId), type: cred.type,
  authenticatorAttachment: cred.authenticatorAttachment,
  clientExtensionResults: cred.getClientExtensionResults?.() || {},
  response: {
    clientDataJSON: toBase64Url(cred.response.clientDataJSON),
    authenticatorData: toBase64Url(cred.response.authenticatorData),
    signature: toBase64Url(cred.response.signature),
    userHandle: cred.response.userHandle ? toBase64Url(cred.response.userHandle) : null,
  },
});
```

Ceremony calls:

```js
const cred = await navigator.credentials.create({ publicKey: toPublicKeyCreationOptions(options) });
const assertion = await navigator.credentials.get({ publicKey: toPublicKeyRequestOptions(options) });
```

Rules:

- **Always call from a user gesture** (tap). iOS Safari rejects ceremonies not tied to one.
- **`signal`/`AbortController`** with a ~60 s timeout is polite; map `AbortError` to "cancelled".
- **`excludeCredentials`** on re-registration prevents double-enrolment on the same device
  (Wssalny adds it implicitly by minting a fresh opaque account id; do likewise or add the list).
- Never call `credentials.get()` on page load before render — the OS biometric sheet must come from a tap.
- **Label buttons honestly by platform** (see §10) — WebAuthn won't tell you which biometric will run.

---

## 10. Honest UX & error mapping

**Design rule:** users understand "cancelled / took too long / wrong passkey / no internet" —
they don't understand DOMExceptions. Map everything, keep the raw code for support.

```
NotAllowedError / AbortError → "Cancelled. Tap to try again."            // user sheet dismissed
TimeoutError                 → "That took too long — try again."
InvalidStateError            → "This device already has a passkey."       // re-registering same device
SecurityError                → "Sign-in isn't allowed here (origin)."     // rpID/origin mismatch, not HTTPS
CHALLENGE_INVALID_OR_EXPIRED → "That sign-in expired — try again."
PASSKEY_VERIFY_FAILED        → "That passkey didn't match. Try again or use recovery."
AUTH_FAILED                  → "That passkey didn't match. Try again or use recovery."
SESSION_NOT_STICKY           → "Signed in, but this browser didn't keep the session. Close and reopen the app."
RATE_LIMITED                 → "Too many tries — wait a few minutes."
TypeError (fetch|network)    → "No internet. Check the connection and try again."
```

- For biometric labels: detect platform, label generically:
  Android → "Sign in with fingerprint or PIN"; iPhone/iPad → "Sign in with Face ID / Touch ID";
  Windows → "Windows Hello"; everything else → "Sign in with a passkey".
  (iPadOS: `navigator.platform === "MacIntel" && maxTouchPoints > 1` → Apple label.)
- Arabic casual labels work fine; keep the same tone as the rest of your product.
- Keep the **diagnostic code** available in a toast/support surface (it cost nothing and saved hours).
- **Never a dead end**: every failure offers "try again" + "use recovery" + (optional) support link.

---

## 11. Platform notes

| | iOS 16+ | Android 9+ | Desktop |
|---|---|---|---|
| Authenticator | Face ID / Touch ID / passcode; synced via iCloud Keychain | Fingerprint / face / screen lock (PIN counts); synced via Google Password Manager; Chrome 108+ best | Windows Hello; macOS Touch ID; Chrome profile passkeys |
| Passkey portability | New iPhone → iCloud Keychain restores passkeys (requires iCloud Keychain ON + same Apple ID) | New phone → Google Password Manager (signed into Google account + screen lock set) | Synced via browser profile/account |
| UX gotcha | User must tap "Use a saved passkey" when sheet appears; declining once gets sticky | Some OEM skins show odd or no prompt until Chrome is default | Browser may offer QR/cross-device login to phone — that's the hybrid flow, not a bug |
| In-app webviews (FB/IG) | **WebAuthn is blocked or ancient** — route users to Safari/Chrome | Same — route to Chrome | n/a |
| Requires | Screen lock enabled (passcode) | Screen lock enabled | Windows Hello/PIN or macOS passcode |

- **iPadOS 13+** reports `Macintosh` — use the `MacIntel + maxTouchPoints>1` trick for both WebAuthn
  support detection and labels.
- **Create the credential during signup** (not lazily on later login) — one ceremony, zero extra steps.
- **Track `authenticatorAttachment`** (`platform` vs `cross-platform`) + transports for support diagnostics.

---

## 12. Account lifecycle

**Recovery is the #1 real-world failure point.** Passkeys prove "this device or your cloud keychain";
when both are gone (lost phone + lost Google/Apple account password), you still need a path:

- **Recovery codes** (Argon2id or PBKDF2): generate N single-use codes at signup; store only the salted
  verifier server-side; show once; print/backup. Use codes for "sign in, reset passkey binding".
- Recovery endpoint = **all account devices revoked, fresh session issued** — a paranoid-but-correct move.
- Uniform failure ("code invalid or used") — no oracle for code existence.
- Rate-limit hard (e.g., 5 per 15 min per lookup hash).
- If the product stores **zero-knowledge/E2E encrypted data** (Wssalny does), the recovery phrase is also
  the only path to decrypt — phrase never resets; "lost ciphertext" is a hard boundary the UI must say honestly.

**Delete account:** cascade revoke (devices → passkeys → billing → PII crypto-shred) + audit without PII +
expire session cookie. Provide the button; honor it within days (law / trust).

**Multi-device:** a user on 2 phones has 2 wrapped copies if you do device pairing; passkeys alone don't
distinguish. If you need per-device trust, add the device-key layer (don't try to make passkeys do it).

**Passkey change/rebind:** "Add passkey on new device" flow while old session alive (same shape as register
ceremony, `excludeCredentials` = existing credential ids). Lost-device rebind goes through recovery.

**Multi-account per email/phone:** your unique index decides; Wssalny v1 used `phone_e164 UNIQUE` and
rejected double registration honestly (`PHONE_ALREADY_REGISTERED`); v2 minted opaque accounts, no index
needed. Pick opaque ids in new designs (see §15).

---

## 13. Testing without hardware

No simulator proves an assertion verifies. Instead, **dependency-inject the verifier**:

```js
function getWebAuthnVerifier(env) {
  return env?.__webauthnTestOverrides || {
    verifyRegistrationResponse, verifyAuthenticationResponse,
  };
}
```

In tests, pass `env.__webauthnTestOverrides = { verifyRegistrationResponse: async () => ({verified:true,
registrationInfo:{credential:{id:"cred_x", publicKey: FIXTURE_KEY, counter:0, transports:["internal"]}}}), … }`
and exercise the whole HTTP flow: options → verify → cookie → authed request → challenge TTL → single-use.

What to test (all have bitten someone):

- Options shape (`publicKey.challenge` is a string the client can decode; `user.id` ≤ 64 bytes).
- Challenge TTL expiry → 401; challenge replay → 401; challenge of wrong `kind` → 401.
- Unknown account → 200 with `challengeId: null` + empty `allowCredentials` (no oracle).
- Register → immediately usable for login; counter increments tolerated/stored.
- Session cookie flags: `HttpOnly; Secure; SameSite=Strict; Path=/`.
- Rate limits trip (test the limit, not just the happy path).
- Delete account → passkeys gone → login 401.

For the browser ceremony itself: **real device checklist** — iPhone (Safari), Android (Chrome), desktop
(Chrome profile) — create, sign out, sign in, relaunch PWA from icon, airplane-mode launch (offline works),
screenshot the actual sheet for UX copy review.

---

## 14. Security analysis recap

From Wssalny's internal passkey review (2026-12), applicable anywhere:

1. **Phishing resistance is the headline.** Origin-bound credentials; AiTM can't downgrade what you don't
   offer. Don't pair passkeys with SMS/email OTP fallback — the fallback is the attack. (If legacy forces
   a fallback, gate it behind recovery-phrase-level assurance.)
2. **Session cookie theft is the residual risk** (passkeys can't help post-login). Mitigate: CSP strict
   (hash-only inline scripts), Trusted Types, zero third-party scripts, shortish cookie TTL, rotation on
   sensitive actions.
3. **Synced ≠ device-bound.** iCloud/Google takeover ⇒ passkeys restorable on attacker devices.
   Accept (consumer reality) + mitigate with recovery phrase if your data model is E2E; or device keys if
   you need hard binding.
4. **Account squatting is gone** in opaque-id v2 designs — no identifier to squat.
5. **No SMS/OTP anywhere** — removes interception, SIM swap, delivery failures, carrier fees, Egypt compliance headaches.
6. **Counter-based cloning detection: weak for synced credentials** — don't rely on it; rely on cloud-account trust.
7. **Attestation: none** — no supply-chain risk from attestation CA lists.
8. **Sign-out everywhere** (delete all credentials server-side) is your kill switch for "my Apple/Google
   account was stolen" reports — implement it, advertise it, test it.

---

## 15. Migration lessons

**v1 (as shipped initially): phone-as-userHandle.**

`user.id = utf8ToBytes(phoneE164)` and `userName` = phone. Worked (it's legal WebAuthn), but:

- PII inside the authenticator's user handle; travels to Google/Apple Password Manager UI.
- Re-registration of a new phone number = new account ambiguity.
- Unique phone index ⇒ one account per number, squatting possible.

**v2 (redesigned): kind-first, opaque accountId.**

- `user.id = utf8ToBytes(accountId)` where `accountId = acct_<random>` — opaque, tiny, meaningless to the platform UI.
- `userName` = accountId for the same reason (the OS shows this name before unlock; PII doesn't belong there).
- Kind-first signup (`parent | child`) — no identifiers at all before the passkey exists; accounts are
  born from the credential.
- Passkey is the *only* credential — nothing to phish, nothing to leak, nothing to squat.
- Legacy v1 kept for backward compat with its own table; new signups go v2.

**If you're starting fresh: skip v1 entirely.** Opaque ids + attestation none + userVerification required.

Other migration gotchas:

- Adding `excludeCredentials` later is fine; forgetting it means duplicate credentials per device (user annoyance, extra rows,
  confusion at "which passkey am I using?").
- Moving the API under a different origin breaks every `expectedOrigin` assumption — credentials still work
  (RP ID unchanged) but verify fails. Keep origin allowlist in env, test it in staging.
- You cannot retroactively hash challenge rows in old format — bump the table name instead of migrating.

---

## 16. Fails & errors encyclopedia

Every entry: symptom → cause → fix. **Emphasized = happened on this project or near it.**

1. **"NotAllowedError" on desktop Chrome with Touch ID** — user dismissed the sheet, or the ceremony was
   not triggered by a user gesture, or the user has no screen lock configured.
   *Fix:* call from a tap handler only; pre-flight a "is WebAuthn available" check
   (`window.PublicKeyCredential && PublicKeyCredential.isUserVerifyingPlatformAuthenticatorAvailable?.()`);
   copy: "Use Face ID / fingerprint / screen lock when the sheet appears."
2. **Passkey works on phone, fails on laptop** — expectedOrigin didn't include the laptop origin
   (proxy/preview domain).
   *Fix:* build `expectedOrigin` from the request Origin + env allowlist (§4).
3. **`SecurityError` on the ceremony itself** — RP ID ≠ effective domain of the origin (e.g. RP `example.com`
   but page on `example.github.io`, or page on IP address).
   *Fix:* RP ID must equal a registrable suffix of the origin host. Localhost is the one exception.
4. **Credentials "vanish" after domain change** — RP ID is baked into every credential forever (§2).
   *Fix:* pick the domain carefully; if migrating, support a re-enrolment flow (login via recovery → re-register passkey).
5. **Challenge valid for nobody / everything** — SELECT-then-DELETE race: two verifies both succeeded for the same challenge.
   *Fix:* atomic `DELETE … RETURNING` (§5). This is the single most common replay bug in homemade WebAuthn.
6. **"SESSION_NOT_STICKY": signed in but 401 on the next request** — iOS Safari occasionally drops the
   Set-Cookie on the response (ITP / redirect chains / fetch without `credentials:"include"`).
   *Fix:* `credentials: "include"`; `SameSite=Strict; Secure; Path=/`; no `Domain=` attribute;
   server distinguishes billing-inactive (legit signed-out state) from no-cookie; app detects and toasts
   "close and reopen".
7. **Passkey created, but verify says credential unknown** — `public_key` BLOB vs TEXT-base64url mismatch
   across driver boundary.
   *Fix:* normalize both ways at the verify site (§6). Log what you received.
8. **Counter went backwards** — synced passkey on multiple devices; unreliable counters
   (per §4 note). *Fix:* store `newCounter ?? stored+1`; don't lock out.
9. **User re-registers → "This device already has a passkey" unexpectedly** — `InvalidStateError`;
   `excludeCredentials` working as intended (or orphan local IndexedDB state).
   *Fix:* honest copy; list existing credentials by id prefix if you surface support details; offer "manage passkeys" UI.
10. **WebAuthn sheet never appears in Facebook/Instagram in-app browser** — unsupported/broken WebAuthn in WebViews.
    *Fix:* detect in-app browsers (`FBAN|Instagram|Line/` in UA) → "Open in Safari/Chrome" interstitial. Same fix as install funnel.
11. **iPhone user has no iCloud Keychain** — passkey saved **device-only**, silently lost with the phone.
    *Fix:* at signup, link to Apple's docs / nudge to enable iCloud Keychain; recovery codes are the backstop (§12).
12. **"Too many tries" loop** — rate limit keys = phone hash (v1) / accountId (v2) both tripped by a user
    debugging on stage with teammates.
    *Fix:* rate limit is per-account — tell the user to wait 5 minutes (don't unlock by hand in prod; it trains support to bypass security).
13. **`CHALLENGE_INVALID_OR_EXPIRED` on slow humans** — 5-minute TTL elapsed while the OS biometric sheet was open.
    *Fix:* fine as-is; copy: "try again, it only takes a second". Don't raise TTL to 30 min.
14. **Ghost half-account after failed signup** — verify failed *after* account row insert.
    *Fix:* issue cookie first, insert account after verify success — atomic within one request (§8); on verify failure nothing is committed.
15. **Sign-out button doesn't actually sign out** — cookie cleared client-side-ish but server session remains valid elsewhere.
    *Fix:* server-side invalidation story (denylist/epoch) if you need "everywhere"; at minimum clear cookie + rely on short TTL.
16. **Works on staging, fails in prod with 401s** — prod env missing `WEBAUTHN_RP_ID` / secrets (validate at boot, fail fast, loud).
    *Fix:* `requireEnvSecrets(env, ["WEBAUTHN_RP_ID", "WEBAUTHN_RP_NAME"])` before any options call (Wssalny does this).
17. **Legacy seeded users can't log in on the new build** — v1 users on new v2 flow or vice versa; table/format drift.
    *Fix:* keep both tables + both route sets until a migration window closes; write the migration as SQL, audit-count it, then delete v1.

---

## 17. Launch checklist

- [ ] HTTPS; RP ID = final domain; documented "we will never change this domain".
- [ ] Env secrets: `WEBAUTHN_RP_ID`, `WEBAUTHN_RP_NAME`, session secret — in the secret store only.
- [ ] Registration + authentication ceremonies e2e on: iPhone Safari, Android Chrome, desktop Chrome.
- [ ] Fresh-device flow: create in app → delete app → reinstall → passkey still logs in (synced) — and recovery code flow works on a wiped device.
- [ ] Anti-enumeration tests green; rate limits tested; challenge TTL/single-use tests green.
- [ ] Session cookie: `HttpOnly; Secure; SameSite=Strict; Path=/`; logout clears; delete account wipes.
- [ ] Honest error copy for every code in §16; Face ID/fingerprint/Hello/passkey labels by platform.
- [ ] In-app browser interstitial → Safari/Chrome.
- [ ] iCloud Keychain nudge at signup (iOS); Google Password Manager nudge (Android).
- [ ] Recovery codes offered at signup (≥8, single-use, PBKDF2/Argon2id-verified, rate-limited).
- [ ] "Sign out everywhere"/"delete passkeys" kill switch implemented + tested.
- [ ] No OTP/SMS/email fallback anywhere; no password field anywhere.
- [ ] Support runbook: the exact strings users see for each failure + how to resolve.

---

## 18. Minimal end-to-end skeleton

The shortest honest version of all of the above. Server (Hono/Express-style pseudocode, Deno/Node/Bun):

```js
// POST /v1/passkey/register-options
const accountId = randomId("acct_");
const options = await generateRegistrationOptions({
  rpName: env.WEBAUTHN_RP_NAME, rpID: env.WEBAUTHN_RP_ID,
  userName: accountId, userID: utf8ToBytes(accountId),
  attestationType: "none",
  authenticatorSelection: { residentKey: "preferred", userVerification: "required" },
});
const challengeId = randomId("chg_");
await db.run(`INSERT INTO challenges (id, challenge, kind, account_id, expires_at)
              VALUES (?, ?, 'register', ?, ?)`, challengeId, options.challenge, accountId, now + 300);
return json({ challengeId, accountId, options });

// POST /v1/passkey/register-verify { challengeId, accountId, attestation }
const chg = await db.get(`DELETE FROM challenges
  WHERE id=? AND account_id=? AND kind='register' AND expires_at>? RETURNING *`, challengeId, accountId, now);
if (!chg) throw httpError(401, "CHALLENGE_INVALID_OR_EXPIRED");
const v = await verifyRegistrationResponse({
  response: attestation, expectedChallenge: chg.challenge,
  expectedOrigin: [request.headers.get("Origin"), `https://${env.WEBAUTHN_RP_ID}`].filter(Boolean),
  expectedRPID: env.WEBAUTHN_RP_ID, requireUserVerification: true,
});
if (!v?.verified) throw httpError(401, "PASSKEY_VERIFY_FAILED");
const cookie = mintSessionCookie({ accountId }, env);          // FIRST — fail before writes
await db.batch([
  db.run(`INSERT INTO accounts (id, kind, status, created_at) VALUES (?, 'parent', 'active', ?)`, accountId, now),
  db.run(`INSERT INTO passkeys_v2 (id, account_id, credential_id, public_key, counter, transports, created_at)
          VALUES (?, ?, ?, ?, ?, ?, ?)`, randomId("pk_"), accountId,
          String(v.registrationInfo.credential.id), toBase64Url(v.registrationInfo.credential.publicKey),
          v.registrationInfo.credential.counter ?? 0, JSON.stringify(v.registrationInfo.credential.transports ?? []), now),
]);
return json({ accountId }, { headers: { "Set-Cookie": cookie } });

// POST /v1/passkey/login-options { accountId }   — identical shape for unknown accounts (§7)
// POST /v1/passkey/login-verify { challengeId, accountId, assertion }
//   consume challenge atomically → SELECT passkey joined to account → verifyAuthenticationResponse
//   → UPDATE counter → issue cookie
```

Client (browser, any framework):

```js
const { challengeId, accountId, options } = await api("/v1/passkey/register-options", {});
const cred = await navigator.credentials.create({ publicKey: toCreationOptions(options) });
await api("/v1/passkey/register-verify", { challengeId, accountId, attestation: serialize(cred) });
// done — user never typed anything
```

---

**That's the whole system.** Three endpoints to sign up, three to sign in, one cookie, zero passwords,
zero OTP, zero stored secrets, phishing-proof by construction — as long as you keep the challenge
single-use and the RP ID constant. Ship it, then read `PWA_NO_APP_STORE_PLAYBOOK.md` to distribute it.
