# Six-fault comparative extension: completed results

The extension completed the six new mixed suites, frozen nine-method comparison,
and all 18 separately executed native confirmation cells. Its main finding is
that evidence acquisition and reuse determine whether selective testing pays
off. The frozen conditional chooser (CG1) does not show an additional detection
advantage over always combining the profiled mechanisms. Simpler testing remains
competitive and often preferable under the declared conditions.

## 1. What was executed

| Fault | Tasks | Revealing / unaffected | Bank calls | Fresh calls |
| --- | --- | --- | --- | --- |
| Haystack: optional Agent prompt | 6 | 2 / 4 | 36 | 144 |
| Haystack: joined defaults | 9 | 2 / 7 | 54 | 216 |
| Rasa: indexed SQL tracker | 8 | 3 / 5 | 48 | 192 |
| Vanna: optional history figure | 6 | 2 / 4 | 36 | 144 |
| Vanna: instructed redraw | 8 | 2 / 6 | 48 | 192 |
| Vanna: mixed memory | 7 | 2 / 5 | 42 | 168 |

The 44 tasks comprise 13 revealing variants and 31 unaffected tasks. Every case
uses its actual upstream fixing commit and buggy direct parent, with unchanged
production packages and explicitly declared external fixtures. The new bank
contains **264 physical observations**: 39 expected buggy contract failures,
39 fixed revealing-input passes and 186 unaffected contract passes. All expected
contrasts reproduce in each of three passes. Invalid-request controls pass when
the documented rejection is correct.

The frozen factorial produced **46,656 recorded trajectories and 559,872
decisions** from that bank. Replay and analysis made zero new native calls.
The separate short confirmation made **1,056
fresh physical calls** across all six cases and three prospectively chosen
methods. Total new native attempts were **1,320**,
with no pending attempts, timeout or startup incident. Every selected fresh
contract outcome matched the sealed bank. No LLM generation, paid provider call,
learned-model download or human answer review was used.

These six comparative cases complement the original four under a different
protocol. The original observations, counters, findings and manuscript are
preserved. A pooled common-protocol ten-case effectiveness estimate is not made.

## 2. Design, budgets and reference

The [experiment guide](README.md) and [effective protocol](EFFECTIVE_PROTOCOL.json)
specify all steps, environments, source commitments, nine methods and the
prospective local freeze. Each replay contains twelve authored alternating
fault/repair episodes, six reintroductions of one known fault. Budgets are 12N,
24N or 36N native task invocations, and corresponding recorded warm/cold-duration
allowances; N varies by case. The complete design also crosses three native
passes, intact/incomplete impact, exact/noisy current and feedback judgments,
profile retention/reacquisition and symmetric exact-paid raw reuse permissions.

All methods pay applicable acquisition, native profile/selection, feature,
checker, coordination, feedback and reuse processing costs. CG1's simpler-arm
choice follows paid profiling, so it does not remove that cost. Actual function
footprints and dispatched routes establish impact evidence without using private
affected labels. Historical feedback comes only from earlier own selected
operational judgments. The private executable contract supplies evaluation
truth after decisions. The full output includes deadline-censored work and
budget exhaustion; unselected/future truth is unavailable to the chooser.
The profile-free history and recent-failure controls use earlier own paired
old-pass/new-fail alarms with catalog-order ties. Recent failure here means the
most recent such paired alarm, not any persistent failing endpoint.

Warm costs include native test setup/entry/cleanup. Cold sensitivity adds measured
imports/bootstrap; neither measures full deployed online latency or persistent
service throughput. OS/container launch and scientific artifact preservation
overheads are recorded separately. Three profiles per task, actual consumed
features and measured processing elapsed time are included. Heterogeneous native
task counts are not interchangeable backend-operation costs across codebases.

## 3. Detection, missed introductions and alarms

