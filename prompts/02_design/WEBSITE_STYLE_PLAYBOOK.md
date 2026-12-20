# WEBSITE STYLE PLAYBOOK

<!-- RELIABILITY-CHUNKING-HEADER -->
> **Mandatory Execution Standard — Reliability & Chunking**
> Always follow the two standalone originals alongside this file: `../00_core/AGENT_FAILURE_AVOIDANCE_PLAYBOOK.md` and `../00_core/chunking mechanism.md`.
> 1. **Checklist first:** turn every explicit and implied requirement into an atomic checklist before acting.
> 2. **Evidence over memory:** never assume, fabricate, or claim a check/read/test passed without real tool proof.
> 3. **Chunked execution (R-D-C-X):** **R**ead relevant rules & inputs for the chunk → **D**o it completely (no stubs) → **C**heck manually & mechanically → **X**ross-check dependencies; advance only after verification passes.
> 4. **Whole-work review & honest receipt:** review the full result end-to-end; report files opened/skipped, commands run, diff scope, and any open gaps before declaring done.
<!-- /RELIABILITY-CHUNKING-HEADER -->

### "Ultra-minimal, bright, frosted-glass, one-accent, elegant-motion" websites

**Audience of this file:** an AI coding agent. Follow it literally. Do not improvise on the RULES. Improvise only inside the CREATIVE SLOTS (section 9).
**Goal:** build any kind of website (university, portfolio, shop, product landing page, blog, dashboard) in ONE consistent look: very clean, mostly white, one accent colour, frosted-glass details, big bold type, and complex but elegant animations.

> If a rule here conflicts with your habits, the rule wins. If the user's request conflicts with a rule, the user wins, but tell the user in one line.

---

## 0. HOW TO USE THIS FILE (read first)

1. Read sections 1 to 4 completely before writing any code. They are the law.
2. Fill the **Project Brief** (section 2) with the user's information. If something is missing, make a sensible assumption, write it down in one line, and continue. Do not stop to ask unless there is no subject at all.
3. Build in the order of section 12 (Build Procedure).
4. Before saying "done", run every check in section 13 (QA Checklist). Fix what fails.
5. Copy the code snippets in sections 6 to 8 instead of inventing your own. They are tested.

---

## 1. THE PHILOSOPHY (why it looks like this)

| Principle | Meaning in practice |
|---|---|
| **Bright and quiet** | Background is white or near-white. Greys are very light. The page must feel airy. Lots of empty space. |
| **One accent colour** | Exactly ONE saturated colour (the brand colour). Everything else is black, white, and greys. The accent is used sparingly: a dot, an underline, a hover fill, a progress bar, one button. |
| **Typography is the decoration** | Huge, heavy, tightly-spaced Inter headlines do the visual work. Not photos, not gradients, not shadows. |
| **Glass, not glow** | Frosted glass (blur) is used only on floating things: the menu pill, overlays, small floating cards. Never on big sections. |
| **Flat, not gradient** | No gradients for decoration. Solid colours only. (A gradient is allowed only inside 3D-looking illustrations or as a tiny technical need.) |
| **Motion = elegance** | Every hover, open and close is animated slowly and smoothly (0.6s to 1.1s, ease-out curves). Nothing snaps. Nothing bounces wildly (except the close button spring). |
| **Interaction in the intro** | The intro (first screen) is where the "wow" is: something moves, reacts to the cursor, or tells a tiny story. The rest of the site is calm. |
| **Honesty** | Never invent claims. Demo data is allowed but must be clearly demo. Respect the content rules of the project. |

**One-sentence test:** "If I screenshot any section, does it look like an expensive, calm, modern product site with one accent colour?" If not, remove things until it does.

---

## 2. PROJECT BRIEF (fill this before coding)

Copy this block, fill every line. Keep it at the top of your working notes.

```
PROJECT NAME:            (exact spelling, e.g. "RIGHT FURNITURE", "Wssalny")
WHAT IT IS (1 sentence):
AUDIENCE:
LANGUAGE(S) / DIRECTION:  (English LTR by default. Arabic = RTL, see section 11)
ACCENT COLOUR (hex):      (see 3.2 how to choose)
ACCENT-ON-WHITE TEXT HEX: (a darker version of the accent, for small text)
MOOD WORDS (3):           (e.g. "calm, premium, trustworthy")
PAGES / SECTIONS NEEDED:  (list, see section 5)
INTRO TYPE:               (pick ONE from section 9.1)
CARD TYPE(S):             (pick from section 7: text card / media card / data-sheet card)
CONTENT SOURCE:           (user's text, repo, URL. Copy real content, never lorem ipsum)
ASSETS AVAILABLE:         (images, 3D models, logo; or "none, use drawn illustrations")
CONTENT RULES / LEGAL:    (claims that must NOT be made)
DELIVERABLE:              (single .html file by default)
```

---

## 3. DESIGN TOKENS (use these exact variables)

### 3.1 CSS variables (paste at the top of the stylesheet)

```css
:root{
  /* neutrals: very light, slightly tinted toward the accent family or neutral */
  --bg:#fbfbfa;      /* page background */
  --g1:#f3f3f1;      /* panel / card background */
  --g2:#e7e7e4;      /* hairlines, filled bars, hover panel */
  --g3:#cfcfcb;      /* borders on buttons, disabled */
  --ink:#0b0b0f;     /* main text, dark buttons */
  --ink2:#5c5c63;    /* secondary text */
  --ink3:#9d9da3;    /* labels, captions, placeholders */
  --line:#e7e7e4;    /* 1px dividers */
  /* the ONLY colours */
  --acc:#2E4BFF;     /* ACCENT: replace with brand colour */
  --accd:#2E4BFF;    /* accent for small TEXT on white (must be dark enough: contrast >= 4.5:1) */
  --tint:#e8ecff;    /* very light accent tint for hover fills and soft panels */
  /* layout */
  --pad:clamp(18px,4vw,56px);   /* side padding of everything */
  color-scheme:light;
  box-sizing:border-box;
}
*,*::before,*::after{box-sizing:border-box;margin:0}
html{scroll-behavior:smooth;scroll-padding-top:90px}
body{font-family:Inter,system-ui,-apple-system,"Segoe UI",sans-serif;background:var(--bg);color:var(--ink);
  -webkit-font-smoothing:antialiased;letter-spacing:-.015em;overflow-x:hidden}
a,button{color:inherit;text-decoration:none;font:inherit;border:0;background:none;cursor:pointer}
img{display:block;max-width:100%}
```

### 3.2 How to choose the accent colour (follow in order)
1. If the user gave a hex or logo colour, use it exactly.
2. Else sample the dominant saturated colour from the logo/artwork (Python Pillow: take the most frequent pixel with saturation > .6 and value > .6).
3. Else pick by mood: trust/tech = cobalt `#2E4BFF`; luxury = antique gold `#B8923A`; nature/safety/payments = green `#00D678`; warm/home = clay `#C8532B`; energy = red `#EB232B`.
4. Make `--tint` = the accent mixed 90% with white. Make `--accd` darker so small text passes contrast.
5. **Tint the neutrals slightly toward the accent** only if it looks better (gold project uses warm greys `#f2efe8`, green project uses `#f2f5f3`). Pure grey is always acceptable.
6. **Dark text on bright accents.** If the accent is light/bright (green, gold, yellow), the text on top of it is `--ink`, not white.

### 3.3 Typography
- Font: **Inter** only. Load: `<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">`. Always keep the fallback stack shown above.
- Optional second font ONLY for tiny labels in retro/pixel projects: "Silkscreen". Never for body text.
- Sizes (always `clamp`, never fixed on big text):

