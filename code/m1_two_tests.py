"""M1/M2 — the frozen two-test harness (CPU proxy). NOT encoder evidence.

Spec: docs/protocol/PROTOCOL.md §4 (two tests) and §5 (metrics). Gaps this file closes:
Test 1 (geometry across runs), Test 2 (usefulness), the standardised variant, the stability ratio
R = D/F, the controls, and the plain baselines (raw sphere, random/central landmark projections,
replay), plus a calibration sweep that switches the phenomenon off.

R = D / F, where D is the spread across seeds and F the spread inside one seed. Two floors are
measured and both are reported, because R without its floor is meaningless:
  W_exact          re-run, same seed, same machine        (on this CPU: exactly 0 -> R undefined)
  W_across_paths   same seed, fp64 vs fp32 vs chunked     (~1e-8 -> R is huge and says only that
                                                           spread is far above this floor)
For agreement metrics (rho, overlap, jaccard) D and F are gap scores 1 - metric: dividing a
similarity by its floor would print a number below 1 for an unstable family.

Everything is deterministic (two processes give a byte-identical JSON). Every number printed here is
also written to logs/m1_two_tests.log, results/json/m1_two_tests.json and five CSVs in results/csv/.

Metric conventions (deliberate, because the archived code mislabels one of them):
  overlap@k   = mean_i |N_i(a) ∩ N_i(b)| / k          <- the archived code calls this "jaccard10"
  jaccard@k   = mean_i |N_i(a) ∩ N_i(b)| / |N_i(a) ∪ N_i(b)|
  pip         = mean_{a<b} ||G_a - G_b||_F / ||G_ref||_F   (G = unit-norm Gram = cosine matrix)
  rho         = Spearman rank correlation of the upper triangles of G_a, G_b
  second-order cosine (P2) = cosine between the two runs' similarity vectors to the union of an
                 anchor's neighbour sets, averaged over anchors
  stable core (P2)         = share of anchors whose top-k neighbour set is identical across runs
  space-overlap@k (P3)     = identical to overlap@k; kept as a separate column for cross-paper
                             comparability
Standardised variant (S32): every column of the embedding matrix is z-scored across anchors, then rows
are re-normalised, then the same metrics are computed.
"""
from __future__ import annotations

import io
import json
import platform
import sys
from pathlib import Path

import numpy as np
import warnings

from scipy.stats import spearmanr, skew

ROOT = Path(__file__).resolve().parent.parent
LOG_DIR, RES_JSON, RES_CSV = ROOT / "logs", ROOT / "results" / "json", ROOT / "results" / "csv"

# ---------------------------------------------------------------- frozen configuration (do not edit
# without a protocol change; the seed lists are part of the freeze)
N, D_IN, D_OUT, N_CLASSES = 144, 20, 12, 4
DATA_SEED = 31
K_LIST = (5, 10, 20, 50)
K_QUALITY = 8
SEARCH_SEEDS = (100, 101, 102, 103, 104, 105, 106, 107)   # arm A: different seeds
HOLDOUT_SEEDS = (900, 901, 902, 903, 904, 905, 906, 907)  # frozen, NOT used in this block
REPLAY_SEED = 100                                          # arm B / C: one seed
REPLAY_REPS = 5                                            # fresh replays at the same seed
LANDMARK_M = 6   # must stay below D_OUT: with m >= d_out the projection is the identity
                 # (the first run used m=24 > d=12 and every landmark baseline was a no-op)
NOISE_DOSE = (0.0, 0.02, 0.05, 0.1, 0.2, 0.4)
BOOT_REPS = 2000
BOOT_SEED = 7
FAMILIES = ("G1_mixture", "G2_lowrank", "G3_drift_outliers")

# The mock "encoder": a shared trained map plus a seed-dependent perturbation. eps controls how
# unstable the generator is; 0 would make every seed identical (S = 0) and the phenomenon vanish.
W_SHARED_SEED, EPS_DEFAULT, NOISE_PER_EPS = 1000, 0.25, 0.2   # dropout noise = 0.2 * eps
# so eps = 0 removes *every* seed-dependent source: the null world in which S must be 0


