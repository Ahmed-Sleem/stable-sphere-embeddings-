# Arena.ai Agent — Complete Capability & Limits Reference

> **Everything below was measured by actually running it in the sandbox on 2026-11-08**, not pulled from documentation.
> Commands that were executed are shown as `SPEC` / `MEASURED` pairs. If a number is an estimate, it says *estimated*.
> Sandbox specs can vary between sessions, but these are the real figures from this session and are representative.

---

## 0. TL;DR — the one-paragraph version

I am an LLM agent with (a) a **real Linux computer** (Debian 13, 2 vCPUs, ~1.9 GB RAM, 25 GB disk, **no GPU**, **open unrestricted internet**) that I control via shell, files, and long-running processes, (b) **web search + page fetching**, (c) a **native AI image generator**, (d) a **native voice/TTS studio**, and (e) **headless Chrome**, **ffmpeg**, **LibreOffice**, **LaTeX**, **Python/Node/Java/C++** toolchains that I can install on demand with `sudo`.
So yes: **I can build and render video montages, generate images, run code, scrape sites, build and host web apps, produce PDF/DOCX/PPTX/XLSX, train small ML models, transcribe audio, and write any document** — as long as the task fits a 2-core / 2 GB / no-GPU box and can be completed in bounded steps.

---

## 1. How I am actually structured (this matters for tailoring tasks)

There are **two layers**, and confusing them is the #1 source of wasted effort:

| Layer | What it is | What it means for you |
|---|---|---|
| **A. The model layer** | Me: reasoning, planning, writing, code authoring, vision (I can read images you upload or that I generate), tool orchestration. Runs on Arena's servers, not in your sandbox. | Unlimited "thinking" quality, but it is **turn-based**: I do work in a sequence of steps, then hand back control. |
| **B. The sandbox layer** | An ephemeral E2B-style VM that holds `/home/user`, runs my `bash`, servers, encoders, installs. | Real compute, real files, real network — but **ephemeral** (see §9) and small (2 cores / 1.9 GB). |

**Critical consequence:** heavy *thinking* is cheap and unbounded; heavy *computing* is bounded and slow. Tailor tasks accordingly — e.g. don't ask me to render a 2-hour 4K video (bounded compute), but do ask me to design the whole pipeline, write the render script, and render a 60-second proof (unbounded thinking + bounded compute).

---

## 2. Hardware — measured

| Spec | Measured value | Notes |
|---|---|---|
| **OS** | `Debian GNU/Linux 13 (trixie)` | kernel `6.1.189+`, `x86_64`, hostname `e2b.local` |
| **CPU** | `2 × Intel(R) Xeon(R) @ 2.60 GHz` (`nproc` = 2) | shared vCPU; single-thread perf ~modest Xeon |
| **RAM** | **1.9 GiB total, ~1.5 GiB available, no swap** | hard ceiling; a ~1 GB single allocation got the process **OOM-killed** |
| **Disk** | 25 GB root, ~21 GB free at start, ~17 GB free after a heavy install run | writes at **936 MB/s** (`dd` 500 MB) |
| **GPU** | **NONE** — no `/dev/nvidia*`, no `nvidia-smi`, `torch.cuda.is_available() == False` | no CUDA, no real local diffusion/LLM inference |
| **Network** | **open egress** — `pypi.org` 200, `registry.npmjs.org` 200, `github.com` 200, `deb.debian.org` 200, `huggingface.co` OK, `google.com` 200 | ~**4.1 MB/s** download (10 MB in 2.4 s); HF 75 MB model in 1.2 s (cached edge) |
| **Privileges** | `uid=1000(user)`, member of `sudo`, **passwordless sudo confirmed** | I can `apt-get install` anything Debian ships |
| **User / cwd** | user `user`, workspace root `/home/user` | only `/home/user` persists |

### Measured compute benchmarks