Three outcomes are reported separately: revealing test-pair recognition; finding
at least one revealing pair at each fault introduction; and finding the
underlying case at least once. The case-once mean below is a fraction of authored
grid conditions, not an estimated probability for a new real-world fault.

The following request-frame summaries weight the six cases equally and all
registered conditions equally within each case. They include both noise levels
and both reuse policies; those artificial weights are descriptive.

| Method | Pair recall | Introduction recall | Case once | Missed introductions / 6 | Discordant alarms | Charged calls / N |
| --- | --- | --- | --- | --- | --- | --- |
| CG1 | 55.48% | 66.51% | 93.17% | 2.009 | 1.837 | 16.898 |
| Always combined | 55.48% | 66.51% | 93.17% | 2.009 | 1.837 | 16.898 |
| Budgeted retest-all | 72.94% | 87.27% | 97.22% | 0.764 | 5.634 | 11.000 |
| Profile-free history | 72.94% | 87.27% | 97.22% | 0.764 | 5.634 | 11.000 |
| Recent failure | 72.94% | 87.27% | 97.22% | 0.764 | 5.634 | 11.000 |
| Seeded random | 71.51% | 85.49% | 100.00% | 0.870 | 5.662 | 11.000 |
| Cost only (profiled) | 47.65% | 58.29% | 84.72% | 2.502 | 3.903 | 18.398 |
| Impact only (profiled) | 53.37% | 63.99% | 92.71% | 2.161 | 1.906 | 16.898 |
| History only (profiled) | 49.85% | 61.30% | 85.19% | 2.322 | 3.808 | 18.398 |

Lower alarm counts can accompany reduced coverage. They do not establish a more
accurate checker. Under the exact functional checker, reference-discordant alarms
are zero throughout the grid. In noisy conditions, operational alarms and missed
regressions are evaluated against the unchanged contract. Per-case denominators,
alarm rates and precision are retained in
[the alarm/rate table](results/interpretation/ALARM_AND_MISSED_INTRODUCTION_RATES.csv).

### Outcomes by fault

| Fault | Method | Pair recall | Introduction recall | Case once | Missed / 6 | Alarms |
| --- | --- | --- | --- | --- | --- | --- |
| Haystack: optional Agent prompt | CG1 | 53.70% | 63.48% | 83.33% | 2.191 | 2.684 |
| Haystack: optional Agent prompt | Budgeted retest-all | 81.94% | 94.44% | 100.00% | 0.333 | 4.833 |
| Haystack: optional Agent prompt | Seeded random | 75.00% | 90.28% | 100.00% | 0.583 | 5.083 |
| Haystack: joined defaults | CG1 | 56.80% | 64.12% | 97.92% | 2.153 | 1.733 |
| Haystack: joined defaults | Budgeted retest-all | 70.14% | 82.41% | 100.00% | 1.056 | 7.417 |
| Haystack: joined defaults | Seeded random | 67.59% | 77.31% | 100.00% | 1.361 | 7.639 |
| Rasa: indexed SQL tracker | CG1 | 58.39% | 76.79% | 100.00% | 1.392 | 2.479 |
| Rasa: indexed SQL tracker | Budgeted retest-all | 76.54% | 98.61% | 100.00% | 0.083 | 6.333 |
| Rasa: indexed SQL tracker | Seeded random | 76.54% | 95.37% | 100.00% | 0.278 | 6.389 |
| Vanna: optional history figure | CG1 | 50.03% | 61.52% | 88.54% | 2.309 | 1.226 |
| Vanna: optional history figure | Budgeted retest-all | 73.61% | 88.89% | 100.00% | 0.667 | 4.194 |
| Vanna: optional history figure | Seeded random | 67.13% | 84.26% | 100.00% | 0.944 | 4.111 |
| Vanna: instructed redraw | CG1 | 52.40% | 61.75% | 90.62% | 2.295 | 2.024 |
| Vanna: instructed redraw | Budgeted retest-all | 59.95% | 68.98% | 83.33% | 1.861 | 6.139 |
| Vanna: instructed redraw | Seeded random | 68.75% | 82.87% | 100.00% | 1.028 | 5.833 |
| Vanna: mixed memory | CG1 | 61.57% | 71.41% | 98.61% | 1.715 | 0.875 |
| Vanna: mixed memory | Budgeted retest-all | 75.46% | 90.28% | 100.00% | 0.583 | 4.889 |
| Vanna: mixed memory | Seeded random | 74.07% | 82.87% | 100.00% | 1.028 | 4.917 |

