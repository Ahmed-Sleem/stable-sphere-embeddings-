# Agent Prompt & Rules Map

**Purpose:** The single routing index for the organized prompt library. Pick the narrowest sufficient playbook(s) for a task, then open and follow the named source file(s). Never treat this index as a replacement for reading the source files.

## Folder Structure

| Folder | What lives here |
|---|---|
| `00_core/` | Mandatory reliability & chunking originals, sanitized master agent rules, planning, reuse/minimal-footprint, brainstorming, prompt creation |
| `01_engineering/` | GitHub upload law, Chrome extension, Tauri macOS, PWA, OTA-shell (+ split chapters), Passkey/WebAuthn, SEO |
| `02_design/` | GUI rules, UI governance contract, website/pixel style presets, SVG vectorization, logo animation, Cyrkil design system, web-design bookmarks |
| `03_research/` | Broad research law, modular write-up orchestrator, Phases 1–14 playbooks (`PAPER_BUILD_PLAYBOOK` + split chapters, figures, experiments, peer review, LaTeX revision) |
| `04_skills/` | Ready-to-load YAML agent skills (`humanizer.md`, `academic-humanizer-q1.md`) |
| `05_business_and_study/` | Opportunity scouting and exhaustive file-content extraction |
| `06_references/` | Reference docs (consult only — not task prompts) |
| `07_scripts/` | Standalone code utilities (not prompts) |
| `08_personal/` | Personal / institution-specific defaults (**use only when explicitly requested**) |
| `_archive/` | Reversible backups of all superseded/merged originals (secrets scrubbed; see `_archive/README.md`) |

## Mandatory First Read (Every Task)

1. **`00_core/AGENT_FAILURE_AVOIDANCE_PLAYBOOK.md`** *(untouched original)* — universal reliability, evidence, verification, risk gates, and completion standard.
2. **`00_core/chunking mechanism.md`** *(untouched original)* — staged execution workflow (understand → plan → chunk → R-D-C-X → whole-work review → readiness).
3. All active playbooks, rules, prompts, skills, and chapter indexes carry a concise mandatory Reliability & Chunking header block linking back to both originals.

*(Reference docs, bookmarks, raw scripts, and personal preferences stay free of execution headers.)*

---

## Routing at a Glance

