# %% [markdown]
# # SPEX v2 — source removal + adaptive temperature (one paste-and-run Kaggle cell)
#
# This cell runs the **method of record** from the local campaign on a real pretrained encoder, with the
# baselines it has to beat, at an identical budget for every arm.
#
# ## The method (two components, no extra compute)
#
# 1. **Deterministic data ordering.** The minibatch order is drawn from a *seed-independent* stream, so every
#    run sees the identical sequence of documents. The seed still controls weight init and dropout, so the
#    runs remain different runs — they just no longer differ in which documents arrive when. On the local
#    instrument this source alone owned **two thirds** of the cross-seed disagreement (PIP .1809 → .0600) while
#    accuracy *rose*.
# 2. **Adaptive temperature.** Each step, bisect the InfoNCE temperature until the *effective number of
#    negatives* — exp(entropy of the negative distribution) — matches a soft→sharp schedule (0.8·B → 0.06·B).
#    The temperature is then an output of the controller, not a hyperparameter: no ramp shape, no start value,
#    no end value. It matched the best hand-tuned ramp on the local instrument (+52.0 % vs +53.2 %).
#
# ## Arms (all at 200 steps × batch 32, same data, same seeds)
#
# | arm | ordering | temperature |
# |---|---|---|
# | `base` | seed-dependent | constant 0.05 (the standard recipe) |
# | `order` | **fixed** | constant 0.05 |
# | `anneal` | seed-dependent | cosine 0.30 → 0.010 |
# | `anneal+order` | **fixed** | cosine 0.30 → 0.010 |
# | `adapt` | seed-dependent | bisection to the effective-negatives schedule |
# | **`adapt+order`** | **fixed** | **bisection to the effective-negatives schedule** ← the method of record |
# | `masks` | seed-dependent | constant 0.05, dropout masks fixed across runs |
# | `both` | fixed | constant 0.05, **dropout also fixed** — a determinism CONTROL, never a result |
#
# The last two are what let the paper's decomposition be re-measured here: if `order` falls and `masks` does
# not, the source is the ordering; and `both` falling to the replay floor W proves the instrument can reach
# zero. Note that every run here starts from the *same* checkpoint, so a seed changes exactly two things —
# which documents arrive in which order, and which dropout masks they meet.
#
# ## What this run is for
#
# The local campaign is a CPU emulation (TF-IDF→SVD features, 384-d). **Nothing from it goes in the paper
# until the direction reproduces here.** Specifically the run must show, on a real encoder:
#   - `order` < `base` on PIP with accuracy non-inferior (the source decomposition);
#   - `adapt+order` < `order` and < `anneal` (the two components are both doing work);
#   - the rank guard holds (effective rank ≥ 0.75 × `base`) — the local winner failed it on one corpus at
#     lr 6e-4, which is why lr stays at the shared value here;
#   - replay floor W, so R = S/W can be reported.
#
# ## Fairness rules baked in
#   - one budget for every arm: same steps, same batch, same data, same seeds;
#   - selection on `agnews` + `emotion`, **holdout `20ng`** (never used to choose anything);
#   - a metric or a control may be added, never silently dropped;
#   - every arm's per-seed embeddings are cached, so an interrupted session resumes instead of restarting;
#   - no number is printed that is not also written to `spexv2_out/`.
#
# Run order: set `MODE = "smoke"` first (3 minutes, synthetic data, pipeline only), then `"quick"`.

# %%
# ================================================================================= 0. config (edit here)
import os

