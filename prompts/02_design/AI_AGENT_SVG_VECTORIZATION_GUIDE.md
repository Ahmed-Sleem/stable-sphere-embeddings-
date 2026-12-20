# Production Guide: Turning Illustration Images into Clean, Transparent SVG Assets

<!-- RELIABILITY-CHUNKING-HEADER -->
> **Mandatory Execution Standard — Reliability & Chunking**
> Always follow the two standalone originals alongside this file: `../00_core/AGENT_FAILURE_AVOIDANCE_PLAYBOOK.md` and `../00_core/chunking mechanism.md`.
> 1. **Checklist first:** turn every explicit and implied requirement into an atomic checklist before acting.
> 2. **Evidence over memory:** never assume, fabricate, or claim a check/read/test passed without real tool proof.
> 3. **Chunked execution (R-D-C-X):** **R**ead relevant rules & inputs for the chunk → **D**o it completely (no stubs) → **C**heck manually & mechanically → **X**ross-check dependencies; advance only after verification passes.
> 4. **Whole-work review & honest receipt:** review the full result end-to-end; report files opened/skipped, commands run, diff scope, and any open gaps before declaring done.
<!-- /RELIABILITY-CHUNKING-HEADER -->

> **Purpose**: Give this document, an image set, and a writable workspace to an AI agent. The agent should be able to inspect, crop, trace, validate, organize, and deliver usable SVG illustration assets without repeating common low-quality raster-to-vector mistakes.
>
> **Primary principle**: Do not turn pixels directly into SVG points. Prepare the artwork first, choose a real curve-fitting tracer, and validate the rendered result before delivery.

---

## 1. Success definition

A successful delivery is **not** merely a file ending in `.svg`. Every delivered asset should be:

1. **One asset per SVG**
   - One SVG contains one requested illustration/sticker/icon/mark.
   - A source sheet with many creatures, heads, icons, or stickers must be separated before tracing.
   - A single scene that deliberately contains several characters may remain one asset if it is clearly one composition.

2. **Actually vector artwork**
   - Visible art is represented by `<path>`, `<g>`, `<circle>`, etc.
   - Do **not** place the original PNG/JPEG inside `<image href="data:...">` and call it an SVG.
   - Do **not** use a white rectangle as a fake transparent background.

3. **Transparent outside the artwork**
   - The SVG canvas contains no opaque background path/rectangle.
   - Rendered on a grey, dark, or colored surface, only the intended illustration is visible.
   - White highlight shapes inside a colored illustration may be retained when they are part of the art.

4. **Smooth and pleasant at large size**
   - Curves are native Bézier/spline curves where the original calls for them.
   - Deliberate corners are preserved in geometric art.
   - There are no stair-stepped outlines caused by tracing every raster-pixel corner.
   - The result remains visually faithful to the supplied source; it is not a newly generated reinterpretation.

5. **Organized and auditable**
   - Files use stable, descriptive names.
   - Assets are grouped into style collections when there are many of them.
   - A manifest identifies source file, crop area, tracer, and important settings.
   - A ZIP is tested before delivery.

---

## 2. The rules: MUST, SHOULD, MAY

### MUST

- Inspect every source image before processing it.
- Determine whether it contains one illustration, a grid, a collage, or overlapping compositions.
- Use a curve-fitting vectorization tool for the final trace; use **Potrace** for clean monochrome ink art and a color-capable spline tracer such as **VTracer** for true multi-tone/color artwork.
- Remove or omit the exterior background. It must not become an SVG path.
- Raster-preview every SVG before delivery, preferably against a medium-grey background that reveals transparent areas and white shapes.
- Validate that each SVG parses as XML and contains no embedded raster `<image>` element.
- Keep original source files unchanged. Work in a staging/output directory.
- Preserve original image proportions and do not silently stretch illustrations.
- Deliver a manifest and a visual index/contact sheet whenever there are more than a handful of assets.

### SHOULD

