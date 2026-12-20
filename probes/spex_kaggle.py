# %% [markdown]
# # SPEX on a real encoder — Kaggle runner (T4 ×2)
#
# Method under test: **SPEX**, run on top of a small real encoder. For each of H=6 short runs of the *same*
# pretrained checkpoint (identical data, identical budget, different dropout/batch seed) a linear head is
# trained with the same objective; the six similarity (Gram) matrices are averaged, the averaged Gram is
# clipped to its top 10 directions, those eigenvalues are replaced by the eigenvalue profile of the
# **data's own geometry** (its principal frame), and the result is turned back into unit-norm embeddings
# by classical MDS. Everything downstream is measured *across encoder runs*, which is the only variance a
# practitioner actually faces.
#
# Protocol carried over from the CPU phase (`docs/protocol/PROTOCOL.md`):
#  * Test 1 (geometry): PIP, Gram-ρ, J@10/J@50, per run-pair distribution, bootstrap over **runs**.
#  * Test 2 (usefulness): class-NN purity, labelled retrieval (nDCG@10, Recall@100, MRR), fidelity.
#  * Guardrails: effective rank, hubness skew, fidelity, standardised-variant metrics, finite/unit-norm.
#  * Arms A/B/C/D/E; `R = S/W` with a *measured* replay floor W, never assumed.
#  * Every method spends the **same number of optimiser steps**; extra heads are paid for.
#
# **Run this top to bottom.** Every cell is idempotent and the heavy work is checkpointed, so a dead
# session never loses results: re-running resumes from `OUT_DIR/state/`.
# %%
# ============================================================================================ 0. config
import json, math, os, random, shutil, subprocess, sys, time, traceback, warnings, zlib
from dataclasses import dataclass, field, asdict
from pathlib import Path

warnings.filterwarnings("ignore")

_DEFAULT_OUT = "/kaggle/working/spex_out" if Path("/kaggle").exists() else "./spex_out"
OUT_DIR = Path(os.environ.get("SPEX_OUT", _DEFAULT_OUT))
OUT_DIR.mkdir(parents=True, exist_ok=True)
(OUT_DIR / "state").mkdir(exist_ok=True)
(OUT_DIR / "logs").mkdir(exist_ok=True)