| Role | CSS |
|---|---|
| Hero H1 | `font-size:clamp(46px,7vw,112px);font-weight:800;letter-spacing:-.07em;line-height:.9` |
| Section H2 | `font-size:clamp(36px,5.8vw,84px);font-weight:800;letter-spacing:-.065em;line-height:.93` |
| Card title | `font-size:clamp(22px,2.4vw,34px);font-weight:700;letter-spacing:-.05em;line-height:1` |
| Lead paragraph | `font-size:clamp(16px,1.3vw,19px);line-height:1.55;color:var(--ink2);max-width:470px` |
| Body | `15px–17px; line-height:1.5–1.6` |
| Label / kicker | `12px;font-weight:600;letter-spacing:.12em;text-transform:uppercase;color:var(--ink3)` |

- **Heavier = tighter.** Big headings use negative letter-spacing (-.05em to -.08em) and line-height under 1.
- Max line width for paragraphs: `max-width:480px–780px`. Never full-width paragraphs.
- Use typographic apostrophes and quotes in visible text: `’` `“ ”` (not `'` or `"`). Keep straight quotes inside code.

### 3.4 Radius, borders, shadows
| Thing | Value |
|---|---|
| Floating menu | `border-radius:12px` (NOT a full pill) |
| Buttons | `8px–12px` |
| Cards / panels | `14px–22px` |
| Big hero panels | `22px–26px` |
| Circles | only avatars, the close button, small dots |
| Borders | `1px` hairline via `box-shadow:inset 0 0 0 1px var(--line)` (not `border`) |
| Shadows | almost none. Allowed: soft hover shadow `0 40px 50px -40px rgba(accent,.5)` and the glass ring `0 0 0 1px rgba(0,0,0,.07)` |

### 3.5 Spacing
- Section padding: `padding:110px var(--pad) 0; max-width:1380px–1440px; margin:auto`.
- Space between a section title block and its content: `30–44px`.
- Grid gaps: `16px–20px`.
- Rule: when in doubt add MORE empty space, not less.

---

## 4. THE LAW (non-negotiable rules)

### 4.1 Always
1. **Single accent colour.** Count colours before finishing: neutrals + one accent. Nothing else.
2. **Intro fits the screen.** Hero height `100vh;height:100svh;min-height:480–600px`. Text sizes use `min()` of `vw` and `vh` so nothing is cropped on any screen.
3. **Menu is part of the intro, then becomes the floating glass menu on scroll** (section 6.2). The floating menu is hidden at the top of the page.
4. **Everything animates smoothly.** Hover transitions 0.4s to 1s with `cubic-bezier(.2,.8,.2,1)` or `(.2,.7,.2,1)`.
5. **Cards expand to fill the page when clicked** (section 6.6) with the spinning round close button. Close on Escape too.
6. **Scroll reveal** for every section block (section 8.1).
7. **Fully responsive.** Test at 1440, 1024, 768, 390 and 360 px width. No horizontal scroll ever. Touch devices must not depend on hover (section 11).
8. **Performance first.** Animate only `transform` and `opacity`. Pause animation when off screen. Cap devicePixelRatio at 2. (section 10)
9. **Real content.** Use the user's real text/images/names. Demo values must be obviously plausible and marked "demo" somewhere (footer or caption).
10. **Respect `prefers-reduced-motion`** (snippet in 8.9).
11. **Accessible basics:** semantic tags, `alt` on meaningful images (empty `alt=""` on decorative), `aria-label` on icon buttons, visible focus is allowed to be subtle but must exist, contrast 4.5:1 for text.
12. **"See all" pattern.** When a list can grow (projects, papers, products, posts), show 3-4 on the home page and a "See all →" button that opens a full page with search box and filter chips.

### 4.2 Never
1. No decorative gradients, no neon glows, no coloured shadows (except the soft accent hover shadow).
2. No stock-photo hero backgrounds. No full-bleed photo sections. (Product/people images are fine inside panels.)
3. No more than one accent colour. No rainbow tag colours.
4. No heavy borders (>1px) except the 1.5px accent ring on hover.
5. No pill-shaped (fully round) menu bar. Menu radius is 12px.
6. No emoji as icons. No icon libraries. Use text arrows `→ ↗ ←`, CSS shapes, or tiny inline SVG.
7. No `lorem ipsum`. No "Click here". No placeholder text like "Your text here".
8. No auto-playing sound or video.
9. No `alert()`, `confirm()`, `prompt()`. Use the toast (8.7).
10. No `localStorage` unless the environment allows it. If used, wrap every call in `try/catch` and work when it returns nothing.
11. No blur (`backdrop-filter`) on more than ~5 elements at once. No `filter:blur` on moving elements.
12. No layout animation of `width/height/top/left` for everyday hover effects (only the expand overlay does it, once).
13. No unpinned or unknown external scripts. No images from other websites. (See section 14.)
14. Do not over-claim. See 11.5.

---

## 5. PAGE ANATOMY (choose sections from this menu)

Order for a typical site (keep what the project needs; drop the rest):

1. **Intro / hero** (section 9.1). Contains inline menu text (not the floating menu).
2. *(Optional)* **Splash screen** if heavy assets must load (3D, big images) (section 8.8).
3. **Marquee strip** (optional, 8.5): skills, brands, categories.
4. **Primary collection** as cards: projects / products / services / people.
5. **Secondary collection** as a different card style: papers / posts / reviews.
6. **Story or process**: "How it works" stepper (9.3) or sticky pinned story.
7. **About / study / experience**: retro-monitor window or clean timeline.
8. **Proof**: numbers (count-up), logos, testimonials.
9. **Pricing / plans** if relevant.
10. **FAQ accordion** (6.9).
11. **Final call to action**: giant headline + 1–2 buttons.
12. **Footer**: one hairline on top, small grey text, 2–4 links.
13. **Secondary pages** (hash-routed, same file): "See all" lists, profile pages.
14. **Overlays**: card expand, cart drawer, search results, toast.

Section header pattern (use everywhere):
```html
<div class="sh rv"><div><span class="lb">02 / Projects</span><h2>Selected projects</h2></div><a class="btn o" href="#all-projects">See all 12 →</a></div>
```
```css
.sh{display:flex;justify-content:space-between;align-items:flex-end;gap:16px;flex-wrap:wrap;margin-bottom:40px}
.sh .lb{display:block;margin-bottom:12px}
```

---

## 6. COMPONENT LIBRARY (copy these)

### 6.1 Buttons
```css
.btn{height:48px;padding:0 24px;border-radius:12px;background:var(--ink);color:#fff;font-weight:600;font-size:15px;
  display:inline-flex;align-items:center;justify-content:center;gap:8px;
  transition:background .3s,color .3s,transform .3s}
.btn:hover{background:var(--acc);color:var(--ink);transform:translateY(-2px)}   /* if accent is dark, use color:#fff */
.btn.o{background:none;color:var(--ink);box-shadow:inset 0 0 0 1px var(--g3)}
.btn.o:hover{background:var(--g1);color:var(--ink)}
.btn[disabled]{opacity:.45;pointer-events:none}
```
Rules: max 2 buttons next to each other (1 filled + 1 outline). Labels are short verbs ("Shop now", "See price"). Arrows `→ ↗` are text characters.

### 6.2 Floating glass menu (appears after scroll)
The page has TWO menus: (a) plain inline text menu inside the hero (no background), (b) this floating one that slides in after the user scrolls past ~60% of the first screen. On secondary pages (profile, "see all") force it visible.

