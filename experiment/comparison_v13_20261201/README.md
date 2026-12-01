# Six-fault comparison: browsable code and results

This directory is a **browsable subset** of the completed December 1, 2026 study.
It exposes the frozen collectors, contracts, scheduler, production source
snapshots, native bank, accounting ledgers, fresh policy trajectories, result
tables and scientific figures. The complete evidence archive is distributed as
the [v1.2.0 release](https://github.com/narimanmani/budgeted-ai-regression-testing/releases/tag/v1.2.0).
The Git subset does not contain every raw worker output, fixture database,
installed supplemental dependency or the complete recorded trajectory stream.

Every copied study file is byte-identical to its entry in the complete frozen
artifact. [PUBLIC_VIEW_MANIFEST.json](PUBLIC_VIEW_MANIFEST.json) records the copy
map, exact hashes, exclusions and distribution additions. The original study
guide is preserved as [README.archive.md](README.archive.md); the original full
archive manifest is [ARTIFACT_MANIFEST.archive.json](ARTIFACT_MANIFEST.archive.json).
That original manifest validates the complete archive, **not this subset**.

## Study and evidence

Six additional upstream faults in three codebases are exercised by 44 tasks:
13 revealing variants and 31 unaffected tasks. These are source-informed
subsystem/workflow experiments with functional contracts and authored fault/repair
recurrences. The cases were known before the local execution freeze. They do not
constitute validation of portable selection guidance on unseen applications.
The earlier four-fault comparison remains a separate study; there is no pooled
common-protocol ten-fault estimate.

| Case | Tasks | Revealing variants | Unaffected tasks |
|---|---:|---:|---:|
| Vanna mixed text/tool memory | 7 | 2 | 5 |
| Vanna optional history figure | 6 | 2 | 4 |
| Vanna instructed chart redraw | 8 | 2 | 6 |
| Haystack implicitly joined defaults | 9 | 2 | 7 |
| Haystack optional Agent prompt | 6 | 2 | 4 |
| Rasa indexed SQL tracker ordering | 8 | 3 | 5 |
| Total | 44 | 13 | 31 |

The phase collected 264 bank observations and 1,056 fresh confirmation
observations: 1,320 actual native attempts, all settled, with no startup failures
or timeouts in this phase. The separate preceding qualification had 114 valid
observations in 115 attempts, including one startup failure. Recorded analysis
produced 46,656 trajectories and 559,872 decisions from the sealed bank; these
are repeated conditions, not additional native executions or independent faults.
No new learned-model downloads, LLM generations or paid provider calls were used.

## Read the implementation

| Material | Entry point |
|---|---|
| Method definitions, information boundaries and complete costs | [METHODS.md](METHODS.md) |
| Effective protocol and pre-execution commitments | [EFFECTIVE_PROTOCOL.json](EFFECTIVE_PROTOCOL.json), [READY_FREEZE.json](READY_FREEZE.json) |
| Native dispatcher, accounting and collection | [native.py](native.py), [meter.py](meter.py), [collect_bank.py](collect_bank.py) |
| Variable-size scheduler and exact original CG1 | [engine/replay.py](engine/replay.py), [engine/original_cg1.py](engine/original_cg1.py) |
| Vanna task inputs, contracts and worker | [vanna/SUITES.json](vanna/SUITES.json), [vanna/contracts.py](vanna/contracts.py), [vanna/worker.py](vanna/worker.py) |
| Haystack/Rasa inputs, contracts and workers | [haystack_rasa/CATALOG.json](haystack_rasa/CATALOG.json), [haystack_rasa/contracts.py](haystack_rasa/contracts.py), [haystack_rasa/README.md](haystack_rasa/README.md) |
| Sealed bank and physical attempt ledger | [NATIVE_BANK.json](NATIVE_BANK.json), [METER/NATIVE_LEDGER.jsonl](METER/NATIVE_LEDGER.jsonl) |
| Fresh policy execution and its 18 sealed trajectories | [fresh_confirmation.py](fresh_confirmation.py), [fresh_confirmation/](fresh_confirmation/) |
| Post hoc summaries and plotting code | [reporting/](reporting/) |

The comparison contains nine methods: CG1, always-combined, impact-only,
history-only, profiled cost-only, seeded random, budgeted retest-all, profile-free
history and recent-failure ordering. Registered request and recorded warm/cold
duration frames vary budgets, impact omissions, controlled current/history
judgment errors, profiling reuse and exact-state paid-result reuse. Profiles and
all modeled processing are charged. See the protocol and methods for admission,
censoring, seeds and reuse semantics.

## Inspect the results

The full interpretation is [RESULTS.md](RESULTS.md). Start with these files:

- [Physical completion and scope](results/STUDY_COMPLETION.json).
- [All 18 fresh policy confirmation cells](results/FRESH_POLICY_CONFIRMATION.csv).
- [Per-fault outcomes and complete costs](results/CASE_OUTCOMES_AND_COMPLETE_COSTS.csv).
- [Codebase summaries](results/CODEBASE_OUTCOMES_AND_COMPLETE_COSTS.csv) and [wins, ties and losses](results/CODEBASE_WINS_TIES_LOSSES.csv).
- [Every recorded trajectory's metrics](replay_results/TRAJECTORY_METRICS.csv).
- [Scientific figures and their CSV, PNG, SVG and native TikZ sources](figures/).

The fresh confirmation uses three methods per case, four fresh episodes and an
8N native-call budget. Each method consumes 352 actual calls across the six
cases. All three detect every case (6/6) and all twelve fault introductions
(12/12), with zero reference-discordant alarms under the exact functional checker.
CG1 recognizes 17/26 revealing test pairs; both budgeted retest-all and
profile-free history recognize 26/26. CG1 spends 264 of its 352 calls on profiles.
Reduced pair coverage is not six missed faults.

The recorded comparison shows that acquisition cost can outweigh selection
benefits: simpler testing wins under some tight budgets and exact-state raw reuse.
At the exact-checker, intact-impact, retained-profile, no-raw request anchor,
24N suffices for complete detection for CG1 and retest-all, with fewer CG1 native
calls in four cases and ties in two. At 12N, mean introduction recall is 50% for
CG1 and 83.33% for retest-all. CG1's selected sequences match always-combined in
all registered request and cold-duration comparisons, so these data do not show
an additional benefit from the chooser itself.

Condition averages are descriptive, with equal case/condition weights; they do
not estimate field prevalence. Controlled checker masks do not measure natural
checker accuracy. Zero alarms under the exact contract does not validate a
semantic judge. Recorded warm/cold costs are sensitivity models, not measured
online deployment latency. The findings support bounded cost/interaction claims,
including settings where simple mechanisms remain preferable.

## Obtain and verify the complete artifact

From the repository root, use the public saved-result wrapper:

```text
python -I -B scripts/reproduce_six_fault.py --output reproduced/six-fault
```

The wrapper downloads and hash-verifies the full archive into a fresh output
destination before running its saved-evidence checks. It does not execute native
applications, download learned models, call providers or recreate online timing.
Use its documented full-reconstruction option to reconstruct all recorded
decisions. The full archive is also available as a [direct release download](https://github.com/narimanmani/budgeted-ai-regression-testing/releases/download/v1.2.0/TOSEM_Six_Fault_Comparison_2026-12-01.zip).

Archive bytes: `675162400`.
SHA-256: `ce44a82560752e93a2ede5fdcdc4ddf78f924378291b500123969a1f94f510f1`.

Use the complete extracted archive for the original saved verifier or recorded
reconstruction. The commands in `README.archive.md` assume that full artifact.
Do not run the native collectors against these completed destinations. A fresh
native replication needs a separately authorized prospective phase, new meter
and output directories, and reconstructed dependencies; installed environments,
host executables and the cached Docker image are not bundled.

## Third-party source and distribution notices

Original Vanna, Haystack and Rasa source license files are retained beside their
snapshots. Two exact upstream Rasa NOTICE files are distribution additions: their
bytes are recovered from the preserved source qualification and match the hashes
already bound in the frozen Rasa source manifest. This does not alter the sealed
study ZIP, source implementation or any result.

The release also supplies a separate third-party notice addendum containing those
Rasa notices, all source license variants and the exact license/notice texts and
METADATA for the four supplemental Rasa dependency closures bundled in the full
archive. See the repository's [third-party notices](../../THIRD_PARTY_NOTICES.md)
and the [release assets](https://github.com/narimanmani/budgeted-ai-regression-testing/releases/tag/v1.2.0).
No umbrella license is asserted for third-party components.
