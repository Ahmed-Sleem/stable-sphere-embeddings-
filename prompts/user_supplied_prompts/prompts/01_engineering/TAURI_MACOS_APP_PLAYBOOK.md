# Prompt to Create a Web-Based macOS App Using Tauri

<!-- RELIABILITY-CHUNKING-HEADER -->
> **Mandatory Execution Standard — Reliability & Chunking**
> Always follow the two standalone originals alongside this file: `../00_core/AGENT_FAILURE_AVOIDANCE_PLAYBOOK.md` and `../00_core/chunking mechanism.md`.
> 1. **Checklist first:** turn every explicit and implied requirement into an atomic checklist before acting.
> 2. **Evidence over memory:** never assume, fabricate, or claim a check/read/test passed without real tool proof.
> 3. **Chunked execution (R-D-C-X):** **R**ead relevant rules & inputs for the chunk → **D**o it completely (no stubs) → **C**heck manually & mechanically → **X**ross-check dependencies; advance only after verification passes.
> 4. **Whole-work review & honest receipt:** review the full result end-to-end; report files opened/skipped, commands run, diff scope, and any open gaps before declaring done.
<!-- /RELIABILITY-CHUNKING-HEADER -->

> **How to use this file**: Give this entire document to the AI agent. Then describe your app idea, provide your HTML/CSS/JS design (or ask it to build one), and answer the questions it asks. The AI will follow every rule, pattern, and gotcha documented here to deliver a working macOS app + GitHub repo.

---

## 1. First Things First — Ask the User These Questions

Before writing any code, the AI **must** ask the user these questions (use the `ask_user` tool or just ask in plain text):

1. **Mac Architecture** — Intel (x86_64) or Apple Silicon (ARM/M-series)? This affects the entire build process. If unsure, ask: "What Mac are you using? (Intel or Apple Silicon?)" — the answer determines the build target.
2. **macOS Version** — What macOS version is the target machine running? (e.g., macOS 12.7.6 Monterey). This sets `minimumSystemVersion` in the Tauri config.
3. **GitHub Repo** — Does the user want a GitHub repository? If yes:
   - GitHub username?
   - Repository name?
   - Public or private?
   - GitHub personal access token (needed for push/release operations)?
4. **App Name & Identifier** — What should the app be called? What bundle identifier? (e.g., `"My App"` with `"com.myname.myapp"`)
5. **Icon** — Does the user have an icon file? If yes, they'll provide it. If no, offer to generate one. If they provide one, note:
   - The icon must be **RGBA format** (PNG with transparency). Tauri's `generate_context!()` macro validates this at compile time and will fail on RGB-only PNGs.
   - If the icon has a square opaque background, it will look wrong on macOS — macOS applies its own rounded-square (squircle) mask. Either: (a) make the background transparent so macOS applies the mask, or (b) create a proper squircle-shaped icon.
6. **Screenshots** — Will the user provide screenshots for the README, or should placeholders be used?
7. **Extra Documentation** — Any extra files like CONTRIBUTING.md, CHANGELOG.md, etc.? (Default: NO — keep it minimal, just README.md)
8. **Existing HTML/Design** — Does the user have an existing web design, HTML file, or mockup? If yes, they'll provide it. If no, the AI should build the frontend from scratch based on the user's description.

---

## 2. Development Process (Ordered Steps — Follow Exactly)

### Step 1: HTML Prototype (localStorage version)

- Build the **entire frontend** as a single `index.html` file using vanilla HTML/CSS/JS.
- Use `localStorage` for data persistence in this prototype — it's for testing only.
- The file must be **self-contained** — no external CSS/JS files, no CDN dependencies that require network (use system fonts, inline everything).
- Auto light/dark mode via CSS `@media (prefers-color-scheme: dark)`.
- Fully responsive — test mentally for all window sizes.
- Share this HTML file with the user for manual testing and approval.
- **Do NOT proceed to Tauri until the user explicitly approves the HTML prototype.**

### Step 2: Convert to Tauri App

After the user approves the HTML prototype:

1. Create a Tauri v2 project structure.
2. Replace `localStorage` with Tauri invoke commands (Rust backend).
3. Handle the app icon properly.
4. Configure everything for the target Mac architecture.
5. Build and deliver the `.app` bundle.