```html
<nav id="nav" class="gl">
  <a class="lg" href="#top">Brand</a>
  <a class="lk" href="#work">Work</a><a class="lk" href="#about">About</a>
  <a class="btn" href="#contact">Contact</a>
</nav>
```
```css
.gl{background:rgba(251,251,250,.74);backdrop-filter:blur(20px) saturate(170%);-webkit-backdrop-filter:blur(20px) saturate(170%);
  box-shadow:0 0 0 1px rgba(0,0,0,.07)}
#nav{position:fixed;z-index:60;top:calc(12px + env(safe-area-inset-top,0px));left:50%;width:min(720px,calc(100% - 24px));height:54px;
  transform:translate(-50%,-170%);transition:transform .7s cubic-bezier(.2,.8,.2,1);
  border-radius:12px;display:flex;align-items:center;gap:4px;padding:0 8px 0 18px}
#nav.show{transform:translate(-50%,0)}
#nav .lg{margin-right:auto;font-weight:800;font-size:18px;letter-spacing:-.05em}
#nav .lk{padding:9px 13px;font-size:14px;font-weight:500;color:var(--ink2);border-radius:8px;transition:.2s}
#nav .lk:hover{background:var(--g1);color:var(--ink)}
#nav .btn{height:38px;padding:0 16px;font-size:14px;border-radius:8px}
@media(max-width:700px){#nav .lk{display:none}}   /* mobile: logo + one button only */
```
```js
const nav=document.querySelector('#nav');
function navState(){nav.classList.toggle('show',scrollY>innerHeight*.6)}
addEventListener('scroll',navState,{passive:true});navState();
```
Hero inline menu:
```css
.ht{display:flex;align-items:center;gap:30px;font-size:14px;font-weight:500}
.ht nav{display:flex;gap:28px;margin:0 auto;color:var(--ink2)}
.ht nav a:hover{color:var(--ink)}
@media(max-width:900px){.ht nav{display:none}}
```
Expanding search inside the floating menu (optional, for shops/directories):
```css
.sb{height:38px;width:38px;border-radius:8px;display:flex;align-items:center;overflow:hidden;position:relative;transition:width .5s cubic-bezier(.2,.8,.2,1),background .2s}
.sb.open{width:250px;background:var(--g1)}
.sb button{width:38px;height:38px;flex:none;display:grid;place-items:center}
.sb input{flex:1;min-width:0;border:0;outline:0;background:none;font:inherit;font-size:14px;padding-right:12px}
#rs{position:absolute;top:50px;right:0;width:330px;max-width:calc(100vw - 24px);border-radius:14px;padding:6px;display:none}  /* class gl */
#rs.show{display:block}
@media(max-width:700px){.sb.open{width:calc(100vw - 190px)}}
```
JS: toggling `.open`, focusing the input, rendering up to 6 results into `#rs` as buttons (name + small grey category), clicking a result opens that item. If the menu is hidden (top of page) and the user clicks hero "Search", add class `show` to the nav and open the search.

### 6.3 Glass floating card (small)
```css
.cd{border-radius:14px;padding:14px 16px;font-size:14px}  /* add class gl */
```
Use for: hero info card, quick-add buttons over images, notification cards, cart drawer.

### 6.4 Chips / filters / tags
```css
.chs{display:flex;gap:8px;flex-wrap:wrap}
.chs button{height:40px;padding:0 16px;border-radius:8px;background:var(--g1);font-size:14px;font-weight:600;color:var(--ink2);transition:.25s}
.chs button.on,.chs button:hover{background:var(--ink);color:#fff}
```
Tags on cards: plain text separated by ` / ` in uppercase 12px, not coloured pills.

### 6.5 Cards: three approved types
Pick based on whether the item has an image. **Cards without images must be text-only** (never fake an image).

**A) TEXT CARD (no image): huge first letter + hover fill.** Best for projects, papers, articles.
```html
<button class="tc rv" onclick="openO('p',0,this)">
  <div class="t"><span>01</span><span>2026</span></div>
  <div class="bg">L</div>                      <!-- first letter of the title -->
  <h3>Loss Landscape Explorer</h3>
  <p>One or two sentences.</p>
  <div class="tg"><span>PyTorch / D3</span><span>↗</span></div>
</button>
```
```css
.tc{position:relative;isolation:isolate;overflow:hidden;min-height:400px;background:#fff;border-radius:14px;box-shadow:0 0 0 1px var(--line);
  padding:22px;display:flex;flex-direction:column;text-align:left;
  transition:transform .8s cubic-bezier(.2,.7,.2,1),color .6s,box-shadow .8s}
.tc::before{content:"";position:absolute;inset:0;background:var(--acc);transform:scaleY(0);transform-origin:bottom;
  transition:transform .9s cubic-bezier(.2,.7,.2,1);z-index:-1}
.tc.k::before{background:var(--ink)}                 /* variant: black fill (use for the 2nd collection) */
.tc:hover{transform:translateY(-8px);color:#fff;box-shadow:none}
.tc:hover::before{transform:scaleY(1)}
.tc .t,.tc .tg{display:flex;justify-content:space-between;gap:10px;font-size:12px;font-weight:700;letter-spacing:.08em;text-transform:uppercase}
.tc .t{opacity:.5}
.tc .bg{font-size:clamp(120px,13vw,190px);font-weight:900;letter-spacing:-.08em;line-height:.78;color:var(--acc);
  margin:20px 0 14px -4px;transition:color .6s,transform .9s cubic-bezier(.2,.7,.2,1)}
.tc:hover .bg{color:#fff;transform:translateX(10px)}
.tc h3{font-size:clamp(22px,2.2vw,30px);font-weight:800;letter-spacing:-.05em;line-height:.98}
.tc p{font-size:14px;line-height:1.45;margin-top:10px;opacity:.7}
.tc .tg{margin-top:auto;padding-top:18px}
```
Variant for the second collection (papers): no giant letter, instead an uppercase heavy title and a GIANT NUMBER (citations, price, count) at the bottom (`.nb{font-size:clamp(90px,10vw,140px);font-weight:900;letter-spacing:-.09em;color:var(--g2);margin-top:auto}`; on hover it turns `--acc`).

**B) MEDIA CARD (has an image: product, person).**
```css
.pc{text-align:left;display:flex;flex-direction:column;gap:14px}
.pa{position:relative;aspect-ratio:1.1;border-radius:14px;background:var(--g1);display:grid;place-items:center;overflow:hidden;transition:background .5s}
.pa img{width:86%;transition:transform 1s cubic-bezier(.2,.7,.2,1)}
.pc:hover .pa{background:var(--g2)}.pc:hover .pa img{transform:scale(1.07) translateY(-4px)}
.qa{position:absolute;left:12px;right:12px;bottom:12px;height:42px;border-radius:10px;display:flex;align-items:center;justify-content:center;
  font-size:14px;font-weight:600;transform:translateY(60px);opacity:0;transition:transform .6s cubic-bezier(.2,.8,.2,1),opacity .5s}  /* class gl */
.pc:hover .qa{transform:none;opacity:1}
@media(hover:none){.qa{transform:none;opacity:1}}
```
Below the image: name (17px/700) left, price right (600), one grey line of meta.