- Build a small visual benchmark on representative images before batch processing.
- Choose parameters by art type, not one global setting for every image.
- Use the cleanest/largest supplied source; avoid tracing screenshots of screenshots where possible.
- Use a small safety margin when cropping, then trim only transparent exterior space.
- Document exceptions: partial edge motifs, deliberate text/stamps, signatures that remain, or scenes intentionally kept together.
- Keep an intermediate binary master (`.pbm`/`.png`) only in a staging folder so it can be inspected if a trace looks wrong.

### MAY

- Offer two trace variants for a difficult illustration **only when the user asks for options**.
- Use a small amount of denoising/despeckling when JPEG grain or write-up texture is visibly being traced.
- Manually edit a few nodes after tracing if that is the smallest way to correct a clear defect.
- Preserve a signature, label, or decorative text if it is clearly part of the supplied illustration. If it is a watermark or separate attribution, ask before removing it.

---

## 3. The quality failure to avoid

### The bad approach

Do **not** do this:

1. Detect foreground pixels with OpenCV.
2. Call `findContours`.
3. Emit every contour sample as `M x y` or `L x y` commands in an SVG.
4. Repeat for every JPEG shade/color cluster.

This produces SVG syntax, but it is not a polished trace. It bakes pixel stair-steps, JPEG noise, and thousands of unnecessary nodes into the artwork. It can also create broken holes, noisy color halos, and incorrectly retained background fragments.

### The better approach

1. Create a clean artwork mask or color master **first**.
2. Give that master to a tracer that fits **Bézier curves/splines**, not raw pixel steps.
3. Keep the tracer output intact; do not re-approximate it with rough polygon code.
4. Render, inspect, and only then ship it.

Potrace is specifically designed to trace a black-and-white bitmap into paths composed of Bézier and corner segments. Its important controls are `turdsize`, `turnpolicy`, `alphamax`, `opticurve`, and `opttolerance`. See the official library documentation: <https://potrace.sourceforge.net/potracelib.pdf>.

VTracer is useful when a source truly needs multiple colors/tonal layers. Its current documentation describes spline/polygon/pixel modes, thresholding, adaptive processing, palette controls, and curve simplification: <https://github.com/visioncortex/vtracer>.

---

## 4. Preflight: inspect before touching files

Before tracing, create an image inventory.

For every source, record:

| Field | What to identify |
|---|---|
| File name | Preserve the source filename in the manifest. |
| Dimensions | Small images may need more careful thresholding; do not upscale blindly. |
| Layout | Single illustration, regular grid, irregular collage, or one composed scene. |
| Background | Pure white, off-white write-up, transparent PNG, colored field, or textured/photographed surface. |
| Art colors | Pure black, black + one color, flat multi-color, or gradients/grey chrome. |
| Art type | Organic ink, logo, geometric icon, pixel art, linocut, manga line art, etc. |
| Risks | Watermark, signature, text, edge clipping, two illustrations touching, or write-up texture. |
| Planned tracing mode | Potrace monochrome, color spline tracing, manual cleanup, or ask user. |

### Make an overview/contact sheet

For 10+ sources, create a labeled overview sheet. This prevents accidental duplication, missed files, poor grouping, and misunderstanding a collage as a single illustration.

### Resolve ambiguity before bulk processing

Ask the user only when it materially affects the result, for example:

- “Should this artist signature remain?”
- “Do you want each small star separately, or the star cluster as one sticker?”
- “This source includes a cropped edge motif; should I preserve it as seen or omit it?”

Do **not** ask for routine, obvious choices. If every image is clearly a single artwork on white, proceed.

---

## 5. Decide the tracing strategy

Use this decision guide.

```text
Is the art a clean black/dark ink drawing on white or near-white write-up?
  └─ Yes → Potrace binary workflow (preferred).

Does the art contain intentional flat colors or multiple grey/chrome facets?
  └─ Yes → Color/spline workflow (VTracer or equivalent).

Is it pixel art?
  └─ Preserve pixels deliberately: use a pixel mode, not an organic spline mode.

Is it a photograph, shaded painting, or highly textured scan?
  └─ Automatic vectorization may not be appropriate. Ask whether a simplified
     vector interpretation is acceptable, or use a color workflow with a stated
     limited palette.

Is the background colored but the foreground is simple?
  └─ Segment the background first. Never trace the full colored canvas unless it
     is intentionally part of the illustration.
```