# --- what to run -------------------------------------------------------------------------------------
# EDIT THIS LINE (and DATASETS) — see the RUN ORDER cell at the bottom of the file.
MODE = os.environ.get("SPEX_MODE", "quick")      # "smoke" (<3 min, synthetic) | "quick" (~40 min) | "full" (~2 h)
DATASETS = os.environ.get("SPEX_DATASETS", "20ng,agnews,emotion").split(",")   # or "synthetic"
MODEL_NAME = os.environ.get("SPEX_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
ALLOW_RANDOM_MODEL = os.environ.get("SPEX_ALLOW_RANDOM", "0") == "1"   # smoke only, never for a write-up
GPUS = os.environ.get("SPEX_GPUS", "auto")     # "auto" = every visible T4 (up to 2) | "1" = one GPU
PARALLEL_GPUS = GPUS != "1"

PRESETS = {
    #            n_train n_anchor n_query  steps  seeds  maxlen  batch
    "smoke": dict(n_train=400, n_anchor=200, n_query=64, steps=8,  seeds=2, maxlen=64, batch=16),
    "quick": dict(n_train=3000, n_anchor=800, n_query=200, steps=200, seeds=6, maxlen=64, batch=32),
    "full":  dict(n_train=8000, n_anchor=1200, n_query=300, steps=400, seeds=8, maxlen=96, batch=32),
}
P = PRESETS[MODE]
EMB_DIM = 128            # the width the method keeps (k); swept in the ablation
HEAD_COUNTS = (2, 3, 6)  # ablations
KEEP_SWEEP = (64, 96, 128, 192)
N_BOOT = 5000
BOOT_SEED = 20260101
EPS_INIT = 0.25          # scale of the seed-dependent init (frozen constant from the CPU phase)
W_SHARED_SEED = 1000     # the shared part of the initial weights (frozen constant)
DROPOUT_KEEP = 0.85      # per-coordinate keep probability of the view mask (frozen constant)
REGIMES = {"low": 3e-5, "high": 1e-4}    # encoder fine-tuning rates; both reported, neither tuned
STEPS_HEAD = 6          # shared per-head training budget for trained arms (frozen from the CPU phase)    # encoder fine-tuning rates; both are reported, neither is tuned
LR = {"smoke": 3e-5, "quick": 3e-5, "full": 3e-5}

print(f"mode={MODE} datasets={DATASETS} model={MODEL_NAME}")
print(f"preset={P}")
print(f"out={OUT_DIR}")
# ============================================================================================ 1. imports
import numpy as np

try:
    import torch
    import torch.nn.functional as F
    TORCH_OK = True
except Exception:                                        # pragma: no cover
    TORCH_OK = False
    print("!! torch missing — this notebook must run on a GPU kernel (Accelerator = GPU T4 x2)")

try:
    import scipy.stats as sstats
    from scipy.stats import spearmanr
    SCIPY_OK = True
except Exception:                                        # pragma: no cover
    SCIPY_OK = False

HAS_CUDA = bool(TORCH_OK and torch.cuda.is_available())
DEVICE = "cuda" if HAS_CUDA else "cpu"
N_GPU = torch.cuda.device_count() if HAS_CUDA else 0
ENV = {
    "python": sys.version.split()[0],
    "numpy": np.__version__,
    "torch": getattr(torch, "__version__", None) if TORCH_OK else None,
    "cuda": getattr(getattr(torch, "version", None), "cuda", None) if TORCH_OK else None,
    "gpus": [torch.cuda.get_device_name(i) for i in range(N_GPU)] if N_GPU else [],
    "device": DEVICE,
    "mode": MODE, "preset": P, "model": MODEL_NAME,
}
print(json.dumps(ENV, indent=1))
# %%
# ============================================================================================ 2. data
# Three small, licensed, familiar text-classification corpora. A *fixed, disjoint* split is used:
#   train  : what the encoder is fine-tuned on (no labels needed by the objective)
#   anchor : the documents whose geometry every metric is computed on  (never trained on)
#   query  : retrieval queries, judged against the anchor pool by shared label
# Everything is capped to a few thousand documents so a T4 run stays inside a session.

@dataclass
class Corpus:
    name: str
    train: list
    anchor: list
    query: list
    anchor_y: np.ndarray
    query_y: np.ndarray
    n_classes: int


def _dedup_short(texts, labels, min_chars=40):
    keep = [(t, y) for t, y in zip(texts, labels) if isinstance(t, str) and len(t.strip()) >= min_chars]
    return [t for t, _ in keep], np.asarray([y for _, y in keep], dtype=int)


def load_20ng(n_train, n_anchor, n_query, seed=0):
    """20 Newsgroups, 6 well-separated classes. sklearn downloads once (internet, ~18 MB)."""
    from sklearn.datasets import fetch_20newsgroups
    cats = ["comp.graphics", "rec.sport.baseball", "sci.med", "talk.politics.guns", "rec.autos", "sci.space"]
    try:
        d = fetch_20newsgroups(subset="all", categories=cats, remove=("headers", "footers", "quotes"))
    except Exception:
        d = fetch_20newsgroups(subset="all", categories=cats, remove=("headers", "footers", "quotes"),
                               download_if_missing=True, data_home="/kaggle/working/skdata")
    texts, labels = _dedup_short(d.data, d.target)
    rng = np.random.default_rng(seed)
    idx = rng.permutation(len(texts))
    need = n_train + n_anchor + n_query
    idx = idx[:min(need, len(idx))]
    a, b, c = idx[:n_train], idx[n_train:n_train + n_anchor], idx[n_train + n_anchor:]
    cls = np.unique(labels)
    remap = {c_: i for i, c_ in enumerate(cls)}
    return Corpus("20ng", [texts[i] for i in a], [texts[i] for i in b], [texts[i] for i in c],
                  np.array([remap[labels[i]] for i in b]), np.array([remap[labels[i]] for i in c]),
                  len(cls))


def _load_hf(ids, n_classes_hint=None):
    """`datasets.load_dataset` with a fallback chain of *namespaced* ids.

    Newer `huggingface_hub` rejects a bare repo id such as `emotion` (`hf://datasets/emotion@...` is not
    `namespace/name`), so every loader tries the namespaced mirror first and reports everything it tried
    if the whole chain fails. A dataset that cannot be loaded is dropped from the run, not fatal.
    """
    from datasets import load_dataset
    errs = []
    for rid in ids:
        try:
            ds = load_dataset(rid)
            if "train" in ds and len(ds["train"]):
                print(f"    hf dataset: {rid}")
                return ds
            errs.append(f"{rid}: no non-empty 'train' split")
        except Exception as e:
            errs.append(f"{rid}: {type(e).__name__}: {str(e)[:160]}")
    raise RuntimeError("no mirror worked -> " + " | ".join(errs))


def load_agnews(n_train, n_anchor, n_query, seed=0):
    """AG News, 4 classes, short snippets."""
    ds = _load_hf(["fancyzhx/ag_news", "ag_news"])
    tr = ds["train"]
    texts = [r["text"] for r in tr]
    labels = np.asarray([int(r["label"]) for r in tr], dtype=int)
    texts, labels = _dedup_short(texts, labels)
    rng = np.random.default_rng(seed)
    idx = rng.permutation(len(texts))[: n_train + n_anchor + n_query]
    a, b, c = idx[:n_train], idx[n_train:n_train + n_anchor], idx[n_train + n_anchor:]
    return Corpus("agnews", [texts[i] for i in a], [texts[i] for i in b], [texts[i] for i in c],
                  labels[b], labels[c], int(labels.max()) + 1)


def load_emotion(n_train, n_anchor, n_query, seed=0):
    """`emotion` (Saravia et al. 2018), 6 classes, very short tweets."""
    ds = _load_hf(["dair-ai/emotion", "SetFit/emotion", "emotion"])
    tr = ds["train"]
    texts = [r["text"] for r in tr]
    labels = np.asarray([int(r["label"]) for r in tr], dtype=int)
    texts, labels = _dedup_short(texts, labels, min_chars=15)
    rng = np.random.default_rng(seed)
    idx = rng.permutation(len(texts))[: n_train + n_anchor + n_query]
    a, b, c = idx[:n_train], idx[n_train:n_train + n_anchor], idx[n_train + n_anchor:]
    return Corpus("emotion", [texts[i] for i in a], [texts[i] for i in b], [texts[i] for i in c],
                  labels[b], labels[c], int(labels.max()) + 1)


def load_synthetic(n_train, n_anchor, n_query, seed=0):
    """Offline fallback so the notebook can be smoke-tested without any download. NOT for the write-up."""
    rng = np.random.default_rng(seed)
    vocab = [f"w{i}" for i in range(400)]
    topic_words = {k: rng.choice(vocab, 40, replace=False) for k in range(4)}
    def make(n, y):
        return [" ".join(list(rng.choice(topic_words[y[i]], 12)) +
                         list(rng.choice(vocab, 12))) for i in range(n)]
    n = n_train + n_anchor + n_query
    y = rng.integers(0, 4, size=n)
    texts = make(n, y)
    a, b, c = np.arange(n_train), np.arange(n_train, n_train + n_anchor), \
        np.arange(n_train + n_anchor, n)
    return Corpus("synthetic", [texts[i] for i in a], [texts[i] for i in b], [texts[i] for i in c],
                  y[b], y[c], 4)


LOADERS = {"20ng": load_20ng, "agnews": load_agnews, "emotion": load_emotion,
           "synthetic": load_synthetic}


def load_corpus(name, cache=True):
    path = OUT_DIR / "state" / f"corpus_{name}_{MODE}.json"
    if cache and path.exists():
        d = json.loads(path.read_text())
        return Corpus(d["name"], d["train"], d["anchor"], d["query"],
                      np.asarray(d["anchor_y"]), np.asarray(d["query_y"]), d["n_classes"])
    t0 = time.time()
    c = LOADERS[name](P["n_train"], P["n_anchor"], P["n_query"])
    print(f"  {name}: train {len(c.train)} · anchor {len(c.anchor)} · query {len(c.query)} · "
          f"{c.n_classes} classes · {time.time() - t0:.1f}s")
    print(f"    anchor example: {c.anchor[0][:110]!r}")
    path.write_text(json.dumps({"name": c.name, "train": c.train, "anchor": c.anchor,
                                "query": c.query, "anchor_y": c.anchor_y.tolist(),
                                "query_y": c.query_y.tolist(), "n_classes": c.n_classes}))
    return c
# %%
# ============================================================================================ 3. encoder
# A small pretrained transformer, mean-pooled. We use transformers directly (no sentence-transformers
# dependency, fewer version traps) and fall back gracefully so the notebook always runs.

_MODEL_TEMPLATE: list = []      # the loaded template; every run re-instantiates from its config


def _try_import_transformers():
    try:
        import transformers
        from transformers import AutoModel, AutoTokenizer
        return transformers, AutoModel, AutoTokenizer
    except Exception:
        return None, None, None


def build_encoder():
    """Returns (tok, model, tag). tag says exactly what we got — printed and stored in the results."""
    transformers, AutoModel, AutoTokenizer = _try_import_transformers()
    if transformers is not None:
        for name in [MODEL_NAME, "sentence-transformers/all-MiniLM-L6-v2",
                     "distilbert-base-uncased"]:
            try:
                tok = AutoTokenizer.from_pretrained(name)
                model = AutoModel.from_pretrained(name)
                print(f"encoder: {name} ({sum(p.numel() for p in model.parameters())/1e6:.1f}M params)")
                _MODEL_TEMPLATE.append(model)          # stays on CPU: runs move their own copy
                return tok, model, name
            except Exception as e:
                print(f"  could not load {name}: {type(e).__name__}")
    if not ALLOW_RANDOM_MODEL:
        raise RuntimeError(
            "No pretrained encoder available. On Kaggle either enable Internet "
            "(Settings → Internet On) or attach a model dataset and set SPEX_MODEL to its path. "
            "For a pipeline smoke test only, set SPEX_ALLOW_RANDOM=1.")
    # tiny random transformer: pipeline test only, NEVER a headline number
    import torch.nn as nn
    from transformers import BertConfig, BertModel            # config-only, no weights
    cfg = BertConfig(vocab_size=30522, hidden_size=128, num_hidden_layers=2, num_attention_heads=4,
                     intermediate_size=256, max_position_embeddings=256)
    model = BertModel(cfg)
    try:
        from transformers import AutoTokenizer as AT
        tok = AT.from_pretrained("distilbert-base-uncased")
    except Exception:
        tok = None
    print("!! RANDOM TINY ENCODER — smoke test only, results must not be reported")
    _MODEL_TEMPLATE.append(model)
    return tok, model, "random-tiny"


def _tok_batch(tok, texts, maxlen):
    if tok is None:                                            # last-resort whitespace tokeniser
        ids = [[hash(w) % 30000 for w in t.split()[:maxlen]] or [0] for t in texts]
        m = max(len(i) for i in ids)
        ids = [i + [0] * (m - len(i)) for i in ids]
        return torch.tensor(ids), torch.tensor([[1] * len(i) for i in ids])
    b = tok(texts, padding=True, truncation=True, max_length=maxlen, return_tensors="pt")
    return b["input_ids"], b["attention_mask"]


def mean_pool(last_hidden, mask):
    m = mask.unsqueeze(-1).to(last_hidden.dtype)
    return (last_hidden * m).sum(1) / m.sum(1).clamp(min=1e-6)


@torch.no_grad() if TORCH_OK else (lambda f: f)
def embed_texts(model, tok, texts, maxlen=64, batch=64):
    """Unit-norm sentence embeddings. Deterministic given the weights (eval mode, no dropout).

    The inputs go to **the model's own device**, not to the global `DEVICE`. With two GPUs in flight the
    two differ, and the first cross-device pass raised `index is on cuda:0, different from other tensors
    on cuda:1` — the bug that cost the second T4 in the 2026-12-19 run.
    """
    dev = next(model.parameters()).device
    model.eval()
    out = []
    for i in range(0, len(texts), batch):
        ids, mask = _tok_batch(tok, texts[i:i + batch], maxlen)
        ids, mask = ids.to(dev), mask.to(dev)
        h = model(input_ids=ids, attention_mask=mask).last_hidden_state
        z = mean_pool(h, mask)
        out.append(F.normalize(z, dim=-1).float().cpu().numpy())
    return np.concatenate(out, 0)


def seed_device(idx, seed):
    """Seed the *one* device `idx` and nothing else.

    This is what makes two concurrent runs safe: `torch.manual_seed` reseeds every device, so a run
    starting on GPU 1 would silently change the dropout masks of the run already in flight on GPU 0.
    Returns False if this torch build has no per-device handle, in which case we stay on one GPU.
    """
    for getter in (lambda: torch.cuda.default_generators[idx],
                   lambda: torch.cuda.random.default_generators[idx]):
        try:
            getter().manual_seed(int(seed))
            return True
        except Exception:
            continue
    return False


class EncoderRun:
    """One encoder run, stepped by hand.

    Stepping by hand is the whole trick behind using both T4s: two runs, one per GPU, advanced in the
    same Python loop. CUDA calls are asynchronous, so while GPU 0 computes, the CPU is already issuing
    GPU 1's kernels. No processes, no fork (a forked child cannot re-initialise CUDA), no shared model.
    """

    def __init__(self, texts, seed, steps, maxlen, batch, lr, device, temp=0.05, deterministic=False):
        self.texts, self.seed, self.steps = texts, int(seed), int(steps)
        self.maxlen, self.batch, self.temp = maxlen, batch, temp
        self.device = torch.device(device)
        self.rng = np.random.default_rng(int(seed))
        self.i, self.t0 = 0, time.time()
        torch.backends.cudnn.benchmark = not deterministic
        torch.backends.cudnn.deterministic = deterministic
        self.model = _MODEL_TEMPLATE[0].__class__(_MODEL_TEMPLATE[0].config)
        self.model.load_state_dict(_BASE_STATE)
        self.model.to(self.device).train()
        self.opt = torch.optim.AdamW(self.model.parameters(), lr=lr, weight_decay=0.01)

    @property
    def done(self):
        return self.i >= self.steps

    def step(self):
        """One optimiser step. Returns False when the run has finished."""
        if self.done:
            return False
        n = len(self.texts)
        idx = self.rng.integers(0, n, size=min(self.batch, n))
        cur = [self.texts[i] for i in idx]
        ids, mask = _tok_batch(_TOK, cur + cur, self.maxlen)     # the two views: dropout inside the model
        ids, mask = ids.to(self.device), mask.to(self.device)
        h = self.model(input_ids=ids, attention_mask=mask).last_hidden_state
        z = F.normalize(mean_pool(h, mask), dim=-1)
        a, b = z[: len(cur)], z[len(cur):]
        logits = (a @ b.t()) / self.temp
        lab = torch.arange(len(cur), device=logits.device)
        loss = 0.5 * (F.cross_entropy(logits, lab) + F.cross_entropy(logits.t(), lab))
        self.opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(self.model.parameters(), 1.0)
        self.opt.step()
        self.i += 1
        return not self.done

    @property
    def secs(self):
        return time.time() - self.t0

    def embed_pair(self, corpus):
        self.model.eval()
        A = embed_texts(self.model, _TOK, corpus.anchor, maxlen=self.maxlen)
        Q = embed_texts(self.model, _TOK, corpus.query, maxlen=self.maxlen)
        return A, Q

    def close(self):
        self.model.to("cpu")
        del self.model, self.opt
        if TORCH_OK and torch.cuda.is_available():
            torch.cuda.empty_cache()


def train_run(base_state, tok, texts, seed, steps, maxlen, batch, lr, temp=0.05,
              deterministic=False, tag="", device=None):
    """Sequential convenience wrapper: one run, start to finish. Shares `EncoderRun` with the 2-GPU path,
    so there is exactly one implementation of the training step."""
    dev = device if device is not None else torch.device(DEVICE)
    idx = dev.index if isinstance(dev, torch.device) and dev.index is not None else 0
    seed_device(idx, seed)
    r = EncoderRun(texts, seed, steps, maxlen, batch, lr, dev, temp=temp, deterministic=deterministic)
    while r.step():
        if r.i == 1:
            print(f"    first step {r.secs:.2f}s (seq {maxlen}, batch {min(batch, len(texts))}, {dev})",
                  flush=True)
    model, secs = r.model, r.secs
    model.eval()
    return model, secs


# %%
# ============================================================================================ 4. metrics
# Ported line-for-line from the CPU harness (`code/stability_lab.py`) so the two phases are comparable.

def gram(Z):
    return Z @ Z.T


def _upper(G):
    iu = np.triu_indices(G.shape[0], 1)
    return G[iu]


def neighbours(G, k):
    S = G.copy()
    np.fill_diagonal(S, -np.inf)
    idx = np.argpartition(S, -k, axis=1)[:, -k:]
    return [set(map(int, row)) for row in idx]


def pair_metrics(Za, Zb, G_ref, ks=(5, 10, 20, 50)):
    return pair_metrics_G(gram(Za), gram(Zb), G_ref, ks=ks)


def pair_metrics_G(Ga, Gb, G_ref, ks=(5, 10, 20, 50)):
    out = {"pip": float(np.linalg.norm(Ga - Gb) / np.linalg.norm(G_ref))}
    a, b = _upper(Ga), _upper(Gb)
    out["rho"] = float("nan") if a.std() == 0 or b.std() == 0 else float(spearmanr(a, b).statistic)
    for k in ks:
        Na, Nb = neighbours(Ga, k), neighbours(Gb, k)
        inter = [len(Na[i] & Nb[i]) for i in range(len(Na))]
        union = [len(Na[i] | Nb[i]) for i in range(len(Na))]
        out[f"jaccard@{k}"] = float(np.mean([i / u for i, u in zip(inter, union)]))
        out[f"overlap@{k}"] = float(np.mean([i / k for i in inter]))
    Na, Nb = neighbours(Ga, 10), neighbours(Gb, 10)
    secs = []
    for i in range(Ga.shape[0]):
        cols = sorted(Na[i] | Nb[i])
        va, vb = Ga[i, cols], Gb[i, cols]
        secs.append(float(np.dot(va, vb) / max(np.linalg.norm(va) * np.linalg.norm(vb), 1e-12)))
    out["second_order_cosine@10"] = float(np.mean(secs))
    return out


def retrieval_metrics(Zq, Za, qy, ay, ks=(10, 100)):
    """Label-judged retrieval: query vs anchor pool by cosine, relevance = same class."""
    S = Zq @ Za.T
    order = np.argsort(-S, axis=1)
    out = {}
    for k in ks:
        top = order[:, :k]
        rel = (ay[top] == qy[:, None])
        disc = 1.0 / np.log2(np.arange(2, k + 2))
        dcg = (rel * disc).sum(1)
        ideal = np.array([sum(disc[:min(k, int((ay == y).sum()))]) for y in qy])
        out[f"ndcg@{k}"] = float(np.mean(dcg / np.maximum(ideal, 1e-9)))
        out[f"recall@{k}"] = float(np.mean(rel.sum(1) / np.maximum((ay[None, :] == qy[:, None]).sum(1), 1)))
    ranks = np.array([int(np.where(ay[order[i]] == qy[i])[0][0]) + 1 for i in range(len(qy))])
    out["mrr"] = float(np.mean(1.0 / ranks))
    return out


def quality(Z, labels, G_ref, k=10):
    G = gram(Z)
    S = G.copy()
    np.fill_diagonal(S, -np.inf)
    idx = np.argpartition(S, -k, axis=1)[:, -k:]
    counts = np.zeros(G.shape[0])
    for row in idx:
        for j in row:
            counts[j] += 1
    sing = np.linalg.svd(Z - Z.mean(0, keepdims=True), compute_uv=False) ** 2
    p = sing / max(sing.sum(), 1e-12)
    p = p[p > 1e-15]
    iu = np.triu_indices(G.shape[0], 1)
    return {
        "class_nn_purity": float(np.mean(labels[idx] == labels[:, None])),
        "gram_offdiag_std": float(np.std(G[iu])),         # ~0 means every pair is equally similar
        "fidelity": float(np.linalg.norm(G - G_ref) / np.linalg.norm(G_ref)),
        "effective_rank": float(np.exp(-np.sum(p * np.log(p)))),
        "hubness_skew@10": float(sstats.skew(counts)),
    }


def zscore_rows(Z):
    Zc = Z - Z.mean(0, keepdims=True)
    return Zc / np.maximum(Zc.std(0, keepdims=True), 1e-9)


def unit(Z):
    return Z / np.maximum(np.linalg.norm(Z, axis=1, keepdims=True), 1e-12)


def boot_ci(x, n=N_BOOT, seed=BOOT_SEED, lo=2.5, hi=97.5):
    x = np.asarray(x, float)
    rng = np.random.default_rng(seed)
    bs = np.array([np.mean(rng.choice(x, len(x), replace=True)) for _ in range(n)])
    return float(np.percentile(bs, lo)), float(np.percentile(bs, hi))
# %%
# ==================================================================================== 5. SPEX engine (port)
# This is a faithful NumPy port of the frozen CPU harness `code/stability_lab.py` (the same `train`,
# `_base_grad`, `_extra_grad`, `_aggregate_heads`, `_embed_gram`, and post-transforms), with one
# numerical change: every `n x n` Gram eigen-decomposition is evaluated on the `n x d` factor instead.
# For a Gram `G = Z Z^T` with `Z` of width d the top-d eigenpairs of G are exactly those of `Z^T Z`, so
# the results are identical and a 3,000 x 3,000 `eigh` is avoided (the tail is exactly zero anyway).
# `PARITY_CHECK` below verifies the port against the original when the repo is present.


def rnorm(A):
    return A / np.maximum(np.linalg.norm(A, axis=1, keepdims=True), 1e-12)


def data_frame(X, d, denoise=0.0):
    """The data's own orthonormal frame: top-d principal directions of the run's own view."""
    Xc = X - X.mean(axis=0, keepdims=True)
    U, S, Vt = np.linalg.svd(Xc, full_matrices=False)
    if denoise and S.size > d:
        tail = S[d:]
        sigma = float(np.median(tail)) if tail.size else float(S[-1]) * 0.5
        S = np.sqrt(np.maximum(S ** 2 - denoise * sigma ** 2, 0.0))
        Xc = (U * S) @ Vt
        _, _, Vt = np.linalg.svd(Xc, full_matrices=False)
    return Vt[:d].T


def frame_targets(X, d):
    return rnorm(X @ data_frame(X, d))


def _dZ_to_dW(dZ, R, Xb):
    nrm = np.maximum(np.linalg.norm(R, axis=1, keepdims=True), 1e-12)
    Z = R / nrm
    proj = np.sum(dZ * Z, axis=1, keepdims=True)
    return Xb.T @ ((dZ - Z * proj) / nrm)


def _mask(rng, shape, keep=0.85, dtype=np.float64):
    return ((rng.random(shape) < keep).astype(dtype) / dtype(keep))


def _fixed_mask(X):
    k = np.clip(X.var(axis=0), 1e-12, None)
    return 0.6 + 0.4 * k / k.max()


@dataclass
class Arm:
    """One pipeline configuration. SPEX is a single row of this table; every atom is switchable."""
    name: str
    heads: int = 1
    steps: int = 200
    lr: float = 0.55
    batch: int = 64
    init: str = "seed"                  # seed | pca | denoise
    ema: float = 0.0
    view_consistency: float = 0.0
    gram_clip: int = 0
    spectrum_mode: str = "native"       # native | frame | flat
    spectrum_param: float = 0.5
    head_agg: str = "mean"              # mean | sign | procrustes | gram_mean | median | trimmed | agree
    deterministic_dropout: bool = False
    frame_denoise: float = 0.0
    row_scale: str = "none"             # none | unit
    post: str = "none"                  # none | standardise | whiten | spectral_r | pca
    spectral_r: int = 0
    neuron_sort: bool = False
    procrustes_frame: bool = False
    target_smooth_r: int = 0
    ridge_to_frame: float = 0.0
    orthogonality: float = 0.0
    note: str = ""


def init_weights(seed, d_in, d, mode="seed", X=None, denoise=0.0):
    """Faithful to the CPU harness: a *shared* base draw plus a seed-dependent delta for `seed` mode."""
    if mode == "pca" and X is not None:
        return data_frame(X, d, denoise).copy()
    if mode == "denoise" and X is not None:
        return data_frame(X, d, denoise if denoise else 1.0).copy()
    base = np.random.default_rng(W_SHARED_SEED).normal(size=(d_in, d)) / np.sqrt(d_in)
    delta = np.random.default_rng(seed).normal(size=(d_in, d)) / np.sqrt(d_in)
    return base + EPS_INIT * delta


def _spectrum_of_gram_factor(M, d):
    """Top-d eigenpairs of `M M^T` without forming the n x n matrix. Returns (lam desc, V)."""
    U, S, _ = np.linalg.svd(M, full_matrices=False)
    keep = min(d, len(S))
    lam = np.clip(S[:keep] ** 2, 0.0, None)
    return lam, U[:, :keep]


def _embed_from_factor(M, d):
    """Classical MDS on `M M^T`, i.e. `_embed_gram(gram(M))`, evaluated on the factor."""
    lam, V = _spectrum_of_gram_factor(M, d)
    return rnorm(V * np.sqrt(lam)[None, :])


def _align_to(Z, ref):
    U, _, Vt = np.linalg.svd(Z.T @ ref)
    return Z @ (U @ Vt)


def _agg_sign(Zs):
    ref = Zs[0]
    out = [ref]
    for Z in Zs[1:]:
        s = np.sign(np.sum(Z * ref, axis=0))
        s[s == 0] = 1.0
        out.append(Z * s)
    return np.mean(out, axis=0)


def _frame_lambda(X, d, k=0):
    """Eigenvalue profile (length d, descending) of the geometry the data itself asks for."""
    Zf = rnorm(X @ data_frame(X, d))
    s = np.linalg.svd(Zf, compute_uv=False) ** 2      # eigenvalues of gram(Zf), descending
    lam = np.zeros(d)
    lam[: len(s)] = np.clip(s, 0.0, None)
    return lam / max(lam.sum(), 1e-12)


def _aggregate_heads(Zs, g, X, d, seed=0):
    if len(Zs) == 1:
        Z = Zs[0]
    elif g.head_agg == "sign":
        Z = _agg_sign(Zs)
    elif g.head_agg == "procrustes":
        Z = np.mean([Zs[0]] + [_align_to(Z, Zs[0]) for Z in Zs[1:]], axis=0)
    elif g.head_agg == "median":
        Z = np.median(np.stack([_align_to(Z, Zs[0]) for Z in Zs]), axis=0)
    elif g.head_agg in ("gram_mean", "trimmed"):
        Ms = [Z for Z in Zs]
        if g.head_agg == "trimmed":
            D = np.stack([gram(Z) for Z in Zs])
            mean_G = D.mean(0)
            dist = [np.linalg.norm(G - mean_G) for G in D]
            Ms = [Zs[i] for i in np.argsort(dist)[: max(1, len(Zs) - 1)]]
        Z = _embed_from_factor(np.concatenate(Ms, axis=1), d)
    elif g.head_agg == "agree":
        Gs = [gram(Z) for Z in Zs]
        w = np.ones(len(Zs)) / len(Zs)
        for _ in range(2):
            mean_G = sum(wi * G for wi, G in zip(w, Gs))
            sims = np.array([float(np.sum(G * mean_G) /
                                   max(np.linalg.norm(G) * np.linalg.norm(mean_G), 1e-12)) for G in Gs])
            w = np.clip(sims, 1e-6, None)
            w /= w.sum()
        Z = _embed_from_factor(np.concatenate([Z * np.sqrt(wi) for wi, Z in zip(w, Zs)], axis=1), d)
    else:
        Z = np.mean(Zs, axis=0)

    if (g.gram_clip or g.spectrum_mode != "native"):
        lam, V = _spectrum_of_gram_factor(rnorm(Z), d)
        keep = len(lam)
        lam_f = _frame_lambda(X, len(lam)) if X is not None else None
        if g.gram_clip:
            keep = min(keep, g.gram_clip)
        keep = max(2, keep)
        lam, V = lam[:keep], V[:, :keep]
        if g.spectrum_mode in ("frame", "flat") and lam_f is not None:
            if g.spectrum_mode == "frame":
                lam_f = lam_f[: len(lam)] * (lam.sum() / max(lam_f[: len(lam)].sum(), 1e-12))
                lam = lam_f                                   # the run keeps its directions, the data fixes the profile
            else:
                gam = float(np.clip(g.spectrum_param, 0.05, 1.0))
                lam = lam ** gam
                lam = lam * (lam_f.sum() / max(lam.sum(), 1e-12))
        elif g.spectrum_mode == "frame" and lam_f is None:
            pass
        Z = _embed_from_factor((V * np.sqrt(lam)[None, :]), d)
    if g.row_scale == "unit":
        Z = rnorm(Z)
    return Z


def _post(Z, g, X, d):
    """Post-training transforms, applied per head exactly as the CPU harness does (sequential, not
    exclusive: an arm may standardise *and* whiten *and* truncate)."""
    if g.post == "pca":                                   # deterministic truncation, no training at all
        Zc = Z - Z.mean(0, keepdims=True)
        U, S, _ = np.linalg.svd(Zc, full_matrices=False)
        r = min(d, len(S))
        return rnorm(U[:, :r] * S[:r])
    if g.post == "standardise":
        Z = rnorm((Z - Z.mean(0, keepdims=True)) / np.maximum(Z.std(0, keepdims=True), 1e-12))
    if g.post == "whiten":
        Zc = Z - Z.mean(0, keepdims=True)
        C = np.cov(Zc, rowvar=False) + 1e-8 * np.eye(Z.shape[1])
        ev, evec = np.linalg.eigh(C)
        Z = rnorm(Zc @ (evec @ np.diag(1.0 / np.sqrt(ev)) @ evec.T))
    if g.spectral_r:
        Zc = Z - Z.mean(0, keepdims=True)
        U, S, Vt = np.linalg.svd(Zc, full_matrices=False)
        r = min(g.spectral_r, len(S))
        Z = rnorm(U[:, :r] * S[:r] @ Vt[:r])
    if g.neuron_sort:
        Z = Z[:, np.argsort(-Z.var(axis=0))]
    if g.procrustes_frame:
        Tgt = frame_targets(X, d)
        U, _, Vt = np.linalg.svd(Z.T @ Tgt)
        Z = rnorm(Z @ (U @ Vt))
    return Z


def train_map(X, g, d, seed, dtype=np.float64):
    """One run of the pipeline on this run's encoder embeddings. Returns (n x d) unit-row Z."""
    X = np.asarray(X, dtype=dtype)
    T = rnorm(X @ X.T)
    if g.target_smooth_r:
        w, V = np.linalg.eigh((T + T.T) / 2.0)
        o = np.argsort(-w)[: min(g.target_smooth_r, T.shape[0])]
        T = rnorm((V[:, o] * w[o]) @ V[:, o].T)
    W0 = init_weights(seed, X.shape[1], d, g.init, X, g.frame_denoise).astype(dtype)
    fixed = _fixed_mask(X) if g.deterministic_dropout else None
    Zs = []
    for h in range(max(1, g.heads)):
        rng = np.random.default_rng(seed * 7919 + h * 104729)
        W = W0.copy()
        W_avg, n_avg, lr = np.zeros_like(W), 0, g.lr
        for _ in range(g.steps):
            if g.batch and g.batch < X.shape[0]:
                bidx = rng.choice(X.shape[0], g.batch, replace=False)
            else:
                bidx = np.arange(X.shape[0])
            Xb = X[bidx] * (fixed if fixed is not None else _mask(rng, (len(bidx), X.shape[1]), DROPOUT_KEEP, X.dtype.type))
            R = Xb @ W
            Z = rnorm(R)
            Gb = Z @ Z.T
            dW = _dZ_to_dW(2.0 * (((2.0 / len(bidx) ** 2) * (Gb - T[np.ix_(bidx, bidx)])) @ Z), R, Xb)
            if g.view_consistency:
                Xb2 = X[bidx] * _mask(rng, (len(bidx), X.shape[1]), DROPOUT_KEEP, X.dtype.type)
                R2 = Xb2 @ W
                Z2 = rnorm(R2)
                Pc = (2.0 * g.view_consistency / len(bidx) ** 2) * (Z2 @ Z2.T - Z @ Z.T)
                dW += _dZ_to_dW(-2.0 * (Pc @ Z), R, Xb) + _dZ_to_dW(2.0 * (Pc @ Z2), R2, Xb2)
            if g.ridge_to_frame:
                dW += 2.0 * g.ridge_to_frame * (W - data_frame(X, d))
            if g.orthogonality:
                M = W.T @ W
                dW += 4.0 * g.orthogonality * (W @ (M - np.diag(np.diag(M))))
            W = W - lr * dW
            if g.ema:
                W_avg = g.ema * W_avg + (1 - g.ema) * W if n_avg else W
                n_avg += 1
        if g.ema and n_avg:
            W = W_avg
        Zh = rnorm((X @ W).astype(np.float64))
        Zs.append(_post(Zh, g, X.astype(np.float64), d))
    return rnorm(_aggregate_heads(Zs, g, X.astype(np.float64), d, seed))


_POST_ONLY = {"whiten", "standardise", "spectral_r", "raw_pca", "gauge_rot", "gauge_perm"}


def apply_arm(X, arm, d=EMB_DIM, seed=0, dtype=np.float64):
    """Run one arm on one run's embeddings.

    Six arms are *post-processing* rows: they act on the encoder output directly and train nothing, so
    they are the honest reference for "what you get for free". The two gauge rows are rotations and
    permutations of exactly that output — their Gram matrix cannot move, so PIP may not either, and that
    is asserted in the guardrails.
    """
    X = np.asarray(X, np.float64)
    name = arm.name
    if name == "raw":
        return rnorm(X)
    if name == "gauge_rot":
        Q, _ = np.linalg.qr(np.random.default_rng(seed).normal(size=(X.shape[1], X.shape[1])))
        return rnorm(X @ Q)
    if name == "gauge_perm":
        return X[:, np.random.default_rng(seed).permutation(X.shape[1])]
    if name in _POST_ONLY:
        g = Arm(name=name, post=("pca" if name == "raw_pca" else
                                 "whiten" if name == "whiten" else
                                 "standardise" if name == "standardise" else "none"),
                spectral_r=(d if name == "spectral_r" else 0))
        return rnorm(_post(rnorm(X), g, X, d))
    return train_map(X, arm, d, seed, dtype=dtype)


# %%
# ================================================================================= 6. the arm slate
# SPEX's frozen genome, carried over unchanged from the CPU phase (no re-tuning on this data):
#   steps=1, heads=6, init=pca, ema=0.8, view_consistency=2.0, gram_clip=10, spectrum_mode="frame"
# Here `steps` is the number of optimiser steps of the *linear head* on the frozen run embedding; the
# encoder's own budget is `P["steps"]` and is identical for every arm.
SPEX_KW = dict(heads=6, steps=1, init="pca", ema=0.8, view_consistency=2.0,
               gram_clip=10, spectrum_mode="frame", head_agg="gram_mean")


def spex(**over):
    kw = dict(SPEX_KW)
    kw.update(over)
    return Arm(name=kw.pop("name", "spex"), **kw)


def arm_slate(steps=STEPS_HEAD):
    """Every row of the comparison. `steps` is the shared per-head training budget for the trained arms;
    SPEX's own frozen budget is 1 step, so it is the *cheapest* trained arm here, not the most expensive."""
    A = [
        Arm(name="raw", note="the fine-tuned encoder as it is (no head at all)"),
        Arm(name="raw_pca", note="deterministic PCA truncation to k (dimension control, no training)"),
        Arm(name="whiten", note="whitening of the encoder output (no training)"),
        Arm(name="standardise", note="coordinate standardisation (no training)"),
        Arm(name="spectral_r", note="rank-k spectral truncation (no training)"),
        Arm(name="gauge_rot", note="gauge control: rotation of the encoder output, PIP must not move"),
        Arm(name="gauge_perm", note="gauge control: coordinate permutation, PIP must not move"),
        Arm(name="combo", heads=6, steps=steps, init="pca", head_agg="gram_mean",
            note="prior-art combo: ensemble + PCA init + MDS, no SPEX atoms"),
        Arm(name="combo_norand", heads=6, steps=steps, init="pca", head_agg="gram_mean",
            deterministic_dropout=True, note="prior-art combo with randomness switched off (B20 analogue)"),
        spex(name="spex_b1", steps=1, note="SPEX, frozen budget (1 step/head)"),
        spex(name="spex_b2", steps=2, note="SPEX at 2 steps/head (compute control)"),
        spex(name="spex_b6", steps=6, note="SPEX at the shared budget of 6 steps/head (compute control)"),
        spex(name="spex_rel", steps=1, gram_clip=int(round(10 / 12 * EMB_DIM)),
             note="SPEX with the keep-rank carried over proportionally to k (r = 10/12 * k)"),
        spex(name="spex_h1", heads=1, head_agg="mean", steps=1, note="SPEX without the head ensemble"),
        spex(name="spex_norand", steps=1, deterministic_dropout=True,
             note="SPEX with the remaining randomness switched off"),
    ]
    return A


def fit_linear_extension(Xa, Za, iters=3):
    """Every arm in this slate produces `z = rnorm(x @ W + b)` for a single (W, b): the heads are linear,
    the aggregations are linear, MDS re-embedding is linear, whitening/standardisation are affine, and
    the only nonlinearity is the *row normalisation* at the end.

    So (W, b) is recovered by alternating least squares against `diag(d) Z` with the per-row scale `d`
    free — the row normalisation makes `d` unidentifiable one row at a time, and three alternations pin
    it down. The reported residual is measured *after* row normalisation, i.e. on the direction, which
    is all a cosine-retrieval metric sees. `raw` recovers exactly (residual ~1e-16), which is the
    control that the estimator itself is sound.
    """
    A = np.hstack([Xa, np.ones((Xa.shape[0], 1))])
    W, *_ = np.linalg.lstsq(A, Za, rcond=None)
    for _ in range(iters):
        R = A @ W
        d = np.sum(R * Za, axis=1)                     # optimal per-row scale (rows of Za are unit)
        W, *_ = np.linalg.lstsq(A, d[:, None] * Za, rcond=None)
    Rz = rnorm(A @ W)
    res = float(np.linalg.norm(Rz - Za) / np.linalg.norm(Za))
    cos = float(np.median(np.sum(Rz * Za, axis=1)))      # typical row: 1 = exact extension
    return W, res, cos


def evaluate_arm(Xa, Xq, arm, d, seed, G_ref, G_lab, ay, qy, dtype=np.float64):
    """One arm on one run: the anchor geometry, its quality, and label-judged retrieval for queries."""
    t0 = time.time()
    Za = apply_arm(Xa, arm, d=d, seed=seed, dtype=dtype)
    out = {"arm": arm.name, "seed": seed, "fit_s": round(time.time() - t0, 3),
           "finite": bool(np.isfinite(Za).all()), "unit_norm": float(np.abs(np.linalg.norm(Za, axis=1) - 1).max())}
    out.update(quality(Za, ay, G_ref))
    out["fidelity_lab"] = float(np.linalg.norm(gram(Za) - G_lab) / np.linalg.norm(G_lab))
    Wf, res, cos = fit_linear_extension(rnorm(Xa), Za)
    out["linear_residual"] = res
    out["extension_cos"] = cos
    Zq = rnorm(np.hstack([rnorm(Xq), np.ones((Xq.shape[0], 1))]) @ Wf)
    out.update(retrieval_metrics(Zq, Za, qy, ay))
    out["z"] = Za
    return out


def pip_matrix(Gs, G_ref):
    n = len(Gs)
    D = np.zeros((n, n))
    nr = np.linalg.norm(G_ref)
    for i in range(n):
        for j in range(i + 1, n):
            D[i, j] = D[j, i] = np.linalg.norm(Gs[i] - Gs[j]) / nr
    return D


def arm_pair_stats(Gs, G_ref, ks=(10, 50)):
    """All run pairs for one arm: PIP / rho / Jaccard / overlap / second-order cosine."""
    n = len(Gs)
    rows = []
    for i in range(n):
        for j in range(i + 1, n):
            m = pair_metrics_G(Gs[i], Gs[j], G_ref)
            m.update({"i": i, "j": j})
            rows.append(m)
    d = {"pairs": rows, "n_pairs": len(rows)}
    for k in ("pip", "rho", "jaccard@10", "jaccard@50", "overlap@10", "overlap@50",
              "second_order_cosine@10"):
        v = np.array([r[k] for r in rows], float)
        v = v[np.isfinite(v)]
        d[k + "_mean"] = float(v.mean()) if v.size else float("nan")
        d[k + "_median"] = float(np.median(v)) if v.size else float("nan")
    return d


def boot_over_runs(D, n=N_BOOT, seed=BOOT_SEED):
    """Bootstrap the mean pair distance over *runs*: resample runs, then average the induced pairs.

    Runs are the experimental unit (the whole point of the design), so the resampling is over runs and
    not over pairs — pairs within one run-set are not independent.
    """
    n_r = D.shape[0]
    if n_r < 2:
        return (float("nan"), float("nan"))
    rng = np.random.default_rng(seed)
    iu = np.triu_indices(n_r, 1)
    vals = []
    for _ in range(n):
        idx = rng.choice(n_r, n_r, replace=True)
        sub = D[np.ix_(idx, idx)][iu]
        sub = sub[sub > 0] if np.any(sub > 0) else sub
        if sub.size:
            vals.append(float(sub.mean()))
    return (float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5)))