**C) BENTO CARD (feature cards with an illustration).** Large tinted panel, title left (max-width 60%), small text, image anchored bottom-right, round-cornered arrow button bottom-left.
```css
.bc{position:relative;overflow:hidden;min-height:clamp(300px,34vw,420px);border-radius:20px;padding:28px;background:var(--g1);box-shadow:inset 0 0 0 1px var(--g2);
  text-align:left;display:flex;flex-direction:column;justify-content:space-between;isolation:isolate;transition:transform .9s cubic-bezier(.2,.7,.2,1),box-shadow .9s}
.bc::before{content:"";position:absolute;inset:0;background:var(--tint);transform:scaleY(0);transform-origin:bottom;transition:transform .9s cubic-bezier(.2,.7,.2,1);z-index:-1}
.bc:hover{transform:translateY(-8px);box-shadow:inset 0 0 0 1.5px var(--acc)}
.bc:hover::before{transform:scaleY(1)}
.bc h3{font-size:clamp(28px,3.4vw,48px);letter-spacing:-.06em;line-height:.95;font-weight:800;max-width:60%}
.bc p{max-width:44%;color:var(--ink2);font-size:15px;line-height:1.5}
.bc img{position:absolute;right:4%;bottom:0;height:86%;max-width:52%;object-fit:contain;transition:transform 1.1s cubic-bezier(.2,.7,.2,1)}
.bc:hover img{transform:translateY(-10px) scale(1.05) rotate(-2deg)}
.bc .go{position:absolute;left:28px;bottom:28px;width:48px;height:48px;border-radius:12px;background:var(--ink);color:#fff;display:grid;place-items:center;transition:.5s}
.bc:hover .go{background:var(--acc);color:var(--ink);transform:translate(6px,-6px) rotate(-45deg)}
@media(max-width:760px){.bc h3{max-width:70%}.bc p{max-width:56%}}
```
Grid for any card type:
`.gd{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(260px,100%),1fr));gap:18px}`

**Card rules:** hairline border not shadow; hover lifts 6–10px; something inside also moves (letter, image, arrow); the hover transition is slow (0.8–1s). The whole card is one `<button>` or `<a>`.

### 6.6 EXPAND-TO-FULL-PAGE overlay (signature interaction)
Clicking a card makes the card's rectangle grow smoothly until it covers the viewport; then the content fades in item by item; a round black close button spins in with a spring. Closing reverses it.

HTML (once, before `</body>`):
```html
<div id="ov"><button class="cl" aria-label="Close" onclick="closeO()"></button><div id="oc"></div></div>
```
CSS:
```css
#ov{position:fixed;z-index:100;background:var(--bg);border-radius:20px;visibility:hidden;overflow:hidden;
  transition:top .9s cubic-bezier(.76,0,.24,1),left .9s cubic-bezier(.76,0,.24,1),width .9s cubic-bezier(.76,0,.24,1),height .9s cubic-bezier(.76,0,.24,1),border-radius .9s}
#ov.show{visibility:visible}#ov.full{border-radius:0}
#oc{height:100%;overflow:auto;opacity:0;transition:opacity .3s}
#ov.full #oc{opacity:1;transition:opacity .5s .45s}
.oc{max-width:1100px;margin:auto;padding:110px var(--pad) 80px}
.oc>*{opacity:0;transform:translateY(34px)}
#ov.full .oc>*{opacity:1;transform:none;transition:opacity .8s calc(.55s + var(--d)*.1s),transform .9s cubic-bezier(.2,.8,.2,1) calc(.55s + var(--d)*.1s)}
/* give each direct child style="--d:0,1,2,3..." for staggering */
.cl{position:absolute;top:calc(18px + env(safe-area-inset-top,0px));right:var(--pad);z-index:5;width:56px;height:56px;border-radius:50%;background:var(--ink);
  transform:scale(0) rotate(-120deg);transition:transform .7s cubic-bezier(.34,1.56,.64,1),background .3s}
#ov.full .cl{transform:none;transition-delay:.75s,0s}
#ov.full .cl:hover{transform:rotate(90deg) scale(1.1);background:var(--acc);transition-delay:0s}
.cl::before,.cl::after{content:"";position:absolute;left:50%;top:50%;width:20px;height:2px;margin:-1px 0 0 -10px;background:#fff;border-radius:2px;transform:rotate(45deg)}
.cl::after{transform:rotate(-45deg)}
.cl:hover::before,.cl:hover::after{background:var(--ink)}   /* only if accent is bright */
```
JS:
```js
const ov=document.querySelector('#ov');let from;
function openO(html,el){                       // el = the clicked card element (or null)
  from=el?el.getBoundingClientRect():{top:innerHeight/2,left:innerWidth/2,width:0,height:0};
  document.querySelector('#oc').innerHTML=`<div class="oc">${html}</div>`;
  document.querySelector('#oc').scrollTop=0;
  Object.assign(ov.style,{top:from.top+'px',left:from.left+'px',width:from.width+'px',height:from.height+'px'});
  ov.classList.add('show');ov.offsetWidth;ov.classList.add('full');           // offsetWidth forces reflow (required)
  Object.assign(ov.style,{top:'0px',left:'0px',width:'100%',height:'100%'});
  document.body.style.overflow='hidden';
}
function closeO(){
  if(!ov.classList.contains('full'))return;
  ov.classList.remove('full');document.body.style.overflow='';
  const r=from.width?from:{top:innerHeight/2,left:innerWidth/2,width:0,height:0};
  Object.assign(ov.style,{top:r.top+'px',left:r.left+'px',width:r.width+'px',height:r.height+'px'});
  setTimeout(()=>ov.classList.remove('show'),900);
}
addEventListener('keydown',e=>e.key==='Escape'&&closeO());
```
What goes inside the overlay: small label, huge H2, a short lead, a 3-4 column meta row (Year / Stack / Role / Status), a list, buttons. Products: a big visual (image or 3D viewer) on the left, info on the right (two columns, stacks on mobile).

### 6.7 "See all" page (hash route in the same file)
- Hash names must be plain: `#all-projects`, `#all-papers`, `#shop` (letters, digits, hyphens). No slashes, no query strings.
- `route()` function: reads `location.hash.slice(1)`; if it equals a list-page name, hide `#home`, show `#all`, scroll to top, render; else show `#home` and scroll to the element with that id.
- The list page has: back link `← Home`, giant H2 with count, a search box (flat white box, 1px hairline, accent ring on focus), chip filters generated from the data, the same card grid, and the footer. The floating menu is forced visible here.
- Search = live filter on `input` event across all text fields of the item. Show "No results." when empty and a "3 of 12 shown" count.

### 6.8 Profile / detail pages (people, products)
Header: avatar or image, huge name, one-line role, buttons (Message, Contact, Download). Then a two-column layout: a **sticky side strip** with the section list (accent-coloured strip, active item becomes a white tab with accent text; on mobile it becomes a horizontal scroll strip that sticks under the menu) and the long content on the right (About, News, Publications/Projects, Talks, Education, Awards, Message form). Active section is tracked with a scroll listener.

### 6.9 FAQ accordion
```css
.fi{border-bottom:1px solid var(--line)}
.fb{width:100%;text-align:left;display:flex;justify-content:space-between;align-items:center;gap:20px;padding:24px 0;font-size:clamp(18px,2vw,25px);font-weight:600;letter-spacing:-.04em;transition:color .3s}
.fb:hover{color:var(--accd)}
.fb i{flex:none;width:40px;height:40px;border-radius:10px;background:var(--g1);position:relative;transition:.5s}
.fb i::before,.fb i::after{content:"";position:absolute;left:50%;top:50%;width:14px;height:2px;margin:-1px 0 0 -7px;background:var(--ink);transition:.5s}
.fb i::after{transform:rotate(90deg)}
.fi.on .fb i{background:var(--acc);transform:rotate(180deg)}.fi.on .fb i::after{transform:rotate(0)}
.fa{display:grid;grid-template-rows:0fr;transition:grid-template-rows .6s cubic-bezier(.2,.8,.2,1)}
.fi.on .fa{grid-template-rows:1fr}.fa>div{overflow:hidden}
.fa p{padding:0 60px 26px 0;color:var(--ink2);font-size:16px;line-height:1.6;max-width:760px}
```
Markup per item: `<div class="fi"><button class="fb">Question<i></i></button><div class="fa"><div><p>Answer</p></div></div></div>`. JS: toggle `.on`, remove `.on` from the others.