### Recommended default engines

| Source type | Primary tool | Why |
|---|---|---|
| Black line art, black silhouettes, logos, linocuts, tattoo designs | **Potrace** | Clean compact Bézier curves from a controlled binary mask. |
| Black-and-white cartoon art with white negative spaces | **Potrace** | Trace only black; white exterior and white counters remain transparent. |
| Flat multi-color sticker art | **VTracer color/spline** or one Potrace trace per clean color layer | Keeps colored regions without treating JPEG shades as dozens of colors. |
| Chrome, glossy grey, distinct tonal facets | **VTracer color/spline** | Preserves a limited number of tonal layers. |
| Pixel art | VTracer `pixel` mode or manually constructed grid SVG | Do not “smooth” intended pixels. |
| Clean geometric symbols | Potrace with sharper corner settings | Preserves hard angles and straight sections. |

---

## 6. Potrace workflow for high-contrast black-on-white illustrations

This is the default workflow for the kinds of simple black ink images that trace best.

### 6.1 Prepare a clean binary master

Potrace traces the black/white master it is given. Therefore, thresholding is an artistic decision, not a minor technical step.

#### Good preparation principles

- Convert to grayscale.
- Select a threshold that retains the intended ink edge without admitting white-write-up JPEG noise.
- Use Otsu thresholding as a **starting estimate**, then make a small controlled adjustment if needed.
- Keep the result strictly black and white: black ink is foreground; white is background.
- Crop to actual ink content with a small margin.
- Avoid blur unless source noise makes it necessary. Excess blur rounds thin features and removes character.

#### Example Python preprocessing

```python
from PIL import Image
import cv2
import numpy as np

rgb = np.array(Image.open("source.jpeg").convert("RGB"))
gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)

# Otsu finds a practical divide between black ink and near-white write-up.
otsu, _ = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
threshold = int(np.clip(otsu + 7, 118, 165))  # starting rule, not a law

# Black ink = 0; white canvas = 255.
binary = np.where(gray < threshold, 0, 255).astype(np.uint8)

# Use a slightly less strict mask only to find crop bounds.
bbox_mask = gray < min(205, threshold + 42)
ys, xs = np.where(bbox_mask)
pad = max(8, round(min(gray.shape) * 0.018))
x0, x1 = max(0, xs.min()-pad), min(gray.shape[1], xs.max()+1+pad)
y0, y1 = max(0, ys.min()-pad), min(gray.shape[0], ys.max()+1+pad)

binary_crop = binary[y0:y1, x0:x1]
Image.fromarray(binary_crop).convert("1").save("work/asset.pbm")
```

#### Background handling

- For white/near-white backgrounds, **do not** create a white SVG object. The white pixels simply disappear because only black pixels are traced.
- For warm/off-white write-up, threshold the dark ink and omit the write-up. Do not vectorize the cream color unless the write-up itself is intentionally part of the design.
- For a colored background, build a foreground mask based on color distance/flood fill, or use a color tracer. Only remove background connected to the outside edge; preserve enclosed white or light areas that are part of the artwork.

### 6.2 Trace with Potrace

Convert to PBM/BMP deliberately; Potrace builds may not all accept PNG directly.

```bash
potrace work/asset.pbm \
  --svg \
  --output output/asset.svg \
  --turnpolicy minority \
  --turdsize 1 \
  --alphamax 1.0 \
  --opttolerance 0.18
```

#### Potrace parameter guide

| Parameter | What it does | Starting values |
|---|---|---|
| `--turnpolicy` | Resolves ambiguous diagonal connections. | `minority` is a strong general default for illustration ink. |
| `--turdsize` | Removes tiny isolated traced regions. | `1` for detailed ink/print art; `2–4` for obvious JPEG specks. Do not use a high value without checking small details. |
| `--alphamax` | Controls corner detection vs smooth curves. | `1.0` for organic ink; `0.55–0.80` for geometric icons; avoid `0` unless the art should remain polygonal. |
| `--opttolerance` | Allows adjacent Bézier curves to be merged. | `0.10–0.20` preserves detail; `0.20–0.35` can simplify clean, broad silhouettes. |
| `--opttolerance` too high | Reduces nodes but can visibly soften narrow bends and details. | Never set large values blindly. |

