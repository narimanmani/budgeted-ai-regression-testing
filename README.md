# Budgeted AI Regression Testing: Case Studies, Code and Results

This repository accompanies a bounded empirical study of **how impact evidence,
operational failure judgments and acquired test history interact when evidence
acquisition and test execution share a limited budget**. It contains the study
code, case definitions, completed reports, result tables and graphs, and entry
points to the complete, hash-verified evidence archives.

The experiments are complete. The main conclusion is conditional: buying
evidence can consume the budget needed to reveal regressions; reuse can recover
that overhead when identical states recur; and historical feedback can help or
harm later selection. **The study does not establish a universally superior
selector or externally validated selection guidance for complete unseen
applications.**

## Latest update: six-fault comparison (v1.2.0)

The [new results guide](docs/SIX_FAULT_RESULTS.md) reports six additional known
faults in Vanna, Haystack and Rasa: 44 tasks, nine methods, 264 new native bank
observations, 1,056 fresh policy observations and 46,656 recorded trajectories.
All three fresh policies detect six cases and twelve authored introductions;
CG1 recognizes 17/26 revealing pairs versus 26/26 for the two simple controls,
at the same 352 native calls each. CG1 spends 264 calls on profiling.

The findings expose acquisition and reuse tradeoffs; they provide no additional
CG1 recognition advantage over always-combined and no external validation on
untouched applications. The older four-fault study remains a separate protocol.