These are condition means; for example, reduced pair coverage does not mean the
underlying fault was never found. All nine methods and all component costs are
available in [the complete case table](results/CASE_OUTCOMES_AND_COMPLETE_COSTS.csv).

### Outcomes by codebase

| Codebase | Cases | Method | Pair recall | Introduction recall | Alarms | Charged calls / N |
| --- | --- | --- | --- | --- | --- | --- |
| haystack | 2 | CG1 | 55.25% | 63.80% | 2.208 | 17.144 |
| haystack | 2 | Budgeted retest-all | 76.04% | 88.43% | 6.125 | 11.000 |
| haystack | 2 | Seeded random | 71.30% | 83.80% | 6.361 | 11.000 |
| rasa | 1 | CG1 | 58.39% | 76.79% | 2.479 | 17.625 |
| rasa | 1 | Budgeted retest-all | 76.54% | 98.61% | 6.333 | 11.000 |
| rasa | 1 | Seeded random | 76.54% | 95.37% | 6.389 | 11.000 |
| vanna | 3 | CG1 | 54.67% | 64.89% | 1.375 | 16.491 |
| vanna | 3 | Budgeted retest-all | 69.68% | 82.72% | 5.074 | 11.000 |
| vanna | 3 | Seeded random | 69.98% | 83.33% | 4.954 | 11.000 |

Cases receive equal weight within each codebase. The codebase sizes (two
Haystack, one Rasa, three Vanna) are explicit. This is not a population estimate
over independent applications. The
[complete codebase table](results/CODEBASE_OUTCOMES_AND_COMPLETE_COSTS.csv)
retains every method and cost component.

### Wins, ties and losses

These signs compare each case's mean CG1 outcome with each baseline, over the
registered request worlds. Columns are **wins / ties / losses** for CG1.

| Baseline | Revealing pairs | Introductions | Case once |
| --- | --- | --- | --- |
| Always combined | 0 / 6 / 0 | 0 / 6 / 0 | 0 / 6 / 0 |
| Budgeted retest-all | 0 / 0 / 6 | 0 / 0 / 6 | 1 / 1 / 4 |
| Profile-free history | 0 / 0 / 6 | 0 / 0 / 6 | 1 / 1 / 4 |
| Recent failure | 0 / 0 / 6 | 0 / 0 / 6 | 1 / 1 / 4 |
| Seeded random | 0 / 0 / 6 | 0 / 0 / 6 | 0 / 1 / 5 |
| Cost only (profiled) | 6 / 0 / 0 | 6 / 0 / 0 | 4 / 2 / 0 |
| Impact only (profiled) | 6 / 0 / 0 | 5 / 1 / 0 | 3 / 3 / 0 |
| History only (profiled) | 6 / 0 / 0 | 6 / 0 / 0 | 4 / 2 / 0 |

The three levels can disagree. Against retest-all, pair and introduction means
lose in all six cases, while case-once means yield one win, one tie and four
losses. This does not mean CG1 misses six faults in every condition. Full
[matched-world differences](results/interpretation/MATCHED_OUTCOMES_ALL_THREE_LEVELS.csv),
[all-frame W/T/L](results/interpretation/WTL_BY_CASE_ALL_THREE_LEVELS.csv),
and [condition-specific W/T/L](results/interpretation/CONDITIONAL_WTL_ALL_THREE_LEVELS.csv)
retain wins, ties and losses without pooling repeated worlds as independent faults.

