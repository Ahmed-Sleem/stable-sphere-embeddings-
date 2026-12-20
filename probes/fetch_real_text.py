"""Download small, real text corpora for the CPU calibration test, through GitHub only.

WHY GITHUB
  This sandbox can reach `api.github.com` (and nothing else that hosts datasets: no HuggingFace, no
  figshare, no nltk_data). So every corpus is pulled as a git blob — base64 through the REST API — from a
  public repository that mirrors it, with the commit SHA and the file's SHA-256 recorded.

WHAT IT WRITES
  data/real_text/<corpus>.jsonl    one {"id", "text", "label"} per line, class-balanced, deterministic
  data/real_text/MANIFEST.json     repository, path, blob sha, sha256, rows per class, slice seed

WHY NOT THE EXACT GPU CORPORA
  AG News is the same corpus as the GPU run. The GPU run's other two (20-Newsgroups, `dair-ai/emotion`)
  are not reachable from here (figshare and HuggingFace are both outside the allowlist); no clean GitHub
  mirror of either was found that does not involve unpickling a stranger's 54 MB pickle. Substituted:
  BBC News (5 classes, long documents) and TREC-6 (6 classes, single questions). The substitution is
  recorded in the manifest and in docs/records/CALIBRATION_RESULTS.md — it is a documented deviation,
  not a silent one.

USAGE
  python3 probes/fetch_real_text.py            # all corpora
  python3 probes/fetch_real_text.py agnews     # one
"""
from __future__ import annotations

import base64
import csv
import hashlib
import io
import json
import os
import sys
import urllib.parse
import urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "data" / "real_text"
API = "https://api.github.com"
UA = {"Accept": "application/vnd.github+json", "User-Agent": "spex-calibration"}
TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")

SOURCES = {
    # AG News, 4 classes — the same corpus as the GPU run (that run used fancyzhx/ag_news on the Hub;
    # this is the original Zhang et al. CSV that mirror was built from).
    "agnews": dict(repo="mhjabreel/CharCnn_Keras", path="data/ag_news_csv/test.csv",
                   kind="ag_csv", label_shift=1,
                   note="AG News test split (Zhang et al. 2015), 4 classes"),
    # Reuters-21578, top 6 categories, full newswire documents — via the NLTK data repository
    # (the BBC CSV that was tried first is Git-LFS only, and LFS is not reachable from here).
    "reuters": dict(repo="nltk/nltk_data", path="packages/corpora/reuters.zip",
                    kind="reuters_zip", label_shift=0,
                    note="Reuters-21578 (Lewis 1997), top 6 categories: earn/acq/money-fx/grain/crude/trade"),
    # TREC-6, 6 classes, single questions — short-text contrast, and 6 classes like the GPU run's 20ng.
    "trec": dict(repo="Sandipan99/POLAR", path="Downstream Task/TREC/data/train_5500.label",
                 kind="trec_label", label_shift=0,
                 note="TREC question classification (Li & Roth 2002), 6 coarse classes"),
}

N_PER_CLASS = 500      # 420 x classes -> 1,680 (4) .. 2,520 (6) documents; slices below need <= 400/class
SLICE_SEED = 20261219


def _get(url: str) -> dict:
    req = urllib.request.Request(url, headers=dict(UA, **({"Authorization": f"Bearer {TOKEN}"} if TOKEN else {})))
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def fetch_blob(repo: str, path: str) -> tuple[bytes, str, str]:
    """Return (bytes, blob_sha, commit_sha) for one file, via the git blobs API (handles > 1 MB)."""
    meta = _get(f"{API}/repos/{repo}/contents/{urllib.parse.quote(path)}")
    if isinstance(meta, list):
        raise RuntimeError(f"{repo}:{path} is a directory")
    sha = meta["sha"]
    blob = _get(f"{API}/repos/{repo}/git/blobs/{sha}")
    raw = base64.b64decode(blob["content"])
    commits = _get(f"{API}/repos/{repo}/commits?path={urllib.parse.quote(path)}&per_page=1")
    commit = commits[0]["sha"] if commits else ""
    return raw, sha, commit


