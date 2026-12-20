# %% [markdown]
# # SPEX probe — small, fast, decisive tests on the *real* encoder
#
# One probe per run. Set `PROBE` at the top, run, paste the whole output back.
#
# | probe | question it settles | cost (2×T4) |
# |---|---|---|
# | `A` | Where is the temperature optimum on a real encoder, and does the quality loss come from the **schedule** or from **training at all**? | ~6 min |
# | `B` | Does the **ordering** effect grow with the budget — is it a slow source we stopped too early to see? | ~8 min |
# | `C` | Which **step size** gives a real effect without destroying the geometry? | ~5 min |
# | `D` | Do EMA / Gram-anchor / ordering reduce the *variance*, or was it all objective smoothing? | ~6 min |
# | `E` | **Drift-matched sweep.** Every lever's PIP is plotted against drift; is anything better than "trained less"? | ~10 min |
# | `F` | **Is quality lost to the temperature or to the drift?** base / sharp / soft / anneal pushed to drift 0.15, compared on quality at matched drift | ~10 min |
# | `G` | **The frontier.** Six temperatures from 0.005 to 0.30 at matched drift — the recipe is chosen off this curve | ~9 min |
# | `H` | **The big test.** Four objectives on three corpora — does the temperature reordering of spread and quality replicate? | ~18 min |
# | `I` | **Auto temperature.** α = T / median\|sim\| — one portable number, fixed (`_off`) or re-read every step (`_on`) | ~6 min |
#
# Everything is measured on **agnews** (fast, 4 classes, real text). Every arm is the same budget as every other arm
# in its probe. Output ends with `COPY_BLOCK` — one line of JSON — which is all I need back.
#
# What is measured: PIP = mean pairwise distance between the Gram matrices of two runs of the same recipe, divided
# by the Norm of the pretrained Gram (0 = runs agree). Beside it, class-NN purity, nDCG@10, recall@100, effective
# rank and drift, because PIP alone can be bought by destroying the embedding.

# %%
import json, math, os, time, warnings, zlib
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

PROBE = os.environ.get("PROBE", "A")   # "A" | ... | "I" | "J"
CORPUS = os.environ.get("PROBE_CORPUS", "agnews")    # "agnews" | "emotion" | "20ng" | "yelp"

warnings.filterwarnings("ignore")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

DEV = [f"cuda:{i}" for i in range(min(2, torch.cuda.device_count()))] or ["cpu"]
OUT = Path("/kaggle/working/spex_probe" if Path("/kaggle").exists() else "./spex_probe")
OUT.mkdir(parents=True, exist_ok=True)
print(f"torch {torch.__version__} · devices {DEV} · probe {PROBE} · corpus {CORPUS}")

N_TRAIN, N_ANCHOR, N_QUERY, MAXLEN, BATCH = 3000, 600, 150, 64, 32
SEEDS = (11, 12, 13)
TEST_STEPS = int(os.environ.get("PROBE_STEPS", "150"))   # smoke-test knob only
ORDER_SEED, MASK_SEED = 1234, 7717

# %%
# ============================== 1. data (real corpora) ==============================
SOURCE = {}          # which mirror actually served the corpus: printed and stored in the COPY_BLOCK


def _load_sentiment(name):
    """A corpus with quality HEADROOM, to replace emotion (A54).

    emotion failed as a quality test for a reason that is now measured and not guessed: all twelve probe-H arms
    landed in class-NN 0.383-0.414 whatever the temperature or the drift, so the corpus could not show a quality
    difference in either direction. 5-way star rating is the opposite regime -- a frozen sentence encoder is
    genuinely bad at it (fuzzy ordinal label, long noisy review), so class-NN sits in the middle and the
    training has room to move it. It also adds a domain (reviews) and a label type (ordinal) that no other corpus
    in this study has, which is a stronger generality test than a third news corpus.
    """
    from datasets import load_dataset, concatenate_datasets
    errs = []
    for repo in ("fancyzhx/yelp_review_full", "Yelp/yelp_review_full"):
        try:
            ds = load_dataset(repo, split="train")
            ds = ds.shuffle(seed=0).select(range(min(16000, len(ds))))
            out = []
            for r in ds:
                t = str(r.get("text") or r.get("content") or "")
                if len(t.strip()) >= 40:
                    out.append((t, int(r["label"])))
            if len(out) >= N_TRAIN + N_ANCHOR + N_QUERY:
                print(f"  corpus source: {repo} · 5-star reviews · {len(out)} usable rows")
                return out
            errs.append(f"{repo}: only {len(out)} usable rows")
        except Exception as e:
            errs.append(f"{repo}: {type(e).__name__}: {e}")
    try:                                    # fallback: fine-grained sentiment, tiny and reliable
        ds = concatenate_datasets([load_dataset("SetFit/sst5")[k] for k in ("train", "validation", "test")])
        out = [(str(r["text"]), int(r["label"])) for r in ds if len(str(r["text"]).strip()) >= 15]
        if len(out) >= N_TRAIN + N_ANCHOR + N_QUERY:
            print(f"  corpus source: SetFit/sst5 · fine-grained sentiment (FALLBACK) · {len(out)} rows")
            return out
        errs.append(f"SetFit/sst5: only {len(out)} usable rows")
    except Exception as e:
        errs.append(f"SetFit/sst5: {type(e).__name__}: {e}")
    raise RuntimeError("no headroom corpus available -> " + " | ".join(errs))


def load_corpus(name):
    p = OUT / f"corpus_{name}.json"
    if p.exists():
        d = json.loads(p.read_text())
        return d["train"], d["anchor"], d["query"], np.asarray(d["ay"]), np.asarray(d["qy"])
    if name == "agnews":
        from datasets import load_dataset
        rows = load_dataset("fancyzhx/ag_news")["train"]
        texts = [(r["text"], int(r["label"])) for r in rows if len(str(r["text"]).strip()) >= 40]
    elif name == "yelp":
        texts = _load_sentiment(name)
        SOURCE[name] = "sentiment (see line above)"
    elif name == "emotion":
        from datasets import load_dataset
        rows = load_dataset("dair-ai/emotion")["train"]
        texts = [(r["text"], int(r["label"])) for r in rows if len(str(r["text"]).strip()) >= 15]
    else:
        from sklearn.datasets import fetch_20newsgroups
        cats = ["comp.graphics", "rec.sport.baseball", "sci.med", "talk.politics.guns", "rec.autos", "sci.space"]
        d = fetch_20newsgroups(subset="all", categories=cats, remove=("headers", "footers", "quotes"))
        texts = [(t, int(y)) for t, y in zip(d.data, d.target) if isinstance(t, str) and len(t.strip()) >= 40]
    rng = np.random.default_rng(0)
    idx = rng.permutation(len(texts))[: N_TRAIN + N_ANCHOR + N_QUERY]
    a, b, c = idx[:N_TRAIN], idx[N_TRAIN:N_TRAIN + N_ANCHOR], idx[N_TRAIN + N_ANCHOR:]
    train = [texts[i][0] for i in a]
    anchor = [texts[i][0] for i in b]
    query = [texts[i][0] for i in c]
    ay = np.asarray([texts[i][1] for i in b])
    qy = np.asarray([texts[i][1] for i in c])
    p.write_text(json.dumps({"train": train, "anchor": anchor, "query": query,
                             "ay": ay.tolist(), "qy": qy.tolist()}))
    print(f"  {name}: train {len(train)} · anchor {len(anchor)} · query {len(query)} · {len(np.unique(ay))} classes")
    return train, anchor, query, ay, qy


# %%
# ============================== 2. encoder + fast tokenisation ==============================
from transformers import AutoModel, AutoTokenizer

MODEL = "sentence-transformers/all-MiniLM-L6-v2"
try:
    TOK = AutoTokenizer.from_pretrained(MODEL)
    _TEMPLATE = AutoModel.from_pretrained(MODEL)