### 6.10 Cart drawer, wishlist, toast (shops)
- Drawer: fixed right, `top:10px;right:10px;bottom:10px;width:min(430px,calc(100% - 20px));border-radius:18px;padding:22px;display:flex;flex-direction:column;transform:translateX(110%);transition:transform .7s cubic-bezier(.2,.8,.2,1)` + class `gl`. `.show` removes the transform. A scrim `rgba(20,20,20,.2)` with `backdrop-filter:blur(6px)` fades in behind.
- Contents: title row with ✕, free-shipping progress bar (4px, accent fill, width transition .8s), item rows (small image 78×64, name, small grey meta, − qty + buttons, line price), subtotal, one filled button.
- Cart badge in the menu: small white circle with the count that scales to 1.5 for 300ms on add.
- Cart state: JS array `[{id,variant,qty}]`; persist with try/catch'd storage if allowed.
- Toast: `#toast{position:fixed;bottom:calc(22px + env(safe-area-inset-bottom,0px));left:50%;transform:translate(-50%,140px);z-index:120;padding:13px 20px;border-radius:12px;background:var(--ink);color:#fff;font-size:14px;transition:transform .6s cubic-bezier(.2,.8,.2,1)}#toast.show{transform:translate(-50%,0)}` and a `toast(text)` function that adds `.show` for 2.3 s.

### 6.11 Forms
Inputs: height 48–54px, radius 12px, background `--g1`, no border, `outline:0`, focus = `border-color:var(--acc)` with `box-shadow:0 0 0 4px var(--tint)` and background white. Submit shows a toast, never an alert.

### 6.12 Footer
```css
footer{max-width:1380px;margin:100px auto 0;padding:26px var(--pad) 40px;display:flex;justify-content:space-between;flex-wrap:wrap;gap:14px;font-size:13px;color:var(--ink3);border-top:1px solid var(--line);line-height:1.6}
```
Left: © + one-line descriptor + any required disclaimer. Right: 2–4 text links.

---

## 7. THE "WINDOW" COMPONENTS (optional personality)

### 7.1 Retro monitor for study/experience (used in the university portfolio)
A cream CRT monitor frame (`#ebe7de`, radius 30/30/20/20), a dark 6px screen border, an accent title bar with a filename (`education.exe`) and three small white squares, a left tab list (uppercase, active tab = accent fill + white text), and a content area. Under the monitor: a stand (26% width) and base (50% width). Clicking a tab swaps the content and the title. Use the label font Silkscreen for the window chrome only.

### 7.2 Pixel meters (skills)
10 small squares in a row; filled ones use `--acc`. Label 130px wide on the left.

---

## 8. ANIMATION CATALOG (copy, do not reinvent)

Timing language: **slow in, soft out.** Hover 0.4–1s. Page-level reveals 0.8–1.2s. Use one of these curves only:
- `cubic-bezier(.2,.8,.2,1)` general ease-out
- `cubic-bezier(.2,.7,.2,1)` for card hovers and big moves
- `cubic-bezier(.76,0,.24,1)` for expand/close and splash exit
- `cubic-bezier(.34,1.56,.64,1)` spring, ONLY for the close button and small badges

### 8.1 Scroll reveal
```css
.rv{opacity:0;transform:translateY(30px);transition:opacity .9s,transform 1s cubic-bezier(.2,.8,.2,1)}
.rv.in{opacity:1;transform:none}
```
```js
const io=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){e.target.classList.add('in');io.unobserve(e.target)}}),{threshold:.12});
document.querySelectorAll('.rv').forEach(e=>io.observe(e));
// after rendering new cards dynamically: setTimeout(()=>document.querySelectorAll('.rv:not(.in)').forEach(e=>io.observe(e)),0)
```
Add `.rv` to: section headers, cards, big blocks. Stagger siblings with `style="transition-delay:.08s"` steps if desired.

### 8.2 Headline word reveal (hero)
Wrap each word: `<span class="w" style="--i:0"><span>Plans</span></span>`.
```css
h1 .w{display:inline-block;overflow:hidden;vertical-align:top;padding-bottom:.08em}
h1 .w span{display:inline-block;transform:translateY(110%);animation:wu 1.1s cubic-bezier(.2,.8,.2,1) forwards;animation-delay:calc(var(--i)*.08s + .15s)}
@keyframes wu{to{transform:none}}
/* accent underline that draws itself under one key word */
h1 em{font-style:normal;position:relative}
h1 em::after{content:"";position:absolute;left:0;right:0;bottom:.04em;height:.16em;background:var(--acc);border-radius:99px;transform:scaleX(0);transform-origin:left;animation:ul 1s 1.1s cubic-bezier(.2,.8,.2,1) forwards;z-index:-1}
@keyframes ul{to{transform:none}}
/* small items under the headline fade up in sequence */
.fade{opacity:0;transform:translateY(20px);animation:fu 1s cubic-bezier(.2,.8,.2,1) forwards;animation-delay:calc(var(--i)*.1s + .5s)}
@keyframes fu{to{opacity:1;transform:none}}
```

### 8.3 Count-up numbers
```js
function countUp(el,to,ms=1400){const t0=performance.now();(function f(n){const p=Math.min((n-t0)/ms,1);el.textContent=Math.round(to*(1-Math.pow(1-p,3)));p<1&&requestAnimationFrame(f)})(t0)}
```
Trigger from the IntersectionObserver when the block enters view, once.

### 8.4 Hover tilt on a big panel (3D feel, cheap)
```js
panel.addEventListener('pointermove',e=>{const r=panel.getBoundingClientRect(),x=(e.clientX-r.left)/r.width-.5,y=(e.clientY-r.top)/r.height-.5;
  panel.style.transform=`perspective(1000px) rotateY(${x*5}deg) rotateX(${-y*5}deg)`});
panel.addEventListener('pointerleave',()=>panel.style.transform='');
/* css: .panel{transition:transform .5s;transform-style:preserve-3d} */
```
Max rotation 5 degrees. Never more.

### 8.5 Marquee (infinite strip)
```css
.mq{overflow:hidden;border-block:1px solid var(--line);padding:22px 0;white-space:nowrap}
.mq div{display:inline-block;animation:mq 38s linear infinite;font-size:clamp(28px,5vw,64px);font-weight:700;letter-spacing:-.05em;color:var(--g3)}
.mq:hover div{animation-play-state:paused}.mq b{color:var(--acc);margin:0 .5em}
@keyframes mq{to{transform:translateX(-50%)}}
```
Put the items twice inside the div so the loop is seamless.

### 8.6 Parallax on pointer (hero artwork)
Set `--px` and `--py` (−1…1) on the stage from `pointermove`; reset to 0 on leave. Every layer uses `transform:translate(calc(var(--px)*var(--d)*1px),calc(var(--py)*var(--d)*1px))` with its own depth `--d` (6–22) and `transition:transform .5s`.

