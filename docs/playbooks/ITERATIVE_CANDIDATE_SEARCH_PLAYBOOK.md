# Iterative Candidate Search Playbook

*A project-agnostic method for improving systems, algorithms, workflows, designs, or other testable candidates through controlled experiments and iterative search.*

---

## 1. Purpose

Use this playbook when an agent must improve a solution through repeated cycles of proposing candidates, testing them fairly, learning from outcomes, and generating better candidates.

The objective is not to produce many ideas or to declare a winner quickly. The objective is to make **measurable progress against a fixed baseline**, while preserving useful evidence, exploring meaningfully different approaches, and avoiding drift from the original problem.

This procedure can be applied to software, algorithms, models, processes, designs, and other domains where candidates can be evaluated against defined criteria.

## 2. Core operating principles

1. **The problem definition governs the search.** Do not optimize a proxy or a convenient metric at the expense of the user's actual objective.
2. **The baseline is always present.** Include the same, clearly identified baseline in every test cycle and every results report.
3. **Use a unified test.** Compare candidates on the same evaluation data, conditions, settings, and metrics wherever possible.
4. **Evidence beats intuition.** Separate measured results from hypotheses, estimates, and untested explanations.
5. **Keep a diverse population.** Search across distinct mechanisms, not merely renamed versions or tiny parameter changes.
6. **Learn from every outcome.** Successes, failures, regressions, and inconclusive results all provide information for the next population.
7. **Retain only a bounded active set.** Select the top *k* candidates for the next cycle according to predeclared criteria, while archiving all tested candidates and results.
8. **Novelty is a design goal, not an unsupported claim.** Explore distinct combinations and mechanisms, but review relevant prior work before claiming that an idea is novel.
9. **Do not force a winner.** If no candidate beats the baseline or satisfies minimum quality constraints, say so and continue only if justified.
10. **Make the work reproducible.** Record candidate definitions, versions, settings, test data, metrics, and results.

## 3. Terms

- **Problem brief:** The authoritative statement of the problem, intended users, constraints, and success criteria.
- **Baseline:** The current accepted solution or a deliberately simple reference method. It must be evaluated in every cycle.
- **Candidate:** A fully specified proposed solution or change that can be tested.
- **Population:** The set of candidates considered in a search cycle.
- **Unified test / challenge:** A fixed evaluation setup shared across the baseline and candidates.
- **Top *k*:** The predetermined number of candidates permitted to advance to the next active population.
- **Archive:** The persistent record of candidates that are not currently active, including their definitions, results, and reasons for advancement or removal.
- **Generation / cycle:** One complete round of candidate creation, testing, analysis, selection, and learning.
- **Guardrail:** A minimum requirement or maximum allowed regression that prevents a candidate from winning by gaming one metric.

## 4. Before each cycle: re-ground in the project

Before proposing or testing candidates, read the current authoritative project materials. At minimum, inspect:

1. The problem brief and latest user requirements.
2. The project plan, specification, or protocol.
3. The current baseline definition and known limitations.
4. The candidate/method history and archive.
5. The latest test protocol, data description, and metric definitions.
6. The previous cycle's report, including failures and unresolved questions.
7. Relevant implementation instructions, safety constraints, and domain-specific documentation.
8. Relevant prior art or existing solutions when proposing methods that may overlap with established work.

Create a short **cycle grounding note** containing:

- The problem being solved, in one or two sentences.
- The target outcome and the metric(s) that represent it.
- Non-negotiable constraints and guardrails.
- The baseline and its version.
- What is known, what remains uncertain, and what must not be assumed.
- The specific question this cycle is meant to answer.

If source documents conflict, do not silently choose one. Identify the conflict, use the most authoritative/latest applicable instruction when clear, and ask for clarification when the conflict materially affects the work.

### Drift check

Before the cycle starts, verify that every proposed candidate addresses the original problem. Reject or defer ideas that improve an unrelated metric, rely on unavailable assumptions, or change the problem without approval.

## 5. Define the evaluation before generating candidates

Write down the test design before seeing the new results. This reduces cherry-picking and accidental metric changes.

### 5.1 Specify the unified test

Document:

- Test data, tasks, scenarios, or cases.
- Data splits and any held-out evaluation set.
- Runtime/environment, dependencies, and resource limits where relevant.
- Shared settings, randomization policy, and number of repetitions.
- How outputs are collected and failures are handled.
- The exact baseline implementation/version.
- The candidate implementation/version for each test.