except Exception as e:                      # offline smoke test only: never a result
    from transformers import BertConfig, BertModel
    _TEMPLATE = BertModel(BertConfig(vocab_size=30522, hidden_size=128, num_hidden_layers=2,
                                     num_attention_heads=4, intermediate_size=256,
                                     max_position_embeddings=256))
    TOK = None                              # hashing tokeniser below
    print(f"!! no pretrained encoder ({type(e).__name__}): RANDOM TINY MODEL, smoke test only")
BASE_STATE = {k: v.detach().clone() for k, v in _TEMPLATE.state_dict().items()}
print(f"encoder: {MODEL} ({sum(p.numel() for p in _TEMPLATE.parameters()) / 1e6:.1f}M params)")


def encode(texts):
    """Tokenise once: the tokeniser, not the GPU, dominates the step time otherwise."""
    if TOK is None:
        ids, mask = [], []
        for t in texts:
            w = str(t).split()[:MAXLEN] or ["<e>"]
            ids.append([(zlib.crc32(x.encode()) % 30000) + 1 for x in w] + [0] * (MAXLEN - len(w)))
            mask.append([1] * len(w) + [0] * (MAXLEN - len(w)))
        return torch.tensor(ids), torch.tensor(mask)
    b = TOK(texts, padding="max_length", truncation=True, max_length=MAXLEN, return_tensors="pt")
    return b["input_ids"], b["attention_mask"]


def mean_pool(h, m):
    m = m.unsqueeze(-1).to(h.dtype)
    return (h * m).sum(1) / m.sum(1).clamp(min=1e-6)


_ENC = {}


def enc_cached(texts):
    key = (len(texts), texts[0][:24], texts[-1][:24])
    if key not in _ENC:
        _ENC[key] = encode(texts)
    return _ENC[key]


def embed(model, ids, mask, batch=128):
    dev = next(model.parameters()).device
    model.eval()
    out = []
    with torch.no_grad():
        for i in range(0, len(ids), batch):
            x, m = ids[i:i + batch].to(dev), mask[i:i + batch].to(dev)
            assert x.device == m.device == dev
            h = model(input_ids=x, attention_mask=m).last_hidden_state
            assert h.device == m.device
            out.append(F.normalize(mean_pool(h, m), dim=-1).float().cpu().numpy())
    return np.concatenate(out, 0)


def seed_device(i, s):
    for g in (lambda: torch.cuda.default_generators[i], lambda: torch.cuda.random.default_generators[i]):
        try:
            g().manual_seed(int(s))
            return True
        except Exception:
            continue
    return False


SEED_OK = seed_device(0, 1) if torch.cuda.is_available() else (torch.manual_seed(1) is None)
print(f"per-device seeding: {SEED_OK}" + ("" if SEED_OK else "  !! no per-device generator: seeds are not isolated"))


# %%
# ============================== 3. one run ==============================
TBAND = (0.005, 2.0)


def neff_target(t, steps, B, start=0.80, end=0.06):
    f = float(np.clip((t - 1) / max(1, steps - 1), 0, 1))
    hi, lo = max(1.02, start * B), max(1.02, end * B)
    return float(hi * (lo / hi) ** f)


class Run:
    def __init__(self, train_ids, train_mask, seed, device, temp="const", t0=0.05, t1=0.05,
                 order="seed", steps=150, lr=3e-5, batch=BATCH, pen=None, pen_w=0.1, ema=0.99,
                 neff_tgt=None, alpha=None):
        self.ids_all, self.mask_all = train_ids, train_mask
        self.n, self.steps, self.batch = len(train_ids), int(steps), batch
        self.device = torch.device(device)
        self.dev_idx = self.device.index or 0
        self.temp_mode, self.t0, self.t1 = temp, t0, t1
        self.pen, self.pen_w, self.ema_decay = pen, pen_w, ema
        self.neff_tgt, self.alpha = neff_tgt, alpha
        self.i, self.temps, self.sat, self.cap = 0, [], 0, None
        self.nan = 0
        self.order_rng = np.random.default_rng(ORDER_SEED if order == "fixed" else int(seed) * 9973 + 5)
        if self.device.type == "cpu":
            torch.manual_seed(int(seed) * 31 + 7)
        self.model = _TEMPLATE.__class__(_TEMPLATE.config)
        self.model.load_state_dict(BASE_STATE)
        self.model.to(self.device).train()
        self.opt = torch.optim.AdamW(self.model.parameters(), lr=lr, weight_decay=0.01)
        self.ema_state = ({k: v.detach().clone() for k, v in self.model.state_dict().items()}
                          if pen == "ema" else None)
        self.frozen = None                      # set by run_group for pen == "anchor"

    @property
    def done(self):
        return self.i >= self.steps

    def _entropy(self, s, t):
        p = torch.softmax(s / t, dim=1)
        return float(-(p * torch.log(p.clamp_min(1e-30))).sum(1).mean())

    def _solve(self, sim):
        lo, hi = TBAND
        with torch.no_grad():
            s = sim.detach()
            if self.temp_mode == "neff":          # hold the OBJECTIVE fixed; T becomes the dependent variable
                want = float(np.clip(self.neff_tgt, 1.02, s.shape[0]))
            else:
                if self.cap is None:
                    self.cap = max(1.05, 0.90 * math.exp(self._entropy(s, hi)))
                want = min(neff_target(self.i + 1, self.steps, s.shape[0]), self.cap)
            tgt = math.log(max(1.02, want))
            for _ in range(16):
                mid = math.sqrt(lo * hi)
                if self._entropy(s, mid) < tgt:
                    lo = mid
                else:
                    hi = mid
            t = math.sqrt(lo * hi)
            if abs(self._entropy(s, t) - tgt) > 0.02:
                self.sat += 1
        return float(t)

    def step(self):
        idx = self.order_rng.integers(0, self.n, size=self.batch)
        sel = torch.as_tensor(idx, dtype=torch.long)
        x, m = self.ids_all[sel], self.mask_all[sel]
        x = torch.cat([x, x]).to(self.device)                 # two views via dropout
        m = torch.cat([m, m]).to(self.device)
        h = self.model(input_ids=x, attention_mask=m).last_hidden_state
        z = F.normalize(mean_pool(h, m), dim=-1)
        a, b = z[:self.batch], z[self.batch:]
        sim = a @ b.t()

        if self.temp_mode == "const":
            t = self.t0
        elif self.temp_mode == "anneal_late":       # soft for 60 % of the run, then sharpen
            f = float(np.clip((self.i / max(1, self.steps - 1) - 0.6) / 0.4, 0, 1))
            t = self.t0 + (self.t1 - self.t0) * f
        elif self.temp_mode == "scaled":   # hold the SHARPNESS constant: T tracks the similarity scale
            with torch.no_grad():
                sd = sim.detach()
                keep = ~torch.eye(sd.shape[0], dtype=torch.bool, device=sd.device)
                t = float(self.alpha * sd.masked_select(keep).abs().median())
            t = float(min(max(t, TBAND[0]), TBAND[1]))
        elif self.temp_mode == "anneal":
            f = float(np.clip(self.i / max(1, self.steps - 1), 0, 1))
            t = self.t0 + (self.t1 - self.t0) * (0.5 - 0.5 * math.cos(math.pi * f))
        else:
            t = self._solve(sim)
        self.temps.append(float(t))

        logits = sim / t
        lab = torch.arange(self.batch, device=logits.device)
        loss = 0.5 * (F.cross_entropy(logits, lab) + F.cross_entropy(logits.t(), lab))
        if self.pen == "anchor":                # pull the batch Gram toward the frozen encoder's Gram
            fz = self.frozen[sel.to(self.frozen.device)]
            loss = loss + self.pen_w * F.mse_loss(a @ b.t(), fz @ fz.t())
        if not torch.isfinite(loss):             # diverged step (only plausible at lr 9e-5): skip it
            self.nan += 1
            self.opt.zero_grad(set_to_none=True)
            self.i += 1
            return not self.done
        self.opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(self.model.parameters(), 1.0)
        self.opt.step()
        if self.ema_state is not None:           # variance reduction without changing the objective
            with torch.no_grad():
                for k, v in self.model.state_dict().items():
                    if v.dtype.is_floating_point:
                        self.ema_state[k].mul_(self.ema_decay).add_(v.detach(), alpha=1 - self.ema_decay)
        self.i += 1
        return not self.done


