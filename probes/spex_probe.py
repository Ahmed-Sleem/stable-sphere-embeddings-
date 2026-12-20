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
# | `J` | **The big test + exact adaptive twins** on one corpus, with a headroom gate that refuses a flat corpus | ~14 min |
# | `K` | **Which corpus has headroom, and what temperature does the frozen encoder predict?** screens candidates, then computes the scale-free rule — trains nothing for the rule | ~6 min |
#
# Everything is measured on **agnews** (fast, 4 classes, real text). Every arm is the same budget as every other arm
# in its probe. Output ends with `COPY_BLOCK` — one line of JSON — which is all I need back.
#
# What is measured: PIP = mean pairwise distance between the Gram matrices of two runs of the same recipe, divided
# by the Norm of the pretrained Gram (0 = runs agree). Beside it, class-NN purity, nDCG@10, recall@100, effective
# rank and drift, because PIP alone can be bought by destroying the embedding.

# %%
import json, math, os, sys, time, warnings, zlib
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

PROBE = os.environ.get("PROBE", "A")   # "A" | ... | "I" | "J" | "M" | "N" | "G2"
CORPUS = os.environ.get("PROBE_CORPUS", "agnews")    # "agnews" | "emotion" | "20ng" | "yelp"

warnings.filterwarnings("ignore")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")

DEV = [f"cuda:{i}" for i in range(min(2, torch.cuda.device_count()))] or ["cpu"]
OUT = Path("/kaggle/working/spex_probe" if Path("/kaggle").exists() else "./spex_probe")
OUT.mkdir(parents=True, exist_ok=True)
print(f"torch {torch.__version__} · devices {DEV} · probe {PROBE}"
      + ("" if PROBE == "K" else f" · corpus {CORPUS}"))
if not torch.cuda.is_available() and os.environ.get("ALLOW_CPU") != "1":
    raise SystemExit(
        "\n!! NO GPU: this session has " + str(torch.__version__) + " and no CUDA device. Every probe here trains\n"
        "   real arms; on CPU that is hours, and the seeding guarantees do not hold either ('per-device seeding:\n"
        "   NONE' above is the same symptom). In Kaggle: Settings -> Accelerator -> GPU T4 x2, then re-run.\n"
        "   Set ALLOW_CPU=1 only for a smoke test of the plumbing -- its numbers must never be quoted.")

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