The same case-mean signs, grouped by codebase, are:

| Codebase | Baseline | Pair W/T/L | Introduction W/T/L | Case-once W/T/L |
| --- | --- | --- | --- | --- |
| haystack | Always combined | 0 / 2 / 0 | 0 / 2 / 0 | 0 / 2 / 0 |
| haystack | Budgeted retest-all | 0 / 0 / 2 | 0 / 0 / 2 | 0 / 0 / 2 |
| haystack | Seeded random | 0 / 0 / 2 | 0 / 0 / 2 | 0 / 0 / 2 |
| rasa | Always combined | 0 / 1 / 0 | 0 / 1 / 0 | 0 / 1 / 0 |
| rasa | Budgeted retest-all | 0 / 0 / 1 | 0 / 0 / 1 | 0 / 1 / 0 |
| rasa | Seeded random | 0 / 0 / 1 | 0 / 0 / 1 | 0 / 1 / 0 |
| vanna | Always combined | 0 / 3 / 0 | 0 / 3 / 0 | 0 / 3 / 0 |
| vanna | Budgeted retest-all | 0 / 0 / 3 | 0 / 0 / 3 | 1 / 0 / 2 |
| vanna | Seeded random | 0 / 0 / 3 | 0 / 0 / 3 | 0 / 0 / 3 |

[All codebase W/T/L rows](results/CODEBASE_WINS_TIES_LOSSES.csv) retain every
baseline and frame. These signs concern detection; joint cost/alarm comparisons
are reported separately below.

## 4. When acquisition is affordable, and when reuse changes the answer

The prespecified exact-checker, intact-impact anchor retains paid exact-state
profiles and disables raw-result reuse. All budgets, cases, methods and native
passes are retained; selected methods below illustrate the operating limit.

| Budget | Method | Pair recall | Introduction recall | Case once | Charged calls / N |
| --- | --- | --- | --- | --- | --- |
| 12N | CG1 | 22.22% | 50.00% | 50.00% | 12.000 |
| 12N | Always combined | 22.22% | 50.00% | 50.00% | 12.000 |
| 12N | Budgeted retest-all | 61.11% | 83.33% | 83.33% | 12.000 |
| 12N | Seeded random | 55.56% | 80.56% | 100.00% | 12.000 |
| 24N | CG1 | 100.00% | 100.00% | 100.00% | 21.103 |
| 24N | Always combined | 100.00% | 100.00% | 100.00% | 21.103 |
| 24N | Budgeted retest-all | 100.00% | 100.00% | 100.00% | 24.000 |
| 24N | Seeded random | 100.00% | 100.00% | 100.00% | 24.000 |
| 36N | CG1 | 100.00% | 100.00% | 100.00% | 21.937 |
| 36N | Always combined | 100.00% | 100.00% | 100.00% | 21.937 |
| 36N | Budgeted retest-all | 100.00% | 100.00% | 100.00% | 24.000 |
| 36N | Seeded random | 100.00% | 100.00% | 100.00% | 24.000 |

At 12N, CG1's mean introduction recall is 50%, versus 83.33% for retest-all.
At 24N, both find all six cases, every introduction and every revealing pair;
CG1 uses fewer native calls in four cases and ties in two. At 36N, detection
remains complete, but CG1 spends more than retest-all in Agent and Rasa. Always
combining the mechanisms matches CG1's detection at these anchors.

Joint request-frame comparison maximizes detected introductions and minimizes
discordant alarms and charged native calls. Against retest-all, CG1 dominates
in 319 of 1,728 matched worlds, is dominated in 544, trades off in 813 and is
identical on those criteria in 52. These are authored repeated conditions,
not independent faults or a deployment selection rule. The complete
[joint resource/outcome table](results/interpretation/PARETO_INTRODUCTION_ALARM_RESOURCE.csv)
retains every baseline, case and frame. Identical request criteria need not
imply identical elapsed processing time.

