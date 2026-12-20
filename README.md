# Stable Sphere Embeddings

**Two runs. Same data, same configuration, same budget. Different seed. How far apart do they land — and what
does the temperature of the contrastive objective have to do with it?**

This repository answers that with measurements, not intuitions: 59 arms on a real sentence encoder
(`all-MiniLM-L6-v2`, 2×T4), five real corpora, three seeds each, plus a longer CPU-instrument campaign on real
text and a from-scratch re-derivation of every baseline we could re-run.

```
pip install git+https://github.com/Ahmed-Sleem/stable-sphere-embeddings-.git
spex recipe --corpus agnews --goal reproducibility --drift 0.08
```

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue.svg)](pyproject.toml)
[![tests](https://img.shields.io/badge/tests-30%20passing-brightgreen.svg)](tests/)
[![deps: numpy](https://img.shields.io/badge/deps-numpy%20only-lightgrey.svg)](requirements.txt)

---

## The finding

**1. Spread is driven by two things, and only one of them is obvious.** *Drift* — the mean cosine distance the
fine-tune puts between its embeddings and the frozen encoder's — controls spread **within** a temperature:
R² **0.96–0.99** across four families on four corpora. But drift alone does not set it. Across temperatures on
yelp the soft arms move **2.6× further and disagree 5.8× less** (pooled r = **−0.20**). Temperature sets the
*price* of movement; drift sets *how much* movement you got. That is why every comparison here is run at **matched
drift**: it removes the movement confound — and, as the table below shows, it still leaves temperature separating
spread by 76–93 %.

**2. Temperature decides what the movement costs.** At *matched drift* — the only fair comparison — a soft fixed
temperature buys a large reduction in seed-to-seed disagreement and **never costs quality** — on the corpora large
enough to price it, it is free; on a 980-row training set it is a *gain*:

| corpus | labels | quality headroom | T = 0.30 vs the T = 0.05 default, at matched drift |
|---|---|---|---|
| agnews | 4 topics | 0.039 | **−76.1 % spread**, Δclass-NN **+0.005** |
| 20ng | 6 categories | 0.148 | **−83.9 % spread**, Δclass-NN **+0.029** |
| emotion | 6 affect classes | 0.031 (**none**) | **−84.4 % spread**, Δclass-NN +0.006 |
| yelp | 5 stars | 0.017 (**none**) | **−85.9 % spread**, Δclass-NN +0.001 |
| bbc-news | 5 categories | 0.048 (marginal) | **quality RISES with T** (0.669 → 0.810), spread flat — soft is better on both axes |

Five corpora, three domains, two label types. Only agnews and 20ng can price quality; the rest constrain spread. The cleanest pair in the study, both arms measured with no
interpolation: drift **0.1855** → PIP **0.3545**; drift **0.1829** → PIP **0.0257**, quality **+0.008**.
**−93 %.**

Only **two of the four** corpora can test the quality axis at all — see [Limits](docs/LIMITATIONS.md). That is a
measurement, not a choice: both flat corpora have fine-grained labels the encoder cannot resolve at all.

**3. The annealing schedules this project was built around lose.** A constant soft temperature beats a
soft→sharp schedule by **0.038 and 0.030 class-NN** on exactly the two corpora where quality has room to move,
and ties on the third. The schedule was the premise; the measurement killed it.

## The frontier

Every lever we can defend, measured on agnews. Two ends, nothing in the middle:

| lever | what it is | spread | class-NN | use it when |
|---|---|---|---|---|
| **T = 0.005** | quality end | highest | **best** | one run is enough and accuracy is the point |
| T = 0.05 | the old default | middle | middle | *nothing — dominated at both ends* |
| **T = 0.30** | reproducibility end | **5–8× lower** | unchanged | seeds must agree |
| T = 0.10 | — | **a hole** | — | never: bimodal, do not interpolate |
| anneal 0.30 → 0.01 | the original premise | low | **costs quality** | never: dominated by a constant 0.30 |

The plateau's edges are measured too: **nothing sharper than T ≈ 0.005 is worth running** (+19 % spread for
+0.001 quality), and T = 0.10 is excluded because the frontier is discontinuous there, not because it was untried.

## Use it

**As a library** — numpy only, no GPU, no torch:

```python
from spex import recommend, matched, ARMS
from spex.metrics import gram, spread, drift, class_nn

r = recommend("agnews", goal="reproducibility", drift=0.08)
# {'temperature': 0.3, 'lr': 1.17e-05, 'expected_pip': 0.0997, 'vs_default_dpip': -0.777,
#  'expected_class_nn': 0.707, 'measured_window': (0.0534, 0.0886), ...}
```

`spex.metrics` scores *your* runs, whatever produced them: `spread()` (mean pairwise PIP over a family of runs),
`drift()`, `class_nn()`, `ndcg_at_k()`, `recall_at_k()`, `effective_rank()`, `hubness()`. A run that wins spread
while `effective_rank` collapses toward 1 has died, not stabilised — that is the trap this metric set exists to
catch.

**As a command line:**

```bash
spex recipe  --corpus 20ng --goal reproducibility --drift 0.07   # what to run
spex recipe  --list                                             # every measured window
spex compare --corpus agnews                                     # all levers at matched drift
spex export  --out results/tables                                # regenerate the repo's tables
```

It refuses to extrapolate. Ask for a drift no arm covered and it prints the measured window and stops, rather than
inventing a number.

**For a corpus the table does not cover**, `spex.select` chooses the temperature with measured arms instead:

```python
import spex
from spex.select import model_from_sims, select

model = model_from_sims(sims)     # frozen cosine Gram matrix, milliseconds
out = select(model, q_probe, lam=1.0, band=(0.005, 1.0))
# q_probe(T) -> class-NN of ONE training run at T.  5-7 runs, one seed each.
# out["T"], out["edge"]   # edge = "sharp"/"soft" when the answer is outside what was searched
```

The free half is a power law in the effective number of negatives (beta 0.4, measured 0.36 and 0.41); the measured
half is the local slope of class-NN; the loop jumps to where the two marginal prices are equal, and always runs both
ends of the band because the objective is not unimodal. Offline it lands on **T = 1.0**, the argmax of the
nine-row measured ladder, at every rate tested (regret 0.000, 5–7 runs), and reports the soft edge on bbc-news.

**It has now run live**, on `20ng` — a corpus that is not in any of its fits: **5 arms at one seed plus 5 learning-rate
solves (15 runs)**, pick **T = 2.0, `edge="soft"`**, which is the ladder's argmax at λ = 0.2/0.5/1.0/2.0 (ratio 1.00×,
regret 0.000), against **31 runs** for the ladder it replaces. The two things that run did *not* establish are in
[`docs/RESULTS.md`](docs/RESULTS.md) and in [A64/A65](docs/records/AUDIT_AND_TODO.md): the argmax was a band edge at
every rate tested, and the two end arms understated the corpus's quality range eight-fold.

**A second live run found a real defect.** The interior test (`PROBE="N"`, agnews) has now run twice and both
runs end on a band edge, so it reports **no verdict** on the interior regime — but the second run showed why. The
selector priced stability from its two end arms alone: on agnews those read a quality range of **0.0112** where the
run's own five arms span **0.1410** (**12.6×** too cheap), which made the sharp edge strictly preferable at every
rate. The answer is now re-scored with the range over all measured arms — the search itself is unchanged, so the
first version's flapping cannot come back. On the recorded arms the pick moves from **0.005** (what the live run
chose) to **0.5**, the best measured quality at the lowest drift; offline it costs 98 % instead of 100 % of
synthetic draws within 2 % regret. Two side-results came out clean: the T ≈ 0.1 quality dip reproduces at one
seed, and the one-seed arm cost holds (**0.7409** at three seeds against **0.7405** at one). The numbers are in
[`results/raw/probe_N_agnews.json`](results/raw/probe_N_agnews.json), findings F36/F37, todo A64/A65/A68.

**As a notebook:** [`notebooks/quickstart.ipynb`](notebooks/quickstart.ipynb) — runs in seconds on CPU.

## The rule

1. **Temperature is a choice, not a search.** It picks a point on a frontier that is already measured.
2. **Learning rate sets how far you move.** Target a drift, not a loss. The same drift at two temperatures is
   comparable; the same learning rate is not.
3. **Stop at the drift you targeted.** Steps and learning rate are two currencies for the same thing.
4. **Report the frontier, never a single number.** No setting in this repository is best at accuracy *and* best at
   spread, and any write-up that claims both is claiming something the data contradicts.

## What is measured

| metric | what it is | why it is here |
|---|---|---|
| **spread** / **PIP** | mean pairwise disagreement between the seeds' cosine Gram matrices, normalised | the object of study; rotation- and permutation-invariant, so it cannot be satisfied by relabelling |
| **drift** | mean `1 − cos(z, z_frozen)` | the controlling variable; makes runs comparable |
| **class-NN** | k-NN purity on the anchors | quality endpoint, no classifier to train |
| **nDCG@10 / recall@100** | labelled retrieval on held-out queries | the endpoint a collapsed embedding cannot fake |
| **effective rank / hubness** | `exp(entropy(spectrum))`, k-occurrence skew | collapse and hubness guards, printed every run |

Every arm reports all of them. Nothing in this repository is quoted from PIP alone.

## What did not work

Negative results are results. All of these were measured, not assumed:

- **Annealing.** Dominated by a constant soft temperature wherever quality has headroom.
- **Whitening, centred kernel, adaptive temperatures via entropy.** Whitening "wins" on spread by collapsing the
  geometry (class-NN .247, effective rank 331 → base .714 / 139). The entropy parameterisation is structurally
  blind: for every T ≤ 0.02 it returns the same effective-negative count.
- **Four formulas for the temperature.** A frozen-encoder rule finds the spread floor and cannot see quality; a
  scale-following controller cools itself into sharper runs; a neff-held controller moves the right way and loses on
  a bad target; `PIP·√neff` is not a law (CV 49 %). What replaced them is a procedure, not a formula — and it is
  now measured live on a corpus outside every fit (probe M, 20ng: PASS, 15 runs vs 31).
- **Batch ordering tricks, EMA, Polyak, per-corpus hyperparameters, rotation gauges.** All inert or harmful; the
  ordering effect is already the dominant randomness source (33.2 % of baseline disagreement survives fixing it).
- **Genetic search.** Dropped for cause after the knobs it searched over were shown to be confounded.
- **Our own earlier published arms** (`combo`, `spex_b1`, `spex_rel`, `spex_h1`) lose badly at this width.
- **A temperature rule you can compute before training (probe L).** `T* = 0.45 · T_unif`, where `T_unif` is the
  temperature at which the softmax over negatives goes uniform — one number, from the frozen encoder, in
  milliseconds. On a corpus it had never seen it landed **within 6 % of the ladder's minimum PIP** (0.0778 vs
  0.0729, inside seed noise). It also **missed the temperature the harmony score wanted by 2.78×**, because that
  optimum was set by quality, and on a 980-row training set the quality axis **reverses sign** — softer is better
  on both axes. So it ships as a *spread-floor estimator*, never as a temperature selector. The law behind it,
  `PIP·√neff` constant, failed at CV 49 %. [Probe L](docs/RESULTS.md#probe-l--bbc-news-the-rule-finds-the-floor-and-stops-there).
- **An adaptive temperature (probes I and J).** Two pre-registered designs, two verdicts, both negative. The first
  test passed and the pass was void (the grid was calibrated on a similarity scale 6× too large, and a temperature
  floor quietly turned half the "adaptive" arms into a constant). The second used **exact twins** — same starting
  temperature, same lr, same data, same seeds — and settled it: when the controller holds its temperature it
  changes spread by **−1.4 %**; when it moves, it moves *sharper* (0.30 → 0.078), because the similarity scale it
  re-reads each step **shrinks ~4×** during a soft run — and pays **+134 %** spread for it. It is a temperature
  selector, not a stabiliser. [Both post-mortems](docs/RESULTS.md#probe-i--void).
- **Two corpora chosen for quality headroom that had none** (emotion, yelp). Headroom cannot be predicted from a
  task description; it has to be measured, and both times the measurement contradicted the prediction.

## Repository map

```
spex/                 the method as importable code: the measured table, the metrics, the recipe rule, the CLI
tests/                22 tests that pin every number the README quotes
notebooks/            quickstart.ipynb — CPU, seconds
probes/               the experiment harnesses (one-cell Kaggle probe, full runner, CPU real-text engine, figures)
results/tables/       every table behind the claims (CSV) + the measured temperature table (JSON)
results/raw/          the raw sweep outputs (JSON)
results/figures/      the figures
docs/FINDINGS.md      claim → number → artefact → status. If it is not in here, it is not a finding
docs/RESULTS.md       the evidence trail, probe by probe, including what each probe got wrong
docs/METHOD.md        the method precisely: objectives, temperature modes, drift control
docs/LIMITATIONS.md   what this cannot say
docs/records/         the working records: probe logs, audit, changelog
paper/PAPER.md        the write-up draft: text first, LaTeX only after it freezes
docs/research/        prior art: 39 sources, ~45 baselines, and what each one does NOT show
```

## Reproducing the measurements

The GPU probe is **one self-contained cell**. On Kaggle (2×T4), nothing to edit:

```python
import os
os.environ["PROBE"] = "H"                     # probe letter, see docs/RESULTS.md
!rm -rf /kaggle/working/spex_repo && git clone -q --depth 1 https://github.com/Ahmed-Sleem/stable-sphere-embeddings-.git /kaggle/working/spex_repo
%run /kaggle/working/spex_repo/probes/spex_probe.py
```

The reference-widening cell is the same one line with the other probe name:

```python
import os
os.environ["PROBE"] = "G2"
!rm -rf /kaggle/working/spex_repo && git clone -q --depth 1 https://github.com/Ahmed-Sleem/stable-sphere-embeddings-.git /kaggle/working/spex_repo
%run /kaggle/working/spex_repo/probes/spex_probe.py
```

36 arms × 3 seeds in ~21 min, cached per arm so a dropped session resumes where it stopped.

**The method's own test** is the same cell with one letter changed — it runs the selector live against a 3-seed
ladder on a corpus the selector has not seen (`20ng`), ~25 min:

```python
import os
os.environ["PROBE"] = "M"
!rm -rf /kaggle/working/spex_repo && git clone -q --depth 1 https://github.com/Ahmed-Sleem/stable-sphere-embeddings-.git /kaggle/working/spex_repo
%run /kaggle/working/spex_repo/probes/spex_probe.py
```

It ends with one `RESULT_JSON` line (pick, edge, arms spent, and the per-rate verdict table) — that line is the
answer to "does the selector work on a corpus it was not built on".

**And the interior case** is the same cell a third time (`PROBE="N"`): agnews at drift 0.10 against probe G's measured
ladder, where the harmony argmax is T = 0.300 — strictly inside the band, so the price match itself is what gets
tested rather than the both-ends rule. ~10 min, and it is a *mechanism* test, not a transfer test: agnews is the
corpus β was read from. **The reference has now been widened** (`PROBE="G2"`, 3 seeds, drift 0.1007): T = 0.5 / 0.8 /
1.0 read **0.729 / 0.750 / 0.756** class-NN, PIP 0.140 / 0.132 / 0.131 — so the widened ladder's argmax is **T = 1.0,
the soft edge, at every rate**, and the "interior argmax at 0.3" was the boundary of a grid that stopped there (F38).
**agnews has no interior optimum**, and neither live corpus does; the interior test is retired rather than failed
(A64). One trap worth knowing: a fresh clone reuses the path, so a kernel that already imported `spex` runs last
run's package — probe N's third run did exactly that and is recorded invalid (A69). The probe now purges the cached
module and prints a sha1 of `spex/select.py`; quote that hash, or restart the session. It has run twice and both runs are **VOID** (a corrupted reference row, then a pick on the
sharp edge) — the second run's arms are what exposed the 12.6× mispricing above. A third run needs the reference
ladder extended to T ≈ 0.5–1.0 first: the ladder stops at 0.3, and the run's own 0.5 arm beats it (0.729 against
0.692), so at present the reference cannot adjudicate the corpus it is asked to judge. The CPU real-text
campaign is `probes/realtext_lab.py` + `probes/rt_engine.py`; its corpora are fetched by
`probes/fetch_real_text.py`.

Every result in the repository, where it lives and what it claims: [`docs/RESULTS_MAP.md`](docs/RESULTS_MAP.md).

The manuscript is [`paper/main.tex`](paper/main.tex) — one LaTeX file, figures in TikZ/pgfplots, numbers pinned to
`results/`. Build with `pdflatex main.tex` twice. The claim plan is [`paper/PLAN.md`](paper/PLAN.md); the earlier
markdown draft [`paper/PAPER.md`](paper/PAPER.md) is superseded and kept for history.

## Limits

- **One encoder.** `all-MiniLM-L6-v2`, 22.7 M parameters. Whether the frontier moves for a 110 M model is
  unmeasured.
- **Three seeds, 150 steps, batch 32.** Enough to separate a 76 % spread difference; not enough to resolve small
  effects, and every report of one is marked as noise here.
- **Quality is corpus-dependent.** emotion has no quality headroom at all, so it can test the spread axis and
  nothing else. That is reported, not hidden.
- **Drift is a dominant axis, not the whole story** — the residual after conditioning on drift is real.
- **No reproducibility claim is made about bitwise outputs.** Two runs in the same pinned environment reproduce a
  geometry; nothing here claims more.

## Citation

```bibtex
@software{sleem2026sphere,
  author = {Sleem, Ahmed},
  title  = {Stable Sphere Embeddings: the measured temperature horizon for contrastive fine-tuning},
  year   = {2026},
  url    = {https://github.com/Ahmed-Sleem/stable-sphere-embeddings-},
  note   = {v0.6.0, MIT}
}
```

MIT licensed — see [LICENSE](LICENSE). Contributions of measured arms on other encoders are welcome; the table in
`spex/data.py` is the single source of truth and `spex export` regenerates everything downstream from it.