MODE = os.environ.get("SPEXV2_MODE", "quick")          # "smoke" (<3 min, synthetic) | "quick" (~40 min, 2 T4s) | "full"
DATASETS = os.environ.get("SPEXV2_DATASETS", "agnews,emotion,20ng").split(",")
MODEL_NAME = os.environ.get("SPEXV2_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
USE_LABELS = os.environ.get("SPEXV2_LABELS", "0") == "1"   # 1 = supervised contrastive (train labels only)
GPUS = os.environ.get("SPEXV2_GPUS", "auto")               # "auto" = both visible T4s | "1" = one device
LR = float(os.environ.get("SPEXV2_LR", "1e-5"))            # one shared step size for every arm (fairness)
TEMP_CONST = 0.05                                          # the standard recipe's temperature
TEMP_SOFT, TEMP_SHARP = 0.30, 0.010                        # the cosine ramp's endpoints
NEFF_START, NEFF_END = 0.80, 0.06                          # adaptive targets, as a fraction of the batch
FIXED_ORDER_SEED = 1234                                    # the seed-independent ordering stream
SEARCH_DS, HOLDOUT_DS = ("agnews", "emotion"), "20ng"      # declared before any number is looked at

PRESETS = {
    #           n_train n_anchor n_query steps seeds maxlen batch
    "smoke": dict(n_train=400, n_anchor=200, n_query=64, steps=8, seeds=2, maxlen=64, batch=16),
    "quick": dict(n_train=3000, n_anchor=800, n_query=200, steps=200, seeds=6, maxlen=64, batch=32),
    "full":  dict(n_train=8000, n_anchor=1200, n_query=300, steps=400, seeds=6, maxlen=96, batch=32),
}
P = PRESETS[MODE]
SEEDS = tuple(range(11, 11 + P["seeds"]))

FIXED_MASK_SEED = 7717        # the seed-independent dropout stream (used only by the "masks"/"both" arms)
CONTROLS = os.environ.get("SPEXV2_CONTROLS", "1") == "1"    # the decomposition arms; 0 halves the runtime

ARMS = [
    dict(name="base", order="seed", masks="seed", temp="const"),
    dict(name="order", order="fixed", masks="seed", temp="const"),
    dict(name="anneal", order="seed", masks="seed", temp="anneal"),
    dict(name="adapt", order="seed", masks="seed", temp="adapt"),
    dict(name="anneal+order", order="fixed", masks="seed", temp="anneal"),
    dict(name="adapt+order", order="fixed", masks="seed", temp="adapt"),   # the method of record
]
if CONTROLS:                                   # where the disagreement comes from, measured on the GPU
    ARMS += [dict(name="masks", order="seed", masks="fixed", temp="const"),
             dict(name="both", order="fixed", masks="fixed", temp="const")]  # determinism CONTROL, never a result

# %%
# ================================================================================= 1. imports and layout
import json, math, time, traceback, warnings
from dataclasses import dataclass, asdict
from pathlib import Path

import numpy as np

warnings.filterwarnings("ignore")

_DEFAULT_OUT = "/kaggle/working/spexv2_out" if Path("/kaggle").exists() else "./spexv2_out"
OUT = Path(os.environ.get("SPEXV2_OUT", _DEFAULT_OUT))
OUT.mkdir(parents=True, exist_ok=True)
(OUT / "state").mkdir(exist_ok=True)
(OUT / "logs").mkdir(exist_ok=True)

TORCH_OK = True
try:
    import torch
    import torch.nn.functional as F
    print(f"torch {torch.__version__} · cuda {torch.cuda.is_available()} · "
          f"{torch.cuda.device_count()} device(s)")
except Exception as exc:                                                     # keeps the file importable
    TORCH_OK = False
    print(f"!! torch unavailable ({exc}) — this cell needs a GPU kernel")

DEVICES = []
if TORCH_OK and torch.cuda.is_available():
    n = torch.cuda.device_count() if GPUS == "auto" else 1
    DEVICES = [f"cuda:{i}" for i in range(min(2, n))]
if not DEVICES:
    DEVICES = ["cpu"]                     # pipeline smoke only; never a paper number
print(f"devices in use: {DEVICES}")

N_BOOT, BOOT_SEED = 5000, 20260101
KEEP = 0.85                       # dropout keep-rate of the two views (fixed constant, same in every arm)

# %%
# ================================================================================= 2. data
# A fixed, disjoint split per corpus:
#   train  : what the encoder is fine-tuned on (labels used only if USE_LABELS)
#   anchor : the documents whose geometry every metric is computed on (never trained on)
#   query  : retrieval queries, judged against the anchor pool by shared label


@dataclass
class Corpus:
    name: str
    train: list
    anchor: list
    query: list
    anchor_y: np.ndarray
    query_y: np.ndarray
    train_y: np.ndarray
    n_classes: int


def _dedup_short(texts, labels, min_chars=40):
    keep = [(t, y) for t, y in zip(texts, labels) if isinstance(t, str) and len(t.strip()) >= min_chars]
    return [t for t, _ in keep], np.asarray([y for _, y in keep], dtype=int)


def _split(texts, labels, n_train, n_anchor, n_query, seed=0):
    rng = np.random.default_rng(seed)
    idx = rng.permutation(len(texts))[: n_train + n_anchor + n_query]
    a, b, c = idx[:n_train], idx[n_train:n_train + n_anchor], idx[n_train + n_anchor:]
    return [texts[i] for i in a], [texts[i] for i in b], [texts[i] for i in c], labels[a], labels[b], labels[c]


def _load_hf(ids):
    from datasets import load_dataset
    errs = []
    for rid in ids:
        try:
            ds = load_dataset(rid)
            if "train" in ds and len(ds["train"]):
                print(f"    hf dataset: {rid}")
                return ds["train"]
        except Exception as e:                                               # try the next mirror
            errs.append(f"{rid}: {type(e).__name__}")
    raise RuntimeError("no mirror worked: " + " | ".join(errs))


def load_agnews(n_train, n_anchor, n_query):
    tr = _load_hf(["fancyzhx/ag_news", "ag_news"])
    texts = [r["text"] for r in tr]
    lab = np.asarray([int(r["label"]) for r in tr], dtype=int)
    texts, lab = zip(*[(t, l) for t, l in zip(texts, lab) if isinstance(t, str) and len(t.strip()) >= 40])
    texts, lab = list(texts), np.asarray(lab)
    a, b, c, ya, yb, yc = _split(texts, lab, n_train, n_anchor, n_query)
    return Corpus("agnews", a, b, c, yb, yc, ya, int(lab.max()) + 1)


def load_emotion(n_train, n_anchor, n_query):
    tr = _load_hf(["dair-ai/emotion", "SetFit/emotion"])
    texts = [r["text"] for r in tr]
    lab = np.asarray([int(r["label"]) for r in tr], dtype=int)
    keep = [(t, l) for t, l in zip(texts, lab) if isinstance(t, str) and len(t.strip()) >= 15]
    texts, lab = [t for t, _ in keep], np.asarray([l for _, l in keep])
    a, b, c, ya, yb, yc = _split(texts, lab, n_train, n_anchor, n_query)
    return Corpus("emotion", a, b, c, yb, yc, ya, int(lab.max()) + 1)


def load_20ng(n_train, n_anchor, n_query):
    from sklearn.datasets import fetch_20newsgroups
    cats = ["comp.graphics", "rec.sport.baseball", "sci.med", "talk.politics.guns", "rec.autos", "sci.space"]
    try:
        d = fetch_20newsgroups(subset="all", categories=cats, remove=("headers", "footers", "quotes"))
    except Exception:
        d = fetch_20newsgroups(subset="all", categories=cats, remove=("headers", "footers", "quotes"),
                               download_if_missing=True, data_home="/kaggle/working/skdata")
    texts, lab = _dedup_short(d.data, np.asarray(d.target, int))
    a, b, c, ya, yb, yc = _split(texts, lab, n_train, n_anchor, n_query)
    cls = np.unique(lab)
    remap = {c_: i for i, c_ in enumerate(cls)}
    return Corpus("20ng", a, b, c, np.array([remap[y] for y in yb]), np.array([remap[y] for y in yc]),
                  np.array([remap[y] for y in ya]), len(cls))


def load_synthetic(n_train, n_anchor, n_query):
    rng = np.random.default_rng(0)
    vocab = [f"w{i}" for i in range(400)]
    topic = {k: rng.choice(vocab, 40, replace=False) for k in range(4)}
    n = n_train + n_anchor + n_query
    y = rng.integers(0, 4, size=n)
    texts = [" ".join(list(rng.choice(topic[y[i]], 12)) + list(rng.choice(vocab, 12))) for i in range(n)]
    a, b, c, ya, yb, yc = _split(texts, y, n_train, n_anchor, n_query)
    return Corpus("synthetic", a, b, c, yb, yc, ya, 4)


LOADERS = {"agnews": load_agnews, "emotion": load_emotion, "20ng": load_20ng, "synthetic": load_synthetic}


def load_corpus(name):
    """Cached on disk: the split is fixed, so a resumed session sees exactly the same documents."""
    path = OUT / "state" / f"corpus_{name}_{MODE}.json"
    if path.exists():
        d = json.loads(path.read_text())
        return Corpus(d["name"], d["train"], d["anchor"], d["query"], np.asarray(d["anchor_y"]),
                      np.asarray(d["query_y"]), np.asarray(d["train_y"]), d["n_classes"])
    t0 = time.time()
    c = LOADERS[name](P["n_train"], P["n_anchor"], P["n_query"])
    print(f"  {name}: train {len(c.train)} · anchor {len(c.anchor)} · query {len(c.query)} · "
          f"{c.n_classes} classes · {time.time() - t0:.1f}s")
    path.write_text(json.dumps({"name": c.name, "train": c.train, "anchor": c.anchor, "query": c.query,
                                "anchor_y": c.anchor_y.tolist(), "query_y": c.query_y.tolist(),
                                "train_y": c.train_y.tolist(), "n_classes": c.n_classes}))
    return c


# %%
# ================================================================================= 3. encoder
_MODEL_TEMPLATE = []
_BASE_STATE = None
_TOK = None


def build_encoder():
    global _BASE_STATE, _TOK
    from transformers import AutoModel, AutoTokenizer
    tok = AutoTokenizer.from_pretrained(MODEL_NAME)
    model = AutoModel.from_pretrained(MODEL_NAME)
    print(f"encoder: {MODEL_NAME} ({sum(p.numel() for p in model.parameters()) / 1e6:.1f}M params)")
    _MODEL_TEMPLATE.append(model)
    _BASE_STATE = {k: v.detach().clone() for k, v in model.state_dict().items()}
    _TOK = tok
    return tok, model


def _tok_batch(tok, texts, maxlen):
    b = tok(texts, padding=True, truncation=True, max_length=maxlen, return_tensors="pt")
    return b["input_ids"], b["attention_mask"]


def mean_pool(last_hidden, mask):
    m = mask.unsqueeze(-1).to(last_hidden.dtype)
    return (last_hidden * m).sum(1) / m.sum(1).clamp(min=1e-6)


def embed_texts(model, tok, texts, maxlen=64, batch=64):
    """Unit-norm sentence embeddings, in eval mode: deterministic given the weights."""
    dev = next(model.parameters()).device
    model.eval()
    out = []
    with torch.no_grad():
        for i in range(0, len(texts), batch):
            ids, mask = _tok_batch(tok, texts[i:i + batch], maxlen)
            h = model(input_ids=ids.to(dev), attention_mask=mask.to(dev)).last_hidden_state
            out.append(F.normalize(mean_pool(h, mask), dim=-1).float().cpu().numpy())
    return np.concatenate(out, 0)


def seed_device(idx, seed):
    """Seed only one device, so two concurrent runs cannot disturb each other's dropout masks."""
    for getter in (lambda: torch.cuda.default_generators[idx],
                   lambda: torch.cuda.random.default_generators[idx]):
        try:
            getter().manual_seed(int(seed))
            return True
        except Exception:
            continue
    return False


# %%
# ================================================================================= 4. the run
def neff_target(t, steps, batch):
    """Target number of effective negatives at step t: geometric path soft → sharp."""
    f = float(np.clip((t - 1) / max(1, steps - 1), 0.0, 1.0))
    lo, hi = max(1.02, NEFF_END * batch), max(1.02, NEFF_START * batch)
    return float(hi * (lo / hi) ** f)


def scheduled_temp(t, steps):
    """Cosine ramp from TEMP_SOFT to TEMP_SHARP (the fixed-schedule ablation)."""
    f = float(np.clip((t - 1) / max(1, steps - 1), 0.0, 1.0))
    w = 0.5 - 0.5 * math.cos(math.pi * f)
    return float(TEMP_SOFT + (TEMP_SHARP - TEMP_SOFT) * w)


class Run:
    """One encoder run, stepped by hand so two runs can advance in the same Python loop, one per GPU."""

    def __init__(self, corpus, seed, device, arm):
        self.corpus, self.seed, self.arm = corpus, int(seed), arm
        self.device = torch.device(device)
        self.steps = P["steps"]
        self.batch = min(P["batch"], len(corpus.train))
        self.maxlen = P["maxlen"]
        self.i, self.t0 = 0, time.time()
        self.temps = []
        # the two randomness streams: the order stream is shared across runs when arm["order"] == "fixed"
        self.order_rng = np.random.default_rng(FIXED_ORDER_SEED if arm.get("order") == "fixed"
                                               else int(seed) * 9973 + 5)
        self.dev_idx = self.device.index if self.device.index is not None else 0
        torch.backends.cudnn.benchmark = False
        self.model = _MODEL_TEMPLATE[0].__class__(_MODEL_TEMPLATE[0].config)
        self.model.load_state_dict(_BASE_STATE)
        self.model.to(self.device).train()
        self.opt = torch.optim.AdamW(self.model.parameters(), lr=LR, weight_decay=0.01)
        self.labels = (torch.as_tensor(corpus.train_y, device=self.device)
                       if USE_LABELS and corpus.train_y is not None else None)

    @property
    def done(self):
        return self.i >= self.steps

    def _solve_temp(self, logits):
        """Bisect the temperature so the effective number of negatives hits the schedule.

        Effective negatives = exp(entropy of the negative distribution). Low temperature concentrates the
        denominator on a few hard neighbours; high temperature averages over many. This solves for the value
        that realises the *intended* amount of averaging, which is why no ramp has to be tuned.
        """
        target = math.log(neff_target(self.i + 1, self.steps, self.batch))
        logits = logits.detach()
        lo, hi = 1e-3, 5.0
        with torch.no_grad():
            for _ in range(12):
                mid = math.sqrt(lo * hi)
                p = torch.softmax(logits / mid, dim=1)
                h = float(-(p * torch.log(p.clamp_min(1e-30))).sum(1).mean())
                if h < target:
                    lo = mid
                else:
                    hi = mid
        return math.sqrt(lo * hi)

    def step(self):
        if self.done:
            return False
        n = len(self.corpus.train)
        idx = self.order_rng.integers(0, n, size=self.batch)
        cur = [self.corpus.train[i] for i in idx]
        if self.arm.get("masks") == "fixed" and self.device.type == "cuda":   # identical dropout stream
            seed_device(self.dev_idx, FIXED_MASK_SEED * 1000003 + self.i)
        ids, mask = _tok_batch(_TOK, cur + cur, self.maxlen)      # two views: independent dropout inside
        ids, mask = ids.to(self.device), mask.to(self.device)
        h = self.model(input_ids=ids, attention_mask=mask).last_hidden_state
        z = F.normalize(mean_pool(h, mask), dim=-1)
        a, b = z[: len(cur)], z[len(cur):]
        sim = a @ b.t()

        if self.arm["temp"] == "const":
            temp = TEMP_CONST
        elif self.arm["temp"] == "anneal":
            temp = scheduled_temp(self.i + 1, self.steps)
        else:
            temp = self._solve_temp(sim)
        self.temps.append(float(temp))

        logits = sim / temp
        lab = torch.arange(len(cur), device=logits.device)
        if self.labels is not None:                              # supervised contrastive on train labels
            yb = self.labels[torch.as_tensor(idx, device=self.device)]
            pos = (yb[:, None] == yb[None, :]) & ~torch.eye(len(cur), dtype=torch.bool, device=logits.device)
            logp = torch.log_softmax(logits, dim=1)
            logp_t = torch.log_softmax(logits.t(), dim=1)
            loss = -(0.5 * (((logp * pos).sum(1) / pos.sum(1).clamp(min=1))).mean()
                     + 0.5 * (((logp_t * pos).sum(1) / pos.sum(1).clamp(min=1))).mean())
        else:
            loss = 0.5 * (F.cross_entropy(logits, lab) + F.cross_entropy(logits.t(), lab))

        self.opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(self.model.parameters(), 1.0)
        self.opt.step()
        self.i += 1
        return not self.done

    def embed(self, corpus):
        A = embed_texts(self.model, _TOK, corpus.anchor, maxlen=self.maxlen)
        Q = embed_texts(self.model, _TOK, corpus.query, maxlen=self.maxlen)
        return A, Q

    def close(self):
        self.model.to("cpu")
        del self.model, self.opt
        if TORCH_OK and torch.cuda.is_available():
            torch.cuda.empty_cache()

    @property
    def secs(self):
        return time.time() - self.t0


def run_pair(corpus, jobs):
    """Advance up to two runs (one per GPU) in the same loop — CUDA is async, so the GPUs overlap."""
    runs = [Run(corpus, seed, dev, arm) for seed, dev, arm in jobs]
    for r, (seed, dev, arm) in zip(runs, jobs):
        idx = int(dev.split(":")[1]) if ":" in dev else 0
        seed_device(idx, seed * 31 + 7)
    while True:
        alive = False
        for r in runs:
            if not r.done:
                r.step()
                alive = True
        if not alive:
            break
    out = []
    for r in runs:
        A, Q = r.embed(corpus)
        out.append({"Za": A, "Zq": Q, "temps": r.temps, "secs": r.secs})
        r.close()
    return out


# %%
# ================================================================================= 5. metrics (ported)
from scipy.stats import spearmanr

KS = (5, 10, 20, 50)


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


def pair_metrics_G(Ga, Gb, G_ref, ks=KS):
    out = {"pip": float(np.linalg.norm(Ga - Gb) / np.linalg.norm(G_ref))}
    a, b = _upper(Ga), _upper(Gb)
    out["rho"] = float("nan") if a.std() == 0 or b.std() == 0 else float(spearmanr(a, b).statistic)
    for k in ks:
        Na, Nb = neighbours(Ga, k), neighbours(Gb, k)
        inter = [len(Na[i] & Nb[i]) for i in range(len(Na))]
        union = [len(Na[i] | Nb[i]) for i in range(len(Na))]
        out[f"jaccard@{k}"] = float(np.mean([i / u for i, u in zip(inter, union)]))
    return out


def pip_matrix(Gs, G_ref):
    n = len(Gs)
    D = np.zeros((n, n))
    nr = np.linalg.norm(G_ref)
    for i in range(n):
        for j in range(i + 1, n):
            D[i, j] = D[j, i] = np.linalg.norm(Gs[i] - Gs[j]) / nr
    return D


def quality(Z, labels, G_ref, k=10):
    """Same definitions as `kaggle/spex_kaggle.py`, so the numbers are comparable to the earlier GPU records."""
    G = gram(Z)
    S = G.copy()
    np.fill_diagonal(S, -np.inf)
    idx = np.argpartition(S, -k, axis=1)[:, -k:]
    sing = np.linalg.svd(Z - Z.mean(0, keepdims=True), compute_uv=False) ** 2
    p = sing / max(sing.sum(), 1e-12)
    p = p[p > 1e-15]
    iu = np.triu_indices(G.shape[0], 1)
    return {"class_nn": float(np.mean(labels[idx] == labels[:, None])),      # top-10 purity
            "gram_std": float(np.std(G[iu])),
            "eff_rank": float(np.exp(-np.sum(p * np.log(p)))),             # centred effective rank
            "fidelity": float(np.linalg.norm(G - G_ref) / max(np.linalg.norm(G_ref), 1e-12))}


def retrieval_metrics(Zq, Za, qy, ay, ks=(10, 100)):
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


def boot_ci(x, n=N_BOOT, seed=BOOT_SEED, lo=2.5, hi=97.5):
    x = np.asarray(x, float)
    rng = np.random.default_rng(seed)
    bs = np.array([np.mean(rng.choice(x, len(x), replace=True)) for _ in range(n)])
    return float(np.percentile(bs, lo)), float(np.percentile(bs, hi))


def drift_of(Zs, Xref):
    """1 - mean cosine between each run's anchor embeddings and the frozen pretrained ones."""
    return float(1.0 - np.mean([float(np.mean(np.sum(Z * Xref, axis=1))) for Z in Zs]))


# %%
# ================================================================================= 6. one dataset
def run_dataset(name):
    """All arms × all seeds on one corpus, cached per (arm, seed). Returns the aggregate row per arm."""
    corpus = load_corpus(name)
    Xref = rnorm_np(embed_texts(_MODEL_TEMPLATE[0], _TOK, corpus.anchor, maxlen=P["maxlen"]))
    G_ref = gram(Xref)
    arms_out = {}

    for arm in ARMS:
        aname = arm["name"]
        Zs, Qs, temps, secs = [], [], [], []
        for s0 in range(0, len(SEEDS), max(1, len(DEVICES))):
            chunk = SEEDS[s0:s0 + max(1, len(DEVICES))]
            todo = []
            for k, seed in enumerate(chunk):
                path = OUT / "state" / f"emb_{name}_{aname}_{seed}.npz"
                if path.exists():                                            # resume: never pay twice
                    z = np.load(path)
                    Zs.append(z["Za"]); Qs.append(z["Zq"])
                    secs.append(float(z["secs"]))
                    if "temps" in z.files:
                        temps += [float(x) for x in z["temps"]]
                    continue
                todo.append((seed, DEVICES[k % len(DEVICES)], arm))
            if not todo:
                continue
            print(f"    [{name}] {aname}: seeds {[t[0] for t in todo]}", flush=True)
            outs = run_pair(corpus, todo)
            for (seed, dev, _), o in zip(todo, outs):
                np.savez_compressed(OUT / "state" / f"emb_{name}_{aname}_{seed}.npz",
                                    Za=o["Za"], Zq=o["Zq"], secs=o["secs"],
                                    temps=np.asarray(o["temps"], float))
                Zs.append(o["Za"]); Qs.append(o["Zq"]); secs.append(o["secs"])
                temps += [float(x) for x in o["temps"]]

        Gs = [gram(Z) for Z in Zs]
        D = pip_matrix(Gs, G_ref)
        iu = np.triu_indices(len(Gs), 1)
        qs = [quality(Z, corpus.anchor_y, G_ref) for Z in Zs]
        rets = [retrieval_metrics(Q, Z, corpus.query_y, corpus.anchor_y) for Z, Q in zip(Zs, Qs)]
        arms_out[aname] = {
            "arm": aname, "dataset": name, "n_seeds": len(Gs),
            "S": float(np.mean(D[iu])), "S_sd": float(np.std(D[iu])),
            "S_ci": boot_ci(D[iu]),
            "drift": drift_of(Zs, Xref),
            "class_nn": float(np.mean([q["class_nn"] for q in qs])),
            "eff_rank": float(np.mean([q["eff_rank"] for q in qs])),
            "gram_std": float(np.mean([q["gram_std"] for q in qs])),
            "fidelity": float(np.mean([q["fidelity"] for q in qs])),
            "ndcg10": float(np.mean([r["ndcg@10"] for r in rets])),
            "recall100": float(np.mean([r["recall@100"] for r in rets])),
            "mrr": float(np.mean([r["mrr"] for r in rets])),
            "temp_mean": float(np.mean(temps)) if temps else None,
            "temp_end": float(np.mean(temps[-5:])) if temps else None,
            "secs_per_run": float(np.mean(secs)) if secs else None,
        }
        r = arms_out[aname]
        print(f"    [{name}] {aname:14s} PIP {r['S']:.4f} [{r['S_ci'][0]:.4f},{r['S_ci'][1]:.4f}]  "
              f"class-NN {r['class_nn']:.3f}  nDCG {r['ndcg10']:.3f}  rank {r['eff_rank']:.0f}  "
              f"drift {r['drift']:.3f}  T {r['temp_mean']:.3f}  {r['secs_per_run']:.1f}s/run", flush=True)

    # replay floor: the same seed twice through the reference arm
    rep = OUT / "state" / f"replay_{name}.npz"
    if rep.exists():
        z = np.load(rep)
        G1, G2 = z["G1"], z["G2"]
    else:
        a = run_pair(corpus, [(SEEDS[0], DEVICES[0], ARMS[0])])[0]
        b = run_pair(corpus, [(SEEDS[0], DEVICES[0], ARMS[0])])[0]
        G1, G2 = gram(a["Za"]), gram(b["Za"])
        np.savez_compressed(rep, G1=G1, G2=G2)
    W = float(np.linalg.norm(G1 - G2) / np.linalg.norm(G_ref))
    for aname, r in arms_out.items():
        r["W"] = W
        r["R"] = float(r["S"] / max(W, 1e-12))
    print(f"    [{name}] replay floor W = {W:.3e}  → R = S/W is 10^{math.log10(max(arms_out['base']['S'], 1e-12) / max(W, 1e-12)):.1f}"
          if W > 0 else f"    [{name}] replay floor W = 0 (bit-identical replay)")

    (OUT / "state" / f"results_{name}.json").write_text(json.dumps(arms_out, indent=1, default=float) + "\n")
    return arms_out


# %%
# ================================================================================= 7. main
def rnorm_np(Z):
    return Z / np.maximum(np.linalg.norm(Z, axis=1, keepdims=True), 1e-12)


def guard(row, ref):
    """PROTOCOL-style checks against the reference arm on the same corpus."""
    bad = []
    gain = (ref["S"] - row["S"]) / max(ref["S"], 1e-12)
    if ref["class_nn"] - row["class_nn"] > 0.03:
        bad.append(f"class-NN {row['class_nn']:.3f} vs {ref['class_nn']:.3f}")
    if row["ndcg10"] < ref["ndcg10"] * 0.99:
        bad.append(f"nDCG {row['ndcg10']:.3f} vs {ref['ndcg10']:.3f}")
    if row["eff_rank"] < 0.75 * ref["eff_rank"]:
        bad.append(f"rank {row['eff_rank']:.0f} vs {ref['eff_rank']:.0f} "
                   f"= {row['eff_rank'] / ref['eff_rank']:.2f}x")
    return gain, bad


def main():
    if not TORCH_OK:
        print("torch is required — run this cell on a GPU kernel")
        return
    build_encoder()
    print(f"\nmode {MODE} · steps {P['steps']} × batch {P['batch']} = {P['steps'] * P['batch']} sample-passes per arm"
          f" · seeds {list(SEEDS)}" + (" · SUPERVISED contrastive" if USE_LABELS else " · unsupervised contrastive"))
    print(f"selection corpora {list(SEARCH_DS)} · holdout {HOLDOUT_DS}\n")

    all_rows = []
    for name in DATASETS:
        print(f"=== {name} ===")
        try:
            res = run_dataset(name)
        except Exception:
            print(f"  {name} failed:\n{traceback.format_exc()}")
            continue
        for aname, r in res.items():
            all_rows.append(r)

    if not all_rows:
        print("no results")
        return

    # ---- the table ------------------------------------------------------------------------------------
    print("\n" + "=" * 118)
    print(f"{'dataset':9s} {'arm':14s} {'PIP':>8s} {'95% CI':>20s} {'gain':>8s} {'class-NN':>9s} "
          f"{'nDCG@10':>8s} {'r@100':>7s} {'rank':>6s} {'drift':>7s}  status")
    print("=" * 118)
    for name in DATASETS:
        rows = [r for r in all_rows if r["dataset"] == name]
        if not rows:
            continue
        ref = next(r for r in rows if r["arm"] == "base")
        for r in sorted(rows, key=lambda r: r["S"]):
            gain, bad = guard(r, ref)
            status = "reference" if r["arm"] == "base" else ("ok" if not bad else "OUT: " + "; ".join(bad))
            print(f"{name:9s} {r['arm']:14s} {r['S']:8.4f} [{r['S_ci'][0]:>7.4f},{r['S_ci'][1]:>7.4f}] "
                  f"{gain:+8.1%} {r['class_nn']:9.3f} {r['ndcg10']:8.3f} {r['recall100']:7.3f} "
                  f"{r['eff_rank']:6.0f} {r['drift']:7.3f}  {status}")

    # ---- the four questions the CPU campaign says must reproduce -------------------------------------
    print("\nwhat this run has to show (CPU expectations in brackets):")
    for name in DATASETS:
        rows = {r["arm"]: r for r in all_rows if r["dataset"] == name}
        if "base" not in rows:
            continue
        b = rows["base"]
        for arm, expect in (("order", "order beats base: −66.8 %"), ("anneal", "anneal beats base: −63.5 %"),
                            ("adapt", "adapt beats base: −52.0 %"),
                            ("adapt+order", "the method: −89.1 %"),
                            ("masks", "dropout owns ~nothing: ~0 %"),
                            ("both", "control: should fall to the replay floor W, not to zero by luck")):
            if arm in rows:
                print(f"  [{name}] {arm:12s} PIP {rows[arm]['S']:.4f} vs base {b['S']:.4f}  "
                      f"({(b['S'] - rows[arm]['S']) / b['S']:+.1%})   [{expect}]")
        print(f"  [{name}] replay floor W {b['W']:.3e}  →  R = S/W = {b['R']:.3g}   "
              f"(real seed dependence, not numerical noise)")

    # ---- write everything -----------------------------------------------------------------------------
    (OUT / "results_all.json").write_text(json.dumps(
        {"mode": MODE, "model": MODEL_NAME, "use_labels": USE_LABELS, "seeds": list(SEEDS),
         "budget": {"steps": P["steps"], "batch": P["batch"], "sample_passes": P["steps"] * P["batch"]},
         "arms": ARMS, "search_datasets": list(SEARCH_DS), "holdout_dataset": HOLDOUT_DS,
         "fixed_order_seed": FIXED_ORDER_SEED, "neff": [NEFF_START, NEFF_END],
         "temp_const": TEMP_CONST, "temp_ramp": [TEMP_SOFT, TEMP_SHARP], "lr": LR,
         "devices": DEVICES, "rows": all_rows}, indent=1, default=float) + "\n")
    cols = ["dataset", "arm", "S", "S_sd", "S_ci_lo", "S_ci_hi", "drift", "class_nn", "eff_rank",
            "gram_std", "fidelity", "ndcg10", "recall100", "mrr", "W", "R", "temp_mean", "temp_end",
            "secs_per_run"]
    with (OUT / "results_all.csv").open("w") as f:
        f.write(",".join(cols) + "\n")
        for r in all_rows:
            vals = []
            for c in cols:
                if c == "S_ci_lo":
                    vals.append(r["S_ci"][0])
                elif c == "S_ci_hi":
                    vals.append(r["S_ci"][1])
                else:
                    vals.append(r.get(c, ""))
            f.write(",".join(str(v) for v in vals) + "\n")
    print(f"\nwrote {OUT / 'results_all.json'} and {OUT / 'results_all.csv'}")
    print("every per-seed embedding is cached under state/ — rerunning this cell resumes, it does not restart")


if __name__ == "__main__":
    t0 = time.time()
    main()
    print(f"\ntotal {time.time() - t0:.0f}s")