| User task / deliverable | Read first | Add when applicable |
|---|---|---|
| **Every task (mandatory backbone)** | `00_core/AGENT_FAILURE_AVOIDANCE_PLAYBOOK.md` + `00_core/chunking mechanism.md` | Scale checklist & receipt ceremony to task risk/size |
| General task / software engineering | `00_core/AGENT_RULES_SANITIZED.md` *(§0.0 Quick Loop, §20 code/web-search/recovery, §21 lifecycle/deploy/handoff)* | `00_core/MINIMAL_CODE_AND_REUSE_PLAYBOOK.md`; `00_core/PLAN_CREATION_PLAYBOOK.md` for non-trivial builds |
| Brainstorming / deep exploration | `00_core/AGENT_GENERAL_TASK_BRAINSTORMING.md` | `00_core/PLAN_CREATION_PLAYBOOK.md` once direction is chosen |
| Author a new reusable prompt | `00_core/PROMPT_CREATOR_PROMPT.md` | `00_core/AGENT_RULES_SANITIZED.md` §0.0 |
| UI / website / product design | `02_design/GENERAL_GUI_AGENT_RULES.md` + `02_design/UI_GOVERNANCE_CONTRACT.md` | Style/craft guide below as needed; `02_design/WEB_DESIGN_RESOURCES.md` for inspiration |
| Broad research (reports, theses, discovery) | `03_research/RESEARCH_DISCOVERY_VALIDATION_AND_PUBLICATION_LAW.md` | `03_research/RESEARCH_PAPER_OPERATING_LAW.md` for manuscripts |
| Full research write-up lifecycle | `03_research/RESEARCH_PAPER_OPERATING_LAW.md` *(lean modular orchestrator)* | Delegates to the phase-specific playbooks in `03_research/` |
| Build & write a LaTeX write-up from results | `03_research/PAPER_BUILD_PLAYBOOK.md` *(or `03_research/paper_build_playbook_chapters/INDEX.md`)* | `03_research/FIGURE_MASTER_RULES.md`; `04_skills/academic-humanizer-q1.md` |
| Experiment code (Kaggle single-cell) | `03_research/EXPERIMENT_CODE_MASTER_RULES.md` *(v2: 3–5 seeds, stdout-only, resume cache)* | `03_research/RESEARCH_PAPER_OPERATING_LAW.md` Appendix F |
| Peer review a write-up (`QUICK` 6-line or `FULL`) | `03_research/PEER_REVIEW_PROMPT.md` | Read the full manuscript first |
| Revise a LaTeX write-up after peer review | `03_research/PAPER_REVISION_PLAYBOOK.md` *(LaTeX only, append-only old results, minimal disclosure)* | `03_research/EXPERIMENT_CODE_MASTER_RULES.md` if new runs are needed |
| Humanize prose / remove AI patterns | `04_skills/humanizer.md` *(general/blog)* **OR** `04_skills/academic-humanizer-q1.md` *(Q1 academic — never mix)* | Check target tone first |
| Publish a repo to GitHub | `01_engineering/GITHUB_PROJECT_UPLOAD_LAW.md` *(generic; safe in-chat PAT push & live-URL-only override)* | `08_personal/AHMED_PREFERENCES.md` **only if explicitly requested** |
| PWA (no app store) | `01_engineering/PWA_NO_APP_STORE_PLAYBOOK.md` | `01_engineering/GENERAL_SEO_READINESS_PLAYBOOK.md`, `01_engineering/PASSKEY_WEBAUTHN_PLAYBOOK.md`, or `06_references/WALLET_PASSES_RESEARCH.md` only if in scope |
| OTA-shell native wrapper app | `01_engineering/OTA_SHELL_APP_ARCHITECTURE_PLAYBOOK.md` *(or `01_engineering/ota_shell_app_playbook_chapters/INDEX.md`)* | `01_engineering/PASSKEY_WEBAUTHN_PLAYBOOK.md`, `02_design/GENERAL_GUI_AGENT_RULES.md` |
| Passkey / WebAuthn sign-in | `01_engineering/PASSKEY_WEBAUTHN_PLAYBOOK.md` | `00_core/AGENT_RULES_SANITIZED.md` + `00_core/PLAN_CREATION_PLAYBOOK.md` |
| Chrome extension (MV3) | `01_engineering/CHROME_EXTENSION_PLAYBOOK.md` | `00_core/AGENT_RULES_SANITIZED.md` + `02_design/GENERAL_GUI_AGENT_RULES.md` |
| macOS desktop app (Tauri v2) | `01_engineering/TAURI_MACOS_APP_PLAYBOOK.md` | `00_core/AGENT_RULES_SANITIZED.md` + `01_engineering/GITHUB_PROJECT_UPLOAD_LAW.md` |
| Public website SEO | `01_engineering/GENERAL_SEO_READINESS_PLAYBOOK.md` | Design & engineering rules |
| Opportunity / business scouting | `05_business_and_study/OPPORTUNITY_SCOUT_PLAYBOOK.md` | `03_research/RESEARCH_DISCOVERY_VALIDATION_AND_PUBLICATION_LAW.md` |
| Exhaustive extraction of supplied files | `05_business_and_study/COMPLETE_FILE_EXTRACTION_PROMPT.md` | `00_core/chunking mechanism.md` |

---

## `00_core/` — Universal Agent Rules & Process

| File | Role |
|---|---|
| `00_core/AGENT_FAILURE_AVOIDANCE_PLAYBOOK.md` | **Mandatory first read (untouched original).** Reliability, evidence, hard/soft verification, risk gates, worker/leader discipline, and receipt format. |
| `00_core/chunking mechanism.md` | **Mandatory execution backbone (untouched original).** Staged chunk-by-chunk workflow with R-D-C-X verification and whole-work review. |
| `00_core/AGENT_RULES_SANITIZED.md` | Master sanitized general agent rules — consolidates sanitized rules (A2), quick task loop (§0.0), reusable non-secret rules from the legacy agent-rules lineage (§20), and development/deployment/handoff discipline (§21). All secrets/VPS details scrubbed. |
| `00_core/MINIMAL_CODE_AND_REUSE_PLAYBOOK.md` | Combined minimal-footprint coding & local-first reuse (Part I) + external web/GitHub discovery & adaptation (Part II). |
| `00_core/PLAN_CREATION_PLAYBOOK.md` | Full audited, phase-ready project planning playbook with phase-card templates and red-team questions. |
| `00_core/AGENT_GENERAL_TASK_BRAINSTORMING.md` | 3-phase ideation & topic deep-dive workflow before planning. |
| `00_core/PROMPT_CREATOR_PROMPT.md` | Prompt-engineering recipe for optimizing user drafts into structured prompts. |