### Step 3: Deliver

1. Build the macOS app targeting the correct architecture.
2. Create a ZIP of the `.app` bundle.
3. If the user wants a GitHub repo: create it, push code, create a release with the ZIP.
4. User tests the app and provides feedback/screenshots.
5. Finalize the repo with screenshots and any last changes.

---

## 3. Tauri v2 Project Structure

```
project-name/
├── .gitignore
├── README.md
├── package.json
├── dist/                          ← App ZIP for direct download
│   └── App-Name-macOS.zip
├── screenshots/                   ← For README
│   └── .gitkeep
├── src-tauri/
│   ├── .gitignore
│   ├── Cargo.toml
│   ├── Cargo.lock
│   ├── build.rs
│   ├── tauri.conf.json
│   ├── capabilities/
│   │   └── default.json
│   ├── icons/
│   │   ├── icon.icns
│   │   ├── icon.png               ← 1024×1024 master
│   │   ├── 32x32.png
│   │   ├── 128x128.png
│   │   ├── 128x128@2x.png
│   │   └── icon.ico
│   └── src/
│       ├── main.rs
│       └── lib.rs
└── ui/
    └── index.html                 ← The full frontend
```

---

## 4. Key Configuration Files (Copy These Templates)

### 4a. `src-tauri/tauri.conf.json`

```json
{
  "$schema": "../node_modules/@tauri-apps/cli/config.schema.json",
  "productName": "APP_NAME",
  "version": "1.0.0",
  "identifier": "com.identifier.appname",
  "build": {
    "frontendDist": "../ui",
    "beforeDevCommand": "",
    "beforeBuildCommand": ""
  },
  "app": {
    "withGlobalTauri": true,
    "windows": [
      {
        "title": "APP_NAME",
        "width": 1100,
        "height": 750,
        "minWidth": 480,
        "minHeight": 400,
        "resizable": true,
        "fullscreen": false,
        "center": true
      }
    ],
    "security": {
      "csp": null
    }
  },
  "bundle": {
    "active": true,
    "targets": ["app", "dmg"],
    "icon": [
      "icons/32x32.png",
      "icons/128x128.png",
      "icons/128x128@2x.png",
      "icons/icon.icns",
      "icons/icon.ico"
    ],
    "macOS": {
      "minimumSystemVersion": "10.13"
    }
  }
}
```

### 4b. `src-tauri/Cargo.toml`

```toml
[package]
name = "app-name"
version = "1.0.0"
description = "App description"
authors = ["Author Name"]
license = "MIT"
edition = "2021"
rust-version = "1.77.2"

[lib]
name = "app_lib"
crate-type = ["staticlib", "cdylib", "rlib"]

[build-dependencies]
tauri-build = { version = "2", features = [] }

[dependencies]
serde_json = "1.0"
serde = { version = "1.0", features = ["derive"] }
log = "0.4"
tauri = { version = "2", features = [] }
tauri-plugin-log = "2"
tauri-plugin-dialog = "2"
```

> Remove `tauri-plugin-dialog` if the app doesn't need file export/import dialogs. Only add plugins that are actually used.

### 4c. `src-tauri/capabilities/default.json`

```json
{
  "$schema": "../gen/schemas/desktop-schema.json",
  "identifier": "default",
  "description": "enables the default permissions",
  "windows": ["main"],
  "permissions": [
    "core:default",
    "core:event:default",
    "core:path:default",
    "dialog:default"
  ]
}
```

> Remove `"dialog:default"` if not using `tauri-plugin-dialog`.

### 4d. `src-tauri/src/main.rs`

```rust
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

fn main() {
    app_lib::run();
}
```

### 4e. `src-tauri/src/lib.rs` — Rust Backend Template