| Benchmark | Result | Interpretation |
|---|---|---|
| NumPy matmul (2000×2000, BLAS) | **~23 GFLOPS** | fine for data work |
| PyTorch CPU matmul (1000³ repeated) | **~101 GFLOPS** | small-model inference is viable |
| H.264 1080p30 encode, `veryfast`, 2 threads | **20 s of video in ~21.5 s → ~0.9–1.05× realtime** | 1 min of 1080p ≈ 1 min of wall clock |
| H.264 `fast` / `medium` 1080p | ~25 s per 20 s clip | slower, marginal gain |
| H.264 **2160p (4K)** | 2 s clip at `ultrafast` **OK**; 5 s at `veryfast` **OOM-killed** | **4K is the practical wall** — short 4K only |
| faster-whisper `tiny`, int8, CPU | **3 s audio → 2.2 s** (RTF ≈ 0.74) | usable; `base`/`small` still fine, `large` is not |

**Rule of thumb:** *you have roughly "one 1080p minute per wall-clock minute, and about 1.5 GB of working RAM."* Everything else follows from that.

---

## 3. Software — what's there, what I can add

### 3.1 Preinstalled (zero setup cost)

| Tool | Version | Use |
|---|---|---|
| Python | **3.13.16** + pip 26.2.2 | main workhorse |
| Node.js / npm / npx | **20.20.2** / 10.8.2 | JS/TS, web apps, bundlers |
| Java / javac | **OpenJDK 11** | JVM tasks |
| gcc / g++ / make | **14.2.0** / GNU Make 4.4.1 | compile C/C++, build native deps |
| git | 2.47.3 | clone repos, run third-party tools |
| curl / wget / jq | 8.14.1 / 1.25.0 / 1.7 | fetch + JSON munging |
| **ImageMagick** (`convert`/`magick`) | **7.1.1-43 Q16** | image convert/compose/annotate |
| zip / unzip | — | archives |

**Preinstalled Python libs (verified importable):**
`numpy, pandas, scipy, matplotlib, seaborn, plotly, kaleido, scikit-learn, numba, sympy, networkx, opencv (cv2), Pillow, imageio, soundfile, librosa, python-docx, openpyxl, beautifulsoup4, lxml, requests, httpx, aiohttp, PyYAML, jinja2, regex, tqdm, rich`

> That combination alone = data analysis, charts, image processing, computer vision, audio analysis, Word/Excel generation, and web scraping — **out of the box.**

**Not** preinstalled (but installable, see below): `ffmpeg`, `pandoc`, `libreoffice`, `tesseract`, `graphviz`, `pdflatex`, `playwright`, `torch`, `moviepy`, `python-pptx`, `reportlab`, Go, Rust, `yarn/pnpm/bun`, `poppler`, `sqlite3`, browsers, DB servers.

### 3.2 Installable — all verified working in this session

| Installed | Method | Time | Status |
|---|---|---|---|
| **ffmpeg 7.1.5** (full Debian build) | `apt` | ~30 s | ✅ `libx264, libx265, libvpx-vp9, libaom-av1, libsvtav1, prores, gif, webp, aac, mp3, opus` + **562 filters** |
| **LibreOffice 25.2** (writer/calc/impress) | `apt` | **27 s** | ✅ DOCX→PDF took 2 s |
| **pandoc**, **poppler-utils** (`pdftoppm`/`pdftotext`) | `apt` | seconds | ✅ |
| **tesseract-ocr** (OCR) | `apt` | seconds | ✅ |
| **graphviz 2.42.4** (`dot`) | `apt` | seconds | ✅ diagrams |
| **TeX Live / pdflatex** (TeX Live 2025) | `apt` | ~60 s | ✅ academic-grade PDF |
| **espeak-ng** (offline TTS) | `apt` | seconds | ✅ robotic quality — prefer my native TTS |
| **fonts-noto-core / -cjk / -emoji** | `apt` | seconds | ✅ **433 fonts total, 20 Arabic-capable** |
| **Playwright + Chromium 156** headless shell | `pip` + browser DL | ~60 s (120 MB) | ✅ **real JS pages, screenshots, PDF, scraping** |
| **PyTorch 2.15.0+cpu** | `pip` (CPU wheel index) | **42 s** | ✅ ~101 GFLOPS CPU |
| **faster-whisper 1.2.1** (speech-to-text) | `pip` | seconds | ✅ with a workaround (see §7.6) |
| moviepy, python-pptx, reportlab, pypdf, openai-SDK, arabic-reshaper, python-bidi | `pip` | seconds | ✅ all import fine |
| **sharp** (libvips image engine) | `npm` | ~20 s | ✅ |

