# Algorithmic spherical-landmark research history

## User direction, baselines, and guardrails (current)
The user's two explicit baselines for future comparisons are:
1. **Raw spherical embeddings** (no alteration).
2. **Random or central landmarks** (simple landmark baseline).

Preferences for new methods:
- Like **FPS** because it is simple and atomic, but considers it naive and dislikes its results.
- Wants FPS and **pivoted-Cholesky** merged, not treated as competing unrelated tricks.
- Likes spectral power but only if made safer.
- Likes Nyström + spectral adjustment in concept; prior performance was inadequate.
- Wants a final method explained as simple, logical steps/rules—not a pile of disconnected options.
- Keep iterating, testing ablations, studying/searching, learning from failure, and documenting. Do not present a “perfect” method without evidence.
- **At the end of every progress response, include only the ranked active top five in a simple chat table** (best first), with how each works and current evidence. Remove the weakest from this active table whenever new evidence changes the ranking; keep full historical failures/ideas in this Markdown audit trail.

No learned selector, no hard-coded document IDs. Main outcomes are cosine/Gram consistency, neighborhood relations, and fidelity to ordinary raw spherical geometry. Keep exact same-seed replay separate from independent-seed agreement, changed data, changed hyperparameters, and different runtime. Synthetic CPU tests are exploratory and are not encoder evidence. Avoid consensus collapse and oracle leakage. Do not alter manuscript/results without authorization.

## Simple definitions of metrics
- **PIP error**: pairwise Gram difference between two runs; lower means runs agree more.
- **Gram rho**: correlation of pairwise cosine similarities; higher means relative geometry agrees more.
- **Top-10 Jaccard**: overlap of each point's ten nearest neighbors across runs; higher means local neighborhoods agree more.
- **Clean fidelity**: difference from the known original synthetic geometry; lower means the method changed geometry less.
- **Class NN precision**: share of top-ten neighbors with the same synthetic label; only a rough utility guardrail, not meaningful for uniform/random labels.

## Chronological idea/result history

### Rounds 1–2: 20 initial variants
Script `/home/user/landmark_algorithm_rounds.py`; log `/home/user/landmark_screen.log`. Three synthetic cases (rotation-only, mild diagonal drift/noise, strong diagonal drift/noise), 8 outputs each.
- R1 hash/uniform fixed IDs; R2 seeded random; R3 FPS; R4 pivoted-Cholesky; R5 adaptive coverage stopping; R6 fixed nested multi-scale 4/8/16; R7 adaptive nested scales; R8 LBO mean; R9 LBO median; R10 FPS multi-scale LBO; R11 D-optimal; R12 robust/clipped FPS; R13 density-stratified coverage; R14 perturbation-stable pivots; R15 adaptive nested scales; R16 LBO-Huber; R17 robust perturbation-reference ensemble; R18 influence-pruned landmarks; R19 weighted block ensemble; R20 adaptive multi-scale robust LBO.
- Rotation-only raw Gram is exactly invariant (PIP 0, rho 1, neighbor overlap 1). It is a control, not an improvement opportunity.
- Mild raw: PIP .3059, rho .9430, Jaccard .7654, clean-reference error .2155, class NN .3032. Strong raw: .6570/.7727/.5413/.4637/.2967.
- Ordinary landmark signatures often worsened geometry; e.g. mild FPS: PIP .7472, rho .8870, Jaccard .6533.
- R17 was the strongest early method on the simple mild/strong proxy, but gains were modest and reference fidelity worsened; it used a perturbation consensus target and was not validated as a deployable method. R20 generally underperformed raw.
- First adaptive stop (median nearest-neighbor radius) selected roughly 90/120; another one-standard-error Nyström attempt selected all 120. Stopping was unresolved.

### Round 3: cross-fitted consensus and shrinkage
`/home/user/landmark_consensus_round3.py`, logs `round3_2026.log` … `round3_2030.log`. Five data seeds, mean/median/trimmed/Huber reference aggregation, anchor counts and lambda sweep.
- Mild raw mean PIP/rho/Jaccard/fidelity/class ≈ .346/.927/.730/.244/.331; mean shrink .8 ≈ .069/.997/.938/.094/.336.
- Strong raw ≈ .699/.747/.515/.494/.320; shrink .8 ≈ .140/.987/.877/.186/.333.
- These striking PIP values were not independent generalization: related runs on the same synthetic input contributed the reference, and high shrinkage makes outputs converge on it. Consensus collapse is an invalid primary success claim. Retain as a transductive denoising diagnostic only.

### Adaptive diagnostic, failed by design
`/home/user/adaptive_landmark_consensus_test.py`, `adaptive_landmark_test_v4.log`. Exposed tautological consensus evaluation: at full shrink all held-out outputs become the same consensus, yielding zero inter-run error by construction. A tiny ridge in the Nyström one-SE selector returned 120/120 anchors; multi-scale collapsed to one scale. Do not use as evidence of success.