# %%
# ==================================================================== 7. stage A — the encoder runs
# This is the only expensive stage. One run = fine-tune the *same* checkpoint with the *same* data and
# objective for the *same* number of steps, changing only the seed (dropout masks, batch order).
# Each run is checkpointed separately, so an interrupted session resumes exactly where it stopped.

SEEDS = {"smoke": [0, 1], "quick": [11, 12, 13, 14, 15, 16],
         "full": [11, 12, 13, 14, 15, 16, 17, 18]}[MODE]
REGIME_LIST = {"smoke": ["low"], "quick": ["low"], "full": ["low", "high"]}[MODE]


_TOK = None
_BASE_STATE = None
ENCODER_TAG = "unbuilt"


def ensure_encoder():
    """Build the shared checkpoint once; every run starts from exactly these weights."""
    global _TOK, _BASE_STATE, ENCODER_TAG
    if _BASE_STATE is not None:
        return
    _TOK, model, ENCODER_TAG = build_encoder()
    _BASE_STATE = {k: v.detach().cpu() for k, v in model.state_dict().items()}


def pseudo_embed(texts, dim=256):
    """Offline hashed bag-of-words, used ONLY when torch is unavailable (pipeline test, never a result)."""
    Z = np.zeros((len(texts), dim))
    for i, t in enumerate(texts):
        for w in str(t).lower().split():
            h = zlib.crc32(w.encode()) % dim
            Z[i, h] += 1.0
            Z[i, (h * 31 + 7) % dim] += 0.5
    return rnorm(Z)


