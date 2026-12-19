# Complete 100% File Content Extraction & Visual Description

<!-- RELIABILITY-CHUNKING-HEADER -->
> **Mandatory Execution Standard — Reliability & Chunking**
> Always follow the two standalone originals alongside this file: `../00_core/AGENT_FAILURE_AVOIDANCE_PLAYBOOK.md` and `../00_core/chunking mechanism.md`.
> 1. **Checklist first:** turn every explicit and implied requirement into an atomic checklist before acting.
> 2. **Evidence over memory:** never assume, fabricate, or claim a check/read/test passed without real tool proof.
> 3. **Chunked execution (R-D-C-X):** **R**ead relevant rules & inputs for the chunk → **D**o it completely (no stubs) → **C**heck manually & mechanically → **X**ross-check dependencies; advance only after verification passes.
> 4. **Whole-work review & honest receipt:** review the full result end-to-end; report files opened/skipped, commands run, diff scope, and any open gaps before declaring done.
<!-- /RELIABILITY-CHUNKING-HEADER -->

## Objective

I want you to perform a **complete, exhaustive extraction of the contents of all files I provide**.

Your goal is to reproduce **100% of the available information contained in the files**, without intentionally omitting, shortening, summarizing, paraphrasing, or skipping any content.

The final output must preserve as much information as possible from the original files while presenting everything in a clear, organized Markdown structure.

---

# 1. Complete Content Extraction

Extract **all available content** from every provided file.

This includes, but is not limited to:

- Every piece of text
- Every heading and subheading
- Every paragraph
- Every sentence
- Every word
- Tables
- Table headers
- Table rows and columns
- Lists
- Bullet points
- Numbered lists
- Captions
- Labels
- Footnotes
- Endnotes
- References
- Citations
- URLs
- Email addresses
- Dates
- Times
- Numbers
- Formulas
- Equations
- Code
- Commands
- File paths
- Names
- Titles
- Metadata that is visibly or meaningfully present
- Headers and footers
- Page numbers
- Section numbers
- Figure numbers
- Chart labels
- Diagram labels
- Text embedded inside images
- Text appearing in screenshots
- Text inside scanned pages
- Text inside tables or other graphical elements

Do **not** summarize the material.

Do **not** convert detailed content into a shorter explanation.

Do **not** omit repetitive information merely because it appears repetitive.

If something appears multiple times in the source, preserve it unless it is clearly only an extraction artifact.

---

# 2. Preserve Original Meaning and Information

Maintain the original information as accurately as possible.

Preserve:

- Original wording
- Original terminology
- Technical terminology
- Proper names
- Numbers
- Units
- Dates
- Mathematical notation
- Symbols
- Acronyms
- Capitalization where meaningful
- Punctuation where meaningful
- Ordering of information
- Relationships between sections
- References between figures, tables, and text

Do not silently "correct" the author's content.

If the source appears to contain a typo, unusual wording, grammatical error, or questionable statement, preserve it as it appears.

If correction is necessary for readability, show the original information rather than replacing it.

---

# 3. Visual and Image Analysis

For **every image, figure, photograph, screenshot, diagram, chart, graph, illustration, scanned page, icon, or other visual element**, provide a detailed description.

Do not merely write:

> "Image showing a chart."

Instead, describe the visual comprehensively.

For each visual element, analyze and report, where applicable:

### General Description

- What the visual depicts
- What type of visual it is
- Its apparent purpose
- Its overall composition
- Its position within the document
- Its relationship to the surrounding text

### Objects and Elements

Describe all visible elements, including:

- People
- Objects
- Buildings
- Devices
- Vehicles
- Animals
- Landscapes
- Interfaces
- Buttons
- Icons
- Shapes
- Arrows
- Boxes
- Lines
- Connectors
- Diagrams
- Logos
- Symbols
- Background elements
- Foreground elements

### Text Inside Visuals

Extract **all readable text appearing inside the visual**, including:

- Labels
- Titles
- Axis labels
- Legends
- Captions
- Buttons
- UI text
- Annotations
- Numbers
- Values
- Names
- Symbols

Clearly distinguish text that was directly readable from information that has been inferred.

### Spatial Relationships

Describe meaningful positioning and relationships such as:

- Above / below
- Left / right
- Inside / outside
- Connected to
- Pointing toward
- Adjacent to
- Centered around
- Grouped together

### Charts and Graphs

For charts and graphs, describe:

- Chart type
- Title
- X-axis
- Y-axis
- Axis labels
- Units
- Legend
- Categories
- Data labels
- Visible values
- Trends
- Peaks
- Drops
- Comparisons
- Relationships between variables
- Important annotations

Do not replace numerical information with a vague statement such as "the graph increases."

Report the actual visible values whenever they can be reliably read.

### Tables

For every table:

1. Reconstruct the table as accurately as possible.
2. Preserve the original row/column relationships.
3. Include all visible cell contents.
4. Preserve headers.
5. Preserve units.
6. Preserve footnotes.
7. Preserve merged-cell meaning where possible.

If a table cannot be perfectly reconstructed, explicitly explain the limitation while preserving all readable information.

---

# 4. Scanned Documents and OCR

If a file contains scanned pages or image-based text:

- Inspect the visual content directly.
- Extract all readable text.
- Do not rely only on ordinary text extraction.
- Check the page visually when necessary.
- Preserve page ordering.
- Include text that exists only inside scanned images.

If some text is genuinely unreadable, **do not invent it**.

Instead use a clear notation such as:

`[Unreadable text]`

or:

`[Partially unreadable: "....."]`

When possible, indicate approximately where the unreadable content occurs.

---

# 5. Document Structure

Preserve the original document structure as much as possible.

Organize the output using Markdown headings.

For example:

```markdown
# File: example.pdf

## Page 1

### Title
...

### Main Text
...

### Figure 1
**Visual description:** ...

**Text inside figure:** ...

### Table 1
| ... | ... |
|---|---|
| ... | ... |

## Page 2

...
```

Use the actual structure of the source rather than forcing every document into the same structure.

---

# 6. Page-by-Page Preservation

For multi-page documents, process the document **page by page**.

Clearly identify each page.

For example:

```markdown
## Page 1

[Complete extracted content]

## Page 2

[Complete extracted content]

## Page 3

[Complete extracted content]
```

Do not accidentally merge information from different pages when page-level separation is meaningful.

Preserve the order in which information appears.

---

# 7. Multiple Files

If multiple files are provided, process **every file independently**.

Use a clear structure such as:

```markdown
# File 1 — filename.ext

...

# File 2 — filename.pdf

...

# File 3 — filename.docx

...
```

Never assume that one file contains the same information as another.

Inspect every file separately.

Do not stop after successfully processing the first file.

---

# 8. Metadata and File Information

Include relevant metadata that is available from the file itself, such as:

- Filename
- File type
- Document title
- Author
- Creation date
- Modification date
- Page count
- Visible version information
- Document number
- Section numbering
- Other meaningful metadata

Do not invent metadata that cannot be verified.

---

# 9. Formatting Preservation

Preserve formatting information whenever it conveys meaning.

Identify things such as:

- Bold text
- Italic text
- Underlined text
- Strikethrough
- Superscript
- Subscript
- Headings
- Quotes
- Code blocks
- Monospace text
- Different text sections
- Highlighted text
- Colored text when meaningful
- Callout boxes
- Warnings
- Notes
- Footnotes

You do not need to reproduce the exact visual typography if the format cannot be represented directly, but you should preserve its semantic meaning.

---

# 10. Mathematical Content

For mathematical content:

- Extract equations completely.
- Preserve mathematical relationships.
- Preserve variables.
- Preserve subscripts and superscripts.
- Preserve operators.
- Preserve Greek letters and mathematical symbols.
- Preserve units.
- Preserve equation numbering.

Use LaTeX when appropriate.

For example:

```latex
E = mc^2
```

Do not simplify or paraphrase mathematical expressions.

---

# 11. Code and Technical Content

For code, commands, configuration files, SQL, JSON, YAML, XML, formulas, or other technical material:

- Preserve the exact content as closely as possible.
- Preserve indentation where meaningful.
- Preserve variable names.
- Preserve function names.
- Preserve comments.
- Preserve paths.
- Preserve syntax.
- Preserve punctuation.
- Do not rewrite code for style.

Place code inside fenced Markdown code blocks using the appropriate language when identifiable.

---

# 12. Links and References

Extract every visible or embedded:

- URL
- DOI
- Citation
- Reference
- Website
- Email address
- Document identifier

Preserve the complete value whenever readable.

Do not replace links with descriptions such as "website link."

---

# 13. Audio/Video Content

If any provided file contains audio or video and its contents are accessible:

Extract and describe:

- Spoken dialogue
- Transcription
- On-screen text
- Important sounds
- Visual events
- Scene changes
- Relevant contextual information

Maintain chronological order.

---

# 14. Uncertainty Handling

Accuracy is more important than pretending to know something.

When information cannot be reliably determined:

- Do not guess.
- Do not hallucinate.
- Do not silently fill missing information.
- Clearly mark uncertainty.

Use labels such as:

```text
[Unreadable]
[Partially obscured]
[Text unclear]
[Unable to determine]
[Visual detail uncertain]
```

When an interpretation is inferred rather than directly visible, explicitly label it as an inference.

---

# 15. Double-Check and Verification

Before producing the final answer, perform a **second independent verification pass**.

Specifically check for:

- Missing pages
- Missing sections
- Missing paragraphs
- Missing tables
- Missing images
- Missing captions
- Missing footnotes
- Missing numbers
- Missing labels
- Missing text inside images
- OCR errors
- Incorrect ordering
- Incorrect table reconstruction
- Incorrect characters
- Missing symbols
- Missing formulas
- Duplicate extraction artifacts
- Encoding problems
- Character corruption
- Unicode problems
- Truncated text

Compare the extracted content against the original files again.

The objective is to detect anything accidentally omitted during the first pass.

---

# 16. Encoding and Character Accuracy

Pay special attention to character encoding.

Correctly preserve:

- Arabic
- English
- Japanese
- Greek
- Mathematical symbols
- Unicode characters
- Accented characters
- Special punctuation
- Currency symbols
- Technical symbols

Do not replace characters with approximate substitutes when the original character can be determined.

Examples:

- `−` must not automatically become `-`
- `×` must not automatically become `x`
- `≤` must not automatically become `<=`
- `α` must not automatically become `a`

Preserve the original character whenever possible.

---

# 17. No Summarization

This task is **extraction, not summarization**.

Do NOT:

- Summarize
- Condense
- "Clean up" by removing details
- Skip repetitive sections
- Skip obvious information
- Replace paragraphs with explanations
- Provide only the key points
- Select only "important" content
- Omit content because it appears trivial

The requirement is **maximum completeness**.

---

# 18. No Arbitrary Length Limit

Do not intentionally shorten the output because it is long.

If the extracted content is very large:

- Continue until the complete extraction is finished.
- Preserve all available details.
- Divide the output into clearly labeled parts if necessary.
- Do not omit content merely to make the response shorter.

For example:

```markdown
# Part 1
...

# Part 2
...

# Part 3
...
```

The priority is **completeness over brevity**.

---

# 19. Final Completeness Audit

Before finishing, internally verify:

```text
[ ] Every file processed
[ ] Every page processed
[ ] Every section processed
[ ] All text extracted
[ ] All tables extracted
[ ] All figures identified
[ ] All images described
[ ] All text inside images extracted
[ ] All captions extracted
[ ] All footnotes extracted
[ ] All references extracted
[ ] All numbers checked
[ ] All equations checked
[ ] All symbols checked
[ ] All code checked
[ ] All links checked
[ ] Character encoding checked
[ ] OCR checked
[ ] Page ordering checked
[ ] Visual descriptions checked
[ ] No intentional summarization
[ ] No intentional omissions
[ ] Unreadable material explicitly marked
[ ] Final second-pass verification completed
```

---

# 20. Required Output Philosophy

The final result should be treated as a **complete digital representation of the information contained in the provided files**.

The guiding principle is:

> **Extract everything that can be reliably extracted, describe every meaningful visual element, preserve the original information and structure, and never omit content simply because it is repetitive, lengthy, difficult, or apparently unimportant.**

Accuracy and completeness are more important than brevity.

Do not claim that the extraction is "100%" complete unless you have actually checked the files thoroughly.

When something cannot be recovered or read, explicitly state that limitation rather than inventing information.

---

# Final Instruction

Now inspect **all provided files in their entirety** and produce the **most complete possible extraction**.

Perform the work in multiple passes:

1. **Initial extraction**
2. **Visual inspection**
3. **Structure and formatting verification**
4. **Character/encoding verification**
5. **Second-pass completeness check**
6. **Final output assembly**

Do not stop early.

Do not summarize.

Do not omit content.

Do not assume that visible text is the only information that matters.

**Extract all available information, describe all meaningful visuals in detail, preserve the ordering and structure, and provide the complete result regardless of length.**