def run_group(corpus, jobs):
    """Advance up to two runs in one loop — CUDA is async, so the GPUs overlap."""
    train, anchor, query, ay, qy = corpus
    tr_ids, tr_mask = enc_cached(train)
    an_ids, an_mask = enc_cached(anchor)
    qu_ids, qu_mask = enc_cached(query)
    keys = ("temp", "t0", "t1", "order", "steps", "lr", "batch", "pen", "pen_w", "ema", "neff_tgt", "alpha")
    runs = [Run(tr_ids, tr_mask, s, d, **{k: v for k, v in kw.items() if k in keys}) for s, d, kw in jobs]
    for r, (s, d, _) in zip(runs, jobs):
        if r.device.type == "cuda":
            seed_device(r.dev_idx, int(s) * 31 + 7)      # per-device generator: never torch.manual_seed
    if any(j[2].get("pen") == "anchor" for j in jobs):
        ftrain = OUT / f"frozen_train_{CORPUS}.npz"
        if ftrain.exists():
            FZ = torch.as_tensor(np.load(ftrain)["Z"])
        else:
            FZ = torch.as_tensor(embed(_TEMPLATE, tr_ids, tr_mask))
            np.savez_compressed(ftrain, Z=FZ.numpy())
        for r in runs:
            if r.pen == "anchor":
                r.frozen = FZ.to(r.device)
    while True:
        alive = False
        for r in runs:
            if not r.done:
                r.step()
                alive = True
        if not alive:
            break
    outs = []
    for r in runs:
        backup = None
        if r.ema_state is not None:
            backup = {k: v.detach().clone() for k, v in r.model.state_dict().items()}
            r.model.load_state_dict(r.ema_state)
        A = embed(r.model, an_ids, an_mask)
        Q = embed(r.model, qu_ids, qu_mask)
        if backup is not None:
            r.model.load_state_dict(backup)
        outs.append({"Za": A, "Zq": Q, "temps": r.temps, "secs": 0.0, "sat": r.sat, "nan": r.nan})
        r.model.to("cpu")
        del r.model, r.opt
        torch.cuda.empty_cache()
    return outs


# %%
# ============================== 4. metrics ==============================
def gram(Z):
    return Z @ Z.T


def pip_matrix(Gs, Gref):
    n, nn = len(Gs), max(np.linalg.norm(Gref), 1e-12)
    D = np.zeros((n, n))
    for i in range(n):
        for j in range(i + 1, n):
            D[i, j] = D[j, i] = np.linalg.norm(Gs[i] - Gs[j]) / nn
    return D


def quality(Z, y, k=10):
    G = gram(Z)
    S = G.copy()
    np.fill_diagonal(S, -np.inf)
    nn = np.argpartition(S, -k, axis=1)[:, -k:]
    sing = np.linalg.svd(Z - Z.mean(0, keepdims=True), compute_uv=False) ** 2
    p = sing / max(sing.sum(), 1e-12)
    p = p[p > 1e-15]
    return float(np.mean(y[nn] == y[:, None])), float(np.exp(-np.sum(p * np.log(p))))


def retrieval(Zq, Za, qy, ay, k=10):
    order = np.argsort(-(Zq @ Za.T), axis=1)
    top = order[:, :k]
    rel = (ay[top] == qy[:, None])
    disc = 1.0 / np.log2(np.arange(2, k + 2))
    dcg = (rel * disc).sum(1)
    ideal = np.array([sum(disc[:min(k, int((ay == y).sum()))]) for y in qy])
    ndcg = float(np.mean(dcg / np.maximum(ideal, 1e-9)))
    k100 = min(100, len(ay))
    rel100 = (ay[order[:, :k100]] == qy[:, None])
    return ndcg, float(np.mean(rel100.sum(1) / np.maximum((ay[None, :] == qy[:, None]).sum(1), 1)))


def measure(corpus, arm, steps, lr, device_filter=None):
    """All seeds of one arm, then PIP across seeds and quality per seed."""
    train, anchor, query, ay, qy = corpus
    cache = OUT / "state"
    cache.mkdir(exist_ok=True)
    an_ids, an_mask = enc_cached(anchor)
    fref = OUT / f"frozen_{CORPUS}.npz"
    if fref.exists():
        Xref = np.load(fref)["Xref"]
    else:
        Xref = embed(_TEMPLATE, an_ids, an_mask)
        np.savez_compressed(fref, Xref=Xref)
    Gref = gram(Xref)

    Za, Zq, temps, secs, sats, nans = {}, {}, [], [], [], []
    todo = []
    for k, s in enumerate(SEEDS):
        f = cache / f"{PROBE}_{CORPUS}_{arm['name']}_{steps}_{lr}_{s}.npz"
        if f.exists():
            z = np.load(f)
            Za[s], Zq[s] = z["Za"], z["Zq"]
            temps += [float(x) for x in z["temps"]]
            secs.append(float(z["secs"]))
            sats.append(float(z.get("sat", 0.0)))
            nans.append(float(z["nan"]) if "nan" in z else 0.0)
        else:
            todo.append((s, DEV[k % len(DEV)]))
    if todo:
        print(f"    {arm['name']}: seeds {[t[0] for t in todo]}", flush=True)
        groups = [todo[i:i + len(DEV)] for i in range(0, len(todo), len(DEV))]
        for g in groups:
            t0 = time.time()
            outs = run_group(corpus, [(s, d, {**arm, "steps": steps, "lr": lr}) for s, d in g])
            wall = time.time() - t0
            for (s, d), o in zip(g, outs):
                np.savez_compressed(cache / f"{PROBE}_{CORPUS}_{arm['name']}_{steps}_{lr}_{s}.npz",
                                    Za=o["Za"], Zq=o["Zq"], temps=np.asarray(o["temps"], float),
                                    secs=wall, sat=o["sat"], nan=o["nan"])
                Za[s], Zq[s] = o["Za"], o["Zq"]
                temps += [float(x) for x in o["temps"]]
                secs.append(wall)
                sats.append(float(o["sat"]))
                nans.append(float(o["nan"]))
            print(f"      {len(g)} run(s) {wall:.0f}s", flush=True)

    seeds = [s for s in SEEDS if s in Za]
    Gs = [gram(Za[s]) for s in seeds]
    D = pip_matrix(Gs, Gref)
    iu = np.triu_indices(len(Gs), 1)
    cnn = [quality(Za[s], ay)[0] for s in seeds]
    rank = [quality(Za[s], ay)[1] for s in seeds]
    nd = [retrieval(Zq[s], Za[s], qy, ay)[0] for s in seeds]
    rc = [retrieval(Zq[s], Za[s], qy, ay)[1] for s in seeds]
    drift = [float(1 - np.mean(np.sum(Za[s] * Xref, axis=1))) for s in seeds]
    return dict(arm=arm["name"], temp_mode=arm["temp"], t0=arm.get("t0", 0.05), t1=arm.get("t1", 0.05),
                order=arm.get("order", "seed"), steps=steps, lr=lr, n_seeds=len(Gs),
                pip=float(np.mean(D[iu])), pip_sd=float(np.std(D[iu])),
                cnn=float(np.mean(cnn)), ndcg=float(np.mean(nd)), recall=float(np.mean(rc)),
                rank=float(np.mean(rank)), drift=float(np.mean(drift)),
                temp_mean=float(np.mean(temps)) if temps else None,
                temp_end=float(np.mean(temps[-5:])) if temps else None,
                sat_frac=float(np.sum(sats) / max(1.0, len(sats) * steps)),
                nan_steps=float(np.mean(nans)) if nans else 0.0,
                secs=float(np.mean(secs)) if secs else 0.0)