def _hf_texts(paths, min_len=40, limit=20000, hint="label"):
    """Load a text-classification corpus from the Hub without trusting its column names.

    The label column is FOUND, not assumed: the hinted name if it carries 2-40 distinct values, otherwise the
    first column that does. Everything else becomes text. This is what a stale two-run argument about column
    names cost us -- dbpedia_14's mirror does not spell its label the way the canonical dataset does, and a
    guessed column silently produced a ONE-CLASS corpus that scored as "flat".
    """
    from datasets import load_dataset
    last = None
    for path in (paths if isinstance(paths, (list, tuple)) else [paths]):
        try:
            ds = load_dataset(path, split=f"train[:{limit}]")
            cols = list(ds.column_names)
            raw = list(ds)
            step = max(1, len(raw) // 2000)
            sample = raw[::step][:2000]      # spread out: a corpus sorted by label would look single-class
            pick = None
            for c in ([hint] if hint in cols else []) + [c for c in cols if c != hint]:
                vals = {str(r[c]) for r in sample}
                if 2 <= len(vals) <= 40 and all(len(v) <= 80 for v in vals):
                    pick = (c, vals)
                    break
            print(f"    {path}: columns {cols}")
            if pick is None:
                raise ValueError(f"no column with 2-40 distinct short values among {cols}")
            lk, vals = pick
            m = {v: i for i, v in enumerate(sorted(vals))}
            tks = [c for c in cols if c != lk]
            out = []
            for r in raw:
                t = " ".join(str(r[c]) for c in tks if r[c] is not None).strip()
                if len(t) >= min_len:
                    out.append((t, m[str(r[lk])]))
            print(f"    {path}: label <- '{lk}' ({len(vals)} classes), text <- {'+'.join(tks)} :: {len(out)} rows")
            if out:
                return out, path
        except Exception as e:
            last = e
            print(f"    {path}: {type(e).__name__}: {str(e)[:120]}")
    raise RuntimeError(f"no working dataset for {paths}: {last}")


def load_corpus(name):
    p = OUT / f"corpus_v3_{name}.json"          # v3: caches written by older loaders cannot be trusted
    if p.exists():
        d = json.loads(p.read_text())
        if len(set(d["ay"])) >= 2:
            return d["train"], d["anchor"], d["query"], np.asarray(d["ay"]), np.asarray(d["qy"])
        print(f"  !! stale cache for {name} holds {len(set(d['ay']))} class(es) -- re-loading from scratch")
        p.unlink()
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
    elif name == "dbpedia14":
        texts, src = _hf_texts(["fancyzhx/dbpedia_14", "dbpedia_14", "SetFit/dbpedia_14"], hint="label")
        SOURCE[name] = f"{src} · title + content, 14 topic classes"
        print(f"  dbpedia14 <- {src}: {len(texts)} usable rows")
    elif name == "trec":
        texts, src = _hf_texts(["fancyzhx/trec", "CogComp/trec", "trec"], min_len=15, limit=6000,
                               hint="coarse_label")
        SOURCE[name] = f"{src} · 6-way coarse question type"
        print(f"  trec <- {src}: {len(texts)} usable rows")
    elif name == "tweetemo":
        texts, src = _hf_texts(["cardiffnlp/tweet_eval"], min_len=15, limit=20000, hint="label")
        SOURCE[name] = f"{src} · 4-way affect (config-dependent)"
    elif name == "bbc":
        texts, src = _hf_texts(["SetFit/bbc-news", "fancyzhx/bbc"], min_len=80, limit=20000, hint="label")
        SOURCE[name] = f"{src} · 5 news categories"
    elif name == "yahoo":
        texts, src = _hf_texts(["fancyzhx/yahoo_answers_topics", "yahoo_answers_topics"], min_len=25,
                               hint="topic")
        SOURCE[name] = f"{src} · 10 topic classes"
        print(f"  yahoo <- {src}: {len(texts)} usable rows")
    else:
        from sklearn.datasets import fetch_20newsgroups
        cats = ["comp.graphics", "rec.sport.baseball", "sci.med", "talk.politics.guns", "rec.autos", "sci.space"]
        d = fetch_20newsgroups(subset="all", categories=cats, remove=("headers", "footers", "quotes"))
        texts = [(t, int(y)) for t, y in zip(d.data, d.target) if isinstance(t, str) and len(t.strip()) >= 40]
    rng = np.random.default_rng(0)
    need = N_TRAIN + N_ANCHOR + N_QUERY
    if len(texts) < need:
        # bbc-news has 1225 rows. Slicing 3000/600/150 out of it left the anchor and query sets EMPTY, which then
        # reported "0 classes" and looked like a loader fault. Scale the split and say so.
        sc = len(texts) / need
        n_tr = max(50, int(N_TRAIN * sc))
        n_an = max(30, int(N_ANCHOR * sc))
        n_q = max(20, len(texts) - n_tr - n_an)
        print(f"  !! only {len(texts)} rows for a {need}-row split: using {n_tr}/{n_an}/{n_q} instead")
    else:
        n_tr, n_an, n_q = N_TRAIN, N_ANCHOR, N_QUERY
    idx = rng.permutation(len(texts))[: n_tr + n_an + n_q]
    a, b, c = idx[:n_tr], idx[n_tr:n_tr + n_an], idx[n_tr + n_an:]
    train = [texts[i][0] for i in a]
    anchor = [texts[i][0] for i in b]
    query = [texts[i][0] for i in c]
    ay = np.asarray([texts[i][1] for i in b])
    qy = np.asarray([texts[i][1] for i in c])
    n_cls = len(np.unique(np.concatenate([ay, qy])))
    if n_cls < 2:
        raise ValueError(f"{name}: {n_cls} class(es) after loading -- loader bug, not a flat corpus")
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
    """Seed ONE device's RNG. Returns "generator", "manual" or None -- the difference is reported, not hidden.

    `torch.cuda.default_generators` only exists once the device context does, so probing it before `cuda.init()`
    made this return False on some runs and True on others of the same image. That flakiness decides whether two
    seeds are comparable at all, so the init is now explicit.
    """
    try:
        torch.cuda.init()
    except Exception:
        pass
    for g in (lambda: torch.cuda.default_generators[i], lambda: torch.cuda.random.default_generators[i]):
        try:
            g().manual_seed(int(s))
            return "generator"
        except Exception:
            continue
    try:                                     # fallback: current-device seed inside a device context
        with torch.cuda.device(i):
            torch.cuda.manual_seed(int(s))
        return "manual"
    except Exception:
        return None


_how = seed_device(0, 1) if torch.cuda.is_available() else ("manual" if torch.manual_seed(1) is None else None)
SEED_OK = bool(_how)
print(f"per-device seeding: {_how or 'NONE'}"
      + ("" if _how == "generator" else
         ("  (per-device context; a seed may not follow its device)" if _how == "manual" else
          "  !! no per-device generator: seeds are not isolated")))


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
        self.clip = 0                       # steps where the adaptive T was clipped to TBAND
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
                t_raw = float(self.alpha * sd.masked_select(keep).abs().median())
            t = float(min(max(t_raw, TBAND[0]), TBAND[1]))
            if t != t_raw:                  # a floored/ceilinged step is NOT the controller's choice (A55)
                self.clip += 1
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
        outs.append({"Za": A, "Zq": Q, "temps": r.temps, "secs": 0.0, "sat": r.sat, "nan": r.nan,
                     "clip": r.clip})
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

    Za, Zq, temps, secs, sats, nans, clips = {}, {}, [], [], [], [], []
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
            clips.append(float(z["clip"]) if "clip" in z else 0.0)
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
                                    secs=wall, sat=o["sat"], nan=o["nan"], clip=o["clip"])
                Za[s], Zq[s] = o["Za"], o["Zq"]
                temps += [float(x) for x in o["temps"]]
                secs.append(wall)
                sats.append(float(o["sat"]))
                nans.append(float(o["nan"]))
                clips.append(float(o["clip"]))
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
                clip_frac=float(np.sum(clips) / max(1.0, len(clips) * steps)),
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
        # The joint window is empty. That is a property of the sweep, not of the question: yelp's t300 arms
        # start at drift 0.183 while its t005 arms stop at 0.186, so a four-way comparison is impossible but
        # t300-vs-t005 at 0.184 is a perfectly good measurement. Compare pairs, and label them.
        print(f"\n--- matched drift: NO joint range -> pairwise comparison against {ref} ---")
        print("  (each row uses the window it shares with the reference; windows differ, so do not read")
        print("   the rows as if they sat at one drift)")
        print(f"  {'lever':10s} {'window':>17s} {'dPIP':>9s} {'dclass-NN':>10s}")
        for lev, rs in by.items():
            if lev == ref:
                continue
            lo2 = max(_curve(rs, "pip")[0].min(), _curve(by[ref], "pip")[0].min())
            hi2 = min(_curve(rs, "pip")[0].max(), _curve(by[ref], "pip")[0].max())
            if hi2 <= lo2:
                print(f"  {lev:10s} {'no overlap':>17s}")
                continue
            tg = [lo2 + (hi2 - lo2) * f for f in (0.25, 0.5, 0.75)]
            dp, dq = [], []
            for t in tg:
                a, b = _at(rs, "pip", t), _at(by[ref], "pip", t)
                qa, qb = _at(rs, "cnn", t), _at(by[ref], "cnn", t)
                if None in (a, b, qa, qb):
                    continue
                dp.append((a - b) / max(b, 1e-9))
                dq.append(qa - qb)
            if dp:
                print(f"  {lev:10s} {lo2:7.4f}-{hi2:7.4f} {float(np.median(dp)):+9.1%} "
                      f"{float(np.median(dq)):+10.3f}")
        print("  a pairwise row that sits on a temperature's own measured points is stronger evidence than an")
        print("  interpolated four-way row -- check the window width before trusting either.")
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
        # No joint window: fall back to pairs against the reference and say so. Returning None here would
        # print "no matched-drift claim" while the pairwise table above it has just printed one.
        out = {}
        for lev, rs in by.items():
            if lev == ref:
                continue
            lo2 = max(_curve(rs, "pip")[0].min(), _curve(by[ref], "pip")[0].min())
            hi2 = min(_curve(rs, "pip")[0].max(), _curve(by[ref], "pip")[0].max())
            if hi2 <= lo2:
                continue
            dp, dq, qs = [], [], []
            for t in [lo2 + (hi2 - lo2) * f for f in (0.25, 0.5, 0.75)]:
                v, b = _at(rs, "pip", t), _at(by[ref], "pip", t)
                q, qb = _at(rs, "cnn", t), _at(by[ref], "cnn", t)
                if None in (v, b, q, qb):
                    continue
                dp.append((v - b) / max(b, 1e-9)); dq.append(q - qb); qs.append(q)
            if dp:
                out[lev] = (float(np.median(dp)), float(np.median(dq)), float(np.median(qs)))
        return by, ref, (out or None)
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
    """Probe J: probe H's four fixed temperatures AND an adaptive twin of each one, on a corpus with headroom.

    Written after emotion turned out to have no quality headroom (A54) and after probe I showed its own
    scale-relative grid was miscalibrated twice (A55): the assumed scale was 6x the measured one, and the arrow
    of that error pushed half the arms onto the TBAND floor, where "adaptive" silently meant "constant 0.005".
    So the twins here are EXACT -- same initial T, same lr, same data -- and the share of steps the controller
    spent pinned at a bound is printed next to the verdict that depends on it.
    """
    h = [r for r in rows if r.get("part") == "H"]
    it = [r for r in rows if r.get("part") == "I"]
    print("\n" + "#" * 104)
    print(f"PROBE J · {CORPUS} · the big test and exact adaptive twins on ONE corpus · {len(rows)} arms")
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
        print("\n  no common drift range between the four fixed temperatures, and no pair overlaps either:")
        print("  no matched-drift claim here.")
    else:
        lo_all = max(_curve(rs, "pip")[0].min() for rs in _matched_stats(h, "t050")[0].values())
        hi_all = min(_curve(rs, "pip")[0].max() for rs in _matched_stats(h, "t050")[0].values())
        if hi_all <= lo_all:
            print("\n  (no joint window: the cells below are PAIRWISE -- each row uses only the drift range it")
            print("   shares with the reference, so rows are not on one common drift and must not be added up)")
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
    print("PART 2 · exact adaptive twins: same initial T, same lr, same data -- only the controller differs")
    print("=" * 104)
    byh, byi = {}, {}
    for r in h:
        byh.setdefault(r["lever"], []).append(r)
    for r in it:
        byi.setdefault(r["lever"], []).append(r)
    print(f"  alpha = T_init / median|sim|, so each twin starts at exactly its fixed arm's temperature.")
    print(f"  median |sim| of this corpus at init: {s0:.4f}   ->   alpha: "
          + ", ".join(f"T {t:.3f} -> {t / s0:.3f}" for t in (0.005, 0.05, 0.30)))
    print(f"\n  {'twin':7s} {'T_init':>7s} {'off Tbar':>9s} {'on Tbar':>8s} {'on Tend':>8s} {'floored':>8s} "
          f"{'dPIP':>8s} {'dclass-NN':>9s}  verdict")
    for lev in ("t005", "t050", "t300"):
        on = f"{lev}_on"
        if lev not in byh or on not in byi:
            continue
        off_rs, on_rs = byh[lev], byi[on]
        t_init = float(np.median([r["temp_mean"] for r in off_rs]))
        on_bar = float(np.median([r["temp_mean"] for r in on_rs if r["temp_mean"] is not None]))
        on_end = float(np.median([r["temp_end"] for r in on_rs if r.get("temp_end") is not None]))
        clip = float(np.median([r.get("clip_frac", 0.0) for r in on_rs]))
        _, _, stp = _matched_stats(off_rs + on_rs, ref=lev)   # the pair's OWN common drift range
        if not stp or on not in stp:
            print(f"  {lev:7s} {t_init:7.4f} {t_init:9.4f} {on_bar:8.4f} {on_end:8.4f} {clip:8.0%} "
                  f"{'-':>8s} {'-':>9s}  windows do not overlap -> no claim")
            continue
        dp, dq, _q = stp[on]
        verdict = ("adaptive twin WINS: less spread at the same drift, quality kept" if dp <= -0.10 and dq >= -0.005
                   else "adaptive twin wins spread, pays quality" if dp <= -0.10
                   else "adds nothing: the twin lands where its control lands" if abs(dp) < 0.10
                   else "adaptive twin HURTS: more spread at the same drift")
        print(f"  {lev:7s} {t_init:7.4f} {t_init:9.4f} {on_bar:8.4f} {on_end:8.4f} {clip:8.0%} "
              f"{dp:+8.1%} {dq:+9.3f}  {verdict}")
        if clip > 0.25:
            print(f"          !! {clip:.0%} of this twin's steps were pinned at the TBAND floor: its temperature is")
            print(f"             not the controller's choice, so this row measures a temperature change, not")
            print(f"             adaptivity. Do not quote it as an adaptive win (A55).")
        elif abs(on_bar - t_init) / max(t_init, 1e-9) > 0.5:
            print(f"          !! the twin's own temperature moved {on_bar / t_init:.1f}x from its start, so this")
            print(f"             row confounds 'held sharpness' with 'softer temperature'. One number, two causes.")

    print("\n  reading: a twin only counts as evidence for adaptivity if it wins at matched drift, spends little")
    print("  of its run pinned at a bound, AND does not drift far from its starting temperature. Those three")
    print("  conditions are printed side by side above precisely so they cannot be reported apart.")
    if flat:
        print("\n  !! and this corpus is FLAT, so read PART 2 as a spread-footprint statement only.")
    print("\nreading: PART 1 should reproduce probe H's pattern (soft stabilises with no quality cost); PART 2")
    print("         says whether re-reading the similarity scale every step beats freezing it at init.")


# %% ---------------------------------------------------------------------------------------------
# PROBE K · the headroom screen + the scale-free temperature rule.
#   0: which candidate corpus can carry a QUALITY claim (measured, not assumed)?
#   1: what temperature does the rule predict there, computed on the frozen encoder alone?
#   2: does the rule reproduce the one ladder whose optimum we already measured (agnews, probe G)?
# trec used to be a candidate: the Hub no longer serves script-based datasets, so it is replaced by yahoo.
K_CANDIDATES = [c.strip() for c in os.environ.get("PROBE_CANDIDATES", "dbpedia14,yahoo").split(",") if c.strip()]
K_LEVERS = (("t005", "const", 0.005), ("t050", "const", 0.050), ("t300", "const", 0.300))
K_LR = {"t005": 3e-5, "t050": 3e-5, "t300": 8e-6}
K_KS = (4, 8, 12, 16, 20, 26, 30)
K_TGRID = (0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.3, 0.5, 1.0, 2.0)
# probe G, agnews: six temperatures measured at drift 0.1007 (docs/records/GPU_PROBES.md 8)
G_LADDER = [dict(lever="t005", t=0.005, pip=0.499, cnn=0.741), dict(lever="t010", t=0.010, pip=0.487, cnn=0.740),
            dict(lever="t020", t=0.020, pip=0.483, cnn=0.738), dict(lever="t050", t=0.050, pip=0.432, cnn=0.701),
            dict(lever="t100", t=0.100, pip=0.143, cnn=0.596), dict(lever="t300", t=0.300, pip=0.139, cnn=0.692)]