```rust
use std::fs;
use std::path::PathBuf;
use std::sync::Mutex;
use tauri::Manager;
use tauri_plugin_dialog::DialogExt;

struct AppState {
    data_dir: Mutex<PathBuf>,
}

#[tauri::command]
fn save_data(app: tauri::AppHandle, data: String) -> Result<(), String> {
    let state = app.state::<AppState>();
    let dir = state.data_dir.lock().map_err(|e| e.to_string())?;
    fs::create_dir_all(&*dir).map_err(|e| e.to_string())?;
    let path = dir.join("appdata.json");
    fs::write(path, data).map_err(|e| e.to_string())
}

#[tauri::command]
fn load_data(app: tauri::AppHandle) -> Result<String, String> {
    let state = app.state::<AppState>();
    let dir = state.data_dir.lock().map_err(|e| e.to_string())?;
    let path = dir.join("appdata.json");
    if path.exists() {
        fs::read_to_string(path).map_err(|e| e.to_string())
    } else {
        Ok(String::new())
    }
}

#[tauri::command]
async fn export_data(app: tauri::AppHandle, data: String, filename: String) -> Result<(), String> {
    let file_path = app.dialog()
        .file()
        .add_filter("JSON", &["json"])
        .set_file_name(filename)
        .blocking_save_file()
        .ok_or_else(|| "Cancelled".to_string())?;
    let path = file_path.as_path().ok_or_else(|| "Invalid path".to_string())?;
    fs::write(path, data).map_err(|e| e.to_string())
}

#[tauri::command]
async fn import_data(app: tauri::AppHandle) -> Result<String, String> {
    let file_path = app.dialog()
        .file()
        .add_filter("JSON", &["json", "txt"])
        .blocking_pick_file()
        .ok_or_else(|| "Cancelled".to_string())?;
    let path = file_path.as_path().ok_or_else(|| "Invalid path".to_string())?;
    fs::read_to_string(path).map_err(|e| e.to_string())
}

pub fn run() {
    tauri::Builder::default()
        .plugin(tauri_plugin_dialog::init())
        .setup(|app| {
            let data_dir = app
                .path()
                .app_data_dir()
                .expect("Failed to resolve app data dir");
            app.manage(AppState {
                data_dir: Mutex::new(data_dir),
            });
            Ok(())
        })
        .invoke_handler(tauri::generate_handler![save_data, load_data, export_data, import_data])
        .run(tauri::generate_context!())
        .expect("error while running tauri application");
}
```

> Remove `export_data` and `import_data` commands and `DialogExt` if the app doesn't need file export/import.

### 4f. `src-tauri/build.rs`

```rust
fn main() {
  tauri_build::build()
}
```

### 4g. `package.json`

```json
{
  "name": "app-name",
  "version": "1.0.0",
  "description": "App description",
  "scripts": {
    "dev": "tauri dev",
    "build": "tauri build"
  },
  "devDependencies": {
    "@tauri-apps/cli": "^2"
  },
  "dependencies": {
    "@tauri-apps/api": "^2"
  }
}
```

### 4h. `.gitignore` (project root)

```
node_modules/
src-tauri/target/
.DS_Store
*.swp
src-tauri/gen/
```

### 4i. `src-tauri/.gitignore`

```
# Generated by Cargo
# will have compiled files and executables
/target/
/gen/schemas
```

---

## 5. Frontend JavaScript — Tauri Integration Pattern

### Accessing the Tauri API

Since we use plain HTML (no bundler like Vite/Webpack), the Tauri API is accessed through the global `window.__TAURI__` object. This requires `"withGlobalTauri": true` in `tauri.conf.json`.

```javascript
const { invoke } = window.__TAURI__.core;
```

### Saving Data (replaces localStorage.setItem)

```javascript
async function save() {
  try {
    await invoke('save_data', {
      data: JSON.stringify({
        // all your app state here
        todos, connections, slogan, currentView, currentFilter
      })
    });
  } catch (e) {
    console.error('Save failed:', e);
  }
}

let saveDeb;
function scheduleSave() {
  clearTimeout(saveDeb);
  saveDeb = setTimeout(save, 200);
}
```

Call `scheduleSave()` after every state change — this debounces saves to avoid hammering the filesystem.

### Loading Data (replaces localStorage.getItem)

```javascript
async function load() {
  try {
    const raw = await invoke('load_data');
    if (raw) {
      const data = JSON.parse(raw);
      // restore your app state from data
    }
  } catch (e) {
    console.error('Load failed:', e);
  }
}
```

### Initialization Pattern

Since `load()` is async, the app must initialize after data is loaded:

