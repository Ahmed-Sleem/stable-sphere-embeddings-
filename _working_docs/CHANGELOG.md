# CHANGELOG

Session-level summaries only. Details and command output live in `IMPLEMENTATION_LOG.md`.

## 2026-12-19 — session 2

**What changed**

- Merged `origin/main` (`151bd41`, the general prompt/playbook library) into the session branch —
  clean, no conflicts.
- Flattened the library from `prompts/user_supplied_prompts/prompts/` to `prompts/` (no internal
  reference broke; verified by grep before moving).
- Added the two chat attachments: the iterative candidate-search playbook →
  `docs/playbooks/`; the previous bundle README → `docs/handoff/`.
- Integrated both into `MAP.md`: mandatory core reads, a task→file routing table for the whole
  library, the playbook as the general method-creation procedure (with the project's frozen numbers
  as the binding variant), and an explicit precedence/conflict table.
- Created the three records the research law requires: `_working_docs/AUDIT_AND_TODO.md`,
  `IMPLEMENTATION_LOG.md`, `CHANGELOG.md`.
- Updated `README.md` layout section.

**Validation**

- `grep -rl "user_supplied_prompts" prompts/` → empty before the move.
- Every path cited in `MAP.md` §2 and §8 exists on disk (checked with a loop over the listed files).
- No archived log, result, protocol rule or history entry was edited in this session.

**Delivered**

- Branch pushed; merged into `main` directly as instructed (no approval round-trip).

**Next step**

- Blocked on the real sphere encoder (A1 in the audit). Until it arrives: no new experiments, no
  genetic cycle, no Kaggle job.

## 2026-12-19 — session 1

- Unpacked `Archive.zip` + the nested `.md.zip`, discarded `__MACOSX`, deleted both archives.
- Reorganised 77 files into `docs/ {handoff, protocol, history, studies, addenda}`, `code/`, `logs/`,
  `results/ {json, csv}`, `archive/dossier/` (Git-ignored, 64 MB).
- Wrote `README.md`, `MAP.md`, `code/README.md`, `code/run_local.sh`, `.gitignore`, and an audit note.
- Re-ran two archived scripts as an audit: one byte-identical, one identical to 1e-15 with different
  bitwise hashes across library builds. Recorded as a new datum, not as a contradiction.
- Commit `4c314ff`, pushed.