#### Good presets

**Organic ink / manga / hand-drawn cat**

```bash
potrace asset.pbm -s -o asset.svg -z minority -t 1 -a 1.0 -O 0.18
```

**Geometric badge / sharp icon / framed symbol**

```bash
potrace asset.pbm -s -o asset.svg -z minority -t 1 -a 0.72 -O 0.10
```

**Noisy scan with clearly unwanted specks**

```bash
potrace asset.pbm -s -o asset.svg -z minority -t 3 -a 1.0 -O 0.18
```

Never assume these values are universal. Generate a small preview and inspect the result at 400–800% zoom before processing the whole batch.

### 6.3 Preserve transparency in Potrace output

Potrace’s monochrome SVG output normally contains a black `<g>`/`<path>` and no white background rectangle. This is what you want.

Do not add an opaque white `<rect>` just because the original JPEG had a white page.

---

## 7. Color and multi-tone workflow

Use this only when the different colors/greys are visually meaningful: for example, a chrome star, colored sticker, or illustration with intentional flat color planes.

### 7.1 Do not use raw JPEG colors as-is

JPEG anti-aliasing creates many near-identical edge colors. If each becomes a path, the SVG turns into noisy halos.

Instead:

1. Crop first.
2. Decide whether the image is really a small flat palette or a gradient-heavy image.
3. Use a limited/purposeful color precision or palette.
4. Use spline fitting.
5. Remove only the true outer background layer.

### 7.2 VTracer spline example

Python package APIs change over time, so inspect the locally installed version. A representative VTracer Python call is:

```python
import vtracer

vtracer.convert_image_to_svg_py(
    "work/cropped.png", "output/asset.svg",
    colormode="color",
    hierarchical="stacked",
    mode="spline",
    filter_speckle=3,
    color_precision=7,
    layer_difference=10,
    corner_threshold=60,
    length_threshold=4.0,
    max_iterations=12,
    splice_threshold=42,
    path_precision=3,
)
```

For current VTracer CLI versions, use the tool’s `--help`; modern releases expose presets, color/black-and-white modes, palette control, curve fitting modes, thresholding, and simplification. Official reference: <https://github.com/visioncortex/vtracer>.

### 7.3 Safely remove the VTracer background

Many color tracers include a full-canvas near-white background path. Removing **all** white paths is wrong because it can delete interior highlights.

Only remove a path if all of the following are true:

- It is the first/lowermost background path.
- It covers the full canvas from `(0,0)` to width/height.
- Its fill is nearly white (for example `#FEFEFE`/`#FFFFFF`).
- Removing it leaves the actual highlights still present.

Then raster-preview against grey. If white highlight shapes vanish, restore them and remove only the full-canvas path.

### 7.4 Alternative: one Potrace trace per flat color layer

For truly flat 2–5 color artwork, a highly controllable alternative is:

1. Quantize to a deliberate palette.
2. Build one binary mask per palette color.
3. Trace each mask separately with Potrace.
4. Combine the output groups in a single SVG with the correct fill colors.

This works well when VTracer introduces too many tonal facets. It requires careful layer ordering and must preserve holes/counters.

---

## 8. Cropping rules for grids, collages, and single images

### Single illustration

- Crop to the entire intended mark with a small outer margin.
- Do not crop so tightly that whiskers, sparkles, ink splatters, or expressive line ends are cut off.
- Remove blank exterior canvas after tracing only if it is genuinely blank.

### Regular grid

- Infer rows/columns from centers and divide along the whitespace between items.
- Crop each cell, then content-trim inside that cell.
- Never run connected-components globally and assume each component is one illustration; line art is often disconnected.