Keep evaluation conditions identical wherever possible. If a candidate requires a different condition, report that explicitly and do not present the result as a fully controlled comparison.

### 5.2 Specify metrics and decision rules

Choose metrics that reflect the real objective. Define each metric, its direction (higher or lower is better), how it is computed, and the minimum meaningful improvement if known.

Use:

- **Primary metric(s):** Directly measure the desired outcome.
- **Quality guardrails:** Prevent unacceptable degradation in important secondary outcomes.
- **Cost/complexity metrics:** Capture time, compute, memory, effort, risk, or operational burden when relevant.
- **Diagnostic metrics:** Help explain why a candidate behaved as it did; do not treat them as success metrics unless justified.

Predeclare how metrics will be combined or prioritized. Do not change the scoring rule after observing results merely to favor a candidate.

A candidate advances only if it is valid, meets required guardrails, and is competitive under the agreed selection rule. A high score on one metric cannot excuse a serious failure on a required guardrail.

## 6. Establish the initial population

Start with a population of candidates that spans different, plausible mechanisms. Do not fill the population with superficial variations of one idea.

A useful initial population may include:

1. The baseline itself, as a reference in the test (not necessarily as a new candidate).
2. A simple, low-risk improvement.
3. A candidate based on a known method or established best practice.
4. A candidate using a different mechanism or design family.
5. A candidate combining complementary mechanisms.
6. A candidate that tests a specific hypothesis about a known failure mode.
7. A deliberately simple or conservative candidate that helps isolate causality.

The number of initial candidates should fit the available evaluation budget. A default population of around ten candidates can be useful when the project can support it, but the number is not mandatory. Prefer a smaller, well-specified, diverse population over a large collection of vague ideas.

For every candidate, record:

| Field | Required description |
|---|---|
| Candidate ID | Stable, unique identifier |
| Name | Short descriptive name; not a novelty claim |
| Definition | Exact change or mechanism being tested |
| Rationale | Why it may help the stated problem |
| Evidence basis | Prior results, literature, domain knowledge, or hypothesis |
| Distinction | How it differs materially from other candidates |
| Risks | Likely failure modes, costs, or trade-offs |
| Integration status | Prototype, standalone, integrated, or otherwise applicable status |
| Test plan | What result would support or reject the hypothesis |

## 7. Generate new candidates deliberately

Candidate generation should draw from several sources of insight rather than relying on unconstrained brainstorming.

### 7.1 Explore different approaches

Include candidates from distinct design families, assumptions, or mechanisms. Use a diversity map to identify overrepresented and missing directions. Diversity is useful because a population of near-duplicates can converge prematurely on a local improvement and miss better solution families.

### 7.2 Merge complementary successes

Combine mechanisms that performed well when they address compatible parts of the problem. Before merging, state:

- What each component contributes.
- Why their interaction should be complementary rather than redundant or conflicting.
- Which component is expected to drive each metric change.
- What ablation or control can determine whether the combination truly helps.

A combined candidate is a new hypothesis; the individual components' prior success does not guarantee the combination will work.

### 7.3 Improve an existing successful candidate

Use measured strengths and remaining weaknesses to make a targeted modification. Change one major factor at a time when possible, so the cause of any improvement or regression can be understood. More complex changes should be accompanied by ablations or staged tests.

### 7.4 Use failures as design evidence

For each failure, classify the likely cause before generating a response:

- Invalid or incorrectly implemented candidate.
- Candidate conflicts with a project constraint.
- Mechanism is ineffective under the tested conditions.
- Improvement is too small or inconsistent to distinguish from noise.
- Candidate improves the target but violates a guardrail.
- Candidate is overfit to the test or a narrow scenario.
- Evaluation or instrumentation is inadequate.
- Hypothesis is plausible but the test does not isolate it.

Then formulate a specific next hypothesis. Do not repeat a failed idea unchanged unless the next test addresses a documented confound or implementation defect.

### 7.5 Pursue novelty responsibly

Search for meaningful differences in mechanisms, assumptions, objectives, or application—not cosmetic renaming. Check relevant documentation, prior candidates, and prior art. Record overlap and distinguish a genuinely different hypothesis from a parameter variation.

