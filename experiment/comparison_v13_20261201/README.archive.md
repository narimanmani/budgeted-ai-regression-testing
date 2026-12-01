# Six-fault comparative extension

Completed December 1, 2026: 44 tasks, 264 native bank observations, 1,056 fresh
confirmation observations and 46,656 recorded trajectories. All 1,320 physical
attempts settled; all 18 fresh cells completed. Original-engine reconstruction
of all 559,872 decisions and the separate native/metric audits passed. All 113,621
protected prior files are unchanged. See [the results](RESULTS.md) and
[verification map](audit/README.md) for findings and claim limits.

This is a separately frozen extension of the earlier four-fault comparison. It
contains six additional upstream faults in Vanna, Haystack and Rasa, variable-size
mixed suites (44 tasks), a newly collected native response bank, a recorded
factorial comparison and a separately metered fresh native policy confirmation.
The original studies and their resource counters remain closed. Ten faults
across the studies do not constitute a common-protocol ten-fault estimate.

The reference is an executable functional contract. No human answer ratings,
language-model generation, paid provider call or new learned model is required.
The cases exercise real unchanged production APIs, pipelines, routes and stores
with declared deterministic external inputs. They are source-informed known-fault
subsystem/workflow experiments, rather than untouched application deployments.

## Experiment and case suites

| Case | Tasks | Revealing variants | Unaffected tasks | Bank calls |
|---|---:|---:|---:|---:|
| Vanna mixed text/tool memory | 7 | 2 | 5 | 42 |
| Vanna optional history figure | 6 | 2 | 4 | 36 |
| Vanna instructed chart redraw | 8 | 2 | 6 | 48 |
| Haystack implicitly joined defaults | 9 | 2 | 7 | 54 |
| Haystack optional Agent prompt | 6 | 2 | 4 | 36 |
| Rasa indexed SQL tracker ordering | 8 | 3 | 5 | 48 |
| Total | 44 | 13 | 31 | 264 |

Each bank call is one task, exact source state and fresh pass. Both buggy direct
parent and actual fixing commit are executed in passes 0, 1 and 2. Unaffected
tasks include meaningful neighboring workflows and correctly rejected invalid
inputs. The expected bank has 39 buggy contract failures and 225 passes,
including 186 unaffected observations and 39 fixed revealing-input observations.
See the completed evidence tables rather than treating planned counts as proof.

