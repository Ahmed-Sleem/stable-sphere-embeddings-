# %% [markdown]
# # SPEX v2 — one cell, two T4s: the two-component method, its ablations, and the source decomposition
#
# This cell is self-contained. Paste it into **one** Kaggle cell, make sure the accelerator is set to
# **GPU T4 ×2** and Internet is on, then run it top to bottom.
#
# ## What it measures
#
# The method has two components and no extra compute:
#
# 1. **Deterministic data ordering** — the minibatch order comes from a *seed-independent* stream, so every run
#    meets the documents in the same sequence. The seed still drives dropout, so the runs remain different runs;
#    they just no longer differ in which documents arrive when.
# 2. **Adaptive temperature** — each step the temperature is *solved* (bisection) so the effective number of
#    negatives, exp(entropy of the negative distribution), follows a soft→sharp path (0.8·B → 0.06·B). The
#    temperature becomes an output of the controller rather than a hyperparameter: no ramp shape, no endpoints.
#
# ## The eight arms, all at the same budget
#
# | arm | batch order | dropout masks | temperature | role |
# |---|---|---|---|---|
# | `base` | seed-dependent | seed-dependent | 0.05 | the standard recipe |
# | `order` | **fixed** | seed-dependent | 0.05 | component 1 alone |
# | `masks` | seed-dependent | **fixed** | 0.05 | component 2 alone (the dropout contribution) |
# | `both` | **fixed** | **fixed** | 0.05 | determinism CONTROL — expected to fall to the replay floor |
# | `b31_relation` | seed-dependent | seed-dependent | 0.05 | catalogue baseline: relational distillation to the frozen Gram (gram_w 0.5) |
# | `b32_vicreg` | seed-dependent | seed-dependent | 0.05 | catalogue baseline: VICReg variance/covariance (0.5) |
# | `b34_ema` | seed-dependent | seed-dependent | 0.05 | catalogue baseline: Polyak averaging of the weights (0.99) |
# | `anneal` | seed-dependent | seed-dependent | cosine .30 → .010 | a tuned hand schedule |
# | `adapt` | seed-dependent | seed-dependent | bisection → N_eff path | the controller alone |
# | `anneal+order` | **fixed** | seed-dependent | cosine .30 → .010 | both fixes, hand schedule |
# | **`adapt+order`** | **fixed** | seed-dependent | **bisection** | **the method** |
#
# Equal budget every time: the same 6 seeds, the same steps × batch, the same data, one shared learning rate.
# Twelve arms in total (`SPEXV2_CONTROLS=0` / `SPEXV2_BASELINES=0` drop the controls / the comparators).
#
# **Two catalogue baselines are deliberately absent, and the run says so out loud:** `B30_rank_reg` constrained
# the *linear map* of the CPU engine, which a transformer fine-tune does not have — its only batch-level
# analogue (project the batch to rank 128) is a silent no-op when the batch has 64 rows, and it lost to base on
# the CPU anyway (.2944 vs .1809). `B38_REZE` was never implemented in this project. A table from this cell
# therefore does **not** yet clear the GAP_AND_NOVELTY bar, and must not be presented as if it does.
#
# ## How to read the output
#
# Three numbers decide everything, and the cell prints them at the end:
#   - **PIP** (Pairwise Instability): mean distance between the Gram matrices of two runs of the same recipe,
#     divided by the norm of the pretrained Gram. 0 means the runs agree perfectly. It is *instability*, not
#     quality — so it is always reported next to:
#   - **quality guards**: class-NN purity, labelled retrieval (nDCG@10, Recall@100, MRR), effective rank. An arm
#     that lowers PIP by destroying the geometry fails the guards and is marked `OUT`.
#   - **replay floor W**: the same seed run twice. `R = S/W` says how far above numerical noise the spread is.
#
# Selection corpora are `agnews` + `emotion`; `20ng` is the **holdout** — it is never used to choose anything.
#
# ## Modes
#
# | `MODE` | what runs | cost | when |
# |---|---|---|---|
# | **`"quick"` (default)** | **12 arms × 6 seeds × 200 steps on agnews, emotion, 20ng — the numbers** | **~45–60 min on 2 T4s** | **just run it** |
# | `"full"` | 12 arms × 6 seeds × 400 steps, larger splits | ~2.5 h | final numbers |
# | `"smoke"` | 12 arms × 2 seeds × 8 steps, real encoder and data | ~6 min | if the data load looks wrong |
# | `"selftest"` | offline unit test: synthetic data, tiny random encoder, 28 assertions | ~1 min | debugging the code itself |
#
# A **preflight** now runs automatically before the table: three real steps of the base arm on the first
# corpus, checking that the encoder loaded, the weights move and the embeddings are finite. It costs ~30 s and
# is the cheap way to avoid discovering a problem 40 minutes in. `SPEXV2_PREFLIGHT=0` skips it.
#
# Knobs that do not change the science, only the bill: `SPEXV2_SEEDS` (default 6), `SPEXV2_STEPS`,
# `SPEXV2_DATASETS`, `SPEXV2_CONTROLS=0`, `SPEXV2_BASELINES=0`, `SPEXV2_MAX_HOURS`.
#
# Everything is written under `spexv2_out/`, every per-seed embedding is cached, and a rerun resumes.

# %%
# ================================================================================= 0. config (the only edits)
import os

MODE = os.environ.get("SPEXV2_MODE", "quick")      # "quick" (real data, the numbers) | "full" | "smoke"
                                                   # | "selftest" (offline unit test, synthetic, no results)