- [Latest code and compact results](experiment/comparison_v13_20261201/README.md)
- [Detailed outcomes, costs and wins/ties/losses](docs/SIX_FAULT_RESULTS.md)
- [One-command saved-evidence verification](docs/SIX_FAULT_REPRODUCIBILITY.md)
- [Complete evidence archive and third-party notice supplement](https://github.com/narimanmani/budgeted-ai-regression-testing/releases/tag/v1.2.0)

```text
python -I -B scripts/reproduce_six_fault.py --output reproduced/six-fault
```

This downloads a checksum-pinned archive if needed and verifies saved evidence;
it does not execute applications, models or containers. The optional full
reconstruction checks every recorded scheduler trajectory using sealed timing
charges. Native reexecution is a separately planned task.

## Start here

| Goal | Entry point |
|---|---|
| Read the latest six-fault comparison | [Six-fault results](docs/SIX_FAULT_RESULTS.md) |
| Verify the latest complete evidence | [Six-fault reproduction guide](docs/SIX_FAULT_REPRODUCIBILITY.md) |
| Understand the original interaction and ordering findings | [Original results explained](docs/RESULTS.md) |
| Read the additional post hoc A01–A14 / R01–R14 findings | [Offline revision results](docs/REVISION_V10_RESULTS.md) |
| Reconstruct the offline revision in one command | [Revision reproduction guide](experiment/revision_v10/README.md) |
| Browse every completed revision table and receipt | [Revision results](results/revision_v10/) |
| Inspect the four historical source changes | [Case studies](docs/CASE_STUDIES.md) |
| Understand the recorded execution environments | [Environments](docs/ENVIRONMENTS.md) |
| Verify and reconstruct the saved results offline | [Reproducibility instructions](docs/REPRODUCIBILITY.md) |
| Read the complete main study report | [Vanna/Rasa report](experiment/RESULTS_TRANSFER_V9.md) |
| Read the separate supporting study report | [OpenWebUI/Dify report](experiment/RESULTS_DEVELOPMENT_V8.md) |
| Browse the primary machine-readable tables and graphs | [Main-study results](results/v9/) |
| Inspect the native LaTeX/TikZ chart sources | [TikZ figures](results/tikz/) |
| Inspect the original native TikZ figure sources | [TikZ sources and usage notes](results/tikz/) |
| Obtain all manifest-bound raw observations and frozen source bytes | [Release assets](https://github.com/narimanmani/budgeted-ai-regression-testing/releases/tag/v1.0.0) |

## Research questions

1. How do paid evidence acquisition and exact-state reuse change detection and
   request demand relative to simple retesting in cold and recurring workloads?
2. How do selective or incomplete impact evidence and acquired history interact,
   and how do controlled operational judgment errors change those interactions?
3. When does the unchanged CG1 history gate help or harm detection relative to
   fixed combinations and inexpensive controls?

The contribution is an empirical characterization of these mechanisms and their
operating limits. A characteristic-to-technique map, a new semantic oracle and a
new state-of-the-art selection algorithm are not claimed.

## Separately accounted study protocols

The original labels `v8` and `v9` and the additional six-fault protocol identify
separate completed evaluations. Their observations, budgets and evidence
archives remain separate; no pooled common-protocol estimate is formed.

| Study | Executed setting | Completed evidence | What it establishes |
|---|---|---|---|
| Supporting native ordering study (`v8`) | OpenWebUI 0.12.5 and Dify 1.18.0; factual document-label workloads | 80 primary native trajectories; separate configuration development, reference acquisition, full-suite diagnostic and post hoc sensitivity | Small history-gating gains, coarse-impact limits and reference/index-instance transfer problems |
| Main interaction study (`v9`) | Vanna SQL/visualization and Rasa form/ranking paths | Four independently sourced historical source faults; 376 completed native observations; one retained failed initialization; 672 primary and 1,344 secondary recorded-outcome trajectories; four fresh policy cells | Paid acquisition, exact-state reuse and controlled impact-history-judgment interactions within a fixed frame |
| Additional six-fault comparison (`comparison_v13_20261201`) | Vanna memory/history/redraw, Haystack pipeline/Agent defaults and Rasa indexed tracker order | Six known fixes; 44 mixed tasks; 264 bank and 1,056 fresh observations; 46,656 recorded trajectories; nine methods | Acquisition/reuse operating limits, separated current/feedback errors and case/variant detection tradeoffs |

In the original interaction protocol, Vanna executes actual local Qwen generation, SQLite queries and generated Plotly
code. Rasa executes native dialogue actions and trained CountVectors/logistic
ranking; **Rasa is not a generative LLM subject**. The earlier OpenWebUI/Dify
study executes native ingestion, indexing, retrieval and generation.

### What is a native observation, a replay trajectory and a detection?

- A **native observation** executes a task on its recorded application path.
- A **replay trajectory** allocates previously recorded native outcomes while
  changing admission, ordering, feedback and budget conditions. It creates no
  new application or model response.
- A reference-revealing pair passes the executable contract in the old state
  and fails it in the new state. In the main study, a counted detection also
  requires the strategy's operational judgment to recognize that transition.
- A failure in both states is an existing failure, rather than a new regression.
  Multiple tasks or repetitions revealing one fault do not create new bugs.

The original interaction study has **four distinct historical fault mechanisms**. Its 2,016
replay trajectories and 18,816 decisions are not independent defect samples.
The added cohort has six distinct faults; ten across these two protocols does
not make a pooled ten-case comparison. The ordering study stays separate.

## Original interaction protocol: methods and budgets

The fixed mechanism arms are profiled latency ordering (`C`/`cost_only`), impact
plus latency (`I`/`impact_only`), history plus latency (`H`/`history_only`) and
always-combined (`IH`/`always_combined`). The main study also includes seeded
random ordering and budgeted catalog-order retesting. CG1 selects among the
fixed combinations using paid predecision evidence and its own earlier
operational observations.

CG1 enables impact only for a checked proper subset of the catalog. It enables
history only when earlier positive paired events have known change tokens that
overlap the current change. One incompatible positive event can disable history
globally, including useful local feedback. CG1 was frozen before the new case
search and was not changed after the results were observed.

The original interaction comparison constrains **native-request counts**, not elapsed time.
Each selected old/new pair costs two units. Profile-consuming methods buy three
old executions for each of eight tasks in each distinct old state: 24 requests
per state, at most 72 across recurring H/A/B states. Random and catalog retesting
buy no profiles. Disabling a mechanism does not refund profiles already bought.

Histories contain only a strategy's own earlier selected operational pairs.
Reference outcomes and another strategy's history are not free decision inputs.
Measured native wall intervals, controller CPU and the explicitly named hybrid
wall-plus-CPU proxy remain separate quantities.

## Main results

### 1. Full retesting wins the fresh small cold-start comparisons

Each cell has the same 28-request allowance, empty initial history and exact
operational contracts. Counts are revealing pairs from that method's own fresh
executions; they are not recall denominators borrowed from the other arm.

| Setting | Method | Profile requests | Selected endpoints | Total requests | Observed revealing pairs |
|---|---|---:|---:|---:|---:|
| Vanna | CG1 | 24 | 4 | 28 | 0 |
| Vanna | Full paired retesting | 0 | 16 | 16 | 2 |
| Rasa | CG1 | 24 | 4 | 28 | 1 |
| Rasa | Full paired retesting | 0 | 16 | 16 | 2 |

![Fresh physically executed cold-start cells](results/v9/four_actual_native_confirmation_cells.png)

For an eight-task suite, three old profiles per task already cost 24 requests,
whereas all old/new pairs cost 16. This disadvantage follows from the specified
acquisition protocol; the live executions show the resulting observed
detections. The four cells cover a first A change only.

### 2. Identical-state reuse creates a conditional crossover

Under observed edges, exact judgments and balanced interleaved order, CG1 matches
all repeated detections at 16 changes using fewer requests than full retesting.
Detection counts below aggregate three recorded passes; request demand is per
trajectory, including acquisition.

| Setting | Changes | CG1 detections | Full detections | CG1 requests | Full requests |
|---|---:|---:|---:|---:|---:|
| Rasa | 4 | 6/12 | 12/12 | 60 | 64 |
| Rasa | 8 | 21/24 | 24/24 | 128 | 128 |
| Rasa | 16 | 48/48 | 48/48 | 200 | 256 |
| Vanna | 4 | 6/12 | 12/12 | 62 | 64 |
| Vanna | 8 | 15/24 | 24/24 | 128 | 128 |
| Vanna | 16 | 48/48 | 48/48 | 240 | 256 |

![Request demand alongside detection in balanced recurrence](results/v9/balanced_recurrence_cost_and_detection.png)

The 16-change savings are 56 requests in Rasa (21.9%) and 16 in Vanna (6.25%).
The sequences revisit the **same H/A/B states** with exact-state caching;
this is not measured amortization over continuously unseen versions. Impact-only
and always-combined also attain complete detection in those favorable cells.

### 3. Complementarity is limited and changes with operational errors

Across the 32 primary additive detection contrasts,
`Delta_IH = D(IH) - D(I) - D(H) + D(C)`:

| Sign of contrast | Primary conditions |
|---|---:|
| Positive | 3 |
| Zero | 21 |
| Negative | 8 |

All positives occur in Vanna at the smaller request ceiling. Perturbing
operational verdicts reduces the contrast in 10 of the 16 matched conditions
and leaves 6 unchanged. The perturbation probability is 0.25; it is an authored
stress treatment, not an estimate of natural checker error.

A negative contrast need not mean the combined arm is worse than either
standalone arm. For example, C=10, H=16 and I=IH=22 give a contrast of -6 even
though combined still detects more than C or H. [Detailed interpretation and
examples](docs/RESULTS.md#impact-history-interaction-and-judgment-errors).

### 4. CG1 is not consistently preferable to simpler controls

Each comparison covers 32 analytic condition strata, aggregating three recorded
passes. A detection tie does not imply equal alarms, demand or execution time.

| Comparator | CG1 gains | Ties | CG1 losses |
|---|---:|---:|---:|
| Budgeted catalog retesting | 0 | 17 | 15 |
| Seeded random | 2 | 15 | 15 |
| Profiled latency C | 26 | 6 | 0 |
| Impact plus latency I | 8 | 23 | 1 |
| History plus latency H | 20 | 10 | 2 |
| Always-combined IH | 1 | 30 | 1 |

![All primary comparator differences](results/v9/primary_cg1_detection_differences.png)

Against always-combined, CG1 gains one repeated detection in one stratum and
loses three in another: two fewer overall, with equal allocated request demand.
The preserved unfavorable comparisons are part of the result.

### 5. The supporting native study finds a small, localized gain

| Method | Detected / 64 repeated opportunities | Discordant alarms | Allocated queries across 16 trajectories |
|---|---:|---:|---:|
| Profiled latency C | 16/64 | 0 | 1,184 |
| Impact plus latency I | 16/64 | 0 | 1,184 |
| History plus latency H | 25/64 | 2 | 1,184 |
| Always-combined IH | 25/64 | 2 | 1,184 |
| CG1 | 27/64 | 2 | 1,184 |

The two extra detections occur in Dify warm history and do not recur in both
execution repetitions at either budget. CG1 still misses 37/64 opportunities.
Every impact block admits all eight tasks, so this study does not identify a
selective-impact benefit. A separate full-suite diagnostic detects 16/16
opportunities using 48 queries per three-change sequence; it exceeds the
primary online pair ceilings and is not a sixth matched primary arm.

OpenWebUI also exposes reference-instance instability: a task that passes in the
reference index returns a bracketed label in a later native index, violating
the same bare-label contract. The original results and a separately labeled
post hoc sensitivity are both retained. [Supporting results explained](docs/RESULTS.md#supporting-native-ordering-study-v8).

## Additional post hoc offline analyses (November 29)

The revision adds A01–A14 saved-record analyses and R01–R14 diagnostic
sensitivities. It preserves the original v8/v9 reports, evidence and result
folders. A fresh reconstruction from the pinned public archive verified all
2,016 original trajectories, analyzed 10,920 canonical input configurations
(10,608 distinct normalized engine identities), and covered 11,976 extension
memberships with **zero new native/model calls and zero attempted prohibited
dispatches**. These counts do not add independent defects or applications.

The channel diagnostic separates current recognition from retained historical
feedback. At its fixed .25 judgment/.25 omission anchor, CG1 detects 261 repeated
opportunities with exact channels, 142 with recognition-only error, 240 with
feedback-only error, and 126 with both perturbed, out of 384 reference
opportunities across 24 finite contexts. The feedback effect is policy-dependent;
paid history-only can improve in some contexts. These are post hoc diagnostics,
not an empirical estimate of a real checker's error rate.

Profile-free history controls tie catalog retesting on detection, false alarms
and request allocation in their anchor. At budget 128, they detect more than
m=3 CG1 at the same request allocation, with more noisy false alarms. At budget
256, CG1 ties their detections while allocating fewer requests and producing
fewer noisy false alarms. Paid local-history filtering ties CG1 with exact
channels and gains three repeated detections in two noisy contexts, without
additional detected defect instances. Mask interaction signs vary, and profiling
intensity, reuse and duration assumptions materially affect the finite results.

From the cloned repository:

```text
python -I -B experiment/revision_v10/reproduce.py --output reproduced/revision-v10
```

The wrapper downloads only the pinned **existing** v9 evidence archive if it is
not already available; an explicit `--archive` supports reconstruction without
downloading. Subsequent analysis rejects network and child-process dispatch.
See [the complete command/schema guide](experiment/revision_v10/README.md),
[all results and assumptions](docs/REVISION_V10_RESULTS.md), and
[the completed run receipt](results/revision_v10/RUN_RECEIPT.json).

The analytical [acquisition boundary](results/tikz/acquisition-boundary.tex)
assumes complete profiles and fresh selected endpoints; its illustrative point
is not an observation. The [channel figure](results/tikz/posthoc-channels.tex)
shows recorded-outcome diagnostics. Cached endpoints require exact identity;
reuse sensitivities revisit the same saved states; recorded-duration allowances
are idealized saved-cost allocations, not measured online runtime or deadlines.

## Inspect or reconstruct the results

Clone with Git long-path support enabled; some retained upstream paths exceed
the default Windows Git limit:

```text
git clone -c core.longpaths=true https://github.com/narimanmani/budgeted-ai-regression-testing.git
cd budgeted-ai-regression-testing
```

No model, container, paid API or GPU is needed for the supported **saved-data
reanalysis**. Use Python 3.12 (verified with 3.12.14), download a complete release
archive, verify its hash and extract it into its own empty directory. Then run
the included verification and reconstruction tools. Every study must be
extracted separately because each archive has its own manifest. The added
six-fault wrapper has its own standard-library verification path above.

See [the exact commands and expected outputs](docs/REPRODUCIBILITY.md). Native
reexecution is a different task: it requires separately acquired pinned model,
binary, container and application assets and adaptation of recorded host paths.
This repository does not promise a portable one-command native relaunch.

The original v8/v9 studies passed fresh guarded saved-data reconstruction during publication,
with zero forbidden-access attempts and no new native/model calls. The public
release ZIPs were downloaded again and matched the original hashes. See the
[publication verification summary](evidence/PUBLICATION_REPRODUCTION_CHECKS.json).

The release helpers provide a checked entry point from the cloned repository:

```text
python scripts/download_evidence.py --study all
python -I -B scripts/reproduce.py --study v9 --output reproduced/v9
python -I -B scripts/reproduce.py --study v8 --output reproduced/v8
```

Use Python 3.12 for `reproduce.py`. The downloader checks complete ZIP hashes,
and the reproduction wrapper verifies extracted tree bytes before importing
frozen analysis code. The reproduction commands use new output directories.

## Repository and archive organization

```text
README.md                         Overview, key numerical results and navigation
docs/                             Case studies, full result interpretation and reproduction
experiment/RESULTS_TRANSFER_V9.md  Sealed main-study report
experiment/RESULTS_DEVELOPMENT_V8.md
experiment/transfer_v9/            Main design, cohorts, case bindings, runners and auditors
experiment/development_v8/         Supporting design, evaluator and archive tooling
experiment/revision_v10/           Post hoc saved-record analyses and one-command reconstruction
experiment/comparison_v13_20261201/ Latest six-fault code, contracts and compact results
results/v9/                       CSV tables, PNG/SVG figures and presentation receipts
results/v8/                       Compact supporting-study summaries
results/revision_v10/              Complete additional analyses, diagnostics and run receipts
results/tikz/                     Five preserved original and two additional TikZ sources
evidence/                         Original archive manifests, guides and ZIP checksums
scripts/                          Release download and saved-data reproduction helpers
```

Complete immutable raw evidence, frozen source, declared dependency evidence and native receipts
are distributed in their versioned release archives: [original studies](https://github.com/narimanmani/budgeted-ai-regression-testing/releases/tag/v1.0.0), [post hoc revision](https://github.com/narimanmani/budgeted-ai-regression-testing/releases/tag/v1.1.0) and [six-fault comparison](https://github.com/narimanmani/budgeted-ai-regression-testing/releases/tag/v1.2.0).
Treat each archive's manifest and included study guide as the authoritative map
for reproducing that sealed study. Browsable repository files provide navigation
and explanation; they do not replace the manifest-bound evidence tree.

The original November 1 reports and archive guides retain historical statements
about then-unpublished artifacts and author-release TODOs. Their bytes are
preserved for provenance. This GitHub release is a later distribution wrapper;
it does not rewrite the completed scientific record, issue a DOI or confer an
artifact-evaluation badge.

## Citation, rights and research assistance

Use [CITATION.cff](CITATION.cff) to cite this versioned research artifact.
No journal acceptance, DOI or reproducibility badge is implied. The exact
upstream terms are retained in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md);
[LICENSE.md](LICENSE.md) explains that there is no blanket relicensing of this
mixed collection.

Codex assisted with protocol drafting, software implementation and debugging,
execution orchestration, saved-data checking, data presentation and writing.
Qwen2.5-7B supplied generations in the earlier generative paths; the six-fault
comparison uses controlled functional inputs with no learned-model/provider
calls. Reference judgments come from executable contracts. The retained source, native outputs, freezes and
audit receipts are the evidence for the reported results. Such software checks
do not substitute for author review of the research requirements and conclusions.

## Limits to carry forward

- Four earlier and six additional source faults, small authored catalogs and
  repeated fault/repair sequences are not a random sample of natural maintenance
  changes. The two source-fault cohorts have distinct protocols.
- Longitudinal comparisons use recorded outcomes. Earlier fresh cells cover
  cold first changes; the additional cohort executes four authored episodes in
  each of eighteen fresh cells, all under exact judgments.
- One generative weight snapshot was used. Model replacement, model-weight
  regression and human semantic-answer quality were not evaluated.
- Rasa forms begin with parsed entity events, and its ranking path uses a
  non-generative trained classifier. No protocol validates an entire unseen
  deployed application.
- Original edge omissions and judgment flips are synthetic, precommitted
  stresses and do not measure natural prevalence. The additional post hoc R01
  design separates recognition and feedback channels within the finite replay
  frame; it does not establish natural checker-error or deployment effects.
- Native-request quotas, measured wall intervals, controller CPU and the hybrid
  proxy are different units. No production wall-budget optimum or energy saving
  is established.
- Separate checking implementations and guarded reconstruction establish
  consistency of the preserved evidence, not external industrial replication
  or independent human validation of the reference requirements.

The next research direction is deciding whether evidence should be purchased at
all and validating any revised guidance prospectively on new changes and
complete workflows. The present cases would then be development evidence for
that revised rule, rather than its untouched validation set.