### Irregular collage

- Make a visual crop plan first.
- Use manual rectangles separated by visible whitespace.
- Treat a label plus its character as one sticker when they are intentionally grouped.
- Do not include accidental neighboring art in the crop.

### Overlapping illustrations

- If two independent illustrations physically overlap, automatic splitting may damage them.
- Ask whether the user wants them kept as one composition, or make a manual masking/editing pass.
- Never silently duplicate overlapping fragments into two output SVGs.

### Text, signatures, and watermarks

- Decorative/intentional lettering can remain as part of an illustration.
- Artist signatures and user-facing watermarks are ambiguous. Preserve them by default unless the user instructs removal or the user clearly owns/provides rights to remove them.
- Do not remove tiny marks indiscriminately: freckles, stars, eyes, stipple, and texture are often intentional.

---

## 9. Quality assurance: mandatory gates before delivery

### 9.1 Technical checks

For every output SVG:

```bash
# XML parsing check
python - <<'PY'
from pathlib import Path
import xml.etree.ElementTree as ET
for p in Path("SVG_Output").rglob("*.svg"):
    ET.parse(p)
print("All SVG files parse as XML")
PY

# Must not contain an embedded raster image or an opaque page rectangle.
grep -R '<image\|<rect' SVG_Output --include='*.svg'
```

A `<rect>` is not always wrong, but it must be reviewed. A full-canvas white rectangle breaks transparent-background delivery.

### 9.2 Visual checks

Rasterize every SVG for inspection. Test on at least:

- White background: catches missing dark detail.
- Mid-grey/checker background: catches white canvas/background paths and transparency errors.
- Dark or saturated background: catches unintended white flood-fill regions and haloing.
- Large scale (4× or more): catches unsmooth paths, threshold damage, and holes.

Create a thumbnail contact sheet of the final SVG renders. This is much faster and more reliable than opening hundreds of files one-by-one.

### 9.3 Content checks

Verify:

- Exactly one requested illustration per file.
- No neighboring crop fragment.
- No accidentally retained page edge, screenshot border, or blank card.
- No lost fine feature that should be visible at normal viewing size.
- No wrong orientation, stretching, or clipping.
- The delivered file count matches the manifest and the source plan.

### 9.4 Package checks

```bash
zip -qr transparent_svg_collection.zip SVG_Output
unzip -t transparent_svg_collection.zip
```

Do not announce completion until the archive passes its integrity test.

---

## 10. Recommended delivery structure

```text
SVG_Output/
├── README.md
├── RESEARCH_AND_METHOD.md
├── manifest.csv
├── collection_index.html
├── build_report.json
├── 01_character_and_portrait_icons/
│   ├── 01_glasses_character.svg
│   └── ...
├── 02_cats_and_kawaii_creatures/
│   └── ...
├── 03_ink_prints_and_ornaments/
│   └── ...
└── 04_graphic_marks/
    └── ...
```

### File naming

Use:

```text
NN_descriptive_asset_name.svg
```

Examples:

```text
01_glasses_character.svg
14_fishbowl_cat.svg
31_chrome_star.svg
```

Avoid source-platform names, random hashes, Unicode-heavy filenames, and duplicate names. Keep the original filename in the manifest rather than forcing it into the output filename.

### Minimum manifest columns

```csv
number,asset,file,source,collection,engine,mode,threshold,source_crop,output_canvas
```

This makes every result traceable and reproducible.

---

## 11. A reliable agent execution plan

Use this order. Do not skip ahead to mass conversion.

### Phase A — Understand

1. List all supplied images and dimensions.
2. Build an overview sheet for multi-image jobs.
3. Identify layout, background, palette, and likely tracing engine for each image.
4. Ask only necessary clarifying questions.

### Phase B — Prove the method

5. Select 2–4 representative assets: one organic line drawing, one detailed print, one geometric mark, one color/grey mark if present.
6. Produce small trace candidates using the selected engines.
7. Render them large on a neutral background.
8. Compare to originals and tune thresholds/curve settings.
9. Freeze a small set of parameter profiles by art type.

