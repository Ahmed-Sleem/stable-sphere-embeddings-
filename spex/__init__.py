"""Stable sphere embeddings — the measured horizon rule for contrastive temperature.

This package ships one idea and one table.

The idea: for a sphere-constrained (cosine) contrastive fine-tune of a sentence encoder, the thing that
decides how much two seeds disagree is not the temperature alone and not the schedule -- it is *how far the
run moves* the geometry, measured as drift. Temperature decides what that movement costs:

    T = 0.005   the quality end.  Highest class-NN, and the most seed-to-seed spread.
    T = 0.30    the reproducibility end.  5-8x less spread at the same drift, quality unchanged.
    T = 0.10    a hole.  Never interpolate into it.
    schedules   dominated by a constant temperature at both ends, on every corpus we tested.

The table: everything in `spex.data.ARMS` was measured on `sentence-transformers/all-MiniLM-L6-v2`, 150
steps, batch 32, three seeds, on real corpora. Nothing here is extrapolated -- `spex.recipe.recommend()`
interpolates *inside* the measured grid and refuses to leave it.
"""
from .data import ARMS, CORPORA, TEMPERATURES
from .metrics import (gram, pip, pip_matrix, spread, drift, class_nn, ndcg_at_k, recall_at_k,
                     effective_rank, hubness)
from . import select
from .harmony import neff, solve_temperature, harmony, ladder_harmony, calibrate_k
from .recipe import recommend, matched, TABLE_VERSION

__all__ = ["ARMS", "CORPORA", "TEMPERATURES", "gram", "pip", "pip_matrix", "spread", "drift",
           "class_nn", "ndcg_at_k", "recall_at_k", "effective_rank", "hubness", "recommend",
           "matched", "TABLE_VERSION", "neff", "solve_temperature", "harmony", "ladder_harmony",
           "calibrate_k", "select"]
__version__ = "0.6.0"