# ^ CORRECTED 2026-12-19: the last row read t=1.000 for a lever named t100. Probe G never ran T = 1.0 (its six
#   levers are 0.005 / 0.01 / 0.02 / 0.05 / 0.1 / 0.3, GPU_PROBES §12), and 0.596 is the T = 0.1 anomaly (§17, A50).
#   Probe N found it: it searched to T = 1.0 on the strength of this table, measured 0.756 there, and the
#   "ladder" had nothing to score it with. The neff column of the agnews ladder is still unverified (A66).
# The reference's grid gap: the ladder stops at T = 0.3 and probe N's own arms measured 0.729 at T = 0.5 against the
# ladder's 0.692 at 0.3, so the reference cannot score the answer it is asked to judge (A64). `PROBE="G2"` measures
# the missing levers at probe G's drift and seed count; its rows go here, verbatim, and probe N then scores against
# the widened reference. Empty means "the grid is still 0.005-0.3" and the probe says so out loud.
G_LADDER_EXT = [dict(lever="t500", t=0.5, pip=0.140, cnn=0.729),
                dict(lever="t800", t=0.8, pip=0.132, cnn=0.750),
                dict(lever="t1000", t=1.0, pip=0.131, cnn=0.756)]
# ^ PROBE="G2", agnews, 2026-12-19, drift 0.1007 (measured 0.1018 / 0.1027 / 0.1025), 3 seeds, 217 s. Class-NN rises
#   monotonically past the T = 0.1 dip and stops 0.04 above the frozen encoder (0.718) at the soft end. With these rows
#   the ladder's harmony argmax is T = 1.0 -- the soft EDGE -- at lam 0.2 / 0.5 / 1.0 / 2.0, so agnews has no interior
#   optimum and probe N's "interior argmax at 0.3" was an artefact of a grid that stopped at 0.3 (F38, A64).


def frozen_sims(corpus, n=None):
    """The frozen encoder's similarity matrix on one training batch -- the rule's only input."""
    n = int(n or BATCH)
    tr_ids, tr_mask = enc_cached(corpus[0])
    Z0 = embed(_TEMPLATE, tr_ids[:n], tr_mask[:n])
    return Z0 @ Z0.T


def _try_spex():
    """Import the shipped implementation of the rule, so the probe measures the package and not a copy."""
    root = Path(__file__).resolve().parent.parent
    for cand in (root, Path.cwd(), Path("/kaggle/working/spex_repo")):
        if (cand / "spex" / "harmony.py").exists():
            sys.path.insert(0, str(cand))
            break
    # A fresh clone reuses the same path, so a kernel that already imported `spex` keeps the OLD package in
    # sys.modules and silently runs the code that was cloned last time -- which is exactly what happened to probe N's
    # third run: new probe file, stale spex.select, an old pick printed as if it were new (A69). Purge, then import.
    stale = [k for k in list(sys.modules) if k == "spex" or k.startswith("spex.")]
    if stale:
        for k in stale:
            del sys.modules[k]
        print(f"  purged {len(stale)} cached spex module(s): a fresh clone must not be run through last run's code")
    try:
        from spex.harmony import neff, solve_temperature, ladder_harmony
    except Exception as e:
        print(f"  !! spex.harmony unavailable ({type(e).__name__}: {e})")
        print(f"  !! looked for spex/harmony.py under {root} -- clone the whole repository, not just this file")
        raise SystemExit(1)
    where = Path(sys.modules['spex'].__file__).parent
    print(f"  rule imported from {where}")
    try:                                    # a short hash, so a log says which code ran
        import hashlib
        h = hashlib.sha1((where / "select.py").read_bytes()).hexdigest()[:8]
        print(f"  spex/select.py sha1 {h}  (quote this when reporting a live run)")
    except Exception:
        pass
    return neff, solve_temperature, ladder_harmony


def probe_k():
    neff_fn, solve_fn, ladder_fn = _try_spex()
    print("\n" + "=" * 112)
    print("PROBE K · the headroom screen + the scale-free temperature rule")
    print("=" * 112)
    print("  one question: which corpus can carry a QUALITY claim, and what T does the frozen encoder predict?")
    print(f"  the rule: T* = the temperature at which the softmax keeps k effective negatives (neff),")
    print(f"  k in {', '.join(str(k) for k in K_KS)}. neff is scale-free, so one k should mean the same thing on")
    print("  corpora whose raw similarity scales differ 4x. Nothing trains for the rule -- only the screen does.")

    rows, info = [], {}
    saved_seeds = globals()["SEEDS"]
    globals()["SEEDS"] = tuple(saved_seeds[:2])          # a screen: 2 seeds, and it says so
    print("\n-- PART 0: headroom screen (3 arms x 2 seeds; a SCREEN, not a measurement) --")
    print(f"  {'corpus':11s} {'rows':>5s} {'cls':>4s} {'chance':>7s} {'frozen':>7s} {'trained span':>20s}  verdict")
    try:
        for name in K_CANDIDATES:
            globals()["CORPUS"] = name
            try:
                corpus = load_corpus(name)
            except Exception as e:
                print(f"  {name:11s} unavailable ({type(e).__name__}: {str(e)[:70]}) -> skipped")
                continue
            cls = len(np.unique(corpus[3]))
            if cls < 2:
                print(f"  {name:11s} !! {cls} class(es) -- the LOADER is wrong, not the corpus. Not scored.")
                print(f"  {'':11s}    a one-class label set makes class-NN 1.000 for every arm, which would")
                print(f"  {'':11s}    print as FLAT and be recorded as a flat dataset. Refused.")
                continue
            fz = frozen_baseline(corpus)
            arm_rows = []
            for lev, mode, t0 in K_LEVERS:
                arm_rows.append({**measure(corpus, dict(name=f"K_{lev}", temp=mode, t0=t0), TEST_STEPS, K_LR[lev]),
                                 "lever": lev, "corpus": name})
            cnns = [r["cnn"] for r in arm_rows]
            span = max(cnns) - min(cnns)
            best_vs_frozen = max(cnns) - fz["cnn"]
            flat = span < 0.02 or best_vs_frozen < 0.015
            verdict = "FLAT -- spread axis only" if flat else "HEADROOM"
            print(f"  {name:11s} {len(corpus[0]):5d} {cls:4d} {1 / cls:7.3f} {fz['cnn']:7.3f} "
                  f"{min(cnns):.3f}-{max(cnns):.3f} ({span:+.3f})  {verdict}")
            rows += arm_rows
            info[name] = dict(corpus=corpus, frozen=fz, flat=flat, span=span,
                              best_vs_frozen=best_vs_frozen, cnns=cnns)
    finally:
        globals()["SEEDS"] = saved_seeds

    if not info:
        print("\n  no candidate loaded -- nothing to compare. Re-run with PROBE_CANDIDATES=<a,b>.")
        _copy_block(rows, "K")
        return

    print("\n-- PART 1: the rule on the frozen encoder alone (milliseconds, no training) --")
    print(f"  {'corpus':11s} " + " ".join(f"{('neff@' + format(t, 'g')):>9s}" for t in K_TGRID)
          + f" {'T_unif':>7s}")
    for name, d in info.items():
        S = frozen_sims(d["corpus"])
        n_ = S.shape[0]
        curve = [neff_fn(S, t) for t in K_TGRID]
        t_unif, _, sat = solve_fn(S, 0.99 * (n_ - 1), hi=8.0)
        d["sims"], d["neff_curve"], d["t_unif"] = S, curve, t_unif
        print(f"  {name:11s} " + " ".join(f"{v:9.2f}" for v in curve)
              + f" {t_unif:7.3f}" + (" (sat)" if sat else ""))
    print(f"  ceiling for a batch of {BATCH}: neff can never exceed B-1 = {BATCH - 1}. A rule that parks at")
    print("  the ceiling carries no information about which temperature to pick -- flagged below, not hidden.")

    print(f"\n  predicted T* per corpus (sat = the target is unreachable inside [0.005, 4]) --")
    print(f"  {'corpus':11s} " + " ".join(f"{('k=' + str(k)):>10s}" for k in K_KS))
    for name, d in info.items():
        cells = []
        for k in K_KS:
            t, ach, sat = solve_fn(d["sims"], k)
            cells.append(f"{t:8.3f}{'*' if sat else ' '}")
            d.setdefault("pred", {})[k] = (t, ach, sat)
        print(f"  {name:11s} " + " ".join(cells))

    print("\n-- PART 2: the one constant the method ships, and what it predicts for the candidates --")
    # The constant comes from a ladder whose optimum was MEASURED (probe G, agnews). Using it to predict
    # agnews would be circular -- solve(neff_agnews = k*) equals the T that k* was computed at, by
    # construction. The claim under test is that one constant TRANSFERS to a corpus it never saw.
    k_star = None
    try:
        S_ag = frozen_sims(load_corpus("agnews"))
        n_ag = S_ag.shape[0]
        print("  agnews, probe G's ladder at drift 0.1007:")
        for lam in (0.30, 0.45, 1.0):
            best, _, _ = ladder_fn([dict(p) for p in G_LADDER], lam=lam)
            print(f"    lam {lam:<5} harmony argmax T = {best['t']:<6.3f} (H {best['harmony']:+.3f})"
                  f"   neff there = {neff_fn(S_ag, best['t']):5.1f}")
        best, _, _ = ladder_fn([dict(p) for p in G_LADDER], lam=1.0)
        k_star = neff_fn(S_ag, best["t"])
        frac = k_star / (n_ag - 1)
        print(f"\n  k* shipped by the method: neff = {k_star:.1f}  ({frac:.0%} of the {n_ag - 1} ceiling)")
        if frac >= 0.85:
            print("  !! k* sits near the neff ceiling, where the curve is flat: k does not pin T tightly. What it")
            print("     does say is a band. Reading the measured ladder as a band rather than a point:")
            for k_lo, k_hi in ((20, 30), (16, 30)):
                t_lo, _, s1 = solve_fn(S_ag, k_lo)
                t_hi, _, s2 = solve_fn(S_ag, k_hi)
                print(f"       k in [{k_lo}, {k_hi}]  ->  T in [{t_lo:.3f}, {t_hi:.3f}]")
            print("     So the honest form of the rule is: park the run where the softmax keeps most negatives,")
            print("     not at a precise temperature. A band is testable; a point would be over-claiming.")
        # A second form of the same idea, better conditioned near the ceiling: T is a fixed FRACTION of the
        # temperature at which the softmax goes uniform. Same one constant, but T_unif moves with the corpus
        # scale, so a small error in the fraction costs a small error in T -- unlike k near the ceiling.
        t_unif_ag, _, _ = solve_fn(S_ag, 0.99 * (n_ag - 1), hi=8.0)
        rho = best["t"] / t_unif_ag
        print(f"\n  second form, better conditioned: T* = rho * T_unif,  rho = {best['t']:.3f} / {t_unif_ag:.3f}"
              f" = {rho:.2f}")
        print("\n  computing these on agnews and predicting agnews would be circular. The claim is transfer:")
        print(f"  {'corpus':11s} {'T* (k-rule)':>12s} {'T* (rho-rule)':>14s} {'T_unif':>8s} {'neff at k-rule':>15s}")
        for name, d in info.items():
            if "sims" not in d:
                continue
            t_pred, ach, sat = solve_fn(d["sims"], k_star)
            t_rho = rho * d["t_unif"]
            d["t_pred"], d["t_rho"] = (t_pred, ach, sat), t_rho
            print(f"  {name:11s} {t_pred:12.3f} {t_rho:14.3f} {d['t_unif']:8.3f} {ach:15.1f}"
                  + ("  (sat)" if sat else ""))
        print("    the two forms disagree; that is the point. Probe L measures which one lands on the plateau.")
        print("\n  PROBE L tests those numbers against each corpus's OWN measured harmony argmax. Off by more")
        print("  than 1.4x in either direction, or not on the plateau, and the rule dies -- it gets reported as a")
        print("  coincidence on agnews and nothing more.")
    except Exception as e:
        print(f"  agnews unavailable ({type(e).__name__}: {str(e)[:90]}) -- PART 2 skipped, PART 1 stands")

    print("\n-- PART 3: what to run next, decided by what just printed --")
    good = [(n, d) for n, d in info.items() if not d["flat"]]
    if not good:
        print("  every candidate is FLAT. Do not build a method test on them: re-run with")
        print("  PROBE_CANDIDATES=yahoo,dbpedia14 (or any topic-style corpus) until one shows HEADROOM.")
    else:
        name, d = max(good, key=lambda t: t[1]["span"])
        t_pred = d.get("t_pred", (0.3, 0.0, False))[0]
        t_rho = d.get("t_rho", t_pred)
        print(f"  corpus for the method test: {name}  (measured headroom {d['span']:+.3f}, best arm "
              f"{d['best_vs_frozen']:+.3f} over frozen)")
        print("  probe L, at equal budget and 3 seeds, all at matched drift:")
        print(f"    1. fixed T* = {t_pred:.3f} / {t_rho:.3f}  <- the two forms of the rule, neither tuned")
        print(f"    2. neff-held at k = {k_star:.0f} every step   <- the adaptive version, targeting neff not the scale")
        print("    3. fixed T = 0.05              <- the default everyone uses")
        print("    4. fixed T = 0.30              <- the known-good soft end")
        print("    5. alpha-scaled                 <- the controller that failed on yelp (control)")
        print("  verdict: harmony at matched drift, and whether 1 lands on the ladder's argmax.")
    _copy_block(rows, "K")