# %%
# ============================== 5. the probes ==============================
ARMS_A = [                                                # temperature: where is the optimum, and what costs quality
    dict(name="A_base_t05", temp="const", t0=0.05),
    dict(name="A_soft_t30", temp="const", t0=0.30),
    dict(name="A_sharp_t01", temp="const", t0=0.010),
    dict(name="A_anneal_30_01", temp="anneal", t0=0.30, t1=0.010),
    dict(name="A_anneal_30_08", temp="anneal", t0=0.30, t1=0.080),
    dict(name="A_adapt", temp="adapt"),
    dict(name="A_anneal_late", temp="anneal_late", t0=0.30, t1=0.010),
]
ARMS_B = [                                                # ordering: does the effect grow with the budget
    dict(name="B_base", temp="const", t0=0.05, order="seed"),
    dict(name="B_order", temp="const", t0=0.05, order="fixed"),
]
ARMS_D = [                       # variance reduction instead of objective smoothing
    dict(name="D_base", temp="const", t0=0.05),
    dict(name="D_order", temp="const", t0=0.05, order="fixed"),
    dict(name="D_ema99", temp="const", t0=0.05, pen="ema", ema=0.99),
    dict(name="D_ema999", temp="const", t0=0.05, pen="ema", ema=0.999),
    dict(name="D_anchor10", temp="const", t0=0.05, pen="anchor", pen_w=0.10),
    dict(name="D_sharp_ema", temp="const", t0=0.010, pen="ema", ema=0.99),
    dict(name="D_order_ema", temp="const", t0=0.05, order="fixed", pen="ema", ema=0.99),
    dict(name="D_sharp_order", temp="const", t0=0.010, order="fixed"),
]
ARMS_C = [dict(name="C_lr1e5", temp="const", t0=0.05, lr=1e-5),
          dict(name="C_lr3e5", temp="const", t0=0.05, lr=3e-5),
          dict(name="C_lr1e4", temp="const", t0=0.05, lr=1e-4)]


# %%
# ============================== 5b. probe E: the drift-matched sweep ==============================
# Probe D showed PIP across arms tracks drift at r = +0.92: PIP is mostly "how far fine-tuning moved the
# encoder". So a lever can only be called a stabiliser if it sits BELOW the drift-PIP line. Here every lever
# is swept over learning rate, which moves drift monotonically, and the arms are compared at MATCHED drift by
# interpolating inside each lever's own curve.
# The lr grid is per lever on purpose: each lever must reach the SAME drift window, otherwise "matched
# drift" has nothing to interpolate. Ordering raises drift ~1.9x at equal lr, so it takes lower lrs; Polyak
# suppresses drift ~0.37x, so it takes higher ones. Steps, batch and data are identical for every arm.
LEVERS_E = [("base",  dict(temp="const", t0=0.05),                     (1e-5, 2e-5, 3e-5, 4e-5),  None),
            ("order", dict(temp="const", t0=0.05, order="fixed"),      (5e-6, 1e-5, 1.5e-5, 2.5e-5), None),
            ("ema99", dict(temp="const", t0=0.05, pen="ema", ema=0.99), (3e-5, 5e-5, 7e-5, 9e-5),   None),
            ("sharp", dict(temp="const", t0=0.010),                    (8e-6, 1.5e-5, 2.5e-5, 3.5e-5), None)]

# Probe F: identical probe-A objective at each temperature regime, pushed to drift 0.15 so the alleged cliff at
# 0.09 is actually crossed. base/sharp take high learning rates to get there; soft and anneal get there on their
# own because they already move faster. `base_dur700` is the control for the lr confound: same drift reached by
# training longer at the recipe lr 3e-5 instead of by a high lr.
LEVERS_F = [("base",    dict(temp="const", t0=0.05),                 (6e-5, 8e-5, 1.1e-4), None),
            ("sharp",   dict(temp="const", t0=0.010),                (5e-5, 8e-5, 1.1e-4), None),
            ("soft",    dict(temp="const", t0=0.30),                 (2e-5, 3.5e-5, 5e-5), None),
            ("anneal",  dict(temp="anneal", t0=0.30, t1=0.010),      (1.5e-5, 2.5e-5, 3.5e-5), None),
            ("base_dur", dict(temp="const", t0=0.05),                (3e-5,), 700)]

# Probe G: the temperature IS the trade-off knob (probe F). Six fixed temperatures, three learning rates each,
# grids chosen from the measured drift-per-lr of each family so that all six reach drift ~0.03-0.12 together.
# The answer this produces is the recipe: pick T off the frontier, then lr off the drift target.
LEVERS_G = [("t005", dict(temp="const", t0=0.005), (2e-5, 3.5e-5, 5e-5),   None),
            ("t010", dict(temp="const", t0=0.010), (2.5e-5, 4e-5, 6e-5),  None),
            ("t020", dict(temp="const", t0=0.020), (2e-5, 3.5e-5, 5.5e-5), None),
            ("t050", dict(temp="const", t0=0.050), (3e-5, 5e-5, 7e-5),    None),
            ("t100", dict(temp="const", t0=0.100), (1.5e-5, 2.5e-5, 4e-5), None),
            ("t300", dict(temp="const", t0=0.300), (8e-6, 1.5e-5, 2.5e-5), None)]

# Probe H: the big test. The four objectives that matter, on three real corpora. Each lr grid spans 4x so that a
# corpus whose drift-per-lr differs from agnews still lands inside a common window; if one does not overlap, the
# analysis says so for that corpus instead of guessing.
LEVERS_H = [("t005",   dict(temp="const", t0=0.005),            (1.5e-5, 3e-5, 6e-5), None),
            ("t050",   dict(temp="const", t0=0.050),            (1.5e-5, 3e-5, 6e-5), None),
            ("t300",   dict(temp="const", t0=0.300),            (4e-6, 8e-6, 1.6e-5), None),
            ("anneal", dict(temp="anneal", t0=0.30, t1=0.010),  (1e-5, 2e-5, 4e-5),   None)]
H_CORPORA = ("agnews", "emotion", "20ng")
# Probe I builds its arms at runtime: the temperature is expressed as a MULTIPLE OF THE SIMILARITY SCALE
# (alpha = T / median|sim|), so the same alpha means the same thing on any corpus or encoder. `_off` fixes the
# scale at initialisation (equivalent to a constant T, and the control); `_on` re-reads it every step, which is
# the adaptive version -- it holds the sharpness of the objective constant as the logits grow during training.
ALPHAS_I = (0.0125, 0.05, 0.25)
LRS_I = (2e-5, 5e-5)
SWEEPS = {"E": LEVERS_E, "F": LEVERS_F, "G": LEVERS_G, "H": LEVERS_H}


def _sel_sweep(tag):
    """(name, kwargs, lrs, steps-or-None) per lever; PROBE_LEVERS / PROBE_LRS are smoke-test knobs only."""
    levers = SWEEPS[tag]
    if os.environ.get("PROBE_LEVERS"):
        want = {x.strip() for x in os.environ["PROBE_LEVERS"].split(",") if x.strip()}
        levers = [lv for lv in levers if lv[0] in want]
    if not levers:
        raise SystemExit(f"PROBE_LEVERS matched no lever of probe {tag}")
    out = []
    for name, kw, lrs, steps in levers:
        if os.environ.get("PROBE_LRS"):
            lrs = tuple(float(x) for x in os.environ["PROBE_LRS"].split(",") if x.strip())
        out.append((name, kw, lrs, steps))
    return out