def parse(kind: str, raw: bytes, shift: int) -> list[tuple[str, int]]:
    text = raw.decode("utf-8", errors="replace")
    rows: list[tuple[str, int]] = []
    if kind == "ag_csv":
        # class index,title,description  (quoted fields, header present)
        rd = csv.reader(io.StringIO(text))
        for i, rec in enumerate(rd):
            if len(rec) < 3:
                continue
            try:
                lab = int(rec[0]) - shift
            except ValueError:
                continue                        # header
            rows.append((f"{rec[1].strip()} {rec[2].strip()}".strip(), lab))
    elif kind == "reuters_zip":
        # nltk_data ships Reuters-21578 already split into one file per document plus `cats.txt`,
        # which lists "<split>/<id> <topic> [<topic> ...]" on every line.
        import zipfile
        zf = zipfile.ZipFile(io.BytesIO(raw))
        cats = {}
        for line in zf.read("reuters/cats.txt").decode("latin-1").splitlines():
            parts = line.split()
            if len(parts) >= 2:
                cats[parts[0]] = parts[1:]
        top = ("earn", "acq", "money-fx", "grain", "crude", "trade")
        for key, topics in cats.items():
            hit = [t for t in top if t in topics]
            if len(hit) != 1 or len(topics) != 1:      # single-label documents only
                continue
            try:
                body = zf.read(f"reuters/{key}").decode("latin-1")
            except KeyError:
                continue
            text = " ".join(body.split())
            if len(text) < 80:
                continue
            rows.append((text[:1500], hit[0]))
    elif kind == "bbc_csv":
        rd = csv.reader(io.StringIO(text))
        head = next(rd)
        col = {name.strip().lower(): i for i, name in enumerate(head)}
        ci, ti = col.get("content", 3), col.get("category", 0)
        for rec in rd:
            if len(rec) <= max(ci, ti):
                continue
            body = " ".join(rec[ci].split())
            if not body:
                continue
            rows.append((f"{rec[col.get('title', 2)].strip()} {body[:1200]}".strip(), rec[ti].strip()))
    elif kind == "trec_label":
        for line in text.splitlines():
            if ":" not in line:
                continue
            lab, q = line.split(":", 1)
            rows.append((q.strip(), lab.strip()))
    else:
        raise ValueError(kind)
    return rows


def encode_label(lab) -> int:
    if isinstance(lab, int):
        return lab
    return abs(hash(lab)) % 10_000          # stable within a run; the string is kept in the manifest


def build(name: str, spec: dict) -> dict:
    raw, blob_sha, commit = fetch_blob(spec["repo"], spec["path"])
    rows = parse(spec["kind"], raw, spec["label_shift"])
    # canonical label order so the ids are stable across processes
    labels = [lab for _, lab in rows]
    if all(isinstance(x, str) for x in labels):
        order = sorted(set(labels))
        lmap = {lab: i for i, lab in enumerate(order)}
    else:
        order = None
        lmap = {lab: int(lab) for lab in set(labels)}
    by_class: dict[int, list[str]] = {}
    for text, lab in rows:
        by_class.setdefault(lmap[lab], []).append(text)
    rng = __import__("random").Random(SLICE_SEED)
    out: list[dict] = []
    for lab in sorted(by_class):
        docs = by_class[lab]
        rng.shuffle(docs)
        for j, t in enumerate(docs[:N_PER_CLASS]):
            out.append({"id": f"{name}-{lab}-{j}", "text": t, "label": lab})
    rng.shuffle(out)
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{name}.jsonl"
    with path.open("w", encoding="utf-8") as f:
        for rec in out:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return {
        "corpus": name, "source_repo": spec["repo"], "source_path": spec["path"],
        "source_commit": commit, "blob_sha": blob_sha,
        "source_sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw),
        "file": f"data/real_text/{name}.jsonl",
        "file_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "docs_raw": len(rows), "docs_kept": len(out), "classes": len(by_class),
        "class_names": order, "per_class_cap": N_PER_CLASS, "slice_seed": SLICE_SEED,
        "note": spec["note"], "fetched": "2026-12-19",
    }


def main(argv: list[str]) -> int:
    names = argv[1:] or list(SOURCES)
    man_path = OUT / "MANIFEST.json"
    man = json.loads(man_path.read_text()) if man_path.exists() else {}
    for name in names:
        if name not in SOURCES:
            print(f"unknown corpus {name}; have {list(SOURCES)}")
            return 2
        try:
            rec = build(name, SOURCES[name])
            man[name] = rec
            print(f"{name:8s} {rec['docs_kept']:5d} docs  {rec['classes']} classes  "
                  f"{rec['bytes'] / 1e6:5.2f} MB raw  <- {rec['source_repo']}:{rec['source_path']}")
        except Exception as e:                                  # noqa: BLE001 — report, do not hide
            print(f"{name:8s} FAILED: {type(e).__name__}: {e}")
            return 1
    man_path.write_text(json.dumps(man, indent=2) + "\n")
    print(f"\nmanifest: {man_path.relative_to(Path(__file__).resolve().parents[1])}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