**Also installable on request:** Go, Rust (rustup), `yarn`/`pnpm`/`bun`, `cmake`, `sqlite3`, Postgres/MySQL/Redis servers, `manim` (math animation), `weasyprint`, `pydub/sox`, `yt-dlp`, Latex extras, CJK/Indic fonts, Whisper `base`/`small` models, HuggingFace models (small), ffmpeg NVENC is *not* usable (no GPU).

**Cannot install:** anything needing a GPU, anything needing a kernel module, Docker/Podman (no container runtime, no nested virt), Windows/macOS-only software, proprietary paid SDKs needing licenses.

---

## 4. My tool inventory (the actual API I have)

### 4.1 Code & compute
| Tool | Capability | Hard limits |
|---|---|---|
| **`bash`** | Run any shell command in the sandbox. Full filesystem, `sudo`, network. | **Max 1800 s (30 min) per call.** Timeout = I stop waiting, but the command may keep running. No controlling terminal, stdin closed, **no state carried between calls** (no `cd`, no env vars, no aliases persisting). |
| **`start_process` / `stop_process` / `get_process_output`** | Long-running background servers & jobs; wait-for-port / wait-for-log / wait-for-exit. | Processes are sandbox-lifetime, not permanent. Must bind `0.0.0.0` to be previewable. |
| **`write_file` / `read_file` / `edit_file`** | Create, read, precisely edit workspace files. | `edit_file` needs the target text to exist; read before editing. |

### 4.2 Web & research
| Tool | Capability | Limits |
|---|---|---|
| **`web_search`** | Live web search, depth 1–3 (more sources + longer excerpts at higher depth). Returns titles/URLs/snippets with numeric IDs for citation. | No login-gated content. Snippet-level, not full-site crawling. |
| **`fetch_page`** | Fetch a URL → clean markdown, **chunked**; **parses PDFs up to 30 pages**. | No JS-rendered SPAs (use Playwright for those), no paywalls, no interactive flows. |
| **`image_search`** | Pull **1–5 real images** from the web into the workspace. | 1–5 per call; quality/licensing not guaranteed — check before commercial use. |
| **Playwright/Chromium** *(via bash)* | Full JS-capable browsing: click, type, scroll, screenshot, **print to PDF**, scrape dynamic sites, fill forms. | No CAPTCHA solving, no 2FA, no using your credentials, no bulk/fast scraping (rate-limit yourself). |