# %% ---------------------------------------------------------------------------------------------
# PROBE L · does the method work? One corpus, one drift budget, one run.
#   0: headroom screen (and a full stop if the corpus is flat)
#   1: the rule's prediction, from the frozen encoder, BEFORE any training
#   2: a measured ladder at a fixed drift budget -> the corpus's own harmony argmax
#   3: the method arms (neff-held, alpha control) at the same budget
L_TEMPS = (0.005, 0.05, 0.2, 0.8)
L_TAGS = {0.005: "t005", 0.05: "t050", 0.2: "t200", 0.8: "t800"}
L_DRIFT = float(os.environ.get("PROBE_DRIFT", "0.08"))
L_PILOT_LR = {0.005: 3e-5, 0.05: 3e-5, 0.2: 1e-5, 0.8: 4e-6}
L_LR_SPAN = 4.0
RHO = 0.45            # calibrated ONCE, on agnews (probe K): T* = RHO * T_unif


def _pilot_lr(corpus, T, target):
    """Two one-seed runs at T, then the learning rate whose drift should land on `target`.

    Drift is close to linear in lr on a log-log plot in every corpus measured so far, so two points fit it. The
    pilots cost one seed each and are thrown away; the ladder then runs at full seeds on one lr per temperature.
    """
    saved = globals()["SEEDS"]
    globals()["SEEDS"] = tuple(saved[:1])
    try:
        lr1 = L_PILOT_LR.get(T, 1e-5)
        r1 = measure(corpus, dict(name=f"Lpil_{L_TAGS.get(T, T)}_a", temp="const", t0=T), TEST_STEPS, lr1)
        lr2 = lr1 * L_LR_SPAN
        r2 = measure(corpus, dict(name=f"Lpil_{L_TAGS.get(T, T)}_b", temp="const", t0=T), TEST_STEPS, lr2)
    finally:
        globals()["SEEDS"] = saved
    d1, d2 = max(r1["drift"], 1e-6), max(r2["drift"], 1e-6)
    if d2 <= d1:
        return float(min(max(lr1 * target / d1, lr1 / 50), lr1 * 50)), False
    slope = math.log(d2 / d1) / math.log(L_LR_SPAN)
    lr = lr1 * (target / d1) ** (1.0 / max(slope, 0.2))
    return float(min(max(lr, lr1 / 50), lr1 * 50)), True


def probe_l():
    neff_fn, solve_fn, ladder_fn = _try_spex()
    print("\n" + "=" * 112)
    print(f"PROBE L · does the method work · drift budget {L_DRIFT} · seeds {SEEDS}")
    print(f"  candidates {K_CANDIDATES} -- the first one that loads AND shows headroom gets the method test")
    print("=" * 112)
    rows = []
    tried = []
    for name in K_CANDIDATES:
        globals()["CORPUS"] = name
        print(f"\n== candidate {name} ==")
        try:
            corpus = load_corpus(name)
        except Exception as e:
            print(f"  unavailable ({type(e).__name__}: {str(e)[:140]})")
            tried.append((name, "unavailable"))
            continue
        cls = len(np.unique(corpus[3]))
        if cls < 2:
            print(f"  !! {cls} class(es) -- loader fault, not a corpus. Skipping.")
            tried.append((name, "loader"))
            continue
        fz = frozen_baseline(corpus)
        print(f"  {cls} classes · chance {1 / cls:.3f} · frozen class-NN {fz['cnn']:.3f} "
              f"(nDCG {fz['ndcg']:.3f}, r@100 {fz['recall']:.3f})")
        print("  -- headroom screen (3 arms x 2 seeds) --")
        saved = globals()["SEEDS"]
        globals()["SEEDS"] = tuple(saved[:2])
        try:
            scr = []
            for lev, mode, t0 in K_LEVERS:
                scr.append({**measure(corpus, dict(name=f"L_{lev}", temp=mode, t0=t0), TEST_STEPS, K_LR[lev]),
                            "lever": lev, "corpus": name, "part": "screen"})
        finally:
            globals()["SEEDS"] = saved
        cnns = [r["cnn"] for r in scr]
        span, best = max(cnns) - min(cnns), max(cnns) - fz["cnn"]
        print(f"  trained span {span:+.3f} · best arm {best:+.3f} vs frozen")
        if span < 0.02 or best < 0.015:
            print(f"  !! FLAT on {name}: no quality headroom, so nothing about quality can be read off it,")
            print(f"     in either direction. A ladder here would cost 5 minutes and answer nothing.")
            tried.append((name, "flat"))
            continue
        print(f"  HEADROOM -- this is the corpus. Method test follows.")
        rows += scr
        _method_test(name, corpus, fz, rows, neff_fn, solve_fn, ladder_fn)
        _copy_block(rows, "L")
        return
    print("\n-- no candidate survived --")
    for n_, why in tried:
        print(f"  {n_:11s} {why}")
    print("  re-run with PROBE_CANDIDATES=<a,b,c>. A corpus needs 2-40 classes and measurable quality headroom;")
    print("  a flat one cannot test this method and will not be talked into it.")
    _copy_block(rows, "L_screen")