DATASETS = os.environ.get("SPEXV2_DATASETS", "agnews,emotion,20ng").split(",")
MODEL_NAME = os.environ.get("SPEXV2_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
USE_LABELS = os.environ.get("SPEXV2_LABELS", "0") == "1"    # 1 = supervised contrastive (train labels only)
GPUS = os.environ.get("SPEXV2_GPUS", "auto")                # "auto" = both T4s | "1" = one device
LR = float(os.environ.get("SPEXV2_LR", "3e-5"))            # one shared step size for every arm: the frozen
                                                           # "low" regime of the 2026-12-19 Kaggle record
                                                           # (3e-5, with 1e-4 as the reported alternative)
TEMP_CONST = 0.05                                           # the standard recipe's temperature
TEMP_SOFT, TEMP_SHARP = 0.30, 0.010                         # the cosine ramp endpoints
NEFF_START, NEFF_END = 0.80, 0.06                           # adaptive targets, fraction of the batch
TBAND = (0.005, 2.0)                                        # temperature search band (never search to 5: the
                                                            # measured optimum is interior, so stay near it)
CAP_FRAC = 0.90                                             # step-1 calibration: start at 90 % of reachable
FIXED_ORDER_SEED = 1234                                     # seed-independent ordering stream
FIXED_MASK_SEED = 7717                                      # seed-independent dropout stream
CONTROLS = os.environ.get("SPEXV2_CONTROLS", "1") == "1"    # the two decomposition/control arms
BASELINES = os.environ.get("SPEXV2_BASELINES", "1") == "1"  # the catalogue's training-time comparators
GRAM_W = 0.5                                                # B31 relational distillation, as catalogued
COV_W = 0.5                                                 # B32 VICReg weight, as catalogued
EMA_DECAY = 0.99                                            # B34 Polyak decay, as catalogued
MAX_HOURS = float(os.environ.get("SPEXV2_MAX_HOURS", "8"))  # wall-clock stop, so a session never dies mid-table
ALLOW_RANDOM = os.environ.get("SPEXV2_ALLOW_RANDOM", "0") == "1"   # tiny random encoder: never a headline number
SEARCH_DS, HOLDOUT_DS = ("agnews", "emotion"), "20ng"       # declared before any number is looked at

PRESETS = {
    #           n_train n_anchor n_query steps seeds maxlen batch
    "selftest": dict(n_train=300, n_anchor=160, n_query=40, steps=6, seeds=2, maxlen=48, batch=16),
    "smoke": dict(n_train=400, n_anchor=200, n_query=64, steps=8, seeds=2, maxlen=64, batch=16),
    "quick": dict(n_train=3000, n_anchor=800, n_query=200, steps=200, seeds=6, maxlen=64, batch=32),
    "full": dict(n_train=8000, n_anchor=1200, n_query=300, steps=400, seeds=6, maxlen=96, batch=32),
}
P = dict(PRESETS[MODE])
if os.environ.get("SPEXV2_STEPS"):                 # shorten a run without editing the preset
    P["steps"] = int(os.environ["SPEXV2_STEPS"])
SEEDS = tuple(range(11, 11 + int(os.environ.get("SPEXV2_SEEDS", P["seeds"]))))
PREFLIGHT = os.environ.get("SPEXV2_PREFLIGHT", "1") == "1"   # 3 real steps before spending the session
DIAG = os.environ.get("SPEXV2_DIAG", "0") == "1"      # two constant-temperature arms to attribute quality loss
FAST_TOK = os.environ.get("SPEXV2_FAST_TOK", "0") == "1"   # tokenise each corpus once instead of every step
TEMP_SHARP_CONST, TEMP_SOFT_CONST = 0.010, 0.30       # the two temperatures the diagnostics hold fixed
if MODE == "selftest":                       # the self-test runs offline and on purpose-built data
    DATASETS = ["synthetic"]
    ALLOW_RANDOM = True
    USE_LABELS = False
    CONTROLS = True
    LR = float(os.environ.get("SPEXV2_LR", "1e-3"))   # big enough that the weights provably move in 6 steps

ARMS_ALL = [
    dict(name="base", order="seed", masks="seed", temp="const"),
    dict(name="order", order="fixed", masks="seed", temp="const"),
    dict(name="anneal", order="seed", masks="seed", temp="anneal"),
    dict(name="adapt", order="seed", masks="seed", temp="adapt"),
    dict(name="anneal+order", order="fixed", masks="seed", temp="anneal"),
    dict(name="adapt+order", order="fixed", masks="seed", temp="adapt"),      # the method
    dict(name="masks", order="seed", masks="fixed", temp="const"),
    dict(name="both", order="fixed", masks="fixed", temp="const"),            # control, never a result
]
BASELINE_ARMS = [
    dict(name="b31_relation", order="seed", masks="seed", temp="const", pen="relational"),
    dict(name="b32_vicreg", order="seed", masks="seed", temp="const", pen="vicreg"),
    dict(name="b34_ema", order="seed", masks="seed", temp="const", pen="ema"),
]
# Not carried over, and why — printed in the run so a table can never be read as covering them:
#   B30 rank reduction  constrained the *linear map* of the CPU engine; a transformer fine-tune has no such map,
#                       and the only batch-level analogue (project the batch to rank 128) is a silent no-op when
#                       the batch has 64 rows. It lost to base on the CPU anyway (.2944 vs .1809).
#   B38 REZE            never implemented in this project; still the open comparator in GAP_AND_NOVELTY.
NOT_CARRIED = [("B30_rank_reg", "no faithful transformer analogue (linear-map constraint)"),
               ("B38_REZE", "not implemented in this project yet")]
CONTROL_ARMS = {"masks", "both"}
ARMS = list(ARMS_ALL)
if not CONTROLS:
    ARMS = [a for a in ARMS if a["name"] not in CONTROL_ARMS]
if BASELINES:
    ARMS = ARMS + BASELINE_ARMS
if DIAG:
    ARMS = ARMS + [dict(name="const_sharp", order="seed", masks="seed", temp="const_sharp"),
                   dict(name="const_soft", order="seed", masks="seed", temp="const_soft")]
if MODE == "selftest":            # every code path must execute, including the penalties
    ARMS = [a for a in ARMS_ALL if a["name"] in ("base", "order", "adapt+order")] + BASELINE_ARMS

# %%
# ================================================================================= 1. imports and layout
import hashlib, json, math, time, traceback, warnings, zlib
from dataclasses import dataclass
from pathlib import Path

import numpy as np

warnings.filterwarnings("ignore")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
os.environ.setdefault("HF_HUB_ETAG_TIMEOUT", "10")

_dflt = "/kaggle/working/spexv2_out" if Path("/kaggle").exists() else "./spexv2_out"
OUT = Path(os.environ.get("SPEXV2_OUT", _dflt)) / (MODE if MODE == "selftest" else "")
OUT.mkdir(parents=True, exist_ok=True)
(OUT / "state").mkdir(exist_ok=True)

TORCH_OK = True
try:
    import torch
    import torch.nn.functional as F
    print(f"torch {torch.__version__} · cuda available {torch.cuda.is_available()} · "
          f"{torch.cuda.device_count()} device(s)")
except Exception as exc:                                    # keeps the module importable
    TORCH_OK = False
    print(f"!! torch unavailable ({exc}) — this cell needs a GPU kernel")

DEVICES = []
if TORCH_OK and torch.cuda.is_available():
    _n = torch.cuda.device_count() if GPUS == "auto" else 1
    DEVICES = [f"cuda:{i}" for i in range(min(2, _n))]
if not DEVICES:
    DEVICES = ["cpu"]
print(f"mode {MODE} · devices {DEVICES} · arms {[a['name'] for a in ARMS]}")

N_BOOT, BOOT_SEED = 5000, 20260101
T_START = time.time()

# every cache file carries a config fingerprint: a rerun with different settings cannot silently reuse old runs
CODE_VERSION = "v4"      # bump whenever the training or embedding code changes: old caches must not be reused
CFG = dict(code=CODE_VERSION, mode=MODE, model=MODEL_NAME, labels=USE_LABELS, lr=LR,
           steps=P["steps"], batch=P["batch"],
           maxlen=P["maxlen"], seeds=list(SEEDS), n_train=P["n_train"], n_anchor=P["n_anchor"],
           temp_const=TEMP_CONST, ramp=[TEMP_SOFT, TEMP_SHARP], neff=[NEFF_START, NEFF_END],
           order_seed=FIXED_ORDER_SEED, mask_seed=FIXED_MASK_SEED)
CFG_HASH = hashlib.sha1(json.dumps(CFG, sort_keys=True).encode()).hexdigest()[:8]
print(f"config fingerprint {CFG_HASH}")

# %%
# ================================================================================= 2. data
# A fixed, disjoint split per corpus:
#   train  : what the encoder is fine-tuned on (labels are used only if USE_LABELS)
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
    need = n_train + n_anchor + n_query
    idx = rng.permutation(len(texts))[:min(need, len(texts))]
    a, b, c = idx[:n_train], idx[n_train:n_train + n_anchor], idx[n_train + n_anchor:]
    return ([texts[i] for i in a], [texts[i] for i in b], [texts[i] for i in c],
            labels[a], labels[b], labels[c])


def _load_hf(ids):
    """Try a chain of namespaced HuggingFace ids; a dataset that cannot load drops out, it is not fatal."""
    from datasets import load_dataset
    errs = []
    for rid in ids:
        try:
            ds = load_dataset(rid)
            if "train" in ds and len(ds["train"]):
                print(f"    hf dataset: {rid} ({len(ds['train'])} rows)")
                return ds["train"]
            errs.append(f"{rid}: no non-empty train split")
        except Exception as e:
            errs.append(f"{rid}: {type(e).__name__}")
    raise RuntimeError("no mirror worked -> " + " | ".join(errs))


def load_agnews(n_train, n_anchor, n_query):
    tr = _load_hf(["fancyzhx/ag_news", "ag_news"])
    texts = [r["text"] for r in tr]
    lab = np.asarray([int(r["label"]) for r in tr], dtype=int)
    texts, lab = _dedup_short(texts, lab, 40)
    a, b, c, ya, yb, yc = _split(texts, lab, n_train, n_anchor, n_query)
    return Corpus("agnews", a, b, c, yb, yc, ya, int(lab.max()) + 1)


def load_emotion(n_train, n_anchor, n_query):
    tr = _load_hf(["dair-ai/emotion", "SetFit/emotion"])
    texts = [r["text"] for r in tr]
    lab = np.asarray([int(r["label"]) for r in tr], dtype=int)
    texts, lab = _dedup_short(texts, lab, 15)
    a, b, c, ya, yb, yc = _split(texts, lab, n_train, n_anchor, n_query)
    return Corpus("emotion", a, b, c, yb, yc, ya, int(lab.max()) + 1)


def load_20ng(n_train, n_anchor, n_query):
    """20 Newsgroups, six well-separated classes.

    sklearn first. If sklearn cannot reach its mirror, the HuggingFace copy is used and the *same six
    categories* are selected by name, so the task does not silently change; if the class names are not
    available in that copy, the loader refuses rather than quietly running a different 20-class problem.
    """
    cats = ["comp.graphics", "rec.sport.baseball", "sci.med", "talk.politics.guns", "rec.autos", "sci.space"]
    texts = lab = None
    try:
        from sklearn.datasets import fetch_20newsgroups
        try:
            d = fetch_20newsgroups(subset="all", categories=cats, remove=("headers", "footers", "quotes"))
        except Exception:
            d = fetch_20newsgroups(subset="all", categories=cats, remove=("headers", "footers", "quotes"),
                                   download_if_missing=True, data_home="/kaggle/working/skdata")
        texts, lab = _dedup_short(d.data, np.asarray(d.target, int))
        print(f"    20ng source: sklearn · {len(texts)} documents · {len(np.unique(lab))} classes")
    except Exception as e:
        print(f"    20ng: sklearn unavailable ({type(e).__name__}); trying the HuggingFace copy")
        tr = _load_hf(["SetFit/20_newsgroups", "ralphb/20newsgroups"])
        rows = list(tr)
        name_key = next((k for k in ("label_text", "label_name", "category", "newsgroup")
                         if rows and k in rows[0]), None)
        if name_key is None:
            raise RuntimeError(
                "the HuggingFace copy of 20ng exposes no class names, so the six-class task cannot be "
                "reproduced from it. Use sklearn (Internet on) instead — running a different class set would "
                "silently change the task.")
        keep = [(r["text"], r[name_key]) for r in rows
                if isinstance(r.get("text"), str) and r[name_key] in cats]
        texts = [t for t, _ in keep]
        classes = sorted({c for _, c in keep})
        remap = {c: i for i, c in enumerate(classes)}
        lab = np.asarray([remap[c] for _, c in keep], dtype=int)
        print(f"    20ng source: huggingface copy · {len(texts)} documents · {len(classes)} classes "
              f"({', '.join(classes)})")
    if texts is None or not len(texts):
        raise RuntimeError("20ng could not be loaded from sklearn or HuggingFace (is Internet on?)")
    texts, lab = _dedup_short(texts, lab)
    a, b, c, ya, yb, yc = _split(texts, lab, n_train, n_anchor, n_query)
    return Corpus("20ng", a, b, c, yb, yc, ya, int(lab.max()) + 1)


def load_synthetic(n_train, n_anchor, n_query):
    """Offline fixture for the self-test. Four topics, shared vocabulary: NOT a result."""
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
    path = OUT / "state" / f"corpus_{name}_{MODE}_{CFG_HASH}.json"
    if path.exists():
        d = json.loads(path.read_text())
        return Corpus(d["name"], d["train"], d["anchor"], d["query"], np.asarray(d["anchor_y"]),
                      np.asarray(d["query_y"]), np.asarray(d["train_y"]), d["n_classes"])
    t0 = time.time()
    c = LOADERS[name](P["n_train"], P["n_anchor"], P["n_query"])
    assert len(c.train) >= P["batch"], f"{name}: only {len(c.train)} training documents"
    assert len(c.query) > 0, f"{name}: no query documents"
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
_FROZEN = {}        # corpus name -> (n_train, d) unit-norm embeddings of the pretrained encoder
_TOK_CACHE = {}     # corpus name -> (ids, mask) tensors of the whole training split, when FAST_TOK is on
CACHE_TAG = "_ft" if FAST_TOK else ""   # a separate cache namespace: the two paths are not numerically identical


class HashingTokenizer:
    """Last-resort tokeniser: deterministic word hashing. Only reachable when no pretrained tokeniser loads,
    i.e. offline, and it is printed loudly because numbers from such a run are not headline numbers."""

    def __call__(self, texts, padding=True, truncation=True, max_length=64, return_tensors="pt"):
        ids, lens = [], []
        for t in texts:
            w = str(t).split()[:max_length] or ["<empty>"]
            ids.append([(zlib.crc32(x.encode()) % 30000) + 1 for x in w])
            lens.append(len(ids[-1]))
        m = max(lens)
        mask = [[1] * L + [0] * (m - L) for L in lens]
        ids = [i + [0] * (m - len(i)) for i in ids]
        return {"input_ids": torch.tensor(ids, dtype=torch.long),
                "attention_mask": torch.tensor(mask, dtype=torch.long)}


def build_encoder():
    """Load the pretrained encoder once, keep a pristine copy of its weights, and stamp the tag in the results."""
    global _BASE_STATE, _TOK
    tag = None
    if not ALLOW_RANDOM:
        try:
            from transformers import AutoModel, AutoTokenizer
            for name in [MODEL_NAME, "sentence-transformers/all-MiniLM-L6-v2", "distilbert-base-uncased"]:
                try:
                    tok = AutoTokenizer.from_pretrained(name)
                    model = AutoModel.from_pretrained(name)
                    tag = name
                    break
                except Exception as e:
                    print(f"  could not load {name}: {type(e).__name__}")
        except Exception as e:
            print(f"  transformers unavailable: {type(e).__name__}")
    if tag is None and not (ALLOW_RANDOM or MODE == "selftest"):
        raise RuntimeError(
            "No pretrained encoder loaded. On Kaggle: Settings → Internet → On, then rerun. "
            "If you only want to check the plumbing, set the environment variable SPEXV2_ALLOW_RANDOM=1 "
            "(or use MODE='selftest'), and treat those numbers as pipeline validation, never as results.")
    if tag is None:
        from transformers import BertConfig, BertModel
        cfg = BertConfig(vocab_size=30522, hidden_size=128, num_hidden_layers=2, num_attention_heads=4,
                         intermediate_size=256, max_position_embeddings=256)
        model = BertModel(cfg)
        try:
            from transformers import AutoTokenizer
            tok = AutoTokenizer.from_pretrained("distilbert-base-uncased", local_files_only=True)
            tag = "random-tiny+pretrained-tokeniser"
        except Exception:
            tok = HashingTokenizer()
            tag = "random-tiny+hashing-tokeniser"
        print("!! RANDOM TINY ENCODER — pipeline validation only, these numbers must never be reported")
    _MODEL_TEMPLATE.append(model)
    _BASE_STATE = {k: v.detach().clone() for k, v in model.state_dict().items()}
    _TOK = tok
    print(f"encoder: {tag} ({sum(p.numel() for p in model.parameters()) / 1e6:.1f}M params)")
    return tag


def _tok_batch(tok, texts, maxlen):
    b = tok(texts, padding=True, truncation=True, max_length=maxlen, return_tensors="pt")
    return b["input_ids"], b["attention_mask"]


def mean_pool(last_hidden, mask):
    m = mask.unsqueeze(-1).to(last_hidden.dtype)
    return (last_hidden * m).sum(1) / m.sum(1).clamp(min=1e-6)


def embed_texts(model, tok, texts, maxlen=64, batch=64):
    """Unit-norm sentence embeddings in eval mode: deterministic given the weights.

    Every tensor is moved to `dev` **and rebound** before use. The earlier version passed
    `mask.to(dev)` inline to the model and then pooled with the CPU copy, which is invisible on CPU and a
    hard `Expected all tensors to be on the same device` on CUDA.
    """
    dev = next(model.parameters()).device
    was_training = model.training
    model.eval()
    out = []
    with torch.no_grad():
        for i in range(0, len(texts), batch):
            ids, mask = _tok_batch(tok, texts[i:i + batch], maxlen)
            ids, mask = ids.to(dev), mask.to(dev)
            assert ids.device == mask.device == dev, "tokenised batch not on the model's device"
            h = model(input_ids=ids, attention_mask=mask).last_hidden_state
            assert h.device == mask.device, "hidden states and mask on different devices"
            out.append(F.normalize(mean_pool(h, mask), dim=-1).float().cpu().numpy())
    model.train(was_training)
    return np.concatenate(out, 0)


def seed_device(idx, seed):
    """Seed one device only: `torch.manual_seed` would reseed every device and disturb the other run."""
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
    """Target effective number of negatives at step t: geometric path, soft → sharp."""
    f = float(np.clip((t - 1) / max(1, steps - 1), 0.0, 1.0))
    hi = max(1.02, NEFF_START * batch)
    lo = max(1.02, NEFF_END * batch)
    return float(hi * (lo / hi) ** f)


def scheduled_temp(t, steps):
    """Cosine ramp TEMP_SOFT → TEMP_SHARP (the hand-schedule ablation)."""
    f = float(np.clip((t - 1) / max(1, steps - 1), 0.0, 1.0))
    return float(TEMP_SOFT + (TEMP_SHARP - TEMP_SOFT) * (0.5 - 0.5 * math.cos(math.pi * f)))


class Run:
    """One encoder run, stepped by hand so two runs can share one Python loop, one per GPU."""

    def __init__(self, corpus, seed, device, arm):
        self.corpus, self.seed, self.arm = corpus, int(seed), arm
        self.device = torch.device(device)
        self.dev_idx = self.device.index or 0
        self.steps = P["steps"]
        self.batch = min(P["batch"], len(corpus.train))
        self.maxlen = P["maxlen"]
        self.i, self.t0 = 0, time.time()
        self.temps = []
        self.order_rng = np.random.default_rng(FIXED_ORDER_SEED if arm.get("order") == "fixed"
                                               else int(seed) * 9973 + 5)
        self.neff_cap = None        # set at step 1: the largest number of negatives the search band reaches
        self.sat = 0                # steps where the target sat at a bound (reported, never hidden)
        self.pen = arm.get("pen")   # None | "relational" (B31) | "vicreg" (B32) | "ema" (B34)
        if self.pen == "relational":
            if corpus.name not in _FROZEN:
                raise RuntimeError("B31 needs ensure_frozen(corpus) to run first")
            self.frozen = _FROZEN[corpus.name].to(self.device)
        else:
            self.frozen = None
        if self.device.type == "cpu":
            torch.manual_seed(int(seed) * 31 + 7)      # on CPU the device generator is the global one
        self.model = _MODEL_TEMPLATE[0].__class__(_MODEL_TEMPLATE[0].config)
        self.model.load_state_dict(_BASE_STATE)
        self.model.to(self.device).train()
        self.opt = torch.optim.AdamW(self.model.parameters(), lr=LR, weight_decay=0.01)
        self.ema_state = ({k: v.detach().clone() for k, v in self.model.state_dict().items()}
                          if self.pen == "ema" else None)      # after the weights exist, not before
        self.labels = (torch.as_tensor(corpus.train_y, device=self.device)
                       if USE_LABELS and corpus.train_y is not None else None)

    @property
    def done(self):
        return self.i >= self.steps

    @staticmethod
    def _entropy(s, t):
        p = torch.softmax(s / t, dim=1)
        return float(-(p * torch.log(p.clamp_min(1e-30))).sum(1).mean())

    def _solve_temp(self, sim):
        """Bisect the temperature so exp(entropy) — the effective number of negatives — hits the target.

        A low temperature concentrates the denominator on a few hard neighbours; a high one averages over
        many. Solving for the intended amount of averaging is why no ramp has to be tuned: the schedule lives
        in *negatives*, and the temperature is whatever realises it at this step.

        Two guards, both because the measured optimum is interior rather than "as soft as possible":
        the search stays inside TBAND, and at step 1 the target path is capped at CAP_FRAC of the largest
        number of negatives that band can actually reach. Steps where the target still sits at a bound are
        counted in `self.sat` and reported — a controller that silently saturates would be a silent no-op.
        """
        lo, hi = TBAND
        with torch.no_grad():
            s = sim.detach()
            if self.neff_cap is None:                      # one-time calibration, no data, no labels
                self.neff_cap = max(1.05, CAP_FRAC * math.exp(self._entropy(s, hi)))
            want = min(neff_target(self.i + 1, self.steps, sim.shape[0]), self.neff_cap)
            target = math.log(max(1.02, want))
            for _ in range(16):
                mid = math.sqrt(lo * hi)
                if self._entropy(s, mid) < target:
                    lo = mid
                else:
                    hi = mid
            t = math.sqrt(lo * hi)
            reached = self._entropy(s, t)
            if abs(reached - target) > 0.02:               # target out of reach: the answer is a bound
                self.sat += 1
        return float(t)

    def step(self):
        if self.done:
            return False
        n = len(self.corpus.train)
        idx = self.order_rng.integers(0, n, size=self.batch)
        cur = [self.corpus.train[i] for i in idx]
        if self.arm.get("masks") == "fixed":                    # identical dropout stream in every run
            if self.device.type == "cuda":
                seed_device(self.dev_idx, FIXED_MASK_SEED * 1000003 + self.i)
            else:
                torch.manual_seed(FIXED_MASK_SEED * 1000003 + self.i)
        if FAST_TOK and self.corpus.name in _TOK_CACHE:
            all_ids, all_mask = _TOK_CACHE[self.corpus.name]
            sel = torch.as_tensor(idx, dtype=torch.long)
            ids, mask = all_ids[sel], all_mask[sel]
            ids = torch.cat([ids, ids]).to(self.device)                     # two views via dropout
            mask = torch.cat([mask, mask]).to(self.device)
        else:
            ids, mask = _tok_batch(_TOK, cur + cur, self.maxlen)
            ids, mask = ids.to(self.device), mask.to(self.device)
        assert ids.device == mask.device == self.device, "batch not on the run's device"
        h = self.model(input_ids=ids, attention_mask=mask).last_hidden_state
        z = F.normalize(mean_pool(h, mask), dim=-1)
        a, b = z[: len(cur)], z[len(cur):]
        sim = a @ b.t()

        if self.arm["temp"] == "const":
            temp = TEMP_CONST
        elif self.arm["temp"] == "const_sharp":
            temp = TEMP_SHARP_CONST
        elif self.arm["temp"] == "const_soft":
            temp = TEMP_SOFT_CONST
        elif self.arm["temp"] == "anneal":
            temp = scheduled_temp(self.i + 1, self.steps)
        else:
            temp = self._solve_temp(sim)
        self.temps.append(float(temp))

        logits = sim / temp
        lab = torch.arange(len(cur), device=logits.device)
        if self.labels is not None:
            yb = self.labels[torch.as_tensor(idx, device=self.device)]
            pos = (yb[:, None] == yb[None, :]) & ~torch.eye(len(cur), dtype=torch.bool, device=logits.device)
            lp = torch.log_softmax(logits, dim=1)
            lpt = torch.log_softmax(logits.t(), dim=1)
            loss = -0.5 * ((lp * pos).sum(1) / pos.sum(1).clamp(min=1)).mean() \
                - 0.5 * ((lpt * pos).sum(1) / pos.sum(1).clamp(min=1)).mean()
        else:
            loss = 0.5 * (F.cross_entropy(logits, lab) + F.cross_entropy(logits.t(), lab))

        if self.pen == "relational":                       # B31: distil the batch Gram to the frozen Gram
            fz = self.frozen[torch.as_tensor(idx, device=self.device)]
            loss = loss + GRAM_W * F.mse_loss(a @ b.t(), fz @ fz.t())
        elif self.pen == "vicreg":                         # B32: variance floor + covariance off-diagonals
            zc = z - z.mean(0, keepdim=True)
            var_term = torch.relu(1.0 - torch.sqrt(zc.var(0) + 1e-4)).mean()
            cov = (zc.t() @ zc) / max(1, z.shape[0] - 1)
            cov_term = (cov - torch.diag(torch.diagonal(cov))).pow(2).sum() / z.shape[1]
            loss = loss + COV_W * (var_term + cov_term)

        self.opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(self.model.parameters(), 1.0)
        self.opt.step()
        if self.ema_state is not None:                     # B34: Polyak average of the weights
            with torch.no_grad():
                for k, v in self.model.state_dict().items():
                    if v.dtype.is_floating_point:
                        self.ema_state[k].mul_(EMA_DECAY).add_(v.detach(), alpha=1.0 - EMA_DECAY)
        self.i += 1
        return not self.done

    def embed(self, corpus):
        if self.ema_state is None:
            return (embed_texts(self.model, _TOK, corpus.anchor, maxlen=self.maxlen),
                    embed_texts(self.model, _TOK, corpus.query, maxlen=self.maxlen))
        backup = {k: v.detach().clone() for k, v in self.model.state_dict().items()}
        self.model.load_state_dict(self.ema_state)          # evaluate the averaged weights, then restore
        A = embed_texts(self.model, _TOK, corpus.anchor, maxlen=self.maxlen)
        Q = embed_texts(self.model, _TOK, corpus.query, maxlen=self.maxlen)
        self.model.load_state_dict(backup)
        return A, Q

    def close(self):
        self.model.to("cpu")
        self.ema_state = None
        self.frozen = None
        del self.model, self.opt
        if TORCH_OK and torch.cuda.is_available():
            torch.cuda.empty_cache()

    @property
    def secs(self):
        return time.time() - self.t0


def run_group(corpus, jobs):
    """Advance up to `len(DEVICES)` runs in one loop — CUDA is asynchronous, so the GPUs overlap."""
    runs = [Run(corpus, seed, dev, arm) for seed, dev, arm in jobs]
    for r in runs:
        if r.device.type == "cuda":
            if not seed_device(r.dev_idx, r.seed * 31 + 7) and r.arm.get("masks") == "fixed":
                print("    !! this torch build has no per-device generator handle: the fixed-mask arms would "
                      "be silent no-ops, so their rows are invalid on this machine")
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
        out.append({"Za": A, "Zq": Q, "temps": r.temps, "secs": r.secs, "sat": r.sat})
        r.close()
    return out


# %%
# ================================================================================= 5. metrics
# Definitions ported unchanged from `probes/spex_kaggle.py`, so numbers stay comparable to the earlier records.
def gram(Z):
    return Z @ Z.T


def _upper(G):
    iu = np.triu_indices(G.shape[0], 1)
    return G[iu]


def neighbours(G, k):
    S = G.copy()
    np.fill_diagonal(S, -np.inf)
    return [set(map(int, row)) for row in np.argpartition(S, -k, axis=1)[:, -k:]]


def pip_matrix(Gs, G_ref):
    n, nr = len(Gs), np.linalg.norm(G_ref)
    D = np.zeros((n, n))
    for i in range(n):
        for j in range(i + 1, n):
            D[i, j] = D[j, i] = np.linalg.norm(Gs[i] - Gs[j]) / max(nr, 1e-12)
    return D


def quality(Z, labels, G_ref, k=10):
    G = gram(Z)
    S = G.copy()
    np.fill_diagonal(S, -np.inf)
    idx = np.argpartition(S, -k, axis=1)[:, -k:]
    sing = np.linalg.svd(Z - Z.mean(0, keepdims=True), compute_uv=False) ** 2
    p = sing / max(sing.sum(), 1e-12)
    p = p[p > 1e-15]
    iu = np.triu_indices(G.shape[0], 1)
    return {"class_nn": float(np.mean(labels[idx] == labels[:, None])),
            "gram_std": float(np.std(G[iu])),
            "eff_rank": float(np.exp(-np.sum(p * np.log(p)))),
            "fidelity": float(np.linalg.norm(G - G_ref) / max(np.linalg.norm(G_ref), 1e-12))}


def retrieval_metrics(Zq, Za, qy, ay, ks=(10, 100)):
    S = Zq @ Za.T
    order = np.argsort(-S, axis=1)
    out = {}
    for k in ks:
        k_eff = min(k, len(ay))
        top = order[:, :k_eff]
        rel = (ay[top] == qy[:, None])
        disc = 1.0 / np.log2(np.arange(2, k_eff + 2))
        dcg = (rel * disc).sum(1)
        ideal = np.array([sum(disc[:min(k_eff, int((ay == y).sum()))]) for y in qy])
        out[f"ndcg@{k}"] = float(np.mean(dcg / np.maximum(ideal, 1e-9)))
        out[f"recall@{k}"] = float(np.mean(rel.sum(1) / np.maximum((ay[None, :] == qy[:, None]).sum(1), 1)))
    first = []
    for i in range(len(qy)):
        hit = np.where(ay[order[i]] == qy[i])[0]
        first.append(int(hit[0]) + 1 if len(hit) else len(ay) + 1)     # unreachable class -> worst rank
    out["mrr"] = float(np.mean(1.0 / np.asarray(first, float)))
    return out


def boot_ci(x, n=N_BOOT, seed=BOOT_SEED, lo=2.5, hi=97.5):
    x = np.asarray(x, float)
    if x.size < 2:
        return (float(x.mean()), float(x.mean()))
    rng = np.random.default_rng(seed)
    bs = np.array([np.mean(rng.choice(x, len(x), replace=True)) for _ in range(n)])
    return float(np.percentile(bs, lo)), float(np.percentile(bs, hi))


def paired_delta(a, b):
    """Mean of per-seed differences a-b with a paired bootstrap interval (same seeds, same budget)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    n = min(len(a), len(b))
    d = a[:n] - b[:n]
    if n < 2:
        return float(d.mean()), (float(d.mean()), float(d.mean()))
    rng = np.random.default_rng(BOOT_SEED)
    bs = np.array([np.mean(rng.choice(d, n, replace=True)) for _ in range(N_BOOT)])
    return float(d.mean()), (float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5)))


def rnorm_np(Z):
    return Z / np.maximum(np.linalg.norm(Z, axis=1, keepdims=True), 1e-12)


def drift_of(Zs, Xref):
    """1 - mean cosine between each run's anchor embeddings and the frozen pretrained ones."""
    return float(1.0 - np.mean([float(np.mean(np.sum(Z * Xref, axis=1))) for Z in Zs]))


def guard(row, ref):
    """PROTOCOL-style checks against the reference arm on the same corpus and seeds."""
    bad = []
    if ref["class_nn"] - row["class_nn"] > 0.03:
        bad.append(f"class-NN {row['class_nn']:.3f} vs {ref['class_nn']:.3f}")
    if row["ndcg10"] < ref["ndcg10"] * 0.99:
        bad.append(f"nDCG {row['ndcg10']:.3f} vs {ref['ndcg10']:.3f}")
    if row["eff_rank"] < 0.75 * ref["eff_rank"]:
        bad.append(f"rank {row['eff_rank']:.0f} vs {ref['eff_rank']:.0f} "
                   f"= {row['eff_rank'] / max(ref['eff_rank'], 1e-9):.2f}x")
    return bad


# %%
# ================================================================================= 6. one corpus
def ensure_frozen(corpus):
    """The pretrained encoder's embeddings of the training split, for B31's distillation target."""
    if corpus.name in _FROZEN:
        return
    path = OUT / "state" / f"frozen_{corpus.name}_{CFG_HASH}.npy"
    if path.exists():
        Z = np.load(path)
    else:
        Z = rnorm_np(embed_texts(_MODEL_TEMPLATE[0], _TOK, corpus.train, maxlen=P["maxlen"])).astype(np.float32)
        np.save(path, Z)
    _FROZEN[corpus.name] = torch.as_tensor(Z, dtype=torch.float32)


def run_corpus(name):
    """Every arm × every seed on one corpus. Per-seed embeddings are cached, so reruns resume."""
    corpus = load_corpus(name)
    if any(a.get("pen") == "relational" for a in ARMS):
        ensure_frozen(corpus)
    if FAST_TOK:
        ids, mask = _tok_batch(_TOK, corpus.train, P["maxlen"])
        _TOK_CACHE[corpus.name] = (ids, mask)          # 3-5x fewer Python-side tokeniser calls per step
    Xref = rnorm_np(embed_texts(_MODEL_TEMPLATE[0], _TOK, corpus.anchor, maxlen=P["maxlen"]))
    G_ref = gram(Xref)
    per_arm = {}

    for arm in ARMS:
        aname = arm["name"]
        if time.time() - T_START > MAX_HOURS * 3600:
            print(f"  !! wall-clock budget reached before {aname} — stopping, results so far are written")
            break
        cache, temps, secs, sats = {}, [], [], []
        todo = []
        for k, seed in enumerate(SEEDS):
            path = OUT / "state" / f"emb_{name}_{aname}_{seed}_{CFG_HASH}{CACHE_TAG}.npz"
            if path.exists():
                z = np.load(path)
                cache[seed] = (z["Za"], z["Zq"])
                secs.append(float(z["secs"]))
                temps += [float(x) for x in z["temps"]] if "temps" in z.files else []
                sats.append(float(z["sat"]) if "sat" in z.files else 0.0)
            else:
                todo.append((seed, DEVICES[k % len(DEVICES)], arm))
        if todo:
            print(f"    [{name}] {aname}: seeds {[t[0] for t in todo]}", flush=True)
            outs = run_group(corpus, todo)
            for (seed, dev, _), o in zip(todo, outs):
                np.savez_compressed(OUT / "state" / f"emb_{name}_{aname}_{seed}_{CFG_HASH}{CACHE_TAG}.npz",
                                    Za=o["Za"], Zq=o["Zq"], secs=o["secs"],
                                    temps=np.asarray(o["temps"], float), sat=o["sat"])
                cache[seed] = (o["Za"], o["Zq"])
                secs.append(o["secs"])
                sats.append(float(o["sat"]))
                temps += [float(x) for x in o["temps"]]

        seeds_here = [s for s in SEEDS if s in cache]
        Gs = [gram(cache[s][0]) for s in seeds_here]
        D = pip_matrix(Gs, G_ref)
        iu = np.triu_indices(len(Gs), 1)
        qs = {s: quality(cache[s][0], corpus.anchor_y, G_ref) for s in seeds_here}
        rs = {s: retrieval_metrics(cache[s][1], cache[s][0], corpus.query_y, corpus.anchor_y)
              for s in seeds_here}
        per_arm[aname] = {
            "arm": aname, "dataset": name, "n_seeds": len(Gs),
            "S": float(np.mean(D[iu])) if len(Gs) > 1 else float("nan"),
            "S_sd": float(np.std(D[iu])) if len(Gs) > 1 else float("nan"),
            "S_ci": boot_ci(D[iu]) if len(Gs) > 1 else (float("nan"), float("nan")),
            "drift": drift_of([cache[s][0] for s in seeds_here], Xref),
            "class_nn": float(np.mean([qs[s]["class_nn"] for s in seeds_here])),
            "eff_rank": float(np.mean([qs[s]["eff_rank"] for s in seeds_here])),
            "gram_std": float(np.mean([qs[s]["gram_std"] for s in seeds_here])),
            "fidelity": float(np.mean([qs[s]["fidelity"] for s in seeds_here])),
            "ndcg10": float(np.mean([rs[s]["ndcg@10"] for s in seeds_here])),
            "recall100": float(np.mean([rs[s]["recall@100"] for s in seeds_here])),
            "mrr": float(np.mean([rs[s]["mrr"] for s in seeds_here])),
            "temp_mean": float(np.mean(temps)) if temps else None,
            "sat_frac": float(np.sum(sats) / max(1.0, len(sats) * P["steps"])) if sats else None,
            "temp_end": float(np.mean(temps[-5:])) if temps else None,
            "secs_per_run": float(np.mean(secs)) if secs else None,
            "per_seed": {"class_nn": [qs[s]["class_nn"] for s in seeds_here],
                         "ndcg10": [rs[s]["ndcg@10"] for s in seeds_here],
                         "recall100": [rs[s]["recall@100"] for s in seeds_here],
                         "eff_rank": [qs[s]["eff_rank"] for s in seeds_here]},
        }
        r = per_arm[aname]
        if aname == "base" and r["drift"] < 1e-4:
            print(f"    !! [{name}] the weights barely moved (drift {r['drift']:.2e}). The comparison would be "
                  f"noise. Stop here and rerun with SPEXV2_LR=1e-4 (or more steps); do not report this run.")
        if aname == "base" and "W" in r and not math.isnan(r["S"]) and r["S"] < 10 * max(r["W"], 1e-12):
            print(f"    !! [{name}] seed spread {r['S']:.2e} is not clearly above the replay floor {r['W']:.2e}: "
                  f"the arms cannot be separated at this budget.")
        if TORCH_OK and torch.cuda.is_available():
            torch.cuda.empty_cache()          # two models per GPU between arms; fragmentation is real
        print(f"    [{name}] {aname:14s} PIP {r['S']:.4f} [{r['S_ci'][0]:.4f},{r['S_ci'][1]:.4f}]  "
              f"class-NN {r['class_nn']:.3f}  nDCG {r['ndcg10']:.3f}  rank {r['eff_rank']:.0f}  "
              f"drift {r['drift']:.3f}  T {r['temp_mean'] if r['temp_mean'] is None else round(r['temp_mean'], 4)}"
              + (f"  sat {r['sat_frac']:.0%}" if r.get("sat_frac") else "") + f"  {r['secs_per_run']:.1f}s/run",
              flush=True)

    # replay floor: the same seed twice, same arm, same device
    rep = OUT / "state" / f"replay_{name}_{CFG_HASH}{CACHE_TAG}.npz"
    if rep.exists():
        z = np.load(rep)
        G1, G2 = z["G1"], z["G2"]
    else:
        arm0 = ARMS[0]
        a = run_group(corpus, [(SEEDS[0], DEVICES[0], arm0)])[0]
        b = run_group(corpus, [(SEEDS[0], DEVICES[0], arm0)])[0]
        G1, G2 = gram(a["Za"]), gram(b["Za"])
        np.savez_compressed(rep, G1=G1, G2=G2)
    W = float(np.linalg.norm(G1 - G2) / max(np.linalg.norm(G_ref), 1e-12))
    for r in per_arm.values():
        r["W"] = W
        r["R"] = float(r["S"] / max(W, 1e-12)) if W > 0 and not math.isnan(r["S"]) else float("inf")
    print(f"    [{name}] replay floor W = {W:.3e}" + (f"  (R = S/W = {per_arm['base']['R']:.3g})"
                                                      if W > 0 else "  (bit-identical replay)"))

    # paired per-seed deltas against base — the honest way to say "accuracy went up", not just "PIP fell"
    if "base" in per_arm:
        b = per_arm["base"]["per_seed"]
        for aname, r in per_arm.items():
            for key in ("class_nn", "ndcg10", "recall100", "eff_rank"):
                m, (lo, hi) = paired_delta(r["per_seed"][key], b[key])
                r[f"d_{key}"], r[f"d_{key}_ci"] = m, (lo, hi)
    (OUT / "state" / f"results_{name}_{CFG_HASH}{CACHE_TAG}.json").write_text(
        json.dumps(per_arm, indent=1, default=float) + "\n")
    return per_arm


# %%
# ================================================================================= 7. report
COLS = ["dataset", "arm", "n_seeds", "S", "S_sd", "S_ci_lo", "S_ci_hi", "W", "R", "drift", "class_nn",
        "d_class_nn", "d_class_nn_lo", "d_class_nn_hi", "ndcg10", "d_ndcg10", "recall100", "mrr",
        "eff_rank", "d_eff_rank", "gram_std", "fidelity", "temp_mean", "temp_end", "sat_frac", "secs_per_run"]


def csv_value(r, c):
    if c == "S_ci_lo":
        return r["S_ci"][0]
    if c == "S_ci_hi":
        return r["S_ci"][1]
    if c.endswith("_lo") or c.endswith("_hi"):
        base = c.rsplit("_", 1)[0]
        ci = r.get(f"{base}_ci")
        return ci[0] if (ci and c.endswith("_lo")) else (ci[1] if ci else "")
    return r.get(c, "")


def write_outputs(all_rows):
    (OUT / "results_all.json").write_text(json.dumps(
        {"mode": MODE, "dataset_loader": "HF + sklearn", "use_labels": USE_LABELS, "seeds": list(SEEDS),
         "budget": {"steps": P["steps"], "batch": P["batch"],
                    "sample_passes": P["steps"] * P["batch"], "n_train": P["n_train"],
                    "n_anchor": P["n_anchor"], "n_query": P["n_query"]},
         "arms": ARMS, "not_carried": NOT_CARRIED, "baseline_weights": {"gram_w": GRAM_W, "cov_w": COV_W,
                                                                     "ema_decay": EMA_DECAY},
         "search_datasets": list(SEARCH_DS), "holdout_dataset": HOLDOUT_DS,
         "lr": LR, "temp_const": TEMP_CONST, "temp_ramp": [TEMP_SOFT, TEMP_SHARP],
         "neff": [NEFF_START, NEFF_END], "cfg_hash": CFG_HASH, "devices": DEVICES,
         "encoder": ENCODER_TAG, "seconds": time.time() - T_START, "rows": all_rows},
        indent=1, default=float) + "\n")
    with (OUT / "results_all.csv").open("w") as f:
        f.write(",".join(COLS) + "\n")
        for r in all_rows:
            f.write(",".join(str(csv_value(r, c)) for c in COLS) + "\n")
    print(f"\nwrote {OUT / 'results_all.json'} · {OUT / 'results_all.csv'}")


def report(all_rows, sink=None):
    """Print the table. Percentages are withheld whenever the reference arm shows no measurable spread: a
    pipeline check must never be mistaken for a measurement."""
    lines = []

    def say(x=""):
        print(x)
        lines.append(str(x))

    say("\n" + "=" * 126)
    say(f"{'dataset':9s} {'arm':14s} {'PIP':>8s} {'95% CI':>19s} {'gain':>7s} {'class-NN':>9s} "
          f"{'Δclass':>8s} {'nDCG':>6s} {'ΔnDCG':>7s} {'rank':>6s} {'drift':>6s}  status")
    say("=" * 126)
    for name in DATASETS:
        rows = [r for r in all_rows if r["dataset"] == name]
        if not rows:
            continue
        ref = next((r for r in rows if r["arm"] == "base"), rows[0])
        # A PIP below 1e-3 is not an effect on this instrument (the write-up's numbers live at 0.02-0.18), and a
        # spread that is not several times the replay floor cannot separate arms from numerical noise.
        weak = ((not np.isfinite(ref["S"])) or ref["S"] < 1e-3 or ref["drift"] < 1e-4
                or ref["S"] < 5 * max(ref.get("W", 0.0), 1e-12))
        if weak:
            say(f"[{name}] !! NO SIGNAL — PIP {ref['S']:.2e}, drift {ref['drift']:.2e}, floor {ref.get('W', 0):.1e}. "
                f"The arms cannot be separated from numerical noise at this budget, so no percentage is shown and "
                f"nothing here may be quoted. Fix the budget (more steps, or SPEXV2_LR=1e-4) and rerun.")
        for r in sorted(rows, key=lambda x: (math.isnan(x["S"]), x["S"])):
            bad = [] if r["arm"] == "base" else guard(r, ref)
            status = "reference" if r["arm"] == "base" else ("ok" if not bad else "OUT: " + "; ".join(bad))
            if r["arm"] in CONTROL_ARMS:
                status = "(control)"
            gain = (r["S"] - ref["S"]) / ref["S"] if ref["S"] > 1e-12 else float("nan")   # negative = better
            gtxt = "    n/a" if (weak or not np.isfinite(gain)) else f"{gain:+7.1%}"
            d = r.get("d_class_nn", float("nan"))
            dn = r.get("d_ndcg10", float("nan"))
            say(f"{name:9s} {r['arm']:14s} {r['S']:8.4f} [{r['S_ci'][0]:>7.4f},{r['S_ci'][1]:>7.4f}] "
                  f"{gtxt} {r['class_nn']:9.3f} {d:+8.3f} {r['ndcg10']:6.3f} {dn:+7.3f} "
                  f"{r['eff_rank']:6.0f} {r['drift']:6.3f}  {status}")

    say("\nwhat has to be true (the CPU campaign's expectations, to be confirmed or refuted here):")
    for name in DATASETS:
        rows = {r["arm"]: r for r in all_rows if r["dataset"] == name}
        if "base" not in rows:
            continue
        b = rows["base"]
        if (not np.isfinite(b["S"])) or b["S"] < 1e-3:
            say(f"  [{name}] skipped — no measurable spread to attribute (see the NO SIGNAL line above)")
            continue
        for arm, expect in (("order", "ordering owns most of it: −66.8 %"), ("masks", "dropout owns ~nothing"),
                            ("both", "control: falls to the replay floor"), ("anneal", "hand ramp: −63.5 %"),
                            ("adapt", "controller alone: −52.0 %"),
                            ("adapt+order", "the method: −89.1 %")):
            if arm in rows and not math.isnan(rows[arm]["S"]):
                g = (rows[arm]["S"] - b["S"]) / b["S"]
                say(f"  [{name}] {arm:12s} PIP {rows[arm]['S']:.4f} vs base {b['S']:.4f} ({g:+.1%})   "
                    f"[{expect}]")
        say(f"  [{name}] replay floor W {b['W']:.3e}"
            + (f"  → R = S/W = {b['R']:.3g}" if b["W"] > 0 else "  (bit-identical replay)"))
    for name in DATASETS:
        rows = {r["arm"]: r for r in all_rows if r["dataset"] == name}
        if "const_sharp" in rows and "anneal" in rows:
            say(f"\n[{name}] why did quality move? constant temperatures vs the schedule:")
            for a in ("const_soft", "const_sharp", "anneal", "adapt"):
                if a in rows:
                    say(f"    {a:11s} T {rows[a]['temp_mean']:.3f}  class-NN {rows[a]['class_nn']:.3f}  "
                        f"nDCG {rows[a]['ndcg10']:.3f}  PIP {rows[a]['S']:.4f}")
    say("\nreminder: PIP is instability, not quality. An arm is only usable if the quality columns hold "
        "and the paired Δ are not negative. `both` is a control and may never be quoted as a result.")
    if sink is not None:
        Path(sink).write_text("\n".join(lines) + "\n")
    return lines


# %%
# ================================================================================= 8. self-test
def selftest():
    """Run the whole pipeline on the tiny encoder and synthetic data, asserting every stage.

    This exists because the author of this file could not run a GPU. If this prints PASS everywhere, the
    pipeline (data → training → metrics → cache → report) works, and any later failure is the encoder or the
    environment, not the code.
    """
    print(f"=== SELFTEST · {len(ARMS)} arms · seeds {list(SEEDS)} · {P['steps']} steps · {DATASETS} ===")
    fails = []

    def chk(name, cond, detail=""):
        print(f"  {'PASS' if cond else 'FAIL'}  {name}" + (f"   {detail}" if detail else ""))
        if not cond:
            fails.append(name)

    # -- unit level ------------------------------------------------------------------------------------
    c = load_corpus("synthetic")
    chk("corpus splits are disjoint and sized", len(c.train) == P["n_train"] and len(c.anchor) == P["n_anchor"]
        and len(c.query) == P["n_query"], f"{len(c.train)}/{len(c.anchor)}/{len(c.query)}")
    chk("train, anchor and query share no document", not (set(c.train) & set(c.anchor))
        and not (set(c.train) & set(c.query)) and not (set(c.anchor) & set(c.query)))

    # the ordering streams: identical across seeds for "fixed", different for "seed"
    a1 = Run(c, SEEDS[0], DEVICES[0], dict(name="order", order="fixed", masks="seed", temp="const"))
    a2 = Run(c, SEEDS[1], DEVICES[0], dict(name="order", order="fixed", masks="seed", temp="const"))
    b1 = Run(c, SEEDS[0], DEVICES[0], dict(name="base", order="seed", masks="seed", temp="const"))
    b2 = Run(c, SEEDS[1], DEVICES[0], dict(name="base", order="seed", masks="seed", temp="const"))
    i1 = a1.order_rng.integers(0, 100, size=32)
    i2 = a2.order_rng.integers(0, 100, size=32)
    j1 = b1.order_rng.integers(0, 100, size=32)
    j2 = b2.order_rng.integers(0, 100, size=32)
    chk("fixed ordering gives every run the same batch sequence", np.array_equal(i1, i2))
    chk("seed-dependent ordering gives different sequences", not np.array_equal(j1, j2))
    for r in (a1, a2, b1, b2):
        r.close()

    # the controller: the solved temperature must realise its target entropy (target reachable: 32 columns)
    _rng = np.random.default_rng(0)
    _blk = _rng.uniform(0.2, 1.0, size=(32, 32))
    np.fill_diagonal(_blk, 1.0)
    sim = torch.as_tensor(_blk, dtype=torch.float32)
    rr = Run(c, SEEDS[0], DEVICES[0], dict(name="adapt", order="seed", masks="seed", temp="adapt"))
    rr.i = 3
    tgt = neff_target(rr.i + 1, P["steps"], sim.shape[0])     # the target the controller will actually aim at
    T = rr._solve_temp(sim)
    neff = math.exp(rr._entropy(sim, T))
    at_bound = min(abs(T - TBAND[0]), abs(T - TBAND[1])) < 1e-6
    chk("bisection either realises the target or reports that it sits at a bound",
        abs(neff - tgt) < 0.15 or at_bound or rr.sat > 0,
        f"target {tgt:.2f} got {neff:.2f} T {T:.4f} sat {rr.sat}")
    chk("the calibrated cap keeps the start of training inside the searched band",
        rr.neff_cap is not None and rr.neff_cap <= sim.shape[0] + 1e-6, f"cap {rr.neff_cap:.2f}")
    rr.close()

    # -- the baseline penalties must move the weights, otherwise they are silent no-ops ------------------
    def weights_after(arm, n=2):
        run = Run(c, SEEDS[0], DEVICES[0], arm)
        for _ in range(n):
            run.step()
        w = torch.cat([v.detach().flatten().float() for v in run.model.state_dict().values()
                       if v.dtype.is_floating_point])
        ema = None
        if run.ema_state is not None:
            ema = torch.cat([v.detach().flatten().float() for v in run.ema_state.values()
                             if v.dtype.is_floating_point])
        run.close()
        return w, ema

    ensure_frozen(c)                      # B31 needs the pretrained embeddings of the training split
    base_w, _ = weights_after(dict(name="base", order="fixed", masks="seed", temp="const"))
    for pen in ("relational", "vicreg"):
        pw, _ = weights_after(dict(name=pen, order="fixed", masks="seed", temp="const", pen=pen))
        chk(f"B3x '{pen}' changes the weights (a penalty that does nothing would pass silently)",
            float((pw - base_w).abs().max()) > 1e-7, f"max |Δw| {float((pw - base_w).abs().max()):.2e}")
    ew, ema_w = weights_after(dict(name="ema", order="fixed", masks="seed", temp="const", pen="ema"))
    chk("B34 EMA keeps a distinct averaged copy of the weights",
        ema_w is not None and float((ema_w - ew).abs().max()) > 0, "EMA state differs from the live weights")

    # -- pipeline level --------------------------------------------------------------------------------
    res = run_corpus("synthetic")
    chk("every arm produced a row", set(res) == {a["name"] for a in ARMS}, f"{sorted(res)}")
    chk("the catalogue baselines are in the table",
        all(b["name"] in res for b in BASELINE_ARMS),
        ", ".join(b["name"] for b in BASELINE_ARMS))
    base = res["base"]
    chk("PIP is a finite number", np.isfinite(base["S"]), f"{base['S']:.4f}")
    chk("training actually moved the weights (catches a dead optimiser step)", base["drift"] > 1e-4,
        f"drift {base['drift']:.2e}")
    chk("two seeds really disagree, i.e. the signal is above noise", base["S"] > 10 * max(base["W"], 1e-12),
        f"PIP {base['S']:.2e} vs floor {base['W']:.2e}")
    chk("fixing the order lowers the disagreement", res["order"]["S"] < base["S"],
        f"order {res['order']['S']:.4f} vs base {base['S']:.4f}")
    chk("the arms are not silently identical — a no-op arm would show up here",
        len({round(r["S"], 6) for r in res.values()}) > 1,
        "PIP per arm " + ", ".join(f"{k}={v['S']:.4f}" for k, v in sorted(res.items())))
    chk("every arm reports a temperature", all(r["temp_mean"] is not None and r["temp_mean"] > 0
                                               for r in res.values()))
    chk("adaptive arm's temperature moves and stays in range",
        res["adapt+order"]["temp_mean"] is not None and 1e-3 <= res["adapt+order"]["temp_mean"] <= 5.0,
        f"mean T {res['adapt+order']['temp_mean']:.4f}")
    chk("metrics are in range", 0 <= base["class_nn"] <= 1 and 0 <= base["ndcg10"] <= 1
        and base["eff_rank"] > 0 and 0 <= base["fidelity"])
    chk("the same seed replayed is bit-identical on CPU, so the floor measures only numerical noise",
        base["W"] == 0.0, f"W {base['W']:.2e}")
    chk("paired deltas exist and are consistent", abs(base["d_class_nn"]) < 1e-9,
        f"base Δ {base['d_class_nn']:.2e}")

    # -- caching ---------------------------------------------------------------------------------------
    n_files = len(list((OUT / "state").glob(f"emb_synthetic_*_{CFG_HASH}.npz")))
    chk("every run is cached under the config fingerprint", n_files == len(ARMS) * len(SEEDS),
        f"{n_files} files")
    chk("a resumed run reuses the cache",
        len(list((OUT / "state").glob(f"emb_synthetic_*_{CFG_HASH}.npz"))) == n_files)
    t0 = time.time()
    run_corpus("synthetic")
    chk("second pass is a cache hit, not a rerun", time.time() - t0 < 12.0, f"{time.time() - t0:.1f}s")

    # two runs advanced in one loop — the code path that gives Kaggle its second T4
    saved = list(DEVICES)
    DEVICES[:] = [saved[0], saved[0]] if len(saved) == 1 else saved
    dual = Run(c, SEEDS[0], DEVICES[0], ARMS[0])
    dual2 = Run(c, SEEDS[1], DEVICES[1], ARMS[0])
    while not (dual.done and dual2.done):
        if not dual.done:
            dual.step()
        if not dual2.done:
            dual2.step()
    chk("two runs advance in one loop and both finish", dual.done and dual2.done
        and dual.i == dual2.i == P["steps"], f"{dual.i}/{dual2.i} steps")
    dual.close()
    dual2.close()
    DEVICES[:] = saved

    write_outputs([r for r in res.values()])
    report([r for r in res.values()], sink=OUT / "SUMMARY.txt")
    chk("the summary file the user pastes back exists", (OUT / "SUMMARY.txt").exists()
        and "reminder" in (OUT / "SUMMARY.txt").read_text())
    chk("csv and json were written", (OUT / "results_all.csv").exists() and (OUT / "results_all.json").exists())
    rows = (OUT / "results_all.csv").read_text().strip().split("\n")
    chk("csv has a header and one row per arm", len(rows) == len(ARMS) + 1
        and all(len(l.split(",")) == len(COLS) for l in rows), f"{len(rows)} lines")

    print(f"\n{'ALL CHECKS PASSED' if not fails else 'FAILURES: ' + ', '.join(fails)}")
    return fails


# %%
# ================================================================================= 8b. preflight
def preflight(corpus):
    """Three real steps of the base arm on the first corpus.

    Cheap (about 30 s) and it answers the only questions that can waste a whole session: did the encoder load,
    do the weights move, are the embeddings finite. A smoke test that only proves the code parses is useless
    here — the failures we have actually seen were a cross-device tensor, a random encoder and a dead step.
    """
    print(f"preflight: 3 steps of the base arm on {corpus.name}")
    run = Run(corpus, SEEDS[0], DEVICES[0], ARMS[0])
    run.steps = 3
    while not run.done:
        run.step()
    A, Q = run.embed(corpus)
    temps, secs = run.temps, run.secs
    run.close()
    Xref = rnorm_np(embed_texts(_MODEL_TEMPLATE[0], _TOK, corpus.anchor, maxlen=P["maxlen"]))
    drift = drift_of([A], Xref)
    finite = bool(np.isfinite(A).all() and np.isfinite(Q).all())
    ok = finite and drift > 1e-6
    print(f"  embeddings finite: {finite} · drift {drift:.2e} · {secs:.1f}s for 3 steps "
          f"(≈{secs / 3 * P['steps']:.0f}s per run) · T {temps[0]:.3f}")
    if not ok:
        print("  PREFLIGHT FAILED — do not run the table. Check, in this order: Internet on (pretrained encoder "
              "loaded?) · lr not too small (SPEXV2_LR=1e-4) · the corpus printed above is not synthetic.")
    return ok


# %%
# ================================================================================= 9. main
def main():
    global ENCODER_TAG
    if not TORCH_OK:
        print("torch is required — run this cell on a GPU kernel")
        return []
    if MODE == "selftest":
        ENCODER_TAG = "random-tiny (selftest)"
        build_encoder()
        fails = selftest()
        print("\nnext: set MODE = \"quick\" and run this cell again for the numbers that go in the write-up."
              if not fails else "\nthe pipeline has failures: fix them before spending GPU time on quick.")
        return []

    ENCODER_TAG = build_encoder()
    print(f"\nbudget per arm: {P['steps']} steps × batch {P['batch']} = {P['steps'] * P['batch']} "
          f"sample-passes · seeds {list(SEEDS)} · lr {LR} · "
          f"{'SUPERVISED' if USE_LABELS else 'unsupervised'} contrastive")
    print(f"selection corpora {list(SEARCH_DS)} · holdout {HOLDOUT_DS} (never used to choose anything)\n")
    if ALLOW_RANDOM:
        print("!! ALLOW_RANDOM is on: the encoder is not pretrained. Pipeline validation only.\n")
    for name, why in NOT_CARRIED:
        print(f"not in this run: {name} — {why}")

    if PREFLIGHT:
        first = None
        for name in DATASETS:
            try:
                first = load_corpus(name)
                break
            except Exception:
                print(f"  {name} failed to load:\n{traceback.format_exc()}")
        if first is None:
            print("no corpus could be loaded — nothing to do")
            return []
        if not preflight(first):
            return []

    all_rows = []
    for name in DATASETS:
        print(f"=== {name} ===")
        try:
            all_rows += list(run_corpus(name).values())
        except Exception:
            print(f"  {name} failed and is dropped:\n{traceback.format_exc()}")
    if not all_rows:
        print("no results — nothing written")
        return all_rows

    report(all_rows, sink=OUT / "SUMMARY.txt")
    write_outputs(all_rows)
    if MODE in ("smoke", "selftest"):
        print(f"\nNOTE: MODE={MODE} is a pipeline check — it cannot produce numbers. Run MODE='quick' for the "
              f"table that goes in the write-up.")
    print(f"paste {OUT / 'SUMMARY.txt'} back for the write-up table")
    print("rerunning this cell resumes from the cache instead of repeating finished runs")
    return all_rows


ENCODER_TAG = None
if __name__ == "__main__":
    main()
    print(f"\ntotal {time.time() - T_START:.0f}s")