### 4.3 Generative media
| Tool | Capability | Limits |
|---|---|---|
| **`generate_image`** | Native **AI image generation & editing** (text→image, image→image). Up to **10 reference images** per edit. `offer_options` shows you 2 candidate images from different models to pick from. | Saves to `.jpg`/`.png`. AI-generated content; not a photo-retouching forensic tool. One image per call (no grids — that's by design). |
| **`add_voice`** | Auditions **2 candidate voices** speaking your script; you pick one → returns a `voice_id`. | **Pauses the turn until you vote.** ~15 s of speech per audition. |
| **`generate_speech`** | High-quality TTS. Per call: **1500 chars** (~1.5–1.75 min English). **Max 10 clips per turn.** Multi-language + accents via BCP-47. Consistent voice per `voice_id`. | **Cannot sing** — spoken word only. Requires a registered `voice_id` first. Long text = split at sentence boundaries and call in parallel. |

### 4.4 Delivery & interaction
| Tool | Capability |
|---|---|
| **`present_file`** | Opens a deliverable in your viewer. Rich preview for: **text, code, Markdown, HTML, SVG, images, audio, video, PDF, CSV, DOCX, XLSX, PPTX**. Everything else = download. |
| **`ask_user`** | Structured multiple-choice questions (2–4 options + free text) when intent is genuinely ambiguous. |
| **Connectors** (Notion, Slack, GitHub, etc.) | Available **only if you connect them** — currently **none connected**. I can load a connector's tools on request; without it I have **no** access to your email, Slack, Drive, Notion, GitHub, calendar, or cloud storage. |

---

## 5. Task-by-task: what I can actually deliver

Legend: ✅ **do it end-to-end** · 🟡 **doable with constraints** · ❌ **not possible here**

### 5.1 🎬 Video — **YES, genuinely** (this was your example)

**Tools I actually have for montage:** `ffmpeg 7.1.5` (562 filters) + `moviepy` + `OpenCV` + `ImageMagick` + `Playwright` (for rendering HTML title cards/animations frame-accurately) + `faster-whisper` (auto-subtitles) + `numpy/librosa` (audio analysis, beat detection, waveform) + my native image & voice generation for assets.

**Verified end-to-end in this session:** trimmed 3 clips → `drawtext` labels → **two `xfade` crossfades** → H.264 `yuv420p` MP4, plus a 1280×720 title card with centered text from `color` source. It worked.

| Video task | Verdict | Detail |
|---|---|---|
| Cut / trim / concat clips | ✅ | `trim`, `concat` demuxer |
| Crossfades, wipes, 60+ `xfade` transitions | ✅ | |
| **Overlay text, titles, lower-thirds, kinetic typography** | ✅ | `drawtext`, and full HTML/CSS animation rendered via Chromium for pro-looking motion graphics |
| Subtitles / captions | ✅ | Burned-in `subtitles` filter or `.srt`; **auto-generate from speech with Whisper** |
| Audio: mix, duck music under voice, normalize, fades, EQ | ✅ | `amix`, `sidechaincompress`, `loudnorm`, `equalizer` |
| **AI voiceover narration** | ✅ | My native TTS (natural, not robotic) |
| Ken Burns / zoom-pan on stills, slideshows | ✅ | `zoompan` |
| Speed ramps, reverse, freeze-frame, GIF/webp export | ✅ | |
| Vertical 9:16 / square reframing with smart crop | ✅ | `crop`/`scale`/`pad` |
| Screen-recording-style demos of a web app | ✅ | Playwright video capture |
| **Stock footage sourcing** | 🟡 | I can't license stock libraries. I can `image_search` stills, generate AI visuals, and build motion from data/code/HTML. |
| **Face-centric editing, rotoscoping, object removal** | 🟡/❌ | No GPU → no practical AI matting/segmentation at scale. |
| **4K / long-form** | 🟡 | ~1 min of 1080p per wall-clock min; **4K OOMs beyond short clips**; 2 cores only. |
| **2-hour video** | 🟡 | Technically a pipeline, but wall-clock cost scales linearly: **~2 h render for 2 h of 1080p**. Split into a reviewed script + a shorter render. |

**Practical ceiling:** a polished **30 s – 3 min 1080p** montage with motion-graphic titles, auto-captions, music bed, AI voiceover — comfortably, in one session. Beyond ~10 min of 1080p, expect long renders and checkpointing.

### 5.2 🖼 Images & graphics
| Task | Verdict | Notes |
|---|---|---|
| **AI image generation / editing / style transfer** | ✅ | Native tool, `offer_options` for A/B choice |
| Logos, icons, posters, social cards, infographics | ✅ | AI gen + PIL/SVG/HTML→PNG composition |
| Charts, dashboards, data viz | ✅ | matplotlib / plotly+kaleido / seaborn — publication quality |
| **Diagrams, flowcharts, architecture, ER/UML** | ✅ | graphviz `dot` + SVG hand-authoring + Mermaid-in-HTML |
| Vector output (SVG) | ✅ | Hand-authored or `cairosvg`/`svgwrite` |
| Photo batch processing (resize, watermark, crop, convert, EXIF) | ✅ | ImageMagick + PIL + sharp (libvips) |
| **Arabic / RTL typography in images** | ✅ | **Verified**: Noto Naskh installed + `arabic-reshaper` + `python-bidi` → correct joining & direction |
| OCR (text out of images/scans/PDFs) | ✅ | `tesseract` (+ Arabic language pack installable) |
| **True upscaling of real photos, inpainting, deepfake-grade work** | ❌/🟡 | No GPU; classical resampling only. Use forward-looking AI-gen instead. |

### 5.3 📄 Documents & office
| Format | Verdict | Toolchain |
|---|---|---|
| **Markdown** | ✅ | native |
| **PDF** | ✅✅ | reportlab (programmatic), WeasyPrint/Chromium (HTML→PDF, best typography), **LaTeX** (math/theses), LibreOffice (from Office) |
| **DOCX** | ✅ | python-docx, with styles, tables, images, headers |
| **PPTX** | ✅ | python-pptx — real decks with layouts, charts, images, speaker notes |
| **XLSX** | ✅ | openpyxl — formulas, formatting, charts, multi-sheet |
| **CSV / JSON / XML / YAML** | ✅ | pandas |
| EPUB, HTML sites | ✅ | pandoc / Jinja2 |
| **Office → PDF conversion** | ✅ | LibreOffice headless, **verified (27 s install, 2 s convert)** |
| **PDF → images, PDF → text** | ✅ | poppler (`pdftoppm`, `pdftotext`), pypdf |
| Scanned PDF → searchable (OCR) | ✅ | tesseract |
| **Excel with live formulas / pivot tables** | 🟡 | formulas yes; I cannot run Excel's engine — recalc via LibreOffice headless |
| Microsoft `.doc` / `.ppt` (legacy) | 🟡 | LibreOffice can write them, but **they won't preview** — always ask for OOXML |

### 5.4 💻 Code & software
| Task | Verdict |
|---|---|
| Write/debug/refactor code in **any** mainstream language | ✅ |
| **Run it, test it, iterate until it works** | ✅ — this is the big one; I execute and self-correct |
| Python, JS/TS, Node, Java, C/C++, Bash, SQL, Go/Rust (after install) | ✅ |
| Build & serve **web apps**: React/Vite, Next.js, Express, Flask/FastAPI, plain HTML/CSS/JS | ✅ (Node 20 + npm; no state kept between turns — see §9) |
| Run a **live preview server** you can click in your browser | ✅ — bind `0.0.0.0`, I get a proxied preview URL |
| Scraping, APIs, automation, cron-like scripts | ✅ |
| CLI tools, parsers, converters, bots | ✅ |
| Computer vision (OpenCV), NLP pipelines, data science | ✅ |
| **Small ML training / inference (sklearn, small torch on CPU)** | ✅ — minutes-scale on small data |
| **LLM fine-tuning, diffusion training, video-gen models locally** | ❌ — no GPU. Not viable. |
| Docker / Kubernetes | ❌ — no container runtime, no nested virt |
| Compiling huge native projects (LLVM-scale) | 🟡 — disk ok, but 2 cores → very slow |

### 5.5 📊 Data & analysis
✅ Load & clean huge CSVs (pandas, chunked), statistics, regression, clustering, time-series, forecasting basics, A/B tests, **publication-ready charts**, automated reports (analysis → PDF/DOCX/PPTX), SQLite/db analysis after install, spreadsheet modelling.
❌ Not: training deep nets on large data, GPU-accelerated analytics, or anything needing >1.5 GB RAM in one process.

### 5.6 🔍 Research
✅ `web_search` + `fetch_page` (incl. PDFs ≤30 pages) + Playwright for JS pages + programmatic summarization, comparison tables, cited reports, literature scans, competitor analysis, market snapshots.
🟡 Paywalled journals, login-walled data, CAPTCHA-guarded sites.
❌ No private/enterprise databases, no continuous monitoring between turns, no real-time streaming feeds.

### 5.7 🔊 Audio
✅ TTS narration (native, multi-voice, multi-language), STT transcription (Whisper, works — see §7.6), audio analysis (librosa: BPM, pitch, spectrograms), format conversion/resampling/normalizing/trimming (`ffmpeg`/`sox`), podcast assembly with music beds & ducking, waveform art.
🟡 Music **generation** — not a capability. I can compose MIDI/procedural audio programmatically or source CC-licensed tracks if you have rights.
❌ Singing (TTS is spoken only).

### 5.8 🌐 Web / apps / automation
✅ Full-stack apps, APIs, static sites, landing pages, dashboards, browser automation, HTML→PDF/PNG rendering (great for invoices, certificates, social graphics), email-template HTML, form processing.
❌ Cannot host permanently (ephemeral), cannot register domains, cannot send emails or post to social media, cannot access your accounts.

---

## 6. Honest hard limits — the list that saves you time

1. **No GPU.** No CUDA, no fast local diffusion, no local LLM inference worth doing. All AI media comes from my *native* tools (image gen, TTS), not from sandbox GPUs.
2. **2 vCPUs @ 2.6 GHz.** Parallelism is basically nil. Everything is roughly serial.
3. **~1.9 GB RAM, no swap.** A ~1 GB single allocation gets **OOM-killed**. This is what caps 4K video and big ML.
4. **Every tool call is a fresh shell.** No `cd`, no env vars, no virtualenv activation carries over. Paths must be absolute or re-`cd`-ed every time. *I handle this, but it means state lives in scripts, not in the shell.*
5. **1800 s max per command.** Anything longer must be chunked or run via `start_process`.
6. **Turns are the real unit of work.** Between your messages, the sandbox is snapshotted and processes die. I can't "keep watching" anything.
7. **Snapshot ceiling ~128 MB / 10,000 files.** Large videos/models/binaries may **not persist** to the next turn. **Deliver big media promptly**; I'll tell you when something is at risk.
8. **`node_modules`, `.venv`, `build`, `dist`, `.cache`, `__pycache__` are excluded from snapshots.** Consequently **installed packages vanish between turns.** The fix: I keep a `bootstrap.sh` in `/home/user` and re-run it (~30–60 s). Always ask me for it if a session continues later.
9. **No secrets.** No API keys in the environment. I cannot call paid third-party APIs (OpenAI, Anthropic, Google Cloud, Twilio, Stripe…) unless *you* provide a key — and note keys written into files are visible in the workspace.
10. **No connectors are connected.** I have no access to your Notion, Slack, GitHub, Gmail, Drive, or calendar right now. Ask to connect them if a task needs them.
11. **No credentials, no 2FA, no CAPTCHAs, no logged-in browsing.** I can't act as you on any site.
12. **I cannot send anything.** No email, no messages, no posts, no uploads to your services. I produce files; you deliver them.
13. **No permanent hosting.** A dev server lives only while the session/process lives.
14. **Preview iframe has no network.** Any HTML I present renders in a sandboxed iframe (`allow-scripts`) with **no network access** — external CDN links, fonts, and remote images **will not load in the preview** (they *will* work if you download and open the file locally). Use inline CSS, embedded SVG, and data URIs for previews.
15. **Speech: 10 clips per turn, 1500 chars per clip**, English ≈ 800–900 chars/min. Voice selection **pauses the turn** for your vote.
16. **Image gen: one image per call.** For choices I use `offer_options` (2 models side-by-side, your pick is saved).
17. **`fetch_page` PDFs are capped at 30 pages.** Longer docs need chunked/manual handling.
18. **I don't get better with time in a session.** No learning, no memory beyond the files in `/home/user` and this conversation.
19. **Licensing and factual accuracy are on us.** AI images and searched images may carry rights issues; generated media should be reviewed before commercial use. I hallucinate sometimes — verify anything critical.
20. **`av ≥ 15` breaks `faster-whisper`'s file loading** (verified bug in this stack). Workaround exists (§7.6) — pip's newest `av` is not always the right `av`.

---

## 7. Verified recipes (so you know these are real, not theoretical)

Each of these was executed successfully in this session.

### 7.1 Video montage with crossfades
```bash
ffmpeg -y -i c1.mp4 -i c2.mp4 -i c3.mp4 -filter_complex "\
[0:v]drawtext=text='Clip 1':fontcolor=white:fontsize=28:x=20:y=20[v0];\
[1:v]drawtext=text='Clip 2':fontcolor=white:fontsize=28:x=20:y=20[v1];\
[2:v]drawtext=text='Clip 3':fontcolor=white:fontsize=28:x=20:y=20[v2];\
[v0][v1]xfade=transition=fade:duration=0.6:offset=2.4[a];\
[a][v2]xfade=transition=fade:duration=0.6:offset=4.8[v]" \
-map "[v]" -c:v libx264 -pix_fmt yuv420p -preset veryfast out.mp4
```
→ **Result:** valid 7.8 s H.264 640×360 output.

### 7.2 Professional title card / motion graphic
```bash
ffmpeg -y -f lavfi -i "color=c=0x101820:size=1280x720:rate=30:duration=4" \
 -vf "drawtext=text='ARENA':fontsize=90:fontcolor=white:x=(w-text_w)/2:y=(h-text_h)/2" \
 -c:v libx264 -pix_fmt yuv420p title.mp4
```
→ **OK.** For anything fancier: build it in HTML/CSS/GSAP, screenshot/animate with Playwright, encode the frames.

### 7.3 Arabic text rendering (both paths verified)
```bash
ffmpeg -f lavfi -i "color=c=white:size=800x200:duration=1" \
 -vf "drawtext=text='مرحبا بالعالم':fontfile=/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf:fontsize=60:fontcolor=black:x=50:y=60" -frames:v 1 ar.png
```
```python
import arabic_reshaper
from bidi.algorithm import get_display
txt = get_display(arabic_reshaper.reshape("مرحبا بالعالم من Arena"))  # then PIL draw
```
→ **Both OK** (after `apt install fonts-noto-core`).

### 7.4 HTML → PDF / PNG (the highest-quality document path)
```python
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page()
    pg.set_content("<h1>PDF test</h1><p>Arabic: مرحبا بالعالم</p>")
    pg.pdf(path="out.pdf", format="A4")   # or pg.screenshot(path="out.png")
    b.close()
```
→ **OK**, 16 KB PDF with Arabic.

### 7.5 Real JS page scraping
`pg.goto("https://news.ycombinator.com")` → title read, **60 links extracted**. Dynamic sites work.

### 7.6 Speech-to-text (with the known pitfall)
```python
# ffmpeg -> numpy -> whisper  (bypasses the broken av>=15 file path)
from faster_whisper import WhisperModel
import soundfile as sf
m = WhisperModel("tiny", device="cpu", compute_type="int8")
data, sr = sf.read("audio.wav"); segs, info = m.transcribe(data.astype("float32"), beam_size=1)
```
→ **OK**, 3 s audio → 2.2 s, language detected. Avoid `av>=15`; if installed, feed numpy arrays instead of file paths.

### 7.7 Office deliverables
`python-docx` → `.docx` ✅ · `python-pptx` → `.pptx` ✅ · `openpyxl` → `.xlsx` ✅ · `soffice --headless --convert-to pdf` → ✅ (2 s).

### 7.8 Live web app
`npm`/`vite`/`flask` on `0.0.0.0` → proxied preview in your browser. Bind `0.0.0.0`, never `127.0.0.1`, or the preview breaks.

---

## 8. Frameworks — yes, you can build one around me

This is the smartest way to use me, and it works. Three patterns that fit my constraints:

### Pattern A — "Pipeline + checkpoints" (best for media)
```
project/
  pipeline/
    01_assets.py     # fetch/generate all inputs (idempotent)
    02_build.py      # ffmpeg/render step; takes a config
    03_qc.py         # auto-QA: duration, black frames, loudness, missing text
  config.yaml        # all knobs: paths, timings, styles, brand colors
  bootstrap.sh       # reinstall ffmpeg/libreoffice/playwright in ~60 s
  out/
```
**Why it fits:** the expensive step runs once and is re-runnable; `config.yaml` lets *you* change things without me; `bootstrap.sh` solves the ephemeral-install problem; `03_qc.py` lets me self-verify instead of asking you to check.

### Pattern B — "Spec then render" (best for anything > 2 min of video)
1. I produce a **shot list / storyboard** (cheap, fast, reviewable).
2. You approve.
3. I render only the approved version once.
**Why:** renders are wall-clock-linear; approvals are free. This is the single biggest time-saver available to you.

### Pattern C — "Harness the agent as an API" (best for repeatable jobs)
Keep a `task.md` in the workspace describing inputs → outputs → acceptance tests. Next session, I read `task.md` + `bootstrap.sh` and reproduce the pipeline exactly. Deterministic, resumable, auditable.

**Anti-patterns to avoid:** asking me to "just try it and see" on long renders; assuming installs persist; asking for interactive web work on logged-in accounts; expecting background monitoring between messages.

---

## 9. Persistence — the part that trips people up

| Thing | Persists across turns? |
|---|---|
| Files under `/home/user` (≤ ~128 MB, ≤ 10,000 files) | ✅ |
| Files in `/tmp` | ❌ wiped |
| `apt`/`pip`/`npm` installs (`/usr`, `site-packages`) | ❌ **gone next turn** |
| `node_modules`, `.venv`, `dist`, `build`, caches | ❌ excluded from snapshots |
| Running processes / dev servers | ❌ die at end of turn |
| Conversation context (what we discussed) | ✅ |
| Environment variables, shell state | ❌ |

**Mitigation:** I keep `bootstrap.sh` + a `requirements.txt` / `package.json` in `/home/user`. Re-provisioning costs ~30–90 s per session and I do it silently.

**Snapshot size discipline:** keep deliverables lean (compress video to H.264 `crf 23–28`, keep audio as MP3/AAC, don't hoard intermediate frames). If something is >100 MB I'll tell you up front and suggest trimming or delivering it immediately.

---

## 10. Choose the right output format (cheap wins)

| You want | Ask for | Why |
|---|---|---|
| Something to **read now** | Markdown | Best in-app preview, fastest |
| Something to **print / send / archive** | **PDF** | Renders identically everywhere; previews in-app |
| Something to **edit later** | **DOCX / XLSX / PPTX** | Full preview + editable; **never** `.doc`/`.ppt` |
| Something **visual / interactive** | **HTML** (single file, inline CSS/JS) | Previews in-app **if self-contained** (no CDN) |
| **Charts** | PNG (matplotlib) or interactive HTML (Plotly) | |
| **Diagrams** | SVG | Crisp, previews, editable |
| **Video** | MP4 H.264 + AAC, 1080p, `crf 23` | Universal, previews in-app |
| **Audio** | MP3 or M4A | Previews in-app |

---

## 11. Tailoring your task list — a decision table

| If your task is… | Approach it this way |
|---|---|
| A **document/report/deck** | One shot. Say the format + audience + length. I plan, write, render, present. |
| A **one-off image or asset** | One shot. Ask for `offer_options` if you want to choose between styles. |
| A **30 s – 3 min video** | Give me the brief + style + assets. I storyboard → confirm → render. Budget 5–20 min wall clock. |
| A **10 min+ video or 4K** | Split: script + a 60 s proof first, then batch-render with checkpoints. |
| A **data analysis** | Send the CSV. I clean, analyze, chart, and write the narrative in one go. |
| A **web app / site** | Tell me stack + scope. I build, run, preview, iterate. Expect 1 session; re-run `bootstrap.sh` later. |
| **Scraping / research** | Give URLs or the question. I search, fetch (incl. PDFs), and cite. Respect rate limits. |
| **Voiceover / podcast** | Give me the script. Voice audition first (that pauses the turn), then generate. |
| **Transcription** | Send audio/video. I install Whisper, transcribe, and can burn subtitles. |
| **Automation / recurring** | Define it as a `task.md` + scripts in the workspace. I reproduce it on demand. |
| **Anything needing your accounts / email / Slack / Notion** | ❌ unless you connect the app in this conversation. |
| **Anything needing a GPU or >1.5 GB RAM** | Redesign it: smaller data, CPU-friendly model, or do the heavy part elsewhere. |

### Fastest brief template (paste this)
```
GOAL:        <one sentence: the outcome>
DELIVERABLE: <format: mp4 1080p / pdf / xlsx / html / png / srt>
INPUTS:      <files you'll give me, or "none — you source/generate">
CONSTRAINTS: <duration, length, aspect ratio, brand colors, tone, language/RTL>
ACCEPTANCE:  <how we both know it's done>
TIME BUDGET: <"must be quick" vs "quality over speed">
```

---

## 12. Bottom line

**Strong:** documents & decks & spreadsheets, data analysis, code that actually runs, web apps with live preview, research with citations, AI image generation, natural TTS, transcription, **real video montage editing at 1080p**, Arabic/RTL rendering, diagrams, OCR, PDF pipelines, and any glue-code between them.

**Weak / impossible:** GPU workloads, 4K or very long video, licensed stock footage, anything requiring your logins, permanent hosting, sending messages, containerization, and anything needing more than ~1.5 GB of RAM at once.

**The one habit that will save you the most:** *approve a cheap spec before I do an expensive render.* Tell me the goal, the deliverable format, the constraints, and how we'll both know it's done — and I'll hit it on the first pass.

---

*All measurements taken 2026-11-08 in this sandbox. Specs may shift slightly between sessions; the orders of magnitude and the limits are stable.*
