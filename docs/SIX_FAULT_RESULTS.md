# Six-fault study: code, results and operating limits

Release [v1.2.0](https://github.com/narimanmani/budgeted-ai-regression-testing/releases/tag/v1.2.0) adds the completed six-fault comparison in Vanna,
Haystack and Rasa. This is a new, separately frozen protocol. The earlier
four-fault interaction study and the OpenWebUI/Dify ordering study remain
unchanged. Ten distinct faults across the four- and six-fault cohorts do not
form a pooled common-protocol ten-case estimate.

## What was executed

| Case | Tasks | Revealing variants | Unaffected tasks | Bank observations | Fresh observations |
| --- | --- | --- | --- | --- | --- |
| Haystack: optional Agent prompt | 6 | 2 | 4 | 36 | 144 |
| Haystack: joined defaults | 9 | 2 | 7 | 54 | 216 |
| Rasa: indexed tracker order | 8 | 3 | 5 | 48 | 192 |
| Vanna: optional history figure | 6 | 2 | 4 | 36 | 144 |
| Vanna: instructed redraw | 8 | 2 | 6 | 48 | 192 |
| Vanna: mixed memory | 7 | 2 | 5 | 42 | 168 |

The 44 tasks contain 13 revealing variants and 31 unaffected tasks. Both actual
source states are executed in three bank passes, giving 264 fresh observations:
39 expected buggy contract failures, 39 fixed revealing-input passes and 186
unaffected passes. Invalid-input controls pass when rejection is correct.

A separate short confirmation executes 18 case/method cells, with 1,056 fresh
observations. All 1,320 campaign attempts settled without startup failures or
timeouts. This count excludes earlier qualification: 114 valid observations
from 115 attempts, including one retained startup failure. Research preparation
and qualification are not silently folded into the clean campaign ledger.

The recorded factorial contains **46,656 trajectories and 559,872 decisions**.
It consumes the sealed bank, making no new native/model calls. Repeated
conditions, task variants, passes and fault reintroductions are not independent
faults. The cases were known and qualified before the local freeze; this was
not defect-blind selection or external preregistration.

## Design and costs

Nine methods are compared: CG1, always-combined, profiled cost-only,
impact-only, profiled history-only, catalog-order budgeted retest-all, seeded
random, profile-free history and recent-failure ordering. The unchanged CG1
chooses an arm after paying for three old-state observations per task. Even
choosing a simpler arm does not recover that acquisition cost.

Every replay has twelve authored fault/repair episodes and six introductions
of its one known case. It crosses three native passes, three resource frames,
three allowances, intact/omitted impact, four current/feedback judgment
channels, profile retention/reacquisition and symmetric raw reuse permissions.
Request allowances are 12N, 24N and 36N for N tasks. Warm/cold duration sensitivities
use explicit recorded-cost anchors; they are not measured deployed deadlines.
One ranking seed and one masking seed are fixed. The potential edge/endpoint
error threshold 0.25 defines a controlled intervention, not a natural error rate.

Native/profile/selected calls, consumed features, checkers and policy processing
are itemized. The warm model includes actual native setup, entry and cleanup;
cold adds measured imports/bootstrap. Collector process/container walls overlap
child components and are reported separately. Research closure hashing and
preservation are identified separately. Native tracing is present in timings.
Different backend task invocations are not equal physical-operation costs.

Impact admission uses actual paid production footprints and dispatched routes,
with changed scopes supported by upstream diffs. Private affected labels and
current/future outcomes are unavailable to rankers. Histories contain only a
method's earlier own selected operational paired judgments. A positive history
event means old-pass/new-fail, not any failing endpoint.

Exact-state raw reuse may consume an earlier own paid output, including an
opaque profiling output; every selected use pays a fresh checker. It grants no
free correctness label. This concerns declared logical code/input/configuration
fixture identity, not bit-identical stores or safe reuse across stochastic
answers or new versions.

## Complete request-grid summaries

These means give equal weight to cases and registered conditions within each
case. Conditions include exact/noisy channels and both reuse policies. The
weights describe this authored grid; they do not estimate deployment frequency.
Pair recall, introduction recall and finding the case once answer different
questions. Case-once means are fractions of grid conditions, not probabilities
of finding a new real-world fault.

| Method | Pair % | Introduction % | Case-once % | Missed introductions /6 | Mean alarms | Charged calls /N |
| --- | --- | --- | --- | --- | --- | --- |
| CG1 | 55.48 | 66.51 | 93.17 | 2.009 | 1.837 | 16.898 |
| Always combined | 55.48 | 66.51 | 93.17 | 2.009 | 1.837 | 16.898 |
| Budgeted retest-all | 72.94 | 87.27 | 97.22 | 0.764 | 5.634 | 11.000 |
| Profile-free history | 72.94 | 87.27 | 97.22 | 0.764 | 5.634 | 11.000 |
| Recent failure | 72.94 | 87.27 | 97.22 | 0.764 | 5.634 | 11.000 |
| Seeded random | 71.51 | 85.49 | 100.00 | 0.870 | 5.662 | 11.000 |
| Profiled cost only | 47.65 | 58.29 | 84.72 | 2.502 | 3.903 | 18.398 |
| Impact only | 53.37 | 63.99 | 92.71 | 2.161 | 1.906 | 16.898 |
| Profiled history only | 49.85 | 61.30 | 85.19 | 2.322 | 3.808 | 18.398 |

Lower absolute alarms can accompany less testing. Alarm rates use selected
reference-nonregression pairs, with undefined rather than zero rates when that
denominator is absent. Zero discordant alarms under the exact functional
checker are expected when operational and reference judgments coincide;
they do not validate semantic-judge accuracy.

## Fresh policy comparison

Every cell has four authored fault/repair episodes, an 8N actual native-call cap,
exact checking, intact impact, retained profiles and no raw-result reuse.
The three methods were fixed prospectively. All calls below are actual new
native observations, unlike resource charges inside recorded trajectories.

| Method | Physical calls | Profile calls | Selected calls | Recognized pairs | Introductions found | Cases found | Alarms |
| --- | --- | --- | --- | --- | --- | --- | --- |
| CG1 | 352 | 264 | 88 | 17/26 | 12/12 | 6/6 | 0 |
| Budgeted retest-all | 352 | 0 | 352 | 26/26 | 12/12 | 6/6 | 0 |
| Profile-free history | 352 | 0 | 352 | 26/26 | 12/12 | 6/6 | 0 |

The two simple controls find every revealing pair. CG1 finds every case at both
introductions while recognizing fewer variants. This is **lower variant
coverage, not six missed distinct faults**. All selected and profiling contract
outcomes match the sealed bank. The campaign makes no learned-model/provider
calls and uses no human answer ratings.

![Fresh native policy comparison](../experiment/comparison_v13_20261201/figures/fresh_confirmation.png)

## Budgets and reuse change the answer

At the exact-checker, intact-impact, retained-profile anchor with no raw reuse:

- At 12N, mean introduction recall is 50% for CG1 versus 83.33% for retest-all.
- At 24N, both attain complete pair/introduction/case-once coverage; CG1 uses
  fewer calls in four cases and ties in two.
- At 36N, coverage stays complete, but CG1 spends more than retesting in the
  optional-Agent and tracker cases without extra detection.

Grant exact-paid raw reuse symmetrically at 24N/36N and retest-all retains
complete coverage with 2N native calls. CG1 already pays at least 6N for profiles,
so the no-raw-reuse native savings do not carry over. The complete artifact
retains all budgets, cases and methods rather than selecting a favorable row.

![Acquisition and symmetric reuse](../experiment/comparison_v13_20261201/figures/reuse_cost_tradeoffs.png)

## Wins, ties, losses and interaction limits

The following signs compare each case's mean CG1 outcome with each baseline in
the complete request grid. Columns are **wins / ties / losses** for CG1.
They concern detection, not joint cost/alarm dominance.

| Baseline | Pair recognition | Introductions | Case once |
| --- | --- | --- | --- |
| Always combined | 0 / 6 / 0 | 0 / 6 / 0 | 0 / 6 / 0 |
| Budgeted retest-all | 0 / 0 / 6 | 0 / 0 / 6 | 1 / 1 / 4 |
| Profile-free history | 0 / 0 / 6 | 0 / 0 / 6 | 1 / 1 / 4 |
| Recent failure | 0 / 0 / 6 | 0 / 0 / 6 | 1 / 1 / 4 |
| Seeded random | 0 / 0 / 6 | 0 / 0 / 6 | 0 / 1 / 5 |
| Profiled cost only | 6 / 0 / 0 | 6 / 0 / 0 | 4 / 2 / 0 |
| Impact only | 6 / 0 / 0 | 5 / 1 / 0 | 3 / 3 / 0 |
| Profiled history only | 6 / 0 / 0 | 6 / 0 / 0 | 4 / 2 / 0 |

Against retest-all, the joint introduction/alarm/call comparison gives 319 CG1
dominance conditions, 544 baseline dominance, 813 tradeoffs and 52 identical
conditions, out of 1,728 matched worlds. These are repeated authored conditions,
not independent defects. The complete tables retain all three resource frames.

CG1 and always-combined select identical actual sequences throughout all 20,736
request-frame and 20,736 cold-frame episode comparisons. Warm differences are
small and processing/deadline sensitive. The cohort supplies no additional
recognition advantage for the chooser.

The request impact-by-history contrasts contain 121 positive, 1,452 zero and 155
negative cells. Separate current and feedback perturbations distinguish
immediate recognition from later selection effects within the fixed-bank
model. Those finite sequential-policy contrasts are not independent causal
samples or natural checker-error estimates.

## Source and environment limits

The cases execute unchanged production packages at actual parent/fix pairs,
with authored source-informed inputs. Vanna uses real Chroma or guarded
in-process Flask/cache/Pandas/Plotly paths with deterministic external inputs.
Haystack uses native pipeline/Agent components with controlled external replies.
Rasa uses actual SQLite tracker APIs; its tied-timestamp defect requires the
declared extra index, and the default-layout null remains visible. Exact 3.6.18
Rasa source uses a dependency image whose installed distribution metadata is
3.2.10. Pinned stacks, source hashes, native paths and limitations are documented
in the [source guide](../experiment/comparison_v13_20261201/METHODS.md) and case-owner files.

The study supports **conditional acquisition, reuse and feedback operating
limits**. It establishes neither a universally superior selector nor externally
validated guidance for untouched application changes, natural semantic-checker
accuracy, model replacement or online deadline guarantees.

## Navigate and verify

- [Browsable code, inputs and compact results](../experiment/comparison_v13_20261201/README.md).
- [Complete result narrative](../experiment/comparison_v13_20261201/RESULTS.md).
- [Every trajectory's metric summary](../experiment/comparison_v13_20261201/replay_results/TRAJECTORY_METRICS.csv).
- [Case outcomes and complete costs](../experiment/comparison_v13_20261201/results/CASE_OUTCOMES_AND_COMPLETE_COSTS.csv).
- [Codebase outcomes and costs](../experiment/comparison_v13_20261201/results/CODEBASE_OUTCOMES_AND_COMPLETE_COSTS.csv).
- [Codebase wins/ties/losses](../experiment/comparison_v13_20261201/results/CODEBASE_WINS_TIES_LOSSES.csv).
- [CSV, PNG, SVG and native TikZ](../experiment/comparison_v13_20261201/figures/).
- [Saved-evidence verification guide](SIX_FAULT_REPRODUCIBILITY.md).
- [Complete immutable evidence and companion notices](https://github.com/narimanmani/budgeted-ai-regression-testing/releases/tag/v1.2.0).

The Git repository is a browsing view. The complete release ZIP, rather than a
partial clone of native work directories, is the authoritative verification
root. Its SHA-256 is
`ce44a82560752e93a2ede5fdcdc4ddf78f924378291b500123969a1f94f510f1`.
Scientific records stay unchanged; original distribution-status comments
describe their collection date. This release is a later publication wrapper.