### 8.7 Floating idle motion (stickers, objects)
`@keyframes fl{to{margin-top:-1.2cqw;rotate:5deg}}` + `animation:fl 5s ease-in-out infinite alternate`, different `animation-delay` per item (negative values).

### 8.8 Splash screen (only when assets are heavy: 3D models, many images)
Dark (`#0b0b0f`) or white full-screen layer, brand name in huge bold type, a 2px progress bar in the accent colour, a small uppercase percentage line. It slides up (`translateY(-100%)`, 1s, `cubic-bezier(.76,0,.24,1)`) when the FIRST important asset is ready. Add a hard timeout (about 9 s) so the site opens anyway. Add `body.ld{overflow:hidden}` while loading; remove the splash element after the transition.

### 8.9 Reduced motion + touch
```css
@media(prefers-reduced-motion:reduce){*{animation-duration:.01s!important;animation-delay:0s!important;transition-duration:.01s!important}.rv,.fade{opacity:1;transform:none}h1 .w span{transform:none}}
```
Anything that appears only on `:hover` must be always visible when `@media(hover:none)`.

### 8.10 Moving grain (only when the intro is a flat colour scene)
```css
.grain{position:absolute;inset:-120px;z-index:2;pointer-events:none;opacity:.16;
  background:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='220' height='220'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.8' numOctaves='2' stitchTiles='stitch'/><feColorMatrix values='0 0 0 0 1 0 0 0 0 1 0 0 0 0 1 0 0 0 9 -4.4'/></filter><rect width='100%' height='100%' filter='url(%23n)'/></svg>");
  animation:gr 3s steps(8) infinite;will-change:transform}
@keyframes gr{0%{transform:translate(0,0)}25%{transform:translate(26px,-40px)}50%{transform:translate(44px,30px)}75%{transform:translate(18px,-26px)}100%{transform:translate(0,0)}}
```
White specks for coloured/dark backgrounds. For bright backgrounds add `filter:invert(1)` to get dark specks. Keep opacity 0.1–0.2. The slow, stepped movement is the "film grain" look.

---

## 9. THE INTRO (first screen)

### 9.1 Pick ONE intro type (decide from the project, then build)

| # | Type | Use for | Core idea |
|---|---|---|---|
| A | **Typographic intro** | any project, safest | Giant name/headline fills the screen, bottom-left; small description; inline text menu; nothing else. Add word reveal. |
| B | **Draggable objects** | portfolio, creative, playful brands | Name in the centre, 8–12 draggable objects around it with light physics (drag, throw, bounce off walls and each other, cursor pushes them). |
| C | **Canvas world** | tech, data, maps | Canvas scene (e.g. isometric blocks, topographic terrain, top-down court). Pointer interacts (lift, light source, binary lens). |
| D | **Story flow stage** | product/service explaining a process | 3 characters/cards + connecting dashed lines; a looped timeline (steps 0–3) shows the flow; replay button. (Wssalny pattern, 9.4.) |
| E | **Big brand + 3D slider** | shops/products with 3D models | Giant brand name behind; 3D product in front, animated transitions, drag to rotate, thumbnails, progress bar. (9.5) |
| F | **Image-led** | only if the user supplies great imagery | One large rounded panel with the image; typography overlaps the panel edge. |

### 9.2 Intro rules (all types)
1. Layout: top row (brand left, inline text menu centre, one action right) / main area / small bottom row (descriptor left, hint right). `display:flex;flex-direction:column;justify-content:space-between` on a `100svh` container.
2. Giant text sizing uses both axes: `font-size:min(15.5vw,24vh)`. Check the longest word at 360px wide and 700px tall.
3. A tiny "hint" line tells the user how to interact ("Drag to rotate", "Move your cursor").
4. Heavy loops (canvas, WebGL) pause when the hero is off screen (IntersectionObserver) and when `document.hidden`.
5. Mobile: simplify. Hide the inline menu, stack text above the visual, reduce object count, keep one clear interaction.
6. The intro must work even if the fancy part fails (fallback poster/static image/typography only).

### 9.3 Story stepper ("How it works", 3 steps)
Left: 3 buttons. Each shows `01 · Label`, a big title, and a paragraph that expands (`max-height` transition) only when active. Active step gets a 2px accent bar on the left that fills top to bottom over 6 s (autoplay timer). Right: a rounded `--g1` panel (aspect 1.1) with 3 stacked scenes cross-fading; each scene has 2–3 images whose transforms animate in with delays (slide, scale, rotate −20→0). Clicking a step jumps and resets the timer. Panel has the tilt effect (8.4). Caption under the panel in small grey text.

### 9.4 Story flow stage (pattern D)
Use CSS **container query units** so the whole composition scales perfectly with the stage width:
```css
.sg{container-type:inline-size;width:min(100%,calc((100svh - 150px)*1.1));margin-left:auto}
.stg{position:relative;aspect-ratio:1.1}
/* all inner sizes in cqw: font-size:max(10px,1.9cqw); width:35cqw; padding:2cqw; radius:2.6cqw */
```
Layers back to front: arch-shaped panel (`border-radius:999px 999px 3cqw 3cqw;background:var(--g1)`), characters (bottom aligned, parallax), floating stickers, SVG dashed connector paths (`stroke-dasharray:1.4 1.4` animated with `stroke-dashoffset`), glass cards.
State machine: `stage.dataset.s = 0..3`, advanced with `setTimeout` chain (`[1700,1500,1700,3600]` ms) then loop. CSS shows items per state: `.stg[data-s="2"] .pb{opacity:1;transform:none}`. A "Replay" button restarts at 0. Include a live QR/graphic that regenerates every cycle (listen to `animationiteration` on a ring) and a checkmark that draws with `stroke-dashoffset`. Label demo data ("Demo names. Concept artwork.").

### 9.5 Big brand + 3D slider (pattern E)
- Brand text: two lines, `font-size:min(15.4vw,25vh);font-weight:800;letter-spacing:-.07em;line-height:.82`, black, centred, `z-index:1`. 3D canvas `z-index:2` full size and transparent on top. Soft blurred ellipse shadow under the object.
- Library: Three.js (use the version/vendor files the user provides; they are plain global scripts). If the user gives `.glb` files, embed them as base64 inside `<script type="text/plain" id="m-name">…</script>`, decode with `atob` into an `ArrayBuffer`, parse with `GLTFLoader.parse(buffer,'',cb,err)`. Lighting: `RoomEnvironment` through `PMREMGenerator` as `scene.environment`, one warm directional light, `ACESFilmicToneMapping`, `sRGBEncoding`, `alpha:true`.
- Fit the model: compute Box3, centre it, scale so the biggest dimension = 2.6 units. Camera distance = `max(9/zoom, 6.4/aspect)` so portrait phones also fit.
- Transitions: old model slides out and shrinks (`x:-5.4*e`, `scale:1-.45e`, rotate −1.5 rad), new one slides in (`x:(1-e)*5.4`, `scale:.55+.45e`, rotate +1.5→0). Use time-based easing `e=1-(1-t)^3` with `dt` from `performance.now()` (NOT per-frame increments, so slow GPUs behave).
- Drag to rotate: pointer events on the canvas, yaw from dx, pitch from dy (clamped −0.3…0.5), inertia `vy*=.94`, gentle auto sway `sin(t*.5)*.08*dt`. Canvas CSS `touch-action:pan-y` so vertical page scroll still works on phones.
- Autoplay every ~7.5 s with a thin accent progress bar at the bottom; pause while the pointer is over the stage or the user dragged (resume after 6 s).
- Info block bottom-left (category label, product name 28–56px, price, "View piece →" button), thumbnails + arrows bottom-right (thumbnails scroll horizontally on mobile).
- **Fallbacks:** each product has a poster image. If WebGL, the model, or the loader fails, show the poster with a CSS slide animation (`.hp` classes `in / lv / pre`). The splash closes after the first model OR after the timeout.
- Product detail overlay uses the same viewer class with a second renderer; dispose it on close (`renderer.dispose();renderer.forceContextLoss()`).