def _method_test(name, corpus, fz, rows, neff_fn, solve_fn, ladder_fn):
    """Parts 1-4. Called only on a corpus that has already passed the headroom screen."""
    S = frozen_sims(corpus)
    n_ = S.shape[0]
    print("\n-- PART 1: the rule, from the frozen encoder, before any training --")
    t_unif, _, sat = solve_fn(S, 0.99 * (n_ - 1), hi=8.0)
    t_rule = RHO * t_unif
    k_at_rule = neff_fn(S, t_rule)
    print(f"  T_unif {t_unif:.3f} (neff reaches 99 % of the {n_ - 1} ceiling there)"
          + ("   !! saturated" if sat else ""))
    print(f"  rule shipped: T* = rho * T_unif = {RHO} * {t_unif:.3f} = {t_rule:.3f}   (neff there {k_at_rule:.1f})")
    print(f"  neff curve: " + "  ".join(f"T={t:g}:{neff_fn(S, t):.1f}" for t in (0.005, 0.05, 0.2, 0.8)))
    print(f"  scale check: median |off-diagonal sim| {float(np.median(np.abs(S[np.triu_indices(n_, 1)]))):.4f}"
          f"  (agnews 0.068, yelp 0.272)")

    # The ladder must span the rule's prediction, otherwise the argmax is measured on a grid that cannot
    # contain the thing being tested. agnews needed T in [0.005, 0.8]; a corpus whose T_unif is larger needs a
    # wider grid, and the widening is decided BEFORE any ladder arm runs.
    t_cap = min(max(t_rule, 0.8), 4.0)
    temps = sorted({t for t in L_TEMPS if t <= t_cap} | {round(min(t_rule, t_cap), 3)})
    print(f"\n-- PART 2: ladder at drift budget {L_DRIFT}, spanning the rule (2 pilots + 3 seeds per temp) --")
    print(f"  grid {['%g' % t for t in temps]}  (the rule's T* {t_rule:.3f} is inside it by construction)")
    print(f"  {'temp':>6s} {'lr':>10s} {'drift':>7s} {'PIP':>7s} {'class-NN':>9s} {'neff':>6s}  {'pip*sqrt(neff)':>14s}")
    ladder = []
    for T in temps:
        tag = L_TAGS.get(T, f"t{int(round(T * 1000)):04d}")
        lr, ok = _pilot_lr(corpus, T, L_DRIFT)
        r = measure(corpus, dict(name=f"L_{tag}", temp="const", t0=T), TEST_STEPS, lr)
        r.update(t=T, neff=neff_fn(S, T), lever=tag, corpus=name, lr=float(lr))
        ladder.append(r)
        rows.append(r)
        print(f"  {T:6.3f} {lr:10.2e} {r['drift']:7.4f} {r['pip']:7.4f} {r['cnn']:9.3f} {r['neff']:6.1f}"
              f"  {r['pip'] * math.sqrt(r['neff']):14.3f}" + ("" if ok else "   (lr fit failed)"))
    pips = [r["pip"] for r in ladder]
    qs = [r["cnn"] for r in ladder]
    print(f"  realised drift {min(r['drift'] for r in ladder):.4f}-{max(r['drift'] for r in ladder):.4f}"
          f" (target {L_DRIFT}); treat rows outside +/-40 % of it as unmatched below.")
    prod = [r["pip"] * math.sqrt(r["neff"]) for r in ladder]
    cv = float(np.std(prod) / max(np.mean(prod), 1e-12))
    print(f"\n  LAW CHECK: PIP*sqrt(neff) across the ladder -> mean {np.mean(prod):.3f}, CV {cv:.0%}."
          f" {'HOLDS (<30 %)' if cv < 0.30 else 'FAILS (>30 %): the law is not a law here'}")

    print("\n-- PART 3: harmony over the measured ladder (the corpus's own argmax) --")
    pts = [dict(lever=r["lever"], t=r["t"], pip=r["pip"], cnn=r["cnn"]) for r in ladder]
    print(f"  {'lam':>5s} {'argmax T':>9s} {'H':>7s}   rule T* {t_rule:.3f} -> " + "")
    argmax_by_lam = {}
    for lam in (0.2, 0.5, 1.0, 2.0):
        best, table, meta = ladder_fn([dict(p) for p in pts], lam=lam)
        argmax_by_lam[lam] = best["t"]
        ratio = best["t"] / t_rule
        print(f"  {lam:5.1f} {best['t']:9.3f} {best['harmony']:+7.3f}   ratio {ratio:5.2f}x"
              f"  {'ON the rule' if 1 / 1.4 <= ratio <= 1.4 else 'off the rule'}")

    print("\n-- PART 4: the method arms, same budget --")
    lr05 = float(np.median([r["lr"] for r in ladder]))
    s0 = float(np.median(np.abs(S[np.triu_indices(n_, 1)])))
    lr_rule, _ = _pilot_lr(corpus, min(t_rule, t_cap), L_DRIFT)   # the rule gets its own matched-drift lr
    method = [dict(name="L_rule", temp="const", t0=min(t_rule, t_cap), lr=lr_rule),
              dict(name="L_neff_held", temp="neff", neff_tgt=k_at_rule, lr=lr05),
              dict(name="L_alpha", temp="scaled", alpha=0.05 / s0, lr=lr05)]
    print(f"  {'arm':14s} {'T end':>7s} {'drift':>7s} {'PIP':>7s} {'class-NN':>9s}  {'vs ladder at its drift':>24s}")
    for spec in method:
        arm = {k: v for k, v in spec.items() if k != "lr"}
        r = measure(corpus, arm, TEST_STEPS, spec["lr"])
        r.update(lever=spec["name"], corpus=name)
        rows.append(r)
        near = min(ladder, key=lambda x: abs(x["drift"] - r["drift"]))
        if abs(near["drift"] - r["drift"]) / max(near["drift"], 1e-9) < 0.4:
            dp = (r["pip"] - near["pip"]) / max(near["pip"], 1e-9)
            dq = r["cnn"] - near["cnn"]
            verdict = f"vs {near['lever']}: dPIP {dp:+.1%}, dq {dq:+.3f}"
        else:
            verdict = f"no ladder point within 40 % of drift {r['drift']:.3f}"
        print(f"  {arm['name']:14s} {r['temp_mean']:7.3f} {r['drift']:7.4f} {r['pip']:7.4f} {r['cnn']:9.3f}"
              f"  {verdict:>24s}")

    print("\n-- VERDICTS --")
    print(f"  1. law        : PIP*sqrt(neff) CV {cv:.0%} -> {'holds' if cv < 0.30 else 'fails'}")
    ratios = [argmax_by_lam[lam] / t_rule for lam in (0.5, 1.0)]
    print(f"  2. transfer   : rule T* {t_rule:.3f}; measured argmax {argmax_by_lam[0.5]:.3f} / "
          f"{argmax_by_lam[1.0]:.3f} at lam 0.5/1.0 -> ratios "
          + ", ".join(f"{x:.2f}x" for x in ratios)
          + f" -> {'TRANSFERS' if all(1 / 1.4 <= x <= 1.4 for x in ratios) else 'MISSES'}")
    print(f"  3. controller : compare L_neff_held and L_rule above at their drift")
    print("  a claim of 'method works' needs 1 and 2 to hold and 3 to not lose. Anything less is reported as")
    print("  the narrower statement it actually is.")


# %%  probe M: the selector, live (A62) -- see docs/records/METHOD_V4_SELECTOR.md §7
#
# Pre-registered BEFORE the run, so the answer cannot be read off afterwards:
#   PASS    at the rate where the ladder's harmony argmax is interior, the selector's pick is within 1.5x of it
#           AND gives up <= 0.05 harmony; or, where the argmax is a band edge, the selector reports that edge.
#   DEATH   regret > 0.10 of the ladder's harmony span at that rate -> the method is an offline artefact, and
#           docs/records/METHOD_V4_SELECTOR.md says so in those words.
#
# The corpus must be one the method was NOT built on: its beta, hinge and probe width come from agnews, and
# bbc-news was the check. 20ng has measured quality headroom (0.148, F26) and has never been in select_bench.
# Cost: what a user would spend -- the free half (frozen sims, seconds) plus one training run per arm at ONE
# seed, with the two-pilot lr solve per temperature. The ladder at 3 seeds is the reference, not part of the
# method's bill.
M_CORPUS = os.environ.get("PROBE_CORPUS", "20ng")
M_LADDER = (0.005, 0.02, 0.2, 0.8, 2.0)
M_LAMS = (0.2, 0.5, 1.0, 2.0)
M_PRIMARY = 1.0
M_DRIFT = float(os.environ.get("PROBE_DRIFT", "0.08"))
M_PILOT = {0.005: 3e-5, 0.02: 3e-5, 0.2: 1e-5, 0.8: 4e-6, 2.0: 3e-6}   # starting guesses only; each is solved
M_LR_SPAN = 4.0
M_TOL, M_RATIO, M_DH, M_DEATH = 0.05, 1.5, 0.05, 0.10
_M_LR = {}


def _m_guess(T):
    """A starting lr for an unseen temperature: log-log interpolation of the guesses above."""
    ts = sorted(M_PILOT)
    xs = np.log(np.asarray(ts, float))
    ys = np.log(np.asarray([M_PILOT[t] for t in ts], float))
    return float(np.exp(np.interp(math.log(max(float(T), TBAND[0])), xs, ys)))


def _m_lr(corpus, T, target=None, tag="M"):
    """Learning rate for a temperature that lands on the drift budget. Two one-seed pilots, cached per T.

    The pilots are thrown away; only the fit is kept. This is the same instrument probe L used, and it is the
    reason an arm at T = 0.005 and an arm at T = 2.0 can be compared at all.
    """
    target = float(M_DRIFT if target is None else target)
    key = (round(float(T), 5), round(target, 4), tag)
    if key in _M_LR:
        return _M_LR[key]
    lr0 = _m_guess(key[0])
    saved = globals()["SEEDS"]
    globals()["SEEDS"] = tuple(saved[:1])
    try:
        a = measure(corpus, dict(name=f"{tag}pil{key[0]:g}a", temp="const", t0=key[0]), TEST_STEPS, lr0)
        b = measure(corpus, dict(name=f"{tag}pil{key[0]:g}b", temp="const", t0=key[0]), TEST_STEPS,
                    lr0 * M_LR_SPAN)
    finally:
        globals()["SEEDS"] = saved
    d1, d2 = max(a["drift"], 1e-6), max(b["drift"], 1e-6)
    if d2 <= d1:                                   # drift did not move with lr: fit a single point, flag it
        lr, ok = float(lr0 * min(max(target / d1, 1 / 50), 50)), False
    else:
        slope = math.log(d2 / d1) / math.log(M_LR_SPAN)
        lr, ok = float(lr0 * (target / d1) ** (1.0 / max(slope, 0.2))), True
    lr = float(min(max(lr, lr0 / 50), lr0 * 50))
    _M_LR[key] = (lr, ok)
    print(f"    lr solve T={key[0]:g}: drift {d1:.4f}@{lr0:.1e} / {d2:.4f}@{lr0 * M_LR_SPAN:.1e}"
          f" -> lr {lr:.2e}" + ("" if ok else "   (drift flat in lr -- one point)"), flush=True)
    return _M_LR[key]