## `01_engineering/` — Platforms, Apps, Auth, SEO & Publishing

| File | Role |
|---|---|
| `01_engineering/GITHUB_PROJECT_UPLOAD_LAW.md` | Generic GitHub publishing law (v2): story-first or technical-only options, zero personal info until asked, live-URL-only README override, and safe in-chat PAT push snippet. |
| `01_engineering/CHROME_EXTENSION_PLAYBOOK.md` | End-to-end Manifest V3 Chrome extension blueprint. |
| `01_engineering/TAURI_MACOS_APP_PLAYBOOK.md` | Web-based macOS desktop app workflow using Tauri v2 (start with its intake questions). |
| `01_engineering/PWA_NO_APP_STORE_PLAYBOOK.md` | Offline-first, installable PWA architecture without app stores. |
| `01_engineering/OTA_SHELL_APP_ARCHITECTURE_PLAYBOOK.md` | Full single-file OTA-shell native wrapper playbook (~99 KB, untouched original). |
| `01_engineering/ota_shell_app_playbook_chapters/INDEX.md` | **AI-friendly split chapters** (6 lossless chapters) for loading only the needed section of the OTA playbook. |
| `01_engineering/PASSKEY_WEBAUTHN_PLAYBOOK.md` | Passwordless WebAuthn/passkey implementation & debugging playbook. |
| `01_engineering/GENERAL_SEO_READINESS_PLAYBOOK.md` | Platform-neutral SEO readiness, launch, and audit playbook. |

## `02_design/` — UI Governance, Systems, Styles & Vector Craft

| File | Role |
|---|---|
| `02_design/GENERAL_GUI_AGENT_RULES.md` | Broad tech-independent production GUI standard. |
| `02_design/UI_GOVERNANCE_CONTRACT.md` | Strict enterprise UI token, layout, engaged-state (WCAG 1.4.11), RTL, destructive-action, and typed i18n contract. |
| `02_design/WEBSITE_STYLE_PLAYBOOK.md` | Ultra-minimal, bright, frosted-glass, one-accent, elegant-motion website preset. |
| `02_design/styles/PIXEL_VISUAL_STYLE.md` | Complete pixel-art visual style preset & tokens. |
| `02_design/AI_AGENT_SVG_VECTORIZATION_GUIDE.md` | Production guide for converting raster illustrations into clean transparent SVGs. |
| `02_design/LOGO_CONSTRUCTION_ANIMATION_PLAYBOOK.md` | Architectural SVG logo construction animation choreography (`1.85s` cycle). |
| `02_design/DESIGN_SYSTEM.md` | *Project-specific reference (Cyrkil)* — use only when working on Cyrkil or explicitly adopting its tokens. |
| `02_design/WEB_DESIGN_RESOURCES.md` | Short curated bookmark list (5 inspiration/code URLs). |

## `03_research/` — Research & Academic Papers