def run_encoder(corpus, seed, steps, lr, deterministic=False):
    """Fine-tune from the shared checkpoint with this seed. Returns (A, Q) embeddings."""
    if not TORCH_OK:
        raise RuntimeError("torch missing")
    model, secs = train_run(_BASE_STATE, _TOK, corpus.train, seed=seed, steps=steps,
                            maxlen=P["maxlen"], batch=P["batch"], lr=lr, deterministic=deterministic)
    A = embed_texts(model, _TOK, corpus.anchor, maxlen=P["maxlen"])
    Q = embed_texts(model, _TOK, corpus.query, maxlen=P["maxlen"])
    del model
    if TORCH_OK and torch.cuda.is_available():
        torch.cuda.empty_cache()
    return A, Q, secs


def emb_path(ds, regime, seed, tag=""):
    return OUT_DIR / "state" / f"emb_{ds}_{regime}_{seed}{tag}.npz"


def stage_a_one(ds, regime, seed, corpus=None, replay=False, force=False):
    """One checkpointed encoder run. `replay=True` re-runs the same seed with deterministic kernels,
    which is how the replay floor W is *measured* rather than assumed."""
    path = emb_path(ds, regime, seed, "_replay" if replay else "")
    if path.exists() and not force:
        return False
    corpus = corpus or load_corpus(ds)
    t0 = time.time()
    if TORCH_OK:
        A, Q, secs = run_encoder(corpus, seed, P["steps"], REGIMES[regime], deterministic=replay)
    else:
        # hashed fallback: add a seed-dependent perturbation so the run-to-run machinery is exercised
        rng = np.random.default_rng(seed)
        base = pseudo_embed(corpus.anchor + corpus.query)
        base = rnorm(base + 0.35 * rng.normal(size=base.shape))
        A, Q = base[: len(corpus.anchor)], base[len(corpus.anchor):]
        secs = 0.0
    np.savez_compressed(path, A=A.astype(np.float32), Q=Q.astype(np.float32), seed=seed,
                        regime=regime, ds=ds, train_s=secs, wall_s=time.time() - t0)
    print(f"    {ds:8s} {regime:4s} seed {seed:3d}: {time.time() - t0:5.1f}s "
          f"(train {secs:4.1f}s)", flush=True)
    return True