def _m_harmony(pts, lam, T):
    """Harmony of ANY temperature, under the ladder's own normalisation, interpolated in log T.

    The ladder scores its own points; a pick that falls between two of them has to be scored on the same ruler
    and with the same q/p ranges, or the comparison is between two different objectives.
    """
    qs = [p["cnn"] for p in pts]
    ps = [p["pip"] for p in pts]
    q_lo, q_hi, p_lo, p_hi = min(qs), max(qs), min(ps), max(ps)
    if q_hi <= q_lo or p_hi <= p_lo:
        return None, None
    xs = np.asarray([math.log(p["t"]) for p in pts], float)
    o = np.argsort(xs)
    x = float(np.clip(math.log(max(float(T), 1e-6)), xs.min(), xs.max()))
    q = float(np.interp(x, xs[o], np.asarray(qs, float)[o]))
    p = float(np.interp(x, xs[o], np.asarray(ps, float)[o]))
    return (q - q_lo) / (q_hi - q_lo) - float(lam) * (p - p_lo) / (p_hi - p_lo), (q, p)


def probe_m():
    _try_spex()                                   # puts the repository on sys.path, fails loudly if absent
    import spex.select as sl
    print("\n" + "=" * 112)
    print(f"PROBE M · the selector, live · corpus {M_CORPUS} · drift budget {M_DRIFT} · seeds {SEEDS}")
    print("  PASS   within 1.5x of the ladder's argmax and <= 0.05 harmony given up, or the right edge reported")
    print(f"  DEATH  regret > {M_DEATH:.2f} of the ladder's harmony span at the rate where the argmax is interior")
    print("=" * 112)

    name = M_CORPUS
    globals()["CORPUS"] = name
    try:
        corpus = load_corpus(name)
    except Exception as e:
        print(f"  !! {name} unavailable ({type(e).__name__}: {str(e)[:140]})")
        print("  !! stopping rather than switching corpus: the corpus is part of the pre-registration.")
        raise SystemExit(1)
    ay, qy = corpus[3], corpus[4]
    cls = len(np.unique(np.concatenate([ay, qy])))
    print(f"  {cls} classes · chance {1 / cls:.3f}")
    fz = frozen_baseline(corpus)

    # -- headroom gate (A54: no quality claim off a flat corpus, in either direction) --
    print("\n-- PART 0: headroom gate (2 arms, 1 seed each) --")
    saved = globals()["SEEDS"]
    globals()["SEEDS"] = tuple(saved[:1])
    try:
        scr = [measure(corpus, dict(name="M_scr_t005", temp="const", t0=0.005), TEST_STEPS, 3e-5),
               measure(corpus, dict(name="M_scr_t300", temp="const", t0=0.300), TEST_STEPS, 8e-6)]
    finally:
        globals()["SEEDS"] = saved
    span = max(r["cnn"] for r in scr) - min(r["cnn"] for r in scr)
    print(f"  trained span {span:+.3f} (frozen {fz['cnn']:.3f}) -> "
          + ("HEADROOM, the quality axis is testable" if span >= 0.02 else
             "FLAT: spread-only corpus, no quality claim can be read off it -- stopping"))
    if span < 0.02:
        _copy_block(scr, "M_screen")
        return

    # -- the free half: frozen similarities only, no training --
    print("\n-- PART 1: the free half (frozen sims, seconds) --")
    S = frozen_sims(corpus)
    off = S[np.triu_indices(S.shape[0], 1)]
    model = sl.model_from_sims(S)
    hinge = sl.hinge_temperature(model)
    print(f"  median |off-diagonal sim| {float(np.median(np.abs(off))):.4f}   (agnews 0.068, yelp 0.272)")
    def _n(T):
        return float(model["neff"](T))

    print(f"  neff(T): " + "  ".join(f"T={t:g}:{_n(t):.1f}" for t in (0.005, 0.05, 0.2, 0.8))
          + f"   ceiling {model['ceiling']}")
    print(f"  price(T): " + "  ".join(f"T={t:g}:{sl.spread_price(model, t):.3f}" for t in (0.005, 0.05, 0.2, 0.8)))
    print(f"  hinge (price of spread peaks here) {hinge:.4f} · start {sl.start_temperature(model):.4f}")

    # -- the measured half: one seed per arm, lr solved per temperature --
    print(f"\n-- PART 2: the selector, live (lam {M_PRIMARY}, band {TBAND}, one seed per arm) --")
    rows, measured = [], {}

    def q_probe(T):
        T = float(min(max(float(T), TBAND[0]), TBAND[1]))
        lr, ok = _m_lr(corpus, T)
        r = measure(corpus, dict(name=f"M_arm{T:g}", temp="const", t0=T), TEST_STEPS, lr)
        tag = ("sharp" if T <= TBAND[0] * 1.01 else ("soft" if T >= TBAND[1] / 1.01 else "interior"))
        r.update(t=T, lr=lr, part="arm", lr_ok=ok, where=tag)
        rows.append(r)
        measured[round(T, 5)] = r
        print(f"    arm T={T:7.4f} lr={lr:.2e} drift={r['drift']:.4f} class-NN={r['cnn']:.4f} "
              f"PIP={r['pip']:.4f}  [{tag}]", flush=True)
        return r["cnn"]

    globals()["SEEDS"] = tuple(saved[:1])
    try:
        res = sl.select(model, q_probe, lam=M_PRIMARY, band=TBAND)
    finally:
        globals()["SEEDS"] = saved
    _le = res.get("lam_eff")
    print(f"  pick T={res['T']:.4f} edge={res['edge']} arms={res['arms']} "
          f"lam_eff={_le:.4f} q_range={float(res.get('q_range') or float('nan')):.4f}" if _le is not None else
          f"  pick T={res['T']:.4f} edge={res['edge']} arms={res['arms']}")
    print(f"  trace: " + " -> ".join(f"{t['T']:.4f}" for t in res["trace"]))
    print(f"  its own q range {float(res.get('q_range') or float('nan')):.4f} over arms "
          + ", ".join(f"{t:.4f}" for t in sorted(measured)))

    # -- the reference ladder: 5 temperatures x 3 seeds at the same drift budget --
    print("\n-- PART 3: reference ladder (3 seeds, same drift budget) --")
    print(f"  {'temp':>7s} {'lr':>10s} {'drift':>7s} {'PIP':>7s} {'class-NN':>9s}")
    ladder = []
    for T in M_LADDER:
        lr, ok = _m_lr(corpus, T)
        r = measure(corpus, dict(name=f"M_L{str(T).replace('.', '')}", temp="const", t0=T), TEST_STEPS, lr)
        r.update(t=T, lr=lr, part="ladder", lr_ok=ok)
        ladder.append(r)
        rows.append(r)
        print(f"  {T:7.4f} {lr:10.2e} {r['drift']:7.4f} {r['pip']:7.4f} {r['cnn']:9.3f}" + ("" if ok else "   (lr fit failed)"))
    dr = [r["drift"] for r in ladder]
    print(f"  realised drift {min(dr):.4f}-{max(dr):.4f} (target {M_DRIFT}); arms outside +/-40 % of the target "
          f"are unmatched and are counted: {sum(1 for d in dr if abs(d - M_DRIFT) > 0.4 * M_DRIFT)}/{len(dr)}")

    # -- the verdict, computed only from what was measured --
    print("\n-- VERDICT --")
    pts = [dict(lever=f"t{r['t']:g}", t=r["t"], pip=r["pip"], cnn=r["cnn"]) for r in ladder]
    from spex.harmony import ladder_harmony
    verdicts = {}
    print(f"  {'lam':>5s} {'ladder argmax':>14s} {'pick':>8s} {'ratio':>7s} {'regret':>8s}  reading")
    for lam in M_LAMS:
        best, table, meta = ladder_harmony([dict(p) for p in pts], lam=lam)
        hs = [p["harmony"] for p in table]
        span_h = max(hs) - min(hs)
        hp, _ = _m_harmony(pts, lam, res["T"])
        regret = (best["harmony"] - hp) / max(span_h, 1e-12) if hp is not None else float("nan")
        ratio = max(res["T"], best["t"]) / min(res["T"], best["t"])
        edge_of = ("sharp" if best["t"] <= min(M_LADDER) + 1e-9 else
                   ("soft" if best["t"] >= max(M_LADDER) - 1e-9 else ""))
        if edge_of:
            ok = (res["edge"] == edge_of)
            reading = (f"argmax is the {edge_of} edge; selector said '{res['edge']}' -> "
                       + ("PASS" if ok else "FAIL"))
        else:
            ok = (ratio <= M_RATIO and regret <= M_DH)
            reading = (f"interior; ratio {ratio:.2f}x "
                       + ("PASS" if ok else ("DEATH" if regret > M_DEATH else "FAIL")))
        verdicts[lam] = dict(argmax=best["t"], ratio=ratio, regret=regret, edge=edge_of, pass_=bool(ok),
                             reading=reading)
        print(f"  {lam:5.1f} {best['t']:14.4f} {res['T']:8.4f} {ratio:7.2f} {regret:8.3f}  {reading}")

    v = verdicts[M_PRIMARY]
    print(f"\n  cost: the selector spent {res['arms']} arms at one seed; the ladder cost "
          f"{len(M_LADDER)} temperatures x {len(SEEDS)} seeds = {len(M_LADDER) * len(SEEDS)} runs plus "
          f"{sum(1 for _ in _M_LR)} lr solves = {len(M_LADDER) * len(SEEDS) + 2 * len(_M_LR)}.")
    print(f"  headline (lam {M_PRIMARY}): " + ("PASS" if v["pass_"] else "FAIL")
          + f" -- argmax {v['argmax']:.4f}, pick {res['T']:.4f}, {v['ratio']:.2f}x, regret {v['regret']:+.3f}"
          + (f", edge '{v['edge']}'" if v["edge"] else ""))
    out = dict(corpus=name, seeds=list(SEEDS), drift_target=M_DRIFT, frozen=fz, headroom_span=span,
               hinge=float(hinge), lam_eff=res.get("lam_eff"), q_range=res.get("q_range"),
               pick=res["T"], edge=res["edge"], arms=res["arms"],
               trace=[t["T"] for t in res["trace"]], verdicts=verdicts,
               ladder=[dict(t=r["t"], lr=r["lr"], drift=r["drift"], pip=r["pip"], cnn=r["cnn"]) for r in ladder],
               arms_measured=[dict(t=r["t"], lr=r["lr"], drift=r["drift"], pip=r["pip"], cnn=r["cnn"],
                                   where=r["where"]) for r in sorted(measured.values(), key=lambda z: z["t"])])
    print("\nRESULT_JSON " + json.dumps(out, default=float))
    _copy_block(rows, "M")


