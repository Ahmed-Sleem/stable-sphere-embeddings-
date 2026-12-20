# Reproducing

Three levels, in increasing cost. Nothing here needs editing before it runs.

## 1. The claims in this repository, from the shipped table (seconds, CPU, numpy only)

```bash
pip install -e .
python -m unittest discover -s tests -v     # 22 tests pin every number the README quotes
spex compare --corpus agnews                # the matched-drift table, recomputed from spex/data.py
spex recipe  --corpus 20ng --goal reproducibility --drift 0.07
spex export  --out results/tables           # regenerates results/tables/ from the shipped table
```

`spex/data.py` is the single source of truth; `results/tables/` is regenerated from it, so the two cannot drift
apart.

## 2. The GPU measurements (one cell, ~21 min on 2×T4)

On Kaggle, paste and run; the letter selects the sweep and every result prints to the notebook:

```python
import os
os.environ["PROBE"] = "H"                  # A..J; what each one answered is in docs/RESULTS.md
os.environ["PROBE_CORPUS"] = "agnews"      # agnews | emotion | 20ng | yelp
!rm -rf /kaggle/working/spex_repo && git clone -q --depth 1 https://github.com/Ahmed-Sleem/stable-sphere-embeddings-.git /kaggle/working/spex_repo
%run /kaggle/working/spex_repo/probes/spex_probe.py
```

- `probes/spex_probe.py` — the probe harness: single file, `# %%` markers are inert, one cell by design.
- `PROBE_STEPS`, `PROBE_LRS`, `PROBE_LEVERS` are smoke-test knobs only; a smoke run is not a result and says so.
- State is cached per arm under `/kaggle/working/spex_probe/`, so a dropped session resumes where it stopped.
- `probes/spex_v2_kaggle.py` — the fuller runner (stage A/B/C arms, baselines, figures).

## 3. The CPU real-text campaign (hours, no GPU)

```bash
python probes/fetch_real_text.py          # writes the corpora
python probes/realtext_lab.py             # TF-IDF -> SVD(384) features
python probes/rt_engine.py                # the fine-tune the rt_* numbers come from
python probes/rt_leaderboard.py           # the 120-row baseline catalogue
python probes/rt_confound.py              # the two-coordinate confound
python probes/rt_sources.py               # the ordering decomposition
python probes/rt_isocompute.py            # equal-budget sweep
python probes/rt_figures.py               # results/figures/rt_*.png
```

Outputs land in `results/tables/` (CSV) and `results/raw/` (JSON).

## Conventions that make runs comparable

| knob | value | why it matters |
|---|---|---|
| steps | 150 | batch 32 → 4 800 sample-passes; every probe in the table uses the same budget |
| seeds | 11, 12, 13 | three, and effects below ~5 % are called noise |
| split | 3000 train / 600 anchor / 150 query | anchor set drives class-NN, query set drives nDCG/recall |
| device | 2×T4, one run per GPU | per-device generators; `torch.manual_seed` is never used (it reseeds every device) |
| comparison | matched drift | equal learning rate is not a fair comparison, see `docs/METHOD.md` §3 |