```javascript
window.addEventListener('DOMContentLoaded', async () => {
  await load();
  render();
  // set up event listeners, etc.
});
```

### Export (native file save dialog)

```javascript
async function exportApp() {
  const data = JSON.stringify({ /* your state */ });
  await invoke('export_data', {
    data,
    filename: `appname-export-${new Date().toISOString().slice(0, 10)}.json`
  });
}
```

### Import (native file open dialog)

```javascript
async function importApp() {
  const raw = await invoke('import_data');
  if (raw) {
    const data = JSON.parse(raw);
    // restore state from data
  }
}
```

---

## 6. Building the macOS App

### The Build Problem

The AI agent runs on a **Linux machine** — it **cannot** build a macOS binary directly. You need GitHub Actions to build on a macOS runner.

### GitHub Actions Workflow

Create `.github/workflows/build.yml`:

#### For Intel Macs (x86_64)

```yaml
name: Build macOS App

on:
  push:
    branches: [main]
  workflow_dispatch:

jobs:
  build:
    runs-on: macos-latest
    steps:
      - uses: actions/checkout@v4

      - name: Setup Node.js
        uses: actions/setup-node@v4
        with:
          node-version: 22

      - name: Install Rust
        uses: dtolnay/rust-toolchain@stable
        with:
          targets: x86_64-apple-darwin

      - name: Install dependencies
        run: npm install

      - name: Build app (Intel x86_64)
        env:
          TAURI_BUNDLING_TARGET: x86_64-apple-darwin
        run: npx tauri build --target x86_64-apple-darwin

      - name: Zip macOS app
        run: |
          cd src-tauri/target/x86_64-apple-darwin/release/bundle/macos
          zip -r /tmp/App-Name-macOS.zip "App Name.app"

      - name: Upload artifact
        uses: actions/upload-artifact@v4
        with:
          name: App-Name-macOS
          path: /tmp/App-Name-macOS.zip
```

#### For Apple Silicon Macs (ARM)

```yaml
      - name: Build app (Apple Silicon)
        run: npx tauri build

      - name: Zip macOS app
        run: |
          cd src-tauri/target/release/bundle/macos
          zip -r /tmp/App-Name-macOS.zip "App Name.app"
```

#### For Universal Binary (both Intel + ARM)

```yaml
      - name: Install Rust
        uses: dtolnay/rust-toolchain@stable
        with:
          targets: x86_64-apple-darwin,aarch64-apple-darwin

      - name: Build app (Universal)
        run: npx tauri build --target universal-apple-darwin

      - name: Zip macOS app
        run: |
          cd src-tauri/target/universal-apple-darwin/release/bundle/macos
          zip -r /tmp/App-Name-macOS.zip "App Name.app"
```

### Build Process Steps

1. Push the code (including the workflow file) to the GitHub repo.
2. The push triggers the workflow automatically. Can also trigger manually via `workflow_dispatch`.
3. Wait for the build to complete (typically 5–10 minutes).
4. Download the artifact from GitHub Actions.
5. Create a GitHub Release with the ZIP file.
6. **Remove the `.github/workflows/` directory from the repo** after the build succeeds (keep the repo clean — no CI/CD leftovers).
7. Copy the ZIP into `dist/` folder in the repo for direct download.
8. Push the final clean state.

### Downloading the Artifact

```bash
# Get the latest run ID
RUN_ID=$(curl -sL -H "Authorization: token TOKEN" \
  "https://api.github.com/repos/USER/REPO/actions/runs?status=success&per_page=1" \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['workflow_runs'][0]['id'])")

# Download artifact
curl -sL -H "Authorization: token TOKEN" \
  -H "Accept: application/vnd.github+json" \
  "https://api.github.com/repos/USER/REPO/actions/runs/$RUN_ID/artifacts" \
  | python3 -c "import sys,json; [print(a['archive_download_url']) for a in json.load(sys.stdin)['artifacts']]"
```

---

## 7. Icon Creation

### Requirements
- Icons must be **RGBA format** (PNG with alpha channel). Tauri's `generate_context!()` macro validates this at compile time and will **fail to build** with RGB-only PNGs.
- macOS applies its own squircle mask. If your icon has an opaque square background, it will look wrong.