# %%  probe N: the interior regime, live (A64) -- the case probe M could not reach
#
# Probe M passed, but on 20ng the ladder's argmax was a band edge at every rate tested, so the live run exercised the
# both-ends rule and the refusal to override a measured edge -- not the price MATCH. This probe is the other half:
# a corpus whose measured ladder has an interior argmax, run through the same selector with real arms.
#
# It is a MECHANISM test, not a generalisation test. The corpus is agnews, which is where beta was read from; that is
# exactly why it can be used here and must not be used to claim the method transfers (probe M did that).
#
# Reference: probe G's six-temperature agnews ladder at matched drift 0.1007 (G_LADDER above), so the drift budget is
# 0.10 and the band is (0.005, 1.0) -- the ladder's own span. The argmax at lam = 1 is T = 0.300, strictly inside.
N_CORPUS = os.environ.get("PROBE_CORPUS", "agnews")
N_DRIFT = float(os.environ.get("PROBE_DRIFT", "0.10"))
N_LAM = 1.0
N_BAND = (0.005, 0.5)      # corrected: probe G's ladder stops at 0.3, so 0.3 must be INTERIOR, not the edge
# probe G2 · the three levers probe G never ran, at probe G's own drift (0.1007) and seed count (3). Cost: one lr
# solve (2 one-seed pilots) + 3 runs per lever = 15 runs, a few minutes. The rows land in G_LADDER_EXT above.
G2_LEVERS = ((0.5, "t500"), (0.8, "t800"), (1.0, "t1000"))
G2_DRIFT = 0.1007
N_RATIO, N_DH = 1.5, 0.05   # same criterion as probe M, fixed before the run


def probe_n():
    _try_spex()
    import spex.select as sl
    print("\n" + "=" * 112)
    print(f"PROBE N · the interior regime, live · corpus {N_CORPUS} · drift {N_DRIFT} · lam {N_LAM}")
    print("  a MECHANISM test: agnews is where beta came from, so this asks 'does the price match find an interior")
    print("  optimum with real arms', not 'does the method transfer' (that was probe M).")
    print(f"  reference: probe G's ladder at drift 0.1007 ({len(G_LADDER) + len(G_LADDER_EXT)} arms, T ="
          f" {min(p['t'] for p in G_LADDER + G_LADDER_EXT):g} ... {max(p['t'] for p in G_LADDER + G_LADDER_EXT):g}),"
          f" argmax T = 0.300 at")
    print(f"  lam 1, band {N_BAND} -- the band brackets the argmax with room on both sides on purpose")
    print("=" * 112)

    name = N_CORPUS
    globals()["CORPUS"] = name
    corpus = load_corpus(name)
    cls = len(np.unique(np.concatenate([corpus[3], corpus[4]])))
    print(f"  {cls} classes · chance {1 / cls:.3f}")
    fz = frozen_baseline(corpus)
    print(f"\n-- headroom (known for this corpus, printed anyway so the row is self-contained) --")
    print(f"  frozen class-NN {fz['cnn']:.3f}")

    S = frozen_sims(corpus)
    model = sl.model_from_sims(S)
    hinge = sl.hinge_temperature(model)
    print(f"\n-- PART 1: the free half --\n"
          f"  neff(T): " + "  ".join(f"T={t:g}:{float(model['neff'](t)):.1f}" for t in (0.005, 0.05, 0.3, 1.0))
          + f"   ceiling {model['ceiling']}")
    print(f"  price(T): " + "  ".join(f"T={t:g}:{sl.spread_price(model, t):.3f}"
                                      for t in (0.005, 0.05, 0.3, 1.0))
          + f"   hinge {hinge:.4f}")

    print(f"\n-- PART 2: the selector, live (lam {N_LAM}, band {N_BAND}, one seed per arm, drift {N_DRIFT}) --")
    rows, measured = [], {}

    def q_probe(T):
        T = float(min(max(float(T), N_BAND[0]), N_BAND[1]))
        lr, ok = _m_lr(corpus, T, N_DRIFT, "N")
        r = measure(corpus, dict(name=f"N_arm{T:g}", temp="const", t0=T), TEST_STEPS, lr)
        tag = ("sharp" if T <= N_BAND[0] * 1.01 else ("soft" if T >= N_BAND[1] / 1.01 else "interior"))
        r.update(t=T, lr=lr, part="arm", lr_ok=ok, where=tag)
        rows.append(r)
        measured[round(T, 5)] = r
        print(f"    arm T={T:7.4f} lr={lr:.2e} drift={r['drift']:.4f} class-NN={r['cnn']:.4f} [{tag}]", flush=True)
        return r["cnn"]

    saved = globals()["SEEDS"]
    globals()["SEEDS"] = tuple(saved[:1])
    try:
        res = sl.select(model, q_probe, lam=N_LAM, band=N_BAND)
    finally:
        globals()["SEEDS"] = saved
    print(f"  pick T={res['T']:.4f} edge={res['edge']} arms={res['arms']} "
          f"lam_eff={res.get('lam_eff')} q_range={res.get('q_range')}")
    print("  trace: " + " -> ".join(f"{t['T']:.4f}" for t in res["trace"]))
    print(f"  q over its arms: " + "  ".join(f"T={t:g}:{r['cnn']:.3f}" for t, r in sorted(measured.items())))
    span_arms = max(r["cnn"] for r in measured.values()) - min(r["cnn"] for r in measured.values())
    print(f"  its own q range over ALL arms {span_arms:.4f} vs the two ends {res.get('q_range'):.4f}"
          f"  (ratio {span_arms / max(res.get('q_range') or 1e-9, 1e-9):.1f}x -- A65)")
    if res.get("q_range_final") is not None:
        print(f"  the answer is scored with q range {res['q_range_final']:.4f} (all measured arms) ->"
              f" lam_eff {res['lam_eff_final']:.4f}; the two ends alone give {res.get('lam_eff'):.4f} (A65, fixed)")

    print("\n-- PART 3: the reference ladder (probe G, drift 0.1007, 3 seeds) --")
    _w = G_LADDER + G_LADDER_EXT
    _best_w, _, _ = ladder_harmony([dict(p) for p in _w], lam=N_LAM)
    _lo, _hi = min(p["t"] for p in _w), max(p["t"] for p in _w)
    if _best_w["t"] >= _hi - 1e-9 or _best_w["t"] <= _lo + 1e-9:
        print(f"  the reference's own argmax is an EDGE (T = {_best_w['t']:g} at lam {N_LAM}), so this corpus has no"
              f" interior optimum to test --")
        print(f"  read the run as an edge test, not a mechanism test (F38). A truncated grid manufactures an interior"
              f" argmax at its boundary.")
    ref = G_LADDER + G_LADDER_EXT
    pts = [dict(lever=p["lever"], t=p["t"], pip=p["pip"], cnn=p["cnn"]) for p in ref]
    if G_LADDER_EXT:
        print(f"  reference widened by {len(G_LADDER_EXT)} arm(s): "
              + ", ".join(f"T={p['t']:g}" for p in G_LADDER_EXT))
    else:
        print(f"  reference is probe G's six arms only (T = 0.005-0.3): a pick above 0.3 is UNSCORABLE until a"
              f" PROBE=\"G2\" run fills G_LADDER_EXT (A64)")
    print(f"  {'temp':>7s} {'PIP':>7s} {'class-NN':>9s}")
    for p in pts:
        print(f"  {p['t']:7.4f} {p['pip']:7.4f} {p['cnn']:9.3f}")

    print("\n-- VERDICT --")
    from spex.harmony import ladder_harmony
    lines = []
    for lam in (0.2, 0.5, 1.0, 2.0):
        best, table, _ = ladder_harmony([dict(p) for p in pts], lam=lam)
        hs = [p["harmony"] for p in table]
        span_h = max(hs) - min(hs)
        hp = _m_harmony(pts, lam, res["T"])
        hp = None if hp is None else hp[0]
        reg = (best["harmony"] - hp) / max(span_h, 1e-12) if hp is not None else float("nan")
        ratio = max(res["T"], best["t"]) / min(res["T"], best["t"])
        interior = N_BAND[0] < best["t"] < N_BAND[1]
        # 1e-6 of slack: exp(log(...)) returns 0.0049999999977 for the sharp band edge, which a strict
        # `min_t <= T` test reads as "outside the ladder" and silently voids a pick that IS a ladder rung
        # (probe N run 2 did exactly that). The tolerance is on the test, never on the reference.
        outside = not (min(p["t"] for p in pts) - 1e-6 <= res["T"] <= max(p["t"] for p in pts) + 1e-6)
        lines.append(dict(lam=lam, argmax=best["t"], ratio=ratio, regret=reg, interior=interior,
                          pick_outside_reference=outside))
        print(f"  lam {lam:4.1f}  argmax {best['t']:6.3f} {'(interior)' if interior else '(EDGE)':>10s}"
              f"  pick {res['T']:6.3f}  ratio {ratio:5.2f}x  regret {reg:+.3f}"
              + ("   !! the pick is OUTSIDE the reference ladder's range -- it cannot adjudicate" if outside else ""))
    v = [x for x in lines if x["lam"] == N_LAM][0]
    passed = (v["ratio"] <= N_RATIO and v["regret"] <= N_DH) if v["interior"] else (res["edge"] is not None)
    if v["pick_outside_reference"]:
        print(f"\n  headline (lam {N_LAM}): VOID -- the pick T = {res['T']:.4f} (edge {res['edge']}) lies off the"
              f" reference ladder's grid ({min(p['t'] for p in pts):g}-{max(p['t'] for p in pts):g}), so the ladder"
              f" has no arm there and")
        print(f"  cannot score it. As pre-registered the comparison would have been "
              + ("PASS" if passed else "FAIL") + f" (regret {v['regret']:+.3f}), and it is reported as VOID, not as")
        print("  either: a verdict on a point the reference never measured is not a verdict.")
    else:
        print(f"\n  headline (lam {N_LAM}): " + ("PASS" if passed else "FAIL")
              + f" -- the ladder's argmax is {'INTERIOR' if v['interior'] else 'an edge'} at {v['argmax']:.3f}, "
                f"pick {res['T']:.4f}, ratio {v['ratio']:.2f}x, regret {v['regret']:+.3f}")
    if not v["interior"]:
        _ref_edge = "sharp" if v["argmax"] <= min(p["t"] for p in pts) + 1e-9 else "soft"
        if res["edge"] and res["edge"] != _ref_edge:
            print(f"  NOTE: the reference's answer is the {_ref_edge.upper()} edge ({v['argmax']:g}) and the pick is the"
                  f" {res['edge'].upper()} edge ({res['T']:.4f}). The pre-registered edge rule passes on the two being"
                  f" edges,")
            print(f"  which it was never written to distinguish -- read the regret, not the word.")
    print(f"  arms: {res['arms']} at one seed + {sum(1 for k in _M_LR if k[2] == 'N')} lr solves; "
          f"the ladder behind the verdict cost 18 arms at 3 seeds.")
    # -- PART 4: is the single-seed arm that decided the pick real? three seeds at the same lr --
    print("\n-- PART 4: three-seed check of the arm that decided the pick --")
    lr_pick, _ = _m_lr(corpus, res["T"], N_DRIFT, "N")
    saved = globals()["SEEDS"]
    globals()["SEEDS"] = tuple(saved)
    try:
        rep = measure(corpus, dict(name=f"N_rep{res['T']:g}", temp="const", t0=res["T"]), TEST_STEPS, lr_pick)
    finally:
        globals()["SEEDS"] = saved
    one = measured.get(round(float(min(max(res["T"], N_BAND[0]), N_BAND[1])), 5))
    one_cnn = one["cnn"] if one else float("nan")
    print(f"  T = {res['T']:.4f} at lr {lr_pick:.2e}: one seed {one_cnn:.4f} -> three seeds {rep['cnn']:.4f} "
          f"(sd of the pairwise PIP {rep['pip_sd']:.4f}, drift {rep['drift']:.4f}, PIP {rep['pip']:.4f})")
    print(f"  frozen class-NN {fz['cnn']:.4f}; the reference ladder's best 0.741 at T = 0.005")
    drift_one = one["cnn"] - rep["cnn"] if one else float("nan")
    print(f"  single-seed error on this arm: {drift_one:+.4f} "
          + ("-- within the 0.01 the bench assumes" if abs(drift_one) <= 0.02 else
             "-- FAR outside the 0.01 the bench assumes (A68)"))

    out = dict(probe="N", corpus=name, drift_target=N_DRIFT, lam=N_LAM, band=list(N_BAND),
               pick_three_seed=dict(cnn=rep["cnn"], pip=rep["pip"], pip_sd=rep["pip_sd"], drift=rep["drift"],
                                    cnn_one_seed=one_cnn),
               hinge=float(hinge), q_range_end=res.get("q_range"), q_range_all_arms=span_arms,
               pick=res["T"], edge=res["edge"], arms=res["arms"], trace=[t["T"] for t in res["trace"]],
               frozen=fz, verdicts=lines,
               arms_measured=[dict(t=r["t"], lr=r["lr"], drift=r["drift"], cnn=r["cnn"], where=r["where"])
                              for r in sorted(measured.values(), key=lambda z: z["t"])],
               ladder=pts)
    print("\nRESULT_JSON " + json.dumps(out, default=float))
    _copy_block(rows, "N")