### Rounds 4–6: direct spherical-kernel tests and p selection
Round 4: `spherical_landmark_round4.py`; only corrected log `spherical_round4_v2.log` is valid. A first metric implementation treated Gram matrices as feature vectors; initial `spherical_round4.log` is invalid. Final screen tested raw, centering, PCA, spectral powers, Nyström FPS/central, LBO, multi-scale, angular and polynomial similarities on 30 datasets per regime.
- Mild raw PIP/rho/Jaccard/fidelity/class .3158/.9362/.7218/.2240/.2384; full-Gram spectral power .5 .2583/.9498/.7484/.2640/.2349.
- Strong raw .7125/.7137/.4357/.5112/.2339; p=.5 .5810/.7599/.4763/.4616/.2317.
- Thus spectral flattening improved inter-run consistency but had a modest fidelity/class cost. Rotation-only raw was already perfect. Small-rank Nyström and multi-scale/LBO were generally poor.

Round 5: `spherical_landmark_round5.py`; `spherical_round5.log`, 40 datasets per regime (mixture, mild, strong, anisotropy, outliers). Tested powers .35/.5/.65/.8, Nyström counts 16/32/48/64, nonlinear kernels.
- Mild raw PIP/rho/Jaccard/fidelity .3359/.9236/.6899/.2388; p=.5 .2868/.9298/.7006/.3055; p=.8 .3112/.9274/.6969/.2417.
- Strong raw .7025/.6972/.4080/.5077; p=.5 .5865/.7209/.4285/.4869; p=.8 .6456/.7114/.4198/.4827.
- Fixed anisotropy raw .4779/.8564/.5871/.3390; p=.5 .3369/.9056/.6579/.3287; p=.8 .4148/.8780/.6176/.3095.
- Outlier cases had mixed rank/Jaccard/fidelity results. Polynomial/angular transformations sometimes made PIP numerically smaller by changing scale without improving neighborhoods. Small Nyström counts degraded; m≈d approached full spectral power.

Round 6: `spherical_landmark_round6.py`; `spherical_round6.log`, 50 datasets per regime. Calibration-only p selection minimized PIP subject to ≥90% raw top-10 retention; selected p=.8 in all drift regimes and p=1 on exact rotations. Mild raw PIP/rho/Jaccard/fidelity .3358/.9235/.6894/.2387; selected .8 .3113/.9273/.6962/.2415. Strong raw .7014/.6971/.4076/.5069; selected .8 .6453/.7110/.4195/.4824. Modest evidence of a gate, but it picked the same p almost everywhere and outliers/class utility remained mixed.

### Rounds 7–9: disjoint-document Nyström and guardrails
Round 7: `spherical_landmark_round7.py`; `spherical_round7.log`. Select anchors only among calibration documents; evaluate different test documents. Compared FPS Nyström, powered Nyström, LBO, multi-scale; CV count selection used calibration docs only. CV usually selected the largest budget 40, so stopping still failed.
- Mild raw .2155/.9571/.8389/.1532/.6230; m40 power .8 .1867/.9600/.8448/.1779/.6153.
- Strong raw .5151/.7797/.6433/.3696/.6115; m40 power .8 .4458/.7921/.6528/.3486/.6041.
- Anisotropic raw .3418/.8991/.7589/.2415/.6226; powered .2828/.9131/.7740/.2314/.6144.
- Outlier raw .5022/.7678/.6818/.3424/.6111; powered .4499/.7679/.6833/.3439/.6037.
- LBO subsets and multi-scale averages did not help.

Round 8: `spherical_round8.log`, p and raw-blend ablations. p=.65 often gave stronger PIP reduction but somewhat more utility/fidelity cost than p=.8; .95 approached raw. Raw blending attenuated both changes. This is a stability/geometry tradeoff, not a free win.

Round 9: `spherical_landmark_round9.py`; `spherical_round9.log`, 40 new datasets per condition. Cross-fitted selection with 90% neighbor retention selected p=.8 in 159/160 cases and .9 once. The “adaptive” choice was effectively fixed .8. A low-rank implementation of Nyström power was numerically checked against full eigendecomposition (max absolute error <7e-11 in tested cases), but it did not change the evidence.

### Rounds 10–11: generalization and vMF counterexamples
Round 10: `spherical_landmark_round10.py`; `spherical_round10.log`, 20 datasets per geometry × drift; mixture, vMF-like, low-rank, uniform sphere.
- vMF strong raw PIP/rho/Jaccard/fidelity/class .3846/.8530/.6862/.2799/.8974; p=.8 .3405/.8376/.6794/.3383/.8640. Lower PIP hid worse rank, neighborhoods, fidelity and class NN. This is a decisive warning: PIP alone can reward geometry distortion.
- Mixture and uniform often improved on PIP/rho/Jaccard under drift, with some fidelity/class loss. Low-rank was mixed. Ignore class precision for uniform random labels.

Round 11: `spherical_landmark_round11.py`; `spherical_round11.log`. Calibration gate (≥90% top-10 retention) sometimes selected p=1 for vMF mild/outlier but still selected powers <1 on enough strong/anisotropic vMF cases to cause loss. The guard was insufficient.

