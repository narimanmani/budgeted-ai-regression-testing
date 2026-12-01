# Generalized comparison engine interface

The bank is evaluator-owned. It is never passed to CG1 or a fixed ranker. The
normalizer must validate native receipts/contracts first. This engine validates
complete factorial coverage and the boundary between public profiles and truth.

```json
{
  "schema_version": "v13-independent-case-bank-1",
  "cases": [{
    "case_id": "opaque case identity",
    "codebase": "vanna",
    "task_ids": ["T01", "T02", "T03"],
    "states": {
      "fixed": {"state_digest": "64 lowercase hex", "changed_tokens": []},
      "buggy": {"state_digest": "different 64 lowercase hex", "changed_tokens": ["code:path/module.py/function"]}
    },
    "changed_tokens": ["code:path/module.py/function"],
    "common_setup_seconds": 0.0
  }],
  "records": [{
    "record_id": "unique opaque identity",
    "case_id": "opaque case identity",
    "task_id": "T01",
    "state": "fixed",
    "pass_index": 0,
    "contract_pass": true,
    "elapsed_seconds": 0.01,
    "native_setup_seconds": 0.0,
    "native_cleanup_seconds": 0.0,
    "startup_seconds": 0.0,
    "feature_seconds": 0.0,
    "checker_seconds": 0.0,
    "observed_dependency_tokens": ["code:path/module.py/function"],
    "raw_sha256": "64 lowercase hex",
    "receipt_sha256": "64 lowercase hex",
    "raw_relative_path": "owner/path/result.json"
  }]
}
```

Every registered case needs exactly both states, all its public tasks and passes
0/1/2. Task counts may differ by case; there is no H/A/B or eight-task limit.
The case's top-level changed_tokens is preferred; otherwise the buggy state's
changed_tokens supplies the actual source-diff tokens for both change directions.

elapsed_seconds is the collector's exclusive native entry duration. Exclusive
native_setup_seconds and native_cleanup_seconds add actual construction and
teardown; startup_seconds is a separate cold-worker import/bootstrap allocation.
feature_seconds and checker_seconds are separately measured exclusive components.
Research source-hash/provenance bookkeeping is separate. Additional raw
provenance fields are retained in the bank but excluded from profile views.
Source, native operation, process and infrastructure counts remain separate.

A paid profile view exposes only record_id, elapsed_seconds, setup/cleanup/startup costs, feature_seconds,
observed_dependency_tokens and receipt_sha256, for the three requested OLD-state
samples of each task. Profile calls do not grant free reference/operational
verdicts, future costs, affected labels or new-state output.

The protocol supplies replay fields: methods, episodes (positive even count),
request_budget_multipliers (positive numbers, multiplied by task count),
impact_levels (observed_native_edges / seeded_edge_omission),
judgment_channels (exact / noisy_current_exact_feedback /
noisy_feedback_exact_current / noisy_current_and_feedback), profile_reuse
(exact_state / none), endpoint_reuse (none / exact_paid), mask_seeds, ranking_seeds,
impact_omission_probability and operational_error_probability. Fields with
defaults are documented by default_protocol() in replay.py. Root owns the
actual prospective protocol freeze; this file is only the implementation API.

The frames are requests, duration_warm and duration_cold. Warm native cost is
setup + entry + cleanup; cold adds startup per physical native call. Primary
request-frame ledgers report both measured warm/cold totals. All methods may
reuse raw outputs from any earlier own paid native call, including profiling,
only under exact_paid. Profiling alone grants no judgment; every selected cache
hit pays a fresh checker/mask cost. Profile reuse none explicitly reacquires
all 3N observations even when raw output handles are cached.

High-resolution elapsed processing charge tapes bind trajectory, episode, kind and sealed input identities.
verify_saved.py reconstructs with the original measured charges, not fresh processing
timings on another machine. Root's native source/contract verifier is separate.

All method budgets use the same native task endpoint unit within a case. A task
may contain multiple backend operations. Absolute request units are not pooled
across unlike backends as equal physical cost. Complete component-time ledgers
are reported, and the optional secondary duration simulation applies the same
recorded-duration deadline to all methods without inspecting future durations
before choosing their order. It is not a new online application measurement.