def print_sweep(rows, ref=None):
    print("\n" + "=" * 120)
    print(f"{'arm':20s} {'lever':10s} {'lr*1e6':>7s} {'Tbar':>6s} {'Tend':>6s} {'PIP':>7s} {'class-NN':>9s} "
          f"{'nDCG@10':>8s} {'r@100':>6s} {'drift':>7s} {'nan':>4s} {'clip':>5s} {'s':>4s}")
    print("=" * 128)
    for r in rows:
        print(f"{r['arm']:20s} {r['lever']:10s} {r['lr'] * 1e6:7.1f} {r['temp_mean'] or 0:6.3f} "
              f"{r.get('temp_end') or 0:6.3f} {r['pip']:7.4f} "
              f"{r['cnn']:9.3f} {r['ndcg']:8.3f} {r['recall']:6.3f} {r['drift']:7.4f} "
              f"{r.get('nan_steps', 0):4.0f} {r.get('clip_frac', 0):5.0%} {r['secs']:4.0f}")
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


def probe_g2():
    """The three rows probe G never ran: T = 0.5 / 0.8 / 1.0, at its drift and its seed count.

    Probe N's answer landed outside this ladder twice, and the second time it was not an instrument error at all:
    the corpus's best measured quality sits at T = 0.5, where the reference has no arm. A reference that stops
    where the answer starts cannot adjudicate anything, so this closes the grid before probe N is run again.
    """
    _try_spex()
    from spex.harmony import ladder_harmony
    print("\n" + "=" * 112)
    print(f"PROBE G2 · the reference ladder's missing soft levers · corpus agnews · drift {G2_DRIFT} · seeds {SEEDS}")
    print("  three temperatures, matched drift, three seeds each -- the same ruler probe G's six rows were measured on")
    print("=" * 112)
    globals()["CORPUS"] = "agnews"
    corpus = load_corpus("agnews")
    fz = frozen_baseline(corpus)
    print(f"  frozen class-NN {fz['cnn']:.3f} · nDCG {fz['ndcg']:.3f} · rank {fz['rank']:.1f}", flush=True)

    rows = []
    for T, lever in G2_LEVERS:
        print(f"\n-- lever {lever}: T = {T:g} --", flush=True)
        lr, ok = _m_lr(corpus, T, G2_DRIFT, "G2")
        r = measure(corpus, dict(name=f"G2_{lever}", temp="const", t0=T), TEST_STEPS, lr)
        r.update(t=T, lever=lever, part="ladder", lr_ok=ok)
        rows.append(r)
        print(f"  T={T:5.3f} lr={lr:.2e} drift={r['drift']:.4f} PIP={r['pip']:.4f} (sd {r['pip_sd']:.4f})"
              f" class-NN={r['cnn']:.4f}  [{r['n_seeds']} seeds]", flush=True)

    print("\n-- the widened reference --")
    ext = [dict(lever=r["lever"], t=r["t"], pip=r["pip"], cnn=r["cnn"]) for r in rows]
    full = G_LADDER + ext
    print(f"  {'temp':>7s} {'PIP':>7s} {'class-NN':>9s}   source")
    for p in G_LADDER:
        print(f"  {p['t']:7.3f} {p['pip']:7.4f} {p['cnn']:9.3f}   probe G")
    for p in ext:
        print(f"  {p['t']:7.3f} {p['pip']:7.4f} {p['cnn']:9.3f}   G2 (this run)")
    for lam in (0.2, 0.5, 1.0, 2.0):
        best, _, _ = ladder_harmony([dict(p) for p in full], lam=lam)
        edge = "EDGE" if best["t"] in (min(p["t"] for p in full), max(p["t"] for p in full)) else "interior"
        print(f"  lam {lam:4.1f}  argmax {best['t']:6.3f} ({edge})", flush=True)

    print("\n-- paste block: these rows verbatim into G_LADDER_EXT in probes/spex_probe.py --")
    print("G_LADDER_EXT = [" + ", ".join(
        f"dict(lever='{p['lever']}', t={p['t']:g}, pip={p['pip']:.3f}, cnn={p['cnn']:.3f})" for p in ext) + "]")
    print("\nRESULT_JSON " + json.dumps(dict(probe="G2", corpus="agnews", drift_target=G2_DRIFT,
                                              seeds=list(SEEDS), frozen=fz, rows=rows)))


def main():
    if PROBE == "K":                       # screens several corpora: it loads its own
        probe_k()
        return
    if PROBE == "L":                       # the method test: screen, rule, ladder, arms
        probe_l()
        return
    if PROBE == "M":                       # the selector, live: free half + real arms vs a 3-seed ladder
        probe_m()
        return
    if PROBE == "N":                       # the selector's interior regime, live, against probe G's ladder
        probe_n()
        return
    if PROBE == "G2":                      # the reference ladder's missing soft levers: T = 0.5 / 0.8 / 1.0
        probe_g2()
        return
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
        n_arms = sum(len(lrs) for _, _, lrs, _ in hspec) * 2   # every fixed arm plus its adaptive twin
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
                             "lever": lev, "part": "H", "alpha": float(kw.get("t0", 0.05)) / s0,
                             "t_target": float(kw.get("t0", 0.05))})
        # PART 2 = an EXACT twin of each fixed-temperature arm: alpha is derived from this corpus's own scale so
        # the twin starts at precisely the temperature its control holds. Probe I calibrated alpha against an
        # assumed scale of 0.40 when the measured one is 0.068 (A55), which put half its arms on the TBAND floor --
        # those arms were running at a constant 0.005 while being reported as adaptive.
        print("\n-- PART 2: exact adaptive twins of the three fixed temperatures --")
        for lev, kw, lrs, steps in hspec:
            if kw.get("temp") != "const":
                continue                       # an anneal has no single sharpness to hold constant
            t_tgt = float(kw.get("t0", 0.05))
            a = t_tgt / s0
            print(f"  lever {lev + '_on':10s} alpha {a:8.4f}  -> T at init {a * s0:.4f} (control holds {t_tgt:.4f})"
                  f"  lr {list(lrs)}")
            for lr in lrs:
                st_ = int(steps or TEST_STEPS)
                nm = f"J_{lev}_on_lr{int(round(lr * 1e6))}"
                rows.append({**measure(corpus, dict(name=nm, temp="scaled", alpha=a), st_, lr),
                             "lever": f"{lev}_on", "part": "I", "alpha": a, "t_target": t_tgt})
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