### Rounds 12–13: merge selector logic and stopping
Round 12: `spherical_landmark_round12.py`; `spherical_round12.log`. Compared FPS, pivoted-Cholesky, centrality, leverage, random at m=24/32/40.
- At m=24, pivoted-Cholesky often beat FPS. Mixture mild PIP/rho/Jaccard .2675/.9407/.8126 vs FPS .2902/.9312/.7988; mixture strong .6150/.7124/.5893 vs FPS .6326/.6975/.5808; vMF mild .2014/.9545/.8248 vs FPS .2193/.9448/.8128.
- At m=40, selectors were virtually identical because the span was already covered. No selector wins universally.

Round 13: `spherical_landmark_round13.py`; `spherical_round13.log`. Three-fold one-standard-error CV on calibration documents chose smaller budgets for low-rank geometry: low-rank mild m=12–24, strong 24–32, anisotropic 8–32, outlier 12–28. Mixture/vMF/uniform mostly m=32 (source d=32), sometimes 36. Thus stopping started to behave sensibly for low rank, but was not a compression win for full-rank embeddings.
- Mixture mild raw .2151/.9569/.8374/.1522/.6090; CV Nyström+p=.8 .1863/.9599/.8420/.1776/.6012.
- Mixture strong raw .5154/.7784/.6400/.3679/.5983; candidate .4485/.7893/.6502/.3497/.5922.
- vMF mild raw .1601/.9748/.8617/.1137/.9330; candidate .1424/.9711/.8591/.2300/.8978.
- vMF strong raw .3851/.8578/.6920/.2789/.9103; candidate .3402/.8410/.6840/.3377/.8775.
- Low-rank mild/anisotropic often retained neighbors and rank but fidelity error increased slightly.

### Round 14: simple merged selector and conservative adjustment gate
Script `/home/user/spherical_landmark_round14.py`; results `/home/user/spherical_round14.log`; 20 datasets each, four geometries (mixture, vMF, lowrank, uniform) × four drift conditions.
Proposed simpler rule tested:
1. On calibration documents, initialize with a central point.
2. Repeatedly select the point balancing both farthest-point coverage and pivoted-Cholesky residual variance (geometric mean of their normalized scores). This explicitly combines FPS and pivoting in one greedy score.
3. Choose the smallest landmark count within one standard error of the best three-fold CV reconstruction score.
4. Try spectral powers .65/.8/.9/1 only if calibration checks retain ≥95% top-10 neighbors, cosine-Gram rank correlation ≥.98 against raw, and improve run-to-run PIP. If no candidate passes, return raw embeddings (safe fallback).

Round 14 was the most conservative and more promising variant. Mixture mild selected m=32 in 13/20, m=36 in 7; p=.9 in all 20. Raw PIP/rho/Jaccard/fidelity/class .2179/.9563/.8331/.1544/.6252; gated candidate .2062/.9564/.8344/.1578/.6202. Mixture strong raw .5197/.7765/.6348/.3713/.6152; candidate .4890/.7815/.6416/.3578/.6121. Mixture anisotropic raw .3387/.9006/.7560/.2410/.6240; candidate .3110/.9064/.7654/.2291/.6197. Improvements were modest but did not have the severe p=.8 vMF failure in mean results.
- In vMF mild, p gate returned raw/no-op in 11/20; vMF outlier in 16/20. Vmf strong allowed p=.9 in 9, p=1 in 1, and raw fallback in 10. The safety rule mostly backed off; small residual changes in fidelity/class remained in some vMF means. Do not call it a guarantee.
- Low-rank CV counts were mostly 12–24, showing cost adaptation. Uniform/mixed full-rank generally chose 32–36. At m=32–40, selection policy differences were small because the span was nearly saturated.
- A harmless numerical warning in the first Round 14 run came from evaluating a score on already-selected pivots; fixed afterward and deterministic output order sanity-checked. The archived aggregate run is from the equivalent logic before that warning-only fix.

## Rounds 15–20 — matched baselines, simplification, stopping and safety

### Round 15: paired selector baseline test
Script `/home/user/spherical_landmark_round15.py`; paired per-seed records `/home/user/spherical_round15_perseed.csv`; summary `/home/user/spherical_round15.log`. Compared raw vectors; random, central, FPS, pivot, custom FPS×pivot hybrid landmark sets; Nyström at fixed m=24 with p=1 and p=.9. 25 paired data seeds per shape/drift.
- At m=24, **all landmark approximations lost substantially to raw** in full-rank mixture/vMF cases. Example mixture mild: raw PIP/rho/Jaccard .218/.956/.837; pivot-Nyström p=1 .295/.940/.810; random .336/.921/.784; central .330/.925/.793. Hybrid p=.9 was .286/.939/.809—better than random/central but still worse than raw.
- Kernel pivoting generally beat FPS, random and central at the same low budget, but neither pivot nor custom hybrid made a 24-point approximation good enough.
- On low-rank inputs, Nyström m=24 closely reproduced raw; selector differences were negligible.
- Paired bootstrap CIs for differences are included in the log and CSV. PIP/rho/Jaccard deterioration for m=24 was consistent in full-rank cases; do not recommend this budget there.