_REF_MODEL = None


def ref_embed(corpus):
    """The frozen encoder's view of the anchor pool: no fine-tuning, so it is run-independent and can
    serve as the fixed scale of every PIP number."""
    global _REF_MODEL
    if not TORCH_OK:
        return pseudo_embed(corpus.anchor)
    if _REF_MODEL is None:
        _REF_MODEL = type(_MODEL_TEMPLATE[0])(_MODEL_TEMPLATE[0].config)
        _REF_MODEL.load_state_dict(_BASE_STATE)
        _REF_MODEL.to(DEVICE).eval()
    return embed_texts(_REF_MODEL, _TOK, corpus.anchor, maxlen=P["maxlen"])


def save_ref(ds, corpus, force=False):
    path = OUT_DIR / "state" / f"ref_{ds}.npz"
    if path.exists() and not force:
        return
    A = ref_embed(corpus)
    np.savez_compressed(path, A=A.astype(np.float32))
    print(f"    {ds:8s} reference geometry (frozen encoder) saved")


def load_datasets(datasets=None, verbose=True):
    """Load whatever loads. A corpus that fails (no internet, a moved mirror) is dropped with a loud
    message instead of killing a run that already has GPU hours in it."""
    datasets = datasets or DATASETS
    ok, failed = [], {}
    for ds in datasets:
        try:
            c = load_corpus(ds)
            if verbose:
                print(f"  {ds:8s} train {len(c.train)} · anchor {len(c.anchor)} · query {len(c.query)} · "
                      f"{c.n_classes} classes")
            ok.append(ds)
        except Exception as e:
            failed[ds] = f"{type(e).__name__}: {str(e)[:300]}"
            print(f"  !! {ds} could not be loaded and is DROPPED from this run: {failed[ds]}")
    if not ok:
        raise RuntimeError("no dataset could be loaded — see the errors above: "
                           + json.dumps(failed, indent=1))
    if failed:
        print(f"  running with {ok}; dropped {list(failed)}")
    return ok, failed


def _write_emb(ds, regime, seed, A, Q, replay, secs, wall):
    path = emb_path(ds, regime, seed, "_replay" if replay else "")
    np.savez_compressed(path, A=A.astype(np.float32), Q=Q.astype(np.float32), seed=seed,
                        regime=regime, ds=ds, train_s=secs, wall_s=wall)
    tag = "replay" if replay else "      "
    print(f"    {ds:8s} {regime:4s} seed {seed:3d} {tag}: {wall:5.1f}s (train {secs:4.1f}s)", flush=True)


def run_jobs(ds, corpus, jobs, devices):
    """Run a list of `(regime, seed)` jobs, one job per device in flight.

    Every job still sees the same data, the same budget and the same objective; the only thing that
    changes is which T4 it lands on. Each run's randomness is seeded *on its own device*, so a run's
    result cannot depend on what the other GPU is doing — that is what makes two GPUs legitimate here
    rather than a way to accidentally couple the runs.
    """
    todo = [(r, s) for r, s in jobs if not emb_path(ds, r, s).exists()]
    if not todo:
        return 0
    devices = devices or [0]
    if not TORCH_OK:                                    # hashed fallback: nothing to overlap
        for regime, seed in todo:
            stage_a_one(ds, regime, seed, corpus=corpus)
        return len(todo)
    inflight, done = {}, 0
    while todo or inflight:
        while todo and len(inflight) < len(devices):
            dev = next((d for d in devices if d not in inflight), None)
            if dev is None:
                break
            regime, seed = todo.pop(0)
            seed_device(dev, seed)
            inflight[dev] = (EncoderRun(corpus.train, seed, P["steps"], P["maxlen"], P["batch"],
                                        REGIMES[regime], device=f"cuda:{dev}"), regime)
        for dev in list(inflight):
            run, regime = inflight[dev]
            if not run.step():                          # training finished: embed and checkpoint
                A, Q = run.embed_pair(corpus)
                secs = run.secs
                _write_emb(ds, regime, run.seed, A, Q, False, secs, secs)
                run.close()
                inflight.pop(dev)
                done += 1
    return done


def stage_a(datasets=None, regimes=None, seeds=None, force=False, loaded=None):
    """All encoder runs.

    Two T4s are used automatically: one run per GPU, advanced in a single Python loop (`EncoderRun`),
    which overlaps the two because CUDA calls are asynchronous. The processes stay single, so the
    forked-worker CUDA failure of the first version cannot recur.
    """
    global ENCODER_TAG
    datasets = loaded or load_datasets(datasets)[0]
    regimes = regimes or REGIME_LIST
    seeds = seeds or SEEDS
    devices = [0]
    n_want = int(GPUS) if GPUS.isdigit() else 2
    if TORCH_OK and HAS_CUDA and PARALLEL_GPUS and torch.cuda.device_count() > 1:
        n_dev = min(torch.cuda.device_count(), n_want)
        if n_dev > 1 and all(seed_device(i, 12345) for i in range(n_dev)):
            devices = list(range(n_dev))
        elif n_dev > 1:
            print("  this torch build has no per-device RNG handle — staying on one GPU so that a run's")
            print("  dropout masks cannot depend on what the other GPU is doing.")
    if TORCH_OK:
        ensure_encoder()
    else:
        ENCODER_TAG = "hashed-fallback (pipeline test only — NOT A RESULT)"
        print("!! torch unavailable — embeddings come from the hashed fallback. PIPELINE TEST ONLY.")
    for ds in datasets:
        save_ref(ds, load_corpus(ds), force=force)
    jobs = [(ds, r, s) for ds in datasets for r in regimes for s in seeds]
    todo = [j for j in jobs if force or not emb_path(j[0], j[1], j[2]).exists()]
    print(f"stage A: {len(jobs) - len(todo)} cached, {len(todo)} to run "
          f"(GPUs {devices}, {P['steps']} steps/run, seq {P['maxlen']}, batch {P['batch']})")
    t0 = time.time()
    for ds in datasets:
        c = load_corpus(ds)
        try:
            run_jobs(ds, c, [(r, s) for r in regimes for s in seeds], devices)
        except Exception as e:                          # never lose the stage to a GPU quirk
            print(f"  multi-GPU stage failed on {ds} ({type(e).__name__}: {e}) — finishing on GPU 0")
            devices = [0]
            run_jobs(ds, c, [(r, s) for r in regimes for s in seeds], [0])
        for r in regimes:                       # replay floor: same seed, deterministic kernels, one at a time
            stage_a_one(ds, r, seeds[0], corpus=c, replay=True, force=force)
    print(f"stage A done in {(time.time() - t0)/60:.1f} min on {len(devices)} GPU(s)")
    return datasets


# %%
# =============================================================================== 8. stage B — arms
# Cheap NumPy work, re-runnable at will without touching the GPU. Everything here reads the stage-A
# checkpoints and writes one JSON per (dataset, regime).

