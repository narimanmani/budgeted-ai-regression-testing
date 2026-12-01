# Methods, information boundaries and resource accounting

This document describes the implemented frozen comparison. The authoritative
code is `engine/replay.py` and the unchanged `engine/original_cg1.py`; the
effective protocol fixes factors and budgets. This explanation was written
after collection began and does not change either implementation or protocol.
The main factorial allocates recorded native-bank outputs and costs; it does
not physically rerun every trajectory. Its profile/selection call counts are
charged invocation equivalents. The separate confirmation uses fresh physical
callbacks, recorded by the campaign meter.

## Nine methods

Let N be a case's task count. A paired test evaluates the old and new state
against the same task contract. A timely positive historical event is an own
earlier selected old-pass/new-fail paired judgment. Repair failures on the old
side and expected invalid-input rejections do not automatically become positive
regression events.

| Method | Acquisition | Admission and order |
|---|---|---|
| Budgeted retest-all | No timing/impact profile | Precommitted catalog order over all tasks, limited by the same episode/resource scheduler. It is budgeted rather than an unlimited free full-suite oracle. |
| Seeded random | No profile | Sort by SHA-256 of the fixed ranking seed, case, episode and task. The seed is not redrawn after outcomes. |
| Profile-free history | No profile | Higher counts of earlier own positive paired events first; catalog position breaks ties. |
| Recent failure | No profile | More recent own positive paired event first; catalog position breaks ties. A failure here means an observed paired regression alarm, not any failing endpoint. |
| Cost only, I0_H0 | Three paid old-state calls per task | All tasks, ordered by estimated pair cost then task ID. |
| Impact only, I1_H0 | Same paid profile | Admit the effective impact set; order by estimated pair cost then task ID. |
| History only, I0_H1 | Same paid profile | All tasks, ordered by decreasing own positive-event count, then estimated pair cost and task ID. |
| Always combined, I1_H1 | Same paid profile | Effective impact set, ordered by decreasing own positive-event count, then estimated pair cost and task ID. |
| CG1 | Same paid profile before choosing an arm | Eligibility gates select a candidate among the four I/H arms. A simpler eligible arm is chosen only when its nominal K-task prefix exactly matches the candidate prefix. |

The profiled pair-cost estimator is twice the median of exactly three paid
old-state native costs. Those costs use setup/entry/cleanup, adding startup in
the cold frame. It does not estimate cost from new-state outcomes. Cost-only,
impact-only, history-only and always-combined use the same rank semantics as
CG1's arms. Simpler profile-free methods avoid this acquisition. CG1 does not
avoid acquisition merely by subsequently choosing I0_H0.

CG1 permits impact filtering when the evidence admits a strict subset of the
catalog. It permits historical ordering when all its earlier own timely
positive events have a public changed-token overlap with the current change.
It then removes enabled mechanisms only if the nominal prefix is unchanged.
The simplicity order is I0_H0, I1_H0, I0_H1, I1_H1. This is a frozen heuristic;
it guarantees neither optimal selection nor identical actual deadline behavior
when costs are uncertain.

## Native evidence and references

For each task, actual production function calls during setup, entry and cleanup
are projected into canonical source/function tokens. Vanna route tasks also
record their actual dispatched route. Changed tokens are supported by the
upstream source diffs. A task enters the raw impact candidate set when its paid
old-state footprint has a nonempty intersection with the changed tokens. The
set may include unaffected tasks using the same route or constructor. A seeded,
label-independent hash-threshold intervention omits potential observed edges
at the registered 0.25 threshold; it does not guarantee exactly one quarter of
the finitely observed edges will be removed. The mask key does not use failure
truth and is shared across matched method conditions.

Empty intersection is not accepted as proof that all tests may be skipped:
the original implementation broadens admission to the catalog. Invalid or
unavailable provenance also broadens admission or rejects prohibited schema
fields. Actual effective admissions and reasons are retained in each episode.

