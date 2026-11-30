# Offline revision analyses: saved records and R01–R14 diagnostics

This directory reconstructs additional analyses from the preserved v9 observation bank. It checks the 2,016 original saved replay trajectories, analyzes those existing records, and evaluates a bounded post hoc diagnostic grid. It does not rerun the original applications, execute a model, collect new defects, or add native observations.

## Reconstruct in one command

From the repository root, use CPython 3.13 (the checked reconstruction version)
and its standard library:

```text
python -I -B experiment/revision_v10/reproduce.py --output reproduced/revision-v10
```

The wrapper locates the pinned original evidence ZIP or downloads that existing public archive. It verifies archive SHA-256, manifest-bound inventory, file sizes/hashes, ZIP safety and CRCs, then stages a fresh workspace. Only this evidence-retrieval step can use the network. The saved-record analysis runs with a guard that rejects network and child-process dispatch.

For reconstruction without downloading, supply an already available archive:

```text
python -I -B experiment/revision_v10/reproduce.py --archive path/to/transfer_v9_evidence.zip --output reproduced/revision-v10-offline
```

Use a new output directory. Existing output directories are refused. The pinned archive is `transfer_v9_evidence.zip`, SHA-256:

```text
5928f3a9eabf7d846f9488a3a2c99878b62bcc2babff8d7559cc0cec7300765f
```

The wrapper writes `ARCHIVE_VERIFICATION.json`, stages original bytes under `workspace/`, adds the revision code in a separate directory, and writes reconstructed results under `results/`. It does not overwrite the original run. The expected original-equivalence check compares episode selections, operational outcomes/masks, acquisition records, chosen arms, impact statistics, reference metrics and non-CPU recorded costs. CPU timings are excluded. Runtime receipts and timestamps are bookkeeping, so complete result directories need not be byte-identical across machines.

If the original evidence is already expanded in the repository, the analysis runner is also directly callable:

```text
python -I -B experiment/revision_v10/run_offline_revision.py --outdir reproduced/revision-v10-direct
```

After a successful wrapper reconstruction, run the bounded offline tests from its staged workspace (the bare checkout does not contain the complete observation bank):

```text
cd reproduced/revision-v10/workspace
python -B -m unittest discover -s experiment/revision_v10 -p "test_*.py" -v
```

## Scope and design

`ORIGINAL_ANALYSIS_DESIGN.json` specifies A01–A14 analysis of saved records. `REPLAY_DESIGN.json` specifies the post hoc R01–R14 grid and frozen provenance. The original bank/results were already known when these diagnostics were designed; this is not prospective registration or independent replication.

Ordinary contexts use two applications, two authored orders, three retained passes, two request budgets (128/256), and 16 episodes. There are still four upstream cases and eight tasks per application. Repeated opportunities, masks and passes are not independent defects.

| Family | Intervention and methods |
|---|---|
| R01 | Separate exact/perturbed recognition and history channels, all seven original arms; both perturbed channels share the original potential endpoint mask. |
| R02 | Judgment probabilities 0/.05/.10/.15/.25/.40, both channels perturbed, all seven arms. |
| R03 | Omission probabilities 0/.10/.25/.40, impact-only / always-combined / CG1. |
| R04 | Twenty mask seeds at three fixed anchors: (judgment, omission) = (.25,0), (0,.25), (.25,.25); four fixed arms plus CG1. |
| R05–R08 | Profile-free history count, recent recognized-regression first, compatible history, and exponential recency. R07 also pairs paid `CG1_local` with paid CG1 to isolate the gate-rule change. |
| R09 | Catalog retesting with/without conditional cached old endpoints; both channels exact. |
| R10 | Uniform allocation versus future-acquisition reservation; all seven original arms. |
| R11 | Five profile-dependent original arms at m=1/2/3, using actual first-m durations **and traces**; random, catalog retesting and four new historical controls at m=0. |
| R12 | Twenty random-ranking seeds with the endpoint-mask seed fixed. |
| R13 | Always/no/deterministic partial profile reuse, five profile-dependent original arms. |
| R14 | All twelve methods with exact channels and recorded-duration allowances at fractions .5/1.0; no request cap. |

Except R02–R04 changes, probability parameters are .25. R01 includes all four channel combinations; R05–R08 and R11 include exact/exact and perturbed/perturbed; R09/R14 use exact/exact; R02–R04/R10/R12/R13 use both perturbed. A probability parameter is inactive in an exact channel, or for a method that does not consume that mechanism. Similarly, a profile-intensity configuration field does not make a profile-free method acquire profiles.

The grid has **10,920 distinct canonical input configurations**, representing **10,608 normalized engine identities** and **11,976 extension memberships**. There are 312 explicit-default aliases across memberships. `NORMALIZED_IDENTITY_ALIASES.csv` makes these visible; do not count them as additional policy regimes or physical observations.

## Assumptions that affect interpretation

