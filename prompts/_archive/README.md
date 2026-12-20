# Archive — Superseded, Merged & Redacted Source Files (2026-12-15)

All replaced originals are preserved reversibly here (nothing was permanently deleted). All GitHub PATs, API keys, admin credentials, and live VPS details in `A1` were **scrubbed/redacted** per user instruction.

## Batch 1 — No-Conflict Merges (`_archive/no_conflict_sources/`)

| Group | Archived Original(s) | Destination |
|---|---|---|
| **A2** | `SANITIZED_AGENT_RULES_GENERAL.md`, `AGENT_RULES_SANITIZED_ACTIVE.md`, `AGENT_RULES_SANITIZED_ACTIVE (1).md` | `00_core/AGENT_RULES_SANITIZED.md` |
| **A3** | `agent general task.md`, `agent general task updated.md` | `AGENT_GENERAL_TASK_WORKFLOW.md` *(folded into `00_core/AGENT_RULES_SANITIZED.md` §0.0 in Batch 2)* |
| **A4** | `03_research/PAPER_REVIEW_REVISION_LAW.md`, `03_research/PAPER_REVIEW_REVISION_LAW updated.md` | `03_research/PAPER_REVISION_PLAYBOOK.md` *(via Batch 3)* |
| **B2** | `02_design/UI Governance Contract.txt`, `02_design/Rectangle-UI-Rules (2).md` | `02_design/UI_GOVERNANCE_CONTRACT.md` |
| **B3** | `03_research/prompt to do background reserach.txt`, `03_research/general background research.txt` | `03_research/BACKGROUND_RESEARCH_PROMPT.md` |
| **C1a** | `chunking mechanism.md` | Restored untouched standalone original at `00_core/chunking mechanism.md` |
| **C1b** | `avoid over generation rules.md`, `code_asset_reuse_mechanism.md` | `00_core/MINIMAL_CODE_AND_REUSE_PLAYBOOK.md` |

## Batch 2 & 3 — User-Approved Conflict Merges (`_archive/merged_conflicts/`)

| Group | Archived Original(s) | Destination |
|---|---|---|
| **A1** | `AGENT_RULES.md`, `AGENT_RULES copy.md`, `AGENT_RULES copy 2.md`, `AGENT_RULES_updated_2026-07-23.md` *(secrets, creds, VPS IP/details, `currently 29`, `One PR per repo` scrubbed)* | Non-secret reusable rules → `00_core/AGENT_RULES_SANITIZED.md` §20 |
| **A3→A2** | `AGENT_GENERAL_TASK_WORKFLOW.md` | `00_core/AGENT_RULES_SANITIZED.md` §0.0 |
| **C1c** | `DEVELOPMENT_REQUIREMENTS.md` | `00_core/AGENT_RULES_SANITIZED.md` §21 |
| **B1** | `03_research/PAPER_REVIEW_REVISION_LAW.md`, `03_research/PAPER_REVISION_MASTER_RULES.md` | `03_research/PAPER_REVISION_PLAYBOOK.md` *(LaTeX-only; Word `.docx` rules remain archived in `PAPER_REVIEW_REVISION_LAW.md` §22)* |
| **B4** | `03_research/PAPER_WRITING_MASTER_PLAN.md` | `03_research/PAPER_BUILD_PLAYBOOK.md` v2.0 *(+ lossless split in `03_research/paper_build_playbook_chapters/`)* |
| **B5** | `github_repos_rules.md` | Generic rules/safe PAT push → `01_engineering/GITHUB_PROJECT_UPLOAD_LAW.md`; personal defaults → `08_personal/AHMED_PREFERENCES.md` |
| **B6** | `03_research/code generation template.txt` | `03_research/EXPERIMENT_CODE_MASTER_RULES.md` v2 |
| **C2** | `03_research/RESEARCH_PAPER_OPERATING_LAW.md` *(180 KB monolith)*, `generl write-up writing.txt`, `advanced write-up generation .txt`, `prmpt to create poc.txt`, `research plan template.txt`, `Q1paper.txt` | Lean orchestrator at `03_research/RESEARCH_PAPER_OPERATING_LAW.md` v2; `Q1paper.txt` → `08_personal/Q1_PAPER_PROMPT.md` |
| **C3** | `03_research/review template.txt`, `mohamed's prompts/review-write-up.md` | `03_research/PEER_REVIEW_PROMPT.md` *(`QUICK` / `FULL` dual mode)* |
| **C4** | `mohamed's prompts/huminzeskill.md`, `mohamed's prompts/Q1skill para.md` | `04_skills/humanizer.md` & `04_skills/academic-humanizer-q1.md` *(YAML & headings cleaned)* |