### 9.6 Canvas intros (pattern C) — algorithms
**Isometric blocks:** projection `sx=cx+(x−y)*u`, `sy=oy+(x+y)*u*.5−z`. Draw back-to-front sorted by `x+y`. Each block = top face + left face + right face (3 tones of the accent family) + faint grid lines on top; tiny houses/trees as extra polygons. Hover = lift blocks near the pointer (`lift` eased toward a target based on distance), idle = tiny sine bob, ripple = ring wave from the click point. Keep block count ≈ 45 and keep a clear zone where the title sits.
**Topographic terrain with binary lens:** height field from value-noise fbm, quantised to ~14 levels, drawn once to an offscreen canvas as isometric terraces (dark tops, darker sides, white 1px edge lines on cliff edges, outer walls with level lines, small white tree outlines). Per frame: blit the cached terrain, then draw the lens: build a low-res luminance map (draw terrain downscaled to `W/11 × H/11`, read `getImageData`), and inside a circle around the cursor draw `0`/`1` characters (monospace 11px) whose alpha = falloff × luminance, flipping randomly over time; dim the terrain under the lens with a radial dark fill; ring outline dashed; tiny binary coordinates under the lens. When no pointer, the lens wanders on a Lissajous path. A thin horizontal scan band converts the terrain to bits periodically.
**General canvas rules:** one `<canvas>` absolutely positioned inside the hero, resize debounced 150 ms, DPR ≤ 2, pre-render static layers once, per-frame work < 4 ms.

### 9.7 Draggable objects (pattern B) — physics essentials
Objects are absolutely positioned divs/SVGs updated with `transform:translate3d()`. State per object: `x,y,vx,vy,r`. Per frame: friction `v*=.965`, wall bounce with 0.7 restitution, cursor repulsion within radius `size*.9`, pairwise circle collision (separate positions, exchange velocity along the normal). Drag: `pointerdown` captures, `pointermove` sets velocity = delta, release keeps velocity (throw). Object styles: glossy flat SVG, frosted glass (`backdrop-filter:blur(14px)`, white translucent fill, 1.5px white border, inset highlights; limit to 4 objects), 3D-looking SVGs with gradients and a soft ground shadow. Add `touch-action:none` on objects. Idle float animation on an inner wrapper.

---

## 10. PERFORMANCE RULES (the agent must obey)

1. Animate only `transform` and `opacity` (plus `grid-template-rows` for accordions, and the overlay expand).
2. One `requestAnimationFrame` loop per heavy visual. Stop it when not visible.
3. Heavy canvas/WebGL: cap DPR 2, avoid per-frame allocations, cache static drawing in an offscreen canvas.
4. At most ~5 simultaneous `backdrop-filter` elements. Never animate the blur radius.
5. Use `will-change:transform` only on elements that move every frame.
6. Images: use `webp`, give explicit aspect ratios, `loading="lazy"` for below-the-fold cards, `decoding="async"`.
7. Embedded assets: keep the single file under ~15 MB. Prefer small webp posters (under 100 KB) and only the most important 3D models; use posters as fallbacks for the rest.
8. Fonts: Inter only, `display=swap`.
9. Avoid layout thrash: read rects first, then write styles.
10. Time-based animation (`dt`), not frame-count animation.

---

## 11. RESPONSIVE, TOUCH, RTL, CONTENT

### 11.1 Breakpoints and behaviour
| Width | What changes |
|---|---|
| ≥ 1100 | Full layouts: 2-column hero, 3–4 column grids, inline hero menu. |
| 900–1100 | Same, but reduce gaps; hero stage width uses `min(100%, …)`. |
| ≤ 900 | Hero becomes ONE column (text then visual); inline hero menu hidden (only logo + one link remains); hero `min-height:0`. |
| ≤ 820 | Two-column detail layouts stack; sticky side strips become horizontal. |
| ≤ 700 | Floating menu keeps only logo + one button; search expands to `calc(100vw - 190px)`. |
| ≤ 480 | Grids go 1 column; thumbnails shrink; bento text max-width widens. |

Use `minmax(min(260px,100%),1fr)` in grids so columns never overflow. Use `clamp()` for fonts and paddings. Use `100svh` (not `vh` only). Add `env(safe-area-inset-*)` to fixed top/bottom elements. `<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">` is mandatory.

### 11.2 Touch
No hover-only UI. Tap targets ≥ 44px. Pointer events (`pointerdown/move/up`) instead of mouse events. Canvas that should still scroll vertically: `touch-action:pan-y`.

### 11.3 RTL / Arabic
`<html lang="ar" dir="rtl">`. Use logical properties (`margin-inline-start`, `padding-inline`, `inset-inline`), mirror arrows (`←` instead of `→`), keep numerals consistent. Use Inter for Latin and a system Arabic font fallback (`"Segoe UI",Tahoma,sans-serif`). Letter-spacing must be `0` for Arabic text (negative tracking breaks joined letters). Test the hero.

### 11.4 Copy style
Headlines: short, concrete, with a full stop ("Plans change. Pickup, made simple."). Buttons: verb + object. Labels: 1–2 words. Numbers: use real ones from the source. Section labels: `01 / Projects`.

### 11.5 Honesty and legal rules
- If the source documents list claims NOT to make (e.g. "does not verify identity", "no guarantee"), repeat the safe wording near the relevant UI, in small grey text.
- Disabled actions are labelled honestly ("Sign-up unavailable in this demo").
- Demo names, prices, reviews are marked as demo in a caption or footer.
- Never fabricate testimonials, partner logos, awards, certifications, or statistics.

---

## 12. BUILD PROCEDURE (do these steps in order)

1. **Read the source** (repo, README, docs, existing site). Extract: name, tagline, audience, features, prices, rules, assets. List the assets with sizes and what each shows (view images).
2. **Fill the Project Brief** (section 2). Choose accent (3.2), intro type (9.1), card types (6.5).
3. **Write the skeleton HTML** with sections in order (section 5). One `<style>`, one `<script>`, no frameworks.
4. **Paste the base CSS** (3.1, 3.3, 6.1, 6.2, 8.1).
5. **Build the intro** (section 9). Test it alone at 1440×900 and 390×800.
6. **Build sections** top to bottom using the component snippets.
7. **Add data in JS arrays**, render cards from data (so "See all", search and filters reuse the same renderer).
8. **Add overlay + routing** (6.6, 6.7).
9. **Add motion polish**: reveal, hover fills, counters, tilt, accordion.
10. **Embed assets** (images as base64 `data:` URIs if the deliverable must be a single file; build with a small Python script that substitutes placeholders so you do not paste base64 by hand).
11. **Test** with a headless browser (Playwright): load the file, wait 2 s, screenshot at 1440×900 and 390×800, print console errors, click through overlay/search/filters. Look at the screenshots yourself.
12. **Run the QA checklist** (section 13). Fix. Deliver.
13. **Final answer to the user:** what was built, what is demo data, what to replace, any limitation (one short paragraph + bullets).

---

## 13. QA CHECKLIST (all must be YES)