When exact-paid raw reuse is granted symmetrically at 24N/36N, retest-all retains
complete detection with 2N native calls per case. CG1 already pays at least 6N
profile calls. The apparent no-raw-reuse native savings therefore do not extend
to this reuse condition. At 12N with raw reuse, CG1 has one introduction case-mean
win and five ties against retest-all, while both find every case at least once.
The interpretation retains every such stratum rather than selecting a favorable
budget. Exact-state fixture reuse is not evidence that cached stochastic outputs
or results from new versions are safe. State identity here is declared logical
code/input/configuration equivalence; independently created UUIDs, cache/store
identifiers and timestamps do not make the underlying databases bit-identical.

![Introduction detection by fault, method and budget](figures/primary_detection_by_case.png)

![Acquisition and reuse cost tradeoffs](figures/reuse_cost_tradeoffs.png)

The [figure directory](figures/) includes pair-recall and case-once companion
views, missed introductions, CSV values, SVG and native TikZ for every chart.
Calls charged inside recorded trajectories are simulated resource charges; only
the bank and separate confirmation rows are new physical executions.

## 5. Failure judgments, history and interaction limits

Controlled current-checker errors directly suppress recognition and introduce
discordant alarms. Feedback-only errors can change future ranking while current
judgments remain exact. For CG1 in the request frame, mean pair recall is 70.58%
with exact judgments, 41.23% with current-only noise, 69.53% with feedback-only
noise and 40.59% with both channels noisy, averaging other registered conditions.
These are fixed 25% potential endpoint perturbations, not measured semantic
judge error rates. Helpful and harmful finite ranking changes are both retained.

The fixed impact-by-history request contrast is positive in 121 repeated cells,
zero in 1,452 and negative in 155. These contrasts describe sequential-policy
regimes, not independent causal samples. Across request and cold frames, CG1
and always-combined recognition ties in every matched world. Warm-duration
differences are small deadline/processing-sensitive differences, with no robust
additional CG1 advantage. Complete contrasts and operating limits are discussed
in [the interpretation](results/interpretation/FINDINGS.md).

![Separate current-judgment and historical-feedback effects](figures/current_feedback_detection_delta.png)

## 6. Fresh policy confirmation

Each cell below executes new actual native tasks over four authored episodes,
an 8N budget, exact checker, intact impact, exact-state profile reuse and no raw
reuse. Three methods were fixed before collection. Profiles consume each
method's own budget. The bank supplies opportunity denominators only after the
trajectory; selected judgments come from fresh receipts.

| Fault | Method | Physical calls / cap | Pairs recognized / opportunities | Introductions detected / 2 | Case found | Alarms |
| --- | --- | --- | --- | --- | --- | --- |
| Haystack: optional Agent prompt | CG1 | 48/48 | 3/4 | 2/2 | 1 | 0 |
| Haystack: optional Agent prompt | Budgeted retest-all | 48/48 | 4/4 | 2/2 | 1 | 0 |
| Haystack: optional Agent prompt | Profile-free history | 48/48 | 4/4 | 2/2 | 1 | 0 |
| Haystack: joined defaults | CG1 | 72/72 | 3/4 | 2/2 | 1 | 0 |
| Haystack: joined defaults | Budgeted retest-all | 72/72 | 4/4 | 2/2 | 1 | 0 |
| Haystack: joined defaults | Profile-free history | 72/72 | 4/4 | 2/2 | 1 | 0 |
| Rasa: indexed SQL tracker | CG1 | 64/64 | 3/6 | 2/2 | 1 | 0 |
| Rasa: indexed SQL tracker | Budgeted retest-all | 64/64 | 6/6 | 2/2 | 1 | 0 |
| Rasa: indexed SQL tracker | Profile-free history | 64/64 | 6/6 | 2/2 | 1 | 0 |
| Vanna: optional history figure | CG1 | 48/48 | 2/4 | 2/2 | 1 | 0 |
| Vanna: optional history figure | Budgeted retest-all | 48/48 | 4/4 | 2/2 | 1 | 0 |
| Vanna: optional history figure | Profile-free history | 48/48 | 4/4 | 2/2 | 1 | 0 |
| Vanna: instructed redraw | CG1 | 64/64 | 3/4 | 2/2 | 1 | 0 |
| Vanna: instructed redraw | Budgeted retest-all | 64/64 | 4/4 | 2/2 | 1 | 0 |
| Vanna: instructed redraw | Profile-free history | 64/64 | 4/4 | 2/2 | 1 | 0 |
| Vanna: mixed memory | CG1 | 56/56 | 3/4 | 2/2 | 1 | 0 |
| Vanna: mixed memory | Budgeted retest-all | 56/56 | 4/4 | 2/2 | 1 | 0 |
| Vanna: mixed memory | Profile-free history | 56/56 | 4/4 | 2/2 | 1 | 0 |