The selector sees public opaque task IDs, paid old-state timings/contexts,
changed tokens and strictly earlier own selected operational history. It never
receives the private affected/control roles or unselected current/future
contract outcomes. Native profiling records are evaluator-owned; their truth
does not become a free operational judgment. The sealed response bank supplies
the reference denominator only after selection. Fresh confirmation uses a real
native callback rather than a bank lookup for selected/profile calls.

Contracts derive prompts, content, memory-type behavior, request outcomes and
event order from frozen task semantics. They do not define correctness by
copying fixed-version outputs. The default-layout Rasa null and Vanna's declared
neighbor controls remain visible. Controlled provider replies and CPU feature
embeddings do not establish learned generation or semantic answer quality.

## Scheduling, reuse and costs

Every trajectory owns its resource ledger, profile store, raw-result cache and
history. A profile-reuse hit requires an earlier own complete paid profile at
the same declared logical source/input/configuration identity. With reuse
disabled, three old-state calls per task are charged as reacquired at each episode.
Recorded replay reuses the bank's declared cost/outcome realization for these
charges; it does not create additional physical executions. Confirmation
acquisitions, by contrast, use actual fresh native calls.
If acquisition is incomplete, the profiled method cannot select from an
unavailable profile. The resulting lost budget is retained.

The scheduler apportions the remaining post-acquisition allowance over remaining
episodes. The nominal pair ceiling uses required native cache misses in the
request frame; there the actual rank prefix stops at the first task whose known
cache-miss count cannot fit the episode quota. It does not skip an unaffordable
prefix task using future outcomes or measured future costs. Duration scheduling
starts a pair while its apportioned share remains; actual cost is learned after
dispatch, so a pair can cross that episode share. The common global deadline
still charges consumed time and censors incomplete work and late outputs.
Native/profile, feature, checker and processing components remain explicit in
the resource ledger.

Raw reuse, when enabled, is symmetric across all nine methods. An earlier own
paid native result, including an opaque profiling result, may be reused at the
same case/logical-state/task/pass identity. Selection pays the checker and mask processing
again. A cached profiling output is not a cached correctness label. This is a
logical fixed-input fixture intervention, not proof of bit-identical databases
or safe caching of changing/stochastic application responses.

Request budgets charge all required fresh-invocation equivalents for profile
and selected cache misses; in confirmation these correspond to physical calls.
Other measured components are itemized; the warm/cold sensitivity additionally
enforces a matched duration allowance. Warm native costs include actual task
constructors/setup, API entry and cleanup. Cold adds measured imports/bootstrap.
Collector process/container wall time and research integrity/serialization
overheads are separately reported. Native instrumentation is present in the
measurements. These models do not establish uninstrumented deployment latency,
persistent-service throughput or full online end-to-end deadline performance.

## Judgment channels and outcomes

The exact functional contract is the reference. A fixed potential endpoint flip
is keyed by case, recorded pass, episode, task and endpoint. It is independent
of the method, budget, selectedness and reference value. The four regimes apply
the same potential flip to neither channel, current recognition only, historical
feedback only, or both. When both are perturbed they share the same potential
error. Perturbation processing is charged. This controlled decomposition does
not measure natural semantic-checker accuracy or provide a free deployed oracle.

All rows distinguish selected revealing pairs, recognized revealing pairs,
missed reference pair opportunities, recognized fault introductions, whether
the case was found at least once, operational endpoint errors and discordant
regression alarms. A discordant alarm occurs on a reference nonregression;
expected rejection controls are evaluated by their own contracts. Alarm rates
use selected nonregression opportunities, and are undefined rather than zero
when that denominator is absent.

Wins/ties/losses are computed within matched condition worlds and at case-mean
level, separately for pair, introduction and case-once outcomes. Joint resource
comparisons maximize introduction detection and minimize discordant alarms and
charged resources. Repeated task variants, authored reintroductions, native
passes and replay worlds do not increase the six distinct upstream-fault
count. Equal-condition means are descriptive design summaries, not estimates
of real deployment prevalence.