# ------------------------------------------------------------------------------ data and generator
def base_data(family: str) -> tuple[np.ndarray, np.ndarray]:
    """Fixed clean data (same for every run/seed) and its labels."""
    rng = np.random.default_rng(DATA_SEED)
    labels = np.repeat(np.arange(N_CLASSES), N // N_CLASSES)
    if family == "G1_mixture":
        centres = rng.normal(size=(N_CLASSES, D_IN))
        X = centres[labels] * 1.1 + 0.75 * rng.normal(size=(N, D_IN))
    elif family == "G2_lowrank":
        # class-dependent latent: 4 classes live in a 3-D subspace, then a random lift to D_IN.
        # (a purely random latent would make labels unrelated to geometry and class-NN meaningless)
        lc = rng.normal(size=(N_CLASSES, 3)) * 1.6
        latent = lc[labels] + 0.35 * rng.normal(size=(N, 3))
        X = 1.4 * (latent @ rng.normal(size=(3, D_IN))) + 0.25 * rng.normal(size=(N, D_IN))
    elif family == "G3_drift_outliers":
        centres = rng.normal(size=(N_CLASSES, D_IN))
        X = centres[labels] * 1.0 + 0.8 * rng.normal(size=(N, D_IN))
        drift = np.linspace(-1.0, 1.0, D_IN)
        X += 0.9 * drift[None, :] * (labels == 1)[:, None]           # anisotropic class drift
        X[:3] = 6.0 * rng.normal(size=(3, D_IN))                     # outliers
    else:
        raise ValueError(family)
    return X / np.linalg.norm(X, axis=1, keepdims=True), labels


def _weights(seed: int, eps: float = EPS_DEFAULT) -> np.ndarray:
    """Shared trained map + seed-dependent perturbation: the stochastic generator stand-in.

    eps is the *level of instability* built into the generator: eps = 0 makes every seed identical
    (the null world in which there is no phenomenon to find), and eps grows the cross-seed spread.
    """
    base = np.random.default_rng(W_SHARED_SEED).normal(size=(D_IN, D_OUT)) / np.sqrt(D_IN)
    delta = np.random.default_rng(seed).normal(size=(D_IN, D_OUT)) / np.sqrt(D_IN)
    return base + eps * delta


def encode(X: np.ndarray, seed: int, kernel: str = "fp64", eps: float = EPS_DEFAULT) -> np.ndarray:
    """One 'training run': deterministic in (X, seed, kernel).

    kernel='fp64'  : the reference path
    kernel='fp32'  : same seed, different numerical path — the CPU analogue of a different cuDNN
                     kernel / atomic accumulation order (deterministic, but not bit-comparable)
    kernel='fp32_chunked': fp32 with the projection accumulated in chunks of 4 — a slightly larger
                     floor, used to check that W is not an artefact of one chosen path
    """
    W = _weights(seed, eps)
    if kernel == "fp64":
        Z = X @ W
    elif kernel == "fp32":
        Z = (X.astype(np.float32) @ W.astype(np.float32)).astype(np.float64)
    elif kernel == "fp32_chunked":
        acc = np.zeros((X.shape[0], W.shape[1]), dtype=np.float32)
        for start in range(0, D_IN, 4):
            acc += (X[:, start:start + 4].astype(np.float32)
                    @ W[start:start + 4, :].astype(np.float32))
        Z = acc.astype(np.float64)
    else:
        raise ValueError(kernel)
    rng = np.random.default_rng(seed + 7_000)          # dropout-like output noise, seed-bound
    Z = Z + (NOISE_PER_EPS * eps) * rng.normal(size=Z.shape)
    return Z / np.linalg.norm(Z, axis=1, keepdims=True)


# ---------------------------------------------------------------------------------------- metrics
def gram(Z: np.ndarray) -> np.ndarray:
    return Z @ Z.T


def standardise(Z: np.ndarray) -> np.ndarray:
    """S32 variant: z-score each dimension across anchors, then re-normalise rows."""
    Zs = (Z - Z.mean(axis=0, keepdims=True)) / np.maximum(Z.std(axis=0, keepdims=True), 1e-12)
    return Zs / np.linalg.norm(Zs, axis=1, keepdims=True)


def _neighbours(G: np.ndarray, k: int) -> list[set[int]]:
    S = G.copy()
    np.fill_diagonal(S, -np.inf)
    idx = np.argpartition(S, -k, axis=1)[:, -k:]
    return [set(map(int, row)) for row in idx]


def pair_metrics(Za: np.ndarray, Zb: np.ndarray, G_ref: np.ndarray) -> dict:
    """All pairwise geometry statistics for one ordered pair of runs."""
    Ga, Gb = gram(Za), gram(Zb)
    iu = np.triu_indices(Ga.shape[0], 1)
    out = {
        "pip": float(np.linalg.norm(Ga - Gb, "fro") / np.linalg.norm(G_ref, "fro")),
        "pip_pairnorm": float(np.linalg.norm(Ga - Gb, "fro") / max(np.linalg.norm(Ga, "fro"), 1e-12)),
    }
    a_tri, b_tri = Ga[iu], Gb[iu]
    if np.std(a_tri) == 0 or np.std(b_tri) == 0:
        out["rho"] = float("nan")                      # undefined, not "1.0"
        out["rho_degenerate"] = 1.0
    else:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            out["rho"] = float(spearmanr(a_tri, b_tri).statistic)
        out["rho_degenerate"] = 0.0
    for k in K_LIST:
        Na, Nb = _neighbours(Ga, k), _neighbours(Gb, k)
        inter = [len(Na[i] & Nb[i]) for i in range(len(Na))]
        union = [len(Na[i] | Nb[i]) for i in range(len(Na))]
        out[f"overlap@{k}"] = float(np.mean([i / k for i in inter]))
        out[f"jaccard@{k}"] = float(np.mean([i / u for i, u in zip(inter, union)]))
        if k == 10:
            out["space_overlap@10"] = out["overlap@10"]                 # P3 name, same quantity
            out["stable_core@10"] = float(np.mean([i == 10 for i in inter]))
            out["per_anchor_overlap@10_mean"] = out["overlap@10"]
            out["per_anchor_overlap@10_sd"] = float(np.std([i / k for i in inter]))
    # P2 second-order cosine: compare each run's similarity profile over the union of neighbours.
    Na, Nb = _neighbours(Ga, 10), _neighbours(Gb, 10)
    secs = []
    for i in range(Ga.shape[0]):
        cols = sorted(Na[i] | Nb[i])
        va, vb = Ga[i, cols], Gb[i, cols]
        den = max(np.linalg.norm(va) * np.linalg.norm(vb), 1e-12)
        secs.append(float(np.dot(va, vb) / den))
    out["second_order_cosine@10"] = float(np.mean(secs))
    return out


def run_quality(Z: np.ndarray, labels: np.ndarray, G_ref: np.ndarray) -> dict:
    """Test 2 endpoints for one run (proxy stage) + the guardrails."""
    G = gram(Z)
    S = G.copy()
    np.fill_diagonal(S, -np.inf)
    idx = np.argpartition(S, -K_QUALITY, axis=1)[:, -K_QUALITY:]
    counts = np.zeros(G.shape[0])
    for row in idx:
        for j in row:
            counts[j] += 1
    sing = np.linalg.svd(Z - Z.mean(axis=0, keepdims=True), compute_uv=False) ** 2
    p = sing / max(float(sing.sum()), 1e-12)
    p = p[p > 1e-15]
    return {
        "class_nn_purity": float(np.mean(labels[idx] == labels[:, None])),
        "fidelity": float(np.linalg.norm(G - G_ref, "fro") / np.linalg.norm(G_ref, "fro")),
        "effective_rank": float(np.exp(-np.sum(p * np.log(p)))),
        "hubness_skew@10": float(skew(counts)),
    }


# ------------------------------------------------------------------------------- aggregations / R
def all_pairs(runs: list[np.ndarray], G_ref: np.ndarray) -> list[dict]:
    reps = []
    for i in range(len(runs)):
        for j in range(i + 1, len(runs)):
            reps.append(pair_metrics(runs[i], runs[j], G_ref))
    return reps


def summarise(pairs: list[dict], prefix: str) -> dict:
    keys = [k for k in pairs[0]] if pairs else []
    return {f"{prefix}_{k}": float(np.nanmean([p[k] for p in pairs])) for k in keys}


def boot_mean(values: np.ndarray, rng: np.random.Generator) -> tuple[float, float]:
    """Run-level bootstrap: resample the units, recompute the mean."""
    idx = rng.integers(0, len(values), size=(BOOT_REPS, len(values)))
    means = values[idx].mean(axis=1)
    return float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def stability_ratio(S_pairs: list[dict], W_pairs: list[dict], key: str, rng) -> dict:
    """R = D / F on one metric.

    D = dispersion across seeds, F = the same dispersion measured inside one seed (the floor).
    ``pip`` is a distance, so D = S and F = W. rho / overlap / jaccard are agreement scores,
    so D = 1 - S and F = 1 - W. Dividing an agreement score by its floor would print a number
    below 1 for a clearly unstable family, which reads as "no phenomenon" -- that is why the
    kind is recorded and the gap is used instead.
    """
    kind = "absolute" if key == "pip" else "gap"
    S = np.array([p[key] for p in S_pairs], dtype=float)
    W = np.array([p[key] for p in W_pairs], dtype=float)
    S, W = S[~np.isnan(S)], W[~np.isnan(W)]
    base = {"metric": key, "kind": kind, "n_S_pairs": int(S.size), "n_W_pairs": int(W.size)}
    if S.size == 0 or W.size == 0:
        return {**base, "S": None, "W": None, "R": None, "note": "all values degenerate"}

    if kind == "absolute":
        D, F = S, W
    else:
        D, F = 1.0 - S, 1.0 - W
    out = {**base, "S": float(S.mean()), "W": float(W.mean()),
           "D": float(D.mean()), "F": float(F.mean())}

    if out["F"] <= 0:
        out.update({"R": None, "note": "floor is exactly zero on this CPU path: R undefined, "
                                       "bit-identical replays"})
        return out

    d_lo, d_hi = boot_mean(D, rng)
    f_lo, f_hi = boot_mean(F, rng)
    ratio = float(D.mean() / F.mean())
    out.update({"R": ratio, "log10R": float(np.log10(ratio)) if ratio > 0 else None,
                "D_ci": [d_lo, d_hi], "F_ci": [f_lo, f_hi],
                "R_ci_ratio_of_means": [d_lo / F.mean(), d_hi / F.mean()],
                "note": "" if kind == "absolute" else "R is a gap ratio: (1 - S) / (1 - W)"})
    return out


# ------------------------------------------------------------------------------------ baselines
def landmark_projection(Z: np.ndarray, Z_pool: np.ndarray, how: str, seed: int = 0) -> np.ndarray:
    """Simple selector-family baseline: project onto the span of m landmark anchors, re-normalise."""
    m = min(LANDMARK_M, Z.shape[0], Z.shape[1] - 1)   # keep the projection non-trivial
    if how == "random":
        idx = np.random.default_rng(seed).choice(Z.shape[0], size=m, replace=False)
    elif how == "central":
        mean = Z_pool.mean(axis=0, keepdims=True)
        idx = np.argsort(-(Z_pool @ (mean.T / np.linalg.norm(mean))).ravel())[:m]
    else:
        raise ValueError(how)
    basis = Z[idx]
    q, _ = np.linalg.qr(basis.T)                       # d × m orthonormal basis
    proj = Z @ (q @ q.T)
    return proj / np.linalg.norm(proj, axis=1, keepdims=True)


def rotated(Z: np.ndarray, seed: int = 333) -> np.ndarray:
    Q, _ = np.linalg.qr(np.random.default_rng(seed).normal(size=(Z.shape[1], Z.shape[1])))
    return Z @ Q


def collapsed(n: int, d: int) -> np.ndarray:
    base = np.ones((1, d)) / np.sqrt(d)
    return np.repeat(base, n, axis=0)


# ------------------------------------------------------------------------------------------ main
def main() -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    RES_JSON.mkdir(parents=True, exist_ok=True)
    RES_CSV.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(BOOT_SEED)
    out: dict = {
        "config": {
            "N": N, "D_IN": D_IN, "D_OUT": D_OUT, "N_CLASSES": N_CLASSES, "DATA_SEED": DATA_SEED,
            "K_LIST": list(K_LIST), "SEARCH_SEEDS": list(SEARCH_SEEDS),
            "HOLDOUT_SEEDS_frozen_unused": list(HOLDOUT_SEEDS), "REPLAY_SEED": REPLAY_SEED,
            "REPLAY_REPS": REPLAY_REPS, "LANDMARK_M": LANDMARK_M, "EPS": EPS_DEFAULT,
            "NOISE_PER_EPS": NOISE_PER_EPS, "BOOT_REPS": BOOT_REPS, "BOOT_SEED": BOOT_SEED,
            "families": list(FAMILIES),
            "python": platform.python_version(), "numpy": np.__version__,
        },
        "tests": {}, "controls": {}, "baselines": [], "stability_ratios": [],
        "pairwise": [], "quality": [], "eps_sweep": [],
    }
    buf = io.StringIO()
    real_stdout = sys.stdout

    class _Tee:
        def write(self, txt):
            real_stdout.write(txt)
            buf.write(txt)

        def flush(self):
            real_stdout.flush()

    sys.stdout = _Tee()

    print("=" * 96)
    print("M1/M2 harness — two tests on the CPU proxy. NOT encoder evidence.")
    print(f"numpy {np.__version__} · python {platform.python_version()}")
    print("=" * 96)

    for family in FAMILIES:
        X, labels = base_data(family)
        G_clean = gram(X / np.linalg.norm(X, axis=1, keepdims=True))
        print(f"\n### {family}")

        # ---------------- arm A: different seeds (the phenomenon)
        runs_A = [encode(X, s) for s in SEARCH_SEEDS]
        pairs_A = all_pairs(runs_A, G_clean)
        q_A = [run_quality(z, labels, G_clean) for z in runs_A]

        # ---------------- arm B: same seed, fresh replays (exact on CPU)
        runs_B = [encode(X, REPLAY_SEED) for _ in range(REPLAY_REPS)]
        pairs_B = all_pairs(runs_B, G_clean)
        exact_equal = bool(np.array_equal(runs_B[0], runs_B[1]))

        # ---------------- arm C: same seed, different numerical paths = the floor that really exists.
        # Repeating one path is bit-identical on CPU (W = 0 by construction), so the honest analogue of
        # "nondeterministic kernels left on" is to compare equivalent-but-different accumulation paths.
        paths = {"fp64": encode(X, REPLAY_SEED, "fp64"),
                 "fp32": encode(X, REPLAY_SEED, "fp32"),
                 "fp32_chunked": encode(X, REPLAY_SEED, "fp32_chunked")}
        runs_C = list(paths.values())
        pairs_C = []
        for a, b in ((0, 1), (0, 2), (1, 2)):
            pairs_C.append(pair_metrics(runs_C[a], runs_C[b], G_clean))
        pairs_C2 = pairs_C

        # ---------------- R = S / W
        for key in ("pip", "rho", "overlap@10", "jaccard@10"):
            for label, wp in (("W_exact", pairs_B), ("W_across_paths", pairs_C)):
                r = stability_ratio(pairs_A, wp, key, rng)
                r.update({"family": family, "floor": label})
                out["stability_ratios"].append(r)

        sA = summarise(pairs_A, "A")
        for tag, ps in (("A", pairs_A), ("B_exact", pairs_B), ("C_across_paths", pairs_C)):
            out["tests"].setdefault(family, {})[f"geometry_{tag}"] = summarise(ps, "pair")
        out["tests"][family]["quality_A_mean"] = {
            k: float(np.mean([q[k] for q in q_A])) for k in q_A[0]}
        out["tests"][family]["quality_A_sd"] = {
            k: float(np.std([q[k] for q in q_A])) for k in q_A[0]}
        out["tests"][family]["replay_exact_equal"] = exact_equal

        # standardised variant (S32) on arm A
        runs_Az = [standardise(z) for z in runs_A]
        G_clean_z = gram(standardise(X / np.linalg.norm(X, axis=1, keepdims=True)))
        pairs_Az = all_pairs(runs_Az, G_clean_z)
        out["tests"][family]["geometry_A_standardised"] = summarise(pairs_Az, "pair")

        # Test 2: paired delta vs raw is zero by construction here (raw IS the arm); we record the
        # spread instead, which is what a candidate will be compared against later.
        base_q = out["tests"][family]["quality_A_mean"]
        print(f"  Test 1 (A)  pip {sA['A_pip']:.5f} · rho {sA['A_rho']:.5f} · "
              f"J@10 {sA['A_jaccard@10']:.5f} · overlap@10 {sA['A_overlap@10']:.5f}")
        print(f"  standardised  pip {out['tests'][family]['geometry_A_standardised']['pair_pip']:.5f}"
              f" · rho {out['tests'][family]['geometry_A_standardised']['pair_rho']:.5f}")
        print(f"  Test 2 (A)  class-NN {base_q['class_nn_purity']:.5f}±"
              f"{out['tests'][family]['quality_A_sd']['class_nn_purity']:.5f} · "
              f"fidelity {base_q['fidelity']:.5f} · rank {base_q['effective_rank']:.2f} · "
              f"hub-skew {base_q['hubness_skew@10']:.2f}")
        rr = [r for r in out["stability_ratios"] if r["family"] == family and r["metric"] == "pip"]
        for r in rr:
            val = "undefined" if r["R"] is None else f"{r['R']:.3g}"
            print(f"  R(pip) vs {r['floor']:<16} S {r['S']:.3g} / W {r['W']:.3g} = {val}")

        # ---------------- calibration: sweep the built-in instability level.
        # eps = 0 is the null world (all seeds identical). The test must say R ~ 0 there and R >> 1
        # at the default eps. This is what makes Test 1 a *test* rather than a ritual.
        for eps in (0.0, 0.01, 0.05, EPS_DEFAULT):
            runs_e = [encode(X, sd, eps=eps) for sd in SEARCH_SEEDS]
            pairs_e = all_pairs(runs_e, G_clean)
            S_e = float(np.mean([p["pip"] for p in pairs_e]))
            W_e = float(np.mean([p["pip"] for p in pairs_C]))
            r_e = None if W_e <= 0 else S_e / W_e
            out["eps_sweep"].append({"family": family, "eps": eps, "S_pip": S_e, "W_pip": W_e,
                                     "R_pip": r_e,
                                     "log10R_pip": (None if not r_e else float(np.log10(r_e))),
                                     "rho": float(np.mean([p["rho"] for p in pairs_e]))})

        # ---------------- baselines (raw / random / central / replay)
        for name, arr in (
            ("B00_raw", runs_A),
            ("B04_random_landmarks", [landmark_projection(z, z, "random", seed=REPLAY_SEED)
                                      for z in runs_A]),
            ("B05_central_landmarks", [landmark_projection(z, z, "central") for z in runs_A]),
        ):
            ps = all_pairs(arr, G_clean)
            sm = summarise(ps, "pair")
            qs = [run_quality(z, labels, G_clean) for z in arr]
            row = {"family": family, "method": name,
                   "pip": sm["pair_pip"], "rho": sm["pair_rho"],
                   "jaccard10": sm["pair_jaccard@10"], "jaccard50": sm["pair_jaccard@50"],
                   "overlap10": sm["pair_overlap@10"],
                   "second_order_cosine": sm["pair_second_order_cosine@10"],
                   "stable_core": sm["pair_stable_core@10"],
                   "class_nn_purity": float(np.mean([q["class_nn_purity"] for q in qs])),
                   "fidelity": float(np.mean([q["fidelity"] for q in qs])),
                   "effective_rank": float(np.mean([q["effective_rank"] for q in qs])),
                   "hubness_skew": float(np.mean([q["hubness_skew@10"] for q in qs]))}
            out["baselines"].append(row)
            print(f"  {name:<24} pip {row['pip']:.5f} · rho {row['rho']:.5f} · "
                  f"J@10 {row['jaccard10']:.5f} · class-NN {row['class_nn_purity']:.5f}")

        # replay row (floor) for the same table
        row = {"family": family, "method": "B01_replay_floor(across paths)",
               "pip": summarise(pairs_C, "pair")["pair_pip"],
               "rho": summarise(pairs_C, "pair")["pair_rho"],
               "jaccard10": summarise(pairs_C, "pair")["pair_jaccard@10"],
               "jaccard50": summarise(pairs_C, "pair")["pair_jaccard@50"],
               "overlap10": summarise(pairs_C, "pair")["pair_overlap@10"],
               "second_order_cosine": summarise(pairs_C, "pair")["pair_second_order_cosine@10"],
               "stable_core": summarise(pairs_C, "pair")["pair_stable_core@10"],
               "class_nn_purity": float(np.mean([run_quality(z, labels, G_clean)["class_nn_purity"]
                                                 for z in runs_C])),
               "fidelity": float(np.mean([run_quality(z, labels, G_clean)["fidelity"]
                                          for z in runs_C])),
               "effective_rank": float(np.mean([run_quality(z, labels, G_clean)["effective_rank"]
                                                for z in runs_C])),
               "hubness_skew": float(np.mean([run_quality(z, labels, G_clean)["hubness_skew@10"]
                                              for z in runs_C]))}
        out["baselines"].append(row)

        for p in pairs_A:
            out["pairwise"].append({"family": family, "arm": "A", **p})
        for p in pairs_C:
            out["pairwise"].append({"family": family, "arm": "C_across_paths", **p})
        for q, seed in zip(q_A, SEARCH_SEEDS):
            out["quality"].append({"family": family, "seed": int(seed), "arm": "A", **q})

        # ---------------- controls (must behave exactly as predicted)
        ctl = {}
        z0 = runs_A[0]
        ctl["duplicate"] = pair_metrics(z0, z0.copy(), G_clean)
        rot = rotated(z0)
        ctl["rotation"] = {**pair_metrics(z0, rot, G_clean),
                           "gram_max_abs_diff": float(np.max(np.abs(gram(z0) - gram(rot))))}
        ctl["noise_dose"] = {str(s): pair_metrics(z0, _add_noise(z0, s, REPLAY_SEED), G_clean)
                             for s in NOISE_DOSE}
        coll = collapsed(N, D_OUT)
        ctl["collapse"] = {**pair_metrics(coll, coll.copy(), G_clean),
                           "quality": run_quality(coll, labels, G_clean),
                           "eligible": False,
                           "why": "PIP 0 / rho 1 / overlap 1 with effective rank ~1: a stability-only "
                                  "score rewards collapse, so this row must never be selectable"}
        out["controls"][family] = ctl
        print(f"  controls  duplicate pip {ctl['duplicate']['pip']:.3g} (rho "
              f"{ctl['duplicate']['rho']}) · rotation pip "
              f"{ctl['rotation']['pip']:.3g} (gram |Δ| {ctl['rotation']['gram_max_abs_diff']:.3g}) · "
              f"collapse rank {ctl['collapse']['quality']['effective_rank']:.2f}")
        print("            noise dose pip: " + " ".join(
            f"{s}→{v['pip']:.3f}" for s, v in ctl["noise_dose"].items()))

    # ------------------------------------------------------------------ write everything down
    (RES_JSON / "m1_two_tests.json").write_text(json.dumps(out, indent=2, sort_keys=True) + "\n",
                                               encoding="utf-8")

    cols_pair = ["family", "arm", "pip", "pip_pairnorm", "rho", "overlap@10", "jaccard@10",
                 "jaccard@50", "second_order_cosine@10", "stable_core@10", "space_overlap@10"]
    _write_csv(RES_CSV / "m1_pairwise.csv", out["pairwise"], cols_pair)
    cols_base = ["family", "method", "pip", "rho", "jaccard10", "jaccard50", "overlap10",
                 "second_order_cosine", "stable_core", "class_nn_purity", "fidelity",
                 "effective_rank", "hubness_skew"]
    _write_csv(RES_CSV / "m1_baselines.csv", out["baselines"], cols_base)
    rows_ratio = [{k: v for k, v in r.items() if k != "R_ci_ratio_of_means"}
                  for r in out["stability_ratios"]]
    _write_csv(RES_CSV / "m1_stability_ratio.csv", rows_ratio,
               ["family", "floor", "metric", "kind", "S", "W", "D", "F", "R", "log10R",
                "note", "n_S_pairs", "n_W_pairs"])
    _write_csv(RES_CSV / "m1_quality.csv", out["quality"],
               ["family", "arm", "seed", "class_nn_purity", "fidelity", "effective_rank",
                "hubness_skew@10"])

    _write_csv(RES_CSV / "m1_eps_sweep.csv", out["eps_sweep"],
               ["family", "eps", "S_pip", "W_pip", "R_pip", "log10R_pip", "rho"])

    print("\n" + "=" * 96)
    print("wrote results/json/m1_two_tests.json · results/csv/{m1_pairwise,m1_baselines,"
          "m1_stability_ratio,m1_quality,m1_eps_sweep}.csv")
    _print_ratio_table(out["stability_ratios"])
    _print_eps_table(out["eps_sweep"])
    _gate(out)

    sys.stdout = real_stdout
    (LOG_DIR / "m1_two_tests.log").write_text(buf.getvalue(), encoding="utf-8")
    print(f"log written: logs/m1_two_tests.log ({len(buf.getvalue().splitlines())} lines)")


def _add_noise(Z: np.ndarray, sigma: float, seed: int) -> np.ndarray:
    if sigma == 0.0:
        return Z.copy()
    rng = np.random.default_rng(seed + 11)
    Z2 = Z + sigma * rng.normal(size=Z.shape)
    return Z2 / np.linalg.norm(Z2, axis=1, keepdims=True)


def _write_csv(path: Path, rows: list[dict], cols: list[str]) -> None:
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(",".join(cols) + "\n")
        for r in rows:
            fh.write(",".join("" if r.get(c) is None else str(r.get(c)) for c in cols) + "\n")


def _print_ratio_table(ratios: list[dict]) -> None:
    print("\nM2 — stability ratio R = D / F  (D = spread across seeds, F = spread inside one seed)")
    print(f"{'family':<20}{'floor':<18}{'metric':<12}{'D':>10}{'F':>11}{'R':>11}{'log10R':>9}")
    for r in ratios:
        if r.get("S") is None:
            print(f"{r['family']:<20}{r['floor']:<18}{r['metric']:<12}{'degenerate':>10}")
            continue
        val = "undefined" if r.get("R") is None else f"{r['R']:.3g}"
        lg = "—" if r.get("log10R") is None else f"{r['log10R']:.2f}"
        print(f"{r['family']:<20}{r['floor']:<18}{r['metric']:<12}"
              f"{r['D']:>10.4g}{r['F']:>11.3g}{val:>11}{lg:>9}")
    print("  F = 0 (bit-identical replays on this CPU path) leaves R undefined; the across-paths")
    print("  floor is the informative one. For agreement metrics D/F are gap scores 1 - metric.")


def _print_eps_table(rows: list[dict]) -> None:
    print("\nCalibration — does Test 1 return the right answer when the phenomenon is switched off?")
    print(f"{'family':<20}{'eps':>7}{'S (pip)':>12}{'W (pip)':>12}{'R':>12}{'log10R':>8}")
    for r in rows:
        val = "undefined" if r["R_pip"] is None else f"{r['R_pip']:.3g}"
        lg = "—" if r.get("log10R_pip") is None else f"{r['log10R_pip']:.2f}"
        print(f"{r['family']:<20}{r['eps']:>7}{r['S_pip']:>12.4g}{r['W_pip']:>12.3g}{val:>12}{lg:>8}")


def _gate(out: dict) -> None:
    """Print the M1 gate verdict: can a control win, and do the controls behave?"""
    ok = True
    for family, ctl in out["controls"].items():
        d = ctl["duplicate"]
        if not (d["pip"] <= 1e-12 and d["overlap@10"] >= 1 - 1e-9):
            ok = False
            print(f"GATE FAIL {family}: duplicate control is not exact ({d['pip']:.3g})")
        if ctl["rotation"]["pip"] > 1e-9:
            ok = False
            print(f"GATE FAIL {family}: rotation changed PIP ({ctl['rotation']['pip']:.3g})")
        if ctl["collapse"]["quality"]["effective_rank"] > 1.5:
            ok = False
            print(f"GATE FAIL {family}: collapse control has rank "
                  f"{ctl['collapse']['quality']['effective_rank']:.2f} — not collapsed")
        if ctl["collapse"]["eligible"] is not False:
            ok = False
            print(f"GATE FAIL {family}: collapse control is selectable")
    pip_dose = [float(v["pip"]) for v in out["controls"][FAMILIES[0]]["noise_dose"].values()]
    if not all(b >= a for a, b in zip(pip_dose, pip_dose[1:])):
        ok = False
        print("GATE FAIL: noise dose is not monotone in PIP")
    print("\nM1 GATE: " + ("PASS — duplicate/rotation exact, collapse flagged ineligible, "
                           "noise dose monotone" if ok else "FAIL — see lines above"))
    print("NOTE: the M1 gate also requires the archived regression to reproduce "
          "(bash code/run_local.sh landmark_15_method_screen); that is checked separately and "
          "recorded in the same log.")


if __name__ == "__main__":
    main()
