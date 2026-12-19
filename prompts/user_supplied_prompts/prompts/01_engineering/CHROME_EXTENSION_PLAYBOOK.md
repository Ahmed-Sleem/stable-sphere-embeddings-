# MASTER ARCHITECTURAL PROMPT: Chrome Extension Engineering & Automation Blueprint (Manifest V3)

<!-- RELIABILITY-CHUNKING-HEADER -->
> **Mandatory Execution Standard — Reliability & Chunking**
> Always follow the two standalone originals alongside this file: `../00_core/AGENT_FAILURE_AVOIDANCE_PLAYBOOK.md` and `../00_core/chunking mechanism.md`.
> 1. **Checklist first:** turn every explicit and implied requirement into an atomic checklist before acting.
> 2. **Evidence over memory:** never assume, fabricate, or claim a check/read/test passed without real tool proof.
> 3. **Chunked execution (R-D-C-X):** **R**ead relevant rules & inputs for the chunk → **D**o it completely (no stubs) → **C**heck manually & mechanically → **X**ross-check dependencies; advance only after verification passes.
> 4. **Whole-work review & honest receipt:** review the full result end-to-end; report files opened/skipped, commands run, diff scope, and any open gaps before declaring done.
<!-- /RELIABILITY-CHUNKING-HEADER -->

> **Instructions for the AI**: Read this prompt as the foundational, authoritative blueprint for engineering, building, testing, and shipping production-grade Google Chrome Extensions (Manifest V3). When this prompt is provided, bypass generic exploratory steps and immediately execute the architectural patterns, DOM injection strategies, background download managers, and atomic Git release workflows defined below.

---

## 1. Core Architecture & Manifest V3 Structure

Every robust Chrome extension must follow a decoupled, modular architecture adhering strictly to **Manifest V3**:

```text
my-extension/
├── manifest.json         # Extension configuration & permissions
├── background.js         # Service worker (handles downloads, cross-origin requests, state)
├── content.js            # Injected script (interacts with target web app DOM & UI)
├── popup.html            # Toolbar popup dashboard interface
├── popup.js              # Popup interaction & messaging controller
├── libs/                 # Standalone offline vendor libraries (e.g., jspdf, etc.)
└── icons/                # Extension toolbar icons (16px, 48px, 128px PNGs)
```

### `manifest.json` Template
```json
{
  "manifest_version": 3,
  "name": "Extension Name",
  "version": "1.0.0",
  "description": "Production-grade automation extension.",
  "permissions": [
    "activeTab",
    "scripting",
    "storage",
    "downloads"
  ],
  "host_permissions": [
    "https://*.targetwebsite.com/*"
  ],
  "action": {
    "default_popup": "popup.html",
    "default_icon": {
      "16": "icon16.png",
      "48": "icon48.png",
      "128": "icon128.png"
    }
  },
  "background": {
    "service_worker": "background.js"
  },
  "content_scripts": [
    {
      "matches": ["https://*.targetwebsite.com/*"],
      "js": ["content.js"],
      "run_at": "document_end"
    }
  ]
}
```

---

## 2. In-Page UI Injection & Modal Design

To provide a native-feeling user experience, inject custom buttons and modals directly into the target web application's DOM alongside native elements (e.g., adjacent to close buttons or headers).

### Best Practices:
1. **MutationObserver**: Monitor DOM changes (`document.body`) to detect when dynamic modals or views open.
2. **Duplicate Guards**: Always verify `if (document.getElementById('my-ext-btn')) return;` before injecting elements to prevent button duplication.
3. **App-Native Styling**: Match the host application's typography, color palette, dark/light mode, and border radii.
4. **Z-Index Management**: Use high `z-index` values (`99999`+) for overlays and modals to sit above host application layers.

---

## 3. Handling Virtualized & Infinite-Scroll DOMs

Modern web apps (React, Vue, Instagram, Twitter) use virtualized rendering where off-screen items are unmounted from the DOM.

### The Robust Scraping Strategy:
1. **Target Total Detection**: Scan the DOM for total count indicators (e.g., total views, total items).
2. **Persistent Collection (`Map`)**: Store scraped entities in a `Map<identifier, object>` across scroll iterations to guarantee zero duplicates and prevent data loss from unmounted DOM nodes.
3. **Incremental Scrolling**: Avoid instant jumps (`scrollTop = scrollHeight`) which bypass lazy-loading event listeners. Instead, use **incremental step scrolling** (e.g., `container.scrollTop += 400`) with short pauses (`300ms–500ms`) to trigger framework lazy-load handlers.
4. **Anti-Rate-Limit Jitter**: Introduce polite random pacing (`400ms + Math.random() * 300`) between operations to avoid rate-limiting or automated bot detection.

---

## 4. Asset Handling & Offline Readiness

To ensure reports and exports work completely offline without broken image links or CORS failures:
1. **Base64 Encoding**: Fetch remote assets (avatars, media previews) and convert them to base64 data URIs via `fetch` -> `blob` -> `FileReader`:
   ```javascript
   async function urlToBase64(url) {
     if (!url) return null;
     try {
       const res = await fetch(url);
       const blob = await res.blob();
       return new Promise((resolve) => {
         const reader = new FileReader();
         reader.onloadend = () => resolve(reader.result);
         reader.onerror = () => resolve(null);
         reader.readAsDataURL(blob);
       });
     } catch (e) { return null; }
   }
   ```
2. **Unicode & Font Support**: For reports supporting non-Latin scripts (Arabic, Chinese, Cyrillic), prioritize self-contained **HTML reports** with embedded base64 assets and native print-to-PDF support, avoiding strict canvas/PDF font shaping corruption.

---

## 5. Background Service Worker & Downloads

Manifest V3 background service workers handle downloads and cross-origin fetches.

### Base64-to-Binary Blob Decoder (`background.js`):
When passing data URLs from content scripts to `chrome.downloads`, background workers must decode base64 strings into binary `Uint8Array` buffers to prevent file corruption:
```javascript
function dataURItoBlob(dataURI) {
  const split = dataURI.split(',');
  const byteString = atob(split[1]);
  const mimeString = split[0].split(':')[1].split(';')[0];
  const ab = new ArrayBuffer(byteString.length);
  const ia = new Uint8Array(ab);
  for (let i = 0; i < byteString.length; i++) {
    ia[i] = byteString.charCodeAt(i);
  }
  return new Blob([ab], { type: mimeString });
}
```

---

## 6. Dual Trigger Mechanism (Popup & In-Page)

Users expect extensions to work both via the toolbar extension icon popup AND direct in-page buttons.
1. **Toolbar Popup (`popup.html` / `popup.js`)**: Queries the active tab (`chrome.tabs.query`) and sends a message (`chrome.tabs.sendMessage`) to the content script.
2. **In-Page Button**: Directly triggers the export modal or scraper workflow.
3. **Shared Controller**: Both entry points call the exact same underlying async scraping and export functions.

---

## 7. Atomic Git Release Workflow

When shipping code to GitHub repositories:
1. **Atomic Feature Branches**: Create a dedicated branch for every individual fix or feature (`fix/...`, `feat/...`, `refactor/...`).
2. **Isolated Commits**: Commit changes with clear conventional commit messages (`feat: ...`, `fix: ...`).
3. **Clean Merge**: Merge feature branches into `main` using `--no-ff`.
4. **Remote Sync**: Push all branches and `main` to `origin`.