def load_emb(ds, regime, seed, tag=""):
    d = np.load(emb_path(ds, regime, seed, tag))
    return rnorm(d["A"].astype(np.float64)), rnorm(d["Q"].astype(np.float64))


def stage_b_one(ds, regime, arms=None, seeds=None, force=False):
    out_path = OUT_DIR / "results" / f"arms_{MODE}_{ds}_{regime}.json"
    out_path.parent.mkdir(exist_ok=True)
    if out_path.exists() and not force:
        return json.loads(out_path.read_text())
    seeds = seeds or SEEDS
    arms = arms or arm_slate()
    corpus = load_corpus(ds)
    ay, qy = corpus.anchor_y, corpus.query_y
    Aref = rnorm(np.load(OUT_DIR / "state" / f"ref_{ds}.npz")["A"].astype(np.float64))
    G_ref = gram(Aref)
    G_lab = gram(np.eye(corpus.n_classes)[ay])       # ideal geometry: 1 within class, 0 across
    embs = {s: load_emb(ds, regime, s) for s in seeds}
    rec = {"dataset": ds, "regime": regime, "mode": MODE, "n_anchor": len(ay), "n_query": len(qy),
           "n_classes": int(corpus.n_classes), "seeds": seeds, "arms": {}}
    for arm in arms:
        t0 = time.time()
        per = [evaluate_arm(embs[s][0], embs[s][1], arm, EMB_DIM, s, G_ref, G_lab, ay, qy)
               for s in seeds]
        Gs = [gram(p.pop("z")) for p in per]
        st = arm_pair_stats(Gs, G_ref)
        D = pip_matrix(Gs, G_ref)
        st["ci"] = boot_over_runs(D, n=N_BOOT if MODE == "full" else 500)
        st["pip_matrix"] = D.tolist()
        rec["arms"][arm.name] = {
            "config": asdict(arm), "per_run": per, "stability": st,
            "class_nn_purity": float(np.mean([p["class_nn_purity"] for p in per])),
            "gram_offdiag_std": float(np.mean([p["gram_offdiag_std"] for p in per])),
            "fidelity": float(np.mean([p["fidelity"] for p in per])),
            "fidelity_lab": float(np.mean([p["fidelity_lab"] for p in per])),
            "ndcg@10": float(np.mean([p["ndcg@10"] for p in per])),
            "recall@100": float(np.mean([p["recall@100"] for p in per])),
            "mrr": float(np.mean([p["mrr"] for p in per])),
            "effective_rank": float(np.mean([p["effective_rank"] for p in per])),
            "hubness_skew@10": float(np.mean([p["hubness_skew@10"] for p in per])),
            "linear_residual": float(np.max([p["linear_residual"] for p in per])),
            "extension_cos_min": float(np.min([p["extension_cos"] for p in per])),
            "fit_s": round(time.time() - t0, 1),
        }
        print(f"  {ds:8s} {regime:4s} {arm.name:14s} PIP {st['pip_mean']:.4f} "
              f"[{st['ci'][0]:.4f},{st['ci'][1]:.4f}]  classNN {rec['arms'][arm.name]['class_nn_purity']:.4f} "
              f"nDCG@10 {rec['arms'][arm.name]['ndcg@10']:.4f}  {time.time() - t0:4.1f}s", flush=True)
    out_path.write_text(json.dumps(rec, indent=1))
    return rec


def stage_b(force=False, loaded=None):
    datasets = loaded or load_datasets(verbose=False)[0]
    return {(ds, r): stage_b_one(ds, r, force=force) for ds in datasets for r in REGIME_LIST}
# %%
# ================================================================== 9. replay floor W and the ratio R = S/W
# A cross-seed distance only means something relative to what the *same* run scores against itself when
# replayed. W is measured, never assumed: (i) the NumPy path in float32 vs float64 on identical inputs,
# (ii) the encoder re-run with deterministic kernels at the same seed.

def replay_floor(ds, regime, arms=None):
    arms = arms or arm_slate()
    s0 = SEEDS[0]
    A, Q = load_emb(ds, regime, s0)
    rec = {"dataset": ds, "regime": regime, "seed": s0, "arms": {}}
    has_replay = emb_path(ds, regime, s0, "_replay").exists()
    if has_replay:
        Ar, Qr = load_emb(ds, regime, s0, "_replay")
        rec["encoder_replay_pip"] = float(np.linalg.norm(gram(A) - gram(Ar)) / np.linalg.norm(gram(A)))
    for arm in arms:
        Z64 = apply_arm(A, arm, EMB_DIM, s0, dtype=np.float64)
        Z32 = apply_arm(A, arm, EMB_DIM, s0, dtype=np.float32)
        w_num = float(np.linalg.norm(gram(Z64) - gram(Z32)) / max(np.linalg.norm(gram(Z64)), 1e-12))
        w_enc = float("nan")
        if has_replay:
            Zr = apply_arm(Ar, arm, EMB_DIM, s0, dtype=np.float64)
            w_enc = float(np.linalg.norm(gram(Z64) - gram(Zr)) / max(np.linalg.norm(gram(Z64)), 1e-12))
        rec["arms"][arm.name] = {"w_engine": w_num, "w_encoder": w_enc}
    return rec


def floor_table(records):
    """Attach R = S/W to every arm row. S is the cross-seed mean PIP, W the larger of the two floors."""
    rows = []
    for (ds, regime), rec in records.items():
        fl = replay_floor(ds, regime)
        for arm, v in rec["arms"].items():
            f = fl["arms"].get(arm, {})
            cand = [x for x in (f.get("w_engine"), f.get("w_encoder"))
                    if x is not None and np.isfinite(x)]
            W = max(cand) if cand else float("nan")
            S = v["stability"]["pip_mean"]
            rows.append({"dataset": ds, "regime": regime, "arm": arm, "S": S,
                         "W_engine": f.get("w_engine"), "W_encoder": f.get("w_encoder"),
                         "W": W, "R": (S / W) if (W and np.isfinite(W) and W > 0) else float("inf"),
                         "ci_lo": v["stability"]["ci"][0], "ci_hi": v["stability"]["ci"][1],
                         "class_nn": v["class_nn_purity"], "ndcg@10": v["ndcg@10"],
                         "gram_std": v["gram_offdiag_std"],
                         "recall@100": v["recall@100"], "mrr": v["mrr"],
                         "fidelity": v["fidelity"], "fidelity_lab": v["fidelity_lab"],
                         "eff_rank": v["effective_rank"], "hubness": v["hubness_skew@10"]})
    return rows


# %%
# =============================================================================== 10. ablations
# Three sweeps + one leave-one-out. Each row is the same measurement as the main table, so an ablation
# costs the same NumPy work as an arm and never touches the encoder.

def ablation_arms(k):
    a = []
    for h in (1, 2, 3, 6):
        a.append(spex(name=f"heads{h}", heads=h, head_agg=("mean" if h == 1 else "gram_mean")))
    for keep in (10, 32, 64, 106, k):
        a.append(spex(name=f"keep{keep}", gram_clip=keep))
    a.append(spex(name="no_pca", init="seed"))
    a.append(spex(name="no_ema", ema=0.0))
    a.append(spex(name="no_view", view_consistency=0.0))
    a.append(spex(name="no_spec", gram_clip=0, spectrum_mode="native"))
    a.append(spex(name="no_agg_agree", head_agg="agree"))
    return a


def ablation_one(ds, regime, force=False):
    path = OUT_DIR / "results" / f"ablation_{MODE}_{ds}_{regime}.json"
    if path.exists() and not force:
        return json.loads(path.read_text())
    corpus = load_corpus(ds)
    ay, qy = corpus.anchor_y, corpus.query_y
    Aref = rnorm(np.load(OUT_DIR / "state" / f"ref_{ds}.npz")["A"].astype(np.float64))
    G_ref = gram(Aref)
    G_lab = gram(np.eye(corpus.n_classes)[ay])
    embs = {s: load_emb(ds, regime, s) for s in SEEDS}
    rec = {"dataset": ds, "regime": regime, "rows": {}}
    jobs = [("head/keep/LOO", EMB_DIM, ablation_arms(EMB_DIM))]
    jobs += [(f"dim_k={k}", k, [spex(name=f"spex_k{k}")]) for k in KEEP_SWEEP]
    for label, k, arms in jobs:
        for arm in arms:
            per = [evaluate_arm(embs[s][0], embs[s][1], arm, k, s, G_ref, G_lab, ay, qy) for s in SEEDS]
            Gs = [gram(p.pop("z")) for p in per]
            st = arm_pair_stats(Gs, G_ref)
            rec["rows"][arm.name] = {"group": label, "k": k, "pip_mean": st["pip_mean"],
                                     "pip_median": st["pip_median"], "rho": st["rho_mean"],
                                     "jaccard@10": st["jaccard@10_mean"],
                                     "second_order": st["second_order_cosine@10_mean"],
                                     "class_nn": float(np.mean([p["class_nn_purity"] for p in per])),
                                     "ndcg@10": float(np.mean([p["ndcg@10"] for p in per])),
                                     "eff_rank": float(np.mean([p["effective_rank"] for p in per]))}
            print(f"  {ds:8s} {regime:4s} {label:12s} {arm.name:12s} PIP {st['pip_mean']:.4f} "
                  f"classNN {rec['rows'][arm.name]['class_nn']:.4f}", flush=True)
    path.write_text(json.dumps(rec, indent=1))
    return rec


def ablation_all(force=False, loaded=None):
    datasets = loaded or load_datasets(verbose=False)[0]
    return {(ds, r): ablation_one(ds, r, force=force) for ds in datasets for r in REGIME_LIST}
# %%
# ============================================================== 11. tables, ranks and the report file

def to_frame(rows):
    import pandas as pd
    return pd.DataFrame(rows)


def summarise(records, floors):
    """One row per (dataset, regime, arm) and the pooled ranking that the write-up quotes."""
    df = to_frame(floors)
    pooled = (df.groupby("arm")
                .agg(S=("S", "mean"), R=("R", "mean"), class_nn=("class_nn", "mean"),
                     gram_std=("gram_std", "mean"),
                     ndcg10=("ndcg@10", "mean"), recall100=("recall@100", "mean"),
                     mrr=("mrr", "mean"), fidelity=("fidelity", "mean"),
                     fidelity_lab=("fidelity_lab", "mean"), eff_rank=("eff_rank", "mean"),
                     hubness=("hubness", "mean"), W=("W", "max"))
                .sort_values("S"))
    pooled["rank_PIP"] = np.arange(1, len(pooled) + 1)
    pooled["spex_delta_vs_raw_pct"] = np.nan
    if "raw" in pooled.index:
        pooled["spex_delta_vs_raw_pct"] = 100.0 * (pooled["S"] - pooled.loc["raw", "S"]) / pooled.loc["raw", "S"]
    return df, pooled


def md_table(df, floatfmt="{:.4f}", index_name=""):
    cols = list(df.columns)
    lines = ["| " + (index_name or "row") + " | " + " | ".join(str(c) for c in cols) + " |",
             "|" + "---|" * (len(cols) + 1)]
    for idx, row in df.iterrows():
        cells = []
        for c in cols:
            v = row[c]
            cells.append(floatfmt.format(v) if isinstance(v, (float, np.floating)) else str(v))
        lines.append(f"| {idx} | " + " | ".join(cells) + " |")
    return "\n".join(lines)


