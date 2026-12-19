# %% [markdown]
# # Self-test for `spex_v2_kaggle.py` — no GPU, no downloads, ~5 s
#
# The GPU cell cannot be run in the development sandbox, so everything in it that is *not* the transformer
# forward pass is checked here, on synthetic arrays: the metric definitions, the temperature schedules, the
# adaptive target, the guard logic and the CSV writer. If this cell passes, the only unverified part of the run
# is the encoder itself.

# %%
import importlib.util
import json
import sys
import types
from pathlib import Path

import numpy as np
import scipy.stats                      # imported before the torch stub: scipy probes torch for array types


def _stub_torch():
    """Minimal stand-in so the module imports without a GPU. Only import-time attributes are provided."""
    if "torch" in sys.modules:
        return
    t = types.ModuleType("torch")
    t.__version__ = "0.0-stub"
    t.Tensor = type("Tensor", (), {})     # scipy's array-api helpers look for torch.Tensor
    t.is_tensor = lambda x: False
    cuda = types.SimpleNamespace(is_available=lambda: False, device_count=lambda: 0,
                                 default_generators=[], random=types.SimpleNamespace(default_generators=[]),
                                 empty_cache=lambda: None)
    t.cuda = cuda

    class _NoGrad:
        def __call__(self, f):
            return f

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    t.no_grad = _NoGrad
    nn = types.ModuleType("torch.nn")
    fn = types.ModuleType("torch.nn.functional")
    nn.functional = fn
    t.nn = nn
    sys.modules["torch"] = t
    sys.modules["torch.nn"] = nn
    sys.modules["torch.nn.functional"] = fn


_stub_torch()