- Selection uses public change tokens, charged old-state features, and strictly earlier own selected operational history. Reference labels enter only after selected ranking closes or during evaluation. No free warm history or unpaid extra profile samples are supplied.
- “History positive” means old judged pass and new judged fail on an own selected pair. Recent-failure-first does not prioritize every persistent failing endpoint. Profile-free ties use catalog order. **R08 uses `exp(-0.5 * age)`**, as implemented in the frozen source and design, not `0.5 ** age`; its half-life is approximately 1.386 episodes.
- `CG1_local` filters compatible earlier own history before calling the unchanged frozen chooser. The two policies can develop different histories after their selections diverge. The separate profile-free local-history arm changes more than the gate.
- Old-endpoint caching starts empty, uses earlier own selected endpoints only, and requires exact state/task/pass, identical raw output hash and identical exact judgment. It is conditional on that deterministic identity, not a guarantee for stochastic output caching. A valid cached old endpoint allocates one new request; otherwise two endpoints are charged. Endpoint-judgment counts describe logical verdict positions, including cached positions, rather than fresh checker executions.
- Acquisition reservation assumes the authored future state schedule is known. It reserves deterministic future acquisition requests; it does not use future outcome labels or unpaid future duration estimates.
- m=1/2/3 uses nested first-m subsets of retained old observations, not new profiling rounds. Those same observations determine both cost estimates and traces. No/partial reuse means paying again for the **same saved states**, not genuinely new maintenance versions. Partial reuse hashes eligible reuse events with a target probability .5.
- Recorded-duration budgets sum charged native/profile/checker/feature/setup components. Ranking closes before an idealized offline accountant checks the next selected pair’s recorded duration and stops at the first unaffordable pair. This uses advance recorded-cost knowledge at the accounting boundary, and does not measure online wall time, controller latency, timeout behavior, throughput or deadline performance. Controller CPU is unmeasured.
- Zero-denominator rates are null/blank, with cost reported separately. Aggregate unique-defect recall is an **ever-detected case union within the declared stratum**; defect-trajectory instance counts/recall are separate. A union of 4/4 cases does not mean every trajectory detects every case.

## Output schemas and where to start

| Output | Meaning |
|---|---|
| `REANALYSIS_PLAN.json` | Pre-output code/design/input hashes and declared grid; original equivalence is a prerequisite. |
| `ORIGINAL_EQUIVALENCE.json` | All 2,016 original saved trajectory comparisons; every original arm contributes 288. |
| `original_saved_analysis/` | A01–A14 trajectory/cell metrics, overlaps, Pareto strata, history/gates and censored request latencies; original fresh native cells remain separately labelled. |
| `EXTENSION_TRAJECTORY_METRICS.csv` | One row per canonical input configuration: configuration ID, normalized trajectory ID, resolved factors, counts/rates and cost allocations; no duplicated full trajectory traces. |
| `EXTENSION_MEMBERSHIPS.csv` | Links configuration IDs to one or more R families; family CSVs are views of those same configurations. |
| `EXTENSION_CELL_METRICS.csv` | Exact-config cells removing recorded pass only; ever-union and defect-instance metrics remain separate. Pass-derived duration budgets may keep R14 cells separate. |
| `ERROR_CHANNEL_DECOMPOSITION.csv` | Matched four-channel R01 contrasts, including the selection-invariance check. |
| `PROFILE_FREE_BASELINES.csv`, `R07_PAID_LOCAL_GATE_COMPARISONS.csv` | Complete-policy controls versus the separate paid local/global gate diagnostic. |
| `R04_MASK_INTERACTION_DISTRIBUTIONS.csv` | Twenty-seed fixed-arm interaction distributions, with setting/order/budget/anchor retained. |
| `RESOURCE_MATCHED_COMPARISONS.csv` | Comparisons matched on all normalized factors except the declared intervention; do not pool unlike resource interventions as a common effect. |
| `R14_RATIO_NORMALIZED_CELLS.csv` | Additional duration-fraction cells that retain pass-specific absolute allowances. |
| `FINDINGS.json`, `RUN_RECEIPT.json` | Completion, counts, output/input hashes and dispatch receipts. Failures produce `RUN_FAILURE.json`. |

## Findings in the checked November 29 reconstruction

The archived reconstruction passed 2,016 original-equivalence checks with zero native/model calls and zero prohibited-dispatch attempts. At the fixed R01 .25/.25 anchor, CG1’s detected repeated opportunities were 261 with exact channels, 142 with recognition-only error, 240 with feedback-only error, and 126 with both perturbed. These are finite matched diagnostics, not independent observations.

Profile-free controls tied catalog retesting on detections, false alarms and request allocations in their request-budget anchor, showing no additional historical-ranking benefit there. At budget 128, they detected more than m=3 CG1 at the same allocated requests, with more noisy false alarms. At 256, CG1 tied their detections while allocating fewer requests and producing fewer noisy false alarms. Paid local CG1 tied the exact-channel control and gained three repeated detections in two noisy contexts, without additional detected defect instances. Mask interactions varied in sign across application/order/budget, and lower profiling intensity changed the acquisition tradeoff substantially. None of these diagnostics adds fault/application coverage or establishes online performance.