def guardrails(records, failed=None):
    """The checks that decide whether these numbers may be reported at all.

    Every row is a hard pass/fail, printed in the report. A stability number that comes with a failing
    guardrail is not a result, so this is deliberately blunt.
    """
    checks = []
    def add(name, ok, detail=""):
        checks.append({"check": name, "result": "PASS" if ok else "FAIL", "detail": detail})

    add("mode is not the smoke preset", MODE != "smoke", f"MODE={MODE}")
    add("encoder is a real pretrained checkpoint", "fallback" not in str(ENCODER_TAG) and
        "random" not in str(ENCODER_TAG), str(ENCODER_TAG))
    add(">= 6 encoder runs per dataset", len(SEEDS) >= 6, f"{len(SEEDS)} seeds")
    add("anchor pool >= 500", min(r["n_anchor"] for r in records.values()) >= 500,
        f"{min(r['n_anchor'] for r in records.values())} anchors")
    add("every arm output finite", all(p["finite"] for r in records.values()
                                       for a in r["arms"].values() for p in a["per_run"]))
    unit_err = max(p["unit_norm"] for r in records.values()
                   for a in r["arms"].values() for p in a["per_run"])
    add("every embedding is unit-norm", unit_err < 1e-5, f"max |‖z‖-1| = {unit_err:.1e}")
    for gname, what in (("gauge_rot", "rotation"), ("gauge_perm", "permutation")):
        dt = [abs(r["arms"][gname]["stability"]["pip_mean"] - r["arms"]["raw"]["stability"]["pip_mean"])
              for r in records.values() if gname in r["arms"] and "raw" in r["arms"]]
        add(f"{what} gauge does not move PIP", (not dt) or max(dt) < 1e-8,
            f"max |Δ PIP| = {max(dt):.1e}" if dt else "no gauge rows")
    dup = [abs(r["arms"]["spectral_r"]["stability"]["pip_mean"] - r["arms"]["raw_pca"]["stability"]["pip_mean"])
           for r in records.values() if "spectral_r" in r["arms"] and "raw_pca" in r["arms"]]
    add("two rank-k truncation paths agree", (not dup) or max(dup) < 1e-8,
        f"max |Δ PIP| = {max(dup):.1e}" if dup else "no duplicate rows")
    ext = min((a.get("extension_cos_min", 1.0) for r in records.values() for a in r["arms"].values()),
              default=1.0)
    add("query extension is faithful", ext > 0.98, f"worst median row cosine = {ext:.4f}")
    if failed:
        add("all requested datasets loaded", False, f"dropped: {sorted(failed)}")
    else:
        add("all requested datasets loaded", True)
    return checks


def write_report(records, df, pooled, ablations, floors, failed=None):
    checks = guardrails(records, failed)
    banner = [c for c in checks if c["result"] == "FAIL"]
    lines = ["# SPEX on a real encoder — run report", ""]
    if banner:
        lines.append("> **NOT REPORTABLE AS IT STANDS.** Failing guardrails: "
                     + ", ".join(c["check"] for c in banner) + ". Fix the run, not the table.")
        lines.append("")
    lines.append("```")
    lines.append(json.dumps(ENV, indent=1))
    lines.append("```")
    lines.append("")
    lines.append(f"Encoder: **{ENCODER_TAG}** · k = {EMB_DIM} · anchor pool "
                 f"{records[list(records)[0]]['n_anchor']} · query set "
                 f"{records[list(records)[0]]['n_query']} · seeds {SEEDS} · regimes {REGIME_LIST}")
    lines.append("")
    lines.append("## A. Main comparison (pooled over datasets and regimes, lower PIP is better)")
    lines.append("")
    show = pooled[["S", "R", "class_nn", "gram_std", "ndcg10", "recall100", "mrr",
                   "fidelity", "fidelity_lab", "eff_rank", "hubness", "W"]].copy()
    show["R"] = show["R"].map(lambda v: f"{v:.3g}" if np.isfinite(v) else "inf")
    show["W"] = show["W"].map(lambda v: "0 (exact)" if not v or v < 1e-9 else f"{v:.1e}")
    lines.append(md_table(show, floatfmt="{:.4f}", index_name="arm"))
    lines.append("")
    lines.append("## B. Per dataset (PIP, mean over runs pairs)")
    lines.append("")
    piv = df.pivot_table(index="arm", columns=["dataset", "regime"], values="S")
    lines.append(md_table(piv, index_name="arm"))
    lines.append("")
    lines.append("## C. Usefulness per dataset (class-NN purity / nDCG@10)")
    lines.append("")
    for key, name in (("class_nn", "class-NN purity"), ("ndcg@10", "nDCG@10")):
        lines.append(f"**{name}**")
        lines.append("")
        lines.append(md_table(df.pivot_table(index="arm", columns=["dataset", "regime"], values=key),
                              index_name="arm"))
        lines.append("")
    lines.append("## D. Replay floor W (measured, per arm, worst dataset)")
    lines.append("")
    Wt = df.pivot_table(index="arm", columns="dataset", values="W", aggfunc="max")
    lines.append(md_table(Wt, floatfmt="{:.2e}", index_name="arm"))
    lines.append("")
    lines.append("## E. Ablations")
    lines.append("")
    arows = []
    for (ds, r), rec in ablations.items():
        for arm, v in rec["rows"].items():
            arows.append({"dataset": ds, "regime": r, "row": arm, "group": v["group"],
                          "PIP": v["pip_mean"], "rho": v["rho"], "J@10": v["jaccard@10"],
                          "class_nn": v["class_nn"], "ndcg@10": v["ndcg@10"], "eff_rank": v["eff_rank"]})
    adf = to_frame(arows)
    apool = (adf.groupby(["group", "row"]).agg(PIP=("PIP", "mean"), rho=("rho", "mean"),
                                               jaccard10=("J@10", "mean"), class_nn=("class_nn", "mean"),
                                               ndcg10=("ndcg@10", "mean"), eff_rank=("eff_rank", "mean"))
              .sort_values("PIP"))
    lines.append(md_table(apool, index_name="ablation"))
    lines.append("")
    lines.append("## F. Guardrails (these decide whether A–E may be quoted)")
    lines.append("")
    gdf = to_frame(checks)
    lines.append(md_table(gdf.set_index("check"), index_name="check"))
    lines.append("")
    lines.append("## G. What to paste back")
    lines.append("")
    lines.append("1. this file (`run_report.md`), 2. `arms_summary.csv`, 3. `ablation_summary.csv`, "
                 "4. `all_results.json` if it is under a few MB.")
    (OUT_DIR / "run_report.md").write_text("\n".join(lines))
    to_frame(checks).to_csv(OUT_DIR / "guardrails.csv", index=False)
    adf.to_csv(OUT_DIR / "ablation_summary.csv", index=False)
    df.to_csv(OUT_DIR / "arms_summary.csv", index=False)
    pooled.to_csv(OUT_DIR / "pooled_summary.csv")
    (OUT_DIR / "ENV.json").write_text(json.dumps(ENV, indent=1))
    return adf, apool


def export_all(records, floors, ablations, df, pooled, adf, apool):
    blob = {"env": ENV, "config": {"mode": MODE, "preset": P, "k": EMB_DIM, "seeds": SEEDS,
                                   "regimes": REGIME_LIST, "spex": SPEX_KW, "steps_head": STEPS_HEAD},
            "arms": {f"{ds}|{r}": {a: {kk: vv for kk, vv in v.items() if kk != "per_run"}
                                   for a, v in rec["arms"].items()}
                     for (ds, r), rec in records.items()},
            "per_run": {f"{ds}|{r}": {a: rec["arms"][a]["per_run"] for a in rec["arms"]}
                        for (ds, r), rec in records.items()},
            "floors": floors, "pooled": pooled.reset_index().to_dict("records"),
            "ablation_pooled": apool.reset_index().to_dict("records")}
    (OUT_DIR / "all_results.json").write_text(json.dumps(blob, default=float))
    return blob


# %%
# =============================================================================== 12. figures

def make_figures(pooled, df, records, apool):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    figdir = OUT_DIR / "figures"
    figdir.mkdir(exist_ok=True)
    # 1: PIP per arm with the run-bootstrap interval
    fig, ax = plt.subplots(figsize=(7, 4.6))
    p = pooled.sort_values("S")
    ci = df.groupby("arm").agg(lo=("ci_lo", "mean"), hi=("ci_hi", "mean")).reindex(p.index)
    cols = ["#c0392b" if a.startswith("spex") else ("#7f8c8d" if a == "raw" else "#2c6fbb") for a in p.index]
    ax.barh(range(len(p)), p["S"], color=cols)
    ax.errorbar(p["S"], range(len(p)), xerr=[p["S"] - ci["lo"], ci["hi"] - p["S"]],
                fmt="none", ecolor="k", lw=1, capsize=2)
    ax.set_yticks(range(len(p)))
    ax.set_yticklabels(p.index, fontsize=8)
    ax.set_xlabel("cross-seed PIP (lower = more stable)")
    ax.set_title("Stability of the learned geometry across encoder runs")
    fig.tight_layout()
    fig.savefig(figdir / "pip_by_arm.png", dpi=150)
    plt.close(fig)
    # 2: the stability / usefulness plane
    fig, ax = plt.subplots(figsize=(5.6, 4.4))
    ax.scatter(p["S"], p["ndcg10"], c=cols, s=40)
    for a in p.index:
        ax.annotate(a, (p.loc[a, "S"], p.loc[a, "ndcg10"]), fontsize=6,
                    xytext=(3, 2), textcoords="offset points")
    ax.set_xlabel("cross-seed PIP")
    ax.set_ylabel("nDCG@10 (labelled retrieval)")
    ax.set_title("Stability is worthless if the geometry stops being useful")
    fig.tight_layout()
    fig.savefig(figdir / "stability_vs_usefulness.png", dpi=150)
    plt.close(fig)
    # 3: the run x run distance matrices, raw vs SPEX
    fig, axes = plt.subplots(1, 2, figsize=(8, 3.6))
    for ax, arm in zip(axes, ["raw", "spex_b1"]):
        key = list(records)[0]
        if arm in records[key]["arms"]:
            D = np.array(records[key]["arms"][arm]["stability"]["pip_matrix"])
            im = ax.imshow(D, cmap="viridis")
            ax.set_title(f"{arm}  (mean PIP {D[np.triu_indices_from(D,1)].mean():.3f})", fontsize=9)
            ax.set_xlabel("run"); ax.set_ylabel("run")
            fig.colorbar(im, ax=ax, fraction=0.046)
    fig.suptitle(f"run-to-run geometry distance, {key[0]} / {key[1]}", fontsize=9)
    fig.tight_layout()
    fig.savefig(figdir / "pip_matrix.png", dpi=150)
    plt.close(fig)
    # 4: ablations
    fig, ax = plt.subplots(figsize=(7, 4.2))
    a = apool.reset_index().sort_values("PIP")
    ax.barh(range(len(a)), a["PIP"], color="#8e44ad")
    ax.set_yticks(range(len(a)))
    ax.set_yticklabels(a["row"], fontsize=7)
    ax.set_xlabel("cross-seed PIP")
    ax.set_title("Ablations: every SPEX atom removed or swept")
    fig.tight_layout()
    fig.savefig(figdir / "ablations.png", dpi=150)
    plt.close(fig)
    print("figures written to", figdir)