The source pairs and changed scopes are in [READY_FREEZE.json](READY_FREEZE.json).
Inputs, contracts, source provenance, exact dependency manifests and native
commands are explained in [Vanna's guide](vanna/README.md) and
[Haystack and Rasa's guide](haystack_rasa/README.md). Full production snapshots
are retained without patching their internal methods. The Rasa indexed SQLite
condition and dependency-image mismatch, and Vanna's guarded in-process scope,
remain part of the case definition.

Opaque task identifiers were permuted once before native outcomes using a
committed source-only seed. Impact evidence consists of actual paid old-state
production function footprints and dispatched routes, compared with changed
scopes supported by upstream diffs. The chooser never receives affected/control
labels. History consists only of that method's earlier selected operational
judgments. A private reference bank is used after decisions for evaluation.

## Frozen comparison

[PROTOCOL.json](PROTOCOL.json), its prospective processing-clock amendment and
[EFFECTIVE_PROTOCOL.json](EFFECTIVE_PROTOCOL.json) define the design.
[READY_FREEZE.json](READY_FREEZE.json) binds collectors, contracts, source/runtime
commitments and the engine before the first native call. This is a local
prospective commitment; the cases were already known and no external
preregistration or defect-blind design is claimed.

The nine methods are the original CG1 guidance, always-combined mechanisms,
impact-only, history-only, profiled cost-only, seeded random, catalog-order
budgeted retest-all, profile-free history, and recent-failure ordering. The
original CG1 implementation is preserved byte-for-byte in
[engine/original_cg1.py](engine/original_cg1.py). The new adapter accepts any
registered finite task catalog, rather than assuming two faults or eight tasks.
The three-profile cost of CG1 and other profiled arms is paid even when CG1
subsequently chooses a simpler arm.

[METHODS.md](METHODS.md) explains each implemented method, the public/private
information boundary, admission fallbacks, scheduling, error channels and costs.

The recorded comparison crosses all six cases and nine methods with:

- Twelve authored fault/repair episodes: six recurrences of the same known fault.
- Three recorded native passes; request, warm-duration and cold-duration frames.
- Three budgets: 12N, 24N and 36N requests, or 0.5, 1.0 and 1.5 of the declared
  complete-paired duration anchor, where N is the case's task count.
- Intact impact evidence or a fixed 25% potential edge-omission mask.
- Exact judgments, noisy current judgments only, noisy history feedback only,
  or both. Controlled endpoint errors have a fixed 25% potential flip rule.
- Exact-state profile reuse or reacquisition; no raw reuse or reuse of an
  earlier own paid exact-state raw result with a freshly paid checker.

This produces 46,656 recorded trajectories and 559,872 decisions. These are
repeated conditions, not independent faults. One fixed masking seed and one
ranking seed are used; all registered cells are retained. Means give equal
weight to the authored conditions. They do not estimate field prevalence.

Native acquisition, profile calls, feature processing, checker calls, selection,
history and reuse processing are charged and itemized. Profiles cannot reveal
private reference outcomes. Exact-state raw reuse grants no unselected checker
label for free. Requests are admitted before their actual future cost is seen;
duration overruns censor unavailable outputs and preserve consumed budget.

The warm-duration model includes native setup, entry and cleanup. The cold model
additionally includes measured worker imports/bootstrap. Both include measured
functional processing. Native tracing overhead is present. OS/container launch,
research closure hashing and artifact serialization are separately retained
collector costs. Duration results are recorded-outcome sensitivities, not
measured online deadline performance in deployed applications.

## Fresh native confirmation

[fresh_confirmation.py](fresh_confirmation.py) prospectively selects all six
cases and three methods: CG1, budgeted retest-all and profile-free history. Each
of the 18 cells uses four fresh fault/repair episodes, an 8N native-call budget,
intact impact, exact judgments, exact-state profile reuse and no raw-result
reuse. Required profiles execute fresh calls within the same budget. The
callback invokes the real native worker; it does not return bank outputs.

Every attempt is reserved and settled in the root hash-linked
[METER/NATIVE_LEDGER.jsonl](METER/NATIVE_LEDGER.jsonl). Per-case and phase caps
include failures and timeouts. Owner ledgers mirror these same invocations.
They are not extra calls. Raw observations and policy trajectories occupy
separate fresh directories; no implicit retry or overwrite is allowed. A
post-trajectory stability comparison against the sealed bank does not turn
unselected bank outcomes into policy inputs.

## Results and interpretation

The final narrative is [RESULTS.md](RESULTS.md). Machine-readable outputs include:

- [Completion and physical accounting](results/STUDY_COMPLETION.json).
- [Bank and fresh observations by fault](results/CASE_NATIVE_EVIDENCE.csv).
- [All 18 fresh confirmation cells](results/FRESH_POLICY_CONFIRMATION.csv).
- [All case outcomes and complete component costs](results/CASE_OUTCOMES_AND_COMPLETE_COSTS.csv).
- [Equal-case codebase summaries](results/CODEBASE_OUTCOMES_AND_COMPLETE_COSTS.csv).
- [Original all-condition analyses](replay_results/analysis/ANALYSIS_SUMMARY.json).
- [Every recorded trajectory's metrics](replay_results/TRAJECTORY_METRICS.csv).
- [Scientific figures, CSV and native TikZ](figures/).

Interpret three outcomes separately: recognized revealing test pairs, fault
introductions with at least one recognized revealing pair, and detecting each
case at least once. A mean case-once indicator is a fraction of authored grid
conditions, not the probability of finding a new real-world fault. A discordant
alarm is an operational regression alarm on a reference nonregression; an
expected invalid-input rejection is not automatically a false alarm. Zero
alarms under the exact functional checker does not validate a semantic judge.

The primary scientific question is when paid evidence and its reuse repay their
acquisition cost. Negative and null results, stronger simple baselines and
budget exhaustion remain visible. A positive tight-scope finding does not
establish portable selection guidance for unseen applications, naturally stale
history, model replacement, semantic answer quality or maintenance chronology.

## Saved-result verification

Use a fresh output destination. Saved checks import no application and make no
native/model/provider calls. Python's standard library suffices for evidence
checking and scheduler reconstruction; plotting additionally uses Matplotlib
and NumPy. From this directory:

```text
python -I -B verify_artifact.py --output saved_verification.json
python -I -B verify_artifact.py --full-reconstruction --output full_saved_verification.json
```

The default checks distributed file hashes, execution commitments, native raw
receipts, contract reconstructions, ledger consistency, summary coverage and all
18 fresh sealed trajectories. The full option also reconstructs all 46,656
recorded trajectories using their sealed operation/input-bound processing-time
charges. It does not claim fresh timing is bit-identical. Neither saved check
reruns native experiments or proves external scientific validity.

For direct recorded reconstruction:

```text
python -I -B engine/verify_saved.py --bank NATIVE_BANK.json --protocol EFFECTIVE_PROTOCOL.json --trajectories replay_results/TRAJECTORIES.jsonl.gz --output reconstructed.json
```

Post hoc exports are repeatable from completed evidence:

```text
python -I -B reporting/finalize_study.py
python -I -B reporting/build_figures.py --metrics replay_results/TRAJECTORY_METRICS.csv --output figures
```

To regenerate the descriptive interpretation tables into a new directory:

```text
python -I -B reporting/rebuild_interpretation.py --output rebuilt_interpretation
```

The wrapper preserves the original analysis-script bytes and adapts only the
artifact path. Its [guide](reporting/REBUILD_INTERPRETATION.md) distinguishes
saved-table regeneration from a new experiment.

Do not call the original native collectors against completed phase destinations.
A genuinely fresh native replication requires a separate prospective phase,
fresh output directories and meter, and reconstruction of the documented
runtime dependencies. The archive omits installed environments, host Python
binaries and the cached Docker image while retaining exact commitments, locks,
preparation evidence, complete production packages and raw receipts. The default
saved checks disclose those omitted runtime bytes. Original-host environment
verification is available in each owner verifier using its documented flag.
