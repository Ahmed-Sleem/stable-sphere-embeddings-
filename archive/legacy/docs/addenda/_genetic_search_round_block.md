

## Genetic-search block: five generations (work items G1–G5)
Protocol: `/home/user/landmark_genetic_workflow.md`; runner `/home/user/landmark_genetic_search.py`; full candidate populations/offspring/holdout metrics `/home/user/landmark_genetic_search_results.json`; stdout `/home/user/landmark_genetic_search.log`. Fixed external controls were raw, random-32, central-32. Each generation tested 10 candidates, retained five, then formed five offspring from the retained parents. Test/search set: 4 geometries × 4 drifts × 8 independent datasets/cell, calibration documents disjoint from evaluation docs. Final heldout: 20 new datasets/cell. Score guardrails and metrics are in code.

### G1 initial population (10)
- fps-fixed24-p1
- pivot-fixed24-p1
- hybrid-fixed24-p1
- fps-fixed32-p.9
- pivot-fixed32-p.9
- hybrid-fixed32-p.9
- pivot-CV-oneSE-gate-loose
- pivot-CV-noiseFloor-gate-loose
- pivot-CV-oneSE-gate-strict
- hybrid-CV-oneSE-gate-strict

Top 5 kept: pivot-CV-oneSE-strict; hybrid-CV-oneSE-strict; pivot-CV-oneSE-loose; pivot-CV-noiseFloor-loose; pivot-fixed32-p.9. The loose gate methods achieved median relative PIP improvements ~6.3–6.4% but only passed all preregistered guardrails in 13/16 morphology×drift cells. The fixed p=.9 method passed 12/16. Strict gate variants passed all 16 cells largely because they fell back or selected p=1/no-op; they did not improve on raw.

### G2–G5 evolutionary mutations and survivors
Five offspring were created from the current top five each generation, varying selector (pivot/FPS/hybrid), count (fixed/oneSE/noise-floor), and power/gate (p=.9/.95/strict/loose). Exact parent/child records are in JSON.
- G2 survivors: pivot-CV-noiseFloor-strict; pivot-CV-oneSE-strict; hybrid-CV-oneSE-strict; FPS-CV-noiseFloor-loose; pivot-CV-oneSE-loose.
- G3 survivors: pivot-CV-noiseFloor-strict; hybrid-CV-noiseFloor-strict; pivot-CV-oneSE-strict; FPS-CV-oneSE-strict; hybrid-CV-oneSE-strict.
- G4 survivors: pivot-CV-noiseFloor-strict; hybrid-CV-noiseFloor-strict; FPS-CV-noiseFloor-strict; pivot-CV-oneSE-strict; FPS-CV-oneSE-strict.
- G5 survivors are the same five as G4; the population converged on strict-gate/no-op variants. This is not proof the methods won: the fitness prioritized no guardrail regressions over gains.

### Final holdout (fresh seeds, 20 per cell)
Overall heldout means, order PIP / Gram rho / top-10 Jaccard / clean fidelity / class NN:
- **Raw baseline:** .33264 / .88730 / .77039 / .23346 / .57736.
- Random-32 baseline: .33792 / .88469 / .76752 / .23741 / .57730.
- Central-32 baseline: .33846 / .88444 / .76710 / .23800 / .57715.
- Best retained candidate, pivot+CV-noiseFloor+strict: .33292 / .88710 / .77019 / .23367 / .57731.
- Pivot+CV-oneSE+strict: .33305 / .88711 / .77022 / .23360 / .57731.
- FPS+CV-oneSE+strict: .33324 / .88703 / .77007 / .23381 / .57736.
- Hybrid+CV-noiseFloor+strict: .33325 / .88689 / .76990 / .23393 / .57720.
- FPS+CV-noiseFloor+strict: .33355 / .88683 / .76988 / .23419 / .57732.

The raw baseline is better than all five retained candidates on the main average stability/fidelity metrics (candidate differences are small; random/central controls are worse still). Strict-gate modes selected raw fallback for most heldout dataset/condition instances and p=1 for the rest; the five-generation population therefore converged toward safe no-ops. Loose-gate candidates looked better on PIP in search but failed guardrails in several cells and did not survive. **No evolved method beat raw without tradeoffs on this benchmark.** This is the correct “no advancement” result, not a reason to relax guardrails after seeing holdout.

### Reading the result / workflow correction
- Elitism kept five configurations, but it did not ensure scientific improvement; it only protected them from being dropped by later mutations. The scoring rule made conservative no-op variants dominate because safety had priority.
- Keep raw at actual rank #1 in the table. The evolutionary candidates can occupy the next slots, with random/central controls placed by measured performance, not forced under/over them.
- The custom hybrid selector remained no better than pure pivot; pure pivot is simpler. FPS-only and hybrid variants are retained in the archive, not preferred.
- Do not claim a method advantage. Need a new generation objective only if it can preserve safety while explicitly requiring a reproducible paired gain over raw; otherwise retain raw as selected procedure.
- This remains synthetic post-processing, not a test of the actual neural sphere generator.