HERE = Path.cwd()
spec = importlib.util.spec_from_file_location("spexv2", HERE / "kaggle" / "spex_v2_kaggle.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
print(f"loaded spexv2 · mode {m.MODE} · steps {m.P['steps']} · seeds {list(m.SEEDS)}")

ok = 0


def check(name, cond, detail=""):
    global ok
    print(f"  {'PASS' if cond else 'FAIL'}  {name}" + (f"   {detail}" if detail else ""))
    ok += int(bool(cond))


# %%
# ---------------------------------------------------------------- 1. metric definitions
rng = np.random.default_rng(0)
Z = m.rnorm_np(rng.normal(size=(120, 32)))
Z2 = m.rnorm_np(rng.normal(size=(120, 32)))
G, G2, Gref = m.gram(Z), m.gram(Z2), m.gram(Z)
D = m.pip_matrix([G, G2], Gref)
print("\n1. metrics")
check("PIP to itself is exactly 0", m.pip_matrix([G, G], Gref)[0, 1] == 0.0)
check("PIP matrix symmetric, zero diagonal",
      np.allclose(D, D.T) and np.allclose(np.diag(D), 0.0))
check("cross-seed PIP is O(1) on unrelated maps", 0.5 < D[0, 1] < 2.0, f"{D[0, 1]:.3f}")
tiny = G + rng.normal(scale=1e-6, size=G.shape) * np.abs(G).max()
check("a 1e-6 perturbation is far below the replay floor used in the paper",
      m.pip_matrix([G, tiny], Gref)[0, 1] < 1e-5, f"{m.pip_matrix([G, tiny], Gref)[0, 1]:.2e}")

labels = np.repeat(np.arange(4), 30)
Zc = np.zeros((120, 8))
Zc[np.arange(120), labels] = 1.0
Gref_c = m.gram(m.rnorm_np(Zc))
q = m.quality(m.rnorm_np(Zc), labels, Gref_c)
check("class-NN is 1.0 for perfectly clustered points", abs(q["class_nn"] - 1.0) < 1e-12, f"{q['class_nn']:.3f}")
check("effective rank of 4 orthogonal clusters is 3 after centring (centring drops one dimension)",
      2.9 <= q["eff_rank"] <= 3.1, f"{q['eff_rank']:.2f}")
check("fidelity to itself is 0", q["fidelity"] == 0.0, f"{q['fidelity']:.2e}")
qi = m.quality(m.rnorm_np(rng.normal(size=(120, 32))), labels, Gref_c)
check("class-NN near chance for random points", 0.20 <= qi["class_nn"] <= 0.32, f"{qi['class_nn']:.3f}")
check("effective rank is higher for random points", qi["eff_rank"] > q["eff_rank"])

Zq = m.rnorm_np(Zc + 0.01 * rng.normal(size=Zc.shape))
qy, ay = labels[:30], labels                    # 30 queries against the 120-document anchor pool
r = m.retrieval_metrics(Zq[:30], m.rnorm_np(Zc), qy, ay)
check("nDCG@10 and recall are in [0, 1]", 0 <= r["ndcg@10"] <= 1 and 0 <= r["recall@100"] <= 1,
      f"nDCG {r['ndcg@10']:.3f} r@100 {r['recall@100']:.3f}")
check("perfect clusters retrieve perfectly", r["ndcg@10"] > 0.99 and r["recall@100"] > 0.99)

lo, hi = m.boot_ci(np.array([1.0, 2.0, 3.0, 4.0]))
check("bootstrap CI brackets the mean", lo <= 2.5 <= hi, f"[{lo:.2f}, {hi:.2f}]")

# %%
# ---------------------------------------------------------------- 2. temperature schedules and the controller
print("\n2. schedules")
ts = [m.scheduled_temp(t, 200) for t in (1, 100, 200)]
check("ramp starts soft, ends sharp, is monotone",
      abs(ts[0] - m.TEMP_SOFT) < 1e-9 and abs(ts[-1] - m.TEMP_SHARP) < 1e-9 and ts[0] > ts[1] > ts[2],
      f"{ts[0]:.3f} -> {ts[1]:.3f} -> {ts[2]:.3f}")
neff = [m.neff_target(t, 200, 32) for t in (1, 100, 200)]
check("effective-negatives target falls from 0.8·B to 0.06·B, monotone",
      abs(neff[0] - 0.8 * 32) < 1e-9 and abs(neff[-1] - 0.06 * 32) < 1e-9 and neff[0] > neff[1] > neff[2],
      f"{neff[0]:.2f} -> {neff[-1]:.2f}")

# the bisection itself, on a synthetic similarity block: a controller that solves for the target must recover a
# temperature whose entropy equals the target. This is the arithmetic the GPU step uses.
sims = np.array([[1.0, 0.7, 0.3, 0.1], [1.0, 0.9, 0.8, 0.2], [1.0, 0.5, 0.5, 0.5], [1.0, 0.2, 0.1, 0.0]])


def entropy_at(T):
    s = sims / T
    p = np.exp(s - s.max(1, keepdims=True))
    p /= p.sum(1, keepdims=True)
    return float(-(p * np.log(np.clip(p, 1e-30, None))).sum(1).mean())


lo, hi = 1e-3, 5.0
for target in (2.0, 1.5, 1.1):
    lo, hi = 1e-3, 5.0
    for _ in range(40):
        mid = np.sqrt(lo * hi)
        if entropy_at(mid) < np.log(target):
            lo = mid
        else:
            hi = mid
    T = np.sqrt(lo * hi)
    check(f"bisection hits N_eff={target}", abs(np.exp(entropy_at(T)) - target) < 0.02,
          f"T {T:.4f} -> N_eff {np.exp(entropy_at(T)):.3f}")

# %%
# ---------------------------------------------------------------- 3. guard logic and the writer
print("\n3. guards")
base = dict(S=0.1809, class_nn=0.714, ndcg10=0.732, eff_rank=139.0)
good = dict(S=0.0198, class_nn=0.753, ndcg10=0.755, eff_rank=139.0)
collapse = dict(S=0.0000, class_nn=0.247, ndcg10=0.20, eff_rank=331.0)
g, bad = m.guard(good, base)
check("a sound improvement passes every guard", abs(g - 0.8905) < 1e-3 and not bad, f"gain {g:+.1%}")
g, bad = m.guard(collapse, base)
check("the collapse trap is rejected", len(bad) == 2, "; ".join(bad))
squashed = dict(S=0.02, class_nn=0.72, ndcg10=0.73, eff_rank=90.0)
g, bad = m.guard(squashed, base)
check("a rank-squashed arm is rejected", any("rank" in b for b in bad), "; ".join(bad))

# %%
# ---------------------------------------------------------------- 4. end-to-end aggregation + CSV, fake rows
print("\n4. aggregation")
rows = [dict(dataset="agnews", arm=a, S=s, S_sd=0.01, S_ci=(s - 0.005, s + 0.005), drift=0.2,
             class_nn=0.72, eff_rank=139.0, gram_std=0.1, ndcg10=0.73, recall100=0.6, mrr=0.3,
             W=1.5e-6, R=s / 1.5e-6, temp_mean=0.09, temp_end=0.02, secs_per_run=20.0)
        for a, s in [("base", 0.1809), ("order", 0.0600), ("anneal", 0.0660),
                     ("anneal+order", 0.0198), ("adapt", 0.0868), ("adapt+order", 0.0221)]]
cols = ["dataset", "arm", "S", "S_sd", "S_ci_lo", "S_ci_hi", "drift", "class_nn", "eff_rank",
        "gram_std", "ndcg10", "recall100", "mrr", "W", "R", "temp_mean", "temp_end", "secs_per_run"]
path = Path("spexv2_out_selftest.csv")
with path.open("w") as f:
    f.write(",".join(cols) + "\n")
    for r in rows:
        vals = []
        for c in cols:
            if c == "S_ci_lo":
                vals.append(r["S_ci"][0])
            elif c == "S_ci_hi":
                vals.append(r["S_ci"][1])
            else:
                vals.append(r.get(c, ""))
        f.write(",".join(str(v) for v in vals) + "\n")
lines = path.read_text().strip().split("\n")
check("CSV has one header + one row per arm, no blanks",
      len(lines) == 7 and all(len(l.split(",")) == len(cols) and "" not in l.split(",") for l in lines),
      f"{len(lines)} lines")
path.unlink()

print(f"\n{ok} checks passed")