**Look**
- [ ] White / very light greys, exactly one accent colour.
- [ ] No gradients (except inside 3D-style illustrations), no coloured shadows.
- [ ] Huge, heavy, tightly tracked headlines; plenty of empty space.
- [ ] Menu radius 12px; buttons 8–12px; cards 14–22px.
- [ ] Hairline borders (1px), not thick ones.

**Intro**
- [ ] Fits the screen without cropping at 1440×900, 1280×720, 1024×768, 768×1024, 390×800, 360×640.
- [ ] Inline text menu in the hero; floating glass menu hidden until scroll, then slides in.
- [ ] Something interactive or animated happens; the hint line explains it.
- [ ] Loop pauses off screen; a fallback exists.

**Components**
- [ ] Cards are text-only if there are no images; hover fills/moves slowly.
- [ ] Click on a card → expands to full page → staggered content → round close button spins in → Escape and the button both close it → it collapses back to the card.
- [ ] Lists that can grow have "See all →" with search + chips.
- [ ] FAQ opens one at a time with smooth height.
- [ ] Reveal-on-scroll works; numbers count up once.
- [ ] Toast instead of alert.

**Responsive**
- [ ] No horizontal scroll at any width.
- [ ] Hover-only UI is visible on touch.
- [ ] Hero stacks to one column ≤ 900px; sticky side strips become horizontal ≤ 820px.
- [ ] Safe-area insets used on fixed bars.

**Technical**
- [ ] Zero console errors (ignore blocked web-font in offline tests).
- [ ] Animations use transform/opacity; heavy loops pause when hidden.
- [ ] `prefers-reduced-motion` handled.
- [ ] Single self-contained file if requested; no external images; scripts only from allowed sources.
- [ ] All visible text uses `’ “ ”` correctly; no lorem ipsum.
- [ ] Alt text on meaningful images; aria-labels on icon buttons.

**Content**
- [ ] Real copy from the source; disclaimers kept; demo data labelled.

---

## 14. DELIVERY AND ENVIRONMENT CONSTRAINTS

Default deliverable: ONE `.html` file with inline CSS and JS.

If the page will be hosted in a sandboxed viewer (for example an "artifact" page), these extra rules are likely to apply. Obey them unless told otherwise:
- External scripts only from `cdnjs.cloudflare.com`, `cdn.jsdelivr.net/npm/`, `cdn.tailwindcss.com`, `code.jquery.com`, always pinned to an exact version at least two weeks old. External stylesheet only from `fonts.googleapis.com` (fonts from `fonts.gstatic.com`).
- No remote images and no network requests to other sites. Embed images as `data:` URIs (webp), 3D models as base64 text.
- Hash links must be plain `#name` (letters, digits, hyphens). No `#/path`, no `#a=b`.
- `alert/confirm/prompt` and `window.print()` do nothing. Use in-page UI.
- `blob:` URLs created by a 3D loader may be blocked there. That is why every 3D feature needs a poster fallback.
- Keep the file under about 15 MB.

---

## 15. CREATIVE SLOTS (where you may be inventive)

You may freely design: the intro scene (inside the chosen type), the illustrations or characters (flat SVG or supplied art), the exact card content layout, section order, the micro-copy, and one signature hover per page. You must keep: tokens, radii, type scale, motion curves, the menu behaviour, the expand overlay, "See all", the honesty rules.

Ideas bank for the signature moment (choose one per project):
- Text card fills with the accent from the bottom and its giant letter slides right.
- Counter that counts up when the pricing block enters.
- A dashed line that draws between two UI cards while the story plays.
- A custom "lens" around the cursor that converts the artwork to binary or dots.
- A marquee that pauses on hover and turns the hovered word black.
- A product that rotates 360 degrees when dragged.
- A sticker set that floats and shifts with the cursor.

---

## 16. EXAMPLES OF THIS STYLE (what was already built, to match its feel)

| Project | Intro type | Accent | Cards | Special |
|---|---|---|---|---|
| University department site | Typographic + search | red `#EB232B` | people portrait cards that fill red on hover; text project cards | profile pages with a red sticky side strip; "See all" with filters |
| Personal portfolio | Draggable objects → later terrain + binary lens | cobalt `#2E4BFF` | text cards with giant first letter; write-up cards with giant number | retro monitor for study; expand-to-page overlay; splash-free |
| Furniture e-commerce "RIGHT FURNITURE" | Big brand name + 3D slider | gold `#B8923A` | media cards with posters | 3D inspect, size variants, cart drawer, splash screen, poster fallbacks |
| Wssalny (school pickup concept) | Story flow stage | green `#00D678` | bento cards with characters | animated pickup flow, stepper, honest disclaimers, pricing count-up, FAQ |

All of them share: white base, Inter 800 tight headlines, hairlines, floating 12px glass menu appearing on scroll, slow card hovers, expand-to-full-page overlay with the spinning round close button, "See all" pages, and calm spacing.

---

## 17. QUICK START TEMPLATE (skeleton the agent can start from)

```html
<!DOCTYPE html>
<html lang="en"><head>
<meta charset="utf-8"><title>BRAND · tagline</title>
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="description" content="One honest sentence.">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<style>
/* 1. tokens (3.1)  2. buttons (6.1)  3. glass + floating nav (6.2)  4. hero  5. sections  6. cards (6.5)
   7. overlay (6.6)  8. accordion (6.9)  9. footer (6.12)  10. toast  11. reveal + reduced motion (8.1, 8.9) */
</style></head><body>
<nav id="nav" class="gl">…</nav>
<header class="hero" id="top">
  <div class="ht"><a class="lg" href="#top">BRAND</a><nav>…inline links…</nav><a href="#contact">Action →</a></div>
  <div class="hb"><!-- intro content (section 9) --></div>
</header>
<section id="work"><div class="sh rv">…</div><div class="gd" id="grid"></div></section>
<section id="faq">…</section>
<section class="ct"><h2 class="rv">Big closing line<span class="gt">.</span></h2>…</section>
<footer>…</footer>
<div id="ov"><button class="cl" aria-label="Close" onclick="closeO()"></button><div id="oc"></div></div>
<div id="toast"></div>
<script>
/* data arrays → render cards → overlay → routing → observers → nav state */
</script>
</body></html>
```

---

## 18. COMMON MISTAKES (read before you finish)

1. Using two accent colours or a coloured tag for every category. **Fix:** neutrals + one accent.
2. Making the floating menu a full pill, or showing it at the very top. **Fix:** 12px radius, hidden until scroll.
3. Hero text cropped on short laptop screens. **Fix:** `min(vw, vh)` sizing and `100svh`.
4. Fancy canvas that lags. **Fix:** pre-render, cache, pause off screen, DPR ≤ 2.
5. Cards with fake or tiny images. **Fix:** text cards with giant first letter.
6. Hover effects that never appear on phones. **Fix:** `@media(hover:none)`.
7. Animations that "snap" (0.2s). **Fix:** slow them to 0.6–1s with the approved curves.
8. Forgetting `ov.offsetWidth` before adding `.full` (animation does not play). **Fix:** keep that line.
9. Inventing content. **Fix:** copy from the source, mark demo data.
10. Gradients and glows creeping in. **Fix:** delete them.
11. Long unbroken paragraphs. **Fix:** `max-width`, short sentences, lists with hairlines.
12. Forgetting to test mobile. **Fix:** screenshot at 390×800 and look at it.

---
*End of playbook. When unsure, choose the calmer option: more white space, fewer colours, slower motion, one clear interaction.*