### Required Icon Files

| File | Size | Purpose |
|------|------|---------|
| `icon.png` | 1024×1024 | Master icon (RGBA) |
| `icon.icns` | Multi-size | macOS icon bundle |
| `32x32.png` | 32×32 | Small icon |
| `128x128.png` | 128×128 | Medium icon |
| `128x128@2x.png` | 256×256 | Retina medium icon |
| `icon.ico` | 256×256 | Windows icon (include even for macOS-only — Tauri requires it) |

### Generating Icons with Python

```python
from PIL import Image, ImageDraw, ImageFont

SIZE = 1024
img = Image.new('RGBA', (SIZE, SIZE), (0, 0, 0, 0))
draw = ImageDraw.Draw(img)

# Draw squircle background
PADDING = 80
RADIUS = 225
draw.rounded_rectangle(
    [PADDING, PADDING, SIZE - PADDING, SIZE - PADDING],
    radius=RADIUS, fill=(30, 30, 42, 255)
)

# Draw letter in center
try:
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 520)
except:
    font = ImageFont.load_default()
letter = "S"
bbox = draw.textbbox((0, 0), letter, font=font)
w, h = bbox[2] - bbox[0], bbox[3] - bbox[1]
x = (SIZE - w) / 2 - bbox[0]
y = (SIZE - h) / 2 - bbox[1]
draw.text((x, y), letter, fill=(255, 255, 255, 255), font=font)

img.save('icon.png')

# Generate sizes
for sz_name, sz in [('32x32', 32), ('128x128', 128), ('128x128@2x', 256)]:
    resized = img.resize((sz, sz), Image.LANCZOS)
    resized.save(f'{sz_name}.png')
```

### Creating .icns from icon.png

Use the `iconutil` tool (macOS only — so this must be done in GitHub Actions or on a real Mac):

```bash
mkdir MyIcon.iconset
sips -z 16 16     icon.png --out MyIcon.iconset/icon_16x16.png
sips -z 32 32     icon.png --out MyIcon.iconset/icon_16x16@2x.png
sips -z 32 32     icon.png --out MyIcon.iconset/icon_32x32.png
sips -z 64 64     icon.png --out MyIcon.iconset/icon_32x32@2x.png
sips -z 128 128   icon.png --out MyIcon.iconset/icon_128x128.png
sips -z 256 256   icon.png --out MyIcon.iconset/icon_128x128@2x.png
sips -z 256 256   icon.png --out MyIcon.iconset/icon_256x256.png
sips -z 512 512   icon.png --out MyIcon.iconset/icon_256x256@2x.png
sips -z 512 512   icon.png --out MyIcon.iconset/icon_512x512.png
sips -z 1024 1024 icon.png --out MyIcon.iconset/icon_512x512@2x.png
iconutil -c icns MyIcon.iconset -o icon.icns
```

On Linux, you can use `png2icns` or generate the .icns during the GitHub Actions build step.

---

## 8. GitHub Repository Setup

### Creating the Repo

```bash
curl -sL -X POST -H "Authorization: token TOKEN" \
  -H "Accept: application/vnd.github+json" \
  https://api.github.com/user/repos \
  -d '{"name":"repo-name","public":true,"description":"App description"}'
```

### Git Setup

```bash
cd project-directory
git init
git config user.name "User Name"
git config user.email "user@example.com"
git remote add origin https://TOKEN@github.com/USER/REPO.git
git add -A
git commit -m "Initial commit"
git push -u origin main
```

### Creating a Release

```bash
curl -sL -X POST -H "Authorization: token TOKEN" \
  -H "Accept: application/vnd.github+json" \
  https://api.github.com/repos/USER/REPO/releases \
  -d '{
    "tag_name": "v1.0.0",
    "name": "v1.0.0",
    "body": "Release description",
    "draft": false,
    "prerelease": false
  }'
```

Then upload the ZIP asset:

```bash
curl -sL -X POST -H "Authorization: token TOKEN" \
  -H "Content-Type: application/zip" \
  "https://uploads.github.com/repos/USER/REPO/releases/RELEASE_ID/assets?name=App-Name-macOS.zip" \
  --data-binary @App-Name-macOS.zip
```

### README Template