All 1,056 fresh native observations, including
paid profile calls, match the bank contracts,
with zero discordant alarms under the exact checker. This confirms selected
functional outcomes and actual request accounting at one short operating point.
It does not validate every replay duration/noise/reuse regime or provide an
independent application/change cohort. Complete native costs are in
[the fresh cell export](results/FRESH_POLICY_CONFIRMATION.csv) and
[physical collection components](results/PHYSICAL_COLLECTION_COMPONENTS.csv).

The complete six-case fresh comparison is:

| Method | Physical calls | Paid profile calls | Cases found | Introductions found | Pairs recognized | Alarms |
| --- | --- | --- | --- | --- | --- | --- |
| CG1 | 352 | 264 | 6/6 | 12/12 | 17/26 | 0 |
| Budgeted retest-all | 352 | 0 | 6/6 | 12/12 | 26/26 | 0 |
| Profile-free history | 352 | 0 | 6/6 | 12/12 | 26/26 | 0 |

Each method receives the same per-case 8N cap; aggregate calls are counts, not
equal backend-operation costs across codebases. The twelve authored introductions
are two reintroductions per case, rather than twelve distinct defects.
[Fresh results by codebase](results/FRESH_CODEBASE_METHOD_SUMMARY.csv) retain
native/profile/selected calls and component seconds for every method.

## 7. Conclusion and limits for the paper

The study supports a bounded characterization: paying for impact/timing
evidence can reduce testing capacity at tight budgets; selective testing can
save calls once acquisition is affordable; and symmetric reuse may make simpler
retesting cheaper again. Current judgments and accumulated feedback affect
recognition and later selection differently. Detection, misses, alarms and
costs must therefore be interpreted together. This extension supplies no
evidence that CG1 improves on always combining the profiled mechanisms.

The six faults are real upstream faults, but the suites are source-informed,
recurrence sequences are authored, reference contracts are functional, and the
external responses/embeddings are controlled. Rasa's extra SQLite index and
dependency-image mismatch, Vanna's retained guarded import probes and in-process
routes, one fixed masking/ranking seed, and instrumented cost measurements limit
scope. No claim is made about unseen application validation, semantic answer
quality, changing model weights, naturally incompatible history, natural change
chronology or measured production deadline guarantees. More trajectories cannot
remove the six-case/three-codebase evidence boundary.

## Verification and preservation

The [saved-evidence verifier](verify_artifact.py) checks the distributed bytes,
native receipts/contracts, meter and all fresh sealed policy trajectories. Its
full option reconstructs all recorded policy choices and costs using original
operation/input-bound processing-time tapes. Saved verification makes zero
application/model calls and is distinct from native replication. The
[audit directory](audit/) records independent source, contract, normalization,
arithmetic and full-stream checks; [the completion receipt](results/STUDY_COMPLETION.json)
binds final physical counts. The preserved-evidence check reports every old
file examined and any changes explicitly. No manuscript or remote repository
has been changed by this extension.