def _pearson(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    if len(x) < 3 or x.std() < 1e-12 or y.std() < 1e-12:
        return float("nan")
    return float(np.corrcoef(x, y)[0, 1])


def _spearman(x, y):
    if len(x) < 3:
        return float("nan")
    return _pearson(np.argsort(np.argsort(np.asarray(x, float))),
                    np.argsort(np.argsort(np.asarray(y, float))))


def _curve(rs, key):
    rs = sorted(rs, key=lambda r: r["drift"])
    return np.array([r["drift"] for r in rs], float), np.array([r[key] for r in rs], float)


def _at(rs, key, t):
    """Linear interpolation inside one lever's curve; None outside its own drift range."""
    x, y = _curve(rs, key)
    if len(x) < 2 or t < x[0] - 1e-12 or t > x[-1] + 1e-12:
        return None
    return float(np.interp(t, x, y))


def analyse_sweep(rows, ref=None):
    print("\n--- is it all just 'how far you moved'? ---")
    d = [r["drift"] for r in rows]
    p = [r["pip"] for r in rows]
    c = [r["cnn"] for r in rows]
    print(f"pooled {len(rows)} arms: drift->PIP r {_pearson(d, p):+.3f} (rho {_spearman(d, p):+.3f})"
          f"  ·  drift->class-NN r {_pearson(d, c):+.3f}")

    by = {}
    for r in rows:
        by.setdefault(r["lever"], []).append(r)
    ref = ref or ("base" if "base" in by else rows[0]["lever"])
    if ref not in by:
        ref = rows[0]["lever"]

    print(f"\nper-lever, PIP against drift (reference lever: {ref}):")
    for lev, rs in by.items():
        x, y = _curve(rs, "pip")
        if len(x) >= 3 and x.std() > 1e-12:
            b, a = np.polyfit(x, y, 1)
            ss = 1 - ((y - (a + b * x)) ** 2).sum() / max(((y - y.mean()) ** 2).sum(), 1e-18)
            print(f"  {lev:7s} PIP = {a:+.4f} {b:+7.2f}*drift   R2 {ss:.2f}   "
                  f"drift {x.min():.4f}-{x.max():.4f}   PIP {y.min():.4f}-{y.max():.4f}")
        else:
            print(f"  {lev:7s} only {len(x)} point(s), drift {x.min():.4f}-{x.max():.4f}"
                  f" -- no fit, no matched-drift claim")

    print("\nper-lever, class-NN against drift (the object of interest when quality is the question):")
    for lev, rs in by.items():
        x, y = _curve(rs, "cnn")
        if len(x) >= 3 and x.std() > 1e-12:
            b, a = np.polyfit(x, y, 1)
            trend = "RISES with drift" if b > 0.05 else ("flat" if abs(b) <= 0.05 else "FALLS with drift")
            print(f"  {lev:8s} class-NN = {a:.3f} {b:+.3f}*drift  ({b * 0.01:+.4f} per 0.01 drift)  {trend}")

    lo = max(_curve(rs, "pip")[0].min() for rs in by.values())
    hi = min(_curve(rs, "pip")[0].max() for rs in by.values())
    if hi <= lo:
        print(f"\n--- matched drift: NO common range (levers' drift windows stop before they meet) ---")
        print("  !! the curves do not overlap -- nothing can be compared at matched drift")
        return
    print(f"\n--- matched drift: common range [{lo:.4f}, {hi:.4f}] ---")
    targets = [lo + (hi - lo) * f for f in (0.15, 0.5, 0.85)]
    print(f"  {'drift':>7s}  " + "  ".join(f"{lev:>14s}" for lev in by))
    for t in targets:
        cells = []
        for lev in by:
            v, q = _at(by[lev], "pip", t), _at(by[lev], "cnn", t)
            cells.append(f"{v:.4f} / {q:.3f}" if v is not None and q is not None else "-")
        print(f"  {t:7.4f}  " + "  ".join(f"{cell:>14s}" for cell in cells))
    print("  (cells are PIP / class-NN, interpolated inside each lever's own curve)")

    print("\n--- verdict at matched drift ---")
    for lev in by:
        if lev == ref:
            continue
        rel_p, rel_q = [], []
        for t in targets:
            v, b = _at(by[lev], "pip", t), _at(by[ref], "pip", t)
            q, qb = _at(by[lev], "cnn", t), _at(by[ref], "cnn", t)
            if None in (v, b, q, qb):
                continue
            rel_p.append((v - b) / max(b, 1e-9))
            rel_q.append(q - qb)
        if not rel_p:
            print(f"  {lev:7s} no target covered by both curves -- no claim")
            continue
        mp, mq = float(np.median(rel_p)), float(np.median(rel_q))
        if mp <= -0.10 and mq >= -0.005:
            tag = "GENUINE STABILISER: less PIP at the same drift, quality kept"
        elif mp <= -0.10:
            tag = "STABILITY BOUGHT WITH QUALITY: less PIP, but quality falls too"
        elif mp < 0.10:
            tag = "SAME AS TRAINING LESS: it lands on the drift line"
        else:
            tag = "HURTS: more PIP at the same drift"
        print(f"  {lev:7s} dPIP {mp:+7.1%}   dclass-NN {mq:+.3f}   => {tag}")

    print("\n--- quality at matched drift ---")
    refq = [v for v in (_at(by[ref], "cnn", t) for t in targets) if v is not None]
    for lev in by:
        if lev == ref:
            continue
        q = [v for v in (_at(by[lev], "cnn", t) for t in targets) if v is not None]
        if not q or not refq:
            continue
        mq, mqb = float(np.median(q)), float(np.median(refq))
        tag = ("BEST QUALITY" if mq - mqb >= 0.005 else
               "SAME" if mq - mqb > -0.005 else "WORSE QUALITY")
        print(f"  {lev:8s} class-NN {mq:.3f} vs {ref} {mqb:.3f}  ({mq - mqb:+.3f})  => {tag}")

    print("\n--- frontier at matched drift (want high class-NN, low PIP) ---")
    for t in targets:
        pts = {}
        for lev in by:
            v, q = _at(by[lev], "pip", t), _at(by[lev], "cnn", t)
            if v is not None and q is not None:
                pts[lev] = (v, q)
        if len(pts) < 2:
            continue
        ranked = sorted(pts.items(), key=lambda kv: -kv[1][1])
        print(f"  drift {t:.4f}: " + "  >  ".join(f"{l} (.{int(round(q * 1000)):03d}q / {v:.3f} PIP)"
                                                  for l, (v, q) in ranked))
        dom = [l for l, (v, q) in pts.items()
               if not any(w <= v and qq >= q and (w < v or qq > q)
                          for l2, (w, qq) in pts.items() if l2 != l)]
        print(f"    non-dominated: {', '.join(dom) or 'none'}")

    print(f"\ncliff check: worst drift in this sweep {max(d):.4f} -> class-NN {c[int(np.argmax(d))]:.3f}")
    print("A lever that lands ON the drift line is not a stabiliser -- it is a slower optimiser.")


def frozen_baseline(corpus):
    """Quality of the UNTRAINED encoder: the headroom reference probe H did not print (A54)."""
    train, anchor, query, ay, qy = corpus
    an_ids, an_mask = enc_cached(anchor)
    qu_ids, qu_mask = enc_cached(query)
    Za = embed(_TEMPLATE, an_ids, an_mask)
    Zq = embed(_TEMPLATE, qu_ids, qu_mask)
    c, rk = quality(Za, ay)
    nd, rc = retrieval(Zq, Za, qy, ay)
    return dict(cnn=c, rank=rk, ndcg=nd, recall=rc)


def _matched_stats(rows, ref="t050"):
    """Median dPIP / dclass-NN against `ref` at three matched drift values inside the common range."""
    by = {}
    for r in rows:
        by.setdefault(r["lever"], []).append(r)
    if ref not in by:
        ref = rows[0]["lever"]
    lo = max(_curve(rs, "pip")[0].min() for rs in by.values())
    hi = min(_curve(rs, "pip")[0].max() for rs in by.values())
    if hi <= lo:
        return by, ref, None
    targets = [lo + (hi - lo) * f for f in (0.15, 0.5, 0.85)]
    out = {}
    for lev in by:
        dp, dq, qs = [], [], []
        for t in targets:
            v, b = _at(by[lev], "pip", t), _at(by[ref], "pip", t)
            q, qb = _at(by[lev], "cnn", t), _at(by[ref], "cnn", t)
            if None in (v, b, q, qb):
                continue
            dp.append((v - b) / max(b, 1e-9))
            dq.append(q - qb)
            qs.append(q)
        if dp:
            out[lev] = (float(np.median(dp)), float(np.median(dq)), float(np.median(qs)))
    return by, ref, out


def print_h(rows):
    """One block per corpus, then the cross-corpus replication table that the claim rests on."""
    corpora = []
    for r in rows:
        if r["corpus"] not in corpora:
            corpora.append(r["corpus"])
    stats = []
    for c in corpora:
        rs = [r for r in rows if r["corpus"] == c]
        print(f"\n{'#' * 30} CORPUS {c} · {len(rs)} arms {'#' * 30}")
        print_sweep(rs)
        stats.append((c,) + _matched_stats(rs, "t050")[1:])
    print("\n" + "=" * 104)
    print("CROSS-CORPUS · at matched drift, does the temperature reorder spread and quality the same way?")
    print("=" * 104)
    print(f"  {'corpus':8s} {'ref':7s} " + " ".join(f"{lv:>28s}" for lv in ("t005", "t300", "anneal")))
    for c, ref, st in stats:
        if not st:
            print(f"  {c:8s} {ref:7s}  no matched-drift range on this corpus")
            continue
        cells = []
        for lv in ("t005", "t300", "anneal"):
            if lv in st:
                dp, dq, q = st[lv]
                cells.append(f"dPIP {dp:+6.1%} dq {dq:+.3f} q {q:.3f}")
            else:
                cells.append("-")
        print(f"  {c:8s} {ref:7s} " + " ".join(f"{x:>28s}" for x in cells))
    print("\n  reading: t300 should show dPIP far below zero while dq stays near zero (a real stabiliser);")
    print("           anneal should reach a similar dPIP with a much larger negative dq (dominated by t300);")
    print("           t005 should sit near dq 0 to positive and dPIP positive (the quality end).")
    print("           The claim survives only if that pattern holds on all three corpora.")


def print_j(rows, s0, fz):
    """Probe J: probe H's four fixed temperatures AND probe I's twelve scale-relative twins, on one corpus.

    Written after emotion turned out to have no quality headroom (A54): the point of the third corpus is to be
    able to see a quality difference at all. So the untrained encoder is measured first and printed before any
    claim, and the analysis refuses to read a quality verdict off a flat corpus.
    """
    h = [r for r in rows if r.get("part") == "H"]
    it = [r for r in rows if r.get("part") == "I"]
    print("\n" + "#" * 104)
    print(f"PROBE J · {CORPUS} · the big test and the scale-relative twins on ONE corpus · {len(rows)} arms")
    print("#" * 104)
    print(f"frozen encoder, no training at all: class-NN {fz['cnn']:.3f} · nDCG@10 {fz['ndcg']:.3f} · "
          f"r@100 {fz['recall']:.3f} · effective rank {fz['rank']:.0f}")
    cn = [r["cnn"] for r in rows]
    spread, room = max(cn) - min(cn), max(cn) - fz["cnn"]
    print(f"quality headroom: trained arms span {min(cn):.3f}-{max(cn):.3f} (spread {spread:.3f}); "
          f"best arm {room:+.3f} vs the untrained encoder")
    flat = spread < 0.02
    if flat:
        print("  !! FLAT CORPUS: quality barely responds to any knob. Like emotion, it can test the SPREAD axis")
        print("     only -- no quality claim may be read off it, in either direction.")
    else:
        print(f"  RESPONSIVE CORPUS: quality moves {spread:.3f} across these arms and the knobs reorder it, so a")
        print(f"  matched-drift quality comparison on this corpus means something.")

    print("\n" + "=" * 104)
    print("PART 1 · the big test, four fixed temperatures (probe H's arms, this corpus only)")
    print("=" * 104)
    print_sweep(h, ref="t050")
    _, ref_h, st = _matched_stats(h, "t050")
    if not st:
        print("\n  no common drift range between the four fixed temperatures: no matched-drift claim here.")
    else:
        print(f"\n  --- replication cells for THIS corpus, at matched drift, reference {ref_h} ---")
        for lev in ("t005", "t050", "t300", "anneal"):
            if lev not in st:
                continue
            dp, dq, q = st[lev]
            if lev == ref_h:
                print(f"    {lev:7s} reference                                  q {q:.3f}")
                continue
            verdict = ("GENUINE STABILISER" if dp <= -0.10 and dq >= -0.005 else
                       "STABILITY BOUGHT WITH QUALITY" if dp <= -0.10 else
                       "SAME AS TRAINING LESS" if abs(dp) < 0.10 else "HURTS")
            print(f"    {lev:7s} dPIP {dp:+7.1%}  dclass-NN {dq:+.3f}  q {q:.3f}  => {verdict}")

    print("\n" + "=" * 104)
    print("PART 2 · scale-relative temperature: alpha = T / median|sim| (probe I's twelve twins)")
    print("=" * 104)
    print(f"  median |sim| of this corpus, frozen encoder, one batch: {s0:.4f}")
    for a in ALPHAS_I:
        print(f"    alpha {a:<7} -> T at init {a * s0:.4f}   (on agnews, alpha {a:<7} -> T {a * 0.40:.4f})")
    by = {}
    for r in it:
        by.setdefault(r["lever"], []).append(r)
    print("\n  paired: each _on twin against its own _off twin, at matched drift inside THEIR common range")
    print(f"  {'alpha':>7s}  {'dPIP':>8s}  {'dclass-NN':>9s}  verdict")
    for a in ALPHAS_I:
        off, on = f"a{a}_off", f"a{a}_on"
        if off not in by or on not in by:
            continue
        xo = sorted(r["drift"] for r in by[off])
        xn = sorted(r["drift"] for r in by[on])
        # _matched_stats over the pair only: the common range must be theirs, not the whole sweep's
        _, _, stp = _matched_stats(by[off] + by[on], ref=off)
        if not stp or on not in stp:
            print(f"  {a:7.4f}  {'-':>8s}  {'-':>9s}  windows do not overlap "
                  f"(off {xo[0]:.4f}-{xo[-1]:.4f}, on {xn[0]:.4f}-{xn[-1]:.4f}) -> no claim")
            continue
        dp, dq, q = stp[on]
        verdict = ("adaptive HELPS: same drift, less spread, quality kept" if dp <= -0.10 and dq >= -0.005 else
                   "adaptive costs quality" if dp <= -0.10 else
                   "adds nothing: the twin lands on the same place" if abs(dp) < 0.10 else
                   "adaptive HURTS: more spread at the same drift")
        print(f"  {a:7.4f}  {dp:+8.1%}  {dq:+9.3f}  {verdict}"
              f"   (off drift {xo[0]:.3f}-{xo[-1]:.3f}, on {xn[0]:.3f}-{xn[-1]:.3f})")

    print("\n" + "=" * 104)
    print("PART 3 · is the frontier in T or in alpha?")
    print("=" * 104)

    def _family(rs, tag):
        """Non-dominated levers of one family at ITS own matched drift, labelled in alpha units.

        Not a pooled frontier over all 24 arms: inside one lever the three learning rates trace the same curve,
        so pooling would just list that curve three times and call it a frontier.
        """
        by2 = {}
        for r in rs:
            by2.setdefault(r["lever"], []).append(r)
        if len(by2) < 2:
            return
        lo = max(_curve(v, "pip")[0].min() for v in by2.values())
        hi = min(_curve(v, "pip")[0].max() for v in by2.values())
        if hi <= lo:
            print(f"  {tag}: its levers share no common drift range -> no frontier, no claim")
            return
        t = lo + (hi - lo) * 0.5
        pts = []
        for lev, rr in by2.items():
            pv, qv = _at(rr, "pip", t), _at(rr, "cnn", t)
            if pv is None or qv is None:
                continue
            pts.append((float(np.median([r["alpha"] for r in rr])), lev, pv, qv))
        if not pts:
            return
        dom = [x for x in pts if not any(y[2] <= x[2] and y[3] >= x[3] and (y[2] < x[2] or y[3] > x[3])
                                         for y in pts if y is not x)]
        print(f"  {tag}: at matched drift {t:.4f} (its own common range {lo:.4f}-{hi:.4f})")
        for al, lev, pv, qv in sorted(dom, key=lambda z: -z[3]):
            print(f"    alpha {al:7.4f}  T_init {al * s0:6.4f}  {lev:9s}  q {qv:.3f}  PIP {pv:.4f}")
        print(f"    -> quality end at alpha {max(dom, key=lambda z: z[3])[0]:.4f} · "
              f"stability end at alpha {min(dom, key=lambda z: z[2])[0]:.4f}")

    _family(h, "fixed-T family (probe H's four objectives)")
    _family(it, "alpha family (probe I's six twins)")

    # each alpha pair is matched against itself, so this table survives even when the six levers share no
    # common window -- but the three rows then sit at different drifts: compare their ORDERING, not their levels
    by2 = {}
    for r in it:
        by2.setdefault(r["lever"], []).append(r)
    pts2 = []
    for a in ALPHAS_I:
        off, on = f"a{a}_off", f"a{a}_on"
        if off not in by2 or on not in by2:
            continue
        lo = max(_curve(by2[off], "pip")[0].min(), _curve(by2[on], "pip")[0].min())
        hi = min(_curve(by2[off], "pip")[0].max(), _curve(by2[on], "pip")[0].max())
        if hi <= lo:
            continue
        t = lo + (hi - lo) * 0.5
        po, qo = _at(by2[off], "pip", t), _at(by2[off], "cnn", t)
        pn, qn = _at(by2[on], "pip", t), _at(by2[on], "cnn", t)
        if None not in (po, qo, pn, qn):
            pts2.append((a, t, po, qo, pn, qn))
    if pts2:
        print(f"\n  each alpha pair at ITS own matched drift (off vs on twins):")
        print(f"    {'alpha':>7s} {'T_init':>7s} {'drift':>7s}  {'off PIP':>8s} {'off q':>6s}  "
              f"{'on PIP':>8s} {'on q':>6s}")
        for a, t, po, qo, pn, qn in pts2:
            print(f"    {a:7.4f} {a * s0:7.4f} {t:7.4f}  {po:8.4f} {qo:6.3f}  {pn:8.4f} {qn:6.3f}")
        if len(pts2) > 1 and max(x[1] for x in pts2) - min(x[1] for x in pts2) > 0.02:
            print("    !! those rows sit at different drifts -- read the ordering, not the levels")
    print("\n  portability test: on agnews the quality end sat at alpha 0.0125 (T=0.005) and the stability end")
    print("  at alpha 0.750 (T=0.30). If this corpus reproduces BOTH alpha ends, the knob is alpha. If the alpha")
    print("  ends move a lot with the corpus while the T ends stay put, T was the honest parameterisation.")
    print(f"\n  honest limit: alpha and T differ only by this corpus's scale ({s0:.3f}) against agnews's 0.400.")
    print(f"  With a scale ratio of {s0 / 0.40:.2f}x this run cannot separate the two parameterisations -- it can")
    print("  only fail to contradict them. A real portability test needs a corpus whose scale is far from 0.40.")
    if flat:
        print("\n  !! and this corpus is FLAT, so read PART 3 as a spread-footprint statement only.")
    print("\nreading: PART 1 should reproduce probe H's pattern (soft stabilises with no quality cost); PART 2")
    print("         should show whether re-reading the scale every step beats freezing it at init; PART 3 says")
    print("         whether the knob is really alpha or just T.")


def print_sweep(rows, ref=None):
    print("\n" + "=" * 120)
    print(f"{'arm':20s} {'lever':8s} {'lr*1e6':>7s} {'Tbar':>6s} {'Tend':>6s} {'PIP':>7s} {'class-NN':>9s} "
          f"{'nDCG@10':>8s} {'r@100':>6s} {'drift':>7s} {'nan':>4s} {'s':>4s}")
    print("=" * 120)
    for r in rows:
        print(f"{r['arm']:20s} {r['lever']:8s} {r['lr'] * 1e6:7.1f} {r['temp_mean']:6.3f} "
              f"{r.get('temp_end') or 0:6.3f} {r['pip']:7.4f} "
              f"{r['cnn']:9.3f} {r['ndcg']:8.3f} {r['recall']:6.3f} {r['drift']:7.4f} "
              f"{r.get('nan_steps', 0):4.0f} {r['secs']:4.0f}")
    if any(r.get("nan_steps", 0) for r in rows):
        print("  !! some arms had non-finite loss steps (skipped, not applied): read those rows with care")
    analyse_sweep(rows)


def _copy_block(rows, tag):
    print("\nCOPY_BLOCK")
    print(json.dumps({"probe": tag, "corpus": CORPUS, "source": SOURCE.get(CORPUS, CORPUS),
                      "seeds": list(SEEDS), "rows": rows}, default=float))
    f = OUT / f"probe_{tag}_{CORPUS}.json"
    f.write_text(json.dumps({"probe": tag, "corpus": CORPUS, "rows": rows}, indent=1, default=float))
    print(f"\nwrote {f}")


def main():
    corpus = load_corpus(CORPUS)
    rows = []
    if PROBE == "A":
        print("\n=== PROBE A · temperature: optimum and quality cost · 150 steps · lr 3e-5 · seeds 11-13 ===")
        for arm in ARMS_A:
            rows.append(measure(corpus, arm, TEST_STEPS, 3e-5))
    elif PROBE == "B":
        print("\n=== PROBE B · does the ordering effect grow with the budget · seeds 11-13 ===")
        for steps in (100, 200, 400):
            for arm in ARMS_B:
                rows.append(measure(corpus, {**arm, "name": f"{arm['name']}_s{steps}"}, steps, 3e-5))
    elif PROBE == "C":
        print("\n=== PROBE C · step size · 150 steps · seeds 11-13 ===")
        for arm in ARMS_C:
            rows.append(measure(corpus, arm, 150, arm["lr"]))
    elif PROBE == "D":
        print("\n=== PROBE D · variance reduction vs objective smoothing · 150 steps · lr 3e-5 · seeds 11-13 ===")
        for arm in ARMS_D:
            rows.append(measure(corpus, arm, 150, 3e-5))
        rows.append(measure(corpus, dict(name="D_early40", temp="const", t0=0.05), 40, 3e-5))
    elif PROBE == "H":
        for name in H_CORPORA:
            globals()["CORPUS"] = name      # measure() reads CORPUS for its cache names and frozen anchor
            try:
                corpus = load_corpus(name)
            except Exception as e:          # a corpus that will not download must not cost us the other two
                print(f"  !! corpus {name} unavailable ({type(e).__name__}: {e}) -> skipped")
                continue
            for lev, kw, lrs, steps in _sel_sweep("H"):
                for lr in lrs:
                    rows.append({**measure(corpus, dict(name=f"{lev}_lr{int(round(lr * 1e6))}", **kw),
                                           int(steps or TEST_STEPS), lr),
                                 "lever": lev, "corpus": name})
        print_h(rows)
        _copy_block(rows, "H")
        return
    elif PROBE == "J":
        # Probe J = probe H's twelve fixed-temperature arms AND probe I's twelve scale-relative twins, on ONE
        # corpus that has quality headroom. Written because emotion could not show a quality difference at all
        # (A54), and because the two questions are cheap once the encoder is already warm.
        hspec = _sel_sweep("H")
        n_arms = sum(len(lrs) for _, _, lrs, _ in hspec) + len(ALPHAS_I) * 2 * len(LRS_I)
        print(f"\n=== PROBE J · {CORPUS} · big test + scale-relative twins · {TEST_STEPS} steps · "
              f"seeds {SEEDS} ===")
        print(f"  {n_arms} arms x {len(SEEDS)} seeds; on probe H's timing that is roughly "
              f"{n_arms * 35 / 60:.0f} min after the corpus download")
        tr_ids, tr_mask = enc_cached(corpus[0])
        Z0 = embed(_TEMPLATE, tr_ids[:BATCH], tr_mask[:BATCH])
        S0 = Z0 @ Z0.T
        offd = np.abs(S0[np.triu_indices(len(Z0), 1)])
        s0 = float(np.median(offd))
        print(f"  similarity scale of the frozen encoder (one batch of {len(Z0)}): median |sim| {s0:.4f}"
              f"  mean {offd.mean():.3f}  p90 {np.percentile(offd, 90):.3f}")
        fz = frozen_baseline(corpus)
        print(f"  frozen baseline: class-NN {fz['cnn']:.3f} · nDCG {fz['ndcg']:.3f} · r@100 {fz['recall']:.3f}")
        print("\n-- PART 1: four fixed temperatures (probe H's arms) --")
        for lev, kw, lrs, steps in hspec:
            for lr in lrs:
                st_ = int(steps or TEST_STEPS)
                nm = f"J_{lev}_lr{int(round(lr * 1e6))}"
                rows.append({**measure(corpus, dict(name=nm, **kw), st_, lr),
                             "lever": lev, "part": "H", "alpha": float(kw.get("t0", 0.05)) / s0})
        print("\n-- PART 2: the twelve scale-relative twins (probe I's arms) --")
        for a in ALPHAS_I:
            for mode, kw in (("off", dict(temp="const", t0=a * s0)), ("on", dict(temp="scaled", alpha=a))):
                lev = f"a{a}_{mode}"
                for lr in LRS_I:
                    nm = f"J_{lev}_lr{int(round(lr * 1e6))}"
                    rows.append({**measure(corpus, dict(name=nm, **kw), TEST_STEPS, lr),
                                 "lever": lev, "part": "I", "alpha": a})
        print_j(rows, s0, fz)
        _copy_block(rows, "J")
        return
    elif PROBE == "I":
        tr_ids, tr_mask = enc_cached(corpus[0])
        Z0 = embed(_TEMPLATE, tr_ids[:BATCH], tr_mask[:BATCH])
        S0 = Z0 @ Z0.T
        off = np.abs(S0[np.triu_indices(len(Z0), 1)])
        s0 = float(np.median(off))
        print(f"\n=== PROBE I · scale-relative temperature · {TEST_STEPS} steps · seeds {SEEDS} ===")
        print(f"  similarity scale of the frozen encoder (one batch of {len(Z0)}): median |sim| {s0:.4f}"
              f"  mean {off.mean():.3f}  p90 {np.percentile(off, 90):.3f}")
        print(f"  alpha = T / median|sim|.  _off fixes T at init (control); _on re-reads the scale every step.")
        levers = []
        for a in ALPHAS_I:
            levers.append((f"a{a}_off", dict(temp="const", t0=a * s0), LRS_I, None))
            levers.append((f"a{a}_on", dict(temp="scaled", alpha=a), LRS_I, None))
        for lev, kw, lrs, steps in levers:
            t_init = kw["t0"] if "t0" in kw else kw["alpha"] * s0   # not dict.get: its default is eager
            print(f"  lever {lev:9s} {kw}  -> T at init {t_init:.4f}  lr {list(lrs)}")
        for lev, kw, lrs, steps in levers:
            for lr in lrs:
                st = int(steps or TEST_STEPS)
                rows.append({**measure(corpus, dict(name=f"I_{lev}_lr{int(round(lr * 1e6))}", **kw), st, lr),
                             "lever": lev})
        print_sweep(rows)
        print("\nreading: compare each _on lever with its own _off twin at matched drift. If the _on twin keeps")
        print("more quality at the same PIP, holding sharpness constant through training beats a fixed")
        print("temperature. If the pairs coincide, the controller adds nothing and we say so.")
        _copy_block(rows, "I")
        return
    elif PROBE in ("E", "F", "G"):
        levers = _sel_sweep(PROBE)
        print(f"\n=== PROBE {PROBE} · drift-matched sweep · seeds {SEEDS} ===")
        for lev, kw, lrs, steps in levers:
            print(f"  lever {lev:8s} steps {steps or TEST_STEPS}  lr {list(lrs)}  {kw}")
        for lev, kw, lrs, steps in levers:
            for lr in lrs:
                st = int(steps or TEST_STEPS)
                nm = f"{PROBE}_{lev}_lr{int(round(lr * 1e6))}" + (f"_s{st}" if steps else "")
                rows.append({**measure(corpus, dict(name=nm, **kw), st, lr), "lever": lev})
        print_sweep(rows)
        _copy_block(rows, PROBE)
        return
    else:
        raise SystemExit(f"unknown probe {PROBE}")

    # ---------- print: wide table, then one JSON line ----------
    print("\n" + "=" * 112)
    print(f"{'arm':18s} {'T̄':>6s} {'PIP':>7s} {'class-NN':>9s} {'nDCG@10':>8s} {'r@100':>6s} "
          f"{'rank':>5s} {'drift':>6s} {'sat':>5s} {'s':>4s}")
    print("=" * 112)
    for r in rows:
        print(f"{r['arm']:18s} {r['temp_mean']:6.3f} {r['pip']:7.4f} {r['cnn']:9.3f} {r['ndcg']:8.3f} "
              f"{r['recall']:6.3f} {r['rank']:5.0f} {r['drift']:6.3f} {r['sat_frac']:5.0%} {r['secs']:4.0f}")

    # ---------- verdicts ----------
    ref = next((r for r in rows if r["arm"].endswith("base_t05") or r["arm"].endswith("_base")
                or r["arm"].endswith("lr3e5")), rows[0])
    print(f"\nreference: {ref['arm']}  PIP {ref['pip']:.4f}  class-NN {ref['cnn']:.3f}  nDCG {ref['ndcg']:.3f}")
    safe, unstable = [], []
    for r in rows:
        if r is ref:
            continue
        gp = (r["pip"] - ref["pip"]) / ref["pip"]
        dc, dn = r["cnn"] - ref["cnn"], r["ndcg"] - ref["ndcg"]
        keeps = dc >= -0.010 and dn >= -0.005
        print(f"  {r['arm']:18s} ΔPIP {gp:+7.1%}   Δclass-NN {dc:+.3f}   ΔnDCG {dn:+.3f}   "
              f"{'QUALITY-SAFE' if keeps else 'quality cost'}")
        (safe if keeps else unstable).append(r["arm"])
    # is every arm just buying stability with quality? fit class-NN on PIP and look at the residuals
    if len(rows) >= 4:
        x = np.array([r["pip"] for r in rows]); y = np.array([r["cnn"] for r in rows])
        slope, inter = np.polyfit(x, y, 1)
        pred = slope * x + inter
        resid = y - pred
        print(f"\ntrade-off line across {len(rows)} arms: class-NN = {inter:.3f} {slope:+.3f}*PIP  "
              f"(q = {np.corrcoef(np.argsort(np.argsort(x)), np.argsort(np.argsort(y)))[0, 1]:+.2f})")
        print("  arms ABOVE the line keep more quality than their PIP predicts: " + ", ".join(
            f"{r['arm']}({rr:+.3f})" for r, rr in sorted(zip(rows, resid), key=lambda t: -t[1])[:3]))
        print("  arms BELOW: " + ", ".join(
            f"{r['arm']}({rr:+.3f})" for r, rr in sorted(zip(rows, resid), key=lambda t: t[1])[:2]))
    print(f"\nquality-safe: {', '.join(safe) or 'none'}")
    print(f"quality cost: {', '.join(unstable) or 'none'}")

    _copy_block(rows, PROBE)


if __name__ == "__main__":
    t0 = time.time()
    main()
    print(f"total {time.time() - t0:.0f}s")