# %%
# ============================================================================ 13. driver — one call
# Everything below runs the whole study. Re-running it is safe: every stage reads its own checkpoints.

def run_everything(force=False):
    t_start = time.time()
    print("=" * 96)
    print(f"SPEX on a real encoder · mode={MODE} · datasets={DATASETS} · seeds={SEEDS} · regimes={REGIME_LIST}")
    print("=" * 96)
    loaded, failed = load_datasets()
    stage_a(force=force, loaded=loaded)
    records = stage_b(force=force, loaded=loaded)
    floors = floor_table(records)
    df, pooled = summarise(records, floors)
    ablations = ablation_all(force=force, loaded=loaded)
    adf, apool = write_report(records, df, pooled, ablations, floors, failed)
    blob = export_all(records, floors, ablations, df, pooled, adf, apool)
    try:
        make_figures(pooled, df, records, apool)
    except Exception as e:
        print("figures skipped:", type(e).__name__, e)
    # ------------------------------------------------------------------ headline
    print("\n" + "=" * 96)
    print("HEADLINE (pooled over datasets and regimes; lower PIP is better)")
    print("=" * 96)
    show = pooled[["S", "R", "class_nn", "ndcg10", "recall100", "mrr", "fidelity_lab", "eff_rank"]]
    print(show.round(4).to_string())
    others = pooled.drop(index=[i for i in pooled.index if i.startswith("spex")])
    best_other = others.index[0] if len(others) else None
    for variant in [v for v in ("spex_b1", "spex_rel") if v in pooled.index]:
        s, s_raw = pooled.loc[variant, "S"], pooled.loc["raw", "S"]
        line = (f"\n{variant}: PIP {s:.4f} · rank {int(pooled.loc[variant,'rank_PIP'])}/{len(pooled)} · "
                f"{100*(s-s_raw)/s_raw:+.1f}% vs raw")
        if best_other is not None:
            line += f" · {100*(s-pooled.loc[best_other,'S'])/pooled.loc[best_other,'S']:+.1f}% vs best non-SPEX ({best_other})"
        print(line)
        print(f"  class-NN {pooled.loc[variant,'class_nn']:.4f} (raw {pooled.loc['raw','class_nn']:.4f}) · "
              f"nDCG@10 {pooled.loc[variant,'ndcg10']:.4f} (raw {pooled.loc['raw','ndcg10']:.4f}) · "
              f"R = {pooled.loc[variant,'R']:.3g}")
    fails = [c["check"] for c in guardrails(records, failed) if c["result"] == "FAIL"]
    print("\nGUARDRAILS: " + ("all PASS" if not fails else "FAILED -> " + "; ".join(fails)))
    print(f"\nartefacts: {OUT_DIR}/run_report.md · arms_summary.csv · pooled_summary.csv · "
          f"ablation_summary.csv · all_results.json · figures/")
    print(f"wall time: {(time.time() - t_start)/60:.1f} min")
    return {"records": records, "df": df, "pooled": pooled, "ablations": ablations,
            "adf": adf, "apool": apool, "blob": blob}


if os.environ.get("SPEX_SKIP_DRIVER", "0") != "1":
    RESULTS = run_everything(force=os.environ.get("SPEX_FORCE", "0") == "1")
# %%
# ============================================================================ 14. pack the results
# One file to download, and the exact thing to upload back into a fresh session to resume.

def pack():
    shutil.make_archive(str(OUT_DIR.parent / "spex_out"), "zip", str(OUT_DIR))
    z = OUT_DIR.parent / "spex_out.zip"
    print(f"{z}  ({z.stat().st_size/1e6:.1f} MB)")
    print("download it from the Kaggle output pane. To resume in a new session, upload it, unzip it to")
    print("/kaggle/working/spex_out, then run the notebook again — every stage will find its checkpoints.")
    return z


# %% [markdown]
# ---
# # RUN ORDER
#
# ## 0. Settings (once)
# * **Accelerator → GPU T4 ×2**, **Internet → On**, **Persistence → Files** (default).
# * Paste **this whole file** into a single cell and run it. The cell markers are inert comments, so
#   the file is one cell by design and nothing can get out of order.
# * Nothing to install: `transformers`, `datasets`, `torch`, `pandas`, `matplotlib`, `scipy` and
#   `scikit-learn` are all on the Kaggle image.
#
# ## 1. Choose the run by editing two literals at the top of the cell
# ```python
# MODE     = "smoke"                     # first: "smoke" with DATASETS="synthetic"  (2 min, plumbing only)
# MODE     = "quick"                     # then:  the real run, ~40-60 min
# MODE     = "full"                      # finally (optional): 8 runs, both regimes, ~2-3 h
# DATASETS = ["synthetic"]               # smoke only — a hashed bag-of-words stand-in, never a result
# DATASETS = ["20ng", "agnews", "emotion"]
# ```
# Everything else is set by the preset. The smoke pass is not optional in spirit: it proves the encoder,
# the metrics, the checkpointing and the figures all work before you spend an hour of GPU time.
#
# ## 2. The real run
# Set `MODE = "quick"`, `DATASETS = ["20ng", "agnews", "emotion"]`, run the cell. `quick` gives 6 encoder
# runs per dataset and 1,200-anchor pools — enough for the run-bootstrap intervals to mean something.
# `full` gives 8 runs, 96 tokens and both fine-tuning regimes; that is the version to quote in a write-up.
#
# ## 3. What comes out
# `run_report.md` (all tables), `arms_summary.csv`, `pooled_summary.csv`, `ablation_summary.csv`,
# `all_results.json`, `figures/*.png`, and one `.npz` per encoder run under `state/`.
#
# ## 4. What to paste back
# 1. **`run_report.md`** — the whole file.
# 2. **`pooled_summary.csv`** and **`ablation_summary.csv`**.
# 3. **`all_results.json`** only if it is small enough to paste (it holds every run-pair distance).
# 4. The **headline block** printed by the driver (it is short and it is the first thing to check).
#
# ## 5. If something goes wrong
# * **No internet** → the encoder cannot be downloaded and 20ng/ag_news/emotion cannot be fetched. Use
#   `SPEX_DATASETS=synthetic` with `SPEX_ALLOW_RANDOM=1` to check the plumbing, and report that the
#   real run needs internet. A random tiny encoder is never a result.
# * **`ag_news` / `emotion` fail** → the loaders try the namespaced mirrors first (`fancyzhx/ag_news`,
#   `dair-ai/emotion`, `SetFit/emotion`) because a bare repo id such as `emotion` is rejected by current
#   `huggingface_hub`. A dataset that still fails is **dropped and named in the report**, and the run
#   continues on the rest — it never kills a session that already spent GPU time.
# * **Session dies** → re-run the same file. `stage_a` skips every seed whose `.npz` exists, `stage_b`
#   and `ablation` skip any `(dataset, regime)` whose JSON exists. Loss is at most one encoder run.
# * **Read the guardrails first.** Section F of `run_report.md` is a pass/fail list (real encoder, not the
#   smoke preset, ≥ 6 runs, ≥ 500 anchors, unit norm, both gauge controls, faithful query extension,
#   every dataset loaded). If anything fails the report says NOT REPORTABLE at the top.
# * **Both T4s** → used automatically, one encoder run per GPU, advanced in a single Python loop. No
#   processes and no fork (a forked child cannot re-initialise CUDA once this process has touched it), so
#   the failure mode of the first version cannot recur. If you want one GPU: `SPEX_GPUS=1`.
# * **Why the NumPy stage does not get the same treatment**: measured here, not assumed — running the
#   arms in 2/3/4 threads made the stage **slower** (0.76x, 0.36x, 0.36x) because OpenBLAS already uses
#   every core for the SVDs. The only place a second GPU can help is the encoder, and that is where it
#   now goes.
# * **Out of memory** → lower `P["batch"]` (cell 0) and re-run; the budget is unchanged. Each GPU holds
#   its own 22.7M-parameter copy, ~90 MB plus activations, so this should not happen on a T4.
#
# ## 6. What this notebook is allowed to claim
# * Cross-seed distance is measured **relative to a measured replay floor** `W`, and reported as
#   `R = S/W`. GPU kernels are not bit-reproducible: `W` is a floor, not a guarantee.
# * Every arm gets the **same encoder budget**; SPEX's head budget is 1 step, i.e. the cheapest here.
# * The two GPUs run different *seeds* of the same recipe. Each run's randomness is seeded **on its own
#   device** (`seed_device`), so a run's dropout masks cannot depend on what the other GPU is doing;
#   if this torch build exposes no per-device generator, the run says so and stays on one GPU.
# * Rotation and permutation gauges must leave PIP unchanged (`gauge_rot`, `gauge_perm`); if they move,
#   something is wrong with the measurement, not with the method.
# * A method that is stable but useless is not a result: every table carries class-NN purity, nDCG@10,
#   Recall@100 and MRR next to PIP, and the `stability_vs_usefulness.png` figure plots the trade-off.

# %%
# ======================================================= 15. optional: port parity against the harness
# Only runs if the CPU harness (`code/stability_lab.py`) sits next to this file, which it does in the
# repository and does not on Kaggle. Without it the recorded result is printed instead.

PARITY_RECORD = {
    "date": "2026-12-19", "world": "G1_mixture", "seed": 100, "d_out": 12, "configs": 20,
    "exact": 19, "worst_exact": 3e-15,
    "one_different_atom": "target_smooth_r (port symmetrises the target before eigh; harness does not)",
    "one_different_value": 7.2e-4,
}


def parity_check():
    import importlib.util
    here = Path.cwd() / "code" / "stability_lab.py"
    if not here.exists():
        here = Path("code/stability_lab.py").resolve()
    spec = importlib.util.spec_from_file_location("stability_lab", str(here))
    if spec is None or not here.exists():
        print("CPU harness not found — recorded parity:", json.dumps(PARITY_RECORD, indent=1))
        return PARITY_RECORD
    L = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = L          # dataclasses need the module registered
    spec.loader.exec_module(L)
    X, _ = L.data("G1_mixture")
    cases = {
        "spex": dict(steps=1, heads=6, init="pca", ema=0.8, view_consistency=2.0, gram_clip=10,
                     spectrum_mode="frame"),
        "combo": dict(steps=6, heads=6, init="pca", head_agg="gram_mean"),
        "h1": dict(steps=6, heads=1, init="pca"),
        "agree": dict(steps=6, heads=4, init="pca", head_agg="agree"),
        "flat": dict(steps=6, heads=3, init="pca", spectrum_mode="flat", spectrum_param=0.7),
    }
    worst = 0.0
    for name, kw in cases.items():
        Zl = L.train("G1_mixture", 100, L.Genome(name=name, lr=0.55, batch=64, **kw),
                     X=X, T=L.target_similarity(X))
        Zp = train_map(X, Arm(name=name, lr=0.55, batch=64, **kw), 12, 100)
        r = np.linalg.norm(Zl @ Zl.T - Zp @ Zp.T) / np.linalg.norm(Zl @ Zl.T)
        worst = max(worst, r)
        print(f"  parity {name:8s} relative Frobenius {r:.2e}")
    print(f"  worst {worst:.2e}  (must be < 1e-6 to call this the same method)")
    return worst


if os.environ.get("SPEX_SKIP_DRIVER", "0") != "1" and os.environ.get("SPEX_PARITY", "0") == "1":
    parity_check()