### Round 16: stopping rule against known latent ranks
`/home/user/spherical_landmark_round16.py`; `/home/user/spherical_round16.log`. Synthetic input with known intrinsic ranks 4,8,16,32,48, varying noise. The prior 3-fold one-standard-error CV rule selected maximum m=64 in every condition, including low-rank examples. This is a failure of the exact CV target/configuration: within-view kernel reconstruction keeps rewarding small noisy components. The previous rule’s low-rank successes were not universal.

### Round 17: noise-floor stopping ablation
`/home/user/spherical_landmark_round17.py`; `/home/user/spherical_round17.log`. Stopping when approximation error dropped below between-run kernel variance selected m close to known rank for low-noise data: q=4→m4, q=8→m8, q=16→m16, q=32→m32. At noise=.1 it often selected max rank or underselected; q=8/16/32 examples showed higher held-out fidelity error than raw. It is a useful candidate stopping signal but not safe alone. Count selection must be coupled to a held-out geometry gate, and sometimes should abstain from compression.

### Round 18: same-seed replay control
`/home/user/spherical_landmark_round18.py`; `replay_a.json`, `replay_b.json`. In two fresh processes, raw, kernel-pivoted Nyström, custom-hybrid Nyström, and fixed-seed random landmarks produced matching SHA-256 hashes. All outputs were finite and row-normalized. Changing only the random-landmark method seed changed that baseline’s hash; deterministic raw/pivot outputs stayed identical. This establishes deterministic replay for this NumPy proxy only, **not a unique advantage** and not a neural encoder result. A correctly seeded ordinary baseline replays too. The Nyström method’s unit embeddings are obtained by low-rank factorization; previous scripts often reported their Gram matrices, not vector embeddings—keep that distinction explicit.

### Round 19: held-out final baseline comparison
`/home/user/spherical_landmark_round19.py`; per-seed `/home/user/spherical_round19_perseed.csv`; summary `/home/user/spherical_round19.log`. 30 paired datasets per shape × drift, with raw, random/central, FPS, pivot, and guarded pivot+CV+spectral gate. CV chose about m=32 on full-rank cases and lower counts (mean 15–26) on low-rank data. Results:
- Mixture mild raw PIP/rho/Jaccard .2173/.9565/.8347; guarded pivot .2023/.9580/.8371. Paired 95% bootstrap Δ(PIP,rho,J) = [-.0149,+.0015,+.0024], interval PIP [-.0154,-.0145], rho [.0013,.0017], J [.0010,.0037]. Modest but consistent synthetic gain, with class NN .6225→.6193 and slightly worse fidelity.
- Mixture strong: raw .5197/.7767/.6428; guarded .4858/.7828/.6439. PIP/rho improve; small class/fidelity trade.
- Mixture anisotropic: raw .3397/.9000/.7594; guarded .3105/.9065/.7663. Improvement across stability metrics, class NN slightly lower.
- vMF strong: raw .3857/.8582/.6944; guarded .3743/.8543/.6923. PIP lowers, but rho and Jaccard worsen; fidelity/class also worsen. The safety gate is still not sufficient to assert “safe” across morphologies.
- Outlier conditions are mixed; the gate often falls back to raw. Full per-seed paired deltas/CIs in the saved log/CSV.
- At m≈32, pivoted Nyström p=1 often matched raw; random/central/FPS usually lost more. Thus high enough rank helps, but provides little or no compression versus d=32.

### Round 20: stricter safety-gate thresholds
`/home/user/spherical_landmark_round20.py`; `/home/user/spherical_round20.log`. Compared loose checks (≥95% top-10 retention, ≥.98 raw-vs-transformed Gram rho) against strict (≥98%, ≥.995) on 30 new seeds.
- Strict gate mostly backed off to raw or p=1 on vMF and outlier cases; this prevented most of the large morphology-specific changes.
- But it also backed off on mixture cases where p=.9 had produced the clearest gains. Thus strict safety costs efficacy; loose safety allows some structural harms. No threshold delivered universal improvement and preservation.