### Phase C — Produce

10. Create individual crops or use the single source image as the crop.
11. Trace with the appropriate profile.
12. Remove exterior background only.
13. Write stable names and manifest rows immediately.

### Phase D — Inspect

14. Raster-preview every result in a final contact sheet.
15. Spot-check at high zoom, especially thin lines, eyes, small decorations, sharp corners, and areas with holes.
16. Correct outliers individually instead of degrading the entire batch with a global setting.

### Phase E — Package

17. Add README, research/method notes, manifest, and optional local HTML index.
18. Validate XML, transparency, absence of embedded raster content, expected counts, and ZIP integrity.
19. Present the final ZIP—not intermediate files—as the deliverable.

---

## 12. Common mistakes and direct fixes

| Mistake | Why it fails | Correct response |
|---|---|---|
| Using OpenCV contours as final SVG paths | Preserves raster stair-steps and creates too many nodes. | Use Potrace/VTracer curve fitting. |
| Tracing JPEG color clusters directly | Produces color halos/noise around edges. | Threshold to binary or use limited intentional palette/spline tracing. |
| One threshold for every image | Thin ink disappears in one source; background noise appears in another. | Estimate per image, inspect, then adjust slightly. |
| Removing all white shapes | Deletes intentional white highlights and interior shapes. | Remove only the exterior/full-canvas background path. |
| Keeping a white rectangle behind the art | Output is not transparent. | Omit the background path/rectangle. |
| Aggressive blur or morphology | Destroys line endings, eyes, texture, and hand-drawn character. | Use only tiny/targeted denoise; let Potrace despeckle minimally. |
| High `turdsize` to clean noise | Deletes intentional dots, stipple, freckles, and small stars. | Start at `1`; increase only after visual inspection. |
| High simplification tolerance | Changes silhouette and makes art generic. | Prefer small tolerances and inspect at high zoom. |
| Applying smooth splines to pixel art | Erases its intended blocky design. | Use pixel mode or preserve the grid. |
| Using only a white preview background | Hides a white background path in the SVG. | Always preview on grey/checker and dark backgrounds too. |
| Delivering an SVG with `<image>` inside | It is a wrapper around a raster, not a usable vector asset. | Reject/rebuild it using vector paths. |
| Declaring success without visual QA | Technical validity alone does not prove visual quality. | Render, inspect contact sheet, and correct outliers. |
| Overwriting old outputs | Makes comparison and recovery impossible. | Version output folders, e.g. `SVG_Output_v2`. |

---

## 13. Creativity and fidelity guidance

This workflow is a guide, not a prison.

- **Fidelity wins** when the user wants clean versions of supplied art. Preserve expressive asymmetry, natural roughness, and intentional ink texture.
- **Simplification is acceptable** only when the user requests icon cleanup, logo reduction, laser/cut-file preparation, or a deliberately minimal style.
- **Do not invent detail** that is absent from the source. A vectorizer can smooth a boundary; it cannot reliably reconstruct a missing eye, fingertip, letter, or texture.
- **Do not force uniformity** across distinct styles. A linocut print, pixel icon, chrome star, and manga head should not receive the same tracing mode.
- When a source is too low-resolution or too compressed for a faithful result, say so and offer either a high-quality source request or a clearly labeled simplified redraw option.

---

## 14. Final acceptance checklist

Before presenting the result, answer **yes** to every item:

- [ ] Did I inspect every source and understand its layout?
- [ ] Does each SVG contain exactly one intended illustration/composition?
- [ ] Are the outside backgrounds transparent?
- [ ] Did I use actual vector paths, with no embedded raster image?
- [ ] Did I use a curve-fitting tracer rather than raw contour polygon export?
- [ ] Did I choose thresholds and smoothing based on the individual art type?
- [ ] Did I render-preview all final SVGs on a non-white background?
- [ ] Did I check high-zoom details on representative and difficult assets?
- [ ] Did I create a manifest, readable names, and style-based folders where useful?
- [ ] Does the ZIP pass an integrity test?

If any answer is **no**, the task is not finished.