Use calibrated language:

- “New candidate in this project” means it is newly proposed or tested here.
- “Distinct from the current population” means it differs materially from current candidates.
- “Novel” or “first” requires an adequate prior-art review and should not be claimed from name searches alone.

## 8. Run the unified test

1. Freeze the test protocol, baseline version, candidate definitions, and scoring rule for the cycle.
2. Run the baseline in the same environment and on the same challenge as the candidates.
3. Evaluate all valid candidates under the shared conditions.
4. Use repeated runs or multiple scenarios when randomness or case-to-case variation could affect conclusions.
5. Preserve raw outputs, logs, failures, and exact settings.
6. Verify that results are valid before ranking. Check implementation correctness, data leakage, missing cases, metric direction, and reproducibility.
7. Do not remove an inconvenient result without documenting why it is invalid.
8. If a test fails for infrastructure or instrumentation reasons, mark it invalid/incomplete; do not treat it as a candidate failure or success.

For expensive tests, use staged evaluation: inexpensive screening first, then more complete evaluation for candidates that pass. Clearly label screening results and do not compare them as if they were final evaluations.

## 9. Report every cycle with the baseline included

The report must include the baseline in the main results table, not only in a footnote or prior report.

### 9.1 Results table template

| Rank | Candidate | Primary metric(s) | Change vs. baseline | Guardrails | Cost/complexity | Validity / uncertainty | Decision |
|---:|---|---:|---:|---|---|---|---|
| Reference | **Baseline — version …** | … | — | … | … | … | Reference |
| 1 | Candidate … | … | … | Pass/Fail | … | … | Advance / Hold / Reject |

Include units, metric direction, and aggregation (for example mean, median, range, or confidence interval) in the table or its notes. Show per-run or per-scenario values when averages could hide important variation.

### 9.2 Required report sections

1. **Cycle and project identification** — cycle number, date, version/commit, and test environment.
2. **Grounding summary** — problem, target, constraints, and documents reviewed.
3. **Test protocol** — data/scenarios, settings, repetitions, metrics, guardrails, and scoring rule.
4. **Results table** — baseline plus every valid candidate tested.
5. **Validity notes** — incomplete, invalid, or non-comparable tests and reasons.
6. **What succeeded and why** — evidence-based interpretation, separated from hypotheses.
7. **What failed and what was learned** — failure categories and implications.
8. **Trade-offs and risks** — performance, robustness, cost, complexity, and integration concerns.
9. **Selection decision** — which candidates advance and why; do not imply certainty beyond the evidence.
10. **Next-cycle plan** — hypotheses, candidate-generation directions, and tests needed.
11. **Archive/update record** — where candidate definitions, raw results, and outputs were saved.

Always state whether any candidate beat the baseline on the primary metric and whether it passed all guardrails. If none did, say plainly: **“No tested candidate beat the baseline under the defined decision rule.”**

## 10. Analyze why candidates succeeded or failed

Do not stop at ranking. Explain the outcomes using evidence from diagnostics, ablations, repeated runs, or targeted follow-up tests.

For each leading candidate, ask:

- Which change most plausibly caused the improvement?
- Is the improvement consistent across repetitions and scenarios?
- Did the candidate improve the intended metric or exploit a weakness in its measurement?
- Did other metrics worsen, and is the trade-off acceptable?
- Is performance dependent on a narrow setting or data subset?
- Does the candidate add cost, complexity, fragility, or integration risk?
- Can the proposed mechanism be distinguished from simpler explanations?

Label explanations as:

- **Observed:** directly measured in this cycle.
- **Supported interpretation:** consistent with the evidence but not isolated conclusively.
- **Hypothesis:** plausible explanation that needs a targeted test.

When useful, perform ablations, stress tests, or controlled comparisons to isolate the cause. Keep follow-up results linked to the original candidate and cycle.

## 11. Select the next active population

Choose the next population according to a rule declared before selection. A practical default is to retain the top *k* valid candidates, where *k* is fixed for the search or explicitly adjusted with a documented reason.

Selection should consider:

1. Primary metric performance relative to the baseline.
2. Guardrail compliance.
3. Consistency and uncertainty across runs or scenarios.
4. Distinctiveness from other survivors.
5. Evidence quality and reproducibility.
6. Cost, complexity, and practical feasibility.
7. Learning value when results remain uncertain.

