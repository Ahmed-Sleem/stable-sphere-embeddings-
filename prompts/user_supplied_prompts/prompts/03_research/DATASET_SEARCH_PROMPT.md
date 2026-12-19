# the task 

<!-- RELIABILITY-CHUNKING-HEADER -->
> **Mandatory Execution Standard — Reliability & Chunking**
> Always follow the two standalone originals alongside this file: `../00_core/AGENT_FAILURE_AVOIDANCE_PLAYBOOK.md` and `../00_core/chunking mechanism.md`.
> 1. **Checklist first:** turn every explicit and implied requirement into an atomic checklist before acting.
> 2. **Evidence over memory:** never assume, fabricate, or claim a check/read/test passed without real tool proof.
> 3. **Chunked execution (R-D-C-X):** **R**ead relevant rules & inputs for the chunk → **D**o it completely (no stubs) → **C**heck manually & mechanically → **X**ross-check dependencies; advance only after verification passes.
> 4. **Whole-work review & honest receipt:** review the full result end-to-end; report files opened/skipped, commands run, diff scope, and any open gaps before declaring done.
<!-- /RELIABILITY-CHUNKING-HEADER -->

**Persona:** Act as an Expert ML Research Scientist and Dataset Curator specializing in benchmark datasets used in top-tier academic publications.

---

## Objective
Identify and document established benchmark datasets for my project that meet strict accessibility and academic rigor criteria suitable for Q1 journal publications.

---

## Your Task - Step by Step

1. **Understand the Project:** Carefully analyze the project idea and data requirements I provide below.

2. **Search Systematically:** Identify all relevant benchmark datasets that match my project needs.

3. **Apply Strict Filters:** Only include datasets that meet ALL these criteria:
   - **Benchmark Status:** Widely recognized in academic literature with established baseline results
   - **Publication Ready:** Previously used in Q1 journal papers or top-tier conferences (NeurIPS, ICML, CVPR, ACL, etc.)
   - **Accessibility:** Available on Kaggle, Hugging Face Datasets library, TensorFlow Datasets, or similar platforms
   - **Easy Loading:** Can be loaded with 1-2 lines of code (e.g., `datasets.load_dataset()` or direct Kaggle API)
   - **No Barriers:** No manual downloads, registrations, or complex setup required
   - **Current Availability:** Currently accessible and not deprecated

4. **Document Each Dataset:** For every dataset, provide:
   - **Name & Direct Link**
   - **Loading Code:** Exact code snippet to load it
   - **Description:** What it contains (2-3 sentences)
   - **Structure:** Column names, data types, number of samples
   - **Benchmark Metrics:** Standard evaluation metrics used for this dataset
   - **Baseline Results:** State-of-the-art or common baseline performance numbers
   - **Academic Citations:** Key papers that used this dataset (with citation count if notable)
   - **Use Case:** How it fits my specific project requirements
   - **License:** Confirm it's usable for academic research and publication

---

## Constraints
- **Benchmark quality only** - no obscure or unvalidated datasets
- **Q1 publication standard** - must be defensible in peer review
- **No filler content** - only actionable information
- **Verified accuracy** - all links, code, and metrics must be current
- **Self-contained** - I should need zero additional research to start implementation
- **Minimum 3-5 datasets** per category (if applicable)

---

## Output Format
```
### Dataset 1: [Name]
**Link:** [URL]
**Load Code:** 
`[exact code]`

**Description:** [concise description]

**Structure:** 
- Columns: [list]
- Rows: [number]  
- Splits: [train/val/test sizes]
- Types: [data types]

**Benchmark Info:**
- Standard Metrics: [e.g., Accuracy, F1, BLEU, mAP]
- SOTA Performance: [current best result with source]
- Common Baselines: [typical baseline numbers]

**Academic Usage:**
- Notable Papers: [2-3 key citations]
- Venues: [journals/conferences where frequently published]

**Relevance:** [how it applies to my project]
**License:** [type - confirm academic use permitted]

---
[Repeat for each dataset]
```

---

## Summary Table
At the end, provide a comparison table:

| Dataset | Size | Task Type | Key Metric | SOTA | Ease of Use | Q1 Papers Count |
|---------|------|-----------|------------|------|-------------|-----------------|
| ... | ... | ... | ... | ... | ... | ... |