## Revised direction after round 20
A literature check found a direct conceptual connection: pivoted Cholesky greedily chooses the point with largest unexplained kernel residual (feature-space distance to the selected span), whereas ordinary FPS chooses the point farthest from the nearest chosen point. They are related “farthest” rules, but not identical objectives. A 2026 preprint explains the RKHS connection (https://arxiv.org/html/2601.03706v3); it explicitly does not claim a new algorithm. Our extra geometric-mean FPS×pivot score was not better than pure pivoting in the paired test and added an arbitrary knob. **Drop that custom hybrid.** The cleaner merge of the user's wish is to use kernel-pivoted Cholesky as the feature-space, residual-aware version of farthest-point selection, and retain ordinary FPS only as an ablation/control.

The guarded pivot+CV+power pipeline has the best synthetic balance to date, but it is not universal: moderate mixture cases improve; vMF-like geometry can lose fidelity/local neighborhoods; strict gates can erase the gain. CV stopping is data-dependent on some low-rank cases but failed on a separate known-rank/noise sweep. Do not call the pipeline safe, mature, or perfect. All current screens are CPU synthetic post-processing proxies. They do not train the requested `sphere_embeddings(dataset, hyperparameters, seed)` encoder, and there is no genuine encoder run in this workspace. Preserve same-seed replay as a separate primary objective; ordinary deterministic baselines can also replay.

## External study notes
- Nyström landmark coverage/conditioning are established topics; selected references: https://arxiv.org/html/2102.05215 and https://cse.hkust.edu.hk/~jamesk/papers/icml08.pdf.
- Anchor/relative representations are prior art: https://arxiv.org/html/2411.19719v1.
- Spectral reweighting/tempered kernel targets are established ideas; related example: https://arxiv.org/html/2610.15429v1.
- These are reconnaissance references only, not novelty clearance.

## Rolling best-five tracker — update after every new experiment
Only these five entries are shown as the active shortlist in chat. Keep the full rounds, ablations, and failures above as the audit trail; do not delete historical evidence. Rerank/drop an entry only when new matched evidence supports the change. Raw and random/central remain the user's named baselines and must stay in every future comparison.

1. **Kernel-pivoted Nyström + calibration-selected spectral power + raw fallback (best provisional candidate).** Select the point least explained by current kernel landmarks; choose count from calibration CV; transform only if calibration preservation checks pass. Modest gains for mixture-like synthetic cases; vMF still has failure cases. No real-encoder validation.
2. **Raw spherical embeddings (baseline and fallback).** No processing; strongest reliable reference, exact under orthogonal rotations, and must remain in every comparison.
3. **Kernel-pivoted Cholesky / residual-aware FPS.** Deterministic selector; usually beats random/central/FPS-only under small budgets, but m=24 still loses to raw on full-rank examples. At m≈d it often matches raw and adds little compression.
4. **Calibration-selected landmark count (CV/noise-floor stopping).** Returns smaller counts on some low-rank, low-noise inputs. One-SE CV failed in a known-rank sweep, while noise-floor stopping could underfit noisy data. Keep only as a guarded component, not a winner alone.
5. **Random or central landmarks (required baseline).** Simple control, generally weaker than kernel pivoting; retain for comparisons, not as a promising lead method.

**Dropped from the active five:** custom weighted FPS×pivot hybrid (no clear advantage over pivot; arbitrary score), standalone FPS-only (less reliable than kernel pivot), LBO, multi-scale averaging, unguarded spectral power, and consensus shrinkage. Their full histories remain above.

Next: test on real encoder outputs with same-seed and independent-seed controls, inspect the actual generator objective, and measure runtime/memory. Current landmark tests are synthetic post-processing, not validation of `sphere_embeddings(dataset, hyperparameters, seed)`.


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


## User clarification and history audit (2026-12-19)
User clarified that future notes/constraints about candidate methods apply to **new methods only**; continue the ordinary genetic-search cycles when asked to resume, rather than treating notes as a reason to stop the process. Before every future work block, reread this history and `landmark_genetic_workflow.md`. Current instruction for this turn: do not continue any genetic cycles; audit prior history for potentially excluded methods and retest those if warranted. Reporting tables must include a distinct same-data/run stability column, separate from independent-seed/data robustness and geometry fidelity.

### Audit for prior methods excluded from genetic pool
The five-generation population did not include the strongest prior standalone pipeline exactly: Round 14's joint FPS+pivot order + calibration CV count + calibration spectral-power gate, nor Round 19's guarded pivot+CV+power. These were excluded due to encoding simplification (the genetic candidate vocabulary did not represent the joint selector / exact calibration gate), not because evidence showed them inferior. This is an omission from the evolutionary search, not a historical result to erase.

These archived methods already have prior matched tests and should be included as archived comparators in the next properly designed non-search audit / future search candidate pool:
- Round 14 exact pipeline: 20 seeds per each of 16 morphology×drift cells, own benchmark generation. It improved several mixture means but gate backed off often on vMF/outliers; not a universal safe win.
- Round 19 guarded pivot pipeline: 30 paired seeds per cell against raw and selector baselines; mixture gains but vMF rank/neighborhood/fidelity/class regressions. It was not tested on the genetic-search runner's exact holdout, so do not compare its summary numbers directly to genetic holdout rows.

No new genetic cycle or re-evaluation run was performed during this audit. The existing evidence is sufficient to identify these as omitted candidates requiring inclusion in a future matched comparison; it is not sufficient to assign them an apples-to-apples rank against the genetic holdout.

### Same-data repeatability vs independent-seed robustness
Round 18 tested two fresh processes on identical synthetic inputs/configuration and found matching SHA-256 hashes for raw, pivot, custom hybrid, and fixed-seed random outputs. Thus those implementations replayed deterministically in this NumPy proxy. The raw baseline was **not unstable** on identical data/settings in that test; it was exactly repeatable, like deterministic candidate implementations. This does not answer whether a real stochastic encoder's outputs vary across repeated training runs. Independent-seed results elsewhere measure robustness/consistency across newly generated datasets, not same-input replay. Future tables must report these axes separately and mark “not measured” where applicable; don't use the phrase “baseline not stable” absent repeated stochastic encoder evidence.

### Future table requirement
Add columns: measured rank; method (baseline/candidate); plain-language steps; paired evidence; **same-data/same-settings repeatability** (e.g. exact replay hashes/metric variation); independent-seed/changed-data robustness; evidence scope. Do not equate deterministic replay with geometry advantage. Baselines stay ranked by evidence and must not be forced below candidates.


## Fresh local raw baseline + method audit + GA cycle block (2026-12-19)
This was executed locally on CPU, per user request, with no actual neural encoder. Runner `/home/user/sphere_stability_cpu_genetic.py`; complete stdout `/home/user/sphere_stability_cpu_genetic.log`; machine-readable records `/home/user/sphere_stability_cpu_genetic_results.json`.

### Fixed challenge
Re-used the small fixed challenge in `landmark_15_method_screen.py`: 144 synthetic points, 20-D input, 12-D mock embeddings, 4 synthetic classes, 8 independent random-map/noise mock runs; fixed data-generation RNG seed 31 and per-run RNG seeds 100–107. All methods were evaluated on the same point identities, input data, mock runs, metrics, and reference. Metrics: cross-run pairwise Gram PIP, Gram Spearman rho, top-10 neighbor Jaccard, fidelity to known synthetic input Gram, class-neighbor precision. This directly tests an intentionally stochastic toy embedding generator; it is not a neural encoder and cannot verify the real raw generator.

Raw baseline over independent mock-run seeds: PIP 1.62159, rho .28943, Jaccard@10 .17098, clean-reference error 1.16586, class NN .31016. Reconstructing raw seed 100 on the same X/config/seed gave exact array equality (max abs diff 0; SHA-256 `098ac91487e7457529bac6f4451b3af410964ca4db69dcd3bdfbf88a01dc05ab`). This means this toy raw is unstable across deliberately different seeds yet exactly reproducible under a fixed seed. That is the distinction the real baseline must test.

### Re-screen of all 15 implemented historical fixed-matrix ideas
All 15 methods in `/home/user/landmark_15_method_screen.py` were freshly run on this same fixed challenge in the unified runner. All metrics are in JSON/log. For screening, eligibility used preregistered *toy-only* thresholds: ≥5% PIP improvement, rho and Jaccard drops no more than .01, clean fidelity worsening no more than .05, class NN drop no more than .03. The provisional top 5 by multi-metric utility were:
1. L9 leave-block-out anchor ensemble: PIP .34903; rho .95934; J@10 .77093; ref err .76837; class NN .34748.
2. L5 perturbation-uncertain landmarks: .33759; .96794; .77443; .91806; .33993.
3. L3 farthest-coverage landmarks: .33747; .96917; .78085; .93339; .35269.
4. L4 perturbation-stable landmarks: .33819; .96829; .77986; .96220; .34288.
5. L2 seeded-random landmarks: .33820; .96904; .78259; .98063; .34297.
Raw values above. The ranking prioritizes stability with quality guardrails; these are selected only from this one toy challenge. Note uncertainty-selected landmarks were not uniquely good; top-five margins are not inferential.

Excluded from the top five: L1 fixed-uniform landmarks (very close to L2, lower class precision); L6 multiscale (lower PIP but worse neighborhoods); L7 uncertainty-adaptive (worse PIP and class NN); L8 pair-reliability weighting, L10 capped trust region, N1 local rank skeleton, N2 shared PCA, N3 full-Gram tether, N4 perturbation ensemble, N5 Procrustes. Full exact metrics are stored in results. Procrustes correctly did not change Gram metrics. Old all-run consensus was not eligible as a single-run method; it collapses run outputs by construction.

### Five genetic generations
Used initial 10 configurations: the screen top five, each at alpha=.55 and alpha=.85. Retained top five and generated five offspring per generation, only by recombining/mutating genes of surviving families; no eliminated method family re-entered. Each generation evaluated 10 candidates against the same fixed mock runs and raw baseline. Complete parent configurations/scores are preserved in result JSON.
Final generation top-five configs and metrics (same order as above metrics):
1. Farthest coverage + perturbation-stable landmark blend, alpha=.99: PIP .39518, rho .95096, J@10 .73844, reference error .80240, class NN .36102.
2. Leave-block-out + uncertainty-landmark blend, alpha=.98: .41407, .94433, .72083, .75889, .35625.
3. Same L9+L5 pair, alpha=.97: .42926, .94007, .71019, .75847, .35694.
4. Farthest + perturbation-stable, alpha=.95: .45608, .93415, .70337, .79905, .35981.
5. L9+L5, alpha=.94: .47629, .92595, .68150, .75795, .35477.
All pass the toy eligibility thresholds; none should be considered a real model winner. G5 offspring tended toward high alpha, showing increasing tether strength reduces toy run variability. That may reflect the planted common reference, and must be checked on held-out synthetic conditions and actual training.

### Historical audit limitation
This common challenge covers the 15 method functions implemented in the landmark stability screen. It does **not** truthfully retest every old item in rounds 1–20, all round 14/19 pipelines, the previous genetic config family, or training-time methods (reference-geometry loss, anchor-neighborhood loss, two-view consistency, spectrum regularization, EMA, etc.) because those are distinct training implementations and no encoder is present. Their statuses and reasons are recorded in the main protocol/history; do not claim a universal all-history bake-off. To add the training-time candidates later, local CPU code needs a small trainable toy encoder implementing each loss under the same fixed benchmark, then the finalists move to Kaggle.

### Correct interpretation
The local experiment **does** demonstrate a toy target analogous to the user's concern: raw output geometry varies across independent random seeds on the same synthetic data, while the same seed reproduces exactly. It does not establish that the user's normal sphere encoder has the same level/type of instability. The result's broad improvements are synthetic and partly depend on a fixed reference derived from the challenge, so they are optimistically biased. Do not apply the toy ranking directly to production or call the candidates stable without qualification.


## Test/metrics suitability, literature direction, and novelty audit (2026-12-19)
This section was added after the CPU search so the initial five, fixed test and genetic protocol remain together in this master file. Read it before every later cycle.

### Fixed initial population preserved
The five initial method families remain archived unchanged in `sphere_stability_cpu_genetic_results.json` under `provisional_top5` and were the five parents entering generation 1 (each instantiated at alpha=.55 and .85). They are not silently replaced by the evolved G5 configurations. Genetic selection can remove a family from the *active* pool under the agreed rules, but its initial definition/score/hash stays in archive.

### Local metric-logic validation run
The unified runner now also runs explicit positive/pathological controls on the exact same toy challenge:
- Duplicate matrix: PIP=0, Gram rho=1, Jaccard@10=1 (expected).
- Orthogonal coordinate rotation of the same vectors: max Gram error 7.8e-16, PIP 5.0e-16, rho=1, Jaccard=1 (expected; rules out coordinate-wise confusion).
- Progressive injected-noise dose over the same 8 mock run IDs: sigma 0/.02/.05/.1/.2/.4 gave PIP 0/.151/.374/.713/1.204/1.578; rho 1/.994/.966/.870/.582/.168; Jaccard@10 1/.898/.764/.556/.273/.110. All change in expected directions. This validates sensitivity of the metrics to the deliberately injected noise, not their external validity for language.
- Collapse trap: eight identical nearly-collapsed representations score PIP=0, rho=1, Jaccard=1, but effective rank≈1.0 (raw mock effective rank≈10.1), clean-reference error 4.12 (raw 1.17), class NN=.25 (raw .310). Thus stability-only fitness is invalid; rank/fidelity/meaning guardrails are necessary. Collapse must be an explicit negative control every cycle.
- Each of the five initial full method configurations at alpha=.85 and each of five generation-5 full configurations was replayed twice. Every one gave bitwise-identical arrays in this pinned CPU run (max vector and Gram difference 0). A separate fresh-process rerun reproduced all 10 output hashes exactly. This eliminates the previous missing full-method replay entry for this proxy. It tests deterministic post-processing, **not** seed variability of a trained encoder.

### Search scoring correction
An audit caught a sign error in the interim fitness utility: class-neighbor precision improvements were subtracted instead of rewarded. That interim GA ranking is discarded. Fixed sign, reran all five generations, and the JSON/log in the workspace are from the corrected run. Final corrected G5 leaders are L3+L5 (alpha .99), L9+L3 (.97), L9+L3 (.95), L3+L5 (.95), and L9+L3 (.93). Full per-candidate metrics and all 50 evaluations live in the JSON. Their toy metrics: PIP .378/.389/.417/.437/.446; Gram rho .956/.954/.946/.941/.938; J@10 .747/.744/.727/.708/.711; clean fidelity error .813/.828/.825/.808/.823; class NN .355/.356/.355/.356/.353. The initial five remain the generation-1 parent archive. Do not claim these are real encoder winners.

### Research validation of the problem direction
The direction is scientifically legitimate: seed-dependent instability in learned embedding spaces is documented, and the key methodology—matching identical examples, comparing global geometry and local neighborhoods across reruns, then separately protecting utility—is consistent with relevant literature. But the exact gap must be narrow: existing sentence-embedding work already studies stability across seeds, and current evidence does **not** establish a novel algorithm.

- Jung et al., “Unveiling Key Aspects of Fine-Tuning in Sentence Embeddings: A Representation Rank Analysis,” published in IEEE Access, vol. 12 (2024), DOI 10.1109/ACCESS.2024.3485705. It reports a rank-reduction strategy and evaluates sentence-embedding task score variation over seeds; the reported stability endpoint is task/STS score dispersion, not our primary cross-run Gram geometry. It includes mixed stability effects (rank reduction did not help every model). IEEE Access is listed as Scopus/SCImago Q1 in 2025 across Computer Science (misc.) and Engineering (misc.); this quartile is journal-level, not a quality guarantee for every individual article. [Article](https://ieeexplore.ieee.org/document/10734111/) · [SCImago 2025 quartile](https://www.scimagojr.com/journalsearch.php?q=21100374601&tip=sid&clean=0).
- Wang et al., “Towards Understanding the Instability of Network Embedding,” IEEE Transactions on Knowledge and Data Engineering 34(2), 927–941 (2022), DOI 10.1109/TKDE.2020.2989512. This peer-reviewed Q1 journal study repeats graph/node embeddings on the same graph with random seeds, defines stability through nearest-neighbor invariance, and studies downstream effects. It strongly supports measuring neighborhoods plus task function, but its data/model domain is graphs, not sentence/document embeddings. [IEEE article](https://ieeexplore.ieee.org/document/9076342/) · [2025 SCImago Q1 record](https://www.scimagojr.com/journalsearch.php?q=17362&tip=sid).
- Schumacher et al., “The Effects of Randomness on the Stability of Node Embeddings,” systematic study across graph embeddings; supports separating geometric and task stability. It is domain-adjacent evidence, not direct text-encoder validation. [Paper](https://arxiv.org/pdf/2005.10039).
- Raju, “Geometric Stability: The Missing Axis of Representations,” arXiv:2601.09173, v6 (2026), is a **preprint, not counted here as Q1 peer-reviewed evidence**. It introduces Shesha feature-split self-consistency and reports a broad, multi-domain metric audit. Crucial distinction: Shesha asks whether feature subsets of one representation recover similar geometry; our primary question compares the same document rows across independently trained runs. It is a useful secondary diagnostic/related metric, not a replacement for cross-run Gram/neighbor comparisons. [arXiv](https://arxiv.org/abs/2601.09173).

### Metric decision and limitations
Keep the fixed primary outcomes: cross-run cosine Gram/PIP differences, Gram rank correlation, and top-k neighborhood overlap (at least k=10 and 50); report all paired run comparisons. Add effective rank, clean-reference fidelity, class/retrieval utility, collapse/hubness and runtime as guardrails. Raw vector coordinate error is diagnostic; orthogonal rotation can change coordinates with identical geometry. Exact array hashes test replay only. Shesha may be an optional within-run coordinate-distribution diagnostic, but its interpretation differs. In real training, use run-level uncertainty intervals—pairwise comparisons share runs and cannot be treated as independent samples. Eight mock seeds and one toy morphology are only a unit-test-size screen, not a reliable estimate; next synthetic extension must vary geometry families/noise with separate development/validation seeds before the GPU work.

### Novelty risk assessment (not novelty clearance)
Searches for exact names FCLT/LBLE/MSLT/PER/UALT and for closely related formulations did not establish a prior exact match. Exact-name non-hits do not prove novelty. The *ingredients and broad mechanisms* are well established:
- Farthest-point/coverage and random/central landmark choice are standard selection methods; learned/shared anchor relative representations are prior art.
- LBLE (averaging leave-block-out anchor maps) is a standard ensemble/cross-validation pattern applied to a familiar relational/anchor target; high novelty risk absent a new theory/algorithmic property.
- perturbation-based stable/uncertain selection is a stability-selection/reliability heuristic family; needs careful prior-art review.
- tying a representation to shared/frozen reference Gram or neighborhood geometry is relational distillation/representation consistency, established broadly (e.g. RKD, CVPR 2019; Relational Representation Distillation, 2024). A generic geometry tether is **not novel by itself**.
- multi-scale anchor tethers and uncertainty-adaptive weighting are combinations of known multi-scale and adaptive-regularization motifs; do not claim novelty from the labels.
- spectral/rank stabilization overlaps directly with the IEEE Access 2024 rank-reduction sentence-embedding study.
- relative embeddings from shared anchors and learned anchors (PARAM/WIP, 2026 preprint) are directly adjacent to anchor-based methods.

Preliminary conclusion: the research *problem* is valid, but novelty of the current five named methods is **unestablished and likely low at the ingredient level**. A contribution would need an exact, specific new mechanism that (a) improves cross-independent-seed geometry for same documents, (b) preserves held-out retrieval/meaning, (c) beats fixed-seed/no-op, common reference distillation, rank reduction and ordinary relational distillation under equal budgets, and (d) survives a systematic citation-chain / patent / code search. We must not market the names or a GA-discovered coefficient as novelty.

### Result files / reproducibility
Corrected runner: `/home/user/sphere_stability_cpu_genetic.py`; final output: `/home/user/sphere_stability_cpu_genetic.log`; full machine-readable candidate, baseline, metric-validation, all-generation and per-full-method replay records: `/home/user/sphere_stability_cpu_genetic_results.json`. The five seed method families from the previous screen remain the designated initialization; the corrected genetic descendants are archived separately. Everything here is a small local synthetic indication only.

## Literature / transfer addendum (2026-12-19)
Targeted sphere-specific review and sources: `/home/user/_sphere_specific_literature_addendum.md`. No direct published verification was found for exact same-seed geometry instability in a sphere-constrained text/document embedding generator. JoSE (2019) is sphere-trained but does not report such a stability experiment. Treat the claim as an open empirical question.

Transfer status: all five existing methods are synthetic post-processing transforms, not model-integrated training mechanisms. No direct Kaggle transfer is established. Reformulate candidates as generator-integrated objectives/mechanisms and validate first on a differentiable CPU sphere encoder; retain post-processing only as an ablation. GA selection must score uniqueness/prior-art overlap each generation and archive the least-unique method even if its proxy score is strong.