Do not advance multiple near-duplicates merely because they have slightly different scores. If the active set is too homogeneous, preserve a strong candidate while also retaining a distinct, promising direction if the selection policy allows it.

### Archive rather than erase

Every tested candidate must remain in the archive, including rejected, invalid, failed, and superseded candidates. Record:

- Candidate definition and version.
- Test protocol and results.
- Decision and reason.
- Whether it may be revived, and under what new evidence or changed conditions.

Archiving prevents accidental repetition, supports auditability, and makes failure knowledge available to future cycles.

## 12. Create offspring and next-cycle candidates

After selection, generate a new set of candidates using a deliberate mix of:

- **Refinements:** targeted improvements to strong survivors.
- **Combinations:** merges of complementary successful mechanisms.
- **Exploratory alternatives:** materially different approaches that challenge the current leading assumption.
- **Failure-informed candidates:** changes that directly address observed failure modes.
- **Control candidates:** simple variants that isolate a mechanism or test a measurement assumption.

The proportions can vary, but avoid spending the entire generation on tiny refinements. Preserve room for exploration so that the process does not prematurely converge.

For each offspring, identify its parent candidate(s), inherited components, new changes, and testable hypothesis. A combination should not be described as a proven improvement until it has been independently evaluated.

## 13. Repeat the cycle without drifting

For each new cycle:

1. Re-read the authoritative project documents and latest cycle report.
2. Update the grounding note and drift check.
3. Confirm that the baseline and evaluation protocol remain valid. If either changes, document the change and, when needed, rerun the baseline to maintain comparability.
4. Review the complete archive to avoid repeating prior work unknowingly.
5. Generate candidates from successes, failures, prior art, and unexplored directions.
6. Freeze candidates and decision criteria before testing.
7. Run the unified test with the baseline included.
8. Report results and interpret outcomes.
9. Advance only the permitted top *k* candidates, with diversity and guardrails considered.
10. Archive all candidates and update project records.

Never assume that a result from one cycle transfers to a changed dataset, environment, implementation, or real deployment. Validate the intended version under the intended conditions.

## 14. Stopping and decision rules

Stop, pause, or request direction when:

- The problem definition or success criteria are ambiguous or conflicting.
- The baseline cannot be reproduced or measured reliably.
- The unified test is invalid, leaky, or too weak to support decisions.
- No candidate improves the baseline after the planned search budget.
- Improvements are smaller than the predefined meaningful threshold or too uncertain.
- Candidate benefits are outweighed by guardrail failures, risk, or cost.
- Further cycles would repeat the same hypotheses without new evidence.
- A material decision requires user approval or domain expertise.

A search can validly conclude with no winner. Report the strongest evidence, remaining uncertainty, and the most informative next action instead of overstating results.

## 15. Reproducibility checklist

Before closing a cycle, verify that the archive contains:

- [ ] Problem brief/protocol version and documents reviewed.
- [ ] Baseline definition, implementation/version, and result.
- [ ] Candidate IDs, exact definitions, parentage, and versions.
- [ ] Test data/scenario identifiers and evaluation settings.
- [ ] Metric definitions, scoring rule, and guardrails.
- [ ] Raw outputs, logs, failures, and aggregate results.
- [ ] Validity checks and any exclusions with reasons.
- [ ] Results table with baseline included.
- [ ] Analysis separating observations, interpretations, and hypotheses.
- [ ] Advancement/rejection decisions and reasons.
- [ ] Updated archive and next-cycle grounding note.

## 16. Short agent instruction

> Before every cycle, re-read the authoritative project documents, baseline, test protocol, candidate history, and prior report. Restate the problem and success criteria to prevent drift. Create a diverse population of fully specified candidates using exploration, combinations of complementary successes, targeted improvements, and failure-informed hypotheses. Test every candidate on one shared, predeclared evaluation with the baseline included. Apply the same metrics and guardrails, verify validity, and report the baseline and all candidates in a results table. Explain why outcomes may have occurred, clearly separating observations from hypotheses. Advance only the predetermined top *k* valid candidates, preserve useful diversity, and archive every candidate and result. Do not claim novelty without prior-art review, do not change scoring after seeing results, and do not force a winner: the goal is to beat the baseline under the defined decision rule, and if no candidate does, report that plainly and use the evidence to plan the next cycle.