```markdown
# App Name ✅

A short, casual description — like you built it for yourself.

Feature highlights. No accounts, no servers, no nonsense.

![App Preview](screenshots/app-preview.png)

## Screenshots

| Light Mode | Dark Mode |
|:---:|:---:|
| ![Light](screenshots/light.png) | ![Dark](screenshots/dark.png) |

## Download (macOS)

1. Download [`App-Name-macOS.zip`](dist/App-Name-macOS.zip) from this repo (or grab it from [Releases](https://github.com/USER/REPO/releases))
2. Unzip it
3. Move **App Name.app** to your Applications folder
4. On first open: Right-click → Open (macOS security thing)

## Features

- 📋 Feature one
- 📌 Feature two
- 🌙 Auto light/dark mode
- 💾 100% local, auto-saved

## Keyboard Shortcuts

| Key | Action |
|-----|--------|
| `X` | Does something |

## Built With

- [Tauri](https://tauri.app/) + vanilla HTML/CSS/JS
- Rust backend for file persistence

## License

MIT
```

---

## 9. Critical Gotchas & Lessons Learned

These are real issues that were encountered and solved. **Read every one of them.**

### ❌ `withGlobalTauri` goes under `app`, NOT under `build`

In Tauri v2, `withGlobalTauri` is a property of the `app` section in `tauri.conf.json`. Placing it under `build` causes the error: **"Additional properties are not allowed"**. The correct placement:

```json
{
  "app": {
    "withGlobalTauri": true,   ← HERE (under "app")
    "windows": [...]
  }
}
```

**WRONG:**
```json
{
  "build": {
    "withGlobalTauri": true    ← WRONG! Will fail validation.
  }
}
```

Without `withGlobalTauri: true`, `window.__TAURI__` is undefined in the frontend, and the entire JavaScript will crash on the first line that tries to use it — meaning **no buttons work, nothing responds, the app is completely dead.**

### ❌ Intel Macs need x86_64 binary, not ARM

Building on `macos-latest` (which is now Apple Silicon / M-series) produces an ARM binary. An Intel Mac will show **"application is not supported on this Mac"** when trying to run it.

**Fix:** Use `--target x86_64-apple-darwin` flag:

```bash
npx tauri build --target x86_64-apple-darwin
```

Also set the environment variable:
```
TAURI_BUNDLING_TARGET=x86_64-apple-darwin
```

The binary output goes to `target/x86_64-apple-darwin/release/bundle/macos/` (not `target/release/bundle/macos/`).

### ❌ Icons must be RGBA format

Tauri's `generate_context!()` macro validates that all icon PNGs have an alpha channel. If you provide an RGB-only PNG (no transparency), the build will fail with a compile-time error. Always save icons as RGBA.

### ❌ `macos-13` runner may have long queue times

GitHub's `macos-13` runner (the last Intel-based runner) can get stuck in "queued" for 15+ minutes on free plans. Use `macos-latest` (ARM) + cross-compile target instead — it's faster and more reliable.

### ❌ `tauri-plugin-dialog` v2 API returns `FilePath`, not `PathBuf`

When using the dialog plugin:
```rust
let file_path = app.dialog()
    .file()
    .blocking_save_file()    // Returns Option<FilePath>, NOT Option<PathBuf>
    .ok_or_else(|| "Cancelled".to_string())?;
let path = file_path.as_path()    // Must call .as_path() to convert
    .ok_or_else(|| "Invalid path".to_string())?;
```

You **must** call `.as_path()` on the `FilePath` result. Trying to use it directly as a `PathBuf` will not compile.

### ❌ Squircle icon on macOS

If your icon has a flat opaque square background, macOS will display it with the square corners visible inside the squircle mask — it looks broken. Either:
- Make the background **transparent** (macOS applies its own squircle mask), OR
- Create a proper **superellipse / squircle** shape with rounded corners that matches the macOS icon mask

### ❌ Don't leave `devtools` feature in production

The `tauri` dependency should NOT have `features = ["devtools"]` in production builds. This opens a developer tools window that users shouldn't see:

```toml
# WRONG for production:
tauri = { version = "2", features = ["devtools"] }

# CORRECT for production:
tauri = { version = "2", features = [] }
```