| File | Role |
|---|---|
| `03_research/RESEARCH_DISCOVERY_VALIDATION_AND_PUBLICATION_LAW.md` | Broad research operating law (discovery, validation, experiments, reports, theses, AI/retrieval protocol). |
| `03_research/RESEARCH_PAPER_OPERATING_LAW.md` | Lean modular write-up-lifecycle orchestrator (v2): Phases 1–15 routing table + workspace schema + Appendices A–I & L. *(180 KB original archived.)* |
| `03_research/IDEA_GENERATION_PROMPT.md` | Phase 1 — Generate candidate research ideas from scope/datasets. |
| `03_research/IDEA_IMPROVEMENT_PROMPT.md` | Phase 2 — Strategic brainstorming to refine an existing idea. |
| `03_research/BACKGROUND_RESEARCH_PROMPT.md` | Phase 3 — Dual-state 4-pillar background research with optional Strict Q1/Q2 mode. |
| `03_research/ORGANIZE_BACKGROUND_RESEARCH_PROMPT.md` | Phase 4 — Structure collected literature while preserving citation traceability. |
| `03_research/DATASET_SEARCH_PROMPT.md` | Phase 5 — Benchmark dataset discovery and curation. |
| `03_research/RESEARCH_PROPOSAL_GUIDE.md` | Phase 8 — Formal research proposal blueprint. |
| `03_research/EXPERIMENT_CODE_MASTER_RULES.md` | Phase 9–10 (v2) — Single-cell Kaggle experiment code: web-search Kaggle specs first, resume cache, stdout-only results, 3 seeds min / 5 normal, startup self-test. |
| `03_research/PAPER_BUILD_PLAYBOOK.md` | Phase 11 (v2.0, ~101 KB full single file) — Evidence-first `P0–P10` LaTeX/Overleaf playbook + Writing Craft, Blueprint, `figstyle.tex`, IEEE Starter, Slop Watch-List & Checklists. |
| `03_research/paper_build_playbook_chapters/INDEX.md` | **AI-friendly split chapters** (7 lossless chapters) for loading only the active `P0–P10` phase or writing companion. |
| `03_research/FIGURE_MASTER_RULES.md` | Publication-grade figure rules (color, typography, uncertainty, multi-panel, pgfplots/TikZ, captions). Pair with `03_research/PAPER_BUILD_PLAYBOOK.md`. |
| `03_research/PROJECT_NAMING_PROMPT.md` | Phase 12 — Research/product naming & brand strategy candidates. |
| `03_research/PEER_REVIEW_PROMPT.md` | Phase 13 — Dual-mode peer reviewer (`MODE: QUICK` = exact 6 single-sentence comments; `MODE: FULL` = full referee report). |
| `03_research/PAPER_REVISION_PLAYBOOK.md` | Phase 14 (v2) — **LaTeX-only** revision playbook: strict append-only old results, both `\rev` macro options, short untouched-results policy paragraph + minimal disclosure, plus field appendices D–H. |

## `04_skills/` — Ready-to-Load YAML Agent Skills

| File | Role |
|---|---|
| `04_skills/humanizer.md` | General `humanizer` v2.8.0 skill (YAML cleaned) — natural, varied voice for blogs/essays/general writing. |
| `04_skills/academic-humanizer-q1.md` | Academic `academic-humanizer-q1` v1.0.0 skill (YAML & Markdown headings restored) — formal neutral prose, zero em dashes, plagiarism reduction for Q1 journals. **Do not mix with `04_skills/humanizer.md`.** |

## `05_business_and_study/` — Scouting & Extraction

| File | Role |
|---|---|
| `05_business_and_study/OPPORTUNITY_SCOUT_PLAYBOOK.md` | Framework for discovering and scoring company problems, project ideas, and contacts. |
| `05_business_and_study/COMPLETE_FILE_EXTRACTION_PROMPT.md` | Exhaustive file-content extraction and visual-description prompt. |

## `06_references/` — Reference Docs (Consult Only)

| File | Role |
|---|---|
| `06_references/ARENA_AGENT_CAPABILITIES.md` | Measured Arena.ai sandbox capability/limits reference (snapshot dated `2026-11-08` — verify current behavior if critical). |
| `06_references/WALLET_PASSES_RESEARCH.md` | Deep engineering research on Apple Wallet & Google Wallet passes (compiled `2026-12-11` — verify current platform policies). |

## `07_scripts/` — Code Utilities

| File | Role |
|---|---|
| `07_scripts/console_download_3d_model.js` | Browser-console JavaScript snippet for exporting Three.js scenes (code utility, not a prompt). |

## `08_personal/` — Personal & Institution-Specific (Use Only When Requested)

| File | Role |
|---|---|
| `08_personal/AHMED_PREFERENCES.md` | Ahmed's GitHub handle/noreply email, light-only UI preference, 3D GLB/WebP poster-first rules, and concise update style. **Never apply to generic repos unless asked.** |
| `08_personal/Q1_PAPER_PROMPT.md` | Legacy EJUST ML Q1 LaTeX write-up prompt (contains institution-specific author emails — replace before submission). |

---

## Archive (`_archive/`)

All superseded, merged, redacted, and retired originals are preserved reversibly under `_archive/` (indexed in `_archive/README.md`). Zero live PATs, API keys, passwords, or VPS IPs remain anywhere in the library or archive.
