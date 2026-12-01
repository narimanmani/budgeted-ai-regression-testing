# Generalized six-case comparison engine

This new implementation leaves the original v9 harness and CG1 policy unchanged.
Each case has its own exact fixed/buggy state pair and arbitrary nonempty public
task catalog. There is no two-case or eight-task requirement. The six new cases
form a separate comparison frame; the older four-case study is preserved and
must not be silently pooled into a common ten-case effectiveness estimate.

`original_cg1.py` is a byte-identical copy of the frozen original policy,
SHA-256 `f14903ce1c0c3f73979eca11bd531df4303ee1fdb4d996baebcc58be89dc0989`.
`SCHEMA.md` documents the normalized bank interface. Root's common protocol,
prospective processing-clock amendment and READY freeze authorize execution;
this engine does not authorize or dispatch any native campaign by itself.

## Policy and resource boundaries

The evaluator-owned BankIndex keeps reference outcomes separate from pure
rankers. A consuming method pays three actual old-state task invocations per
task before receiving a cost/footprint profile. Only old durations, production
footprints and receipt identities cross that boundary. No task role, reference
label, new-state output or unobserved task-specific future latency is supplied.
Earlier own selected paired operational judgments are the sole history source.

The nine methods are the seven original methods plus profile-free positive
paired-history ordering and recent-positive-pair ordering. Those two controls
use catalog-order ties and acquire no free latency profiles. Pure retesting,
random, cost-only and impact-only do not parse, maintain or pay for unused
history. Fixed-arm histories may diverge through their own selected results;
fixed-arm interaction contrasts describe sequential policy regimes.

All methods have identical raw-cache permissions. exact_paid admits opaque
outputs from any earlier own paid native call, including profiling, under the
same case/source/task/native-pass identity. Profiling grants no free judgment.
Selected cache hits incur a fresh checker/mask charge. Profile reuse none
explicitly reacquires all 3N old-state observations despite any existing raw
handles. Profiles reuse only at the identical state/task catalog when enabled.

Requests are native task-invocation units within a case, not equal costs across
backends. Every trajectory reports native/setup/cleanup/startup, consumed
feature, checker and processing components. Request budgets constrain all
profile and selected cache-miss invocations. Warm duration sensitivity charges
setup + entry + cleanup plus consumed feature/checker/processing; cold also
charges startup for every physical native invocation. The benchmark allowance
is an evaluator-only fraction of the complete recorded paired-suite cost. No
future task cost is inspected to skip an expensive task. Rank is sealed first,
then actual recorded cost is revealed; a deadline censors incomplete work and
does not expose late output, alarms or feedback. This is recorded-cost deadline
simulation, not a measured online production response-time guarantee.

On this Windows host, process_time_ns has coarse quanta for tiny operations.
Before any target output, the design therefore chose perf_counter_ns for
high-resolution **elapsed processing** segments. These do not include native
callbacks or separate research serialization. They include normal scheduling
delay and are not CPU-time measurements. Source clock metadata and the
prospective root amendment hash are recorded. Each original processing-charge
tape binds trajectory, episode, kind and relevant input digests. Saved
verification uses the sealed charges; fresh machine timings are not presumed
bit-identical.

## Execute recorded comparison

After root's normalization and source/contract checks, use a fresh destination:

```text
python -I -B engine/replay.py --bank NATIVE_BANK.json --protocol PROTOCOL.json --output results
python -I -B engine/analyze.py --metrics results/TRAJECTORY_METRICS.csv --output analysis-results
```

TRAJECTORIES.jsonl.gz streams complete sealed decision, selected-result,
resource, error-channel and processing-charge records without retaining the
whole grid in memory. The metric CSV contains all method/case/condition/pass
worlds. Analysis supplies matched differences, per-case and equal-case-weight
codebase summaries, wins/ties/losses, fixed impact-by-history contrasts and
current-by-feedback error contrasts. Repeated worlds are not independent
faults; no population significance or guidance portability is inferred.

## Fresh native confirmation callback

`run_trajectory` accepts a controller-owned callback, never passed to rankers:

```text
callback(case_id, state, task_id, pass_index, purpose, operation_id) -> normalized native row
```

The scheduler checks and reserves its task unit before calling. The collector
must also reserve the physical campaign's append-only meter before dispatch.
purpose is profile or selected. Profiles invoke 3N fresh OLD-state calls when
needed. The callback returns actual native receipts, costs, traces and frozen
contract outcomes; the engine strips truth before constructing a profile view.
The live bridge is request-budgeted. Root's precommitted 4-episode, 8N-budget
confirmation uses only CG1, budgeted retesting and profile-free history, with
exact judgments, intact impact, exact-state profile reuse and no raw reuse.

`live_observations` retains every actual returned normalized row. For saved-only
reconstruction, callback_kind=saved_live_reconstruction consumes those sealed
rows without dispatch and reports zero new native calls. Unselected opportunity
denominators are looked up from the frozen bank only after the trajectory;
selected fresh outcomes remain actual observed outcomes, not bank substitutes.

## Verify and test

```text
python -I -B engine/test_replay.py
python -I -B engine/verify_saved.py --bank NATIVE_BANK.json --protocol PROTOCOL.json --trajectories results/TRAJECTORIES.jsonl.gz --output saved-verification.json
```

The bounded synthetic tests cover variable catalogs, missing/duplicate cells,
reference/future-cost isolation, profile charging, symmetric reuse, judgment
channels, history ownership, deadline censoring, live callback reservations,
sealed processing-charge reconstruction and tampered-charge rejection. They
add no native observations. The saved verifier imports only standard-library
engine/policy code. Root's collector/artifact verification independently checks
raw source, inputs, contracts, native paths and physical campaign receipts.