### ❌ Don't forget `core:path:default` permission

If your Rust code uses `app.path().app_data_dir()`, you need the `core:path:default` permission in capabilities. Without it, the path resolution will panic at runtime.

### ❌ Remove `.github/workflows/` after build

After the GitHub Actions build succeeds, delete the workflow file from the repo. It's a build tool, not part of the project source. The user didn't ask for CI/CD.

### ❌ Don't exclude `dist/` in `.gitignore`

The `dist/` folder contains the app ZIP for direct download. Make sure `.gitignore` does NOT exclude it. Only exclude `node_modules/`, `src-tauri/target/`, `.DS_Store`, and `src-tauri/gen/`.

### ❌ Version numbers must match across files

Keep the version consistent across:
- `src-tauri/tauri.conf.json` → `"version": "1.0.0"`
- `src-tauri/Cargo.toml` → `version = "1.0.0"`
- `package.json` → `"version": "1.0.0"`

---

## 10. Auto Light/Dark Mode Pattern

### CSS Approach (preferred for Tauri apps)

```css
:root {
  --bg: #F0F2F5;
  --card: rgba(255,255,255,0.92);
  --text: #111827;
  /* ... more light mode vars ... */
}

@media (prefers-color-scheme: dark) {
  :root {
    --bg: #0E0F12;
    --card: rgba(24,26,32,0.86);
    --text: #E8EAED;
    /* ... more dark mode vars ... */
  }
}

/* Use CSS variables everywhere */
body { background: var(--bg); color: var(--text); }
.card { background: var(--card); }
```

Also add this to the HTML `<head>`:
```html
<meta name="color-scheme" content="light dark">
```

This makes the app automatically follow the system preference with zero JavaScript.

---

## 11. Frontend Architecture for a Single-File App

Since we use a single `ui/index.html` with no build tools:

- **No external fonts** — use system font stack: `-apple-system, BlinkMacSystemFont, 'SF Pro Display', 'Segoe UI', Roboto, sans-serif`
- **No CDN dependencies** — the app must work offline
- **All CSS inline** in a `<style>` block
- **All JS inline** in a `<script>` block
- **No ES modules** — plain script tags
- **No `import`/`require`** — use `window.__TAURI__` global API
- **Debounced saves** — never save on every keystroke; use a 200ms debounce
- **Async init** — wrap all initialization in `DOMContentLoaded` with `await load()`

---

## 12. App Signing Note

The app will be **unsigned** (no Apple Developer certificate). On first launch, macOS will block it. The user needs to:

1. Right-click the app → **Open** → click **Open** again in the dialog
2. Or go to **System Settings → Privacy & Security** → click **Open Anyway**

If the user wants a signed version, they need an Apple Developer account ($99/year).

---

## 13. Checklist Before Final Delivery

- [ ] HTML prototype tested and approved by user
- [ ] Tauri config: `withGlobalTauri: true` under `app` section
- [ ] Tauri config: `minimumSystemVersion` matches user's macOS
- [ ] Tauri config: `identifier` and `productName` correct
- [ ] Icons: all 6 files present and RGBA format
- [ ] Icons: proper squircle shape (no square corners visible)
- [ ] Rust backend: all commands registered in `invoke_handler`
- [ ] Rust backend: dialog plugin initialized with `.plugin()`
- [ ] Capabilities: all required permissions listed
- [ ] Frontend: `window.__TAURI__.core.invoke` used (not `localStorage`)
- [ ] Frontend: `DOMContentLoaded` with async `load()` init
- [ ] Frontend: debounced `scheduleSave()` on all state changes
- [ ] No `devtools` feature in production Cargo.toml
- [ ] Build target matches user's Mac architecture (x86_64 vs aarch64)
- [ ] `.github/workflows/` removed after successful build
- [ ] App ZIP in `dist/` folder in repo
- [ ] Screenshots in `screenshots/` folder
- [ ] README updated with real screenshots and download link
- [ ] GitHub release created with ZIP asset
- [ ] Version numbers consistent across all config files
- [ ] No leftover files: no `.DS_Store`, no `node_modules/`, no debug code
- [ ] Git remote URL includes auth token for push
- [ ] `.gitignore` does NOT exclude `dist/`
